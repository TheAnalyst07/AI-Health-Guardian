from decimal import Decimal, InvalidOperation


# ============================================================
# AI HEALTH GUARDIAN
# COMBINED CLAIM REVIEW ENGINE
# SOURCE-REFERENCED VERSION
# ============================================================


def to_decimal(value):

    if value is None:
        return None

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            return None

        return amount

    except (InvalidOperation, ValueError, TypeError):
        return None


def normalize_text(value):

    if value is None:
        return ""

    return " ".join(str(value).lower().split())


def get_field(data, field_name):

    if not isinstance(data, dict):
        return {
            "value": None,
            "page": None
        }

    field = data.get(field_name)

    if isinstance(field, dict):
        return {
            "value": field.get("value"),
            "page": field.get("page")
        }

    return {
        "value": None,
        "page": None
    }


def get_field_value(data, field_name):

    return get_field(data, field_name)["value"]


# ============================================================
# SOURCE REFERENCES
# ============================================================

def make_source(document, page, field=None):

    if page is None:
        return None

    source = {
        "document": document,
        "page": page
    }

    if field:
        source["field"] = field

    return source


def collect_sources(*sources):

    result = []
    seen = set()

    for source in sources:

        if source is None:
            continue

        key = (
            source["document"],
            source["page"],
            source.get("field")
        )

        if key not in seen:
            seen.add(key)
            result.append(source)

    return result


def make_check(
    name,
    status,
    message,
    sources=None
):

    return {
        "check": name,
        "status": status,
        "message": message,
        "sources": sources or []
    }


# ============================================================
# POLICY NUMBER COMPARISON
# ============================================================

def compare_policy_numbers(policy, claim):

    policy_field = get_field(
        policy,
        "policy_number"
    )

    claim_field = get_field(
        claim,
        "policy_number"
    )

    sources = collect_sources(
        make_source(
            "policy",
            policy_field["page"],
            "policy_number"
        ),
        make_source(
            "claim_letter",
            claim_field["page"],
            "policy_number"
        )
    )

    policy_number = policy_field["value"]
    claim_number = claim_field["value"]

    if not policy_number or not claim_number:

        return make_check(
            "Policy Number",
            "not_verified",
            "Policy number could not be compared.",
            sources
        )

    if normalize_text(policy_number) == normalize_text(
        claim_number
    ):

        return make_check(
            "Policy Number",
            "matched",
            "Policy numbers match.",
            sources
        )

    return make_check(
        "Policy Number",
        "review",
        "Policy numbers differ. Verify that the uploaded "
        "documents belong to the same insurance policy.",
        sources
    )


# ============================================================
# INSURANCE COMPANY COMPARISON
# ============================================================

def compare_insurance_company(policy, claim):

    policy_field = get_field(
        policy,
        "insurance_company"
    )

    claim_field = get_field(
        claim,
        "insurance_company"
    )

    sources = collect_sources(
        make_source(
            "policy",
            policy_field["page"],
            "insurance_company"
        ),
        make_source(
            "claim_letter",
            claim_field["page"],
            "insurance_company"
        )
    )

    policy_company = policy_field["value"]
    claim_company = claim_field["value"]

    if not policy_company or not claim_company:

        return make_check(
            "Insurance Company",
            "not_verified",
            "Insurance company could not be compared.",
            sources
        )

    if normalize_text(policy_company) == normalize_text(
        claim_company
    ):

        return make_check(
            "Insurance Company",
            "matched",
            "Insurance company names match.",
            sources
        )

    return make_check(
        "Insurance Company",
        "review",
        "Insurance company names differ. Verify whether "
        "the documents refer to the same insurer.",
        sources
    )


# ============================================================
# HOSPITAL BILL VS CLAIM
# ============================================================

def compare_bill_and_claim(
    bill,
    claim_summary,
    claim_information
):

    bill_total = to_decimal(
        bill.get("stated_total")
    )

    claimed_amount = to_decimal(
        claim_summary.get("claimed_amount")
    )

    claim_field = get_field(
        claim_information,
        "claim_amount"
    )

    sources = collect_sources(
        make_source(
            "hospital_bill",
            bill.get("stated_total_page"),
            "stated_total"
        ),
        make_source(
            "claim_letter",
            claim_field["page"],
            "claim_amount"
        )
    )

    if bill_total is None or claimed_amount is None:

        return make_check(
            "Hospital Bill vs Claim",
            "not_verified",
            "Hospital bill total or claimed amount is missing.",
            sources
        )

    difference = bill_total - claimed_amount

    if abs(difference) <= Decimal("0.01"):

        return make_check(
            "Hospital Bill vs Claim",
            "matched",
            "Hospital stated total matches the claimed amount.",
            sources
        )

    return make_check(
        "Hospital Bill vs Claim",
        "review",
        (
            "Hospital stated total differs from the claimed "
            f"amount by INR {abs(difference):.2f}. "
            "Request clarification if necessary."
        ),
        sources
    )


