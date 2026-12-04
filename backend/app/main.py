from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import (
    agents,
    auth,
    chat,
    citizen,
    documents,
    eligibility,
    gateway,
    notifications,
    progress,
    recommendations,
    schemes,
    system,
)
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.models import Base
from app.db.session import SessionLocal, engine, ensure_schema_extensions
from app.rag.ingest import ingest_knowledge_base
from app.services.government_gateway import seed_government_gateway_catalogue
from app.services.scheduler_service import start_background_scheduler, stop_background_scheduler
from app.services.scheme_service import seed_schemes_from_json

logger = configure_logging()
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database schema, seed verified schemes, gateway catalogue, and index Qdrant RAG."""
    ensure_schema_extensions(engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seeded = seed_schemes_from_json(db)
        gw_counts = seed_government_gateway_catalogue(db)
        logger.info(
            "Seeded %d official schemes, %d jurisdictions, %d government sources, %d API registry entries.",
            seeded,
            gw_counts["jurisdictions"],
            gw_counts["sources"],
            gw_counts["apis"],
        )
    finally:
        db.close()

    try:
        chunks_indexed = ingest_knowledge_base()
        logger.info("Qdrant knowledge engine ready with %d chunks.", chunks_indexed)
    except Exception as exc:
        logger.error("Qdrant RAG indexing error during startup: %s", exc)

    start_background_scheduler()

    yield

    stop_background_scheduler()
    from app.rag.qdrant_store import reset_qdrant_client
    reset_qdrant_client()


app = FastAPI(
    title="SEVA SETU AI API",
    description=(
        "Multi-agent citizen service intelligence platform for India: "
        "LangGraph orchestration, Qdrant RAG, deterministic eligibility checks, and Tesseract/Vision OCR."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.exception_handler(Exception)
async def safe_global_exception_handler(_request: Request, exc: Exception):
    logger.exception("Unhandled server error: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred. Please try again."},
    )


app.include_router(auth.router)
app.include_router(citizen.router)
app.include_router(schemes.router)
app.include_router(eligibility.router)
app.include_router(agents.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(recommendations.router)
app.include_router(progress.router)
app.include_router(gateway.router)
app.include_router(notifications.router)
app.include_router(system.router)


@app.get("/")
def root():
    return {
        "name": "SEVA SETU AI",
        "tagline": "One Citizen. Every Service. One Intelligent Platform.",
        "docs": "/docs",
        "health": "/api/health",
    }
