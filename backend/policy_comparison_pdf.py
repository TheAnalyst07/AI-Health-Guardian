"""
AI Health Guardian v3.5
Insurance Policy Comparison PDF Generator

Generates a professional PDF comparison report
using ReportLab.

The PDF is generated entirely in memory.
"""

from io import BytesIO
from html import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_CENTER

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)

from policy_comparison import PolicyComparisonResponse


# ============================================================
# COLORS
# ============================================================

PRIMARY = colors.HexColor("#1565C0")
DARK_BLUE = colors.HexColor("#1E3A8A")
LIGHT_BLUE = colors.HexColor("#EFF6FF")

TEXT_COLOR = colors.HexColor("#334155")
MUTED_COLOR = colors.HexColor("#64748B")

GREEN = colors.HexColor("#DCFCE7")
YELLOW = colors.HexColor("#FEF3C7")
GRAY = colors.HexColor("#F1F5F9")

WHITE = colors.white


# ============================================================
# SAFE TEXT
# ============================================================

def safe_text(value):

    if value is None:
        return "Not available"

    text = str(value).strip()

    if not text:
        return "Not available"

    return escape(text)


# ============================================================
# STATUS LABEL
# ============================================================

def get_status_label(status):

    labels = {
        "matched": "Matched",
        "different": "Different",
        "not_verified": "Not Verified"
    }

    return labels.get(status, "Unknown")


# ============================================================
# PDF GENERATOR
# ============================================================

def generate_policy_comparison_pdf(
    comparison: PolicyComparisonResponse
) -> bytes:

    """
    Generate a policy comparison PDF.

    Args:
        comparison: PolicyComparisonResponse object.

    Returns:
        PDF content as bytes.
    """

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=45,
        bottomMargin=45,
        title="AI Health Guardian - Policy Comparison",
        author="AI Health Guardian"
    )

    styles = getSampleStyleSheet()

    # ========================================================
    # CUSTOM STYLES
    # ========================================================

    title_style = ParagraphStyle(
        "ComparisonTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=23,
        alignment=TA_CENTER,
        textColor=PRIMARY,
        spaceAfter=15
    )

    heading_style = ParagraphStyle(
        "ComparisonHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=17,
        textColor=DARK_BLUE,
        spaceBefore=16,
        spaceAfter=10
    )

    body_style = ParagraphStyle(
        "ComparisonBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=TEXT_COLOR,
        spaceAfter=8,
        splitLongWords=True
    )

    table_style = ParagraphStyle(
        "ComparisonTableText",
        parent=body_style,
        fontSize=7.5,
        leading=11,
        spaceAfter=0,
        wordWrap="CJK"
    )

    table_header_style = ParagraphStyle(
        "ComparisonTableHeader",
        parent=table_style,
        fontName="Helvetica-Bold",
        textColor=WHITE
    )

    note_style = ParagraphStyle(
        "ComparisonNote",
        parent=body_style,
        fontSize=8,
        leading=12,
        textColor=MUTED_COLOR
    )

    story = []

    # ========================================================
    # REPORT TITLE
    # ========================================================

    story.append(
        Paragraph(
            "AI Health Guardian",
            title_style
        )
    )

    story.append(
        Paragraph(
            "Insurance Policy Comparison Report",
            heading_style
        )
    )

    story.append(
        Paragraph(
            "Automatically generated comparison of "
            "extracted insurance policy information.",
            body_style
        )
    )

    story.append(Spacer(1, 12))

    # ========================================================
    # POLICY INFORMATION
    # ========================================================

    story.append(
        Paragraph(
            "Policies Compared",
            heading_style
        )
    )

    story.append(
        Paragraph(
            "<b>Policy A:</b> "
            + safe_text(comparison.policy_a_filename),
            body_style
        )
    )

    story.append(
        Paragraph(
            "<b>Policy B:</b> "
            + safe_text(comparison.policy_b_filename),
            body_style
        )
    )

    story.append(Spacer(1, 10))

    # ========================================================
    # COMPARISON OVERVIEW
    # ========================================================

    story.append(
        Paragraph(
            "Comparison Overview",
            heading_style
        )
    )

    overview_data = [
        [
            "Matching Fields",
            "Different Fields",
            "Not Verified"
        ],
        [
            str(comparison.matches_count),
            str(comparison.differences_count),
            str(comparison.not_verified_count)
        ]
    ]

    overview_table = Table(
        overview_data,
        colWidths=[170, 170, 170]
    )

    overview_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                LIGHT_BLUE
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, -1),
                DARK_BLUE
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "FONTNAME",
                (0, 1),
                (-1, 1),
                "Helvetica-Bold"
            ),
            (
                "FONTSIZE",
                (0, 1),
                (-1, 1),
                15
            ),
            (
                "ALIGN",
                (0, 0),
                (-1, -1),
                "CENTER"
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "MIDDLE"
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                12
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                12
            ),
            (
                "BOX",
                (0, 0),
                (-1, -1),
                0.5,
                colors.HexColor("#CBD5E1")
            )
        ])
    )

    story.append(overview_table)

    story.append(Spacer(1, 20))

    # ========================================================
    # DETAILED COMPARISON TABLE
    # ========================================================

    story.append(
        Paragraph(
            "Detailed Policy Comparison",
            heading_style
        )
    )

    headers = [
        "Feature",
        "Policy A",
        "Policy B",
        "Status"
    ]

    table_data = [
        [
            Paragraph(
                header,
                table_header_style
            )
            for header in headers
        ]
    ]

    row_colors = []

    for index, row in enumerate(comparison.comparisons):

        policy_a_value = safe_text(
            row.policy_a_value
        )

        policy_b_value = safe_text(
            row.policy_b_value
        )

        if row.policy_a_page is not None:
            policy_a_value += (
                "<br/><font color='#64748B'>"
                f"Page {row.policy_a_page}"
                "</font>"
            )

        if row.policy_b_page is not None:
            policy_b_value += (
                "<br/><font color='#64748B'>"
                f"Page {row.policy_b_page}"
                "</font>"
            )

        table_data.append([
            Paragraph(
                safe_text(row.label),
                table_style
            ),
            Paragraph(
                policy_a_value,
                table_style
            ),
            Paragraph(
                policy_b_value,
                table_style
            ),
            Paragraph(
                get_status_label(row.status),
                table_style
            )
        ])

        if row.status == "matched":
            background = GREEN

        elif row.status == "different":
            background = YELLOW

        else:
            background = GRAY

        row_colors.append(
            (
                "BACKGROUND",
                (0, index + 1),
                (-1, index + 1),
                background
            )
        )

    comparison_table = Table(
        table_data,
        colWidths=[105, 160, 160, 85],
        repeatRows=1,
        hAlign="LEFT"
    )

    comparison_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                DARK_BLUE
            ),
            (
                "VALIGN",
                (0, 0),
                (-1, -1),
                "TOP"
            ),
            (
                "LEFTPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                8
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                10
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#CBD5E1")
            ),
            *row_colors
        ])
    )

    story.append(comparison_table)

    story.append(Spacer(1, 18))

    # ========================================================
    # COMPARISON SUMMARY
    # ========================================================

    story.append(
        Paragraph(
            "Comparison Summary",
            heading_style
        )
    )

    for item in comparison.summary:

        story.append(
            Paragraph(
                "&#8226; " + safe_text(item),
                body_style
            )
        )

    story.append(Spacer(1, 15))

    # ========================================================
    # DISCLAIMER
    # ========================================================

    story.append(
        Paragraph(
            "Important Disclaimer",
            heading_style
        )
    )

    story.append(
        Paragraph(
            safe_text(comparison.disclaimer),
            note_style
        )
    )

    story.append(
        Paragraph(
            "Generated at: "
            + safe_text(comparison.generated_at),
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
            MUTED_COLOR
        )

        canvas.drawString(
            35,
            25,
            "AI Health Guardian | Policy Comparison"
        )

        canvas.drawRightString(
            A4[0] - 35,
            25,
            f"Page {doc.page}"
        )

        canvas.restoreState()

    # ========================================================
    # BUILD PDF
    # ========================================================

    document.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer
    )

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes