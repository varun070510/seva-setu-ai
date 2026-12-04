from __future__ import annotations

import base64
from typing import Any, Dict

import httpx

from app.core.config import get_settings

# Extensible multilingual translation layer (English, Kannada, Hindi)
# Used for system notices, follow-up headers, and deterministic multilingual fallback responses.
LANGUAGE_META: Dict[str, Dict[str, str]] = {
    "en": {
        "name": "English",
        "native_name": "English",
        "clarification_prefix": "To match you with accurate government schemes, please share a few missing details:",
        "roadmap_header": "Personalized Citizen Service Roadmap",
        "disclaimer": "Note: Eligibility checks are advisory based on published guidelines. Official approval and document verification happen only on the respective government portal.",
        "no_evidence": "I could not find sufficient verified official scheme records in the knowledge base for that specific query.",
    },
    "kn": {
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "clarification_prefix": "ನಿಮಗೆ ಸೂಕ್ತವಾದ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ಹುಡುಕಲು ದಯವಿಟ್ಟು ಈ ಕೆಳಗಿನ ಮಾಹಿತಿಯನ್ನು ಹಂಚಿಕೊಳ್ಳಿ:",
        "roadmap_header": "ವೈಯಕ್ತಿಕ ನಾಗರಿಕ ಸೇವಾ ಮಾರ್ಗಸೂಚಿ",
        "disclaimer": "ಸೂಚನೆ: ಈ ಅರ್ಹತಾ ಪರಿಶೀಲನೆಯು ಪ್ರಕಟಿತ ಮಾರ್ಗಸೂಚಿಗಳ ಆಧಾರದ ಮೇಲೆ ಸಲಹಾತ್ಮಕವಾಗಿದೆ. ಅಧಿಕೃತ ಅನುಮೋದನೆಯು ಸಂಬಂಧಿತ ಸರ್ಕಾರಿ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಮಾತ್ರ ನಡೆಯುತ್ತದೆ.",
        "no_evidence": "ಈ ನಿರ್ದಿಷ್ಟ ಪ್ರಶ್ನೆಗೆ ಪರಿಶೀಲಿತ ಸರ್ಕಾರಿ ಯೋಜನಾ ದಾಖಲೆಗಳು ಜ್ಞಾನಕೋಶದಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ.",
    },
    "hi": {
        "name": "Hindi",
        "native_name": "हिन्दी",
        "clarification_prefix": "आपके लिए सटीक सरकारी योजनाएँ खोजने हेतु कृपया नीचे दी गई जानकारी साझा करें:",
        "roadmap_header": "व्यक्तिगत नागरिक सेवा रोडमैप",
        "disclaimer": "नोट: यह पात्रता जांच प्रकाशित दिशानिर्देशों पर आधारित सलाह मात्र है। आधिकारिक स्वीकृति और दस्तावेज़ सत्यापन केवल संबंधित सरकारी पोर्टल पर ही होता है।",
        "no_evidence": "इस विशिष्ट प्रश्न के लिए ज्ञान आधार में पर्याप्त सत्यापित सरकारी योजना रिकॉर्ड उपलब्ध नहीं हैं।",
    },
}


def get_language_strings(lang: str) -> Dict[str, str]:
    return LANGUAGE_META.get(lang, LANGUAGE_META["en"])


def get_bhashini_status() -> Dict[str, Any]:
    """Return honest status of optional BHASHINI voice/translation integration."""
    settings = get_settings()
    if settings.bhashini_configured:
        return {
            "provider": "BHASHINI (ULCA)",
            "configured": True,
            "voice_asr_available": True,
            "translation_available": True,
            "supported_languages": ["en", "kn", "hi"],
            "message": "BHASHINI credentials configured.",
        }
    return {
        "provider": "BHASHINI (ULCA) - Optional Integration",
        "configured": False,
        "voice_asr_available": False,
        "browser_voice_fallback": True,
        "translation_available": True,
        "supported_languages": ["en", "kn", "hi"],
        "message": (
            "Multilingual text & browser Web Speech voice interface (English, Kannada, Hindi) are active. "
            "Server-side BHASHINI ASR requires BHASHINI_USER_ID and BHASHINI_API_KEY in .env (not simulated)."
        ),
    }


async def transcribe_with_bhashini(audio_bytes: bytes, language: str = "en") -> str:
    """
    Transcribe recorded audio using the official BHASHINI ULCA pipeline API.
    Raises RuntimeError if BHASHINI credentials are unconfigured or upstream fails.
    """
    settings = get_settings()
    if not settings.bhashini_configured:
        raise RuntimeError(
            "BHASHINI API credentials are not configured in .env (BHASHINI_USER_ID / BHASHINI_API_KEY)."
        )

    lang_code = language if language in {"en", "kn", "hi"} else "en"
    encoded_audio = base64.b64encode(audio_bytes).decode("ascii")

    pipeline_payload = {
        "pipelineTasks": [
            {
                "taskType": "asr",
                "config": {"language": {"sourceLanguage": lang_code}},
            }
        ],
        "pipelineRequestConfig": {
            "pipelineId": settings.BHASHINI_PIPELINE_ID or "64392f96daac500b55c543cd"
        },
    }

    async with httpx.AsyncClient(timeout=20.0) as client:
        cfg_resp = await client.post(
            "https://meity-auth.ulcacontrib.org/ulca/apis/v0/model/getModelsPipeline",
            headers={
                "userID": settings.BHASHINI_USER_ID,
                "ulcaApiKey": settings.BHASHINI_API_KEY,
            },
            json=pipeline_payload,
        )
        cfg_resp.raise_for_status()
        cfg_data = cfg_resp.json()

        endpoint = cfg_data["pipelineInferenceAPIEndPoint"]["callbackUrl"]
        auth_header = cfg_data["pipelineInferenceAPIEndPoint"]["inferenceApiKey"]["name"]
        auth_value = (
            settings.BHASHINI_INFERENCE_API_KEY
            or cfg_data["pipelineInferenceAPIEndPoint"]["inferenceApiKey"]["value"]
        )
        service_id = cfg_data["pipelineResponseConfig"][0]["config"][0]["serviceId"]

        compute_payload = {
            "pipelineTasks": [
                {
                    "taskType": "asr",
                    "config": {
                        "language": {"sourceLanguage": lang_code},
                        "serviceId": service_id,
                        "audioFormat": "webm",
                        "samplingRate": 16000,
                    },
                }
            ],
            "inputData": {"audio": [{"audioContent": encoded_audio}]},
        }
        inf_resp = await client.post(
            endpoint,
            headers={auth_header: auth_value},
            json=compute_payload,
        )
        inf_resp.raise_for_status()
        inf_data = inf_resp.json()
        return str(inf_data["pipelineResponse"][0]["output"][0]["source"]).strip()
