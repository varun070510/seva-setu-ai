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
def qa_client(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("sevasetu_qa")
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


def test_aadhaar_specific_update_types_and_ambiguity(qa_client: TestClient):
    # 1. Ambiguous Aadhaar query must ask which of the 8 fields needs updating
    ambig = qa_client.post(
        "/api/agents/run",
        json={"message": "What documents are required for Aadhaar updation?", "language": "en"},
    )
    assert ambig.status_code == 200
    ambig_data = ambig.json()
    assert ambig_data["needs_clarification"] is True
    assert ambig_data["recommendations"] == []
    assert len(ambig_data["quick_replies"]) == 8
    for field_label in ("Name", "Address", "Date of Birth", "Gender", "Mobile Number", "Email", "Photograph", "Biometric"):
        assert field_label.lower() in ambig_data["roadmap_summary"].lower()

    # 2. Aadhaar Address update
    addr = qa_client.post(
        "/api/agents/run",
        json={"message": "How can I update my Aadhaar address?", "language": "en"},
    )
    assert addr.status_code == 200
    addr_data = addr.json()
    assert addr_data["needs_clarification"] is False
    assert addr_data["recommendations"] == []
    assert addr_data["service_guides"][0]["id"] == "aadhaar-address-update"
    assert "myaadhaar.uidai.gov.in" in addr_data["roadmap_summary"]
    assert "₹75" in addr_data["roadmap_summary"]
    assert "**Direct Answer**" in addr_data["roadmap_summary"]
    assert "**Required Documents**" in addr_data["roadmap_summary"]

    # 3. Aadhaar Mobile number update (must note NO document & ASK visit only)
    mob = qa_client.post(
        "/api/agents/run",
        json={"message": "How do I update my mobile number in Aadhaar?", "language": "en"},
    )
    assert mob.status_code == 200
    mob_data = mob.json()
    assert mob_data["service_guides"][0]["id"] == "aadhaar-mobile-update"
    summary_low = mob_data["roadmap_summary"].replace("**", "").lower()
    assert "no supporting document is required" in summary_low
    assert "cannot update or link your mobile number in aadhaar online" in summary_low
    assert "appointments.uidai.gov.in" in summary_low
    assert "₹75" in mob_data["roadmap_summary"]

    # 4. Aadhaar Date of Birth update (must explain 1-time limit & ASK visit)
    dob = qa_client.post(
        "/api/agents/run",
        json={"message": "Can I update my date of birth in Aadhaar online?", "language": "en"},
    )
    assert dob.status_code == 200
    dob_data = dob.json()
    assert dob_data["service_guides"][0]["id"] == "aadhaar-dob-update"
    assert "once" in dob_data["roadmap_summary"].lower()
    assert "birth certificate" in dob_data["roadmap_summary"].lower()

    # 4b. Remaining Aadhaar types (Name, Gender, Email, Photograph/Biometrics)
    for query_msg, expected_id in [
        ("How do I update my name in Aadhaar?", "aadhaar-name-update"),
        ("Can I change my gender in Aadhaar?", "aadhaar-gender-update"),
        ("How to link email ID with Aadhaar?", "aadhaar-email-update"),
        ("How do I update my photograph and biometrics in Aadhaar?", "aadhaar-photo-biometric-update"),
    ]:
        res = qa_client.post("/api/agents/run", json={"message": query_msg, "language": "en"})
        assert res.status_code == 200
        data = res.json()
        assert data["service_guides"][0]["id"] == expected_id
        assert "https://" in data["roadmap_summary"]


def test_core_indian_citizen_services_and_state_accuracy(qa_client: TestClient):
    # 5. Karnataka Caste Certificate
    caste = qa_client.post(
        "/api/agents/run",
        json={"message": "How do I apply for a caste certificate in Karnataka?", "language": "en"},
    )
    assert caste.status_code == 200
    caste_data = caste.json()
    assert caste_data["service_guides"][0]["id"] == "karnataka-caste-certificate"
    assert "nadakacheri.karnataka.gov.in" in caste_data["roadmap_summary"]
    assert "₹40" in caste_data["roadmap_summary"]

    # 6. State isolation: Maharashtra Caste Certificate MUST NOT cite Karnataka Nadakacheri fee as Maharashtra rules
    mh = qa_client.post(
        "/api/agents/run",
        json={"message": "How do I apply for a caste certificate in Maharashtra?", "language": "en"},
    )
    assert mh.status_code == 200
    mh_data = mh.json()
    assert mh_data["service_guides"] == []
    assert "nadakacheri" not in mh_data["roadmap_summary"].lower()

    # 7. Ration Card documents
    ration = qa_client.post(
        "/api/agents/run",
        json={"message": "What are the documents required for a ration card?", "language": "en"},
    )
    assert ration.status_code == 200
    ration_data = ration.json()
    assert ration_data["service_guides"][0]["id"] == "ration-card-service"
    assert "nfsa.gov.in" in ration_data["roadmap_summary"]

    # 8. PAN, Voter ID, Driving Licence
    dl = qa_client.post(
        "/api/agents/run",
        json={"message": "How do I apply for a driving licence?", "language": "en"},
    )
    assert dl.status_code == 200
    assert "parivahan.gov.in" in dl.json()["roadmap_summary"]

    voter = qa_client.post(
        "/api/agents/run",
        json={"message": "How can I apply for a new Voter ID card?", "language": "en"},
    )
    assert voter.status_code == 200
    assert "voters.eci.gov.in" in voter.json()["roadmap_summary"]

    pan = qa_client.post(
        "/api/agents/run",
        json={"message": "How to apply for a PAN card?", "language": "en"},
    )
    assert pan.status_code == 200
    assert "incometax.gov.in" in pan.json()["roadmap_summary"]


def test_named_scheme_eligibility_and_status_check(qa_client: TestClient):
    # 9. Named scheme eligibility query ("Am I eligible for PM-KISAN?")
    elig = qa_client.post(
        "/api/agents/run",
        json={"message": "Am I eligible for PM-KISAN?", "language": "en"},
    )
    assert elig.status_code == 200
    elig_data = elig.json()
    assert elig_data["needs_clarification"] is False
    assert any(r["scheme_id"] == "pm-kisan" for r in elig_data["recommendations"])
    assert "pmkisan.gov.in" in elig_data["roadmap_summary"]
    assert "**Eligibility & Conditions**" in elig_data["roadmap_summary"]

    vid = qa_client.post(
        "/api/agents/run",
        json={"message": "Am I eligible for Vidyasiri scholarship?", "language": "en"},
    )
    assert vid.status_code == 200
    vid_data = vid.json()
    assert vid_data["needs_clarification"] is False
    assert any(r["scheme_id"] == "karnataka-vidyasiri-ssp" for r in vid_data["recommendations"])
    assert "ssp.postmatric.karnataka.gov.in" in vid_data["roadmap_summary"]

    # 10. Status check inquiry (honest live DB boundary + official portals)
    status_res = qa_client.post(
        "/api/agents/run",
        json={"message": "How do I check my application status?", "language": "en"},
    )
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["service_guides"][0]["id"] == "application-status-directory"
    assert "cannot directly query live government status databases" in status_data["roadmap_summary"].lower() or "sevasethu" not in status_data["roadmap_summary"].lower()


def test_multi_turn_followups_typos_and_unsupported_requests(qa_client: TestClient):
    # 11. Multi-turn: Ambiguous Aadhaar -> Address -> Fee -> Official Link
    t1 = qa_client.post(
        "/api/agents/run",
        json={"message": "What documents are required for Aadhaar updation?", "language": "en"},
    ).json()
    assert t1["needs_clarification"] is True

    hist_1 = [
        {"role": "user", "content": "What documents are required for Aadhaar updation?"},
        {"role": "assistant", "content": t1["roadmap_summary"], "structured_payload": {"intent": t1["intent"], "needs_clarification": True}},
    ]
    t2 = qa_client.post(
        "/api/agents/run",
        json={"message": "Address", "language": "en", "conversation_history": hist_1},
    ).json()
    assert t2["needs_clarification"] is False
    assert t2["service_guides"][0]["id"] == "aadhaar-address-update"

    hist_2 = hist_1 + [
        {"role": "user", "content": "Address"},
        {"role": "assistant", "content": t2["roadmap_summary"], "structured_payload": t2},
    ]
    t3 = qa_client.post(
        "/api/agents/run",
        json={"message": "What is the application fee?", "language": "en", "conversation_history": hist_2},
    ).json()
    assert "₹75" in t3["roadmap_summary"]
    assert t3["service_guides"][0]["id"] == "aadhaar-address-update"

    hist_3 = hist_2 + [
        {"role": "user", "content": "What is the application fee?"},
        {"role": "assistant", "content": t3["roadmap_summary"], "structured_payload": t3},
    ]
    t4 = qa_client.post(
        "/api/agents/run",
        json={"message": "Give me the official application link", "language": "en", "conversation_history": hist_3},
    ).json()
    assert "https://myaadhaar.uidai.gov.in" in t4["roadmap_summary"]

    # 12. Typo tolerance
    typo1 = qa_client.post(
        "/api/agents/run",
        json={"message": "adhar addres updte", "language": "en"},
    ).json()
    assert typo1["service_guides"][0]["id"] == "aadhaar-address-update"

    typo2 = qa_client.post(
        "/api/agents/run",
        json={"message": "cast certificat in karnatka", "language": "en"},
    ).json()
    assert typo2["service_guides"][0]["id"] == "karnataka-caste-certificate"

    # 13. Unsupported / out-of-scope rejection without hallucination
    off_topic = qa_client.post(
        "/api/agents/run",
        json={"message": "Write a Python script to sort numbers", "language": "en"},
    ).json()
    assert off_topic["intent"] == "unsupported_request"
    assert off_topic["recommendations"] == []
    assert off_topic["service_guides"] == []
    assert len(off_topic["quick_replies"]) >= 2

    # 14. Multilingual Aadhaar in Kannada & Hindi keeping official URLs untranslated
    kn_aadhaar = qa_client.post(
        "/api/agents/run",
        json={"message": "ಆಧಾರ್ ವಿಳಾಸ ನವೀಕರಣಕ್ಕೆ ಯಾವ ದಾಖಲೆಗಳು ಬೇಕು?", "language": "kn"},
    ).json()
    assert "https://myaadhaar.uidai.gov.in" in kn_aadhaar["roadmap_summary"]
    assert "ನೇರ ಉತ್ತರ" in kn_aadhaar["roadmap_summary"]

    hi_aadhaar = qa_client.post(
        "/api/agents/run",
        json={"message": "आधार कार्ड में मोबाइल नंबर कैसे बदलें?", "language": "hi"},
    ).json()
    assert "https://appointments.uidai.gov.in" in hi_aadhaar["roadmap_summary"]
    assert "सीधा उत्तर" in hi_aadhaar["roadmap_summary"]


def test_authenticated_chat_session_memory_and_validation(qa_client: TestClient):
    reg = qa_client.post(
        "/api/auth/register",
        json={
            "name": "MultiTurn Citizen",
            "email": "multiturn@example.com",
            "password": "StrongPassword#99",
            "preferred_language": "en",
            "consent_given": True,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    c1 = qa_client.post(
        "/api/chat",
        headers=headers,
        json={"message": "How do I apply for a caste certificate in Karnataka?", "language": "en", "session_id": "s1"},
    )
    assert c1.status_code == 200
    assert c1.json()["agent_run"]["service_guides"][0]["id"] == "karnataka-caste-certificate"

    # Second turn in same session remembers Karnataka Caste Certificate!
    c2 = qa_client.post(
        "/api/chat",
        headers=headers,
        json={"message": "What is the application fee?", "language": "en", "session_id": "s1"},
    )
    assert c2.status_code == 200
    assert "₹40" in c2.json()["agent_run"]["roadmap_summary"]

    # Input validation guards
    empty_req = qa_client.post("/api/agents/run", json={"message": "", "language": "en"})
    assert empty_req.status_code == 422
    huge_req = qa_client.post("/api/agents/run", json={"message": "a" * 2500, "language": "en"})
    assert huge_req.status_code == 422


def test_code_mixed_kannada_hindi_english_voice_queries(qa_client: TestClient):
    # 1. Kannada + English code-mixed Aadhaar address query
    kn_mix = qa_client.post(
        "/api/agents/run",
        json={"message": "ನನ್ನ aadhaar card ನಲ್ಲಿ address update ಮಾಡಬೇಕು", "language": "kn"},
    ).json()
    assert kn_mix["service_guides"][0]["id"] == "aadhaar-address-update"
    assert "ನೇರ ಉತ್ತರ" in kn_mix["roadmap_summary"]
    assert "myaadhaar.uidai.gov.in" in kn_mix["roadmap_summary"]
    assert "ಮಾನ್ಯವಾದ ವಿಳಾಸ ಪುರಾವೆ" in kn_mix["roadmap_summary"]

    # 2. Kannada phonetic English loanwords (Web Speech kn-IN output style)
    kn_phonetic = qa_client.post(
        "/api/agents/run",
        json={"message": "ಆಧಾರ್ ಮೊಬೈಲ್ ನಂಬರ್ ಅಪ್‌ಡೇಟ್ ಹೇಗೆ", "language": "kn"},
    ).json()
    assert kn_phonetic["service_guides"][0]["id"] == "aadhaar-mobile-update"
    assert "ಯಾವುದೇ ದಾಖಲೆಗಳ" in kn_phonetic["roadmap_summary"]

    # 3. Hindi + English code-mixed Aadhaar mobile query
    hi_mix = qa_client.post(
        "/api/agents/run",
        json={"message": "मेरा aadhaar में mobile number update करना है", "language": "hi"},
    ).json()
    assert hi_mix["service_guides"][0]["id"] == "aadhaar-mobile-update"
    assert "सीधा उत्तर" in hi_mix["roadmap_summary"]
    assert "किसी भी दस्तावेज़ की आवश्यकता नहीं" in hi_mix["roadmap_summary"]

    # 4. Hindi phonetic loanwords (Web Speech hi-IN output style)
    hi_phonetic = qa_client.post(
        "/api/agents/run",
        json={"message": "आधार एड्रेस अपडेट के लिए डॉक्यूमेंट्स", "language": "hi"},
    ).json()
    assert hi_phonetic["service_guides"][0]["id"] == "aadhaar-address-update"
    assert "वैध पता प्रमाण" in hi_phonetic["roadmap_summary"]

    # 5. Romanized Kanglish + Kannada lakh income & engineering scholarship
    kanglish = qa_client.post(
        "/api/agents/run",
        json={"message": "nanage scholarship beku engineering ಕರ್ನಾಟಕ 1.5 ಲಕ್ಷ", "language": "kn"},
    ).json()
    assert kanglish["extracted_profile"].get("state") == "Karnataka"
    assert kanglish["extracted_profile"].get("education") == "engineering"
    assert kanglish["extracted_profile"].get("annual_income") == 150000
    assert len(kanglish["recommendations"]) >= 1
    assert "ವಿದ್ಯಾಸಿರಿ" in kanglish["roadmap_summary"] or "ವಿದ್ಯಾರ್ಥಿವೇತನ" in kanglish["roadmap_summary"]

    # 6. Romanized Hinglish address query
    hinglish = qa_client.post(
        "/api/agents/run",
        json={"message": "aadhaar address badalna hai kaise kare", "language": "en"},
    ).json()
    assert hinglish["service_guides"][0]["id"] == "aadhaar-address-update"

    # 7. Localized Aadhaar quick replies in Kannada & Hindi
    kn_ambig = qa_client.post(
        "/api/agents/run",
        json={"message": "ಆಧಾರ್ ಅಪ್‌ಡೇಟ್ ಡಾಕ್ಯುಮೆಂಟ್ಸ್ ಬೇಕು", "language": "kn"},
    ).json()
    assert kn_ambig["needs_clarification"] is True
    assert any("ವಿಳಾಸ" in qr for qr in kn_ambig["quick_replies"])


def _make_text_pdf(lines: list[str]) -> bytes:
    """Construct a valid minimal 1-page PDF containing extractable text lines."""
    stream_cmds = ["BT", "/F1 12 Tf", "50 760 Td", "18 TL"]
    for idx, line in enumerate(lines):
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        if idx == 0:
            stream_cmds.append(f"({escaped}) Tj")
        else:
            stream_cmds.append(f"T* ({escaped}) Tj")
    stream_cmds.append("ET")
    stream_data = "\n".join(stream_cmds).encode("latin-1")

    objs = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>\nendobj\n",
        f"4 0 obj\n<< /Length {len(stream_data)} >>\nstream\n".encode("latin-1") + stream_data + b"\nendstream\nendobj\n",
        b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("latin-1"))
    for off in offsets:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1"))
    return bytes(out)


def test_document_intelligence_expiry_and_renewal_extraction(qa_client: TestClient):
    from app.services.ocr_service import parse_document_fields

    reg = qa_client.post(
        "/api/auth/register",
        json={
            "name": "Doc Analyzer Citizen",
            "email": "doc_expiry@example.com",
            "password": "StrongPassword#88",
            "preferred_language": "en",
            "consent_given": True,
        },
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # Case A: Expired Income Certificate PDF upload
    pdf1 = _make_text_pdf([
        "GOVERNMENT OF KARNATAKA - INCOME CERTIFICATE",
        "Applicant Name: Rajesh Kumar",
        "Father Name: Suresh Kumar",
        "Certificate No: RD0098765432",
        "Annual Income: Rs 120000",
        "Issue Date: 01/01/2018",
        "Valid Till: 31/12/2022",
    ])
    up1 = qa_client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("income_expired.pdf", pdf1, "application/pdf")},
    )
    assert up1.status_code == 201, up1.text
    f1 = up1.json()["extracted_fields"]
    assert up1.json()["document_type"] == "income_certificate"
    assert f1.get("holder_name") == "Rajesh Kumar"
    assert f1.get("father_or_spouse_name") == "Suresh Kumar"
    assert f1.get("certificate_number") == "RD0098765432"
    assert f1.get("annual_income") == 120000
    assert f1.get("state") == "Karnataka"
    assert f1.get("issue_date") == "01/01/2018"
    assert f1.get("expiry_date") == "31/12/2022"
    assert f1.get("expiry_source") == "printed"
    assert f1.get("validity_status") == "expired"
    assert isinstance(f1.get("days_until_expiry"), int) and f1["days_until_expiry"] < 0
    assert "nadakacheri.karnataka.gov.in" in f1["renewal_info"]["official_renewal_url"]
    assert "kn" in f1["renewal_info"]["validity_rule"]
    assert "hi" in f1["renewal_info"]["validity_rule"]

    # Case B: Active Driving Licence PDF upload (with Aadhaar masking verification)
    pdf2 = _make_text_pdf([
        "INDIAN UNION DRIVING LICENCE - RTO KARNATAKA",
        "Holder Name: Priya Nair",
        "DL No: KA0120180012345",
        "Date of Birth: 10/05/1996",
        "Issue Date: 21/08/2018",
        "Valid Upto: 20/08/2035",
        "Ref Aadhaar: 1234 5678 9012",
    ])
    up2 = qa_client.post(
        "/api/documents/upload",
        headers=headers,
        files={"file": ("driving_licence.pdf", pdf2, "application/pdf")},
    )
    assert up2.status_code == 201, up2.text
    f2 = up2.json()["extracted_fields"]
    assert up2.json()["document_type"] == "driving_licence"
    assert f2.get("holder_name") == "Priya Nair"
    assert f2.get("certificate_number") == "KA0120180012345"
    assert f2.get("date_of_birth") == "10/05/1996"
    assert f2.get("expiry_date") == "20/08/2035"
    assert f2.get("validity_status") == "active"
    assert f2.get("days_until_expiry", 0) > 0
    assert "parivahan.gov.in" in f2["renewal_info"]["official_renewal_url"]
    assert "1234 5678 9012" not in up2.text

    # Case C: Passport & Estimated Validity Rule (when issue date is present without printed expiry)
    p_type, p_fields = parse_document_fields(
        "REPUBLIC OF INDIA PASSPORT\nName: Vikram Rao\nPassport No: Z1234567\nIssue Date: 10/02/2020\nKarnataka",
        filename="passport.pdf",
    )
    assert p_type == "passport"
    assert p_fields.get("expiry_date") == "10/02/2030"
    assert p_fields.get("expiry_source") == "estimated_rule"
    assert "passportindia.gov.in" in p_fields["renewal_info"]["official_renewal_url"]

    # Case D: Citizen-confirmed expiry date correction recomputes validity status cleanly
    analyze_res = qa_client.post(
        "/api/documents/analyze",
        headers=headers,
        json={
            "document_id": up1.json()["id"],
            "scheme_id": "csss-pm-usp",
            "corrected_fields": {
                "document_type": "income_certificate",
                "expiry_date": "31/12/2030",
            },
        },
    )
    assert analyze_res.status_code == 200
    assert analyze_res.json()["warnings"] == []

