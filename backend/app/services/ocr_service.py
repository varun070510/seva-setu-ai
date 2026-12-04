from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import tempfile
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pypdfium2 as pdfium
import pytesseract
from fastapi import HTTPException, UploadFile, status
from PIL import Image, ImageOps
from pypdf import PdfReader

from app.core.config import get_settings
from app.db.models import Scheme
from app.rag.chunker import clean_text

logger = logging.getLogger("sevasetu.ocr")

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png"}
ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/jpg",
    "image/png",
}

_SWIFT_VISION_SCRIPT = r"""
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count > 1 else { exit(1) }
let path = args[1]
let url = URL(fileURLWithPath: path)
guard let nsImage = NSImage(contentsOf: url),
      var rect = Optional(CGRect(origin: .zero, size: nsImage.size)),
      let cgImage = nsImage.cgImage(forProposedRect: &rect, context: nil, hints: nil) else {
    exit(2)
}
let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = true
let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
try handler.perform([request])
let lines = (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
print(lines.joined(separator: "\n"))
"""


def _resolve_tesseract_binary() -> Optional[str]:
    settings = get_settings()
    if settings.TESSERACT_CMD and Path(settings.TESSERACT_CMD).exists():
        return settings.TESSERACT_CMD
    found = shutil.which("tesseract")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract"):
        if Path(candidate).exists():
            return candidate
    return None


def _ocr_image_with_vision(image_path: Path) -> Optional[str]:
    """Use built-in macOS Vision framework OCR if tesseract binary is absent."""
    swift_bin = shutil.which("swift")
    if not swift_bin:
        return None
    cache_dir = Path(tempfile.gettempdir()) / "sevasetu_swift_cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    script_path = cache_dir / "vision_ocr.swift"
    if not script_path.exists():
        script_path.write_text(_SWIFT_VISION_SCRIPT, encoding="utf-8")

    env = dict(os.environ)
    env["TMPDIR"] = str(cache_dir)
    env["CLANG_MODULE_CACHE_PATH"] = str(cache_dir / "clang")
    try:
        proc = subprocess.run(
            [
                swift_bin,
                "-module-cache-path",
                str(cache_dir / "swift"),
                "-Xcc",
                f"-fmodules-cache-path={cache_dir / 'clang'}",
                str(script_path),
                str(image_path),
            ],
            capture_output=True,
            text=True,
            timeout=25,
            env=env,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip()
    except Exception as exc:
        logger.warning("macOS Vision OCR failed: %s", exc)
    return None


def extract_text_from_image_path(image_path: Path) -> Tuple[str, str]:
    """Run real OCR on an image path using Tesseract OCR first, then macOS Vision fallback."""
    tess_bin = _resolve_tesseract_binary()
    with Image.open(image_path) as img:
        normalized = ImageOps.exif_transpose(img).convert("RGB")
        # Save clean normalized temporary PNG for OCR consistency
        norm_path = image_path.with_suffix(".norm.png")
        normalized.save(norm_path, format="PNG")

    try:
        if tess_bin:
            pytesseract.pytesseract.tesseract_cmd = tess_bin
            text = pytesseract.image_to_string(Image.open(norm_path))
            return clean_text(text), "tesseract-ocr"

        vision_text = _ocr_image_with_vision(norm_path)
        if vision_text is not None:
            return clean_text(vision_text), "apple-vision-ocr-fallback"

        return "", "ocr-binary-missing"
    finally:
        if norm_path.exists():
            norm_path.unlink(missing_ok=True)


def extract_text_from_pdf_path(pdf_path: Path) -> Tuple[str, str]:
    """Extract embedded PDF text via pypdf; rasterize with pypdfium2 + OCR if scanned."""
    reader = PdfReader(str(pdf_path))
    pages_text = []
    for page in reader.pages:
        t = page.extract_text() or ""
        if t.strip():
            pages_text.append(t.strip())

    combined = "\n".join(pages_text).strip()
    if len(combined) >= 25:
        return clean_text(combined), "pypdf-text-extraction"

    # Scanned/image-only PDF -> render pages and run real OCR
    pdf_doc = pdfium.PdfDocument(str(pdf_path))
    ocr_texts: List[str] = []
    engine_used = "pypdfium2+ocr"
    try:
        max_pages = min(len(pdf_doc), 5)
        for idx in range(max_pages):
            page = pdf_doc[idx]
            bitmap = page.render(scale=2.0)
            pil_img = bitmap.to_pil()
            tmp_page_img = pdf_path.with_name(f"{pdf_path.stem}_page_{idx}.png")
            pil_img.save(tmp_page_img, format="PNG")
            try:
                txt, engine = extract_text_from_image_path(tmp_page_img)
                engine_used = f"pypdfium2+{engine}"
                if txt:
                    ocr_texts.append(txt)
            finally:
                tmp_page_img.unlink(missing_ok=True)
    finally:
        pdf_doc.close()

    return clean_text("\n".join(ocr_texts)), engine_used


def _parse_date_flexible(raw: str) -> Optional[datetime]:
    raw_clean = raw.strip()
    for fmt in (
        "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d",
        "%d %b %Y", "%d-%b-%Y", "%d %B %Y", "%d-%B-%Y",
    ):
        try:
            return datetime.strptime(raw_clean, fmt)
        except ValueError:
            continue
    return None


def _add_years_safe(dt: datetime, years: int) -> datetime:
    try:
        return dt.replace(year=dt.year + years)
    except ValueError:
        # Handle Feb 29 -> Feb 28 cleanly
        return dt.replace(year=dt.year + years, day=28)


_DOC_RENEWAL_GUIDES: Dict[str, Dict[str, Any]] = {
    "income_certificate": {
        "official_portal_name": "Nadakacheri / Seva Sindhu (State Revenue Dept)",
        "official_renewal_url": "https://nadakacheri.karnataka.gov.in/",
        "renewal_fee": "₹40 statutory fee (Karnataka Nadakacheri / Atalji Kendra)",
        "validity_rule": {
            "en": "Income Certificates are generally valid for 1 to 5 years depending on state (5 years in Karnataka under Revenue rules).",
            "kn": "ಆದಾಯ ಪ್ರಮಾಣಪತ್ರವು ರಾಜ್ಯ ನಿಯಮದಂತೆ ಸಾಮಾನ್ಯವಾಗಿ 1 ರಿಂದ 5 ವರ್ಷಗಳವರೆಗೆ (ಕರ್ನಾಟಕದಲ್ಲಿ 5 ವರ್ಷಗಳು) ಮಾನ್ಯವಾಗಿರುತ್ತದೆ.",
            "hi": "आय प्रमाण पत्र राज्य के नियमों के अनुसार सामान्यतः 1 से 5 वर्ष (कर्नाटक में 5 वर्ष) तक वैध रहता है।",
        },
        "renewal_steps": {
            "en": [
                "Visit https://nadakacheri.karnataka.gov.in/ (Karnataka) or your state e-District / Seva Sindhu portal.",
                "Select 'Apply Online' -> 'Income Certificate', verify Aadhaar OTP, and upload fresh salary/income declaration & Ration Card/PoA.",
                "Pay the ₹40 fee and track status with your RD acknowledgement number (Sakala SLA up to 21 working days).",
            ],
            "kn": [
                "https://nadakacheri.karnataka.gov.in/ (ಕರ್ನಾಟಕ) ಅಥವಾ ನಿಮ್ಮ ರಾಜ್ಯದ ಇ-ಡಿಸ್ಟ್ರಿಕ್ಟ್ ಪೋರ್ಟಲ್‌ಗೆ ಭೇಟಿ ನೀಡಿ.",
                "'Apply Online' -> 'Income Certificate' ಆಯ್ಕೆಮಾಡಿ, ಆಧಾರ್ OTP ಮೂಲಕ ಪರಿಶೀಲಿಸಿ, ಆದಾಯ ಘೋಷಣೆ ಮತ್ತು ರೇಷನ್ ಕಾರ್ಡ್ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ.",
                "₹40 ಶುಲ್ಕ ಪಾವತಿಸಿ ಹಾಗೂ RD ಸ್ವೀಕೃತಿ ಸಂಖ್ಯೆಯೊಂದಿಗೆ ಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಿ (ಸಕಾಲ ಗಡುವು 21 ಕೆಲಸದ ದಿನಗಳು).",
            ],
            "hi": [
                "https://nadakacheri.karnataka.gov.in/ (कर्नाटक) या अपने राज्य के ई-डिस्ट्रिक्ट पोर्टल पर जाएं।",
                "'Apply Online' -> 'Income Certificate' चुनें, आधार OTP सत्यापित करें और आय घोषणा व राशन कार्ड अपलोड करें।",
                "₹40 शुल्क जमा करें और RD नंबर से स्थिति ट्रैक करें (सकाला समय-सीमा 21 कार्य दिवस)।",
            ],
        },
    },
    "caste_certificate": {
        "official_portal_name": "Nadakacheri / State Revenue Dept",
        "official_renewal_url": "https://nadakacheri.karnataka.gov.in/",
        "renewal_fee": "₹40 statutory fee if re-applying/re-printing; Caste status does not normally expire.",
        "validity_rule": {
            "en": "Standalone Caste Certificates generally have lifetime validity; however, combined Caste-cum-Income certificates (OBC/2A/3A/3B) require fresh income renewal every 5 years (or annual OBC-NCL renewal).",
            "kn": "ಜಾತಿ ಪ್ರಮಾಣಪತ್ರವು ಸಾಮಾನ್ಯವಾಗಿ ಆಜೀವ ಮಾನ್ಯತೆ ಹೊಂದಿರುತ್ತದೆ; ಆದರೆ ಆದಾಯ-ಸಹಿತ ಜಾತಿ ಪ್ರಮಾಣಪತ್ರವನ್ನು (OBC/2A/3A) ಪ್ರತಿ 5 ವರ್ಷಗಳಿಗೊಮ್ಮೆ ನವೀಕರಿಸಬೇಕು.",
            "hi": "जाति प्रमाण पत्र सामान्यतः आजीवन वैध रहता है; लेकिन आय-सह-जाति प्रमाण पत्र (OBC/NCL) को हर 5 वर्ष या आवश्यकता अनुसार नवीनीकृत कराना होता है।",
        },
        "renewal_steps": {
            "en": [
                "If your combined Caste & Income validity has lapsed or a fresh RD certificate is requested, apply on https://nadakacheri.karnataka.gov.in/.",
                "Upload Aadhaar, Ration Card, school TC/caste proof, and pay ₹40 fee.",
            ],
            "kn": [
                "ಹೊಸ RD ಸಂಖ್ಯೆ ಅಥವಾ ಆದಾಯ-ಸಹಿತ ನವೀಕರಣ ಬೇಕಿದ್ದರೆ https://nadakacheri.karnataka.gov.in/ ನಲ್ಲಿ ಅರ್ಜಿ ಸಲ್ಲಿಸಿ.",
                "ಆಧಾರ್, ರೇಷನ್ ಕಾರ್ಡ್, ಶಾಲಾ ಟಿಸಿ/ಜಾತಿ ದಾಖಲೆ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ₹40 ಶುಲ್ಕ ಪಾವತಿಸಿ.",
            ],
            "hi": [
                "यदि नया RD नंबर या आय-समेकित नवीनीकरण आवश्यक हो, तो https://nadakacheri.karnataka.gov.in/ पर आवेदन करें।",
                "आधार, राशन कार्ड, स्कूल टीसी/जाति प्रमाण अपलोड करें और ₹40 शुल्क जमा करें।",
            ],
        },
    },
    "driving_licence": {
        "official_portal_name": "Parivahan Sewa / Sarathi (MoRTH)",
        "official_renewal_url": "https://parivahan.gov.in/",
        "renewal_fee": "Approx ₹400 on Sarathi Parivahan (plus Form 1A medical fee if age >= 40)",
        "validity_rule": {
            "en": "Non-transport Driving Licence validity depends on issue date & age (typically up to 20 years or age 40/50, then renewed every 10/5 years); Transport DL is valid for 5 years. Can be renewed within 1 year before or after expiry (penalty applies after grace period).",
            "kn": "ನಾನ್-ಟ್ರಾನ್ಸ್‌ಪೋರ್ಟ್ ಡ್ರೈವಿಂಗ್ ಲೈಸೆನ್ಸ್ ವಯಸ್ಸಿನ ಆಧಾರದ ಮೇಲೆ ಮಾನ್ಯವಾಗಿರುತ್ತದೆ (ನಂತರ 10/5 ವರ್ಷಕ್ಕೆ ನವೀಕರಣ); ಟ್ರಾನ್ಸ್‌ಪೋರ್ಟ್ DL 5 ವರ್ಷ ಮಾನ್ಯವಾಗಿರುತ್ತದೆ.",
            "hi": "नॉन-ट्रांसपोर्ट ड्राइविंग लाइसेंस आयु के अनुसार वैध होता है (बाद में 10/5 वर्ष पर नवीनीकरण); ट्रांसपोर्ट DL 5 वर्ष के लिए वैध होता है।",
        },
        "renewal_steps": {
            "en": [
                "Visit https://parivahan.gov.in/ -> Online Services -> Driving Licence Related Services.",
                "Choose your State, click 'Apply for DL Renewal', enter DL Number & Date of Birth.",
                "Upload Form 1 / Form 1A medical certificate (mandatory if age >= 40 or Transport DL) and pay renewal fee online.",
            ],
            "kn": [
                "https://parivahan.gov.in/ -> Online Services -> Driving Licence Related Services ತೆರೆಯಿರಿ.",
                "ನಿಮ್ಮ ರಾಜ್ಯವನ್ನು ಆಯ್ಕೆಮಾಡಿ 'Apply for DL Renewal' ಕ್ಲಿಕ್ ಮಾಡಿ, DL ಸಂಖ್ಯೆ ಮತ್ತು ಜನ್ಮ ದಿನಾಂಕ ನಮೂದಿಸಿ.",
                "ಅಗತ್ಯವಿದ್ದಲ್ಲಿ Form 1/1A ವೈದ್ಯಕೀಯ ಪ್ರಮಾಣಪತ್ರ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಆನ್‌ಲೈನ್ ಶುಲ್ಕ ಪಾವತಿಸಿ.",
            ],
            "hi": [
                "https://parivahan.gov.in/ -> Online Services -> Driving Licence Related Services खोलें।",
                "अपना राज्य चुनें, 'Apply for DL Renewal' पर क्लिक करें और DL नंबर व जन्म तिथि दर्ज करें।",
                "आवश्यक होने पर Form 1/1A मेडिकल प्रमाण पत्र अपलोड करें और ऑनलाइन शुल्क भुगतान करें।",
            ],
        },
    },
    "aadhaar_card": {
        "official_portal_name": "myAadhaar (UIDAI)",
        "official_renewal_url": "https://myaadhaar.uidai.gov.in/",
        "renewal_fee": "Document Update on myAadhaar: Free online until June 14, 2027 (₹75 at Aadhaar Seva Kendra); MBU free at ages 5-7 & 15-17 (free waiver until Sept 30, 2027).",
        "validity_rule": {
            "en": "Aadhaar numbers never expire; however, UIDAI strongly advises updating Proof of Identity & Address every 10 years, and completing Mandatory Biometric Updates at ages 5 and 15.",
            "kn": "ಆಧಾರ್ ಸಂಖ್ಯೆ ಎಂದಿಗೂ ಅವಧಿ ಮುಗಿಯುವುದಿಲ್ಲ; ಆದರೆ ಪ್ರತಿ 10 ವರ್ಷಕ್ಕೊಮ್ಮೆ ಗುರುತು/ವಿಳಾಸ ದಾಖಲೆಗಳನ್ನು ಹಾಗೂ 5 ಮತ್ತು 15ನೇ ವಯಸ್ಸಿನಲ್ಲಿ ಬಯೋಮೆಟ್ರಿಕ್ ನವೀಕರಿಸಲು UIDAI ಸೂಚಿಸುತ್ತದೆ.",
            "hi": "आधार नंबर कभी समाप्त (एक्सपायर) नहीं होता; लेकिन UIDAI हर 10 साल में पहचान/पते के दस्तावेज़ और 5 व 15 वर्ष की आयु में बायोमेट्रिक अपडेट करने की सलाह देता है।",
        },
        "renewal_steps": {
            "en": [
                "Log in at https://myaadhaar.uidai.gov.in/ with your Aadhaar OTP and select 'Document Update' to keep PoI/PoA active.",
                "For child biometric update or mobile/photo/DoB updates, book a slot at https://appointments.uidai.gov.in/.",
            ],
            "kn": [
                "https://myaadhaar.uidai.gov.in/ ನಲ್ಲಿ ಲಾಗಿನ್ ಆಗಿ 'Document Update' ಮೂಲಕ PoI/PoA ನವೀಕರಿಸಿ.",
                "ಮಕ್ಕಳ ಬಯೋಮೆಟ್ರಿಕ್ ಅಥವಾ ಮೊಬೈಲ್/ಫೋಟೋ/ಜನ್ಮ ದಿನಾಂಕ ಬದಲಾವಣೆಗೆ https://appointments.uidai.gov.in/ ನಲ್ಲಿ ಸ್ಲಾಟ್ ಬುಕ್ ಮಾಡಿ.",
            ],
            "hi": [
                "https://myaadhaar.uidai.gov.in/ पर लॉग इन करें और 'Document Update' से पहचान/पता दस्तावेज़ अपडेट करें।",
                "बायोमेट्रिक या मोबाइल/फोटो/जन्म तिथि अपडेट के लिए https://appointments.uidai.gov.in/ पर अपॉइंटमेंट बुक करें।",
            ],
        },
    },
    "passport": {
        "official_portal_name": "Passport Seva (MEA)",
        "official_renewal_url": "https://passportindia.gov.in/",
        "renewal_fee": "₹1,500 normal (36 pages, 10-year adult) / ₹3,500 Tatkaal",
        "validity_rule": {
            "en": "Indian adult passports are valid for 10 years (5 years for minors). Re-issue can be applied up to 1 year before expiry or within 3 years after expiry.",
            "kn": "ಭಾರತೀಯ ವಯಸ್ಕರ ಪಾಸ್‌ಪೋರ್ಟ್ 10 ವರ್ಷಗಳು (ಅಪ್ರಾಪ್ತರಿಗೆ 5 ವರ್ಷ) ಮಾನ್ಯವಾಗಿರುತ್ತದೆ. ಅವಧಿ ಮುಗಿಯುವ 1 ವರ್ಷ ಮೊದಲು ನವೀಕರಣಕ್ಕೆ ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು.",
            "hi": "भारतीय वयस्क पासपोर्ट 10 वर्ष (नाबालिगों के लिए 5 वर्ष) तक वैध रहता है। समाप्ति से 1 वर्ष पहले री-इश्यू आवेदन किया जा सकता है।",
        },
        "renewal_steps": {
            "en": [
                "Register/login on https://passportindia.gov.in/ and select 'Apply for Fresh Passport / Re-issue of Passport'.",
                "Fill online form, pay fee, book PSK/POPSK appointment, and carry old passport + current address/ID originals.",
            ],
            "kn": [
                "https://passportindia.gov.in/ ನಲ್ಲಿ ಲಾಗಿನ್ ಆಗಿ 'Re-issue of Passport' ಆಯ್ಕೆಮಾಡಿ.",
                "ಫಾರ್ಮ್ ಭರ್ತಿ ಮಾಡಿ, ಶುಲ್ಕ ಪಾವತಿಸಿ, PSK ಅಪಾಯಿಂಟ್‌ಮೆಂಟ್ ದಿನ ಹಳೆಯ ಪಾಸ್‌ಪೋರ್ಟ್ ಮತ್ತು ಮೂಲ ದಾಖಲೆಗಳನ್ನು ತೆಗೆದುಕೊಂಡು ಹೋಗಿ.",
            ],
            "hi": [
                "https://passportindia.gov.in/ पर लॉग इन करें और 'Re-issue of Passport' चुनें।",
                "फॉर्म भरें, शुल्क जमा करें और PSK अपॉइंटमेंट पर पुराना पासपोर्ट व मूल दस्तावेज़ साथ ले जाएं।",
            ],
        },
    },
    "ration_card": {
        "official_portal_name": "NFSA / Ahara Karnataka (Food & Civil Supplies)",
        "official_renewal_url": "https://nfsa.gov.in/",
        "renewal_fee": "Free online e-KYC / updates on state Food & Civil Supplies portals",
        "validity_rule": {
            "en": "Ration cards do not have a fixed calendar expiry, but mandatory periodic e-KYC (Aadhaar biometric/OTP verification of all family members) is required to keep BPL/PHH benefits active.",
            "kn": "ರೇಷನ್ ಕಾರ್ಡ್‌ಗೆ ನಿರ್ದಿಷ್ಟ ಅವಧಿ ಮುಕ್ತಾಯವಿಲ್ಲದಿದ್ದರೂ, ಸಕ್ರಿಯವಾಗಿರಲು ಕುಟುಂಬದ ಎಲ್ಲ ಸದಸ್ಯರ e-KYC ಕಡ್ಡಾಯವಾಗಿದೆ.",
            "hi": "राशन कार्ड की कोई निश्चित एक्सपायरी तिथि नहीं होती, लेकिन इसे सक्रिय रखने के लिए परिवार के सभी सदस्यों का e-KYC कराना आवश्यक है।",
        },
        "renewal_steps": {
            "en": [
                "Check card & e-KYC status at https://ahara.karnataka.gov.in/ (Karnataka) or state portals linked via https://nfsa.gov.in/.",
                "Complete Aadhaar e-KYC for missing family members at an authorized Fair Price Shop (Ration Depot) or Grama One.",
            ],
            "kn": [
                "https://ahara.karnataka.gov.in/ ಅಥವಾ https://nfsa.gov.in/ ನಲ್ಲಿ ಕಾರ್ಡ್ ಮತ್ತು e-KYC ಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಿ.",
                "ಬಾಕಿ ಇರುವ ಸದಸ್ಯರ ಆಧಾರ್ e-KYC ಅನ್ನು ನ್ಯಾಯಬೆಲೆ ಅಂಗಡಿ ಅಥವಾ ಗ್ರಾಮ ಒನ್‌ನಲ್ಲಿ ಪೂರ್ಣಗೊಳಿಸಿ.",
            ],
            "hi": [
                "https://ahara.karnataka.gov.in/ या https://nfsa.gov.in/ पर कार्ड व e-KYC स्थिति जांचें।",
                "बाकी सदस्यों का आधार e-KYC राशन दुकान या CSC/ग्राम वन पर पूरा कराएं।",
            ],
        },
    },
    "pan_card": {
        "official_portal_name": "Income Tax e-Filing / Protean / UTIITSL",
        "official_renewal_url": "https://www.incometax.gov.in/",
        "renewal_fee": "Lifetime valid; reprint/correction ₹50–₹107 (Aadhaar-PAN linking fee ₹1,000 if unlinked past deadline)",
        "validity_rule": {
            "en": "PAN is valid for lifetime and never requires renewal; ensure Aadhaar-PAN linking is active on incometax.gov.in so your PAN stays operative.",
            "kn": "PAN ಕಾರ್ಡ್ ಆಜೀವ ಮಾನ್ಯವಾಗಿರುತ್ತದೆ; PAN ಸಕ್ರಿಯವಾಗಿರಲು incometax.gov.in ನಲ್ಲಿ ಆಧಾರ್-PAN ಲಿಂಕ್ ಆಗಿದೆಯೇ ಖಚಿತಪಡಿಸಿಕೊಳ್ಳಿ.",
            "hi": "PAN कार्ड आजीवन वैध रहता है और नवीनीकरण की जरूरत नहीं होती; इसे सक्रिय रखने हेतु आधार-PAN लिंक होना सुनिश्चित करें।",
        },
        "renewal_steps": {
            "en": [
                "Verify your Aadhaar-PAN link status free under Quick Links -> 'Link Aadhaar Status' on https://www.incometax.gov.in/.",
            ],
            "kn": [
                "https://www.incometax.gov.in/ ನಲ್ಲಿ 'Link Aadhaar Status' ಮೂಲಕ ಆಧಾರ್-PAN ಲಿಂಕ್ ಸ್ಥಿತಿಯನ್ನು ಉಚಿತವಾಗಿ ಪರಿಶೀಲಿಸಿ.",
            ],
            "hi": [
                "https://www.incometax.gov.in/ पर 'Link Aadhaar Status' से अपना आधार-PAN लिंक स्टेटस मुफ्त जांचें।",
            ],
        },
    },
    "voter_id": {
        "official_portal_name": "Election Commission Voters Portal (ECI)",
        "official_renewal_url": "https://voters.eci.gov.in/",
        "renewal_fee": "Free on voters.eci.gov.in (Form 8 for address shift/reprint)",
        "validity_rule": {
            "en": "Voter ID (EPIC) is lifetime valid unless your constituency/address changes or name is removed from electoral rolls.",
            "kn": "ಮತದಾರರ ಗುರುತಿನ ಚೀಟಿ (EPIC) ಆಜೀವ ಮಾನ್ಯವಾಗಿದೆ; ವಿಳಾಸ ಬದಲಾದಲ್ಲಿ Form 8 ಮೂಲಕ ನವೀಕರಿಸಬಹುದು.",
            "hi": "वोटर आईडी (EPIC) आजीवन वैध है; पता बदलने पर Form 8 से मुफ्त अपडेट कराया जा सकता है।",
        },
        "renewal_steps": {
            "en": [
                "Verify your active electoral roll entry or submit Form 8 for address correction/e-EPIC reprint free on https://voters.eci.gov.in/.",
            ],
            "kn": [
                "https://voters.eci.gov.in/ ನಲ್ಲಿ ಮತದಾರರ ಪಟ್ಟಿಯಲ್ಲಿ ಹೆಸರು ಪರಿಶೀಲಿಸಿ ಅಥವಾ ವಿಳಾಸ ಬದಲಾವಣೆಗೆ Form 8 ಸಲ್ಲಿಸಿ.",
            ],
            "hi": [
                "https://voters.eci.gov.in/ पर मतदाता सूची में अपना नाम जांचें या पता सुधार के लिए Form 8 भरें।",
            ],
        },
    },
}


def enrich_validity_and_renewal(doc_type: str, fields: Dict[str, Any]) -> Dict[str, Any]:
    """Compute expiry status, days remaining, and official renewal instructions cleanly."""
    out = dict(fields)
    today = datetime.now().date()
    warnings: List[str] = []

    issue_dt = _parse_date_flexible(str(out["issue_date"])) if out.get("issue_date") else None
    expiry_dt = _parse_date_flexible(str(out["expiry_date"])) if out.get("expiry_date") else None
    expiry_source = out.get("expiry_source") or ("printed" if expiry_dt else None)

    state_lower = str(out.get("state") or "").lower()

    # If no explicit expiry date was printed, apply conservative documented standard rules (marked explicitly as estimated_rule)
    if not expiry_dt and issue_dt:
        if doc_type == "income_certificate":
            years = 5 if state_lower == "karnataka" or not state_lower else 1
            expiry_dt = _add_years_safe(issue_dt, years)
            out["expiry_date"] = expiry_dt.strftime("%d/%m/%Y")
            expiry_source = "estimated_rule"
        elif doc_type == "passport":
            expiry_dt = _add_years_safe(issue_dt, 10)
            out["expiry_date"] = expiry_dt.strftime("%d/%m/%Y")
            expiry_source = "estimated_rule"

    if expiry_source:
        out["expiry_source"] = expiry_source

    if expiry_dt:
        days_left = (expiry_dt.date() - today).days
        out["days_until_expiry"] = days_left
        if days_left < 0:
            out["validity_status"] = "expired"
            warnings.append(
                f"Document expired on {out['expiry_date']} ({abs(days_left)} days ago). Renewal is required before applying."
            )
        elif days_left <= 90:
            out["validity_status"] = "expiring_soon"
            warnings.append(
                f"Document expires soon on {out['expiry_date']} ({days_left} days left). Start renewal on the official portal."
            )
        else:
            out["validity_status"] = "active"
    elif doc_type in {"aadhaar_card", "pan_card", "voter_id", "caste_certificate", "marksheet", "birth_certificate", "land_record"}:
        out["validity_status"] = "no_fixed_expiry"
    else:
        out["validity_status"] = "verify_on_portal"

    # Also warn for income certificate if >5 years old and not explicitly confirmed active via printed/citizen expiry date
    if issue_dt and doc_type == "income_certificate" and out.get("validity_status") != "active":
        age_days = (today - issue_dt.date()).days
        if age_days > 365 * 5 and not any("expired" in w.lower() for w in warnings):
            warnings.append(
                f"Detected issue date {out['issue_date']} is over 5 years old; income certificates typically require renewal every 1-5 years."
            )

    guide = _DOC_RENEWAL_GUIDES.get(doc_type) or {
        "official_portal_name": "National Government Services Portal (services.india.gov.in)",
        "official_renewal_url": "https://services.india.gov.in/",
        "renewal_fee": "Depends on the issuing Central or State department; check the official portal.",
        "validity_rule": {
            "en": "Check whether your document specifies an issue or validity date with the issuing department portal.",
            "kn": "ನಿಮ್ಮ ದಾಖಲೆಯ ಮಾನ್ಯತೆಯ ಅವಧಿಯನ್ನು ಸಂಬಂಧಿಸಿದ ಸರ್ಕಾರಿ ಇಲಾಖೆಯ ಪೋರ್ಟಲ್‌ನಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
            "hi": "अपने दस्तावेज़ की वैधता तिथि संबंधित सरकारी विभाग के पोर्टल पर सत्यापित करें।",
        },
        "renewal_steps": {
            "en": [
                "Search the document name on https://services.india.gov.in/ or https://www.digilocker.gov.in/ to locate your state's issuing/renewal portal.",
            ],
            "kn": [
                "ನವೀಕರಣ ಪೋರ್ಟಲ್ ಹುಡುಕಲು https://services.india.gov.in/ ಅಥವಾ https://www.digilocker.gov.in/ ನಲ್ಲಿ ದಾಖಲೆಯ ಹೆಸರನ್ನು ಹುಡುಕಿ.",
            ],
            "hi": [
                "नवीनीकरण पोर्टल खोजने के लिए https://services.india.gov.in/ या https://www.digilocker.gov.in/ पर दस्तावेज़ खोजें।",
            ],
        },
    }

    out["renewal_info"] = {
        "renewal_required": out.get("validity_status") in {"expired", "expiring_soon"} or doc_type in {"income_certificate", "driving_licence", "passport"},
        "official_portal_name": guide["official_portal_name"],
        "official_renewal_url": guide["official_renewal_url"],
        "renewal_fee": guide["renewal_fee"],
        "validity_rule": guide["validity_rule"],
        "renewal_steps": guide["renewal_steps"],
    }

    if warnings:
        out["expiry_warnings"] = warnings
    else:
        out.pop("expiry_warnings", None)
    return out


def parse_document_fields(raw_text: str, filename: str = "") -> Tuple[str, Dict[str, Any]]:
    """
    Extract comprehensive structured fields (identity, numbers, issue/expiry dates,
    validity status, and renewal instructions) from untrusted OCR text cleanly.
    Masks 12-digit Aadhaar numbers so sensitive numbers are never stored raw.
    """
    masked_text = re.sub(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b", r"XXXX-XXXX-\3", raw_text)
    lowered = f"{filename} {masked_text}".lower()

    doc_type = "general_document"
    if any(k in lowered for k in ["income certificate", "annual income", "family income", "income & caste", "tehsildar"]):
        doc_type = "income_certificate"
    elif any(k in lowered for k in ["caste certificate", "scheduled caste", "scheduled tribe", "backward class", "jati praman"]):
        doc_type = "caste_certificate"
    elif any(k in lowered for k in ["driving licence", "driving license", "learner licence", "dl no", "parivahan", "motor vehicles", "rto"]):
        doc_type = "driving_licence"
    elif any(k in lowered for k in ["aadhaar", "uidai", "unique identification", "enrolment no", "vid:"]):
        doc_type = "aadhaar_card"
    elif any(k in lowered for k in ["permanent account number", "income tax department", "pan card"]):
        doc_type = "pan_card"
    elif any(k in lowered for k in ["voter", "election commission", "electors photo identity", "epic no", "epic"]):
        doc_type = "voter_id"
    elif any(k in lowered for k in ["passport", "republic of india", "type p", "passport no"]):
        doc_type = "passport"
    elif any(k in lowered for k in ["ration card", "antyodaya", "nfsa", "ahara", "priority household"]):
        doc_type = "ration_card"
    elif any(k in lowered for k in ["marksheet", "marks card", "mark sheet", "sslc", "puc", "board of", "cgpa", "semester"]):
        doc_type = "marksheet"
    elif any(k in lowered for k in ["rtc", "pahani", "khasra", "khatauni", "land record", "cultivable land"]):
        doc_type = "land_record"
    elif any(k in lowered for k in ["passbook", "ifsc", "bank account", "dbt", "branch"]):
        doc_type = "bank_passbook"
    elif any(k in lowered for k in ["birth certificate", "registrar of births"]):
        doc_type = "birth_certificate"
    elif any(k in lowered for k in ["age proof", "identity card"]):
        doc_type = "age_or_id_proof"

    fields: Dict[str, Any] = {"document_type": doc_type}

    _stop = r"(?=\s*(?:Father|Mother|Spouse|Guardian|S/O|D/O|W/O|C/O|Certificate|Cert\s*No|RD\s*No|DL\s*No|EPIC|Passport|Ration|Annual|Income|State|District|Issue|Valid|Expiry|Date\s+of|DOB|Gender|Address|\n|,|$))"

    # Holder name
    m_name = re.search(
        rf"(?:holder\s+name|applicant\s+name|student\s+name|name\s*[:\-]\s*|certify\s+that\s+(?:shri|smt|kumari|mr|ms)?\.?\s*)\s*[:\-]?\s*([A-Za-z][A-Za-z. ]{{2,45}}?){_stop}",
        masked_text,
        re.IGNORECASE,
    )
    if m_name:
        fields["holder_name"] = m_name.group(1).strip()[:60]

    # Father / Spouse / Guardian name
    m_rel = re.search(
        rf"(?:father(?:'s)?\s*name|mother(?:'s)?\s*name|s/o|d/o|w/o|c/o|guardian)\s*[:\-]?\s*([A-Za-z][A-Za-z. ]{{2,45}}?){_stop}",
        masked_text,
        re.IGNORECASE,
    )
    if m_rel:
        fields["father_or_spouse_name"] = m_rel.group(1).strip()[:60]

    # Gender
    m_gender = re.search(r"\b(Male|Female|Transgender)\b", masked_text, re.IGNORECASE)
    if m_gender:
        fields["gender"] = m_gender.group(1).title()

    # Date of Birth
    m_dob = re.search(
        r"(?:dob|date\s+of\s+birth|birth\s+date|year\s+of\s+birth)\s*[:\-]?\s*(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2}|\d{4})",
        masked_text,
        re.IGNORECASE,
    )
    if m_dob:
        fields["date_of_birth"] = m_dob.group(1).strip()

    # Income extraction
    m_inc = re.search(r"(?:annual\s+income|family\s+income|income\s*[:\-]|rs\.?|inr|₹)\s*([\d,]{4,10})", masked_text, re.IGNORECASE)
    if m_inc:
        digits = m_inc.group(1).replace(",", "")
        if digits.isdigit():
            fields["annual_income"] = int(digits)

    # Caste / Category
    m_cat = re.search(r"\b(SC|ST|OBC|Category-?1|2A|2B|3A|3B|EWS)\b", masked_text, re.IGNORECASE)
    if m_cat:
        fields["caste_category"] = m_cat.group(1).upper()

    # Document / Certificate / RD / DL / EPIC / PAN number extraction
    m_cert = re.search(
        r"(?:rd\s*(?:no|number)|certificate\s*(?:no|id|number)|dl\s*(?:no|number)|licence\s*(?:no|number)|epic\s*(?:no|number)|passport\s*(?:no|number)|ration\s*card\s*(?:no|number)|reg(?:istration)?\s*(?:no|number)|document\s*(?:no|number))\s*[:\-#]?\s*([A-Z0-9\-\/]{5,26})",
        masked_text,
        re.IGNORECASE,
    )
    if m_cert:
        fields["certificate_number"] = m_cert.group(1).strip()
    else:
        m_pan = re.search(r"\b([A-Z]{5}\d{4}[A-Z])\b", masked_text)
        if m_pan:
            raw_pan = m_pan.group(1)
            fields["certificate_number"] = f"{raw_pan[:2]}XXX{raw_pan[5:]}"

    # Issuing authority
    for auth_label in [
        "Tahsildar", "Nadakacheri", "Atalji Janasnehi Kendra", "UIDAI",
        "Unique Identification Authority of India", "Income Tax Department",
        "Election Commission of India", "Transport Department", "RTO",
        "Regional Passport Office", "Food and Civil Supplies", "Revenue Department",
    ]:
        if auth_label.lower() in lowered:
            fields["issuing_authority"] = auth_label
            break

    # Label-aware Issue Date and Printed Expiry Date extraction
    date_pat = r"(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})"
    m_issue = re.search(rf"(?:issue\s*date|date\s+of\s+issue|issued\s+on|doi)\s*[:\-]?\s*{date_pat}", masked_text, re.IGNORECASE)
    m_expiry = re.search(
        rf"(?:valid\s*(?:till|upto|up\s*to|until|through|thru)|expiry\s*(?:date)?|exp\.?\s*date|date\s+of\s+expiry|validity\s*(?:date|till)?)\s*[:\-]?\s*{date_pat}",
        masked_text,
        re.IGNORECASE,
    )

    all_dates = re.findall(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b", masked_text)
    if all_dates:
        fields["dates_detected"] = all_dates[:6]

    if m_issue:
        fields["issue_date"] = m_issue.group(1).strip()
    elif all_dates:
        dob_val = fields.get("date_of_birth")
        non_dob = [d for d in all_dates if d != dob_val]
        if non_dob:
            fields["issue_date"] = non_dob[0]

    if m_expiry:
        fields["expiry_date"] = m_expiry.group(1).strip()
        fields["expiry_source"] = "printed"

    # Explicit "Valid for X years" phrase fallback
    if not fields.get("expiry_date") and fields.get("issue_date"):
        m_vyears = re.search(r"valid\s+for\s+(\d{1,2})\s+years?", lowered)
        if m_vyears:
            iss_dt = _parse_date_flexible(fields["issue_date"])
            if iss_dt:
                exp_dt = _add_years_safe(iss_dt, int(m_vyears.group(1)))
                fields["expiry_date"] = exp_dt.strftime("%d/%m/%Y")
                fields["expiry_source"] = "printed"

    # Percentage / percentile extraction for marksheets
    m_pct = re.search(r"(\d{2}(?:\.\d{1,2})?)\s*%", masked_text)
    if m_pct:
        fields["percentage_detected"] = float(m_pct.group(1))

    # State & PIN code detection
    for st in [
        "Karnataka", "Maharashtra", "Tamil Nadu", "Kerala", "Andhra Pradesh",
        "Telangana", "Delhi", "Uttar Pradesh", "Gujarat", "Rajasthan", "West Bengal", "Bihar",
    ]:
        if st.lower() in lowered:
            fields["state"] = st
            break

    m_pin = re.search(r"\b([1-8]\d{5})\b", masked_text)
    if m_pin:
        fields["pincode"] = m_pin.group(1)

    m_addr = re.search(r"(?:address|residence)\s*[:\-]\s*([^\n]{6,120})", masked_text, re.IGNORECASE)
    if m_addr:
        fields["address"] = m_addr.group(1).strip()[:120]

    enriched = enrich_validity_and_renewal(doc_type, fields)
    return doc_type, enriched


async def validate_and_process_upload(upload: UploadFile) -> Dict[str, Any]:
    """Validate file size/type, save to temp storage, run OCR/PDF extraction, and parse fields."""
    settings = get_settings()
    filename = Path(upload.filename or "document.bin").name
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'. Allowed formats: PDF, JPG, JPEG, PNG.",
        )

    if upload.content_type and upload.content_type.lower() not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{upload.content_type}'. Allowed formats: PDF, JPG, JPEG, PNG.",
        )

    content = await upload.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded file is empty.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds maximum limit of {settings.MAX_UPLOAD_SIZE_MB} MB.",
        )

    # Validate magic bytes
    if ext == ".pdf" and not content.lstrip().startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File extension is .pdf but file header is not a valid PDF document.",
        )

    temp_dir = Path(settings.TEMP_UPLOAD_DIR)
    temp_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4()}_{re.sub(r'[^A-Za-z0-9._-]', '_', filename)}"
    temp_path = temp_dir / safe_name
    temp_path.write_bytes(content)

    # Validate image integrity with Pillow
    if ext in {".jpg", ".jpeg", ".png"}:
        try:
            with Image.open(temp_path) as im:
                im.verify()
        except Exception:
            temp_path.unlink(missing_ok=True)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded image file is corrupted or unreadable.",
            )

    if ext == ".pdf":
        extracted_text, ocr_engine = extract_text_from_pdf_path(temp_path)
    else:
        extracted_text, ocr_engine = extract_text_from_image_path(temp_path)

    # Mask any 12-digit Aadhaar-like numbers before storing or returning extracted OCR text
    safe_extracted_text = re.sub(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b", r"XXXX-XXXX-\3", extracted_text)
    doc_type, extracted_fields = parse_document_fields(safe_extracted_text, filename=filename)
    if ocr_engine == "ocr-binary-missing" and not safe_extracted_text:
        extracted_fields["ocr_warning"] = (
            "Image OCR binary is unavailable in the current runtime environment. "
            "Upload a searchable PDF or edit/enter document details manually below."
        )

    return {
        "filename": filename,
        "content_type": upload.content_type or "application/octet-stream",
        "file_size_bytes": len(content),
        "temp_path": str(temp_path),
        "document_type": doc_type,
        "extracted_text": safe_extracted_text,
        "extracted_fields": extracted_fields,
        "ocr_engine": ocr_engine,
    }


def delete_temp_file_safely(temp_path_str: Optional[str]) -> bool:
    if not temp_path_str:
        return False
    settings = get_settings()
    base = Path(settings.TEMP_UPLOAD_DIR).resolve()
    target = Path(temp_path_str).resolve()
    try:
        target.relative_to(base)
    except ValueError:
        return False
    if target.exists() and target.is_file():
        target.unlink()
        return True
    return False


def analyze_documents_for_scheme(
    scheme: Scheme,
    available_docs: List[str],
    extracted_fields: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compare citizen's extracted/confirmed documents against scheme requirements."""
    fields = extracted_fields or {}
    available_lower = [d.lower() for d in available_docs]

    matched: List[str] = []
    missing: List[str] = []
    warnings: List[str] = list(fields.get("expiry_warnings") or [])

    doc_type_keywords = {
        "income_certificate": ["income"],
        "caste_certificate": ["caste"],
        "marksheet": ["marksheet", "marks", "12th", "class 12", "degree", "diploma", "academic"],
        "ration_card": ["ration", "bpl"],
        "land_record": ["land", "khasra", "khatauni", "rtc", "lease"],
        "bank_passbook": ["bank", "passbook"],
        "age_or_id_proof": ["aadhaar", "identity", "age", "voter", "pan", "citizenship", "driving", "passport", "birth"],
        "aadhaar_card": ["aadhaar", "identity", "address", "age"],
        "pan_card": ["pan", "identity", "income tax"],
        "driving_licence": ["driving", "identity", "address", "age"],
        "voter_id": ["voter", "identity", "address", "age", "epic"],
        "passport": ["passport", "identity", "address", "age", "citizenship"],
        "birth_certificate": ["birth", "age"],
    }

    inferred_type = str(fields.get("document_type") or "")
    expanded_keywords = list(doc_type_keywords.get(inferred_type, []))

    for req in scheme.required_documents:
        req_lower = req.document_name.lower()
        is_hit = any(
            any(tok in av for tok in req_lower.split() if len(tok) > 3)
            for av in available_lower
        ) or any(kw in req_lower for kw in expanded_keywords)

        if is_hit:
            matched.append(req.document_name)
        else:
            missing.append(
                f"{req.document_name}"
                + (f" — Obtain from: {req.obtain_from}" if req.obtain_from else "")
            )

    # Compare extracted annual_income against scheme income limit
    if fields.get("annual_income") is not None and scheme.income_limit is not None:
        try:
            inc = int(fields["annual_income"])
            if inc > scheme.income_limit:
                warnings.append(
                    f"Extracted annual income (₹{inc:,}) exceeds scheme limit (₹{scheme.income_limit:,})."
                )
        except (TypeError, ValueError):
            pass

    if not fields:
        warnings.append("No structured fields extracted yet; review and correct OCR fields manually if needed.")

    total = len(scheme.required_documents) or 1
    pct = round((len(matched) / total) * 100.0, 1)

    if pct == 100.0 and not warnings:
        feedback = f"All {total} listed documents appear covered for {scheme.name}. Submit originals/scans on {scheme.application_url} for official verification."
    elif matched:
        feedback = f"Matched {len(matched)} of {total} required document(s) ({pct}%). Prepare the remaining {len(missing)} item(s) before applying on {scheme.application_url}."
    else:
        feedback = f"Uploaded document did not match specific items on {scheme.name}'s checklist yet. Confirm document type or upload remaining required documents."

    return {
        "scheme_id": scheme.id,
        "scheme_name": scheme.name,
        "completeness_percentage": pct,
        "matched_requirements": matched,
        "missing_requirements": missing,
        "warnings": warnings,
        "feedback": feedback,
    }
