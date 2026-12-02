from io import BytesIO
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from html import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    KeepTogether
)


# ============================================================
# AI HEALTH GUARDIAN
# PDF REPORT GENERATOR
# VERSION 3.3
# ============================================================

PRIMARY_COLOR = colors.HexColor("#1565C0")
DARK_COLOR = colors.HexColor("#1E293B")
LIGHT_COLOR = colors.HexColor("#EFF6FF")
GRAY_COLOR = colors.HexColor("#64748B")
WARNING_COLOR = colors.HexColor("#FFF7ED")

DISCLAIMER = (
    "This report is generated automatically from extracted "
    "or user-reported information. It does not provide medical "
    "advice, determine insurance coverage, establish claim "
    "eligibility, or confirm that any charge or deduction "
    "is correct. Verify findings against original documents "
    "and confirm disputed matters with the insurer or hospital."
)


# ============================================================
# STYLES
# ============================================================

styles = getSampleStyleSheet()

styles.add(
    ParagraphStyle(
        name="GuardianTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=19,
        leading=25,
        textColor=PRIMARY_COLOR,
        alignment=TA_CENTER,
        spaceAfter=12
    )
)

styles.add(
    ParagraphStyle(
        name="GuardianHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=17,
        textColor=PRIMARY_COLOR,
        spaceBefore=16,
        spaceAfter=9,
        keepWithNext=True
    )
)

styles.add(
    ParagraphStyle(
        name="GuardianBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9,
        leading=14,
        textColor=DARK_COLOR,
        spaceAfter=6,
        splitLongWords=True
    )
)

styles.add(
    ParagraphStyle(
        name="GuardianSmall",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=8,
        leading=12,
        textColor=GRAY_COLOR,
        spaceAfter=5,
        splitLongWords=True
    )
)


# ============================================================
# FORMATTING HELPERS
# ============================================================

def safe_text(value):
    """
    Escape external document text before inserting
    it into ReportLab Paragraph objects.
    """

    if value is None or value == "":
        return "Not available"

    return escape(str(value))


def format_currency(value):
    """
    Format amounts using Indian digit grouping.

    Uses INR instead of the rupee symbol because
    ReportLab's built-in Helvetica font may not
    support the Unicode rupee character.
    """

    if value is None:
        return "Not available"

    try:
        amount = Decimal(str(value))

        if not amount.is_finite():
            return "Not available"

        negative = amount < 0
        amount = abs(amount)

        formatted = f"{amount:,.2f}"
        integer_part, decimal_part = formatted.split(".")

        digits = integer_part.replace(",", "")

        if len(digits) > 3:
            last_three = digits[-3:]
            remaining = digits[:-3]

            groups = []

            while len(remaining) > 2:
                groups.insert(0, remaining[-2:])
                remaining = remaining[:-2]

            if remaining:
                groups.insert(0, remaining)

            integer_part = ",".join(groups + [last_three])
        else:
            integer_part = digits

        prefix = "-" if negative else ""

        return f"{prefix}INR {integer_part}.{decimal_part}"

    except (InvalidOperation, TypeError, ValueError):
        return "Not available"


def get_field_value(data, key):
    """
    Supports extracted fields with the structure:
    {"value": ..., "page": ...}
    """

    if not isinstance(data, dict):
        return None

    field = data.get(key)

    if isinstance(field, dict):
        return field.get("value")

    return field


def format_source(document, page, field=None):
    """
    Create readable source references.
    """

    if page is None:
        return "Source page unavailable"

    label = str(document).replace("_", " ").title()

    result = f"{label}, Page {page}"

    if field:
        result += f" ({str(field).replace('_', ' ')})"

    return result


# ============================================================
# PDF LAYOUT HELPERS
# ============================================================

def add_heading(story, title):
    story.append(
        Paragraph(
            safe_text(title),
            styles["GuardianHeading"]
        )
    )


def add_paragraph(story, text):
    story.append(
        Paragraph(
            safe_text(text),
            styles["GuardianBody"]
        )
    )


def add_small_text(story, text):
    story.append(
        Paragraph(
            safe_text(text),
            styles["GuardianSmall"]
        )
    )


def add_list(story, items, empty_message="No entries available."):
    if not items:
        add_paragraph(story, empty_message)
        return

    for index, item in enumerate(items, start=1):
        add_paragraph(
            story,
            f"{index}. {item}"
        )


def add_table(story, headers, rows):
    """
    Create a table that can span multiple pages.
    """

    if not rows:
        add_paragraph(story, "No information available.")
        return

    data = [
        [
            Paragraph(
                safe_text(header),
                styles["GuardianSmall"]
            )
            for header in headers
        ]
    ]

    for row in rows:
        data.append([
            Paragraph(
                safe_text(value),
                styles["GuardianSmall"]
            )
            for value in row
        ])

    available_width = A4[0] - 72

    column_width = available_width / len(headers)

    table = Table(
        data,
        colWidths=[column_width] * len(headers),
        repeatRows=1,
        hAlign="LEFT"
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                LIGHT_COLOR
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.3,
                colors.HexColor("#CBD5E1")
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
                7
            ),
            (
                "RIGHTPADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "TOPPADDING",
                (0, 0),
                (-1, -1),
                7
            ),
            (
                "BOTTOMPADDING",
                (0, 0),
                (-1, -1),
                7
            )
        ])
    )

    story.append(table)
    story.append(Spacer(1, 10))


def draw_footer(canvas, document):
    """
    Add page numbers to each PDF page.
    """

    canvas.saveState()

    page_number = document.page

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(GRAY_COLOR)

    canvas.drawString(
        36,
        25,
        "AI Health Guardian | Automated Analysis"
    )

    canvas.drawRightString(
        A4[0] - 36,
        25,
        f"Page {page_number}"
    )

    canvas.restoreState()


# ============================================================
# REPORT INITIALIZATION
# ============================================================

def create_report(title, build_content):
    """
    Generate a PDF entirely in memory.

    Returns:
        bytes: Complete PDF content.
    """

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=36,
        leftMargin=36,
        topMargin=45,
        bottomMargin=45,
        title=f"AI Health Guardian - {title}",
        author="AI Health Guardian"
    )

    story = []

    story.append(
        Paragraph(
            "AI Health Guardian",
            styles["GuardianTitle"]
        )
    )

    story.append(
        Paragraph(
            safe_text(title),
            styles["GuardianHeading"]
        )
    )

    generated_at = datetime.now(
        timezone.utc
    ).strftime("%d %B %Y, %H:%M UTC")

    add_small_text(
        story,
        f"Generated: {generated_at}"
    )

    story.append(Spacer(1, 12))

    build_content(story)

    add_heading(story, "Important Disclaimer")

    add_small_text(story, DISCLAIMER)

    document.build(
        story,
        onFirstPage=draw_footer,
        onLaterPages=draw_footer
    )

    pdf_bytes = buffer.getvalue()

    buffer.close()

    return pdf_bytes


# ============================================================
# HOSPITAL BILL REPORT
# ============================================================

def generate_hospital_bill_report(analysis):

    def build(story):

        details = analysis.get(
            "hospital_details"
        ) or {}

        add_heading(story, "Hospital Information")

        add_table(
            story,
            ["Field", "Value"],
            [
                [
                    "Hospital Name",
                    details.get("hospital_name")
                ],
                [
                    "Bill Number",
                    details.get("bill_number")
                ],
                [
                    "Admission Date",
                    details.get("admission_date")
                ],
                [
                    "Discharge Date",
                    details.get("discharge_date")
                ]
            ]
        )

        add_heading(story, "Financial Summary")

        add_table(
            story,
            ["Description", "Amount"],
            [
                [
                    "Calculated Total",
                    format_currency(
                        analysis.get("calculated_total")
                    )
                ],
                [
                    "Hospital Stated Total",
                    format_currency(
                        analysis.get("stated_total")
                    )
                ],
                [
                    "Difference",
                    format_currency(
                        analysis.get("difference")
                    )
                ]
            ]
        )

        add_heading(story, "Itemized Expenses")

        expense_rows = []

        for item in analysis.get("expenses", []):

            expense_rows.append([
                item.get("service_date"),
                item.get("description"),
                item.get("quantity"),
                format_currency(
                    item.get("unit_rate")
                ),
                format_currency(
                    item.get("amount")
                ),
                f"Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            [
                "Date",
                "Description",
                "Qty",
                "Rate",
                "Amount",
                "Source"
            ],
            expense_rows
        )

        add_heading(story, "Potential Duplicate Charges")

        duplicates = analysis.get(
            "potential_duplicates",
            []
        )

        duplicate_rows = []

        for item in duplicates:

            duplicate_rows.append([
                item.get("description"),
                item.get("service_date"),
                format_currency(
                    item.get("amount")
                ),
                f"Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Description", "Date", "Amount", "Source"],
            duplicate_rows
        )

        add_small_text(
            story,
            "Repeated charges are not necessarily incorrect. "
            "Confirm service dates, quantities and actual treatment."
        )

        add_heading(story, "Billing Warnings")

        warnings = []

        for item in analysis.get("expenses", []):

            for warning in item.get("warnings", []):

                warnings.append(
                    f"{item.get('description', 'Expense')}: "
                    f"{warning} "
                    f"(Page {item.get('page', 'N/A')})"
                )

        add_list(
            story,
            warnings,
            "No billing warnings detected by the current rules."
        )

    return create_report(
        "Hospital Bill Analysis Report",
        build
    )


