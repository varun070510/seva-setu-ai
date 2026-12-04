from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.db.models import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.qdrant_store import reset_qdrant_client  # noqa: E402


@pytest.fixture(scope="module")
def gw_client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("sevasetu_gateway")
    settings = get_settings()
    settings.QDRANT_URL = ""
    settings.QDRANT_LOCAL_PATH = str(tmp_dir / "qdrant")
    settings.TEMP_UPLOAD_DIR = str(tmp_dir / "uploads")
    reset_qdrant_client()

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    with TestClient(app) as tc:
        yield tc

    reset_qdrant_client()


def test_36_states_uts_and_central_jurisdictions(gw_client: TestClient):
    res = gw_client.get("/api/jurisdictions")
    assert res.status_code == 200
    data = res.json()
    assert len(data) == 37  # Central + 28 States + 8 UTs

    types = [j["jurisdiction_type"] for j in data]
    assert types.count("Central") == 1
    assert types.count("State") == 28
    assert types.count("Union Territory") == 8

    ka = [j for j in data if j["code"] == "KA"][0]
    assert "nadakacheri" in str(ka["portal_directory"]).lower()


def test_sources_departments_adapters_and_knowledge_search(gw_client: TestClient):
    sources = gw_client.get("/api/sources").json()
    assert len(sources) >= 25
    assert any(s["id"] == "gateway-myscheme" for s in sources)
    assert any(s["id"] == "gateway-digilocker" for s in sources)
    assert any(s["id"] == "ka-nadakacheri-income-cert" for s in sources)

    status_res = gw_client.get("/api/sources/ka-nadakacheri-income-cert/status")
    assert status_res.status_code == 200
    assert status_res.json()["source_status"] == "verified"

    adapters = gw_client.get("/api/gateway/adapters").json()
    provider_names = {a["provider_name"] for a in adapters}
    assert any("API Setu" in p for p in provider_names)
    assert any("DigiLocker" in p for p in provider_names)
    assert any("BHASHINI" in p for p in provider_names)

    search_res = gw_client.post(
        "/api/gateway/search",
        json={"query": "income certificate Karnataka Nadakacheri", "state": "Karnataka"},
    )
    assert search_res.status_code == 200
    body = search_res.json()
    assert any(p["id"] == "ka-nadakacheri-income-cert" for p in body["portals"])
    assert len(body["rag_citations"]) >= 1


def test_karnataka_income_certificate_and_kerala_student_workflows(gw_client: TestClient):
    # Catalogue Demo 3: Income certificate in Karnataka (works for both text & voice assistant)
    cert_res = gw_client.post(
        "/api/agents/run",
        json={"message": "How can I apply for an income certificate in Karnataka?", "language": "en"},
    )
    assert cert_res.status_code == 200
    cert_body = cert_res.json()
    assert cert_body["needs_clarification"] is False
    portal_ids = {p["id"] for p in cert_body["connected_portals"]}
    assert "ka-nadakacheri-income-cert" in portal_ids
    assert "nadakacheri.karnataka.gov.in" in cert_body["roadmap_summary"]

    # Catalogue Demo 1: Kerala college student (Central schemes + Kerala portal, never Karnataka state schemes)
    kerala_res = gw_client.post(
        "/api/agents/run",
        json={
            "message": "I am a college student in Kerala. Help me find government scholarships.",
            "language": "en",
            "profile_override": {"annual_income": 200000, "education": "undergraduate"},
        },
    )
    assert kerala_res.status_code == 200
    kerala_body = kerala_res.json()
    rec_ids = {r["scheme_id"] for r in kerala_body["recommendations"]}
    assert "csss-pm-usp" in rec_ids
    assert "karnataka-vidyasiri-ssp" not in rec_ids
    kerala_portal_urls = {p["official_url"] for p in kerala_body["connected_portals"]}
    assert "https://kerala.gov.in/" in kerala_portal_urls


def test_consent_record_create_and_revoke(gw_client: TestClient):
    reg = gw_client.post(
        "/api/auth/register",
        json={
            "name": "Consent Citizen",
            "email": "consent_gw@example.com",
            "password": "StrongPassword#3",
            "preferred_language": "en",
            "consent_given": True,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    grant = gw_client.post(
        "/api/consent",
        headers=headers,
        json={"provider_name": "DigiLocker (NeGD / MeitY)", "scope": "Income certificate verification"},
    )
    assert grant.status_code == 201
    cid = grant.json()["id"]

    listed = gw_client.get("/api/consent", headers=headers).json()
    assert len(listed) == 1
    assert listed[0]["status"] == "granted"

    revoked = gw_client.delete(f"/api/consent/{cid}", headers=headers)
    assert revoked.status_code == 200
    assert revoked.json()["status"] == "revoked"
