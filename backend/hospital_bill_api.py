from fastapi import APIRouter, UploadFile, File, HTTPException
import pymupdf

from hospital_bill import analyze_hospital_bill


router = APIRouter(
    prefix="/hospital-bill",
    tags=["Hospital Bill Analyzer"]
)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100


@router.post("/analyze")
async def analyze_bill(file: UploadFile = File(...)):

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size must not exceed 10 MB"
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

        analysis = analyze_hospital_bill(pages)

        return {
            "filename": file.filename,
            "total_pages": len(pages),
            "analysis": analysis
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to process hospital bill PDF"
        )

    finally:
        await file.close()