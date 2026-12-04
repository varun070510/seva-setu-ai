from __future__ import annotations

import json
import logging
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import ApiRegistryEntry, GovernmentSource, Jurisdiction

logger = logging.getLogger("sevasetu.gateway")


def _load_json(path) -> list[dict]:
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def seed_government_gateway_catalogue(db: Session) -> Dict[str, int]:
    """Idempotently seed all 36+ jurisdictions, government sources, and API registry entries."""
    settings = get_settings()
    counts = {"jurisdictions": 0, "sources": 0, "apis": 0}

    for rec in _load_json(settings.jurisdictions_data_path):
        existing = db.get(Jurisdiction, rec["code"])
        if existing is None:
            db.add(Jurisdiction(**rec))
        else:
            for k, v in rec.items():
                setattr(existing, k, v)
        counts["jurisdictions"] += 1

    for rec in _load_json(settings.government_sources_data_path):
        existing = db.get(GovernmentSource, rec["id"])
        if existing is None:
            db.add(GovernmentSource(**rec))
        else:
            for k, v in rec.items():
                setattr(existing, k, v)
        counts["sources"] += 1

    for rec in _load_json(settings.api_registry_data_path):
        existing = db.get(ApiRegistryEntry, rec["id"])
        if existing is None:
            db.add(ApiRegistryEntry(**rec))
        else:
            for k, v in rec.items():
                setattr(existing, k, v)
        counts["apis"] += 1

    db.commit()
    return counts


