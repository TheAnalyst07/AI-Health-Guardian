from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field


# ============================================================
# AI HEALTH GUARDIAN
# CLAIM READINESS CHECKER
# VERSION 3.2
# ============================================================


# ============================================================
# DOCUMENT CATALOG
# ============================================================

DOCUMENT_CATALOG = {

    "claim_form": {
        "name": "Insurance Claim Form",
        "description": "Claim form specified by the insurer.",
        "category": "Claim Documents"
    },

    "insurance_policy": {
        "name": "Insurance Policy Details",
        "description": "Policy number or supporting policy document.",
        "category": "Insurance Documents"
    },

    "hospital_bill": {
        "name": "Itemized Hospital Bill",
        "description": "Hospital bill showing individual charges.",
        "category": "Hospital Documents"
    },

    "payment_receipts": {
        "name": "Payment Receipts",
        "description": "Receipts supporting payments made.",
        "category": "Financial Documents"
    },

    "discharge_summary": {
        "name": "Discharge Summary",
        "description": "Hospital discharge summary describing treatment.",
        "category": "Medical Documents"
    },

    "prescriptions": {
        "name": "Doctor Prescriptions",
        "description": "Prescriptions related to the treatment.",
        "category": "Medical Documents"
    },

    "diagnostic_reports": {
        "name": "Diagnostic Reports",
        "description": "Relevant laboratory and diagnostic reports.",
        "category": "Medical Documents"
    },

    "identity_proof": {
        "name": "Identity Proof",
        "description": "Identity document if requested by the insurer.",
        "category": "Identity Documents"
    },

    "bank_details": {
        "name": "Bank Account Details",
        "description": "Bank details if required for reimbursement.",
        "category": "Financial Documents"
    },

    "claim_settlement_letter": {
        "name": "Claim Settlement or Rejection Letter",
        "description": "Insurer decision letter for claim review.",
        "category": "Claim Documents"
    }
}


# ============================================================
# DEFAULT DOCUMENT CHECKLISTS
# ============================================================

# These checklists are illustrative.
# Actual requirements vary by insurer, policy and claim type.

CLAIM_TYPE_DOCUMENTS = {

    "reimbursement": [
        "claim_form",
        "insurance_policy",
        "hospital_bill",
        "payment_receipts",
        "discharge_summary",
        "prescriptions",
        "diagnostic_reports",
        "identity_proof",
        "bank_details"
    ],

    "cashless": [
        "insurance_policy",
        "identity_proof",
        "claim_form",
        "discharge_summary",
        "hospital_bill"
    ],

    "claim_review": [
        "insurance_policy",
        "hospital_bill",
        "discharge_summary",
        "claim_settlement_letter"
    ]
}


# ============================================================
# VALID VALUES
# ============================================================

VALID_STATUSES = {
    "uploaded",
    "missing",
    "not_verified"
}

VALID_CLAIM_TYPES = set(CLAIM_TYPE_DOCUMENTS.keys())


# ============================================================
# PYDANTIC REQUEST MODELS
# ============================================================

class DocumentInput(BaseModel):

    document_type: str

    status: str = "not_verified"

    filename: Optional[str] = None


class ClaimReadinessRequest(BaseModel):

    claim_type: str

    documents: list[DocumentInput] = Field(
        default_factory=list
    )

    additional_required_documents: list[str] = Field(
        default_factory=list
    )


# ============================================================
# NORMALIZATION
# ============================================================

def normalize_status(status: str) -> str:

    normalized = status.strip().lower()

    if normalized not in VALID_STATUSES:
        return "not_verified"

    return normalized


def normalize_claim_type(claim_type: str) -> str:

    normalized = claim_type.strip().lower()

    if normalized not in VALID_CLAIM_TYPES:
        raise ValueError(
            "Unsupported claim type. Choose reimbursement, "
            "cashless, or claim_review."
        )

    return normalized


# ============================================================
# REQUIRED DOCUMENTS
# ============================================================

def get_required_documents(
    claim_type: str,
    additional_required_documents=None
):

    required = list(CLAIM_TYPE_DOCUMENTS[claim_type])

    additional_required_documents = (
        additional_required_documents or []
    )

    for document_type in additional_required_documents:

        document_type = document_type.strip().lower()

        if document_type not in DOCUMENT_CATALOG:
            continue

        if document_type not in required:
            required.append(document_type)

    return required


