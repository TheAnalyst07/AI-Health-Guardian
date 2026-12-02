"""FastAPI endpoints for AI Health Guardian claim appeal drafting."""

from fastapi import APIRouter

from claim_appeal import (
    ClaimAppealRequest,
    ClaimAppealResponse,
    analyze_claim_appeal,
)


router = APIRouter(
    prefix="/claim-appeal",
    tags=["Claim Appeal Assistant"],
)


@router.post("/analyze", response_model=ClaimAppealResponse)
def analyze_appeal(
    request: ClaimAppealRequest
) -> ClaimAppealResponse:
    """Generate an appeal or clarification letter draft."""

    return analyze_claim_appeal(request)