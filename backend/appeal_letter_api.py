from io import BytesIO

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from appeal_letter_pdf import generate_appeal_letter_pdf


router = APIRouter(
    prefix="/claim-appeal",
    tags=["Claim Appeal Downloads"]
)


class AppealDownloadRequest(BaseModel):
    appeal_letter: str = Field(min_length=1)
    disclaimer: str = ""


@router.post("/download-pdf")
def download_appeal_pdf(request: AppealDownloadRequest):

    try:
        pdf_bytes = generate_appeal_letter_pdf(
            appeal_letter=request.appeal_letter,
            disclaimer=request.disclaimer
        )

        return StreamingResponse(
            BytesIO(pdf_bytes),
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    'attachment; filename="AI_Health_Guardian_Appeal_Letter.pdf"'
                ),
                "Cache-Control": "no-store"
            }
        )

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@router.post("/download-txt")
def download_appeal_txt(request: AppealDownloadRequest):

    content = request.appeal_letter.strip()

    if request.disclaimer.strip():
        content += (
            "\n\nImportant Disclaimer:\n"
            + request.disclaimer.strip()
        )

    return StreamingResponse(
        BytesIO(content.encode("utf-8")),
        media_type="text/plain; charset=utf-8",
        headers={
            "Content-Disposition": (
                'attachment; filename="AI_Health_Guardian_Appeal_Letter.txt"'
            ),
            "Cache-Control": "no-store"
        }
    )