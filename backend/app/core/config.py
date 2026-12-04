from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


def normalize_database_url(raw_url: str) -> str:
    """
    Normalize PostgreSQL / Supabase connection strings so raw URIs pasted from the
    Supabase dashboard work seamlessly with SQLAlchemy + psycopg v3 + SSL.
    """
    url = (raw_url or "").strip()
    if not url:
        return url

    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]

    if url.startswith("postgresql+psycopg://"):
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if ("supabase.co" in host or "supabase.com" in host) and "sslmode" not in query_params:
            query_params["sslmode"] = "require"
            url = urlunparse(parsed._replace(query=urlencode(query_params)))

    return url


class Settings(BaseSettings):
    """Application settings loaded from environment variables / .env file."""

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SEVA SETU AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-only-change-in-production-sevasetu-2026-secret"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Database: PostgreSQL / Supabase in production, local SQLite fallback for zero-config dev
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'sevasetu_dev.db').as_posix()}"

    @field_validator("DATABASE_URL", mode="before")
    @classmethod
    def _normalize_db_url(cls, value: str) -> str:
        return normalize_database_url(value)

    # LLM providers
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "qwen/qwen3.8-27b"
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBEDDING_MODEL: str = "text-embedding-004"

    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:latest"
    OLLAMA_EMBEDDING_MODEL: str = "nomic-embed-text"

    # Qdrant Vector Store
    QDRANT_URL: str = ""
    QDRANT_API_KEY: str = ""
    QDRANT_LOCAL_PATH: str = str(BACKEND_DIR / "qdrant_storage")
    QDRANT_COLLECTION_NAME: str = "sevasetu_schemes"

    # Document Intelligence
    TESSERACT_CMD: str = ""
    TEMP_UPLOAD_DIR: str = str(BACKEND_DIR / "tmp_uploads")
    MAX_UPLOAD_SIZE_MB: int = 10

    # Optional BHASHINI voice/translation credentials
    BHASHINI_USER_ID: str = ""
    BHASHINI_API_KEY: str = ""
    BHASHINI_INFERENCE_API_KEY: str = ""
    BHASHINI_PIPELINE_ID: str = ""

    # Optional Government API Gateway credentials (leave unset for link-resolver + RAG mode)
    DATA_GOV_IN_API_KEY: str = ""
    API_SETU_CLIENT_ID: str = ""
    API_SETU_API_KEY: str = ""
    DIGILOCKER_CLIENT_ID: str = ""
    DIGILOCKER_CLIENT_SECRET: str = ""

    # Smart Notification, Email Delivery & Monitoring Scheduler
    EMAIL_PROVIDER: str = ""  # resend | brevo | smtp
    EMAIL_API_KEY: str = ""
    EMAIL_FROM_ADDRESS: str = ""
    EMAIL_FROM_NAME: str = "SevaSetu AI"
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_USE_TLS: bool = True
    FRONTEND_URL: str = "http://127.0.0.1:5173"
    BACKEND_URL: str = "http://127.0.0.1:8000"
    ADMIN_EMAILS: str = ""
    ENABLE_BACKGROUND_SCHEDULER: bool = True
    DEADLINE_CHECK_INTERVAL_MINUTES: int = 60
    SCHEME_MONITOR_INTERVAL_MINUTES: int = 360
    EMAIL_MAX_RETRIES: int = 3
    NOTIFICATION_RATE_LIMIT_PER_HOUR: int = 20
    INCOMPLETE_REMINDER_AFTER_HOURS: int = 24

    @property
    def cors_origin_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def schemes_data_path(self) -> Path:
        return ROOT_DIR / "data" / "schemes" / "verified_schemes.json"

    @property
    def jurisdictions_data_path(self) -> Path:
        return ROOT_DIR / "data" / "integrations" / "jurisdictions.json"

    @property
    def government_sources_data_path(self) -> Path:
        return ROOT_DIR / "data" / "integrations" / "government_sources.json"

    @property
    def api_registry_data_path(self) -> Path:
        return ROOT_DIR / "data" / "integrations" / "api_registry.json"

    @property
    def citizen_services_data_path(self) -> Path:
        return ROOT_DIR / "data" / "integrations" / "citizen_services.json"

    @property
    def demo_scenarios_path(self) -> Path:
        return ROOT_DIR / "data" / "demo_scenarios.json"

    @property
    def bhashini_configured(self) -> bool:
        return bool(self.BHASHINI_API_KEY and self.BHASHINI_USER_ID)

    @property
    def admin_email_set(self) -> set[str]:
        return {email.strip().lower() for email in self.ADMIN_EMAILS.split(",") if email.strip()}

    @property
    def email_from_resolved(self) -> str:
        return (self.EMAIL_FROM_ADDRESS or self.SMTP_USERNAME or "").strip()

    @property
    def email_delivery_configured(self) -> bool:
        provider = self.EMAIL_PROVIDER.strip().lower()
        from_addr = self.email_from_resolved
        if not from_addr:
            return False
        if provider in {"resend", "brevo"}:
            return bool(self.EMAIL_API_KEY.strip())
        if provider == "smtp":
            return bool(self.SMTP_HOST.strip())
        if provider == "gmail":
            return bool((self.SMTP_PASSWORD or self.EMAIL_API_KEY).strip())
        return False


@lru_cache
def get_settings() -> Settings:
    return Settings()