# ============================================================
# CLAIM FINANCIAL RECONCILIATION
# ============================================================

def verify_claim_finances(
    claim_summary,
    claim_information
):

    claimed = to_decimal(
        claim_summary.get("claimed_amount")
    )

    approved = to_decimal(
        claim_summary.get("approved_amount")
    )

    stated_deduction = to_decimal(
        claim_summary.get("stated_deduction")
    )

    sources = collect_sources(
        make_source(
            "claim_letter",
            get_field(
                claim_information,
                "claim_amount"
            )["page"],
            "claim_amount"
        ),
        make_source(
            "claim_letter",
            get_field(
                claim_information,
                "approved_amount"
            )["page"],
            "approved_amount"
        ),
        make_source(
            "claim_letter",
            get_field(
                claim_information,
                "deducted_amount"
            )["page"],
            "deducted_amount"
        )
    )

    if (
        claimed is None
        or approved is None
        or stated_deduction is None
    ):

        return make_check(
            "Claim Financial Reconciliation",
            "not_verified",
            "Required financial amounts are missing.",
            sources
        )

    calculated_deduction = claimed - approved

    difference = calculated_deduction - stated_deduction

    breakdown_difference = to_decimal(
        claim_summary.get("breakdown_difference")
    )

    if (
        abs(difference) <= Decimal("0.01")
        and (
            breakdown_difference is None
            or abs(breakdown_difference) <= Decimal("0.01")
        )
    ):

        message = (
            "Claimed, approved, and deducted amounts reconcile."
        )

        if breakdown_difference is None:
            message += (
                " Itemized deduction reconciliation "
                "could not be independently verified."
            )

        return make_check(
            "Claim Financial Reconciliation",
            "matched",
            message,
            sources
        )

    return make_check(
        "Claim Financial Reconciliation",
        "review",
        (
            "Claim amounts or the deduction breakdown "
            "do not reconcile. Verify the figures."
        ),
        sources
    )


# ============================================================
# POLICY CONDITIONS
# ============================================================

def review_policy_conditions(
    policy,
    additional_conditions,
    deductions,
    policy_identity_verified
):

    findings = []

    copayment_field = get_field(
        policy,
        "co_payment"
    )

    room_field = get_field(
        policy,
        "room_rent_limit"
    )

    for deduction in deductions:

        reason = normalize_text(
            deduction.get("reason")
        )

        deduction_source = make_source(
            "claim_letter",
            deduction.get("page"),
            "deduction"
        )

        # Co-payment review
        if (
            "co-payment" in reason
            or "copayment" in reason
            or "co pay" in reason
        ):

            sources = collect_sources(
                make_source(
                    "policy",
                    copayment_field["page"],
                    "co_payment"
                ),
                deduction_source
            )

            if not policy_identity_verified:

                findings.append(
                    make_check(
                        "Co-payment",
                        "not_verified",
                        "A co-payment deduction was found, but "
                        "the policy and claim documents have "
                        "not been confirmed as belonging together. "
                        "Verify document identity before applying "
                        "the policy condition.",
                        sources
                    )
                )

            elif copayment_field["value"]:

                findings.append(
                    make_check(
                        "Co-payment",
                        "review",
                        (
                            "The insurer lists a co-payment deduction. "
                            "The uploaded policy states: "
                            f"{copayment_field['value']} "
                            "Verify the calculation and applicability."
                        ),
                        sources
                    )
                )

            else:

                findings.append(
                    make_check(
                        "Co-payment",
                        "not_verified",
                        "A co-payment deduction was identified, "
                        "but the policy condition was not extracted.",
                        sources
                    )
                )

        # Room-related deduction review
        if "room" in reason:

            sources = collect_sources(
                make_source(
                    "policy",
                    room_field["page"],
                    "room_rent_limit"
                ),
                deduction_source
            )

            if not policy_identity_verified:

                findings.append(
                    make_check(
                        "Room Accommodation",
                        "not_verified",
                        "A room-related deduction was found, but "
                        "the policy and claim documents have "
                        "not been confirmed as belonging together. "
                        "Verify document identity before applying "
                        "the room accommodation condition.",
                        sources
                    )
                )

            elif room_field["value"]:

                findings.append(
                    make_check(
                        "Room Accommodation",
                        "review",
                        (
                            "The insurer lists a room-related deduction. "
                            "The uploaded policy states: "
                            f"{room_field['value']} "
                            "Verify the hospital room category, "
                            "charges, and applicable conditions."
                        ),
                        sources
                    )
                )

            else:

                findings.append(
                    make_check(
                        "Room Accommodation",
                        "not_verified",
                        "A room-related deduction was identified, "
                        "but the policy restriction was not extracted.",
                        sources
                    )
                )

    if not isinstance(additional_conditions, dict):
        additional_conditions = {}

    waiting_periods = additional_conditions.get(
        "waiting_periods",
        []
    )

    exclusions = additional_conditions.get(
        "exclusions",
        []
    )

    return {
        "deduction_related_findings": findings,
        "waiting_periods_for_review": waiting_periods,
        "exclusions_for_review": exclusions
    }


