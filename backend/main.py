"""
AI Health Guardian v3.8
Policy Analysis and BM25 Document Retrieval

Features:
- PDF validation and extraction
- Structured policy information extraction
- Additional policy condition extraction
- Policy document identification
- Improved BM25 retrieval
- Query intent recognition
- Medical condition matching
- Relevance filtering
- Duplicate passage removal
- Source page references

Compatible with existing FastAPI endpoints and
the hybrid insurance chatbot.
"""

import math
import re

from collections import Counter
from typing import Any

import pymupdf

from fastapi import (
    FastAPI,
    File,
    Form,
    HTTPException,
    UploadFile
)

from fastapi.middleware.cors import CORSMiddleware


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="AI Health Guardian API",
    version="1.8.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200"
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"]
)


# ============================================================
# CONFIGURATION
# ============================================================

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100

BM25_K1 = 1.5
BM25_B = 0.75

MAX_CHUNK_LENGTH = 1200

MIN_BM25_SCORE = 0.1
RELATIVE_SCORE_THRESHOLD = 0.45


# ============================================================
# STOP WORDS
# ============================================================

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "what", "which", "who", "how", "does", "do",
    "my", "me", "i", "in", "on", "at", "to",
    "for", "of", "and", "or", "under", "this",
    "that", "with", "about", "can", "will",
    "be", "it", "there", "any", "please",
    "tell", "explain", "show", "give",
    "according", "say", "mentioned", "mention",
    "information", "details"
}


# ============================================================
# SYNONYMS
# ============================================================

SYNONYMS = {
    "copay": "copayment",
    "copays": "copayment",
    "copayments": "copayment",

    "rooms": "accommodation",
    "room": "accommodation",
    "rent": "accommodation",

    "covered": "coverage",
    "cover": "coverage",
    "covers": "coverage",

    "excluded": "exclusion",
    "exclude": "exclusion",
    "exclusions": "exclusion",

    "waiting": "wait",
    "periods": "period",

    "insured": "insurance",

    "surgeries": "surgery",
    "surgical": "surgery",

    "procedures": "procedure",
    "treatments": "treatment",

    "diseases": "disease",
    "conditions": "condition",

    "preexisting": "preexisting",

    "limits": "limit",
    "deductions": "deduction"
}


# ============================================================
# MEDICAL TERMS
# ============================================================

SPECIFIC_MEDICAL_TERMS = {
    "cataract",
    "dental",
    "diabetes",
    "cancer",
    "cardiac",
    "kidney",
    "pregnancy",
    "maternity",
    "cosmetic",
    "joint",
    "replacement"
}

GENERIC_MEDICAL_TERMS = {
    "surgery",
    "procedure",
    "treatment",
    "hospitalization",
    "illness",
    "accident"
}


# ============================================================
# QUERY INTENT CONFIGURATION
# ============================================================

INTENT_TERMS = {

    "waiting_period": {
        "wait",
        "period",
        "preexisting",
        "disease",
        "condition"
    },

    "co_payment": {
        "copayment",
        "member",
        "share",
        "percentage"
    },

    "room_rent": {
        "accommodation",
        "limit",
        "category",
        "allowance"
    },

    "exclusions": {
        "exclusion",
        "coverage",
        "excluded"
    },

    "sum_insured": {
        "sum",
        "insurance",
        "coverage",
        "limit"
    },

    "policy_dates": {
        "start",
        "end",
        "expiry",
        "commencement",
        "date"
    }
}


INTENT_PHRASES = {

    "waiting_period": [
        "waiting period",
        "initial waiting",
        "pre existing",
        "preexisting",
        "wait period"
    ],

    "co_payment": [
        "co payment",
        "copayment",
        "co pay",
        "member share"
    ],

    "room_rent": [
        "room rent",
        "room limit",
        "room category",
        "accommodation allowance"
    ],

    "exclusions": [
        "exclusion",
        "excluded",
        "not covered"
    ],

    "sum_insured": [
        "sum insured",
        "coverage amount",
        "coverage limit"
    ],

    "policy_dates": [
        "policy start date",
        "policy end date",
        "policy expiry",
        "policy commencement"
    ]
}


# ============================================================
# BASIC ENDPOINTS
# ============================================================

@app.get("/")
def home():

    return {
        "message": (
            "AI Health Guardian Backend Running Successfully"
        )
    }


@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "application": "AI Health Guardian"
    }


# ============================================================
# PDF PROCESSING
# ============================================================

async def extract_pdf(
    file: UploadFile
) -> list[dict[str, Any]]:

    if (
        not file.filename
        or not file.filename.lower().endswith(".pdf")
    ):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    try:

        content = await file.read(
            MAX_FILE_SIZE + 1
        )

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
                    detail=(
                        "Password-protected PDFs "
                        "are not supported"
                    )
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

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail="Unable to process PDF"
        ) from error

    finally:
        await file.close()


# ============================================================
# POLICY UPLOAD
# ============================================================

@app.post("/upload-policy")
async def upload_policy(
    file: UploadFile = File(...)
):

    filename = file.filename

    pages = await extract_pdf(file)

    return {
        "filename": filename,
        "total_pages": len(pages),
        "pages": pages,
        "message": "Policy PDF processed successfully"
    }


# ============================================================
# STRUCTURED FIELD EXTRACTION
# ============================================================

def find_field(
    pages: list[dict[str, Any]],
    patterns: list[str]
) -> dict[str, Any]:

    for page in pages:

        for pattern in patterns:

            match = re.search(
                pattern,
                page["text"],
                re.IGNORECASE | re.MULTILINE
            )

            if match:

                return {
                    "value": match.group(1).strip(),
                    "page": page["page"]
                }

    return {
        "value": None,
        "page": None
    }


def find_all_fields(
    pages: list[dict[str, Any]],
    patterns: list[str]
) -> list[dict[str, Any]]:

    results = []
    seen = set()

    for page in pages:

        for pattern in patterns:

            for match in re.finditer(
                pattern,
                page["text"],
                re.IGNORECASE | re.MULTILINE
            ):

                value = match.group(1).strip()

                key = (
                    page["page"],
                    value.lower()
                )

                if value and key not in seen:

                    seen.add(key)

                    results.append({
                        "value": value,
                        "page": page["page"]
                    })

    return results


# ============================================================
# POLICY INFORMATION
# ============================================================

def extract_policy_information(
    pages: list[dict[str, Any]]
) -> dict[str, Any]:

    fields = {

        "insurance_company": [
            r"^(?:Insurance Company|Insurer Name|Insurer)\s*:\s*([^\r\n]+)"
        ],

        "policy_number": [
            r"^(?:Policy Number|Policy No\.?|Policy ID|Policy Reference)\s*:\s*([^\r\n]+)"
        ],

        "sum_insured": [
            r"^(?:Sum Insured|Coverage Amount|Annual coverage limit)\s*:\s*(?:Rs\.?|INR|₹)?[ \t]*([\d,.]+)"
        ],

        "policy_start_date": [
            r"^(?:Policy Start Date|Policy Commencement Date)\s*:\s*([^\r\n]+)",
            r"^Period of Insurance\s*:\s*(.+?)\s+to\s+.+$"
        ],

        "policy_end_date": [
            r"^(?:Policy End Date|Policy Expiry Date)\s*:\s*([^\r\n]+)",
            r"^Period of Insurance\s*:\s*.+?\s+to\s+(.+)$"
        ],

        "waiting_period": [
            r"^(?:Waiting Period|Pre-existing Disease Waiting Period)\s*:\s*([^\r\n]+)",
            r"^Initial waiting period\s*:\s*([^\r\n]+)",
            r"^Pre-existing conditions\s*:\s*([^\r\n]+)",
            r"^Specific procedures\s*:\s*([^\r\n]+)"
        ],

        "co_payment": [
            r"^(?:Co-payment|Co-pay)\s*:\s*([^\r\n]+)",
            r"^Member share\s*:\s*([^\r\n]+)"
        ],

        "room_rent_limit": [
            r"^(?:Room Rent Limit|Room Rent Capping)\s*:\s*([^\r\n]+)",
            r"^Accommodation allowance\s*:\s*([^\r\n]+)"
        ],

        "exclusions": [
            r"^(?:Exclusions|Major Exclusions)\s*:\s*([^\r\n]+)",
            r"^([^\r\n]*\b(?:is excluded|are excluded)\b[^\r\n]*)$"
        ]
    }

    return {
        name: find_field(pages, patterns)
        for name, patterns in fields.items()
    }


