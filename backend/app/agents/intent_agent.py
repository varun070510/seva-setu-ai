from __future__ import annotations

import re
import time
from typing import Any, Dict, List, Optional, Tuple

from app.agents.llm_provider import LLMOrchestratorClient, normalize_user_query
from app.agents.state import AgentTraceRecord, SevaSetuAgentState

# Required fields for general welfare scheme discovery (when no specific scheme/service is named)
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
    "general_discovery": ["state", "age", "occupation", "annual_income"],
}

_FOLLOWUP_QUESTIONS = {
    "en": {
        "state": "Which Indian state or Union Territory do you live in?",
        "age": "What is your age?",
        "occupation": "What is your occupation (for example: student, farmer, unemployed, senior citizen)?",
        "education": "What is your current education level or course (for example: Class 12, diploma, engineering, graduate)?",
        "annual_income": "What is your approximate annual household income in INR?",
        "gender": "Please share your gender if checking women-specific or targeted welfare schemes.",
        "area_type": "Do you live in a rural or urban area?",
    },
    "kn": {
        "state": "ನೀವು ಭಾರತದ ಯಾವ ರಾಜ್ಯ ಅಥವಾ ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶದಲ್ಲಿ ವಾಸಿಸುತ್ತೀರಿ?",
        "age": "ನಿಮ್ಮ ವಯಸ್ಸು ಎಷ್ಟು?",
        "occupation": "ನಿಮ್ಮ ವೃತ್ತಿ ಏನು (ಉದಾ: ವಿದ್ಯಾರ್ಥಿ, ರೈತ, ನಿರುದ್ಯೋಗಿ, ಹಿರಿಯ ನಾಗರಿಕ)?",
        "education": "ನಿಮ್ಮ ಪ್ರಸ್ತುತ ಶಿಕ್ಷಣ ಮಟ್ಟ ಅಥವಾ ಕೋರ್ಸ್ ಯಾವುದು (ಉದಾ: ಪಿಯುಸಿ, ಡಿಪ್ಲೊಮಾ, ಇಂಜಿನಿಯರಿಂಗ್, ಪದವಿ)?",
        "annual_income": "ನಿಮ್ಮ ಕುಟುಂಬದ ವಾರ್ಷಿಕ ಆದಾಯ ಎಷ್ಟು (ರೂಪಾಯಿಗಳಲ್ಲಿ)?",
        "gender": "ಮಹಿಳಾ ಕೇಂದ್ರಿತ ಯೋಜನೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ದಯವಿಟ್ಟು ನಿಮ್ಮ ಲಿಂಗವನ್ನು ತಿಳಿಸಿ.",
        "area_type": "ನೀವು ಗ್ರಾಮೀಣ ಅಥವಾ ನಗರ ಪ್ರದೇಶದಲ್ಲಿ ವಾಸಿಸುತ್ತೀರಾ?",
    },
    "hi": {
        "state": "आप भारत के किस राज्य या केंद्र शासित प्रदेश में रहते हैं?",
        "age": "आपकी आयु कितनी है?",
        "occupation": "आपका व्यवसाय क्या है (उदाहरण: छात्र, किसान, बेरोज़गार, वरिष्ठ नागरिक)?",
        "education": "आपकी वर्तमान शिक्षा या कोर्स क्या है (उदाहरण: 12वीं, डिप्लोमा, इंजीनियरिंग, स्नातक)?",
        "annual_income": "आपके परिवार की अनुमानित वार्षिक आय (रुपये में) कितनी है?",
        "gender": "महिला-केंद्रित योजनाओं की जांच के लिए कृपया अपना लिंग बताएं।",
        "area_type": "क्या आप ग्रामीण क्षेत्र में रहते हैं या शहरी क्षेत्र में?",
    },
}