# ============================================================
# CHECK DOCUMENT STATUS
# ============================================================

def check_document(
    document_type: str,
    document_lookup: dict
):

    catalog_entry = DOCUMENT_CATALOG[document_type]

    submitted = document_lookup.get(document_type)

    if submitted is None:

        return {
            "document_type": document_type,
            "document_name": catalog_entry["name"],
            "category": catalog_entry["category"],
            "description": catalog_entry["description"],
            "status": "not_verified",
            "filename": None,
            "message": "Document availability has not been confirmed."
        }

    status = normalize_status(submitted.status)

    filename = submitted.filename

    if status == "uploaded":

        message = (
            "Document reported as uploaded. "
            "Its contents have not been verified."
        )

    elif status == "missing":

        message = "Document reported as missing."

    else:

        message = "Document availability has not been verified."

    return {
        "document_type": document_type,
        "document_name": catalog_entry["name"],
        "category": catalog_entry["category"],
        "description": catalog_entry["description"],
        "status": status,
        "filename": filename,
        "message": message
    }


# ============================================================
# NEXT STEPS
# ============================================================

def generate_next_steps(
    missing_documents: list,
    unverified_documents: list
):

    steps = []

    if missing_documents:

        steps.append(
            "Collect the documents reported as missing "
            "where required for your claim."
        )

    if unverified_documents:

        steps.append(
            "Confirm the availability of documents "
            "marked Not Verified."
        )

    if not missing_documents and not unverified_documents:

        steps.append(
            "All checklist documents have been reported "
            "as uploaded. Verify their completeness."
        )

    steps.append(
        "Confirm the actual document requirements "
        "with your insurer or TPA."
    )

    steps.append(
        "Check the applicable claim submission deadlines."
    )

    return steps


# ============================================================
# MAIN CLAIM READINESS ANALYZER
# ============================================================

def analyze_claim_readiness(
    request: ClaimReadinessRequest
):

    claim_type = normalize_claim_type(
        request.claim_type
    )

    required_documents = get_required_documents(
        claim_type,
        request.additional_required_documents
    )

    # Build a lookup of reported document statuses.
    # If duplicates are supplied, the last entry wins.

    document_lookup = {}

    for document in request.documents:

        document_type = document.document_type.strip().lower()

        if document_type in DOCUMENT_CATALOG:
            document_lookup[document_type] = document

    # Generate checklist results.

    results = []

    for document_type in required_documents:

        result = check_document(
            document_type,
            document_lookup
        )

        results.append(result)

    # Categorize document statuses.

    uploaded_documents = [
        item
        for item in results
        if item["status"] == "uploaded"
    ]

    missing_documents = [
        item
        for item in results
        if item["status"] == "missing"
    ]

    unverified_documents = [
        item
        for item in results
        if item["status"] == "not_verified"
    ]

    # Calculate checklist statistics.

    total_required = len(results)

    uploaded_count = len(uploaded_documents)

    missing_count = len(missing_documents)

    unverified_count = len(unverified_documents)

    completion_percentage = (
        round(
            uploaded_count / total_required * 100,
            2
        )
        if total_required > 0
        else 0
    )

    # Determine reported checklist status.

    if missing_count > 0:

        readiness_status = "documents_missing"

        readiness_message = (
            "Some checklist documents are reported missing."
        )

    elif unverified_count > 0:

        readiness_status = "verification_required"

        readiness_message = (
            "Some checklist documents have not been verified."
        )

    else:

        readiness_status = "reported_complete"

        readiness_message = (
            "All checklist documents have been reported "
            "as uploaded. This does not confirm claim readiness."
        )

    # Generate suggested actions.

    next_steps = generate_next_steps(
        missing_documents,
        unverified_documents
    )

    return {

        "claim_type": claim_type,

        "readiness_status": readiness_status,

        "readiness_message": readiness_message,

        "summary": {
            "total_required": total_required,
            "uploaded_count": uploaded_count,
            "missing_count": missing_count,
            "not_verified_count": unverified_count,
            "completion_percentage": completion_percentage
        },

        "document_checklist": results,

        "missing_documents": missing_documents,

        "not_verified_documents": unverified_documents,

        "next_steps": next_steps,

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(timespec="seconds"),

        "disclaimer": (
            "This is a preliminary document checklist. "
            "It does not verify document contents, "
            "establish insurer requirements, or determine "
            "claim eligibility or approval."
        )
    }