# ============================================================
# MULTIPLE POLICY CONDITIONS
# ============================================================

def extract_multiple_conditions(
    pages: list[dict[str, Any]]
) -> dict[str, Any]:

    waiting_patterns = [
        r"^Initial waiting period\s*:\s*([^\r\n]+)",
        r"^Pre-existing conditions\s*:\s*([^\r\n]+)",
        r"^Specific procedures\s*:\s*([^\r\n]+)"
    ]

    exclusion_patterns = [
        r"^(?:Exclusions|Major Exclusions)\s*:\s*([^\r\n]+)",
        r"^([^\r\n]*\b(?:is excluded|are excluded)\b[^\r\n]*)$"
    ]

    return {
        "waiting_periods": find_all_fields(
            pages,
            waiting_patterns
        ),

        "exclusions": find_all_fields(
            pages,
            exclusion_patterns
        )
    }


# ============================================================
# POLICY DOCUMENT IDENTIFICATION
# ============================================================

def is_potential_policy(
    pages: list[dict[str, Any]]
) -> bool:

    text = "\n".join(
        str(page.get("text", ""))
        for page in pages
    ).lower()

    keywords = [
        "health insurance",
        "sum insured",
        "policy number",
        "hospitalization",
        "co-payment",
        "waiting period",
        "insurer",
        "policy reference",
        "coverage limit"
    ]

    matches = sum(
        keyword in text
        for keyword in keywords
    )

    return matches >= 2


# ============================================================
# POLICY ANALYSIS ENDPOINT
# ============================================================

@app.post("/analyze-policy")
async def analyze_policy(
    file: UploadFile = File(...)
):

    filename = file.filename

    pages = await extract_pdf(file)

    if not is_potential_policy(pages):

        return {
            "filename": filename,
            "is_insurance_document": False,
            "message": (
                "This document could not be confidently "
                "identified as a health insurance policy."
            ),
            "policy_information": None,
            "additional_conditions": None
        }

    return {
        "filename": filename,
        "is_insurance_document": True,
        "message": (
            "Potential insurance policy detected. "
            "Please verify extracted values "
            "against the document."
        ),
        "policy_information": extract_policy_information(
            pages
        ),
        "additional_conditions": extract_multiple_conditions(
            pages
        )
    }


# ============================================================
# TOKEN NORMALIZATION
# ============================================================

def normalize_tokens(
    text: str
) -> list[str]:

    text = text.lower()

    text = re.sub(
        r"\bco[\s-]?payment\b",
        "copayment",
        text
    )

    text = re.sub(
        r"\bco[\s-]?pay\b",
        "copayment",
        text
    )

    text = re.sub(
        r"\bpre[\s-]?existing\b",
        "preexisting",
        text
    )

    words = re.findall(
        r"[a-z]+",
        text
    )

    tokens = []

    for word in words:

        if word in STOP_WORDS:
            continue

        normalized = SYNONYMS.get(
            word,
            word
        )

        if normalized not in STOP_WORDS:
            tokens.append(normalized)

    return tokens


# ============================================================
# QUERY INTENT DETECTION
# ============================================================

def detect_query_intent(
    question: str
) -> str | None:

    normalized = question.lower()

    normalized = normalized.replace(
        "-",
        " "
    )

    normalized = re.sub(
        r"\s+",
        " ",
        normalized
    )

    for intent, phrases in INTENT_PHRASES.items():

        for phrase in phrases:

            if phrase in normalized:
                return intent

    return None


