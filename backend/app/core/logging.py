from __future__ import annotations

import logging
import re

# Scrub potential PII tokens (Aadhaar-like 12-digit numbers, email addresses, JWTs) from log lines.
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]?\d{4}[\s-]?\d{4}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE)


class PiiRedactingFilter(logging.Filter):
    """Redacts sensitive personal identifiers from application logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        msg = _AADHAAR_RE.sub("[REDACTED_ID]", msg)
        msg = _EMAIL_RE.sub("[REDACTED_EMAIL]", msg)
        msg = _BEARER_RE.sub(r"\1[REDACTED_TOKEN]", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging() -> logging.Logger:
    logger = logging.getLogger("sevasetu")
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
        )
        handler.addFilter(PiiRedactingFilter())
        logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return logger
