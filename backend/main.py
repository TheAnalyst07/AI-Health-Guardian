import math
import re
from collections import Counter

import pymupdf
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="AI Health Guardian API",
    version="1.5.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_PAGES = 100

BM25_K1 = 1.5
BM25_B = 0.75

STOP_WORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "what", "which", "who", "how", "does", "do",
    "my", "me", "i", "in", "on", "at", "to",
    "for", "of", "and", "or", "under", "this",
    "that", "with", "about", "can", "will",
    "be", "it", "there", "any", "please",
    "tell", "explain", "show", "give"
}

SYNONYMS = {
    "copay": "copayment",
    "copayments": "copayment",
    "rooms": "accommodation",
    "room": "accommodation",
    "rent": "accommodation",
    "covered": "coverage",
    "cover": "coverage",
    "excluded": "exclusion",
    "exclude": "exclusion",
    "exclusions": "exclusion",
    "waiting": "wait",
    "periods": "period",
    "insured": "insurance",
    "surgeries": "surgery",
    "surgical": "surgery",
    "procedures": "procedure",
    "treatments": "treatment"
}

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
        "application": "AI Health Guardian"
    }


# ============================================================
# PDF PROCESSING
# ============================================================

async def extract_pdf(file: UploadFile):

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


@app.post("/upload-policy")
async def upload_policy(file: UploadFile = File(...)):

    pages = await extract_pdf(file)

    return {
        "filename": file.filename,
        "total_pages": len(pages),
        "pages": pages,
        "message": "Policy PDF processed successfully"
    }


# ============================================================
# STRUCTURED POLICY EXTRACTION
# ============================================================

def find_field(pages, patterns):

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


def find_all_fields(pages, patterns):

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
                key = (page["page"], value.lower())

                if value and key not in seen:
                    seen.add(key)
                    results.append({
                        "value": value,
                        "page": page["page"]
                    })

    return results


def extract_policy_information(pages):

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


def extract_multiple_conditions(pages):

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


def is_potential_policy(pages):

    text = "\n".join(
        page["text"] for page in pages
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


@app.post("/analyze-policy")
async def analyze_policy(file: UploadFile = File(...)):

    pages = await extract_pdf(file)

    if not is_potential_policy(pages):
        return {
            "filename": file.filename,
            "is_insurance_document": False,
            "message": (
                "This document could not be confidently "
                "identified as a health insurance policy."
            ),
            "policy_information": None,
            "additional_conditions": None
        }

    return {
        "filename": file.filename,
        "is_insurance_document": True,
        "message": (
            "Potential insurance policy detected. "
            "Please verify extracted values against the document."
        ),
        "policy_information": extract_policy_information(pages),
        "additional_conditions": extract_multiple_conditions(pages)
    }


# ============================================================
# TOKENIZATION
# ============================================================

def normalize_tokens(text):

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
# DOCUMENT CHUNKING
# ============================================================

def create_chunks(pages):

    chunks = []

    for page in pages:

        lines = [
            line.strip()
            for line in page["text"].splitlines()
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

            chunks.append({
                "page": page["page"],
                "text": line,
                "context": current_heading
            })

    return chunks


# ============================================================
# IMPROVED BM25 RETRIEVAL
# ============================================================

def retrieve_relevant_chunks(
    question,
    chunks,
    limit=5
):

    query_tokens = normalize_tokens(question)

    if not query_tokens or not chunks:
        return []

    query_terms = set(query_tokens)

    specific_terms = (
        query_terms & SPECIFIC_MEDICAL_TERMS
    )

    tokenized_documents = [
        normalize_tokens(chunk["text"])
        for chunk in chunks
    ]

    document_count = len(tokenized_documents)

    average_length = (
        sum(len(tokens) for tokens in tokenized_documents)
        / document_count
    )

    if average_length == 0:
        return []

    document_frequency = Counter()

    for tokens in tokenized_documents:
        document_frequency.update(set(tokens))

    # Identify whether the document contains a passage
    # mentioning the specific condition in the question.
    specific_match_exists = any(
        specific_terms & set(tokens)
        for tokens in tokenized_documents
    )

    results = []

    for chunk, tokens in zip(
        chunks,
        tokenized_documents
    ):

        if not tokens:
            continue

        token_counts = Counter(tokens)
        matched_terms = query_terms & set(tokens)

        if not matched_terms:
            continue

        matched_specific_terms = (
            matched_terms & specific_terms
        )

        # For condition-specific questions, prefer passages
        # explicitly mentioning the condition.
        if specific_terms and specific_match_exists:
            if not matched_specific_terms:
                continue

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

            term_score = (
                idf
                * frequency
                * (BM25_K1 + 1)
                / denominator
            )

            if term in specific_terms:
                term_score *= 4.0

            score += term_score

        coverage_ratio = (
            len(matched_terms) / len(query_terms)
        )

        score *= (
            1 + 0.5 * coverage_ratio
        )

        results.append({
            "page": chunk["page"],
            "text": chunk["text"],
            "score": round(score, 4)
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    if not results:
        return []

    top_score = results[0]["score"]

    minimum_score = max(
        0.1,
        top_score * 0.15
    )

    filtered_results = [
        result
        for result in results
        if result["score"] >= minimum_score
    ]

    return filtered_results[:limit]


# ============================================================
# POLICY Q&A API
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
            detail="Question must not exceed 500 characters"
        )

    pages = await extract_pdf(file)

    if not is_potential_policy(pages):
        return {
            "question": question,
            "answer": (
                "The uploaded document could not be identified "
                "as a health insurance policy."
            ),
            "sources": []
        }

    chunks = create_chunks(pages)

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