_AADHAAR_CLARIFICATION = {
    "en": (
        "Which detail on your Aadhaar card do you want to update?\n"
        "Document requirements, charges, and whether you can apply online on myAadhaar or must visit an Aadhaar Seva Kendra depend on the update type:\n"
        "- Name Update\n"
        "- Address Update\n"
        "- Date of Birth Update\n"
        "- Gender Update\n"
        "- Mobile Number Update\n"
        "- Email Update\n"
        "- Photograph Update\n"
        "- Biometric Update"
    ),
    "kn": (
        "ನಿಮ್ಮ ಆಧಾರ್ ಕಾರ್ಡ್‌ನಲ್ಲಿ ಯಾವ ವಿವರವನ್ನು ನವೀಕರಿಸಲು (Update) ಬಯಸುತ್ತೀರಿ?\n"
        "ದಾಖಲೆಗಳು, ಶುಲ್ಕ ಮತ್ತು ಆನ್‌ಲೈನ್ (myAadhaar) ಅಥವಾ ಆಧಾರ್ ಸೇವಾ ಕೇಂದ್ರದ ಭೇಟಿ ಆಯ್ಕೆಯ ಪ್ರಕಾರ ಬದಲಾಗುತ್ತದೆ:\n"
        "- ಹೆಸರು (Name)\n- ವಿಳಾಸ (Address)\n- ಜನ್ಮ ದಿನಾಂಕ (Date of Birth)\n- ಲಿಂಗ (Gender)\n"
        "- ಮೊಬೈಲ್ ಸಂಖ್ಯೆ (Mobile Number)\n- ಇಮೇಲ್ (Email)\n- ಫೋಟೋ (Photograph)\n- ಬಯೋಮೆಟ್ರಿಕ್ (Biometrics)"
    ),
    "hi": (
        "आप अपने आधार कार्ड में कौन सा विवरण अपडेट करना चाहते हैं?\n"
        "आवश्यक दस्तावेज़, शुल्क और ऑनलाइन (myAadhaar) बनाम आधार सेवा केंद्र की प्रक्रिया अपडेट के प्रकार पर निर्भर करती है:\n"
        "- नाम (Name)\n- पता (Address)\n- जन्म तिथि (Date of Birth)\n- लिंग (Gender)\n"
        "- मोबाइल नंबर (Mobile Number)\n- ईमेल (Email)\n- फोटो (Photograph)\n- बायोमेट्रिक (Biometrics)"
    ),
}

_AADHAAR_QUICK_REPLIES_I18N = {
    "en": [
        "Address Update",
        "Mobile Number Update",
        "Name Update",
        "Date of Birth Update",
        "Gender Update",
        "Email Update",
        "Photograph Update",
        "Biometric Update",
    ],
    "kn": [
        "ವಿಳಾಸ (Address Update)",
        "ಮೊಬೈಲ್ ಸಂಖ್ಯೆ (Mobile Number Update)",
        "ಹೆಸರು (Name Update)",
        "ಜನ್ಮ ದಿನಾಂಕ (Date of Birth Update)",
        "ಲಿಂಗ (Gender Update)",
        "ಇಮೇಲ್ (Email Update)",
        "ಫೋಟೋ (Photograph Update)",
        "ಬಯೋಮೆಟ್ರಿಕ್ (Biometric Update)",
    ],
    "hi": [
        "पता (Address Update)",
        "मोबाइल नंबर (Mobile Number Update)",
        "नाम (Name Update)",
        "जन्म तिथि (Date of Birth Update)",
        "लिंग (Gender Update)",
        "ईमेल (Email Update)",
        "फोटो (Photograph Update)",
        "बायोमेट्रिक (Biometric Update)",
    ],
}

_UNSUPPORTED_QUICK_REPLIES_I18N = {
    "en": ["Update Aadhaar Address", "Find Scholarships", "Karnataka Caste Certificate", "Ration Card Documents"],
    "kn": ["ಆಧಾರ್ ವಿಳಾಸ ನವೀಕರಣ", "ವಿದ್ಯಾರ್ಥಿವೇತನ ಹುಡುಕಿ", "ಕರ್ನಾಟಕ ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ", "ರೇಷನ್ ಕಾರ್ಡ್ ದಾಖಲೆಗಳು"],
    "hi": ["आधार पता अपडेट", "छात्रवृत्ति खोजें", "कर्नाटक जाति प्रमाण पत्र", "राशन कार्ड दस्तावेज़"],
}

