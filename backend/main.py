"""
AI Health Guardian v3.9
Policy Analysis and Evidence-Based Retrieval

Features:
- PDF validation and text extraction
- Structured insurance policy extraction
- Policy identification
- Sentence-aware document chunking
- BM25 retrieval
- Query intent filtering
- Medical condition matching
- Source page references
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
    UploadFile,
)

from fastapi.middleware.cors import CORSMiddleware


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="AI Health Guardian API",
    version="1.9.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ============================================================
# CONFIGURATION
# ============================================================

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100

MAX_CHUNK_LENGTH = 1200
MIN_CHUNK_LENGTH = 15

BM25_K1 = 1.5
BM25_B = 0.75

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
    "information", "details",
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

    "limits": "limit",
    "deductions": "deduction",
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
    "replacement",
}

GENERIC_MEDICAL_TERMS = {
    "surgery",
    "procedure",
    "treatment",
    "hospitalization",
    "illness",
    "accident",
}


# ============================================================
# QUERY INTENTS
# ============================================================

INTENT_TERMS = {
    "waiting_period": {
        "wait", "period", "preexisting",
        "disease", "condition",
    },

    "co_payment": {
        "copayment", "member", "share", "percentage",
    },

    "room_rent": {
        "accommodation", "limit",
        "category", "allowance",
    },

    "exclusions": {
        "exclusion", "coverage",
    },

    "sum_insured": {
        "sum", "insurance", "coverage", "limit",
    },

    "policy_dates": {
        "start", "end", "expiry",
        "commencement", "date",
    },
}

INTENT_PHRASES = {
    "waiting_period": [
        "waiting period",
        "initial waiting",
        "pre existing",
        "preexisting",
        "wait period",
    ],

    "co_payment": [
        "co payment",
        "copayment",
        "co pay",
        "member share",
    ],

    "room_rent": [
        "room rent",
        "room limit",
        "room category",
        "accommodation allowance",
    ],

    "exclusions": [
        "exclusion",
        "excluded",
        "not covered",
    ],

    "sum_insured": [
        "sum insured",
        "coverage amount",
        "coverage limit",
    ],

    "policy_dates": [
        "policy start date",
        "policy end date",
        "policy expiry",
        "policy commencement",
    ],
}


# ============================================================
# BASIC ENDPOINTS
# ============================================================

@app.get("/")
def home():
    return {
        "message": "AI Health Guardian Backend Running Successfully"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "AI Health Guardian",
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
            detail="Only PDF files are allowed",
        )

    try:
        content = await file.read(MAX_FILE_SIZE + 1)

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="File size must not exceed 10 MB",
            )

        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file",
            )

        with pymupdf.open(
            stream=content,
            filetype="pdf",
        ) as document:

            if document.needs_pass:
                raise HTTPException(
                    status_code=400,
                    detail="Password-protected PDFs are not supported",
                )

            if document.page_count > MAX_PAGES:
                raise HTTPException(
                    status_code=400,
                    detail="PDF must not exceed 100 pages",
                )

            pages = []

            for page_number, page in enumerate(
                document,
                start=1,
            ):
                pages.append({
                    "page": page_number,
                    "text": page.get_text(sort=True),
                })

            return pages

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail="Unable to process PDF",
        ) from error

    finally:
        await file.close()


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
        "message": "Policy PDF processed successfully",
    }


# ============================================================
# STRUCTURED FIELD EXTRACTION
# ============================================================

def find_field(pages, patterns):

    for page in pages:
        for pattern in patterns:
            match = re.search(
                pattern,
                page["text"],
                re.IGNORECASE | re.MULTILINE,
            )

            if match:
                return {
                    "value": match.group(1).strip(),
                    "page": page["page"],
                }

    return {
        "value": None,
        "page": None,
    }


def find_all_fields(pages, patterns):

    results = []
    seen = set()

    for page in pages:
        for pattern in patterns:

            for match in re.finditer(
                pattern,
                page["text"],
                re.IGNORECASE | re.MULTILINE,
            ):
                value = match.group(1).strip()
                key = (page["page"], value.lower())

                if value and key not in seen:
                    seen.add(key)
                    results.append({
                        "value": value,
                        "page": page["page"],
                    })

    return results


def extract_policy_information(pages):

    fields = {
        "insurance_company": [
            r"^(?:Insurance Company|Insurer Name|Insurer)\s*:\s*([^\r\n]+)",
        ],

        "policy_number": [
            r"^(?:Policy Number|Policy No\.?|Policy ID|Policy Reference)\s*:\s*([^\r\n]+)",
        ],

        "sum_insured": [
            r"^(?:Sum Insured|Coverage Amount|Annual coverage limit)\s*:\s*(?:Rs\.?|INR|₹)?[ \t]*([\d,.]+)",
        ],

        "policy_start_date": [
            r"^(?:Policy Start Date|Policy Commencement Date)\s*:\s*([^\r\n]+)",
            r"^Period of Insurance\s*:\s*(.+?)\s+to\s+.+$",
        ],

        "policy_end_date": [
            r"^(?:Policy End Date|Policy Expiry Date)\s*:\s*([^\r\n]+)",
            r"^Period of Insurance\s*:\s*.+?\s+to\s+(.+)$",
        ],

        "waiting_period": [
            r"^(?:Waiting Period|Pre-existing Disease Waiting Period)\s*:\s*([^\r\n]+)",
            r"^Initial waiting period\s*:\s*([^\r\n]+)",
            r"^Pre-existing conditions\s*:\s*([^\r\n]+)",
            r"^Specific procedures\s*:\s*([^\r\n]+)",
        ],

        "co_payment": [
            r"^(?:Co-payment|Co-pay)\s*:\s*([^\r\n]+)",
            r"^Member share\s*:\s*([^\r\n]+)",
        ],

        "room_rent_limit": [
            r"^(?:Room Rent Limit|Room Rent Capping)\s*:\s*([^\r\n]+)",
            r"^Accommodation allowance\s*:\s*([^\r\n]+)",
        ],

        "exclusions": [
            r"^(?:Exclusions|Major Exclusions)\s*:\s*([^\r\n]+)",
            r"^([^\r\n]*\b(?:is excluded|are excluded)\b[^\r\n]*)$",
        ],
    }

    return {
        name: find_field(pages, patterns)
        for name, patterns in fields.items()
    }


def extract_multiple_conditions(pages):

    waiting_patterns = [
        r"^Initial waiting period\s*:\s*([^\r\n]+)",
        r"^Pre-existing conditions\s*:\s*([^\r\n]+)",
        r"^Specific procedures\s*:\s*([^\r\n]+)",
    ]

    exclusion_patterns = [
        r"^(?:Exclusions|Major Exclusions)\s*:\s*([^\r\n]+)",
        r"^([^\r\n]*\b(?:is excluded|are excluded)\b[^\r\n]*)$",
    ]

    return {
        "waiting_periods": find_all_fields(
            pages,
            waiting_patterns,
        ),
        "exclusions": find_all_fields(
            pages,
            exclusion_patterns,
        ),
    }


# ============================================================
# POLICY IDENTIFICATION
# ============================================================

def is_potential_policy(pages):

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
        "coverage limit",
    ]

    matches = sum(
        keyword in text
        for keyword in keywords
    )

    return matches >= 2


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
            "additional_conditions": None,
        }

    return {
        "filename": filename,
        "is_insurance_document": True,
        "message": (
            "Potential insurance policy detected. "
            "Please verify extracted values against the document."
        ),
        "policy_information": extract_policy_information(pages),
        "additional_conditions": extract_multiple_conditions(pages),
    }


# ============================================================
# TOKENIZATION
# ============================================================

def normalize_tokens(text: str) -> list[str]:
    text = text.lower()

    text = re.sub(
        r"\bco[\s-]?payment\b",
        "copayment",
        text,
    )

    text = re.sub(
        r"\bco[\s-]?pay\b",
        "copayment",
        text,
    )

    text = re.sub(
        r"\bpre[\s-]?existing\b",
        "preexisting",
        text,
    )

    words = re.findall(r"[a-z]+", text)

    tokens = []

    for word in words:

        if word in STOP_WORDS:
            continue

        normalized = SYNONYMS.get(word, word)

        if normalized not in STOP_WORDS:
            tokens.append(normalized)

    return tokens


# ============================================================
# QUERY INTENT
# ============================================================

def detect_query_intent(question: str) -> str | None:

    normalized = question.lower().replace("-", " ")
    normalized = re.sub(r"\s+", " ", normalized)

    for intent, phrases in INTENT_PHRASES.items():
        for phrase in phrases:
            if phrase in normalized:
                return intent

    return None


# ============================================================
# SENTENCE-AWARE CHUNKING
# ============================================================

def is_heading_line(line: str) -> bool:

    cleaned = line.strip()

    if not cleaned:
        return False

    if cleaned.lower().startswith("section "):
        return True

    if cleaned.isupper() and len(cleaned) < 100:
        return True

    return False


def is_field_line(line: str) -> bool:

    return bool(
        re.match(
            r"^[A-Za-z][A-Za-z0-9 /()&-]{2,65}\s*:",
            line,
        )
    )


def split_long_passage(text: str) -> list[str]:
    """
    Split oversized passages while preferring
    sentence boundaries.

    No text is invented or discarded.
    """

    text = re.sub(r"\s+", " ", text).strip()

    if not text:
        return []

    if len(text) <= MAX_CHUNK_LENGTH:
        return [text]

    sentences = re.split(
        r"(?<=[.!?])\s+(?=[A-Z0-9])",
        text,
    )

    pieces = []
    current = ""

    for sentence in sentences:

        if len(sentence) > MAX_CHUNK_LENGTH:

            if current:
                pieces.append(current)
                current = ""

            remaining = sentence

            while len(remaining) > MAX_CHUNK_LENGTH:

                split_at = remaining.rfind(
                    " ",
                    0,
                    MAX_CHUNK_LENGTH + 1,
                )

                if split_at <= 0:
                    split_at = MAX_CHUNK_LENGTH

                pieces.append(
                    remaining[:split_at].strip()
                )

                remaining = remaining[split_at:].strip()

            if remaining:
                current = remaining

            continue

        candidate = (
            f"{current} {sentence}".strip()
            if current
            else sentence
        )

        if len(candidate) > MAX_CHUNK_LENGTH:

            if current:
                pieces.append(current)

            current = sentence

        else:
            current = candidate

    if current:
        pieces.append(current)

    return [piece for piece in pieces if piece]


def create_chunks(
    pages: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Create sentence-aware policy passages.

    Continuation lines are joined when they belong
    to the same sentence.

    Field lines remain separate.

    Page references are preserved.
    """

    chunks = []

    for page in pages:

        page_number = page["page"]

        lines = [
            re.sub(r"\s+", " ", line).strip()
            for line in str(
                page.get("text", "")
            ).splitlines()
            if line.strip()
        ]

        current_heading = ""
        current_passage = ""

        def flush_passage() -> None:
            nonlocal current_passage

            if not current_passage:
                return

            for part in split_long_passage(
                current_passage
            ):
                if len(part) >= MIN_CHUNK_LENGTH:
                    chunks.append({
                        "page": page_number,
                        "text": part,
                        "context": current_heading,
                    })

            current_passage = ""

        for line in lines:

            if is_heading_line(line):
                flush_passage()
                current_heading = line
                continue

            if is_field_line(line):
                flush_passage()

                for part in split_long_passage(line):
                    if len(part) >= MIN_CHUNK_LENGTH:
                        chunks.append({
                            "page": page_number,
                            "text": part,
                            "context": current_heading,
                        })

                continue

            if not current_passage:
                current_passage = line
                continue

            # Join continuation lines when the previous
            # line does not end with sentence punctuation.
            previous_ends_sentence = bool(
                re.search(r'[.!?]["\']?$', current_passage)
            )

            if previous_ends_sentence:
                flush_passage()
                current_passage = line
            else:
                # Handle words split by a PDF line break.
                if current_passage.endswith("-"):
                    current_passage = (
                        current_passage[:-1] + line
                    )
                else:
                    current_passage += " " + line

        flush_passage()

    return chunks