# ============================================================
# DOCUMENT CHUNKING
# ============================================================

def create_chunks(
    pages: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    chunks = []

    for page in pages:

        lines = [
            line.strip()
            for line in str(
                page.get("text", "")
            ).splitlines()
            if line.strip()
        ]

        current_heading = ""

        for line in lines:

            is_heading = (
                line.lower().startswith("section ")
                or (
                    line.isupper()
                    and len(line) < 100
                )
            )

            if is_heading:

                current_heading = line
                continue

            if len(line) < 15:
                continue

            # Keep the original text for evidence.
            # Long lines are split at word boundaries.

            remaining = line

            while len(remaining) > MAX_CHUNK_LENGTH:

                split_position = remaining.rfind(
                    " ",
                    0,
                    MAX_CHUNK_LENGTH
                )

                if split_position <= 0:
                    split_position = MAX_CHUNK_LENGTH

                part = remaining[
                    :split_position
                ].strip()

                if part:

                    chunks.append({
                        "page": page["page"],
                        "text": part,
                        "context": current_heading
                    })

                remaining = remaining[
                    split_position:
                ].strip()

            if len(remaining) >= 15:

                chunks.append({
                    "page": page["page"],
                    "text": remaining,
                    "context": current_heading
                })

    return chunks


# ============================================================
# INTENT RELEVANCE
# ============================================================

def calculate_intent_relevance(
    intent: str | None,
    tokens: list[str]
) -> float:

    if intent is None:
        return 0.0

    expected_terms = INTENT_TERMS.get(
        intent,
        set()
    )

    if not expected_terms:
        return 0.0

    token_set = set(tokens)

    matching_terms = (
        token_set & expected_terms
    )

    return (
        len(matching_terms)
        / len(expected_terms)
    )


# ============================================================
# IMPROVED BM25 RETRIEVAL
# ============================================================

def retrieve_relevant_chunks(
    question: str,
    chunks: list[dict[str, Any]],
    limit: int = 5
) -> list[dict[str, Any]]:

    if limit <= 0:
        return []

    query_tokens = normalize_tokens(
        question
    )

    if not query_tokens or not chunks:
        return []

    query_terms = set(
        query_tokens
    )

    query_intent = detect_query_intent(
        question
    )

    specific_terms = (
        query_terms & SPECIFIC_MEDICAL_TERMS
    )

    # ========================================================
    # TOKENIZE DOCUMENTS
    # ========================================================

    tokenized_documents = []

    for chunk in chunks:

        searchable_text = (
            str(chunk.get("context", ""))
            + " "
            + str(chunk.get("text", ""))
        )

        tokenized_documents.append(
            normalize_tokens(searchable_text)
        )

    document_count = len(
        tokenized_documents
    )

    if document_count == 0:
        return []

    total_tokens = sum(
        len(tokens)
        for tokens in tokenized_documents
    )

    if total_tokens == 0:
        return []

    average_length = (
        total_tokens / document_count
    )

    # ========================================================
    # DOCUMENT FREQUENCY
    # ========================================================

    document_frequency = Counter()

    for tokens in tokenized_documents:

        document_frequency.update(
            set(tokens)
        )

    # ========================================================
    # SPECIFIC MEDICAL CONDITION FILTER
    # ========================================================

    if specific_terms:

        specific_match_exists = any(
            specific_terms & set(
                normalize_tokens(
                    str(chunk.get("text", ""))
                )
            )
            for chunk in chunks
        )

        # Do not return generic coverage passages
        # as evidence for an unmentioned condition.
        if not specific_match_exists:
            return []

    # ========================================================
    # SCORE DOCUMENT CHUNKS
    # ========================================================

    results = []

    for chunk, tokens in zip(
        chunks,
        tokenized_documents
    ):

        if not tokens:
            continue

        token_set = set(tokens)

        matched_terms = (
            query_terms & token_set
        )

        if not matched_terms:
            continue

        # Medical conditions must appear in the
        # actual passage, not only in its heading.
        passage_tokens = set(
            normalize_tokens(
                str(chunk.get("text", ""))
            )
        )

        if specific_terms:

            if not (
                specific_terms & passage_tokens
            ):
                continue

        # ====================================================
        # INTENT FILTERING
        # ====================================================

        intent_relevance = calculate_intent_relevance(
            query_intent,
            list(passage_tokens)
        )

        if query_intent is not None:

            expected_terms = INTENT_TERMS.get(
                query_intent,
                set()
            )

            if not (
                passage_tokens & expected_terms
            ):
                continue

        # ====================================================
        # BM25 SCORE
        # ====================================================

        token_counts = Counter(
            tokens
        )

        document_length = len(
            tokens
        )

        score = 0.0

        for term in matched_terms:

            frequency = token_counts[term]

            df = document_frequency[term]

            idf = math.log(
                1 + (
                    document_count - df + 0.5
                ) / (df + 0.5)
            )

            denominator = (
                frequency
                + BM25_K1 * (
                    1 - BM25_B
                    + BM25_B
                    * document_length
                    / average_length
                )
            )

            if denominator <= 0:
                continue

            term_score = (
                idf
                * frequency
                * (BM25_K1 + 1)
                / denominator
            )

            if term in specific_terms:
                term_score *= 4.0

            score += term_score

        if score <= 0:
            continue

        # ====================================================
        # QUERY COVERAGE BONUS
        # ====================================================

        coverage_ratio = (
            len(matched_terms)
            / len(query_terms)
        )

        score *= (
            1 + 0.5 * coverage_ratio
        )

        # ====================================================
        # INTENT BONUS
        # ====================================================

        if query_intent is not None:

            score *= (
                1 + intent_relevance
            )

        # ====================================================
        # SOURCE TEXT
        # ====================================================

        passage_text = str(
            chunk.get("text", "")
        ).strip()

        if not passage_text:
            continue

        results.append({
            "page": chunk["page"],
            "text": passage_text,
            "score": round(score, 4)
        })

    # ========================================================
    # SORT BY RELEVANCE
    # ========================================================

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    if not results:
        return []

    # ========================================================
    # RELATIVE RELEVANCE FILTER
    # ========================================================

    top_score = results[0]["score"]

    minimum_score = max(
        MIN_BM25_SCORE,
        top_score * RELATIVE_SCORE_THRESHOLD
    )

    # ========================================================
    # REMOVE DUPLICATES
    # ========================================================

    filtered_results = []

    seen = set()

    for result in results:

        if result["score"] < minimum_score:
            continue

        normalized_text = re.sub(
            r"\s+",
            " ",
            result["text"].lower()
        ).strip()

        key = (
            result["page"],
            normalized_text
        )

        if key in seen:
            continue

        seen.add(key)

        filtered_results.append(
            result
        )

        if len(filtered_results) >= limit:
            break

    return filtered_results


# ============================================================
# POLICY QUESTION ANSWERING
# ============================================================

@app.post("/ask-policy")
async def ask_policy(
    file: UploadFile = File(...),
    question: str = Form(...)
):

    question = question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    if len(question) > 500:

        raise HTTPException(
            status_code=400,
            detail=(
                "Question must not exceed 500 characters"
            )
        )

    pages = await extract_pdf(file)

    if not is_potential_policy(pages):

        return {
            "question": question,
            "answer": (
                "The uploaded document could not "
                "be identified as a health insurance policy."
            ),
            "sources": []
        }

    chunks = create_chunks(
        pages
    )

    relevant_chunks = retrieve_relevant_chunks(
        question,
        chunks,
        limit=5
    )

    if not relevant_chunks:

        return {
            "question": question,
            "answer": (
                "I could not find sufficiently relevant "
                "information in the uploaded document."
            ),
            "sources": []
        }

    return {
        "question": question,
        "answer": (
            "The following passages may be relevant. "
            "Please verify them against the original policy. "
            "This retrieval system does not determine "
            "whether treatment is covered."
        ),
        "sources": relevant_chunks
    }