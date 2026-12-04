from __future__ import annotations

import hashlib
import math
import re
from typing import List, Tuple

from app.core.config import get_settings

# Multilingual keyword bridges (Kannada & Hindi -> English domain anchors)
# Ensures cross-lingual semantic retrieval in Qdrant even without external embedding API keys.
_MULTILINGUAL_BRIDGES = {
    # Scholarship / Education
    "ವಿದ್ಯಾರ್ಥಿ": "student scholarship education",
    "ವಿದ್ಯಾರ್ಥಿವೇತನ": "scholarship education student",
    "ಶಿಕ್ಷಣ": "education college engineering",
    "ಇಂಜಿನಿಯರಿಂಗ್": "engineering technical degree",
    "छात्रवृत्ति": "scholarship education student",
    "शिक्षा": "education college degree",
    "इंजीनियरिंग": "engineering technical student",
    "विद्यार्थी": "student scholarship",
    # Agriculture / Farmer
    "ರೈತ": "farmer agriculture crop land kisan",
    "ಕೃಷಿ": "agriculture farmer crop insurance credit",
    "ಬೆಳೆ": "crop insurance pmfby agriculture",
    "किसान": "farmer agriculture kisan land crop",
    "कृषि": "agriculture farmer crop",
    "फसल": "crop insurance pmfby",
    # Employment / Skill
    "ಉದ್ಯೋಗ": "employment job skill apprenticeship",
    "ಕೌಶಲ್ಯ": "skill development training pmkvy",
    "ನಿರುದ್ಯೋಗ": "unemployed graduate yuva nidhi",
    "रोजगार": "employment job business pmegp",
    "कौशल": "skill development training pmkvy",
    "बेरोजगार": "unemployed graduate",
    # Healthcare / Housing / Women / Senior
    "ಆರೋಗ್ಯ": "healthcare hospital medical ayushman",
    "ಮನೆ": "housing home pucca pmay",
    "ಮಹಿಳೆ": "women mother maternity lpg ujjwala",
    "ಪಿಂಚಣಿ": "pension senior citizen old age",
    "ಹಿರಿಯ": "senior citizen old age pension",
    "स्वास्थ्य": "healthcare hospital medical ayushman",
    "आवास": "housing home pmay",
    "मकान": "housing home pucca",
    "महिला": "women maternity lpg ujjwala",
    "पेंशन": "pension senior citizen old age",
    "वरिष्ठ": "senior citizen old age 60",
    "वृद्धावस्था": "old age pension senior citizen",
    "कर्नाटक": "karnataka state",
    "ಕರ್ನಾಟಕ": "karnataka state",
    "आय": "income annual",
    "ಆದಾಯ": "income annual",
}

_LOCAL_DIM = 384


def _expand_multilingual_concepts(text: str) -> str:
    lowered = text.lower()
    expansions: List[str] = [lowered]
    for token, eng_bridge in _MULTILINGUAL_BRIDGES.items():
        if token in lowered:
            expansions.append(eng_bridge)
    return " ".join(expansions)


def local_multilingual_embed(text: str, dim: int = _LOCAL_DIM) -> List[float]:
    """
    Deterministic, zero-dependency multilingual embedding vector (384-d) using
    concept bridging + word unigrams/bigrams + character n-gram feature hashing.
    """
    expanded = _expand_multilingual_concepts(text)
    vec = [0.0] * dim

    words = re.findall(r"[\w\u0900-\u097F\u0C80-\u0CFF]+", expanded)
    features: List[Tuple[str, float]] = []
    for i, w in enumerate(words):
        features.append((f"w:{w}", 2.0))
        if i + 1 < len(words):
            features.append((f"bg:{w}_{words[i+1]}", 1.5))
        padded = f"^{w}$"
        for n in (3, 4):
            if len(padded) >= n:
                for k in range(len(padded) - n + 1):
                    features.append((f"c{n}:{padded[k:k+n]}", 0.6))

    for feat, weight in features:
        digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % dim
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class EmbeddingProvider:
    """Selects Gemini embeddings when API key is available, else local multilingual embedder."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self.provider_name = "local-multilingual-hash"
        self.dimension = _LOCAL_DIM
        self._genai_client = None

        if self.settings.GEMINI_API_KEY:
            try:
                from google import genai

                self._genai_client = genai.Client(api_key=self.settings.GEMINI_API_KEY)
                self.provider_name = f"gemini:{self.settings.GEMINI_EMBEDDING_MODEL}"
                self.dimension = 768
            except Exception:
                self._genai_client = None

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []
        if self._genai_client is not None:
            try:
                response = self._genai_client.models.embed_content(
                    model=self.settings.GEMINI_EMBEDDING_MODEL,
                    contents=texts,
                )
                vectors = [list(e.values) for e in response.embeddings]
                if vectors and len(vectors[0]) > 0:
                    self.dimension = len(vectors[0])
                    return vectors
            except Exception:
                # Fall back cleanly to local multilingual embeddings if API call fails
                self.provider_name = "local-multilingual-hash"
                self.dimension = _LOCAL_DIM

        return [local_multilingual_embed(t, dim=_LOCAL_DIM) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]


_embedder_singleton: EmbeddingProvider | None = None


def get_embedder() -> EmbeddingProvider:
    global _embedder_singleton
    if _embedder_singleton is None:
        _embedder_singleton = EmbeddingProvider()
    return _embedder_singleton
