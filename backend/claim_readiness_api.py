from fastapi import APIRouter, HTTPException

from claim_readiness import (
    ClaimReadinessRequest,
    analyze_claim_readiness,
    DOCUMENT_CATALOG,
    CLAIM_TYPE_DOCUMENTS
)


router = APIRouter(
    prefix="/claim-readiness",
    tags=["Claim Readiness Checker"]
)


@router.get("/document-types")
def get_document_types():
    return {
        "document_catalog": DOCUMENT_CATALOG,
        "claim_types": CLAIM_TYPE_DOCUMENTS
    }


@router.post("/analyze")
def analyze_readiness(request: ClaimReadinessRequest):

    try:
        return analyze_claim_readiness(request)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )