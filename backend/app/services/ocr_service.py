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
    return shutil.which("tesseract")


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
    env["CLANG_MODULE_CACHE_PATH"] = str(cache_dir / "clang")
    try:
        proc = subprocess.run(
            [swift_bin, "-module-cache-path", str(cache_dir / "swift"), str(script_path), str(image_path)],
            capture_output=True,
            text=True,
            timeout=25,
            env=env,
        )
        if proc.returncode == 0:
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


def parse_document_fields(raw_text: str, filename: str = "") -> Tuple[str, Dict[str, Any]]:
    """
    Extract structured fields from untrusted OCR text cleanly.
    Masks 12-digit Aadhaar-like numbers so sensitive IDs are never stored or echoed raw.
    """
    masked_text = re.sub(r"\b(\d{4})[\s-]?(\d{4})[\s-]?(\d{4})\b", r"XXXX-XXXX-\3", raw_text)
    lowered = f"{filename} {masked_text}".lower()

    doc_type = "general_document"
    if any(k in lowered for k in ["income certificate", "annual income", "family income", "tehsildar", "nadakacheri"]):
        doc_type = "income_certificate"
    elif any(k in lowered for k in ["caste certificate", "scheduled caste", "scheduled tribe", "obc", "backward class"]):
        doc_type = "caste_certificate"
    elif any(k in lowered for k in ["marksheet", "marks card", "mark sheet", "sslc", "puc", "board of", "percentage", "percentile", "cgpa", "semester"]):
        doc_type = "marksheet"
    elif any(k in lowered for k in ["ration card", "antyodaya", "bpl", "apl", "below poverty line"]):
        doc_type = "ration_card"
    elif any(k in lowered for k in ["rtc", "pahani", "khasra", "khatauni", "land record", "cultivable land"]):
        doc_type = "land_record"
    elif any(k in lowered for k in ["passbook", "ifsc", "bank account", "dbt", "branch"]):
        doc_type = "bank_passbook"
    elif any(k in lowered for k in ["birth certificate", "date of birth", "voter id", "pan card", "age proof"]):
        doc_type = "age_or_id_proof"

    fields: Dict[str, Any] = {}

    # Name extraction
    m_name = re.search(r"(?:name\s*[:\-]\s*|certify\s+that\s+(?:shri|smt|kumari|mr|ms)?\.?\s*)([A-Za-z][A-Za-z\s]{2,45})", masked_text, re.IGNORECASE)
    if m_name:
        fields["holder_name"] = m_name.group(1).strip().split("\n")[0][:60]

    # Income extraction
    m_inc = re.search(r"(?:annual\s+income|income\s*[:\-]|rs\.?|inr|₹)\s*([\d,]{4,10})", masked_text, re.IGNORECASE)
    if m_inc:
        digits = m_inc.group(1).replace(",", "")
        if digits.isdigit():
            fields["annual_income"] = int(digits)

    # Certificate / RD number extraction
    m_cert = re.search(r"(?:rd\s*(?:no|number)|certificate\s*(?:no|id)|reg(?:istration)?\s*(?:no|number))\s*[:\-#]?\s*([A-Z0-9\-\/]{5,25})", masked_text, re.IGNORECASE)
    if m_cert:
        fields["certificate_number"] = m_cert.group(1).strip()

    # Date extraction (issue / valid_until / DOB)
    dates = re.findall(r"\b(\d{2}[/-]\d{2}[/-]\d{4}|\d{4}[/-]\d{2}[/-]\d{2})\b", masked_text)
    if dates:
        fields["dates_detected"] = dates[:4]
        fields["issue_date"] = dates[0]

    # Percentage / percentile extraction for marksheets
    m_pct = re.search(r"(\d{2}(?:\.\d{1,2})?)\s*%", masked_text)
    if m_pct:
        fields["percentage_detected"] = float(m_pct.group(1))

    # State detection
    for st in ["Karnataka", "Maharashtra", "Tamil Nadu", "Kerala", "Andhra Pradesh", "Telangana", "Delhi", "Uttar Pradesh"]:
        if st.lower() in lowered:
            fields["state"] = st
            break

    # Check if potentially expired based on date year
    warnings: List[str] = []
    if fields.get("issue_date"):
        for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d", "%Y/%m/%d"):
            try:
                parsed_d = datetime.strptime(fields["issue_date"], fmt).date()
                age_days = (datetime.now().date() - parsed_d).days
                if doc_type == "income_certificate" and age_days > 365 * 5:
                    warnings.append(
                        f"Detected issue date {fields['issue_date']} is over 5 years old; Karnataka/Central income certificates typically have 1–5 year validity."
                    )
                break
            except ValueError:
                continue

    if warnings:
        fields["expiry_warnings"] = warnings

    return doc_type, fields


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

    doc_type, extracted_fields = parse_document_fields(extracted_text, filename=filename)

    return {
        "filename": filename,
        "content_type": upload.content_type or "application/octet-stream",
        "file_size_bytes": len(content),
        "temp_path": str(temp_path),
        "document_type": doc_type,
        "extracted_text": extracted_text,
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
        "age_or_id_proof": ["aadhaar", "identity", "age", "voter", "pan", "citizenship"],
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
