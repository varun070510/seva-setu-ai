from __future__ import annotations

from typing import Any, Dict, List, Tuple

from app.db.models import Scheme
from app.schemas import (
    CitizenProfileUpdate,
    EligibilityVerdict,
    RuleEvaluationDetail,
    SchemeEligibilityResult,
)

# Canonical alias maps to normalize citizen input deterministically without guessing missing fields.
_EDUCATION_ALIASES = {
    "btech": "engineering",
    "b.tech": "engineering",
    "be": "engineering",
    "b.e": "engineering",
    "b.e.": "engineering",
    "btech engineering": "engineering",
    "engineering": "engineering",
    "ug": "undergraduate",
    "bachelor": "undergraduate",
    "bsc": "graduate",
    "b.sc": "graduate",
    "ba": "graduate",
    "bcom": "graduate",
    "graduate": "graduate",
    "pg": "postgraduate",
    "master": "postgraduate",
    "mtech": "postgraduate",
    "polytechnic": "diploma",
    "diploma": "diploma",
    "iti": "iti",
    "puc": "puc",
    "12th": "12th",
    "class 12": "12th",
    "10th": "10th",
    "sslc": "10th",
    "8th": "8th",
    "5th": "5th_pass",
}

_OCCUPATION_ALIASES = {
    "farmer": "farmer",
    "agriculture": "farmer",
    "agriculturist": "farmer",
    "cultivator": "farmer",
    "kisan": "farmer",
    "tenant farmer": "tenant_farmer",
    "sharecropper": "sharecropper",
    "student": "student",
    "college student": "student",
    "engineering student": "student",
    "unemployed": "unemployed",
    "job seeker": "job_seeker",
    "jobseeker": "job_seeker",
    "unemployed graduate": "unemployed",
    "graduate": "graduate",
    "homemaker": "homemaker",
    "housewife": "homemaker",
    "retired": "retired",
    "senior citizen": "retired",
    "pensioner": "retired",
    "worker": "worker",
    "dropout": "dropout",
}


