"""
AI Health Guardian v4.0
Secure Insurance Claim Analyzer API

Features:
- Centralized PDF validation
- File size validation
- PDF structure validation
- Password-protected PDF rejection
- PDF page limit
- Safe error handling
- Existing claim analysis preserved
"""

import pymupdf

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
)

from claim_analyzer import analyze_claim
from security import validate_uploaded_pdf


# ============================================================
# ROUTER CONFIGURATION
# ============================================================

router = APIRouter(
    prefix="/claim",
    tags=["Insurance Claim Analyzer"],
)


# ============================================================
# CLAIM DOCUMENT ANALYSIS
# ============================================================

@router.post("/analyze")
async def analyze_claim_document(
    file: UploadFile = File(...)
):

    filename = file.filename

    # Validate the PDF through centralized security.
    content = await validate_uploaded_pdf(file)

    try:
        pages = []

        with pymupdf.open(
            stream=content,
            filetype="pdf",
        ) as document:

            for page_number, page in enumerate(
                document,
                start=1,
            ):

                pages.append({
                    "page": page_number,
                    "text": page.get_text(sort=True),
                })

        # Preserve existing claim analysis.
        analysis = analyze_claim(pages)

        return {
            "filename": filename,
            "total_pages": len(pages),
            "analysis": analysis,
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Unable to process claim PDF",
        ) from error