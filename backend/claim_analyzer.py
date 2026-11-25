import re
from decimal import Decimal, InvalidOperation


# ============================================================
# CLAIM FIELD PATTERNS
# ============================================================

FIELD_PATTERNS = {
    "claim_number": [
        r"^(?:Claim Number|Claim No\.?|Claim Reference|Claim ID)\s*:\s*(.+)$"
    ],
    "policy_number": [
        r"^(?:Policy Number|Policy No\.?|Policy Reference)\s*:\s*(.+)$"
    ],
    "insurance_company": [
        r"^(?:Insurance Company|Insurer Name|Insurer)\s*:\s*(.+)$"
    ],
    "claim_status": [
        r"^(?:Claim Status|Decision|Claim Decision)\s*:\s*(.+)$"
    ],
    "claim_amount": [
        r"^(?:Claim Amount|Amount Claimed|Claim Submitted|Total Claimed)\s*:\s*(.+)$"
    ],
    "approved_amount": [
        r"^(?:Approved Amount|Amount Approved|Claim Approved|Payable Amount)\s*:\s*(.+)$"
    ],
    "deducted_amount": [
        r"^(?:Deducted Amount|Total Deductions|Amount Deducted)\s*:\s*(.+)$"
    ],
    "rejection_reason": [
        r"^(?:Rejection Reason|Reason for Rejection|Repudiation Reason)\s*:\s*(.+)$"
    ],
    "decision_date": [
        r"^(?:Decision Date|Settlement Date|Rejection Date)\s*:\s*(.+)$"
    ]
}


DEDUCTION_PATTERN = re.compile(
    r"^(?:Deduction|Deduction Reason)\s*:\s*"
    r"(.+?)\s*\|\s*"
    r"(?:INR\s*|Rs\.?\s*|₹\s*)?"
    r"([\d,]+(?:\.\d{1,2})?)$",
    re.IGNORECASE
)

DOCUMENT_PATTERN = re.compile(
    r"^(?:Missing Document|Required Document|Document Requested)"
    r"\s*:\s*(.+)$",
    re.IGNORECASE
)


# ============================================================
# AMOUNT PARSING
# ============================================================

def parse_amount(value):

    if value is None:
        return None

    try:
        cleaned = re.sub(
            r"(?i)(?:INR|Rs\.?|₹|,|\s)",
            "",
            str(value)
        )

        if not re.fullmatch(
            r"\d+(?:\.\d{1,2})?",
            cleaned
        ):
            return None

        amount = Decimal(cleaned)

        if not amount.is_finite() or amount < 0:
            return None

        return amount

    except (InvalidOperation, ValueError):
        return None


# ============================================================
# FIELD EXTRACTION
# ============================================================

def extract_field(pages, patterns):

    for page in pages:
        for pattern in patterns:

            match = re.search(
                pattern,
                page["text"],
                re.IGNORECASE | re.MULTILINE
            )

            if match:
                value = match.group(1).strip()

                if value:
                    return {
                        "value": value,
                        "page": page["page"]
                    }

    return {
        "value": None,
        "page": None
    }


def extract_claim_fields(pages):

    result = {}

    monetary_fields = {
        "claim_amount",
        "approved_amount",
        "deducted_amount"
    }

    for field_name, patterns in FIELD_PATTERNS.items():

        extracted = extract_field(pages, patterns)

        if field_name in monetary_fields:

            amount = parse_amount(extracted["value"])

            extracted["value"] = (
                float(amount)
                if amount is not None
                else None
            )

        result[field_name] = extracted

    return result


# ============================================================
# CLAIM STATUS CLASSIFICATION
# ============================================================

def classify_claim_status(status):

    if not status:
        return "unknown"

    normalized = status.strip().lower()

    if any(term in normalized for term in [
        "partially approved",
        "partial approval",
        "partially settled",
        "partially paid"
    ]):
        return "partially_approved"

    if any(term in normalized for term in [
        "rejected",
        "repudiated",
        "denied",
        "declined"
    ]):
        return "rejected"

    if any(term in normalized for term in [
        "approved",
        "settled",
        "paid"
    ]):
        return "approved"

    if any(term in normalized for term in [
        "pending",
        "under review",
        "in process"
    ]):
        return "pending"

    return "unknown"


def has_meaningful_rejection_reason(reason):

    if not reason:
        return False

    normalized = reason.strip().lower()

    non_rejection_values = {
        "n/a",
        "na",
        "none",
        "not applicable",
        "not applicable - claim partially approved",
        "no rejection"
    }

    return normalized not in non_rejection_values


# ============================================================
# DEDUCTION EXTRACTION
# ============================================================

def extract_deductions(pages):

    deductions = []

    for page in pages:
        for raw_line in page["text"].splitlines():

            line = raw_line.strip()

            match = DEDUCTION_PATTERN.match(line)

            if not match:
                continue

            reason = match.group(1).strip()
            amount = parse_amount(match.group(2))

            if amount is None:
                continue

            deductions.append({
                "reason": reason,
                "amount": float(amount),
                "page": page["page"]
            })

    return deductions


# ============================================================
# REQUESTED DOCUMENTS
# ============================================================

