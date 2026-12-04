from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import List, Optional

from pypdf import PdfReader

from app.core.config import ROOT_DIR, get_settings
from app.rag.chunker import DocumentChunk, split_text_into_chunks
from app.rag.embeddings import get_embedder
from app.rag.qdrant_store import upsert_chunks
from app.services.scheme_service import load_verified_schemes_json

logger = logging.getLogger("sevasetu.rag")


def _extract_scheme_chunks(rec: dict) -> List[DocumentChunk]:
    """Create rich semantic chunks for a single verified government scheme."""
    scheme_id = rec["id"]
    name = rec["name"]
    dept = rec["department"]
    category = rec["category"]
    level = rec["government_level"]
    states = rec.get("state_applicability", ["All India"])
    source_url = rec["source_url"]
    verified_at = rec["last_verified_at"]

    rules_text = "; ".join(r["description"] for r in rec.get("rules", []))
    docs_text = "; ".join(
        f"{d['document_name']} ({'Mandatory' if d.get('mandatory', True) else 'Optional'} - obtain from {d.get('obtain_from', 'official portal')})"
        for d in rec.get("required_documents", [])
    )

    sections = [
        (
            f"{name} Overview",
            f"Scheme: {name}. Level: {level}. Category: {category}. Department: {dept}. "
            f"Applicable States: {', '.join(states)}. Description: {rec['description']} "
            f"Benefits: {rec['benefits']}",
            1,
        ),
        (
            f"{name} Eligibility & Income Criteria",
            f"Scheme: {name} ({category}, {', '.join(states)}). "
            f"Income Criteria: {rec.get('income_summary', 'See official guidelines')}. "
            f"Age Criteria: {rec.get('age_summary', 'See official guidelines')}. "
            f"Published Eligibility Rules: {rules_text}.",
            2,
        ),
        (
            f"{name} Required Documents & Application Process",
            f"Scheme: {name}. Required Documents: {docs_text}. "
            f"Application Process: {rec.get('application_process', '')} "
            f"Deadline: {rec.get('application_deadline', 'Verify on official portal')}. "
            f"Official Portal: {rec['application_url']}.",
            3,
        ),
    ]

    chunks: List[DocumentChunk] = []
    for sec_idx, (doc_title, raw_body, page_num) in enumerate(sections):
        for piece_idx, text in enumerate(split_text_into_chunks(raw_body, max_chars=750, overlap_chars=100)):
            chunks.append(
                DocumentChunk(
                    chunk_id=f"{scheme_id}::sec{sec_idx}::p{piece_idx}",
                    text=text,
                    scheme_id=scheme_id,
                    scheme_name=name,
                    department=dept,
                    category=category,
                    government_level=level,
                    state_applicability=states,
                    source_url=source_url,
                    document_title=doc_title,
                    page_number=page_num,
                    last_verified_at=verified_at,
                )
            )
    return chunks


def _extract_extra_document_chunks(docs_dir: Path, known_schemes_by_id: dict[str, dict]) -> List[DocumentChunk]:
    """Ingest optional PDF/MD/TXT scheme guidelines placed inside data/documents/."""
    if not docs_dir.exists():
        return []
    chunks: List[DocumentChunk] = []
    for path in sorted(docs_dir.iterdir()):
        if path.is_dir():
            continue
        suffix = path.suffix.lower()
        if suffix not in {".pdf", ".txt", ".md"}:
            continue

        matched_scheme = known_schemes_by_id.get(path.stem)
        scheme_id = matched_scheme["id"] if matched_scheme else f"doc-{path.stem}"
        scheme_name = matched_scheme["name"] if matched_scheme else path.stem.replace("_", " ").title()
        dept = matched_scheme["department"] if matched_scheme else "Government Reference Document"
        category = matched_scheme["category"] if matched_scheme else "Social welfare"
        level = matched_scheme["government_level"] if matched_scheme else "Central"
        states = matched_scheme.get("state_applicability", ["All India"]) if matched_scheme else ["All India"]
        source_url = matched_scheme["source_url"] if matched_scheme else "https://www.myscheme.gov.in"
        verified_at = matched_scheme["last_verified_at"] if matched_scheme else "2026-12-04"

        if suffix == ".pdf":
            try:
                reader = PdfReader(str(path))
                for page_idx, page in enumerate(reader.pages, start=1):
                    text = page.extract_text() or ""
                    for p_idx, piece in enumerate(split_text_into_chunks(text)):
                        chunks.append(
                            DocumentChunk(
                                chunk_id=f"{path.name}::pg{page_idx}::c{p_idx}",
                                text=piece,
                                scheme_id=scheme_id,
                                scheme_name=scheme_name,
                                department=dept,
                                category=category,
                                government_level=level,
                                state_applicability=states,
                                source_url=source_url,
                                document_title=path.name,
                                page_number=page_idx,
                                last_verified_at=verified_at,
                            )
                        )
            except Exception as exc:
                logger.warning("Skipping unreadable PDF %s: %s", path.name, exc)
        else:
            raw = path.read_text(encoding="utf-8", errors="ignore")
            for p_idx, piece in enumerate(split_text_into_chunks(raw)):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"{path.name}::c{p_idx}",
                        text=piece,
                        scheme_id=scheme_id,
                        scheme_name=scheme_name,
                        department=dept,
                        category=category,
                        government_level=level,
                        state_applicability=states,
                        source_url=source_url,
                        document_title=path.name,
                        page_number=1,
                        last_verified_at=verified_at,
                    )
                )
    return chunks


def _extract_gateway_chunks(settings) -> List[DocumentChunk]:
    """Index official government portals, ministries, and 36 jurisdictions into Qdrant RAG."""
    chunks: List[DocumentChunk] = []
    if settings.government_sources_data_path.exists():
        sources = json.loads(settings.government_sources_data_path.read_text(encoding="utf-8"))
        for src in sources:
            body = (
                f"Government Portal / Service: {src['name']}. "
                f"Department: {src['department']}. Level: {src['government_level']}. "
                f"Domain Agent: {src['domain_agent']}. Official URL: {src['official_url']}. "
                f"Integration Mode: {src['integration_mode']}. "
                f"Description: {src['description']} "
                f"Procedure: {src.get('procedure_steps', '')}"
            )
            states = ["Karnataka"] if src.get("jurisdiction_code") == "KA" else ["All India"]
            for idx, piece in enumerate(split_text_into_chunks(body, max_chars=750, overlap_chars=80)):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"portal::{src['id']}::p{idx}",
                        text=piece,
                        scheme_id=src["id"],
                        scheme_name=src["name"],
                        department=src["department"],
                        category=src["category"],
                        government_level=src["government_level"],
                        state_applicability=states,
                        source_url=src["official_url"],
                        document_title=src["name"],
                        page_number=1,
                        last_verified_at=src["last_verified_at"],
                    )
                )

    if settings.jurisdictions_data_path.exists():
        jurisdictions = json.loads(settings.jurisdictions_data_path.read_text(encoding="utf-8"))
        for j in jurisdictions:
            dir_links = ", ".join(f"{d['name']} ({d['url']})" for d in j.get("portal_directory", []))
            body = (
                f"Jurisdiction: {j['name']} ({j['jurisdiction_type']}, code {j['code']}). "
                f"Main Official Portal: {j['main_portal_url']}. "
                f"Citizen Service Gateway: {j['citizen_service_portal_url']}. "
                f"Registered Official Portals: {dir_links}."
            )
            chunks.append(
                DocumentChunk(
                    chunk_id=f"jurisdiction::{j['code']}",
                    text=body,
                    scheme_id=f"jurisdiction-{j['code'].lower()}",
                    scheme_name=f"{j['name']} Official Government Portal",
                    department=f"Government of {j['name']}",
                    category="State / UT Portal",
                    government_level=j["jurisdiction_type"],
                    state_applicability=[j["name"]] if j["code"] != "IN" else ["All India"],
                    source_url=j["main_portal_url"],
                    document_title=f"{j['name']} Official Portal Directory",
                    page_number=1,
                    last_verified_at="2026-12-04",
                )
            )

    if settings.citizen_services_data_path.exists():
        services = json.loads(settings.citizen_services_data_path.read_text(encoding="utf-8"))
        for svc in services:
            primary_url = svc["official_links"][0]["url"] if svc.get("official_links") else "https://services.india.gov.in/"
            docs_str = "; ".join(svc.get("required_documents", []))
            steps_str = " ".join(svc.get("steps", []))
            conds_str = "; ".join(svc.get("eligibility_conditions", []))
            body = (
                f"Citizen Service: {svc['title']}. Department: {svc['department']}. "
                f"Jurisdiction: {svc['jurisdiction']}. {svc['direct_answer']} "
                f"Required Documents: {docs_str}. How to Apply: {steps_str}. "
                f"Conditions: {conds_str}. Fees & Timeline: {svc.get('fees_and_timeline', '')}."
            )
            states = ["Karnataka"] if "karnataka" in svc.get("jurisdiction", "").lower() else ["All India"]
            for idx, piece in enumerate(split_text_into_chunks(body, max_chars=750, overlap_chars=80)):
                chunks.append(
                    DocumentChunk(
                        chunk_id=f"service::{svc['id']}::p{idx}",
                        text=piece,
                        scheme_id=svc["id"],
                        scheme_name=svc["title"],
                        department=svc["department"],
                        category=svc["service_group"],
                        government_level="State" if states == ["Karnataka"] else "Central",
                        state_applicability=states,
                        source_url=primary_url,
                        document_title=svc["title"],
                        page_number=1,
                        last_verified_at=svc["last_verified_at"],
                    )
                )
    return chunks


def ingest_knowledge_base(schemes_path: Optional[Path] = None, docs_dir: Optional[Path] = None) -> int:
    """Load verified schemes + official portals + documents, embed chunks, and index into Qdrant."""
    settings = get_settings()
    records = load_verified_schemes_json(schemes_path or settings.schemes_data_path)
    by_id = {r["id"]: r for r in records}

    all_chunks: List[DocumentChunk] = []
    for rec in records:
        all_chunks.extend(_extract_scheme_chunks(rec))

    all_chunks.extend(_extract_gateway_chunks(settings))

    target_docs_dir = docs_dir or (ROOT_DIR / "data" / "documents")
    all_chunks.extend(_extract_extra_document_chunks(target_docs_dir, by_id))

    if not all_chunks:
        return 0

    embedder = get_embedder()
    vectors = embedder.embed_texts([c.text for c in all_chunks])
    count = upsert_chunks(all_chunks, vectors)
    logger.info("Indexed %d knowledge chunks into Qdrant collection '%s'", count, settings.QDRANT_COLLECTION_NAME)
    return count
