from __future__ import annotations

import re
import time
from typing import Any, Dict, List

from app.agents.llm_provider import LLMOrchestratorClient
from app.agents.state import AgentTraceRecord, SevaSetuAgentState

_LANG_STRINGS = {
    "en": {
        "clarification_prefix": "To give you the most accurate government service information, please clarify:",
        "no_evidence": "No matching verified local service guide or scheme record was found in the SevaSetu knowledge base.",
        "disclaimer": (
            "Advisory Notice: SevaSetu AI provides guidance strictly from official Indian government portals. "
            "Final eligibility, fees, and approvals are determined solely by the competent government authority."
        ),
        "unsupported": (
            "**Direct Answer**\n"
            "I can only help with Indian government services, welfare schemes, Aadhaar/PAN/Voter ID/Driving Licence procedures, "
            "Ration Cards, Caste/Income Certificates, and official government portals.\n\n"
            "Please ask a government-service question or pick one of the common topics below."
        ),
    },
    "kn": {
        "clarification_prefix": "ನಿಮಗೆ ನಿಖರವಾದ ಸರ್ಕಾರಿ ಸೇವೆಯ ಮಾಹಿತಿಯನ್ನು ನೀಡಲು ದಯವಿಟ್ಟು ಈ ವಿವರಗಳನ್ನು ಸ್ಪಷ್ಟಪಡಿಸಿ:",
        "no_evidence": "ಸೇವಾಸೇತು ಜ್ಞಾನ ಕೋಶದಲ್ಲಿ ಈ ಪ್ರಶ್ನೆಗೆ ಹೊಂದುವ ಪರಿಶೀಲಿಸಿದ ಯೋಜನೆ ಅಥವಾ ಸೇವಾ ಮಾರ್ಗದರ್ಶಿ ಕಂಡುಬಂದಿಲ್ಲ.",
        "disclaimer": (
            "ಸೂಚನೆ: ಸೇವಾಸೇತು AI ಅಧಿಕೃತ ಭಾರತೀಯ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ಗಳ ಆಧಾರದ ಮೇಲೆ ಮಾತ್ರ ಮಾರ್ಗದರ್ಶನ ನೀಡುತ್ತದೆ. "
            "ಅಂತಿಮ ಅರ್ಹತೆ ಮತ್ತು ಅನುಮೋದನೆಯನ್ನು ಸಂಬಂಧಿಸಿದ ಸರ್ಕಾರಿ ಇಲಾಖೆಯೇ ನಿರ್ಧರಿಸುತ್ತದೆ."
        ),
        "unsupported": (
            "**ನೇರ ಉತ್ತರ (Direct Answer)**\n"
            "ನಾನು ಕೇವಲ ಭಾರತೀಯ ಸರ್ಕಾರಿ ಸೇವೆಗಳು, ಕಲ್ಯಾಣ ಯೋಜನೆಗಳು, ಆಧಾರ್/ಪ್ಯಾನ್/ವೋಟರ್ ಐಡಿ/ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್, "
            "ರೇಷನ್ ಕಾರ್ಡ್ ಮತ್ತು ಜಾತಿ/ಆದಾಯ ಪ್ರಮಾಣಪತ್ರಗಳ ಕುರಿತು ಮಾತ್ರ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ.\n\n"
            "ದಯವಿಟ್ಟು ಸರ್ಕಾರಿ ಸೇವೆ ಅಥವಾ ಯೋಜನೆಗೆ ಸಂಬಂಧಿಸಿದ ಪ್ರಶ್ನೆಯನ್ನು ಕೇಳಿ."
        ),
    },
    "hi": {
        "clarification_prefix": "आपको सटीक सरकारी सेवा जानकारी देने के लिए कृपया यह जानकारी स्पष्ट करें:",
        "no_evidence": "सेवासेतु ज्ञान आधार में इस प्रश्न से मेल खाने वाली सत्यापित सरकारी योजना या सेवा मार्गदर्शिका नहीं मिली।",
        "disclaimer": (
            "सूचना: सेवासेतु AI केवल आधिकारिक भारतीय सरकारी पोर्टलों के आधार पर मार्गदर्शन प्रदान करता है। "
            "अंतिम पात्रता, शुल्क और स्वीकृति का निर्णय संबंधित सरकारी विभाग द्वारा ही किया जाता है।"
        ),
        "unsupported": (
            "**सीधा उत्तर (Direct Answer)**\n"
            "मैं केवल भारतीय सरकारी सेवाओं, कल्याणकारी योजनाओं, आधार/पैन/वोटर आईडी/ड्राइविंग लाइसेंस, "
            "राशन कार्ड, जाति/आय प्रमाण पत्र और आधिकारिक पोर्टलों से जुड़े प्रश्नों में ही सहायता कर सकता हूँ।\n\n"
            "कृपया किसी सरकारी सेवा या योजना से संबंधित प्रश्न पूछें।"
        ),
    },
}