# ---------------------------------------------------------------------------
# Common Government Adapter Interface (Catalogue Section 8.2)
# ---------------------------------------------------------------------------
class GovernmentAdapter(ABC):
    provider_id: str
    provider_name: str

    @abstractmethod
    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_details(self, item_id: str) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_status(self, item_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        raise NotImplementedError


class OfficialPortalLinkResolver(GovernmentAdapter):
    """Link-resolver adapter backed by the verified IGOD / Ministry / State registry."""

    provider_id = "portal-link-resolver"
    provider_name = "Verified Official Portal Link Resolver"

    def __init__(self, db: Session) -> None:
        self.db = db

    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        filters = filters or {}
        state = filters.get("state")
        category = filters.get("category")
        matches = resolve_portals_for_query(
            self.db,
            query=query,
            state=state,
            category=category,
            limit=8,
        )
        return {
            "provider": self.provider_name,
            "mode": "verified_link_resolver",
            "live_api": True,
            "results": matches,
        }

    def get_details(self, item_id: str) -> Dict[str, Any]:
        src = self.db.get(GovernmentSource, item_id)
        if not src:
            return {"found": False, "item_id": item_id}
        return {
            "found": True,
            "id": src.id,
            "name": src.name,
            "category": src.category,
            "department": src.department,
            "official_url": src.official_url,
            "integration_mode": src.integration_mode,
            "source_status": src.source_status,
            "description": src.description,
            "procedure_steps": src.procedure_steps,
            "last_verified_at": src.last_verified_at,
        }

    def get_status(self, item_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        src = self.db.get(GovernmentSource, item_id)
        if not src:
            return {"found": False, "source_status": "unknown"}
        return {
            "found": True,
            "id": src.id,
            "source_status": src.source_status,
            "integration_mode": src.integration_mode,
            "last_verified_at": src.last_verified_at,
        }


class DataGovInAdapter(GovernmentAdapter):
    """Open Government Data (data.gov.in) adapter using DATA_GOV_IN_API_KEY when configured."""

    provider_id = "api-data-gov-in"
    provider_name = "Open Government Data Platform (data.gov.in)"

    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        if not settings.DATA_GOV_IN_API_KEY:
            return {
                "provider": self.provider_name,
                "configured": False,
                "mode": "link_only_unconfigured",
                "official_url": "https://www.data.gov.in/",
                "message": "Set DATA_GOV_IN_API_KEY in .env to query live OGD resource APIs.",
                "results": [],
            }

        resource_id = (filters or {}).get("resource_id")
        if not resource_id:
            return {
                "provider": self.provider_name,
                "configured": True,
                "mode": "api_ready",
                "official_url": "https://www.data.gov.in/",
                "message": "DATA_GOV_IN_API_KEY configured. Provide a published OGD resource_id to fetch dataset records.",
                "results": [],
            }

        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(
                    f"https://api.data.gov.in/resource/{resource_id}",
                    params={
                        "api-key": settings.DATA_GOV_IN_API_KEY,
                        "format": "json",
                        "limit": 10,
                        "q": query,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                return {
                    "provider": self.provider_name,
                    "configured": True,
                    "mode": "live_api",
                    "results": data.get("records", []),
                }
        except Exception as exc:
            logger.warning("data.gov.in API call failed: %s", exc)
            return {
                "provider": self.provider_name,
                "configured": True,
                "mode": "api_error",
                "error": str(exc),
                "results": [],
            }

    def get_details(self, item_id: str) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "official_documentation_url": "https://www.data.gov.in/",
            "resource_id": item_id,
        }

    def get_status(self, item_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        return {
            "provider": self.provider_name,
            "configured": bool(settings.DATA_GOV_IN_API_KEY),
            "access_status": "production_enabled" if settings.DATA_GOV_IN_API_KEY else "sandbox_available",
        }


class ApiSetuAdapter(GovernmentAdapter):
    """API Setu consumer integration adapter (requires approved API_SETU_CLIENT_ID & API_SETU_API_KEY)."""

    provider_id = "api-apisetu"
    provider_name = "API Setu (NeGD / MeitY)"

    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        configured = bool(settings.API_SETU_CLIENT_ID and settings.API_SETU_API_KEY)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "mode": "approved_credentials_present" if configured else "discovery_and_link_only",
            "official_url": "https://directory.apisetu.gov.in/",
            "documentation_url": "https://docs.apisetu.gov.in/",
            "message": (
                "API Setu consumer credentials configured."
                if configured
                else "Requires consumer registration & per-provider approval on apisetu.gov.in (link-only mode active)."
            ),
            "results": [],
        }

    def get_details(self, item_id: str) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "official_documentation_url": "https://docs.apisetu.gov.in/",
            "item_id": item_id,
        }

    def get_status(self, item_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        configured = bool(settings.API_SETU_CLIENT_ID and settings.API_SETU_API_KEY)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "access_status": "approved" if configured else "discovered",
        }


class DigiLockerAdapter(GovernmentAdapter):
    """Consent-gated DigiLocker Requester adapter."""

    provider_id = "api-digilocker"
    provider_name = "DigiLocker (NeGD / MeitY)"

    def search(self, query: str, filters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        configured = bool(settings.DIGILOCKER_CLIENT_ID and settings.DIGILOCKER_CLIENT_SECRET)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "consent_required": True,
            "mode": "oauth_partner_ready" if configured else "citizen_portal_redirect",
            "official_url": "https://www.digilocker.gov.in/",
            "partner_docs_url": "https://partners.digilocker.gov.in/",
            "message": (
                "DigiLocker OAuth partner credentials configured; explicit citizen consent required before pulling documents."
                if configured
                else "Requires approved DigiLocker partner onboarding; guiding citizen directly to digilocker.gov.in."
            ),
            "results": [],
        }

    def get_details(self, item_id: str) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "official_url": "https://www.digilocker.gov.in/",
            "partner_docs_url": "https://partners.digilocker.gov.in/",
        }

    def get_status(self, item_id: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        settings = get_settings()
        configured = bool(settings.DIGILOCKER_CLIENT_ID and settings.DIGILOCKER_CLIENT_SECRET)
        return {
            "provider": self.provider_name,
            "configured": configured,
            "access_status": "approved" if configured else "discovered",
        }


# ---------------------------------------------------------------------------
# Portal Matching & Unified Gateway
# ---------------------------------------------------------------------------
def resolve_portals_for_query(
    db: Session,
    query: str,
    state: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 6,
) -> List[Dict[str, Any]]:
    """Rank relevant official government portals/gateways for a citizen query or voice request."""
    sources = list(db.scalars(select(GovernmentSource)).all())
    jurisdictions = list(db.scalars(select(Jurisdiction)).all())

    q_lower = query.lower()
    tokens = set(re.findall(r"[a-z0-9]{3,}", q_lower))
    state_lower = state.strip().lower() if state else ""

    # Detect jurisdiction match in query or explicit state
    matched_jur_code: Optional[str] = None
    matched_jur: Optional[Jurisdiction] = None
    for j in jurisdictions:
        if j.code != "IN" and (
            (state_lower and j.name.lower() == state_lower)
            or j.name.lower() in q_lower
        ):
            matched_jur_code = j.code
            matched_jur = j
            break

    scored: List[tuple[float, Dict[str, Any]]] = []
    for src in sources:
        # Strict state boundary: never recommend another state's portal when citizen specified a State/UT
        if matched_jur_code and src.jurisdiction_code not in ("IN", matched_jur_code):
            continue

        haystack = " ".join(
            [
                src.name,
                src.category,
                src.domain_agent,
                src.department,
                src.description,
                src.procedure_steps or "",
            ]
        ).lower()

        score = 0.0
        for tok in tokens:
            if tok in haystack:
                score += 1.0
        if category and category.lower() in (src.category.lower(), src.domain_agent.lower()):
            score += 2.5
        if matched_jur_code and src.jurisdiction_code == matched_jur_code:
            score += 4.0
        elif src.jurisdiction_code == "IN":
            score += 0.3

        # Strong domain keyword boosters for direct portal routing
        keyword_boosts = [
            (["income certificate", "caste certificate", "domicile", "nadakacheri", "rd number", "sakala"], "ka-nadakacheri-income-cert"),
            (["land record", "rtc", "pahani", "bhoomi", "mutation", "khasra"], "ka-bhoomi-land-records"),
            (["seva sindhu", "seva one", "karnataka citizen", "sakala"], "ka-seva-sindhu-sakala"),
            (["scholarship", "college", "student", "academic bank"], "ministry-education-nsp"),
            (["farmer", "kisan", "crop", "fasal", "agriculture"], "ministry-agriculture"),
            (["eshram", "e-shram", "unorganized worker", "job", "career"], "ministry-labour-eshram"),
            (["skill", "pmkvy", "apprentice", "training"], "ministry-skill-india"),
            (["udyam", "msme", "startup", "business"], "ministry-msme-udyam"),
            (["health", "hospital", "ayushman", "pmjay", "pm-jay", "medical"], "ministry-health-nha"),
            (["ration", "nfsa", "food"], "ministry-food-nfsa"),
            (["driving", "licence", "license", "vehicle", "parivahan", "rto"], "ministry-parivahan-transport"),
            (["passport", "visa", "mea"], "ministry-passport-seva"),
            (["solar", "surya ghar", "electricity", "water", "jal jeevan"], "ministry-water-solar-energy"),
            (["housing", "awas", "pmay", "pucca house"], "ministry-housing-rural-urban"),
            (["digilocker", "certificate download", "marks card"], "gateway-digilocker"),
            (["consumer", "complaint", "helpline"], "ministry-consumer-helpline"),
        ]
        for kws, target_id in keyword_boosts:
            if src.id == target_id and any(kw in q_lower for kw in kws):
                score += 4.5

        if score >= 1.5:
            scored.append(
                (
                    score,
                    {
                        "id": src.id,
                        "name": src.name,
                        "category": src.category,
                        "domain_agent": src.domain_agent,
                        "government_level": src.government_level,
                        "jurisdiction_code": src.jurisdiction_code,
                        "department": src.department,
                        "official_url": src.official_url,
                        "integration_mode": src.integration_mode,
                        "source_status": src.source_status,
                        "description": src.description,
                        "procedure_steps": src.procedure_steps,
                        "last_verified_at": src.last_verified_at,
                        "relevance_score": round(score, 2),
                    },
                )
            )

    scored.sort(key=lambda item: item[0], reverse=True)
    results = [item[1] for item in scored[:limit]]

    # Always include the matched State/UT's official portal prominently when relevant
    if matched_jur and matched_jur.code != "IN":
        state_entry = {
            "id": f"jurisdiction-{matched_jur.code.lower()}",
            "name": f"{matched_jur.name} Official Government Portal",
            "category": "State / UT Portal",
            "domain_agent": "Citizen Services",
            "government_level": matched_jur.jurisdiction_type,
            "jurisdiction_code": matched_jur.code,
            "department": f"Government of {matched_jur.name}",
            "official_url": matched_jur.main_portal_url,
            "integration_mode": "Verified Jurisdiction Link Resolver",
            "source_status": matched_jur.discovery_status,
            "description": f"Official {matched_jur.jurisdiction_type.lower()} portal and citizen service gateway for {matched_jur.name}.",
            "procedure_steps": f"Visit {matched_jur.main_portal_url} or {matched_jur.citizen_service_portal_url} for state-specific services.",
            "last_verified_at": "2026-12-04",
            "relevance_score": 3.0,
        }
        insert_pos = min(1, len(results))
        results.insert(insert_pos, state_entry)

    # Deduplicate by official_url
    deduped: List[Dict[str, Any]] = []
    seen_urls = set()
    for r in results:
        if r["official_url"] not in seen_urls:
            seen_urls.add(r["official_url"])
            deduped.append(r)
    return deduped[:limit]


class GovernmentGateway:
    """Shared gateway coordinating all registered government adapters and portal link resolvers."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.link_resolver = OfficialPortalLinkResolver(db)
        self.adapters: List[GovernmentAdapter] = [
            self.link_resolver,
            DataGovInAdapter(),
            ApiSetuAdapter(),
            DigiLockerAdapter(),
        ]

    def list_adapter_statuses(self) -> List[Dict[str, Any]]:
        entries = list(self.db.scalars(select(ApiRegistryEntry)).all())
        settings = get_settings()
        runtime_config = {
            "api-data-gov-in": bool(settings.DATA_GOV_IN_API_KEY),
            "api-apisetu": bool(settings.API_SETU_CLIENT_ID and settings.API_SETU_API_KEY),
            "api-digilocker": bool(settings.DIGILOCKER_CLIENT_ID and settings.DIGILOCKER_CLIENT_SECRET),
            "api-bhashini": settings.bhashini_configured,
            "api-igod": True,
            "api-myscheme": True,
            "api-umang": True,
        }
        return [
            {
                "id": e.id,
                "provider_name": e.provider_name,
                "api_name": e.api_name,
                "official_documentation_url": e.official_documentation_url,
                "base_url": e.base_url,
                "auth_type": e.auth_type,
                "access_status": e.access_status,
                "runtime_configured": runtime_config.get(e.id, False),
                "data_categories": e.data_categories,
                "permitted_purpose": e.permitted_purpose,
                "rate_limit": e.rate_limit,
                "last_checked_at": e.last_checked_at,
                "owner_department": e.owner_department,
            }
            for e in entries
        ]

    def search_all(
        self,
        query: str,
        state: Optional[str] = None,
        category: Optional[str] = None,
    ) -> Dict[str, Any]:
        portal_res = self.link_resolver.search(query, {"state": state, "category": category})
        adapter_meta = [
            {
                "provider": ad.provider_name,
                "status": ad.get_status(ad.provider_id),
            }
            for ad in self.adapters
        ]
        return {
            "query": query,
            "portals": portal_res["results"],
            "adapters": adapter_meta,
        }
