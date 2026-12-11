"""
AI Health Guardian v4.0
Secure Hospital Bill Analyzer API

Features:
- Centralized PDF validation
- File size validation
- PDF structure validation
- Password-protected PDF rejection
- PDF page limit
- Safe error handling
- Existing hospital bill analysis preserved
"""

import pymupdf

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
)

from hospital_bill import analyze_hospital_bill

from security import validate_uploaded_pdf


# ============================================================
# ROUTER CONFIGURATION
# ============================================================

router = APIRouter(
    prefix="/hospital-bill",
    tags=["Hospital Bill Analyzer"],
)


# ============================================================
# HOSPITAL BILL ANALYSIS
# ============================================================

@router.post("/analyze")
async def analyze_bill(
    file: UploadFile = File(...)
):

    filename = file.filename

    # Validate the uploaded document using security.py.
    # This returns validated PDF bytes.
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

        # Preserve existing analysis functionality.
        analysis = analyze_hospital_bill(pages)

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
            detail="Unable to process hospital bill PDF",
        ) from error