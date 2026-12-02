from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


# ============================================================
# AI HEALTH GUARDIAN
# CLAIM APPEAL ASSISTANT
# VERSION 3.4
# ============================================================

ClaimStatus = Literal[
    "rejected",
    "partially_approved",
    "approved",
    "pending",
    "unknown"
]


# ============================================================
# INPUT MODELS
# ============================================================

class DisputedDeduction(BaseModel):
    reason: str = Field(min_length=1, max_length=500)
    amount: Optional[Decimal] = Field(default=None, ge=0)
    explanation: Optional[str] = Field(default=None, max_length=2000)

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Deduction reason cannot be empty.")
        return cleaned


class ClaimAppealRequest(BaseModel):
    # Claim information
    claim_number: str = Field(min_length=1, max_length=100)
    policy_number: str = Field(min_length=1, max_length=100)
    insurance_company: str = Field(min_length=1, max_length=200)
    claim_status: ClaimStatus

    decision_date: Optional[str] = None
    claim_amount: Optional[Decimal] = Field(default=None, ge=0)
    approved_amount: Optional[Decimal] = Field(default=None, ge=0)
    deducted_amount: Optional[Decimal] = Field(default=None, ge=0)

    # Policyholder information
    policyholder_name: str = Field(min_length=1, max_length=200)
    patient_name: Optional[str] = Field(default=None, max_length=200)
    email: Optional[str] = Field(default=None, max_length=254)
    phone: Optional[str] = Field(default=None, max_length=30)

    # Appeal details
    appeal_reason: str = Field(min_length=10, max_length=3000)
    rejection_reason: Optional[str] = Field(default=None, max_length=2000)
    requested_resolution: str = Field(min_length=5, max_length=2000)
    additional_explanation: Optional[str] = Field(
        default=None,
        max_length=3000
    )

    # Evidence
    supporting_documents: list[str] = Field(
        default_factory=list,
        max_length=30
    )
    relevant_policy_clauses: list[str] = Field(
        default_factory=list,
        max_length=20
    )
    disputed_deductions: list[DisputedDeduction] = Field(
        default_factory=list,
        max_length=30
    )

    @field_validator(
        "claim_number",
        "policy_number",
        "insurance_company",
        "policyholder_name",
        "appeal_reason",
        "requested_resolution"
    )
    @classmethod
    def validate_required_text(cls, value: str) -> str:
        cleaned = value.strip()

        if not cleaned:
            raise ValueError("This field cannot be empty.")

        return cleaned

    @field_validator(
        "supporting_documents",
        "relevant_policy_clauses"
    )
    @classmethod
    def clean_text_lists(cls, values: list[str]) -> list[str]:
        cleaned = []
        seen = set()

        for value in values:
            text = value.strip()

            if not text:
                continue

            if len(text) > 1000:
                raise ValueError(
                    "List entries must not exceed 1000 characters."
                )

            key = text.lower()

            if key not in seen:
                seen.add(key)
                cleaned.append(text)

        return cleaned


# ============================================================
# OUTPUT MODEL
# ============================================================

class ClaimAppealResponse(BaseModel):
    claim_number: str
    appeal_type: str
    appeal_letter: str
    supporting_documents: list[str]
    clarification_questions: list[str]
    warnings: list[str]
    generated_at: str
    message: str
    disclaimer: str


# ============================================================
# AMOUNT FORMATTING
# ============================================================

def format_inr(value: Optional[Decimal]) -> str:
    if value is None:
        return "Not provided"

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            return "Not provided"

        negative = amount < 0
        amount = abs(amount)

        integer_part, decimal_part = f"{amount:.2f}".split(".")

        if len(integer_part) > 3:
            last_three = integer_part[-3:]
            remaining = integer_part[:-3]
            groups = []

            while len(remaining) > 2:
                groups.insert(0, remaining[-2:])
                remaining = remaining[:-2]

            if remaining:
                groups.insert(0, remaining)

            integer_part = ",".join(groups + [last_three])

        prefix = "-" if negative else ""

        return f"{prefix}INR {integer_part}.{decimal_part}"

    except (InvalidOperation, TypeError, ValueError):
        return "Not provided"


# ============================================================
# CLAIM STATUS CLASSIFICATION
# ============================================================

def get_appeal_type(status: ClaimStatus) -> str:
    mapping = {
        "rejected": "rejection_reconsideration",
        "partially_approved": "partial_approval_review",
        "approved": "approved_claim_clarification",
        "pending": "pending_claim_follow_up",
        "unknown": "claim_status_clarification"
    }

    return mapping[status]


# ============================================================
# FINANCIAL REVIEW
# ============================================================

def review_financial_information(
    request: ClaimAppealRequest
) -> list[str]:
    warnings = []

    claimed = request.claim_amount
    approved = request.approved_amount
    deducted = request.deducted_amount

    if claimed is not None and approved is not None:
        calculated_difference = claimed - approved

        if calculated_difference < 0:
            warnings.append(
                "Approved amount exceeds claimed amount. "
                "Verify the figures against the insurer's letter."
            )

        if deducted is not None:
            difference = calculated_difference - deducted

            if abs(difference) > Decimal("0.01"):
                warnings.append(
                    "Claimed amount minus approved amount does not "
                    "match the stated deduction."
                )

    if request.disputed_deductions:
        available_amounts = [
            item.amount
            for item in request.disputed_deductions
            if item.amount is not None
        ]

        all_amounts_available = (
            len(available_amounts) == len(request.disputed_deductions)
        )

        itemized_total = sum(available_amounts, Decimal("0"))

        if (
            deducted is not None
            and all_amounts_available
            and itemized_total > deducted + Decimal("0.01")
        ):
            warnings.append(
                "The total disputed deductions exceed the stated "
                "deduction amount. Verify whether entries overlap."
            )

    return warnings


# ============================================================
# SUPPORTING DOCUMENT ==============================================

def build_supporting_document_list(
    request: ClaimAppealRequest
) -> list[str]:
    documents = list(request.supporting_documents)

    seen = {item.lower() for item in documents}

    suggestions = [
        "Insurance policy document",
        "Insurer claim decision letter",
        "Itemized hospital bill",
        "Discharge summary"
    ]

    for suggestion in suggestions:
        key = suggestion.lower()

        if key not in seen:
            documents.append(
                f"Suggested for verification: {suggestion}"
            )
            seen.add(key)

    return documents


# ============================================================
# CLARIFICATION QUESTIONS
# ============================================================

def generate_clarification_questions(
    request: ClaimAppealRequest
) -> list[str]:
    questions = []

    if request.claim_status == "rejected":
        questions.append(
            "Which specific policy provisions support the "
            "claim rejection?"
        )

    elif request.claim_status == "partially_approved":
        questions.append(
            "Can the insurer provide an itemized explanation "
            "of the deductions and supporting policy provisions?"
        )

    if request.disputed_deductions:
        questions.append(
            "Can the insurer provide the calculation and "
            "policy provision for each disputed deduction?"
        )

    if request.relevant_policy_clauses:
        questions.append(
            "How were the referenced policy conditions "
            "applied to this claim?"
        )

    if request.supporting_documents:
        questions.append(
            "Are the listed supporting documents sufficient "
            "for reconsideration?"
        )

    if request.claim_status == "pending":
        questions.append(
            "What is the current claim status, and is any "
            "additional information outstanding?"
        )

    if not questions:
        questions.append(
            "Can the insurer provide a written explanation "
            "of the current claim decision or status?"
        )

    return questions


# ============================================================
# LETTER SECTION HELPERS
# ============================================================

def build_financial_section(
    request: ClaimAppealRequest
) -> str:
    fields = [
        ("Claimed Amount", request.claim_amount),
        ("Approved Amount", request.approved_amount),
        ("Stated Deduction", request.deducted_amount)
    ]

    lines = [
        f"{label}: {format_inr(value)}"
        for label, value in fields
        if value is not None
    ]

    if not lines:
        return ""

    return "Claim Financial Details:\n" + "\n".join(lines)


def build_deduction_section(
    deductions: list[DisputedDeduction]
) -> str:
    if not deductions:
        return ""

    lines = ["Deductions Requiring Clarification:"]

    for index, item in enumerate(deductions, start=1):
        line = f"{index}. {item.reason}"

        if item.amount is not None:
            line += f" - {format_inr(item.amount)}"

        lines.append(line)

        if item.explanation:
            lines.append(
                f"   Explanation: {item.explanation.strip()}"
            )

    return "\n".join(lines)


def build_policy_clause_section(
    clauses: list[str]
) -> str:
    if not clauses:
        return ""

    lines = ["Policy Conditions for Review:"]

    for index, clause in enumerate(clauses, start=1):
        lines.append(f"{index}. {clause}")

    return "\n".join(lines)


def build_document_section(
    documents: list[str]
) -> str:
    if not documents:
        return ""

    lines = [
        "Supporting Documents Reported by the Policyholder:"
    ]

    for index, document in enumerate(documents, start=1):
        lines.append(f"{index}. {document}")

    return "\n".join(lines)


# ============================================================
# APPEAL LETTER GENERATION
# ============================================================

