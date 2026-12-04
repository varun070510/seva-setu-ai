from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args: dict = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
elif "pooler.supabase.com" in settings.DATABASE_URL or ":6543/" in settings.DATABASE_URL:
    # Disable psycopg3 server-side prepared statements when using Supabase PgBouncer pooler
    connect_args = {"prepare_threshold": None}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def ensure_schema_extensions(target_engine: Engine = engine) -> None:
    """Safely apply additive schema columns on existing local/dev databases before Alembic runs."""
    inspector = inspect(target_engine)
    existing_tables = set(inspector.get_table_names())
    is_sqlite = target_engine.dialect.name == "sqlite"
    dt_type = "DATETIME" if is_sqlite else "TIMESTAMP WITH TIME ZONE"
    bool_false = "0" if is_sqlite else "FALSE"

    with target_engine.begin() as conn:
        if "users" in existing_tables:
            user_cols = {c["name"] for c in inspector.get_columns("users")}
            if "role" not in user_cols:
                conn.execute(text("ALTER TABLE users ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'citizen'"))

        if "schemes" in existing_tables:
            scheme_cols = {c["name"] for c in inspector.get_columns("schemes")}
            if "application_open_date" not in scheme_cols:
                conn.execute(text(f"ALTER TABLE schemes ADD COLUMN application_open_date {dt_type}"))
            if "application_close_date" not in scheme_cols:
                conn.execute(text(f"ALTER TABLE schemes ADD COLUMN application_close_date {dt_type}"))
            if "deadline_verified" not in scheme_cols:
                conn.execute(text(f"ALTER TABLE schemes ADD COLUMN deadline_verified BOOLEAN NOT NULL DEFAULT {bool_false}"))
            if "deadline_timezone" not in scheme_cols:
                conn.execute(text("ALTER TABLE schemes ADD COLUMN deadline_timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata'"))
            if "deadline_extended" not in scheme_cols:
                conn.execute(text(f"ALTER TABLE schemes ADD COLUMN deadline_extended BOOLEAN NOT NULL DEFAULT {bool_false}"))


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
