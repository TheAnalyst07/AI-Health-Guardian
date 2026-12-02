from io import BytesIO
from typing import Any, Dict, Literal

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from report_generator import generate_report


router = APIRouter(
    prefix="/reports",
    tags=["PDF Reports"]
)


ReportType = Literal[
    "hospital_bill",
    "claim",
    "combined_claim",
    "claim_readiness"
]


class ReportRequest(BaseModel):
    report_type: ReportType
    analysis: Dict[str, Any] = Field(default_factory=dict)


@router.post("/generate")
def generate_pdf_report(request: ReportRequest):

    if not request.analysis:
        raise HTTPException(
            status_code=400,
            detail="Analysis data cannot be empty."
        )

    try:
        pdf_bytes = generate_report(
            request.report_type,
            request.analysis
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    filename = f"AI_Health_Guardian_{request.report_type}_report.pdf"

    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="{filename}"'
            ),
            "Cache-Control": "no-store"
        }
    )