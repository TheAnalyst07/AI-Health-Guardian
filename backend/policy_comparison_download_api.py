"""
AI Health Guardian v3.5
Insurance Policy Comparison PDF Download API

Accepts policy comparison results and generates
a downloadable PDF report using ReportLab.
"""

from io import BytesIO

from fastapi import (
    APIRouter,
    HTTPException
)

from fastapi.responses import StreamingResponse

from policy_comparison import PolicyComparisonResponse

from policy_comparison_pdf import (
    generate_policy_comparison_pdf
)


# ============================================================
# API ROUTER
# ============================================================

router = APIRouter(
    prefix="/policy-comparison",
    tags=["Insurance Policy Comparison Downloads"]
)


# ============================================================
# DOWNLOAD COMPARISON PDF
# ============================================================

@router.post("/download-pdf")
def download_policy_comparison_pdf(
    comparison: PolicyComparisonResponse
):

    """
    Generate and download an insurance policy
    comparison report as a PDF.

    Request body:
        PolicyComparisonResponse

    Returns:
        StreamingResponse containing PDF bytes.
    """

    try:

        # Generate the PDF using the existing generator.
        pdf_bytes = generate_policy_comparison_pdf(
            comparison
        )

        # Ensure the PDF was generated successfully.
        if not pdf_bytes.startswith(b"%PDF-"):

            raise HTTPException(
                status_code=500,
                detail="PDF generation failed."
            )

        # Return the generated PDF.
        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    'attachment; '
                    'filename="AI_Health_Guardian_Policy_Comparison.pdf"'
                ),
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff"
            }
        )

    except HTTPException:
        raise

    except Exception as error:

        # Log the error on the backend without exposing
        # internal implementation details to the client.
        import logging

        logging.exception(
            "Policy comparison PDF generation failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to generate the policy comparison PDF."
        ) from error