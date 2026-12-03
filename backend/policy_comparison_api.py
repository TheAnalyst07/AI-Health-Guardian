"""
AI Health Guardian v3.5
Insurance Policy Comparison API
"""

from fastapi import APIRouter
from pydantic import BaseModel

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
# REQUEST MODEL
# ============================================================

class PolicyComparisonRequest(BaseModel):
    policy_a: PolicyInput
    policy_b: PolicyInput


# ============================================================
# COMPARE TWO POLICIES
# ============================================================

@router.post(
    "/compare",
    response_model=PolicyComparisonResponse
)
def compare_insurance_policies(
    request: PolicyComparisonRequest
) -> PolicyComparisonResponse:

    return compare_policies(
        policy_a=request.policy_a,
        policy_b=request.policy_b
    )