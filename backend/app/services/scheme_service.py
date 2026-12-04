from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.db.models import EligibilityRule, RequiredDocument, Scheme


def load_verified_schemes_json(path: Optional[Path] = None) -> list[dict]:
    settings = get_settings()
    target = path or settings.schemes_data_path
    with target.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def seed_schemes_from_json(db: Session, path: Optional[Path] = None) -> int:
    """Idempotently upsert verified government schemes, rules, and required documents."""
    records = load_verified_schemes_json(path)
    upserted = 0
    for rec in records:
        existing = db.get(Scheme, rec["id"])
        if existing is None:
            scheme = Scheme(
                id=rec["id"],
                name=rec["name"],
                description=rec["description"],
                category=rec["category"],
                government_level=rec["government_level"],
                department=rec["department"],
                state_applicability=rec.get("state_applicability", ["All India"]),
                income_limit=rec.get("income_limit"),
                income_summary=rec.get("income_summary"),
                age_min=rec.get("age_min"),
                age_max=rec.get("age_max"),
                age_summary=rec.get("age_summary"),
                benefits=rec["benefits"],
                application_process=rec.get("application_process"),
                application_deadline=rec.get("application_deadline"),
                application_url=rec["application_url"],
                source_url=rec["source_url"],
                last_verified_at=rec["last_verified_at"],
                verification_status=rec.get("verification_status", "verified"),
            )
            db.add(scheme)
            db.flush()
        else:
            scheme = existing
            scheme.name = rec["name"]
            scheme.description = rec["description"]
            scheme.category = rec["category"]
            scheme.government_level = rec["government_level"]
            scheme.department = rec["department"]
            scheme.state_applicability = rec.get("state_applicability", ["All India"])
            scheme.income_limit = rec.get("income_limit")
            scheme.income_summary = rec.get("income_summary")
            scheme.age_min = rec.get("age_min")
            scheme.age_max = rec.get("age_max")
            scheme.age_summary = rec.get("age_summary")
            scheme.benefits = rec["benefits"]
            scheme.application_process = rec.get("application_process")
            scheme.application_deadline = rec.get("application_deadline")
            scheme.application_url = rec["application_url"]
            scheme.source_url = rec["source_url"]
            scheme.last_verified_at = rec["last_verified_at"]
            scheme.verification_status = rec.get("verification_status", "verified")
            # Replace rules and required docs cleanly on sync
            scheme.rules.clear()
            scheme.required_documents.clear()
            db.flush()

        for rule in rec.get("rules", []):
            scheme.rules.append(
                EligibilityRule(
                    field_name=rule["field_name"],
                    operator=rule["operator"],
                    expected_value=rule["expected_value"],
                    description=rule["description"],
                    is_mandatory=rule.get("is_mandatory", True),
                )
            )
        for doc in rec.get("required_documents", []):
            scheme.required_documents.append(
                RequiredDocument(
                    document_name=doc["document_name"],
                    description=doc["description"],
                    mandatory=doc.get("mandatory", True),
                    obtain_from=doc.get("obtain_from"),
                )
            )
        upserted += 1

    db.commit()
    return upserted


def list_schemes(
    db: Session,
    category: Optional[str] = None,
    government_level: Optional[str] = None,
    state: Optional[str] = None,
    query: Optional[str] = None,
) -> List[Scheme]:
    stmt = (
        select(Scheme)
        .options(selectinload(Scheme.rules), selectinload(Scheme.required_documents))
        .order_by(Scheme.category, Scheme.name)
    )
    schemes = list(db.scalars(stmt).all())

    results: List[Scheme] = []
    q_lower = query.strip().lower() if query else None
    cat_lower = category.strip().lower() if category else None
    lvl_lower = government_level.strip().lower() if government_level else None
    state_lower = state.strip().lower() if state else None

    for s in schemes:
        if cat_lower and cat_lower != "all" and s.category.lower() != cat_lower:
            continue
        if lvl_lower and lvl_lower != "all" and s.government_level.lower() != lvl_lower:
            continue
        if state_lower and state_lower != "all":
            applicable = [st.lower() for st in (s.state_applicability or [])]
            if "all india" not in applicable and state_lower not in applicable:
                continue
        if q_lower:
            haystack = " ".join(
                [
                    s.name,
                    s.description,
                    s.category,
                    s.department,
                    s.benefits,
                    " ".join(s.state_applicability or []),
                ]
            ).lower()
            if q_lower not in haystack:
                continue
        results.append(s)

    return results


def get_scheme_by_id(db: Session, scheme_id: str) -> Optional[Scheme]:
    stmt = (
        select(Scheme)
        .options(selectinload(Scheme.rules), selectinload(Scheme.required_documents))
        .where(Scheme.id == scheme_id)
    )
    return db.scalars(stmt).first()