# ============================================================
# REQUESTED DOCUMENTS
# ============================================================

def review_requested_documents(claim_analysis):

    requested = claim_analysis.get(
        "requested_documents",
        []
    )

    results = []

    for item in requested:

        results.append({
            "document": item.get("document"),
            "page": item.get("page"),
            "status": "confirmation_required",
            "message": (
                "The insurer requested this document. "
                "Confirm whether it is still outstanding."
            )
        })

    return results


# ============================================================
# MAIN COMBINED REVIEW
# ============================================================

def analyze_combined_claim(
    policy_analysis,
    bill_analysis,
    claim_analysis
):

    policy = policy_analysis.get(
        "policy_information"
    ) or {}

    additional_conditions = policy_analysis.get(
        "additional_conditions"
    ) or {}

    claim_information = claim_analysis.get(
        "claim_information"
    ) or {}

    claim_summary = claim_analysis.get(
        "financial_summary"
    ) or {}

    deductions = claim_analysis.get(
        "deductions"
    ) or []

    policy_check = compare_policy_numbers(
        policy,
        claim_information
    )

    insurer_check = compare_insurance_company(
        policy,
        claim_information
    )

    bill_check = compare_bill_and_claim(
        bill_analysis,
        claim_summary,
        claim_information
    )

    financial_check = verify_claim_finances(
        claim_summary,
        claim_information
    )

    checks = [
        policy_check,
        insurer_check,
        bill_check,
        financial_check
    ]

    # Both identifiers must match before we treat
    # policy conditions as belonging to this claim.
    policy_identity_verified = (
        policy_check["status"] == "matched"
        and insurer_check["status"] == "matched"
    )

    policy_review = review_policy_conditions(
        policy,
        additional_conditions,
        deductions,
        policy_identity_verified
    )

    requested_documents = review_requested_documents(
        claim_analysis
    )

    review_count = sum(
        check["status"] == "review"
        for check in checks
    )

    review_count += sum(
        finding["status"] == "review"
        for finding in policy_review[
            "deduction_related_findings"
        ]
    )

    not_verified_count = sum(
        check["status"] == "not_verified"
        for check in checks
    )

    not_verified_count += sum(
        finding["status"] == "not_verified"
        for finding in policy_review[
            "deduction_related_findings"
        ]
    )

    return {
        "summary": {
            "hospital_bill_total": bill_analysis.get(
                "stated_total"
            ),
            "claimed_amount": claim_summary.get(
                "claimed_amount"
            ),
            "approved_amount": claim_summary.get(
                "approved_amount"
            ),
            "deducted_amount": claim_summary.get(
                "stated_deduction"
            ),
            "claim_status": claim_analysis.get(
                "normalized_claim_status",
                "unknown"
            )
        },

        "document_checks": checks,

        "policy_review": policy_review,

        "requested_documents": requested_documents,

        "policy_identity_verified": policy_identity_verified,

        "review_items_count": review_count,

        "not_verified_items_count": not_verified_count,

        "message": (
            "Combined claim review completed. "
            "Verify findings against the original documents."
        ),

        "disclaimer": (
            "This system does not determine claim eligibility, "
            "coverage, or whether insurer deductions are justified. "
            "Matching identifiers alone do not prove that "
            "the documents belong to the same claim."
        )
    }