# ============================================================
# INSURANCE CLAIM REPORT
# ============================================================

def generate_claim_report(analysis):

    def build(story):

        information = analysis.get(
            "claim_information"
        ) or {}

        summary = analysis.get(
            "financial_summary"
        ) or {}

        add_heading(story, "Claim Information")

        field_labels = {
            "claim_number": "Claim Number",
            "policy_number": "Policy Number",
            "insurance_company": "Insurance Company",
            "claim_status": "Claim Status",
            "decision_date": "Decision Date",
            "rejection_reason": "Stated Rejection Reason"
        }

        rows = []

        for key, label in field_labels.items():

            field = information.get(key) or {}

            rows.append([
                label,
                get_field_value(information, key),
                format_source(
                    "Claim Letter",
                    field.get("page")
                )
            ])

        add_table(
            story,
            ["Field", "Value", "Source"],
            rows
        )

        add_heading(story, "Financial Summary")

        add_table(
            story,
            ["Description", "Amount"],
            [
                [
                    "Claimed Amount",
                    format_currency(
                        summary.get("claimed_amount")
                    )
                ],
                [
                    "Approved Amount",
                    format_currency(
                        summary.get("approved_amount")
                    )
                ],
                [
                    "Stated Deductions",
                    format_currency(
                        summary.get("stated_deduction")
                    )
                ],
                [
                    "Calculated Difference",
                    format_currency(
                        summary.get("calculated_difference")
                    )
                ],
                [
                    "Reconciliation Difference",
                    format_currency(
                        summary.get("reconciliation_difference")
                    )
                ],
                [
                    "Deduction Breakdown Difference",
                    format_currency(
                        summary.get("breakdown_difference")
                    )
                ]
            ]
        )

        add_heading(story, "Deduction Breakdown")

        deduction_rows = []

        for item in analysis.get("deductions", []):

            deduction_rows.append([
                item.get("reason"),
                format_currency(
                    item.get("amount")
                ),
                f"Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Reason", "Amount", "Source"],
            deduction_rows
        )

        add_heading(story, "Documents Requested by Insurer")

        document_rows = []

        for item in analysis.get(
            "requested_documents",
            []
        ):

            document_rows.append([
                item.get("document"),
                f"Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Document", "Source"],
            document_rows
        )

        add_heading(story, "Claim Review Warnings")

        add_list(
            story,
            analysis.get("warnings", []),
            "No warnings detected by the current rules."
        )

        add_heading(story, "Questions to Ask the Insurer")

        add_list(
            story,
            analysis.get(
                "clarification_questions",
                []
            )
        )

    return create_report(
        "Insurance Claim Analysis Report",
        build
    )


# ============================================================
# COMBINED CLAIM REVIEW REPORT
# ============================================================

