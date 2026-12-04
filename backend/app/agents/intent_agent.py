from __future__ import annotations

import time
from typing import Any, Dict, List

from app.agents.llm_provider import LLMOrchestratorClient
from app.agents.state import AgentTraceRecord, SevaSetuAgentState
from app.services.eligibility_engine import normalize_profile_dict
from app.services.translation_service import get_language_strings

_INTENT_REQUIRED_FIELDS = {
    "scholarship": ["state", "education", "annual_income"],
    "agriculture": ["state", "occupation"],
    "employment": ["state", "age", "education"],
    "skill_development": ["age", "education"],
    "healthcare": ["age", "state"],
    "housing": ["state", "annual_income", "area_type"],
    "women_welfare": ["state", "gender", "age"],
    "senior_citizen": ["age", "state", "annual_income"],
    "financial_assistance": ["state", "age"],
    "citizen_service": ["state"],
    "general_discovery": ["state", "age", "occupation", "annual_income"],
}

_FOLLOWUP_QUESTIONS = {
    "en": {
        "state": "Which Indian state or union territory do you reside in?",
        "education": "What course or highest educational qualification are you pursuing or completed (e.g., engineering, graduate, diploma, 12th)?",
        "annual_income": "What is your approximate annual household income (in ₹)?",
        "age": "What is your current age?",
        "occupation": "What is your current occupation or situation (e.g., student, farmer, unemployed graduate, homemaker, retired)?",
        "area_type": "Do you reside in an urban town/city or a rural village?",
        "gender": "Please share your gender if you are exploring women- or girl-specific schemes.",
    },
    "kn": {
        "state": "ನೀವು ಯಾವ ರಾಜ್ಯ ಅಥವಾ ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶದಲ್ಲಿ ವಾಸಿಸುತ್ತಿದ್ದೀರಿ?",
        "education": "ನೀವು ಯಾವ ಕೋರ್ಸ್ ಅಥವಾ ಶಿಕ್ಷಣವನ್ನು ಓದುತ್ತಿದ್ದೀರಿ / ಪೂರ್ಣಗೊಳಿಸಿದ್ದೀರಿ?",
        "annual_income": "ನಿಮ್ಮ ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ (₹) ಎಷ್ಟು?",
        "age": "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ವಯಸ್ಸು ಎಷ್ಟು?",
        "occupation": "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ವೃತ್ತಿ ಅಥವಾ ಪರಿಸ್ಥಿತಿ ಏನು (ವಿದ್ಯಾರ್ಥಿ, ರೈತ, ನಿರುದ್ಯೋಗಿ, ಗೃಹಿಣಿ)?",
        "area_type": "ನೀವು ನಗರ ಪ್ರದೇಶದಲ್ಲಿ ವಾಸಿಸುತ್ತಿದ್ದೀರಾ ಅಥವಾ ಗ್ರಾಮೀಣ ಪ್ರದೇಶದಲ್ಲಿ ವಾಸಿಸುತ್ತಿದ್ದೀರಾ?",
        "gender": "ಮಹಿಳಾ ವಿಶೇಷ ಯೋಜನೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ನಿಮ್ಮ ಲಿಂಗವನ್ನು ದಯವಿಟ್ಟು ತಿಳಿಸಿ.",
    },
    "hi": {
        "state": "आप भारत के किस राज्य या केंद्र शासित प्रदेश में रहते हैं?",
        "education": "आप वर्तमान में कौन सा पाठ्यक्रम पढ़ रहे हैं या आपकी उच्चतम शिक्षा क्या है?",
        "annual_income": "आपके परिवार की अनुमानित वार्षिक आय (₹ में) कितनी है?",
        "age": "आपकी वर्तमान आयु क्या है?",
        "occupation": "आपका वर्तमान व्यवसाय या स्थिति क्या है (छात्र, किसान, बेरोजगार, गृहिणी, वरिष्ठ नागरिक)?",
        "area_type": "क्या आप शहरी क्षेत्र में रहते हैं या ग्रामीण क्षेत्र में?",
        "gender": "यदि आप महिला-केंद्रित योजनाएँ देख रहे हैं तो कृपया अपना लिंग साझा करें।",
    },
}


def run_intent_agent(state: SevaSetuAgentState) -> SevaSetuAgentState:
    """Agent 1: Extract structured citizen profile, service intent, and missing fields."""
    started = time.perf_counter()
    message = state.get("user_message", "").strip()
    lang = state.get("language", "en")
    existing = dict(state.get("existing_profile") or {})

    llm = LLMOrchestratorClient()
    extracted, provider_used = llm.extract_intent_structured(message, existing)

    # Merge explicit newly extracted fields on top of existing profile without fabricating unknowns
    merged_profile: Dict[str, Any] = dict(existing)
    extracted_dict = extracted.model_dump()
    for field in [
        "age", "state", "district", "occupation", "education", "annual_income",
        "gender", "social_category", "area_type", "bpl_status", "owns_cultivable_land",
        "owns_pucca_house", "has_existing_lpg", "is_income_tax_payer", "class12_percentile",
    ]:
        val = extracted_dict.get(field)
        if val is not None:
            merged_profile[field] = val

    merged_profile = normalize_profile_dict(merged_profile)

    intent = extracted.intent
    required_fields = _INTENT_REQUIRED_FIELDS.get(intent, _INTENT_REQUIRED_FIELDS["general_discovery"])
    missing = [f for f in required_fields if merged_profile.get(f) is None]

    q_bank = _FOLLOWUP_QUESTIONS.get(lang, _FOLLOWUP_QUESTIONS["en"])
    follow_ups = [q_bank[f] for f in missing if f in q_bank]

    # Clarification mode ONLY when citizen gave minimal context (e.g. "I need a scholarship")
    # and we don't have enough profile context to search accurately yet.
    has_profile_signal = any(
        merged_profile.get(k) is not None
        for k in ("state", "age", "annual_income", "occupation", "education")
    )
    needs_clarification = (not has_profile_signal) and len(missing) >= 2

    # Build enriched semantic search query for Discovery Agent
    query_parts = [message]
    if merged_profile.get("state"):
        query_parts.append(str(merged_profile["state"]))
    if merged_profile.get("education"):
        query_parts.append(str(merged_profile["education"]))
    if merged_profile.get("occupation"):
        query_parts.append(str(merged_profile["occupation"]))
    if extracted.target_categories:
        query_parts.extend(extracted.target_categories)

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    lang_strings = get_language_strings(lang)

    trace: AgentTraceRecord = {
        "agent_name": "Intent Agent",
        "step_order": 1,
        "status": "warning" if needs_clarification else "completed",
        "input_summary": {
            "user_message_length": len(message),
            "language": lang,
            "had_existing_profile": bool(existing),
        },
        "output_summary": {
            "intent": intent,
            "target_categories": extracted.target_categories,
            "extracted_fields": {k: v for k, v in merged_profile.items() if v is not None},
            "missing_information": missing,
            "needs_clarification": needs_clarification,
            "llm_provider": provider_used,
        },
        "citations": [],
        "warnings": [lang_strings["clarification_prefix"]] if needs_clarification else [],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "llm_provider_used": provider_used,
        "intent": intent,
        "target_categories": extracted.target_categories,
        "extracted_profile": merged_profile,
        "missing_information": missing,
        "follow_up_questions": follow_ups,
        "needs_clarification": needs_clarification,
        "search_query": " ".join(query_parts),
        "traces": traces,
    }