def _split_application_steps(raw_process: str | None) -> List[str]:
    if not raw_process:
        return []
    parts = [p.strip() for p in re.split(r"\n+|;\s*", raw_process) if p.strip()]
    return parts[:6]


def run_guidance_agent(state: SevaSetuAgentState) -> SevaSetuAgentState:
    """Agent 6: Format grounded, plain-language citizen guidance with verified official links and disclaimers."""
    started = time.perf_counter()
    lang = state.get("language", "en")
    lang_strings = _LANG_STRINGS.get(lang, _LANG_STRINGS["en"])
    needs_clarification = bool(state.get("needs_clarification"))
    unsupported_request = bool(state.get("unsupported_request"))
    follow_ups = list(state.get("follow_up_questions") or [])
    quick_replies = list(state.get("quick_replies") or [])
    profile = state.get("extracted_profile") or {}
    provider = state.get("llm_provider_used", "deterministic-nlp-fallback")
    follow_up_focus = state.get("follow_up_focus")

    if unsupported_request:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        trace: AgentTraceRecord = {
            "agent_name": "Guidance Agent",
            "step_order": 6,
            "status": "completed",
            "input_summary": {"mode": "unsupported_scope_guard"},
            "output_summary": {"recommendations_count": 0, "quick_replies": quick_replies},
            "citations": [],
            "warnings": [],
            "execution_time_ms": elapsed_ms,
        }
        traces = list(state.get("traces") or [])
        traces.append(trace)
        return {
            "final_recommendations": [],
            "connected_portals": [],
            "service_guides": [],
            "quick_replies": quick_replies,
            "roadmap_summary": lang_strings["unsupported"],
            "uncertainties": [lang_strings["disclaimer"]],
            "traces": traces,
        }

    if needs_clarification:
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        if len(follow_ups) == 1 and "\n" in follow_ups[0]:
            summary = follow_ups[0]
        else:
            summary = lang_strings["clarification_prefix"] + "\n" + "\n".join(f"- {q}" for q in follow_ups)

        trace = {
            "agent_name": "Guidance Agent",
            "step_order": 6,
            "status": "completed",
            "input_summary": {"mode": "clarification", "questions_count": len(follow_ups)},
            "output_summary": {"recommendations_count": 0, "quick_replies": quick_replies},
            "citations": [],
            "warnings": [],
            "execution_time_ms": elapsed_ms,
        }
        traces = list(state.get("traces") or [])
        traces.append(trace)
        return {
            "final_recommendations": [],
            "connected_portals": [],
            "service_guides": [],
            "quick_replies": quick_replies,
            "roadmap_summary": summary,
            "uncertainties": follow_ups,
            "traces": traces,
        }

    discovered_by_id = {d["scheme_id"]: d for d in (state.get("discovered_schemes") or [])}
    eligibility_by_id = {e["scheme_id"]: e for e in (state.get("eligibility_results") or [])}
    checklists = state.get("document_checklists") or {}
    verified_ids = list(state.get("verified_scheme_ids") or [])
    verified_portals = list(state.get("verified_portals") or [])
    verified_services = list(state.get("verified_services") or [])

    clean_services: List[Dict[str, Any]] = []
    for svc in verified_services:
        svc_clean = {k: v for k, v in svc.items() if k != "evidence_chunks"}
        clean_services.append(svc_clean)

    recommendations: List[Dict[str, Any]] = []
    uncertainties: List[str] = []

    for sid in verified_ids:
        disc = discovered_by_id.get(sid)
        er = eligibility_by_id.get(sid)
        if not disc or not er:
            continue
        doc_info = checklists.get(sid, {})
        passed = [c.get("description", "") for c in er.get("passed_conditions", []) if c.get("description")]
        failed = [c.get("description", "") for c in er.get("failed_conditions", []) if c.get("description")]
        unknown = [c.get("description", "") for c in er.get("unknown_conditions", []) if c.get("description")]

        if unknown:
            if lang == "kn":
                uncertainties.append(f"{disc['scheme_name']}: ಈ ವಿವರಗಳನ್ನು ದೃಢೀಕರಿಸಬೇಕಾಗಿದೆ — {'; '.join(unknown[:2])}")
            elif lang == "hi":
                uncertainties.append(f"{disc['scheme_name']}: इन विवरणों की पुष्टि आवश्यक है — {'; '.join(unknown[:2])}")
            else:
                uncertainties.append(f"{disc['scheme_name']}: needs confirmation of {'; '.join(unknown[:2])}")

        recommendations.append(
            {
                "scheme_id": sid,
                "scheme_name": disc["scheme_name"],
                "category": disc["category"],
                "government_level": disc["government_level"],
                "department": disc["department"],
                "eligibility_status": er["overall_status"],
                "benefits": disc["benefits"],
                "explanation": er["explanation"],
                "passed_conditions": passed,
                "failed_conditions": failed,
                "unknown_conditions": unknown,
                "required_documents": doc_info.get("required_documents", []),
                "missing_documents": doc_info.get("missing_documents", []),
                "application_steps": _split_application_steps(disc.get("application_process")),
                "application_url": disc["application_url"],
                "source_url": disc["source_url"],
                "last_verified_at": disc["last_verified_at"],
                "verification_flag": "verified",
            }
        )

    # Propagate any verification warnings (e.g., stale verification date > 365 days)
    for t in state.get("traces") or []:
        if t.get("agent_name") == "Verification Agent":
            for w in t.get("warnings") or []:
                if w not in uncertainties:
                    uncertainties.append(w)

    if not recommendations and not clean_services and not verified_portals:
        uncertainties.append(lang_strings["no_evidence"])
    elif not recommendations and not clean_services and verified_portals and profile.get("state"):
        st = profile["state"]
        if lang == "kn":
            uncertainties.append(
                f"{st} ರಾಜ್ಯದ ವಿವರವಾದ ಶುಲ್ಕ ಮತ್ತು ದಾಖಲೆ ನಿಯಮಗಳು ಸ್ಥಳೀಯವಾಗಿ ಕ್ಯಾಶ್ ಆಗಿಲ್ಲ; ಮೇಲಿನ ಅಧಿಕೃತ {st} ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ನಿಖರ ಮಾಹಿತಿಯನ್ನು ಪರಿಶೀಲಿಸಿ."
            )
        elif lang == "hi":
            uncertainties.append(
                f"{st} राज्य के विस्तृत शुल्क और दस्तावेज़ नियम स्थानीय रूप से कैश नहीं हैं; कृपया ऊपर दिए गए आधिकारिक {st} पोर्टल पर सटीक नियम देखें।"
            )
        else:
            uncertainties.append(
                f"Detailed fee/document workflows for {st} are not cached locally yet; "
                f"please confirm exact rules directly on the verified official {st} portal listed above."
            )

    uncertainties.append(lang_strings["disclaimer"])

    llm = LLMOrchestratorClient()
    roadmap_summary, final_provider = llm.synthesize_guidance_summary(
        language=lang,
        user_message=state.get("normalized_message") or state.get("user_message", ""),
        profile=profile,
        recommendations=recommendations,
        uncertainties=uncertainties,
        provider_hint=provider,
        connected_portals=verified_portals,
        service_guides=clean_services,
        follow_up_focus=follow_up_focus,
    )

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Guidance Agent",
        "step_order": 6,
        "status": "completed",
        "input_summary": {
            "verified_schemes": len(recommendations),
            "verified_services": len(clean_services),
            "verified_portals": len(verified_portals),
            "follow_up_focus": follow_up_focus,
        },
        "output_summary": {
            "final_recommendations": len(recommendations),
            "service_guides": len(clean_services),
            "connected_portals": len(verified_portals),
            "language": lang,
            "llm_provider_used": final_provider,
        },
        "citations": [],
        "warnings": uncertainties[:3],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "llm_provider_used": final_provider,
        "final_recommendations": recommendations,
        "connected_portals": verified_portals,
        "service_guides": clean_services,
        "quick_replies": quick_replies,
        "roadmap_summary": roadmap_summary,
        "uncertainties": uncertainties,
        "traces": traces,
    }