def generate_combined_claim_report(review):

    def build(story):

        summary = review.get("summary") or {}

        add_heading(story, "Consolidated Financial Summary")

        add_table(
            story,
            ["Description", "Amount / Status"],
            [
                [
                    "Hospital Bill Total",
                    format_currency(
                        summary.get("hospital_bill_total")
                    )
                ],
                [
                    "Claimed Amount",
                    format_currency(
                        summary.get("claimed_amount")
                    )
                ],
                [
                    "Approved Amount",
                    format_currency(
                        summary.get("approved_amount")
                    )
                ],
                [
                    "Deducted Amount",
                    format_currency(
                        summary.get("deducted_amount")
                    )
                ],
                [
                    "Claim Status",
                    summary.get("claim_status")
                ]
            ]
        )

        add_heading(story, "Document Verification")

        check_rows = []

        for check in review.get(
            "document_checks",
            []
        ):

            sources = ", ".join(
                format_source(
                    source.get("document"),
                    source.get("page"),
                    source.get("field")
                )
                for source in check.get("sources", [])
            )

            check_rows.append([
                check.get("check"),
                check.get("status"),
                check.get("message"),
                sources or "Not available"
            ])

        add_table(
            story,
            ["Check", "Status", "Finding", "Sources"],
            check_rows
        )

        add_heading(story, "Policy Condition Findings")

        policy_review = review.get(
            "policy_review"
        ) or {}

        finding_rows = []

        for finding in policy_review.get(
            "deduction_related_findings",
            []
        ):

            sources = ", ".join(
                format_source(
                    source.get("document"),
                    source.get("page"),
                    source.get("field")
                )
                for source in finding.get("sources", [])
            )

            finding_rows.append([
                finding.get("check"),
                finding.get("status"),
                finding.get("message"),
                sources or "Not available"
            ])

        add_table(
            story,
            ["Condition", "Status", "Finding", "Sources"],
            finding_rows
        )

        add_heading(story, "Waiting Periods for Review")

        waiting_rows = []

        for item in policy_review.get(
            "waiting_periods_for_review",
            []
        ):

            waiting_rows.append([
                item.get("value"),
                f"Policy Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Condition", "Source"],
            waiting_rows
        )

        add_heading(story, "Exclusions for Review")

        exclusion_rows = []

        for item in policy_review.get(
            "exclusions_for_review",
            []
        ):

            exclusion_rows.append([
                item.get("value"),
                f"Policy Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Exclusion", "Source"],
            exclusion_rows
        )

        add_heading(story, "Requested Documents")

        document_rows = []

        for item in review.get(
            "requested_documents",
            []
        ):

            document_rows.append([
                item.get("document"),
                item.get("message"),
                f"Claim Letter Page {item.get('page', 'N/A')}"
            ])

        add_table(
            story,
            ["Document", "Review Note", "Source"],
            document_rows
        )

        add_heading(story, "Review Summary")

        add_paragraph(
            story,
            f"Review required: "
            f"{review.get('review_items_count', 0)}"
        )

        add_paragraph(
            story,
            f"Not verified: "
            f"{review.get('not_verified_items_count', 0)}"
        )

        identity_verified = review.get(
            "policy_identity_verified",
            False
        )

        add_paragraph(
            story,
            "Extracted policy identifiers match: "
            + ("Yes" if identity_verified else "No")
        )

        add_small_text(
            story,
            review.get("disclaimer", DISCLAIMER)
        )

    return create_report(
        "Combined Claim Review Report",
        build
    )


# ============================================================
# CLAIM READINESS REPORT
# ============================================================

def generate_claim_readiness_report(analysis):

    def build(story):

        summary = analysis.get("summary") or {}

        add_heading(story, "Claim Readiness Summary")

        add_table(
            story,
            ["Field", "Value"],
            [
                [
                    "Claim Type",
                    analysis.get("claim_type")
                ],
                [
                    "Readiness Status",
                    analysis.get("readiness_status")
                ],
                [
                    "Total Checklist Documents",
                    summary.get("total_required")
                ],
                [
                    "Reported Uploaded",
                    summary.get("uploaded_count")
                ],
                [
                    "Missing",
                    summary.get("missing_count")
                ],
                [
                    "Not Verified",
                    summary.get("not_verified_count")
                ],
                [
                    "Reported Completion",
                    f"{summary.get('completion_percentage', 0)}%"
                ]
            ]
        )

        add_heading(story, "Document Checklist")

        document_rows = []

        for item in analysis.get(
            "document_checklist",
            []
        ):

            document_rows.append([
                item.get("document_name"),
                item.get("category"),
                item.get("status"),
                item.get("message")
            ])

        add_table(
            story,
            ["Document", "Category", "Status", "Details"],
            document_rows
        )

        add_heading(story, "Missing Documents")

        add_list(
            story,
            [
                item.get("document_name")
                for item in analysis.get(
                    "missing_documents",
                    []
                )
            ],
            "No documents reported missing."
        )

        add_heading(story, "Documents Not Verified")

        add_list(
            story,
            [
                item.get("document_name")
                for item in analysis.get(
                    "not_verified_documents",
                    []
                )
            ],
            "No unverified documents reported."
        )

        add_heading(story, "Recommended Next Steps")

        add_list(
            story,
            analysis.get("next_steps", [])
        )

        add_small_text(
            story,
            analysis.get("disclaimer", DISCLAIMER)
        )

    return create_report(
        "Claim Readiness Report",
        build
    )


# ============================================================
# MAIN REPORT DISPATCHER
# ============================================================

REPORT_GENERATORS = {
    "hospital_bill": generate_hospital_bill_report,
    "claim": generate_claim_report,
    "combined_claim": generate_combined_claim_report,
    "claim_readiness": generate_claim_readiness_report
}


def generate_report(report_type, analysis):
    """
    Generate a PDF for one supported report type.

    Args:
        report_type: Supported report identifier.
        analysis: Existing analyzer's JSON result.

    Returns:
        bytes: Generated PDF.

    Raises:
        ValueError: Unsupported report type.
        TypeError: Invalid analysis payload.
    """

    if not isinstance(analysis, dict):
        raise TypeError(
            "Analysis must be a dictionary."
        )

    generator = REPORT_GENERATORS.get(report_type)

    if generator is None:
        raise ValueError(
            f"Unsupported report type: {report_type}"
        )

    return generator(analysis)