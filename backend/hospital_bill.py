import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation


CATEGORIES = {
    "Room Charges": [
        "room", "bed", "ward", "icu"
    ],
    "Surgery": [
        "surgery", "operation", "procedure",
        "surgeon", "ot charges"
    ],
    "Medicines": [
        "medicine", "pharmacy", "drug",
        "injection", "tablet"
    ],
    "Diagnostics": [
        "blood test", "x-ray", "mri",
        "ct scan", "laboratory", "diagnostic"
    ],
    "Consultation": [
        "consultation", "doctor fee", "physician"
    ]
}

METADATA_LABELS = {
    "bill reference",
    "bill number",
    "bill no",
    "invoice number",
    "invoice no",
    "patient id",
    "patient number",
    "policy number",
    "claim number",
    "admission number",
    "hospital",
    "patient name",
    "date",
    "admission date",
    "discharge date"
}

DATE_PATTERN = r"\d{2}[/-]\d{2}[/-]\d{4}"

MONEY_PATTERN = (
    r"(?:INR\s*|Rs\.?\s*|₹\s*)?"
    r"(\d[\d,]*(?:\.\d{1,2})?)"
)

# Advanced line format:
# 20/11/2026 | Room Charges | 2 | 5000 | 10000
ADVANCED_PATTERN = re.compile(
    rf"^({DATE_PATTERN})\s*\|\s*"
    rf"([^|]+?)\s*\|\s*"
    rf"(\d+(?:\.\d+)?)\s*\|\s*"
    rf"{MONEY_PATTERN}\s*\|\s*"
    rf"{MONEY_PATTERN}$",
    re.IGNORECASE
)

SIMPLE_PATTERN = re.compile(
    rf"^(.+?)\s*:\s*{MONEY_PATTERN}$",
    re.IGNORECASE
)

TOTAL_PATTERN = re.compile(
    rf"^(?:Grand Total|Total Bill|Net Payable)"
    rf"\s*:\s*{MONEY_PATTERN}$",
    re.IGNORECASE
)


def categorize_expense(description: str) -> str:

    text = description.lower()

    for category, keywords in CATEGORIES.items():
        if any(keyword in text for keyword in keywords):
            return category

    return "Other Charges"


def parse_amount(value):

    if value is None:
        return None

    try:
        cleaned = re.sub(
            r"(?i)(?:₹|rs\.?|inr|,|\s)",
            "",
            str(value)
        )

        amount = Decimal(cleaned)

        if not amount.is_finite():
            return None

        return amount

    except (InvalidOperation, ValueError):
        return None


def normalize_date(value):

    if not value:
        return None

    for date_format in ("%d/%m/%Y", "%d-%m-%Y"):
        try:
            parsed = datetime.strptime(value, date_format)
            return parsed.strftime("%d/%m/%Y")
        except ValueError:
            continue

    return None


def is_metadata(description):

    normalized = description.lower().strip()

    return normalized in METADATA_LABELS


def extract_bill_metadata(pages):

    metadata = {
        "hospital_name": None,
        "bill_number": None,
        "admission_date": None,
        "discharge_date": None
    }

    patterns = {
        "hospital_name": [
            r"^Hospital\s*:\s*(.+)$",
            r"^Hospital Name\s*:\s*(.+)$"
        ],
        "bill_number": [
            r"^(?:Bill Reference|Bill Number|Invoice Number)\s*:\s*(.+)$"
        ],
        "admission_date": [
            rf"^Admission Date\s*:\s*({DATE_PATTERN})$"
        ],
        "discharge_date": [
            rf"^Discharge Date\s*:\s*({DATE_PATTERN})$"
        ]
    }

    for page in pages:
        for field, field_patterns in patterns.items():

            if metadata[field] is not None:
                continue

            for pattern in field_patterns:
                match = re.search(
                    pattern,
                    page["text"],
                    re.IGNORECASE | re.MULTILINE
                )

                if match:
                    value = match.group(1).strip()

                    if field.endswith("_date"):
                        value = normalize_date(value)

                    metadata[field] = value
                    break

    return metadata