_SERVICE_CLARIFY_QUESTION_I18N = {
    "en": "Which government service or scheme are you asking about (for example: Aadhaar update, Karnataka Caste Certificate, Ration Card, PAN Card, or a specific scholarship/scheme)?",
    "kn": "ನೀವು ಯಾವ ಸರ್ಕಾರಿ ಸೇವೆ ಅಥವಾ ಯೋಜನೆಯ ಬಗ್ಗೆ ಕೇಳುತ್ತಿದ್ದೀರಿ (ಉದಾ: ಆಧಾರ್ ನವೀಕರಣ, ಕರ್ನಾಟಕ ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ, ರೇಷನ್ ಕಾರ್ಡ್, ಪ್ಯಾನ್ ಕಾರ್ಡ್, ಅಥವಾ ವಿದ್ಯಾರ್ಥಿವೇತನ)?",
    "hi": "आप किस सरकारी सेवा या योजना के बारे में पूछ रहे हैं (उदाहरण: आधार अपडेट, कर्नाटक जाति प्रमाण पत्र, राशन कार्ड, पैन कार्ड, या कोई छात्रवृत्ति/योजना)?",
}

_SCHEME_NAME_ALIASES: List[Tuple[str, str]] = [
    ("pm-kisan", "pm-kisan"),
    ("pmkisan", "pm-kisan"),
    ("kisan samman", "pm-kisan"),
    ("pmfby", "pmfby"),
    ("fasal bima", "pmfby"),
    ("kisan credit card", "kisan-credit-card"),
    ("kcc", "kisan-credit-card"),
    ("vidyasiri", "karnataka-vidyasiri-ssp"),
    ("central sector scheme of scholarship", "csss-pm-usp"),
    ("pm-usp", "csss-pm-usp"),
    ("csss", "csss-pm-usp"),
    ("pragati", "aicte-pragati"),
    ("pmkvy", "pmkvy-4"),
    ("kaushal vikas", "pmkvy-4"),
    ("naps", "naps"),
    ("pmegp", "pmegp"),
    ("yuva nidhi", "karnataka-yuva-nidhi"),
    ("ayushman bharat", "ab-pmjay"),
    ("pm-jay", "ab-pmjay"),
    ("pmjay", "ab-pmjay"),
    ("pmay-g", "pmay-g"),
    ("pmay gramin", "pmay-g"),
    ("pmay-u", "pmay-u"),
    ("pmay urban", "pmay-u"),
    ("awas yojana", "pmay-u"),
    ("ujjwala", "pmuy"),
    ("pmuy", "pmuy"),
    ("pmmvy", "pmmvy"),
    ("matru vandana", "pmmvy"),
    ("gruha lakshmi", "karnataka-gruha-lakshmi"),
    ("ignoaps", "ignoaps"),
    ("old age pension", "ignoaps"),
    ("rashtriya vayoshri", "rashtriya-vayoshri"),
    ("atal pension", "atal-pension-yojana"),
]

_NON_GOV_PATTERNS = [
    r"\bpython\b", r"\bjavascript\b", r"\bjava code\b", r"\bsort array\b", r"\bwrite code\b",
    r"\bcricket\b", r"\bipl\b", r"\bmovie\b", r"\brecipe\b", r"\bweather\b",
    r"\bstock price\b", r"\bcrypto\b", r"\bbitcoin\b", r"\bjoke\b", r"\bpoem\b",
    r"\bmath\b", r"\bintegral\b", r"\bsolve equation\b",
]

_GOV_SIGNAL_WORDS = [
    "aadhaar", "uidai", "myaadhaar", "scheme", "yojana", "scholarship", "pension",
    "ration", "caste certificate", "income certificate", "domicile", "nadakacheri",
    "sakala", "seva sindhu", "pan", "voter", "election", "epic", "driving", "licence",
    "license", "parivahan", "passport", "farmer", "kisan", "crop", "housing", "awas",
    "health", "ayushman", "ujjwala", "digilocker", "umang", "government", "gov",
    "status", "fee", "fees", "link", "portal", "eligible", "eligibility", "document",
    "certificate", "apply", "update", "karnataka", "kerala", "india", "vidyasiri",
    "gruha lakshmi", "yuva nidhi", "pragati", "pmkvy", "pmegp", "pmfby", "kcc",
    "ಆಧಾರ್", "ಯೋಜನೆ", "ವಿದ್ಯಾರ್ಥಿ", "ರೈತ", "ಜಾತಿ", "ಆದಾಯ", "ರೇಷನ್", "ಪಿಂಚಣಿ",
    "आधार", "योजना", "छात्रवृत्ति", "किसान", "जाति", "आय", "राशन", "पेंशन", "दस्तावेज़",
]