def generate_appeal_letter(
    request: ClaimAppealRequest
) -> str:
    today = datetime.now(timezone.utc).strftime("%d %B %Y")

    appeal_type = get_appeal_type(request.claim_status)

    if appeal_type == "rejection_reconsideration":
        subject = (
            "Request for Reconsideration of Rejected "
            f"Insurance Claim {request.claim_number}"
        )
        opening = (
            "I am writing to request reconsideration "
            "of the rejection of my insurance claim."
        )

    elif appeal_type == "partial_approval_review":
        subject = (
            "Request for Review of Deductions "
            f"for Claim {request.claim_number}"
        )
        opening = (
            "I am writing to request a review of the "
            "deductions applied to my partially approved claim."
        )

    else:
        subject = (
            "Request for Clarification Regarding "
            f"Claim {request.claim_number}"
        )
        opening = (
            "I am writing to request clarification "
            "regarding the current status or decision "
            "for my insurance claim."
        )

    sections = [
        f"Date: {today}",
        (
            "To:\nClaims Review Department\n"
            f"{request.insurance_company}"
        ),
        f"Subject: {subject}",
        "Dear Claims Review Team,",
        opening,
        (
            f"Claim Number: {request.claim_number}\n"
            f"Policy Number: {request.policy_number}\n"
            f"Policyholder: {request.policyholder_name}"
        )
    ]

    if request.patient_name:
        sections.append(f"Patient Name: {request.patient_name}")

    if request.decision_date:
        sections.append(
            f"Insurer Decision Date: {request.decision_date}"
        )

    financial_section = build_financial_section(request)

    if financial_section:
        sections.append(financial_section)

    if request.rejection_reason:
        sections.append(
            "Reason Stated by Insurer:\n"
            + request.rejection_reason.strip()
        )

    sections.append(
        "Reason for Request:\n" + request.appeal_reason
    )

    deduction_section = build_deduction_section(
        request.disputed_deductions
    )

    if deduction_section:
        sections.append(deduction_section)

    policy_section = build_policy_clause_section(
        request.relevant_policy_clauses
    )

    if policy_section:
        sections.append(policy_section)

    if request.additional_explanation:
        sections.append(
            "Additional Information:\n"
            + request.additional_explanation.strip()
        )

    document_section = build_document_section(
        request.supporting_documents
    )

    if document_section:
        sections.append(document_section)

    sections.append(
        "Requested Resolution:\n"
        + request.requested_resolution
    )

    sections.append(
        "I request a written response explaining the review "
        "outcome, including relevant policy provisions and "
        "calculations where applicable."
    )

    closing = (
        "Thank you for reviewing my request.\n\n"
        "Sincerely,\n"
        f"{request.policyholder_name}"
    )

    if request.email:
        closing += f"\nEmail: {request.email}"

    if request.phone:
        closing += f"\nPhone: {request.phone}"

    sections.append(closing)

    return "\n\n".join(sections)


# ============================================================
# MAIN CLAIM APPEAL ENGINE
# ============================================================

def analyze_claim_appeal(
    request: ClaimAppealRequest
) -> ClaimAppealResponse:
    appeal_type = get_appeal_type(request.claim_status)

    warnings = review_financial_information(request)

    if request.claim_status not in {
        "rejected",
        "partially_approved"
    }:
        warnings.append(
            "The claim is not classified as rejected or partially "
            "approved. A clarification letter will be generated "
            "instead of an appeal."
        )

    if not request.relevant_policy_clauses:
        warnings.append(
            "No policy clauses were supplied. Verify relevant "
            "policy provisions before submitting the letter."
        )

    if not request.supporting_documents:
        warnings.append(
            "No supporting documents were confirmed "
            "by the policyholder."
        )

    appeal_letter = generate_appeal_letter(request)

    supporting_documents = build_supporting_document_list(request)

    clarification_questions = generate_clarification_questions(request)

    generated_at = datetime.now(
        timezone.utc
    ).isoformat(timespec="seconds")

    return ClaimAppealResponse(
        claim_number=request.claim_number,
        appeal_type=appeal_type,
        appeal_letter=appeal_letter,
        supporting_documents=supporting_documents,
        clarification_questions=clarification_questions,
        warnings=warnings,
        generated_at=generated_at,
        message=(
            "Claim appeal draft generated. Review all details "
            "before submitting the request to the insurer."
        ),
        disclaimer=(
            "This is an automatically generated draft based on "
            "user-provided information. It does not establish "
            "that an insurer's decision is incorrect, guarantee "
            "claim approval, or constitute legal advice. "
            "Verify all statements, amounts, policy clauses, "
            "and supporting documents before use."
        )
    )