def normalize_profile_dict(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize known text values consistently while keeping None values untouched."""
    normalized: Dict[str, Any] = dict(raw)
    if isinstance(normalized.get("state"), str) and normalized["state"].strip():
        normalized["state"] = normalized["state"].strip().title()
    if isinstance(normalized.get("gender"), str) and normalized["gender"].strip():
        g = normalized["gender"].strip().lower()
        if g in {"f", "female", "woman", "girl", "women"}:
            normalized["gender"] = "female"
        elif g in {"m", "male", "man", "boy", "men"}:
            normalized["gender"] = "male"
        else:
            normalized["gender"] = g

    if isinstance(normalized.get("education"), str) and normalized["education"].strip():
        ed = normalized["education"].strip().lower()
        normalized["education"] = _EDUCATION_ALIASES.get(ed, ed)

    if isinstance(normalized.get("occupation"), str) and normalized["occupation"].strip():
        occ = normalized["occupation"].strip().lower()
        normalized["occupation"] = _OCCUPATION_ALIASES.get(occ, occ)

    if isinstance(normalized.get("area_type"), str) and normalized["area_type"].strip():
        normalized["area_type"] = normalized["area_type"].strip().lower()

    if isinstance(normalized.get("social_category"), str) and normalized["social_category"].strip():
        cat = normalized["social_category"].strip().upper()
        if cat == "CATEGORY-1" or cat == "CAT-1":
            cat = "Category-1"
        normalized["social_category"] = cat

    return normalized


def _evaluate_single_condition(
    field_name: str,
    operator: str,
    expected_value: Any,
    profile: Dict[str, Any],
) -> Tuple[EligibilityVerdict, Any]:
    """Deterministically evaluate a single rule against normalized profile data."""
    if operator == "any_of" and isinstance(expected_value, list):
        sub_verdicts: List[EligibilityVerdict] = []
        actuals: Dict[str, Any] = {}
        for sub in expected_value:
            sub_field = sub["field_name"]
            sub_op = sub["operator"]
            sub_exp = sub["expected_value"]
            v, act = _evaluate_single_condition(sub_field, sub_op, sub_exp, profile)
            sub_verdicts.append(v)
            actuals[sub_field] = act
        if "PASS" in sub_verdicts:
            return "PASS", actuals
        if "UNKNOWN" in sub_verdicts:
            return "UNKNOWN", actuals
        return "FAIL", actuals

    actual = profile.get(field_name)
    if actual is None or (isinstance(actual, str) and not actual.strip()):
        return "UNKNOWN", None

    # Special domain alignment for education / occupation aliases
    if operator == "==":
        if isinstance(expected_value, str) and isinstance(actual, str):
            return ("PASS" if actual.lower() == expected_value.lower() else "FAIL"), actual
        return ("PASS" if actual == expected_value else "FAIL"), actual

    if operator == "!=":
        if isinstance(expected_value, str) and isinstance(actual, str):
            return ("PASS" if actual.lower() != expected_value.lower() else "FAIL"), actual
        return ("PASS" if actual != expected_value else "FAIL"), actual

    if operator == "in" and isinstance(expected_value, list):
        expected_lower = {str(x).lower() for x in expected_value}
        actual_str = str(actual).lower()
        if actual_str in expected_lower:
            return "PASS", actual
        # Handle student pursuing engineering matching degree/undergraduate or vice versa
        if field_name == "education":
            if actual_str in {"engineering", "btech", "be"} and "undergraduate" in expected_lower:
                return "PASS", actual
            if actual_str == "graduate" and "degree" in expected_lower:
                return "PASS", actual
            if actual_str == "undergraduate" and "degree" in expected_lower:
                return "PASS", actual
        if field_name == "occupation" and actual_str == "unemployed" and "job_seeker" in expected_lower:
            return "PASS", actual
        return "FAIL", actual

    if operator in {"<=", ">=", "<", ">"}:
        try:
            a_num = float(actual)
            e_num = float(expected_value)
        except (TypeError, ValueError):
            return "UNKNOWN", actual
        if operator == "<=":
            return ("PASS" if a_num <= e_num else "FAIL"), actual
        if operator == ">=":
            return ("PASS" if a_num >= e_num else "FAIL"), actual
        if operator == "<":
            return ("PASS" if a_num < e_num else "FAIL"), actual
        if operator == ">":
            return ("PASS" if a_num > e_num else "FAIL"), actual

    return "UNKNOWN", actual


def evaluate_scheme_eligibility(
    scheme: Scheme,
    profile_input: CitizenProfileUpdate | Dict[str, Any],
) -> SchemeEligibilityResult:
    """Evaluate all published eligibility rules for a scheme deterministically."""
    if isinstance(profile_input, CitizenProfileUpdate):
        raw_profile = profile_input.model_dump()
    else:
        raw_profile = dict(profile_input)

    profile = normalize_profile_dict(raw_profile)

    passed: List[RuleEvaluationDetail] = []
    failed: List[RuleEvaluationDetail] = []
    unknown: List[RuleEvaluationDetail] = []

    # Also enforce state applicability if scheme is state-specific
    states = [s.lower() for s in (scheme.state_applicability or [])]
    is_all_india = "all india" in states or not states
    has_explicit_state_rule = any(r.field_name == "state" for r in scheme.rules)

    if not is_all_india and not has_explicit_state_rule:
        citizen_state = profile.get("state")
        if not citizen_state:
            unknown.append(
                RuleEvaluationDetail(
                    field_name="state",
                    operator="in",
                    expected_value=scheme.state_applicability,
                    actual_value=None,
                    status="UNKNOWN",
                    description=f"Scheme applies only to {', '.join(scheme.state_applicability)}.",
                    is_mandatory=True,
                )
            )
        elif citizen_state.lower() in states:
            passed.append(
                RuleEvaluationDetail(
                    field_name="state",
                    operator="in",
                    expected_value=scheme.state_applicability,
                    actual_value=citizen_state,
                    status="PASS",
                    description=f"Citizen state ({citizen_state}) matches scheme applicability.",
                    is_mandatory=True,
                )
            )
        else:
            failed.append(
                RuleEvaluationDetail(
                    field_name="state",
                    operator="in",
                    expected_value=scheme.state_applicability,
                    actual_value=citizen_state,
                    status="FAIL",
                    description=f"Scheme is restricted to {', '.join(scheme.state_applicability)}.",
                    is_mandatory=True,
                )
            )

    for rule in scheme.rules:
        verdict, actual_val = _evaluate_single_condition(
            rule.field_name,
            rule.operator,
            rule.expected_value,
            profile,
        )
        detail = RuleEvaluationDetail(
            field_name=rule.field_name,
            operator=rule.operator,
            expected_value=rule.expected_value,
            actual_value=actual_val,
            status=verdict,
            description=rule.description,
            is_mandatory=rule.is_mandatory,
        )
        if verdict == "PASS":
            passed.append(detail)
        elif verdict == "FAIL":
            failed.append(detail)
        else:
            unknown.append(detail)

    mandatory_failed = [r for r in failed if r.is_mandatory]
    mandatory_unknown = [r for r in unknown if r.is_mandatory]

    if mandatory_failed:
        overall: EligibilityVerdict = "FAIL"
        explanation = (
            f"Did not meet {len(mandatory_failed)} mandatory condition(s): "
            + "; ".join(r.description for r in mandatory_failed)
        )
    elif mandatory_unknown:
        overall = "UNKNOWN"
        explanation = (
            f"Passed {len(passed)} condition(s), but {len(mandatory_unknown)} mandatory condition(s) "
            f"could not be verified because profile information is missing: "
            + ", ".join(r.field_name for r in mandatory_unknown)
            + "."
        )
    else:
        overall = "PASS"
        explanation = (
            f"Meets all {len(passed)} published mandatory criteria checked against the citizen profile. "
            "Final verification and sanction depend on official documents submitted on the government portal."
        )

    return SchemeEligibilityResult(
        scheme_id=scheme.id,
        scheme_name=scheme.name,
        category=scheme.category,
        government_level=scheme.government_level,
        overall_status=overall,
        passed_conditions=passed,
        failed_conditions=failed,
        unknown_conditions=unknown,
        explanation=explanation,
        source_url=scheme.source_url,
        application_url=scheme.application_url,
        last_verified_at=scheme.last_verified_at,
    )