_ALL_INDIAN_STATES_LOWER = {
    "andhra pradesh", "arunachal pradesh", "assam", "bihar", "chhattisgarh", "goa",
    "gujarat", "haryana", "himachal pradesh", "jharkhand", "karnataka", "kerala",
    "madhya pradesh", "maharashtra", "manipur", "meghalaya", "mizoram", "nagaland",
    "odisha", "punjab", "rajasthan", "sikkim", "tamil nadu", "telangana", "tripura",
    "uttar pradesh", "uttarakhand", "west bengal", "delhi", "jammu and kashmir",
    "ladakh", "lakshadweep", "puducherry", "chandigarh",
}


def _detect_aadhaar_service_id(lowered: str) -> Optional[str]:
    if any(k in lowered for k in ["address", "residence", "shifting", "moved", "poa", "ವಿಳಾಸ", "पता"]):
        return "aadhaar-address-update"
    if any(k in lowered for k in ["mobile", "phone number", "mobile number", "phone", "ಮೊಬೈಲ್", "मोबाइल"]):
        return "aadhaar-mobile-update"
    if any(k in lowered for k in ["date of birth", "dob", "birth date", "birthdate", "ಜನ್ಮ", "जन्म"]):
        return "aadhaar-dob-update"
    if any(k in lowered for k in ["gender", "sex", "ಲಿಂಗ", "लिंग"]):
        return "aadhaar-gender-update"
    if any(k in lowered for k in ["email", "e-mail", "mail id", "ಇಮೇಲ್", "ईमेल"]):
        return "aadhaar-email-update"
    if any(k in lowered for k in ["photo", "photograph", "picture", "biometric", "fingerprint", "iris", "mbu", "ಫೋಟೋ", "ಬಯೋಮೆಟ್ರಿಕ್", "फोटो", "बायोमेट्रिक"]):
        return "aadhaar-photo-biometric-update"
    if any(k in lowered for k in ["name change", "name update", "my name", "spelling in name", "update name", "ಹೆಸರು", "नाम"]):
        return "aadhaar-name-update"
    if re.fullmatch(r"\s*name\s*", lowered):
        return "aadhaar-name-update"
    return None


def _detect_follow_up_focus(lowered: str) -> Optional[str]:
    if any(k in lowered for k in ["application status", "track status", "check status", "check my application", "track my application", "where to track", "status", "ಸ್ಥಿತಿ", "स्थिति"]):
        return "status"
    if any(k in lowered for k in ["application fee", "fees", "fee", "cost", "how much", "charges", "charge", "price", "ಶುಲ್ಕ", "शुल्क", "फीस"]):
        return "fee"
    if any(k in lowered for k in ["official link", "application link", "website link", "portal link", "apply link", "give me the link", "direct link", "url", "website", "ಲಿಂಕ್", "लिंक"]):
        return "link"
    if any(k in lowered for k in ["required documents", "what documents", "documents needed", "which documents", "ದಾಖಲೆ", "दस्तावेज़"]):
        return "documents"
    return None


def _detect_named_scheme(lowered: str) -> Optional[str]:
    for alias, scheme_id in _SCHEME_NAME_ALIASES:
        if re.search(rf"\b{re.escape(alias)}\b", lowered):
            return scheme_id
    return None


