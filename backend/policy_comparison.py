"""
AI Health Guardian v3.5
Insurance Policy Comparison Engine

Compares extracted information from two insurance policies.
Does not determine which policy is better.
"""

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


# ============================================================
# COMPARISON FIELDS
# ============================================================

FIELDS = {
    "insurance_company": "Insurance Company",
    "policy_number": "Policy Number",
    "sum_insured": "Sum Insured",
    "policy_start_date": "Policy Start Date",
    "policy_end_date": "Policy End Date",
    "waiting_period": "Waiting Period",
    "co_payment": "Co-payment",
    "room_rent_limit": "Room Rent Limit",
    "exclusions": "Exclusions",
}


# ============================================================
# INPUT MODELS
# ============================================================

class ExtractedField(BaseModel):
    value: str | int | float | None = None
    page: int | None = Field(default=None, ge=1)


class PolicyInput(BaseModel):
    filename: str = Field(min_length=1)

    policy_information: dict[str, Any] = Field(
        default_factory=dict
    )

    additional_conditions: dict[str, Any] = Field(
        default_factory=dict
    )


# ============================================================
# OUTPUT MODELS
# ============================================================

class ComparisonRow(BaseModel):
    field: str
    label: str

    policy_a_value: str | None
    policy_b_value: str | None

    policy_a_page: int | None
    policy_b_page: int | None

    status: str


class PolicyComparisonResponse(BaseModel):
    policy_a_filename: str
    policy_b_filename: str

    comparisons: list[ComparisonRow]

    differences_count: int
    matches_count: int
    not_verified_count: int

    summary: list[str]

    generated_at: str
    disclaimer: str


# ============================================================
# FIELD EXTRACTION HELPERS
# ============================================================

def _read_field(
    source: dict[str, Any],
    key: str
) -> ExtractedField:

    raw = source.get(key)

    if isinstance(raw, dict):
        return ExtractedField.model_validate(raw)

    return ExtractedField(value=raw)


def _clean(value: Any) -> str | None:

    if value is None:
        return None

    text = str(value).strip()

    unavailable_values = {
        "not found",
        "not available",
        "unknown",
        "none",
        "n/a"
    }

    if not text:
        return None

    if text.casefold() in unavailable_values:
        return None

    return text


# ============================================================
# WAITING PERIOD AND EXCLUSION EXTRACTION
# ============================================================

def _read_conditions(
    policy: PolicyInput,
    key: str
) -> ExtractedField:

    raw = policy.additional_conditions.get(key)

    if not isinstance(raw, list) or not raw:

        fallback_key = (
            "waiting_period"
            if key == "waiting_periods"
            else "exclusions"
        )

        return _read_field(
            policy.policy_information,
            fallback_key
        )

    items = []
    pages = []

    for entry in raw:

        if isinstance(entry, dict):
            field = ExtractedField.model_validate(entry)
        else:
            field = ExtractedField(value=entry)

        value = _clean(field.value)

        existing_values = {
            item.casefold()
            for item in items
        }

        if value and value.casefold() not in existing_values:

            items.append(value)

            if field.page is not None:
                pages.append(field.page)

    combined_value = (
        "; ".join(items)
        if items
        else None
    )

    page = (
        pages[0]
        if pages and len(set(pages)) == 1
        else None
    )

    return ExtractedField(
        value=combined_value,
        page=page
    )


# ============================================================
# MAIN POLICY COMPARISON ENGINE
# ============================================================

def compare_policies(
    policy_a: PolicyInput,
    policy_b: PolicyInput
) -> PolicyComparisonResponse:

    rows: list[ComparisonRow] = []

    for key, label in FIELDS.items():

        if key in {"waiting_period", "exclusions"}:

            group = (
                "waiting_periods"
                if key == "waiting_period"
                else "exclusions"
            )

            a = _read_conditions(policy_a, group)
            b = _read_conditions(policy_b, group)

        else:

            a = _read_field(
                policy_a.policy_information,
                key
            )

            b = _read_field(
                policy_b.policy_information,
                key
            )

        value_a = _clean(a.value)
        value_b = _clean(b.value)

        # Missing information cannot be compared reliably.
        if value_a is None or value_b is None:

            status = "not_verified"

        elif value_a.casefold() == value_b.casefold():

            status = "matched"

        else:

            status = "different"

        rows.append(
            ComparisonRow(
                field=key,
                label=label,

                policy_a_value=value_a,
                policy_b_value=value_b,

                policy_a_page=a.page,
                policy_b_page=b.page,

                status=status
            )
        )

    # ========================================================
    # SUMMARY COUNTS
    # ========================================================

    matches = sum(
        row.status == "matched"
        for row in rows
    )

    differences = sum(
        row.status == "different"
        for row in rows
    )

    not_verified = sum(
        row.status == "not_verified"
        for row in rows
    )

    summary = [
        f"{matches} fields have matching extracted text.",
        f"{differences} fields have different extracted text.",
        (
            f"{not_verified} fields could not be compared "
            "because one or both values are unavailable."
        )
    ]

    generated_at = datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")

    disclaimer = (
        "This comparison checks extracted text only. "
        "Different wording may describe equivalent benefits, "
        "and matching wording does not prove identical coverage. "
        "Verify original policy documents and insurer terms. "
        "This comparison does not recommend a policy "
        "or determine claim eligibility."
    )

    return PolicyComparisonResponse(
        policy_a_filename=policy_a.filename,
        policy_b_filename=policy_b.filename,

        comparisons=rows,

        differences_count=differences,
        matches_count=matches,
        not_verified_count=not_verified,

        summary=summary,

        generated_at=generated_at,
        disclaimer=disclaimer
    )