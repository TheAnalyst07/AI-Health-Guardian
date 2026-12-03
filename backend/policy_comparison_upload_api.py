"""
AI Health Guardian v3.5
Insurance Policy PDF Comparison API

Uploads two policy PDFs, extracts information,
and compares their extracted fields.
"""

from fastapi import (
    APIRouter,
    File,
    HTTPException,
    UploadFile
)

from main import (
    extract_pdf,
    is_potential_policy,
    extract_policy_information,
    extract_multiple_conditions
)

from policy_comparison import (
    PolicyInput,
    PolicyComparisonResponse,
    compare_policies
)


# ============================================================
# API ROUTER
# ============================================================

router = APIRouter(
    prefix="/policy-comparison",
    tags=["Insurance Policy Comparison"]
)


# ============================================================
# COMPARE TWO UPLOADED POLICY PDFS
# ============================================================

@router.post(
    "/compare-pdfs",
    response_model=PolicyComparisonResponse
)
async def compare_uploaded_policies(
    policy_a_file: UploadFile = File(...),
    policy_b_file: UploadFile = File(...)
) -> PolicyComparisonResponse:

    # Read and validate both PDFs using existing logic.
    pages_a = await extract_pdf(policy_a_file)
    pages_b = await extract_pdf(policy_b_file)

    # Verify that both documents resemble insurance policies.
    if not is_potential_policy(pages_a):
        raise HTTPException(
            status_code=422,
            detail=(
                "Policy A could not be identified "
                "as a health insurance policy."
            )
        )

    if not is_potential_policy(pages_b):
        raise HTTPException(
            status_code=422,
            detail=(
                "Policy B could not be identified "
                "as a health insurance policy."
            )
        )

    # Extract Policy A information.
    policy_a = PolicyInput(
        filename=policy_a_file.filename or "Policy A",
        policy_information=extract_policy_information(
            pages_a
        ),
        additional_conditions=extract_multiple_conditions(
            pages_a
        )
    )

    # Extract Policy B information.
    policy_b = PolicyInput(
        filename=policy_b_file.filename or "Policy B",
        policy_information=extract_policy_information(
            pages_b
        ),
        additional_conditions=extract_multiple_conditions(
            pages_b
        )
    )

    # Compare the extracted information.
    return compare_policies(
        policy_a,
        policy_b
    )