def _extract_history_context(history: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Read recent multi-turn context without hallucinating unrelated facts."""
    ctx: Dict[str, Any] = {
        "last_service_id": None,
        "last_scheme_id": None,
        "last_intent": None,
        "last_state": None,
        "awaiting_aadhaar_field": False,
    }
    for turn in reversed(history[-8:]):
        role = str(turn.get("role", ""))
        content = str(turn.get("content", ""))
        content_norm = normalize_user_query(content).lower()
        payload = turn.get("structured_payload") or {}

        if not ctx["last_intent"] and payload.get("intent"):
            ctx["last_intent"] = payload.get("intent")

        if role == "assistant" and not ctx["awaiting_aadhaar_field"]:
            if payload.get("needs_clarification") and (
                payload.get("intent") == "aadhaar_service"
                or "which detail on your aadhaar" in content_norm
                or "ಆಧಾರ್ ಕಾರ್ಡ್‌ನಲ್ಲಿ" in content
                or "आधार कार्ड में" in content
            ):
                ctx["awaiting_aadhaar_field"] = True

        if not ctx["last_service_id"]:
            guides = payload.get("service_guides") or []
            if guides and isinstance(guides[0], dict) and guides[0].get("id"):
                ctx["last_service_id"] = guides[0]["id"]
            elif role == "assistant":
                title_map = {
                    "aadhaar address update": "aadhaar-address-update",
                    "aadhaar name update": "aadhaar-name-update",
                    "aadhaar date of birth update": "aadhaar-dob-update",
                    "aadhaar gender update": "aadhaar-gender-update",
                    "aadhaar mobile number update": "aadhaar-mobile-update",
                    "aadhaar email id update": "aadhaar-email-update",
                    "aadhaar photograph": "aadhaar-photo-biometric-update",
                    "karnataka caste certificate": "karnataka-caste-certificate",
                    "karnataka income certificate": "karnataka-income-certificate",
                    "ration card": "ration-card-service",
                    "pan card": "pan-card-service",
                    "voter id": "voter-id-service",
                    "driving licence": "driving-licence-service",
                }
                for t_label, sid in title_map.items():
                    if t_label in content_norm:
                        ctx["last_service_id"] = sid
                        break
            else:
                aadhaar_match = _detect_aadhaar_service_id(content_norm)
                if aadhaar_match and ("aadhaar" in content_norm or ctx["awaiting_aadhaar_field"] or len(content_norm.split()) <= 4):
                    ctx["last_service_id"] = aadhaar_match
                elif "caste certificate" in content_norm and "karnataka" in content_norm:
                    ctx["last_service_id"] = "karnataka-caste-certificate"
                elif "income certificate" in content_norm and "karnataka" in content_norm:
                    ctx["last_service_id"] = "karnataka-income-certificate"
                elif "ration card" in content_norm:
                    ctx["last_service_id"] = "ration-card-service"
                elif re.search(r"\bpan\b|pan card", content_norm):
                    ctx["last_service_id"] = "pan-card-service"
                elif "voter id" in content_norm or "voters.eci.gov.in" in content_norm:
                    ctx["last_service_id"] = "voter-id-service"
                elif "driving licence" in content_norm or "parivahan" in content_norm:
                    ctx["last_service_id"] = "driving-licence-service"

        if not ctx["last_scheme_id"]:
            recs = payload.get("recommendations") or []
            if recs and isinstance(recs[0], dict) and recs[0].get("scheme_id"):
                ctx["last_scheme_id"] = recs[0]["scheme_id"]
            else:
                scheme_match = _detect_named_scheme(content_norm)
                if scheme_match:
                    ctx["last_scheme_id"] = scheme_match

        if not ctx["last_state"]:
            ext_profile = payload.get("extracted_profile") or {}
            if ext_profile.get("state"):
                ctx["last_state"] = ext_profile["state"]
            else:
                for st in _ALL_INDIAN_STATES_LOWER:
                    if st in content_norm:
                        ctx["last_state"] = st.title()
                        break
    return ctx


def run_intent_agent(state: SevaSetuAgentState) -> SevaSetuAgentState:
    """Agent 1: Understand exact user intent, multi-turn context, entities, and targeted clarification."""
    started = time.perf_counter()
    raw_message = state.get("user_message", "").strip()
    normalized_message = normalize_user_query(raw_message)
    lowered = normalized_message.lower()
    lang = state.get("language", "en")
    existing = dict(state.get("existing_profile") or {})
    history = list(state.get("conversation_history") or [])

    hist_ctx = _extract_history_context(history)
    llm = LLMOrchestratorClient()
    extracted, provider_used = llm.extract_intent_structured(normalized_message, existing)

    merged_profile: Dict[str, Any] = dict(existing)
    for field_name in (
        "age", "state", "district", "occupation", "education", "annual_income",
        "gender", "social_category", "area_type", "bpl_status", "owns_cultivable_land",
        "owns_pucca_house", "has_existing_lpg", "is_income_tax_payer", "class12_percentile",
    ):
        val = getattr(extracted, field_name)
        if val is not None:
            merged_profile[field_name] = val

    if not merged_profile.get("state") and hist_ctx.get("last_state"):
        merged_profile["state"] = hist_ctx["last_state"]

    intent = extracted.intent
    categories = list(extracted.target_categories or [])
    target_service_id: Optional[str] = None
    named_scheme_id: Optional[str] = _detect_named_scheme(lowered)
    follow_up_focus: Optional[str] = _detect_follow_up_focus(lowered)
    include_welfare_schemes = True
    needs_clarification = False
    unsupported_request = False
    missing: List[str] = []
    follow_ups: List[str] = []
    quick_replies: List[str] = []

    has_gov_signal = any(sig in lowered for sig in _GOV_SIGNAL_WORDS)
    looks_non_gov = any(re.search(pat, lowered) for pat in _NON_GOV_PATTERNS)

    # 1. Explicit Out-of-Scope / Unsupported Request check
    if unsupported_request := looks_non_gov and not has_gov_signal:
        unsupported_request = True
        intent = "unsupported_request"
        include_welfare_schemes = False
        quick_replies = list(_UNSUPPORTED_QUICK_REPLIES_I18N.get(lang, _UNSUPPORTED_QUICK_REPLIES_I18N["en"]))

    # 2. Aadhaar Service Disambiguation & All-8 Field Routing
    aadhaar_field_id = _detect_aadhaar_service_id(lowered)
    is_aadhaar_turn = (
        not unsupported_request
        and (
            "aadhaar" in lowered
            or "uidai" in lowered
            or "myaadhaar" in lowered
            or "ಆಧಾರ್" in raw_message
            or "आधार" in raw_message
            or (hist_ctx.get("awaiting_aadhaar_field") and aadhaar_field_id is not None)
            or (
                follow_up_focus in {"fee", "link", "status", "documents"}
                and str(hist_ctx.get("last_service_id") or "").startswith("aadhaar-")
            )
        )
    )

    if is_aadhaar_turn:
        intent = "aadhaar_service"
        categories = ["Citizen Services"]
        include_welfare_schemes = False

        if aadhaar_field_id:
            target_service_id = aadhaar_field_id
        elif str(hist_ctx.get("last_service_id") or "").startswith("aadhaar-") and follow_up_focus:
            target_service_id = hist_ctx["last_service_id"]
        elif follow_up_focus == "status" and not any(k in lowered for k in ["document", "update my"]):
            target_service_id = "aadhaar-address-update"
        else:
            # Ambiguous Aadhaar question ("What documents are required for Aadhaar updation?")
            needs_clarification = True
            missing = ["aadhaar_update_type"]
            follow_ups = [_AADHAAR_CLARIFICATION.get(lang, _AADHAAR_CLARIFICATION["en"])]
            quick_replies = list(_AADHAAR_QUICK_REPLIES_I18N.get(lang, _AADHAAR_QUICK_REPLIES_I18N["en"]))

    # 3. Specific Non-Aadhaar Citizen Services
    elif not unsupported_request and (
        "caste certificate" in lowered
        or "income certificate" in lowered
        or "domicile certificate" in lowered
        or "nadakacheri" in lowered
        or "sakala" in lowered
        or "ಜಾತಿ ಪ್ರಮಾಣಪತ್ರ" in raw_message
        or "ಆದಾಯ ಪ್ರಮಾಣಪತ್ರ" in raw_message
        or "जाति प्रमाण" in raw_message
        or "आय प्रमाण" in raw_message
    ):
        intent = "certificate_service"
        categories = ["Citizen Services", "Social welfare"]
        include_welfare_schemes = False
        citizen_state = str(merged_profile.get("state") or "").lower()
        if "caste certificate" in lowered or "ಜಾತಿ" in raw_message or "जाति" in raw_message:
            if not citizen_state or citizen_state == "karnataka":
                target_service_id = "karnataka-caste-certificate" if citizen_state == "karnataka" else None
                if not citizen_state:
                    needs_clarification = True
                    missing = ["state"]
                    follow_ups = [_FOLLOWUP_QUESTIONS.get(lang, _FOLLOWUP_QUESTIONS["en"])["state"]]
                    quick_replies = ["Karnataka", "Maharashtra", "Tamil Nadu", "Uttar Pradesh"]
        elif "income certificate" in lowered or "ಆದಾಯ" in raw_message or "आय" in raw_message:
            if citizen_state == "karnataka" or "nadakacheri" in lowered:
                target_service_id = "karnataka-income-certificate"
            elif not citizen_state:
                needs_clarification = True
                missing = ["state"]
                follow_ups = [_FOLLOWUP_QUESTIONS.get(lang, _FOLLOWUP_QUESTIONS["en"])["state"]]
                quick_replies = ["Karnataka", "Maharashtra", "Kerala", "Delhi"]

    elif not unsupported_request and any(k in lowered for k in ["ration card", "nfsa", "ahara", "ರೇಷನ್", "राशन"]):
        intent = "ration_card"
        categories = ["Citizen Services", "Social welfare"]
        target_service_id = "ration-card-service"
        include_welfare_schemes = False

    elif not unsupported_request and re.search(r"\bpan\b|pan card|e-pan", lowered):
        intent = "pan_card"
        categories = ["Citizen Services"]
        target_service_id = "pan-card-service"
        include_welfare_schemes = False

    elif not unsupported_request and any(k in lowered for k in ["voter id", "voter card", "epic", "form 6", "voters.eci"]):
        intent = "voter_id"
        categories = ["Citizen Services"]
        target_service_id = "voter-id-service"
        include_welfare_schemes = False

    elif not unsupported_request and any(k in lowered for k in ["driving licence", "driving license", "learner licence", "parivahan", "sarathi"]):
        intent = "driving_licence"
        categories = ["Citizen Services"]
        target_service_id = "driving-licence-service"
        include_welfare_schemes = False

    # 4. Pure Follow-Up Queries ("What is the application fee?", "Give me the official link", "How to check status?")
    elif not unsupported_request and follow_up_focus and not named_scheme_id and not any(
        w in lowered for w in ["scholarship", "farmer", "kisan", "pension", "housing", "awas", "ayushman", "scheme", "yojana"]
    ):
        last_svc = hist_ctx.get("last_service_id")
        last_sch = hist_ctx.get("last_scheme_id")
        if last_svc:
            target_service_id = last_svc
            intent = f"{follow_up_focus}_followup"
            include_welfare_schemes = False
        elif last_sch:
            named_scheme_id = last_sch
            intent = f"{follow_up_focus}_followup"
            include_welfare_schemes = True
        elif follow_up_focus == "status":
            target_service_id = "application-status-directory"
            intent = "status_check"
            include_welfare_schemes = False
        else:
            needs_clarification = True
            missing = ["service_name"]
            follow_ups = [_SERVICE_CLARIFY_QUESTION_I18N.get(lang, _SERVICE_CLARIFY_QUESTION_I18N["en"])]
            quick_replies = list(_UNSUPPORTED_QUICK_REPLIES_I18N.get(lang, _UNSUPPORTED_QUICK_REPLIES_I18N["en"]))

    # 5. Named Welfare Scheme Eligibility ("Am I eligible for PM-KISAN?")
    elif not unsupported_request and named_scheme_id:
        intent = "eligibility_check" if "eligib" in lowered else intent
        include_welfare_schemes = True
        needs_clarification = False

    # 6. General Welfare Scheme Discovery (preserve existing clarification routing!)
    elif not unsupported_request:
        if not has_gov_signal and not any(
            merged_profile.get(k) is not None for k in ("state", "age", "annual_income", "occupation", "education")
        ):
            unsupported_request = True
            intent = "unsupported_request"
            include_welfare_schemes = False
            quick_replies = list(_UNSUPPORTED_QUICK_REPLIES_I18N.get(lang, _UNSUPPORTED_QUICK_REPLIES_I18N["en"]))
        else:
            required_fields = _INTENT_REQUIRED_FIELDS.get(intent, _INTENT_REQUIRED_FIELDS["general_discovery"])
            missing = [f for f in required_fields if merged_profile.get(f) is None]
            q_bank = _FOLLOWUP_QUESTIONS.get(lang, _FOLLOWUP_QUESTIONS["en"])
            follow_ups = [q_bank[f] for f in missing if f in q_bank]

            has_profile_signal = any(
                merged_profile.get(k) is not None
                for k in ("state", "age", "annual_income", "occupation", "education")
            )
            needs_clarification = (not has_profile_signal) and len(missing) >= 2
            if needs_clarification and intent == "scholarship":
                quick_replies = {
                    "kn": [
                        "ನಾನು ಕರ್ನಾಟಕದ ಇಂಜಿನಿಯರಿಂಗ್ ವಿದ್ಯಾರ್ಥಿ, ವಾರ್ಷಿಕ ಆದಾಯ 1.5 ಲಕ್ಷ",
                        "ಕೇರಳದ ಕಾಲೇಜು ವಿದ್ಯಾರ್ಥಿ, ಕೇಂದ್ರ ವಿದ್ಯಾರ್ಥಿವೇತನ ಬೇಕು",
                    ],
                    "hi": [
                        "मैं कर्नाटक से इंजीनियरिंग छात्र हूँ, वार्षिक आय 1.5 लाख रुपये",
                        "केरल से कॉलेज छात्र, केंद्रीय छात्रवृत्ति चाहिए",
                    ],
                }.get(
                    lang,
                    [
                        "I am an engineering student in Karnataka with Rs 1.5 lakh income",
                        "College student in Kerala seeking Central scholarship",
                    ],
                )

    # Build structured retrieval query for Discovery Agent
    query_parts = [normalized_message]
    if target_service_id:
        query_parts.append(target_service_id.replace("-", " "))
    if named_scheme_id:
        query_parts.append(named_scheme_id.replace("-", " "))
    if merged_profile.get("state"):
        query_parts.append(f"state {merged_profile['state']}")
    if merged_profile.get("occupation"):
        query_parts.append(str(merged_profile["occupation"]))
    if merged_profile.get("education"):
        query_parts.append(str(merged_profile["education"]))
    if merged_profile.get("area_type"):
        query_parts.append(str(merged_profile["area_type"]))
    if categories:
        query_parts.extend(categories)

    elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
    trace: AgentTraceRecord = {
        "agent_name": "Intent Agent",
        "step_order": 1,
        "status": "completed",
        "input_summary": {
            "user_message": raw_message,
            "normalized_message": normalized_message,
            "language": lang,
            "history_turns": len(history),
            "existing_profile_keys": list(existing.keys()),
        },
        "output_summary": {
            "intent": intent,
            "target_service_id": target_service_id,
            "named_scheme_id": named_scheme_id,
            "follow_up_focus": follow_up_focus,
            "target_categories": categories,
            "extracted_profile": {k: v for k, v in merged_profile.items() if v is not None},
            "missing_information": missing,
            "needs_clarification": needs_clarification,
            "unsupported_request": unsupported_request,
            "llm_provider": provider_used,
        },
        "citations": [],
        "warnings": [],
        "execution_time_ms": elapsed_ms,
    }

    traces = list(state.get("traces") or [])
    traces.append(trace)

    return {
        "normalized_message": normalized_message,
        "llm_provider_used": provider_used,
        "intent": intent,
        "target_categories": categories,
        "target_service_id": target_service_id,
        "named_scheme_id": named_scheme_id,
        "follow_up_focus": follow_up_focus,
        "include_welfare_schemes": include_welfare_schemes,
        "extracted_profile": merged_profile,
        "missing_information": missing,
        "follow_up_questions": follow_ups,
        "quick_replies": quick_replies,
        "needs_clarification": needs_clarification,
        "unsupported_request": unsupported_request,
        "search_query": " ".join(query_parts),
        "traces": traces,
    }