# ============================================================
# INTENT RELEVANCE
# ============================================================

def calculate_intent_relevance(
    intent: str | None,
    tokens: list[str],
) -> float:

    if intent is None:
        return 0.0

    expected = INTENT_TERMS.get(intent, set())

    if not expected:
        return 0.0

    matched = set(tokens) & expected

    return len(matched) / len(expected)


# ============================================================
# BM25 RETRIEVAL
# ============================================================

def retrieve_relevant_chunks(
    question: str,
    chunks: list[dict[str, Any]],
    limit: int = 5,
) -> list[dict[str, Any]]:

    if limit <= 0 or not chunks:
        return []

    query_tokens = normalize_tokens(question)

    if not query_tokens:
        return []

    query_terms = set(query_tokens)
    query_intent = detect_query_intent(question)

    specific_terms = (
        query_terms & SPECIFIC_MEDICAL_TERMS
    )

    documents = [
        normalize_tokens(
            str(chunk.get("context", ""))
            + " "
            + str(chunk.get("text", ""))
        )
        for chunk in chunks
    ]

    document_count = len(documents)

    total_length = sum(
        len(tokens) for tokens in documents
    )

    if not document_count or not total_length:
        return []

    average_length = total_length / document_count

    document_frequency = Counter()

    for tokens in documents:
        document_frequency.update(set(tokens))

    # Require explicit mention of a specific
    # medical condition in the retrieved passage.
    if specific_terms:

        condition_exists = any(
            specific_terms & set(
                normalize_tokens(
                    str(chunk.get("text", ""))
                )
            )
            for chunk in chunks
        )

        if not condition_exists:
            return []

    results = []

    for chunk, tokens in zip(chunks, documents):

        if not tokens:
            continue

        token_set = set(tokens)
        matched_terms = query_terms & token_set

        if not matched_terms:
            continue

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

        intent_relevance = calculate_intent_relevance(
            query_intent,
            list(passage_tokens),
        )

        if query_intent is not None:

            expected_terms = INTENT_TERMS.get(
                query_intent,
                set(),
            )

            if not (
                passage_tokens & expected_terms
            ):
                continue

        token_counts = Counter(tokens)
        document_length = len(tokens)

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

        coverage_ratio = (
            len(matched_terms) / len(query_terms)
        )

        score *= 1 + 0.5 * coverage_ratio

        if query_intent is not None:
            score *= 1 + intent_relevance

        passage_text = str(
            chunk.get("text", "")
        ).strip()

        if not passage_text:
            continue

        results.append({
            "page": chunk["page"],
            "text": passage_text,
            "score": round(score, 4),
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    if not results:
        return []

    top_score = results[0]["score"]

    minimum_score = max(
        MIN_BM25_SCORE,
        top_score * RELATIVE_SCORE_THRESHOLD,
    )

    filtered = []
    seen = set()

    for result in results:

        if result["score"] < minimum_score:
            continue

        normalized_text = re.sub(
            r"\s+",
            " ",
            result["text"].lower(),
        ).strip()

        key = (
            result["page"],
            normalized_text,
        )

        if key in seen:
            continue

        seen.add(key)
        filtered.append(result)

        if len(filtered) >= limit:
            break

    return filtered


# ============================================================
# POLICY Q&A ENDPOINT
# ============================================================

@app.post("/ask-policy")
async def ask_policy(
    file: UploadFile = File(...),
    question: str = Form(...),
):

    question = question.strip()

    if not question:
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty",
        )

    if len(question) > 500:
        raise HTTPException(
            status_code=400,
            detail="Question must not exceed 500 characters",
        )

    pages = await extract_pdf(file)

    if not is_potential_policy(pages):
        return {
            "question": question,
            "answer": (
                "The uploaded document could not be identified "
                "as a health insurance policy."
            ),
            "sources": [],
        }

    chunks = create_chunks(pages)

    relevant_chunks = retrieve_relevant_chunks(
        question,
        chunks,
        limit=5,
    )

    if not relevant_chunks:
        return {
            "question": question,
            "answer": (
                "I could not find sufficiently relevant "
                "information in the uploaded document."
            ),
            "sources": [],
        }

    return {
        "question": question,
        "answer": (
            "The following passages may be relevant. "
            "Please verify them against the original policy. "
            "This retrieval system does not determine "
            "whether treatment is covered."
        ),
        "sources": relevant_chunks,
    }