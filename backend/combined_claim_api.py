import pymupdf

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException
)

from main import (
    extract_policy_information,
    extract_multiple_conditions,
    is_potential_policy
)

from hospital_bill import analyze_hospital_bill
from claim_analyzer import analyze_claim
from combined_claim import analyze_combined_claim


# =====================================================
# ROUTER CONFIGURATION
# =====================================================

router = APIRouter(
    prefix="/combined-claim",
    tags=["Combined Claim Review"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100


# =====================================================
# PDF READING
# =====================================================

async def read_pdf(file: UploadFile):

    if (
        not file.filename
        or not file.filename.lower().endswith(".pdf")
    ):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="PDF must not exceed 10 MB"
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

        with pymupdf.open(
            stream=content,
            filetype="pdf"
        ) as document:

            if document.needs_pass:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported"
                )

            if document.page_count > MAX_PAGES:
                raise HTTPException(
                    status_code=400,
                    detail="PDF must not exceed 100 pages"
                )

            pages = []

            for page_number, page in enumerate(
                document,
                start=1
            ):
                pages.append({
                    "page": page_number,
                    "text": page.get_text(sort=True)
                })

        return pages

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to process PDF"
        )

    finally:
        await file.close()


# =====================================================
# COMBINED CLAIM API
# =====================================================

@router.post("/analyze")
async def analyze_combined_documents(
    policy_file: UploadFile = File(...),
    hospital_bill_file: UploadFile = File(...),
    claim_file: UploadFile = File(...)
):

    # Step 1: Extract PDF text
    policy_pages = await read_pdf(policy_file)

    bill_pages = await read_pdf(hospital_bill_file)

    claim_pages = await read_pdf(claim_file)

    # Step 2: Check potential policy document
    if not is_potential_policy(policy_pages):
        raise HTTPException(
            status_code=400,
            detail=(
                "The uploaded policy document could not "
                "be identified as a potential insurance policy."
            )
        )

    # Step 3: Analyze insurance policy
    policy_analysis = {
        "policy_information": extract_policy_information(
            policy_pages
        ),
        "additional_conditions": extract_multiple_conditions(
            policy_pages
        )
    }

    # Step 4: Analyze hospital bill
    bill_analysis = analyze_hospital_bill(
        bill_pages
    )

    # Step 5: Analyze claim letter
    claim_analysis = analyze_claim(
        claim_pages
    )

    # Step 6: Combined review
    combined_review = analyze_combined_claim(
        policy_analysis,
        bill_analysis,
        claim_analysis
    )

    return {
        "documents": {
            "policy": policy_file.filename,
            "hospital_bill": hospital_bill_file.filename,
            "claim_letter": claim_file.filename
        },
        "combined_review": combined_review
    }