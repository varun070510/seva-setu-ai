from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import get_settings  # noqa: E402
from app.db.models import Base, User  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.rag.qdrant_store import reset_qdrant_client  # noqa: E402


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("sevasetu_test")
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


def _register_and_auth(client: TestClient, email: str, name: str = "Aarav Kumar") -> dict:
    res = client.post(
        "/api/auth/register",
        json={
            "name": name,
            "email": email,
            "password": "StrongPassword#2026",
            "preferred_language": "en",
            "consent_given": True,
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return {
        "headers": {"Authorization": f"Bearer {data['access_token']}"},
        "user": data["user"],
    }


def test_health_and_seeded_schemes(client: TestClient):
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["schemes_indexed"] >= 15
    assert body["qdrant_points"] >= 30

    schemes = client.get("/api/schemes").json()
    assert len(schemes) >= 15
    categories = {s["category"] for s in schemes}
    for required_cat in ("Education", "Agriculture", "Employment", "Social welfare"):
        assert required_cat in categories


def test_auth_consent_and_hashed_password(client: TestClient):
    # Consent must be explicitly True
    no_consent = client.post(
        "/api/auth/register",
        json={
            "name": "No Consent",
            "email": "noconsent@example.com",
            "password": "Password123",
            "preferred_language": "en",
            "consent_given": False,
        },
    )
    assert no_consent.status_code == 400

    auth_ctx = _register_and_auth(client, "citizen1@example.com")
    me = client.get("/api/auth/me", headers=auth_ctx["headers"])
    assert me.status_code == 200
    assert me.json()["email"] == "citizen1@example.com"

    # Verify password is never stored in plaintext
    db = SessionLocal()
    try:
        user_row = db.query(User).filter(User.email == "citizen1@example.com").first()
        assert user_row is not None
        assert user_row.password_hash.startswith("scrypt$")
        assert "StrongPassword#2026" not in user_row.password_hash
    finally:
        db.close()

    # Protected route rejects unauthenticated access
    assert client.get("/api/citizen/profile").status_code == 401


def test_citizen_profile_and_deterministic_eligibility(client: TestClient):
    auth_ctx = _register_and_auth(client, "profile_user@example.com")
    upd = client.put(
        "/api/citizen/profile",
        headers=auth_ctx["headers"],
        json={
            "age": 20,
            "state": "Karnataka",
            "district": "Bengaluru Urban",
            "occupation": "student",
            "education": "engineering",
            "annual_income": 150000,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["state"] == "Karnataka"
    assert upd.json()["annual_income"] == 150000

    # Deterministic check: CSSS should return UNKNOWN when class12_percentile is omitted (never inferred!)
    elig = client.post(
        "/api/eligibility/check",
        json={
            "scheme_id": "csss-pm-usp",
            "profile": {
                "age": 20,
                "state": "Karnataka",
                "education": "engineering",
                "annual_income": 150000,
            },
        },
    )
    assert elig.status_code == 200
    res = elig.json()[0]
    assert res["overall_status"] == "UNKNOWN"
    unknown_fields = {c["field_name"] for c in res["unknown_conditions"]}
    assert "class12_percentile" in unknown_fields

    # When class12_percentile >= 80 is provided, CSSS becomes PASS
    elig_pass = client.post(
        "/api/eligibility/check",
        json={
            "scheme_id": "csss-pm-usp",
            "profile": {
                "age": 20,
                "state": "Karnataka",
                "education": "engineering",
                "annual_income": 150000,
                "class12_percentile": 88.5,
            },
        },
    )
    assert elig_pass.status_code == 200
    assert elig_pass.json()[0]["overall_status"] == "PASS"

    # When annual_income exceeds ₹4.5L, CSSS becomes FAIL
    elig_fail = client.post(
        "/api/eligibility/check",
        json={
            "scheme_id": "csss-pm-usp",
            "profile": {
                "age": 20,
                "state": "Karnataka",
                "education": "engineering",
                "annual_income": 650000,
                "class12_percentile": 90.0,
            },
        },
    )
    assert elig_fail.status_code == 200
    assert elig_fail.json()[0]["overall_status"] == "FAIL"


def test_scheme_hybrid_search_and_rag(client: TestClient):
    res = client.get("/api/schemes/search", params={"q": "scholarship engineering Karnataka", "state": "Karnataka"})
    assert res.status_code == 200
    data = res.json()
    assert data["count"] >= 2
    assert len(data["rag_evidence"]) >= 1
    assert any("scholarships" in ev["source_url"] or "karnataka" in ev["source_url"] for ev in data["rag_evidence"])


def test_missing_information_conditional_routing(client: TestClient):
    # Minimal prompt with no state, income, or course -> Intent Agent routes to clarification!
    run = client.post(
        "/api/agents/run",
        json={"message": "I need a scholarship.", "language": "en"},
    )
    assert run.status_code == 200
    data = run.json()
    assert data["needs_clarification"] is True
    assert len(data["follow_up_questions"]) >= 2
    agent_names = [t["agent_name"] for t in data["traces"]]
    assert agent_names == ["Intent Agent", "Guidance Agent"]


def test_five_demo_scenarios_and_agent_inspector(client: TestClient):
    scenarios = json.loads((ROOT_DIR / "data" / "demo_scenarios.json").read_text(encoding="utf-8"))
    assert len(scenarios) == 5

    for sc in scenarios:
        res = client.post(
            "/api/agents/run",
            json={
                "message": sc["prompt"],
                "language": "en",
                "profile_override": sc["profile"],
            },
        )
        assert res.status_code == 200, f"Scenario failed: {sc['id']} -> {res.text}"
        body = res.json()
        assert body["needs_clarification"] is False
        rec_ids = {r["scheme_id"] for r in body["recommendations"]}
        for expected_sid in sc["expected_schemes"]:
            assert expected_sid in rec_ids, f"{expected_sid} missing in {sc['id']} (got {rec_ids})"

        # Every recommendation must carry official source URL & verification date
        for r in body["recommendations"]:
            assert r["source_url"].startswith("https://")
            assert r["last_verified_at"] == "2026-12-04"

        # Verify Agent Inspector trace persistence
        trace_res = client.get(f"/api/agents/{body['run_id']}/trace")
        assert trace_res.status_code == 200
        traces = trace_res.json()
        assert len(traces) == 6
        assert [t["agent_name"] for t in traces] == [
            "Intent Agent",
            "Scheme Discovery Agent",
            "Eligibility Agent",
            "Document Agent",
            "Verification Agent",
            "Guidance Agent",
        ]


def test_multilingual_kannada_and_hindi_interaction(client: TestClient):
    kn_res = client.post(
        "/api/agents/run",
        json={
            "message": "ನಾನು ಕರ್ನಾಟಕದ ಇಂಜಿನಿಯರಿಂಗ್ ವಿದ್ಯಾರ್ಥಿ. ವಾರ್ಷಿಕ ಆದಾಯ 1.5 lakh.",
            "language": "kn",
        },
    )
    assert kn_res.status_code == 200
    assert kn_res.json()["language"] == "kn"
    assert len(kn_res.json()["recommendations"]) >= 1

    hi_res = client.post(
        "/api/agents/run",
        json={
            "message": "मैं एक किसान हूँ और फसल बीमा योजना के बारे में जानना चाहता हूँ।",
            "language": "hi",
        },
    )
    assert hi_res.status_code == 200
    assert hi_res.json()["language"] == "hi"
    assert len(hi_res.json()["recommendations"]) >= 1

    bhashini = client.get("/api/translation/status").json()
    assert bhashini["configured"] is False
    assert bhashini["voice_asr_available"] is False


def test_ocr_upload_analysis_and_deletion(client: TestClient):
    auth_ctx = _register_and_auth(client, "ocr_citizen@example.com")

    # 1. Reject unsupported file extension
    bad_ext = client.post(
        "/api/documents/upload",
        headers=auth_ctx["headers"],
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # 2. Generate real PNG income certificate in-memory and upload
    img = Image.new("RGB", (900, 400), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default(size=22)
    draw.text((40, 40), "INCOME CERTIFICATE", fill=(0, 0, 0), font=font)
    draw.text((40, 100), "Name: Aarav Kumar", fill=(0, 0, 0), font=font)
    draw.text((40, 150), "State: Karnataka", fill=(0, 0, 0), font=font)
    draw.text((40, 200), "Annual Income: Rs 150000", fill=(0, 0, 0), font=font)
    draw.text((40, 250), "Certificate No: RD0038291048", fill=(0, 0, 0), font=font)
    draw.text((40, 300), "Issue Date: 15/08/2026", fill=(0, 0, 0), font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)

    up = client.post(
        "/api/documents/upload",
        headers=auth_ctx["headers"],
        files={"file": ("income_cert.png", buf.getvalue(), "image/png")},
    )
    assert up.status_code == 201, up.text
    up_body = up.json()
    assert "does NOT authenticate" in up_body["verification_disclaimer"]
    doc_id = up_body["id"]

    # 3. Analyze with citizen correction against CSSS scheme
    analyze = client.post(
        "/api/documents/analyze",
        headers=auth_ctx["headers"],
        json={
            "document_id": doc_id,
            "scheme_id": "csss-pm-usp",
            "corrected_fields": {
                "document_type": "income_certificate",
                "annual_income": 150000,
            },
        },
    )
    assert analyze.status_code == 200, analyze.text
    an_body = analyze.json()
    assert an_body["completeness_percentage"] > 0
    assert any("Income" in m for m in an_body["matched_requirements"])

    # 4. Delete uploaded document and verify temp file purged
    deleted = client.delete(f"/api/documents/{doc_id}", headers=auth_ctx["headers"])
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] is True
    assert deleted.json()["temp_file_purged"] is True


def test_chat_recommendations_progress_and_dashboard(client: TestClient):
    auth_ctx = _register_and_auth(client, "tracker_citizen@example.com")

    # Chat endpoint triggers multi-agent orchestration + saves chat history
    chat_res = client.post(
        "/api/chat",
        headers=auth_ctx["headers"],
        json={
            "message": "I am a 20-year-old engineering student from Karnataka with ₹1.5 lakh annual income.",
            "language": "en",
        },
    )
    assert chat_res.status_code == 200
    assert len(chat_res.json()["agent_run"]["recommendations"]) >= 1

    history = client.get("/api/chat/history", headers=auth_ctx["headers"])
    assert history.status_code == 200
    assert len(history.json()) == 2

    # Save & update progress tracker
    prog = client.post(
        "/api/progress",
        headers=auth_ctx["headers"],
        json={
            "scheme_id": "csss-pm-usp",
            "status": "Documents Pending",
            "notes": "Waiting for college bonafide certificate.",
        },
    )
    assert prog.status_code == 201
    prog_id = prog.json()["id"]

    prog_upd = client.put(
        f"/api/progress/{prog_id}",
        headers=auth_ctx["headers"],
        json={
            "status": "Application Submitted (citizen-confirmed)",
            "notes": "Submitted on scholarships.gov.in",
        },
    )
    assert prog_upd.status_code == 200
    assert prog_upd.json()["status"] == "Application Submitted (citizen-confirmed)"
    assert "citizen-confirmed" in prog_upd.json()["status_disclaimer"]

    # Dashboard aggregates everything cleanly
    dash = client.get("/api/dashboard", headers=auth_ctx["headers"])
    assert dash.status_code == 200
    dash_data = dash.json()
    assert len(dash_data["recommended_schemes"]) >= 1
    assert len(dash_data["progress_items"]) == 1
