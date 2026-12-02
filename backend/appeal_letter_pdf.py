"""
AI Health Guardian v3.4
Claim Appeal Letter PDF Generator

Generates PDF documents in memory using ReportLab.
"""

from io import BytesIO
from html import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    ParagraphStyle,
    getSampleStyleSheet
)
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)


# ============================================================
# DEFAULT DISCLAIMER
# ============================================================

DISCLAIMER = (
    "Draft generated from user-provided information. "
    "Verify all statements, amounts, policy clauses, "
    "and attachments before submitting to the insurer. "
    "This document does not determine claim eligibility "
    "or constitute legal advice."
)


# ============================================================
# PDF GENERATOR
# ============================================================

def generate_appeal_letter_pdf(
    appeal_letter: str,
    disclaimer: str = DISCLAIMER
) -> bytes:
    """
    Generate an appeal letter PDF entirely in memory.

    Args:
        appeal_letter: Generated appeal letter text.
        disclaimer: Disclaimer to include in the PDF.

    Returns:
        bytes: Generated PDF content.
    """

    if not isinstance(appeal_letter, str):
        raise TypeError(
            "Appeal letter must be text."
        )

    if not appeal_letter.strip():
        raise ValueError(
            "Appeal letter cannot be empty."
        )

    if not isinstance(disclaimer, str):
        raise TypeError(
            "Disclaimer must be text."
        )

    # Create in-memory buffer.
    buffer = BytesIO()

    # Configure PDF document.
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=45,
        rightMargin=45,
        topMargin=50,
        bottomMargin=50,
        title="AI Health Guardian - Claim Appeal Letter",
        author="AI Health Guardian"
    )

    # ========================================================
    # STYLES
    # ========================================================

    base_styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "AppealTitle",
        parent=base_styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=21,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#1565C0"),
        spaceAfter=16
    )

    body_style = ParagraphStyle(
        "AppealBody",
        parent=base_styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=15,
        spaceAfter=10,
        splitLongWords=True
    )

    note_style = ParagraphStyle(
        "AppealNote",
        parent=body_style,
        fontSize=8,
        leading=12,
        textColor=colors.HexColor("#64748B"),
        spaceBefore=12
    )

    # ========================================================
    # BUILD PDF CONTENT
    # ========================================================

    story = []

    story.append(
        Paragraph(
            "AI Health Guardian | Claim Appeal Draft",
            title_style
        )
    )

    # Preserve paragraph breaks from the appeal letter.
    paragraphs = appeal_letter.strip().split("\n\n")

    for block in paragraphs:

        lines = block.strip().splitlines()

        if not lines:
            continue

        # Escape user-provided text to prevent it from
        # being interpreted as ReportLab markup.
        safe_lines = [
            escape(line)
            for line in lines
        ]

        formatted_text = "<br/>".join(safe_lines)

        story.append(
            Paragraph(
                formatted_text,
                body_style
            )
        )

    story.append(
        Spacer(1, 10)
    )

    story.append(
        Paragraph(
            "Important Disclaimer",
            body_style
        )
    )

    story.append(
        Paragraph(
            escape(disclaimer or DISCLAIMER),
            note_style
        )
    )

    # ========================================================
    # PAGE FOOTER
    # ========================================================

    def draw_footer(canvas, doc):

        canvas.saveState()

        canvas.setFont(
            "Helvetica",
            8
        )

        canvas.setFillColor(
            colors.HexColor("#64748B")
        )

        canvas.drawString(
            45,
            25,
            "AI Health Guardian | Draft for review"
        )

        canvas.drawRightString(
            A4[0] - 45,
            25,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # ========================================================
    # GENERATE PDF
    # ========================================================

    document.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer
    )

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes