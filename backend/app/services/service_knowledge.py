from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any, Dict, List, Optional

from app.core.config import get_settings


@lru_cache
def load_citizen_services() -> List[Dict[str, Any]]:
    settings = get_settings()
    if not settings.citizen_services_data_path.exists():
        return []
    return json.loads(settings.citizen_services_data_path.read_text(encoding="utf-8"))


@lru_cache
def load_citizen_services_i18n() -> Dict[str, Dict[str, Any]]:
    settings = get_settings()
    i18n_path = settings.citizen_services_data_path.parent / "citizen_services_i18n.json"
    if not i18n_path.exists():
        return {}
    return json.loads(i18n_path.read_text(encoding="utf-8"))


def localize_citizen_service(svc: Dict[str, Any], language: str = "en") -> Dict[str, Any]:
    """Return a shallow localized copy of a citizen service guide when language is kn or hi."""
    if language not in {"kn", "hi"}:
        return dict(svc)
    i18n = load_citizen_services_i18n().get(svc.get("id", ""), {}).get(language)
    if not i18n:
        return dict(svc)
    out = dict(svc)
    for k in (
        "title",
        "department",
        "jurisdiction",
        "direct_answer",
        "required_documents",
        "steps",
        "eligibility_conditions",
        "fees_and_timeline",
        "status_check_guide",
        "notes",
    ):
        if k in i18n:
            out[k] = i18n[k]
    return out


def get_citizen_service_by_id(service_id: str) -> Optional[Dict[str, Any]]:
    for svc in load_citizen_services():
        if svc["id"] == service_id:
            return svc
    return None


def match_citizen_services(
    query: str,
    target_service_id: Optional[str] = None,
    state: Optional[str] = None,
    limit: int = 3,
) -> List[Dict[str, Any]]:
    """Retrieve matching official citizen-service records dynamically from citizen_services.json."""
    services = load_citizen_services()
    if target_service_id:
        exact = get_citizen_service_by_id(target_service_id)
        if exact:
            return [exact]

    q_lower = query.lower()
    tokens = set(re.findall(r"[a-z0-9]{2,}", q_lower))
    state_lower = (state or "").strip().lower()

    scored: List[tuple[float, Dict[str, Any]]] = []
    for svc in services:
        score = 0.0
        for kw in svc.get("keywords", []):
            if kw in q_lower:
                score += 3.0 if " " in kw else 1.8

        hay = f"{svc['title']} {svc['department']} {svc['direct_answer']}".lower()
        for tok in tokens:
            if tok in hay:
                score += 0.6

        jur = str(svc.get("jurisdiction", "All India")).lower()
        if state_lower and state_lower in jur:
            score += 2.5
        elif state_lower and "karnataka" in jur and state_lower != "karnataka":
            score -= 2.0

        # Require strong keyword alignment to avoid irrelevant matches
        if score >= 2.5:
            scored.append((score, svc))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [item[1] for item in scored[:limit]]
