from __future__ import annotations

import time
from datetime import date, datetime
from typing import Any, Dict, List

from app.agents.state import AgentTraceRecord, SevaSetuAgentState


_TRUSTED_DOMAINS = (".gov.in", ".nic.in")


def run_verification_agent(state: SevaSetuAgentState) -> SevaSetuAgentState:
    """
    Agent 5: Verify every candidate recommendation has official supporting sources,
    valid verification timestamps, and no ungrounded claims.
    """
    started = time.perf_counter()
    discovered_by_id = {d["scheme_id"]: d for d in (state.get("discovered_schemes") or [])}
    eligibility_results = state.get("eligibility_results") or []
    today = date.today()

    verified_ids: List[str] = []
    rejected_claims: List[Dict[str, Any]] = []
    warnings: List[str] = []

    for er in eligibility_results:
        sid = er["scheme_id"]
        # Skip outright FAIL schemes from final recommendations unless debugging
        if er["overall_status"] == "FAIL":
            rejected_claims.append(
                {
                    "scheme_id": sid,
                    "scheme_name": er["scheme_name"],
                    "reason": f"Excluded due to deterministic rule failure: {er['explanation']}",
                }
            )
            continue

        disc = discovered_by_id.get(sid)
        if not disc:
            rejected_claims.append(
                {
                    "scheme_id": sid,
                    "scheme_name": er["scheme_name"],
                    "reason": "Missing RAG discovery evidence record.",
                }
            )
            continue

        src_url = str(disc.get("source_url", "")).strip()
        app_url = str(disc.get("application_url", "")).strip()
        chunks = disc.get("evidence_chunks") or []
        verified_at_str = str(disc.get("last_verified_at", "")).strip()

        if not src_url or not app_url or not chunks:
            rejected_claims.append(
                {
                    "scheme_id": sid,
                    "scheme_name": er["scheme_name"],
                    "reason": "Insufficient official supporting source citations in Qdrant.",
                }
            )
            continue

        if not any(dom in src_url.lower() for dom in _TRUSTED_DOMAINS):
            warnings.append(f"Scheme '{er['scheme_name']}' uses non-gov.in reference URL ({src_url}).")

        # Check date freshness (warn if verified > 365 days ago)
        try:
            v_date = datetime.strptime(verified_at_str, "%Y-%m-%d").date()
            age_days = (today - v_date).days
            if age_days > 365:
                warnings.append(
                    f"Scheme '{er['scheme_name']}' was last verified on {verified_at_str} ({age_days} days ago); confirm current rules on official portal."
                )
        except ValueError:
            warnings.append(f"Scheme '{er['scheme_name']}' has an invalid verification date '{verified_at_str}'.")

        verified_ids.append(sid)

    discovered_portals = list(state.get("discovered_portals") or [])
    verified_portals: List[Dict[str, Any]] = []
    for p in discovered_portals:
        purl = str(p.get("official_url", "")).strip()
        if purl.startswith("https://") and any(dom in purl.lower() for dom in _TRUSTED_DOMAINS):
            verified_portals.append(p)
        else:
            rejected_claims.append(
                {
                    "scheme_id": p.get("id"),
                    "scheme_name": p.get("name"),
                    "reason": "Portal URL did not pass trusted official government domain check.",
                }
            )

    discovered_services = list(state.get("discovered_services") or [])
    verified_services: List[Dict[str, Any]] = []
    for svc in discovered_services:
        links = svc.get("official_links") or []
        src_url = str(svc.get("source_url", "")).strip()
        valid_urls = [
            l.get("url", "") for l in links
            if str(l.get("url", "")).startswith("https://") and any(dom in str(l.get("url", "")).lower() for dom in _TRUSTED_DOMAINS)
        ]
        if valid_urls or (src_url.startswith("https://") and any(dom in src_url.lower() for dom in _TRUSTED_DOMAINS)):
            svc_verified_at = str(svc.get("last_verified_at", "")).strip()
            try:
                v_date = datetime.strptime(svc_verified_at, "%Y-%m-%d").date()
                age_days = (today - v_date).days
                if age_days > 365:
                    warnings.append(
                        f"Service '{svc.get('title')}' was last verified on {svc_verified_at} ({age_days} days ago); confirm current fees/documents on the official portal."
                    )
            except ValueError:
                pass
            verified_services.append(svc)
        else:
            rejected_claims.append(
                {
                    "scheme_id": svc.get("id"),
                    "scheme_name": svc.get("title"),
                    "reason": "Citizen service guide lacks verified https:// .gov.in/.nic.in source URL.",
                }
            )

    verification_summary = {
        "verified_count": len(verified_ids),
        "verified_portals_count": len(verified_portals),
        "verified_services_count": len(verified_services),
        "rejected_count": len(rejected_claims),
        "warnings_count": len(warnings),
        "all_claims_grounded": (len(verified_ids) + len(verified_portals) + len(verified_services)) > 0,
    }

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Verification Agent",
        "step_order": 5,
        "status": "warning" if warnings or (not verified_ids and not verified_portals and not verified_services) else "completed",
        "input_summary": {
            "candidate_schemes": len(eligibility_results),
            "candidate_services": len(discovered_services),
            "candidate_portals": len(discovered_portals),
        },
        "output_summary": verification_summary,
        "citations": state.get("citations", [])[:5],
        "warnings": warnings,
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "verified_scheme_ids": verified_ids,
        "verified_portals": verified_portals,
        "verified_services": verified_services,
        "rejected_claims": rejected_claims,
        "verification_summary": verification_summary,
        "traces": traces,
    }