def create_expense(
    description,
    amount,
    page,
    service_date=None,
    quantity=None,
    unit_rate=None
):

    warnings = []

    if service_date is None:
        warnings.append("Service date not provided")

    if quantity is None:
        warnings.append("Quantity not provided")

    if unit_rate is None:
        warnings.append("Unit rate not provided")

    calculated_amount = None
    amount_difference = None

    if quantity is not None and unit_rate is not None:
        calculated_amount = quantity * unit_rate
        amount_difference = calculated_amount - amount

        if abs(amount_difference) > Decimal("0.01"):
            warnings.append(
                "Quantity multiplied by unit rate "
                "does not match charged amount"
            )

    return {
        "description": description,
        "category": categorize_expense(description),
        "amount": float(amount),
        "page": page,
        "service_date": service_date,
        "quantity": (
            float(quantity)
            if quantity is not None
            else None
        ),
        "unit_rate": (
            float(unit_rate)
            if unit_rate is not None
            else None
        ),
        "calculated_amount": (
            float(calculated_amount)
            if calculated_amount is not None
            else None
        ),
        "amount_difference": (
            float(amount_difference)
            if amount_difference is not None
            else None
        ),
        "warnings": warnings
    }


def analyze_hospital_bill(pages):

    expenses = []
    stated_total = None
    stated_total_page = None

    metadata = extract_bill_metadata(pages)

    for page in pages:

        for raw_line in page["text"].splitlines():

            line = raw_line.strip()

            if not line:
                continue

            # Extract hospital's stated grand total.
            total_match = TOTAL_PATTERN.match(line)

            if total_match:
                stated_total = parse_amount(
                    total_match.group(1)
                )
                stated_total_page = page["page"]
                continue

            # Advanced itemized bill format.
            advanced_match = ADVANCED_PATTERN.match(line)

            if advanced_match:

                service_date = normalize_date(
                    advanced_match.group(1)
                )

                description = advanced_match.group(2).strip()

                quantity = parse_amount(
                    advanced_match.group(3)
                )

                unit_rate = parse_amount(
                    advanced_match.group(4)
                )

                amount = parse_amount(
                    advanced_match.group(5)
                )

                if (
                    amount is None
                    or quantity is None
                    or unit_rate is None
                    or service_date is None
                ):
                    continue

                expenses.append(
                    create_expense(
                        description=description,
                        amount=amount,
                        page=page["page"],
                        service_date=service_date,
                        quantity=quantity,
                        unit_rate=unit_rate
                    )
                )

                continue

            # Existing simple bill format.
            simple_match = SIMPLE_PATTERN.match(line)

            if not simple_match:
                continue

            description = simple_match.group(1).strip()

            if is_metadata(description):
                continue

            amount = parse_amount(
                simple_match.group(2)
            )

            if amount is None:
                continue

            expenses.append(
                create_expense(
                    description=description,
                    amount=amount,
                    page=page["page"]
                )
            )

    calculated_total = sum(
        (
            Decimal(str(item["amount"]))
            for item in expenses
        ),
        Decimal("0")
    )

    difference = None

    if stated_total is not None:
        difference = calculated_total - stated_total

    # Group repeated charges using service details.
    duplicate_groups = defaultdict(list)

    for expense in expenses:

        key = (
            expense["description"].lower(),
            expense["service_date"],
            expense["quantity"],
            expense["unit_rate"],
            expense["amount"]
        )

        duplicate_groups[key].append(expense)

    potential_duplicates = []

    for group in duplicate_groups.values():

        if len(group) > 1:
            potential_duplicates.extend(group[1:])

    missing_information = []

    for expense in expenses:

        if expense["warnings"]:
            missing_information.append({
                "description": expense["description"],
                "page": expense["page"],
                "warnings": expense["warnings"]
            })

    return {
        "hospital_details": metadata,
        "expenses": expenses,
        "calculated_total": float(calculated_total),
        "stated_total": (
            float(stated_total)
            if stated_total is not None
            else None
        ),
        "stated_total_page": stated_total_page,
        "difference": (
            float(difference)
            if difference is not None
            else None
        ),
        "potential_duplicates": potential_duplicates,
        "missing_information": missing_information,
        "message": (
            "Advanced hospital bill analysis completed. "
            "Review all extracted values against the original bill."
        )
    }