def extract_requested_documents(pages):

    documents = []
    seen = set()

    for page in pages:
        for raw_line in page["text"].splitlines():

            line = raw_line.strip()

            match = DOCUMENT_PATTERN.match(line)

            if not match:
                continue

            document_name = match.group(1).strip()
            key = document_name.lower()

            if key in seen:
                continue

            seen.add(key)

            documents.append({
                "document": document_name,
                "page": page["page"]
            })

    return documents


# ============================================================
# FINANCIAL CALCULATIONS
# ============================================================

def calculate_claim_summary(fields, deductions):

    claimed = fields["claim_amount"]["value"]
    approved = fields["approved_amount"]["value"]
    stated_deduction = fields["deducted_amount"]["value"]

    calculated_difference = None
    deduction_breakdown_total = None
    reconciliation_difference = None
    breakdown_difference = None

    if claimed is not None and approved is not None:
        calculated_difference = round(
            claimed - approved,
            2
        )

    if deductions:
        deduction_breakdown_total = round(
            sum(item["amount"] for item in deductions),
            2
        )

    if (
        calculated_difference is not None
        and stated_deduction is not None
    ):
        reconciliation_difference = round(
            calculated_difference - stated_deduction,
            2
        )

    if (
        deduction_breakdown_total is not None
        and stated_deduction is not None
    ):
        breakdown_difference = round(
            deduction_breakdown_total - stated_deduction,
            2
        )

    return {
        "claimed_amount": claimed,
        "approved_amount": approved,
        "stated_deduction": stated_deduction,
        "calculated_difference": calculated_difference,
        "deduction_breakdown_total": deduction_breakdown_total,
        "reconciliation_difference": reconciliation_difference,
        "breakdown_difference": breakdown_difference
    }


# ============================================================
# CLAIM WARNINGS
# ============================================================

def generate_warnings(fields, summary, deductions):

    warnings = []

    if fields["claim_status"]["value"] is None:
        warnings.append(
            "Claim decision status was not found."
        )

    if summary["claimed_amount"] is None:
        warnings.append(
            "Claimed amount was not found."
        )

    if summary["approved_amount"] is None:
        warnings.append(
            "Approved amount was not found. "
            "Do not assume the claim was rejected."
        )

    if (
        summary["reconciliation_difference"] is not None
        and abs(summary["reconciliation_difference"]) > 0.01
    ):
        warnings.append(
            "Claimed amount minus approved amount does not "
            "match the stated deduction."
        )

    if (
        summary["breakdown_difference"] is not None
        and abs(summary["breakdown_difference"]) > 0.01
    ):
        warnings.append(
            "Itemized deductions do not match "
            "the stated deduction total."
        )

    if (
        summary["stated_deduction"] is not None
        and summary["stated_deduction"] > 0
        and not deductions
    ):
        warnings.append(
            "A deduction amount was found, but no itemized "
            "deduction breakdown was detected."
        )

    if (
        summary["calculated_difference"] is not None
        and summary["calculated_difference"] < 0
    ):
        warnings.append(
            "Approved amount exceeds claimed amount. "
            "Verify the figures against the original letter."
        )

    return warnings


# ============================================================
# CONSUMER CLARIFICATION QUESTIONS
# ============================================================

def generate_clarification_questions(
    fields,
    summary,
    deductions,
    requested_documents,
    normalized_status
):

    questions = []

    stated_deduction = summary["stated_deduction"]

    if (
        stated_deduction is not None
        and stated_deduction > 0
    ):
        questions.append(
            "Can the insurer explain each deduction "
            "and identify the supporting policy clauses?"
        )

    # Ask rejection-specific questions only when
    # the claim is actually classified as rejected.
    if normalized_status == "rejected":

        rejection_reason = fields["rejection_reason"]["value"]

        if has_meaningful_rejection_reason(rejection_reason):
            questions.append(
                "Which specific policy provision supports "
                "the stated claim rejection?"
            )
        else:
            questions.append(
                "Can the insurer provide the reason "
                "for rejecting the claim?"
            )

    if requested_documents:
        questions.append(
            "Can the insurer confirm which requested documents "
            "are still outstanding and how to submit them?"
        )

    if (
        summary["reconciliation_difference"] is not None
        and abs(summary["reconciliation_difference"]) > 0.01
    ):
        questions.append(
            "Can the insurer explain why the claim amounts "
            "do not reconcile?"
        )

    if deductions:
        questions.append(
            "Can the insurer provide the calculation "
            "used for each listed deduction?"
        )

    return questions


# ============================================================
# MAIN CLAIM ANALYZER
# ============================================================

def analyze_claim(pages):

    fields = extract_claim_fields(pages)

    normalized_status = classify_claim_status(
        fields["claim_status"]["value"]
    )

    deductions = extract_deductions(pages)

    requested_documents = extract_requested_documents(pages)

    summary = calculate_claim_summary(
        fields,
        deductions
    )

    warnings = generate_warnings(
        fields,
        summary,
        deductions
    )

    clarification_questions = generate_clarification_questions(
        fields,
        summary,
        deductions,
        requested_documents,
        normalized_status
    )

    return {
        "claim_information": fields,
        "normalized_claim_status": normalized_status,
        "financial_summary": summary,
        "deductions": deductions,
        "requested_documents": requested_documents,
        "warnings": warnings,
        "clarification_questions": clarification_questions,
        "message": (
            "Claim document analysis completed. "
            "Verify all findings against the insurer's "
            "original decision letter."
        )
    }