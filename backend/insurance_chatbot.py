"""
AI Health Guardian v3.9
Context-Aware Hybrid Insurance Chatbot

Features:
- Platform knowledge
- Insurance terminology
- Consumer guidance
- Spelling correction
- Fuzzy topic matching
- Context-aware responses
- Simple explanations
- Short answers
- Additional explanations
- Examples
- Document-specific follow-up questions
- Focused BM25 document retrieval
- Source page references

No external LLM required.
"""

import re
from difflib import SequenceMatcher
from typing import Any, Literal

from pydantic import BaseModel, Field

from main import (
    create_chunks,
    retrieve_relevant_chunks,
)


# ============================================================
# CONFIGURATION
# ============================================================

MAX_QUESTION_LENGTH = 500
MAX_HISTORY_MESSAGES = 10
MAX_SOURCES = 5
MAX_SOURCE_TEXT_LENGTH = 1200

MIN_RELEVANCE_SCORE = 0.1
FUZZY_THRESHOLD = 0.82


# ============================================================
# DATA MODELS
# ============================================================

class ChatHistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(
        min_length=1,
        max_length=4000,
    )


class ChatSource(BaseModel):
    page: int
    text: str
    score: float


class ChatResponse(BaseModel):
    question: str
    answer: str

    response_type: Literal[
        "general",
        "document",
        "guidance",
        "fallback",
    ]

    sources: list[ChatSource] = Field(
        default_factory=list
    )

    topic: str | None = None
    document_used: bool = False

    disclaimer: str = (
        "AI Health Guardian provides informational assistance. "
        "Verify policy conditions and claim decisions with "
        "the insurer and original documents."
    )


# ============================================================
# SPELLING CORRECTIONS
# ============================================================

SPELLING_CORRECTIONS = {
    "paymant": "payment",
    "paymnt": "payment",
    "copaymant": "copayment",
    "copaymnt": "copayment",
    "copaymet": "copayment",

    "deductable": "deductible",
    "deductibel": "deductible",
    "deductble": "deductible",

    "waitng": "waiting",
    "wating": "waiting",
    "perod": "period",
    "peroid": "period",

    "insurence": "insurance",
    "insuranc": "insurance",

    "cliam": "claim",
    "calim": "claim",
    "clm": "claim",

    "rejectd": "rejected",
    "rejeted": "rejected",

    "reimbursment": "reimbursement",
    "reimbursmnt": "reimbursement",

    "cashles": "cashless",
    "cashlss": "cashless",

    "exclussion": "exclusion",

    "hospitl": "hospital",
    "hospial": "hospital",

    "polcy": "policy",
    "polciy": "policy",

    "coverge": "coverage",

    "apeal": "appeal",

    "platfrom": "platform",
    "platfrm": "platform",

    "webiste": "website",
    "aplication": "application",

    "feautures": "features",

    "wrok": "work",
    "wrks": "works",

    "hw": "how",
    "wat": "what",
    "wht": "what",

    "easly": "easily",
    "simplfy": "simplify",
    "explan": "explain",
    "explane": "explain",
    "summarise": "summarize",
    "exmple": "example",
}


# ============================================================
# TEXT NORMALIZATION
# ============================================================

def normalize_question(question: str) -> str:
    text = question.lower().strip()
    text = text.replace("-", " ")

    text = re.sub(
        r"[^a-z0-9\s]",
        " ",
        text,
    )

    text = re.sub(
        r"\s+",
        " ",
        text,
    )

    return text.strip()


def correct_spelling(question: str) -> str:
    normalized = normalize_question(question)

    words = normalized.split()

    corrected = [
        SPELLING_CORRECTIONS.get(word, word)
        for word in words
    ]

    return " ".join(corrected)


# ============================================================
# PLATFORM KNOWLEDGE
# ============================================================

PLATFORM_KNOWLEDGE = {
    "platform_overview": {
        "keywords": [
            "how this platform work",
            "how does this platform work",
            "how platform works",
            "how does it work",
            "how this website work",
            "what is ai health guardian",
            "what can this platform do",
            "how to use this platform",
            "how to use ai health guardian",
            "what are the features",
            "available features",
            "show all tools",
            "what can you do",
            "help me get started",
        ],

        "answer": (
            "Welcome to AI Health Guardian!\n\n"
            "This platform helps you understand health insurance "
            "documents and review claim-related information.\n\n"

            "AVAILABLE TOOLS\n\n"

            "1. Insurance Policy Analyzer\n"
            "Understand policy conditions, waiting periods, "
            "and exclusions.\n\n"

            "2. Hospital Bill Analyzer\n"
            "Review hospital charges and possible billing issues.\n\n"

            "3. Insurance Claim Analyzer\n"
            "Understand claim decisions and deductions.\n\n"

            "4. Combined Claim Review\n"
            "Review your policy, hospital bill, and claim letter "
            "together.\n\n"

            "5. Claim Readiness Checker\n"
            "Check your claim document preparation.\n\n"

            "6. Claim Appeal Assistant\n"
            "Prepare a reconsideration letter.\n\n"

            "7. Insurance Policy Comparison\n"
            "Compare two insurance policies.\n\n"

            "GETTING STARTED\n\n"

            "1. Choose a tool from the dashboard.\n"
            "2. Upload the required document.\n"
            "3. Run the analysis.\n"
            "4. Review the results.\n"
            "5. Download available reports.\n\n"

            "You can also upload a policy PDF in this chatbot "
            "and ask questions about its contents.\n\n"

            "The platform provides informational assistance "
            "and does not guarantee claim approval."
        ),

        "simple": (
            "AI Health Guardian helps you understand "
            "health insurance.\n\n"

            "You can:\n"
            "1. Understand insurance policies.\n"
            "2. Check hospital bills and claims.\n"
            "3. Compare two policies.\n"
            "4. Prepare claim documents and appeal letters.\n\n"

            "Just choose a tool, upload your document, "
            "and review the results."
        ),

        "short": (
            "AI Health Guardian helps you understand "
            "insurance policies, hospital bills, and claims.\n\n"

            "Choose a tool, upload your document, "
            "and review the results."
        ),

        "more": (
            "AI Health Guardian has seven tools for different "
            "insurance-related tasks.\n\n"

            "Use Policy Analyzer for policy conditions, "
            "Hospital Bill Analyzer for expenses, and "
            "Claim Analyzer for settlement decisions.\n\n"

            "Combined Review checks information across "
            "three documents. Readiness Checker helps "
            "organize documents, Appeal Assistant prepares "
            "reconsideration letters, and Policy Comparison "
            "compares two policies.\n\n"

            "Each tool provides findings that should be "
            "verified against original documents."
        ),

        "example": (
            "Example:\n\n"

            "Suppose your insurer deducted INR 20,000 "
            "from a hospital claim.\n\n"

            "You can upload the claim letter to the "
            "Claim Analyzer to review the deduction reasons.\n\n"

            "You can then use Combined Claim Review "
            "to compare your policy, bill, and claim letter."
        ),
    },
}


# ============================================================
# INSURANCE KNOWLEDGE
# ============================================================

INSURANCE_KNOWLEDGE = {
    "co_payment": {
        "keywords": [
            "co payment",
            "copayment",
            "copay",
            "co pay",
        ],

        "answer": (
            "Co-payment is the portion of an admissible "
            "insurance claim that the policyholder must pay.\n\n"

            "Example:\n"
            "If the admissible claim amount is INR 100,000 "
            "and the applicable co-payment is 20%, "
            "your share is INR 20,000.\n\n"

            "The actual percentage depends on your policy."
        ),

        "simple": (
            "Co-payment means you pay part of an eligible "
            "medical bill, and the insurer pays the remaining "
            "eligible amount according to your policy."
        ),

        "short": (
            "Co-payment is the percentage of an eligible "
            "claim that you must pay yourself."
        ),

        "more": (
            "A co-payment is usually expressed as a percentage.\n\n"

            "For example, with a 20% co-payment, "
            "you pay 20% of the admissible amount.\n\n"

            "Other policy conditions, exclusions, "
            "and limits may also apply."
        ),

        "example": (
            "Example:\n\n"

            "Admissible claim: INR 50,000\n"
            "Co-payment: 10%\n\n"

            "You pay: INR 5,000\n"
            "Insurer's share before other applicable "
            "conditions: INR 45,000."
        ),
    },

    "deductible": {
        "keywords": [
            "deductible",
            "deductibles",
        ],

        "answer": (
            "A deductible is an amount you must bear "
            "before the insurer pays eligible expenses, "
            "subject to policy conditions.\n\n"

            "Deductibles and co-payments are different."
        ),

        "simple": (
            "A deductible is the amount you pay first "
            "before insurance starts paying eligible costs."
        ),

        "short": (
            "A deductible is the amount you must pay "
            "before eligible insurance payments begin."
        ),

        "more": (
            "A deductible is usually a fixed amount.\n\n"

            "Depending on the policy, it may apply "
            "per claim, per year, or under other conditions."
        ),

        "example": (
            "Example:\n\n"

            "Eligible bill: INR 50,000\n"
            "Deductible: INR 10,000\n\n"

            "The remaining INR 40,000 may be considered "
            "for payment, subject to other policy terms."
        ),
    },

    "waiting_period": {
        "keywords": [
            "waiting period",
            "waiting periods",
            "initial waiting",
            "pre existing waiting",
            "pre existing disease waiting",
        ],

        "answer": (
            "A waiting period is a specified period "
            "during which certain insurance benefits "
            "may not be available.\n\n"

            "Policies may have initial waiting periods, "
            "pre-existing disease waiting periods, "
            "and treatment-specific waiting periods."
        ),

        "simple": (
            "A waiting period means you may need to wait "
            "for a specified time before certain treatments "
            "become eligible under your policy."
        ),

        "short": (
            "A waiting period is the time you must wait "
            "before certain policy benefits become available."
        ),

        "more": (
            "Different waiting periods can apply "
            "to different medical conditions.\n\n"

            "Some policies also provide exceptions.\n\n"

            "Always check the exact policy wording."
        ),

        "example": (
            "Example:\n\n"

            "If a policy has a 24-month waiting period "
            "for a particular treatment, that benefit "
            "may not be available during those 24 months, "
            "subject to policy exceptions."
        ),
    },

    "exclusions": {
        "keywords": [
            "exclusion",
            "exclusions",
            "excluded treatment",
            "not covered",
        ],

        "answer": (
            "An exclusion is a treatment, expense, "
            "or circumstance that the policy does not "
            "cover under its terms.\n\n"

            "Some exclusions may contain exceptions."
        ),

        "simple": (
            "An exclusion means something your insurance "
            "policy does not cover."
        ),

        "short": (
            "Exclusions are expenses or conditions "
            "not covered by a policy."
        ),

        "more": (
            "Exclusions may apply to specific treatments, "
            "expenses, or circumstances.\n\n"

            "Always check exceptions and surrounding "
            "policy clauses before drawing conclusions."
        ),

        "example": (
            "Example:\n\n"

            "A policy might exclude certain cosmetic "
            "procedures but allow specified exceptions.\n\n"

            "The exact wording determines what applies."
        ),
    },

    "cashless": {
        "keywords": [
            "cashless",
            "cashless claim",
            "cashless hospitalization",
        ],

        "answer": (
            "In a cashless claim, eligible hospital expenses "
            "may be settled directly between the insurer "
            "and hospital, subject to authorization "
            "and policy conditions."
        ),

        "simple": (
            "Cashless insurance means the insurer may pay "
            "eligible hospital expenses directly to the hospital."
        ),

        "short": (
            "Cashless claims allow eligible expenses "
            "to be settled directly with the hospital."
        ),

        "more": (
            "Cashless claims commonly involve a network "
            "hospital and authorization from the insurer.\n\n"

            "You may still need to pay non-covered expenses."
        ),

        "example": (
            "Example:\n\n"

            "You receive treatment at an eligible network "
            "hospital. After authorization, the insurer "
            "may settle approved expenses directly "
            "with the hospital."
        ),
    },

    "reimbursement": {
        "keywords": [
            "reimbursement",
            "reimbursement claim",
            "claim reimbursement",
        ],

        "answer": (
            "In a reimbursement claim, you generally "
            "pay the hospital first and then submit "
            "eligible expenses and supporting documents "
            "to the insurer."
        ),

        "simple": (
            "Reimbursement means you pay the hospital "
            "first and then request eligible money back "
            "from your insurer."
        ),

        "short": (
            "Reimbursement means paying first "
            "and claiming eligible expenses later."
        ),

        "more": (
            "Reimbursement claims commonly require "
            "hospital bills, payment receipts, "
            "discharge summaries, and other documents.\n\n"

            "Requirements depend on your insurer."
        ),

        "example": (
            "Example:\n\n"

            "You pay a hospital bill and submit "
            "the required documents to your insurer.\n\n"

            "The insurer reviews the claim and determines "
            "the eligible reimbursement."
        ),
    },

    "room_rent": {
        "keywords": [
            "room rent",
            "room limit",
            "room category",
            "accommodation limit",
        ],

        "answer": (
            "A room-rent limit restricts the hospital "
            "room expense or room category permitted "
            "under an insurance policy."
        ),

        "simple": (
            "A room-rent limit tells you what hospital "
            "room cost or category your policy allows."
        ),

        "short": (
            "Room-rent limits restrict eligible "
            "hospital room expenses or categories."
        ),

        "more": (
            "Some policies use daily monetary limits, "
            "while others specify room categories.\n\n"

            "Selecting a higher room category may affect "
            "claim calculations depending on policy terms."
        ),

        "example": (
            "Example:\n\n"

            "If a policy permits a room costing up to "
            "INR 5,000 per day, choosing a more expensive "
            "room may affect eligible reimbursement."
        ),
    },

    "sum_insured": {
        "keywords": [
            "sum insured",
            "coverage amount",
            "insurance limit",
        ],

        "answer": (
            "Sum insured is the insurance coverage amount "
            "available under a policy, subject to "
            "its limits and conditions."
        ),

        "simple": (
            "Sum insured is the amount of insurance "
            "coverage available under your policy."
        ),

        "short": (
            "Sum insured is your policy's coverage amount."
        ),

        "more": (
            "Available coverage can depend on previous "
            "claims, sub-limits, restoration benefits, "
            "and other policy conditions."
        ),

        "example": (
            "Example:\n\n"

            "A policy with INR 5 lakh sum insured "
            "may provide coverage up to that amount, "
            "subject to its terms and available balance."
        ),
    },
}


# ============================================================
# CONSUMER GUIDANCE
# ============================================================

CONSUMER_GUIDANCE = {
    "claim_rejection": {
        "keywords": [
            "claim rejected",
            "claim was rejected",
            "claim denied",
            "claim declined",
            "rejected claim",
            "claim reject",
            "cashless rejected",
        ],

        "answer": (
            "If your claim was rejected:\n\n"

            "1. Obtain the written rejection reason.\n"
            "2. Review the relevant policy conditions.\n"
            "3. Check for missing documents.\n"
            "4. Request clarification from the insurer.\n"
            "5. Consider reconsideration if appropriate.\n\n"

            "You can use Claim Analyzer and "
            "Claim Appeal Assistant."
        ),

        "simple": (
            "If your claim was rejected, ask the insurer "
            "why it happened.\n\n"

            "Check your policy and documents. "
            "If something seems incorrect, request a review."
        ),

        "short": (
            "Check the rejection reason, review your policy, "
            "and request clarification or reconsideration."
        ),

        "more": (
            "Compare the rejection reason with your "
            "policy conditions.\n\n"

            "Check whether the insurer requested "
            "additional documents.\n\n"

            "You can prepare a structured appeal "
            "using Claim Appeal Assistant."
        ),

        "example": (
            "Example:\n\n"

            "If a claim was rejected because a document "
            "was missing, ask the insurer which document "
            "is required and whether it can be submitted "
            "for reconsideration."
        ),
    },

    "claim_deduction": {
        "keywords": [
            "claim deduction",
            "claim deductions",
            "insurer deducted",
            "insurance deducted",
            "deducted from my claim",
            "partially approved",
        ],

        "answer": (
            "If your insurer deducted money:\n\n"

            "1. Check the settlement letter.\n"
            "2. Identify each deduction reason.\n"
            "3. Request an itemized calculation.\n"
            "4. Compare the deduction with your policy.\n"
            "5. Request clarification where needed."
        ),

        "simple": (
            "If the insurer paid less than you claimed, "
            "check why the money was deducted.\n\n"

            "Ask for a clear explanation and compare "
            "it with your policy."
        ),

        "short": (
            "Check deduction reasons and ask "
            "your insurer for clarification."
        ),

        "more": (
            "Use the Claim Analyzer to review deductions "
            "and Combined Claim Review to compare "
            "your policy, hospital bill, and claim letter."
        ),

        "example": (
            "Example:\n\n"

            "If you claimed INR 80,000 but received "
            "INR 60,000, request a breakdown explaining "
            "the INR 20,000 difference."
        ),
    },

    "claim_appeal": {
        "keywords": [
            "appeal",
            "reconsideration",
            "challenge claim",
            "dispute claim",
        ],

        "answer": (
            "To prepare a claim appeal:\n\n"

            "1. Record claim details.\n"
            "2. Identify the disputed decision.\n"
            "3. Explain your concerns.\n"
            "4. Attach supporting documents.\n"
            "5. Request reconsideration.\n\n"

            "Use Claim Appeal Assistant to prepare a draft."
        ),

        "simple": (
            "An appeal means asking your insurer "
            "to review its decision again.\n\n"

            "Explain the problem and provide supporting documents."
        ),

        "short": (
            "An appeal asks your insurer "
            "to reconsider a claim decision."
        ),

        "more": (
            "Include the claim number, decision details, "
            "relevant policy clauses, and supporting evidence."
        ),

        "example": (
            "Example:\n\n"

            "If you believe a deduction needs review, "
            "write to the insurer explaining the disputed "
            "amount and include supporting documents."
        ),
    },

    "hospital_bill": {
        "keywords": [
            "hospital bill",
            "hospital charges",
            "duplicate charges",
            "billing error",
        ],

        "answer": (
            "To review a hospital bill:\n\n"

            "1. Check individual charges.\n"
            "2. Verify quantities and rates.\n"
            "3. Look for repeated entries.\n"
            "4. Compare totals.\n"
            "5. Ask the hospital about discrepancies."
        ),

        "simple": (
            "Check your hospital bill to see whether "
            "charges and totals look consistent.\n\n"

            "Ask the hospital about anything unclear."
        ),

        "short": (
            "Review charges, duplicates, and totals "
            "before accepting the bill."
        ),

        "more": (
            "Hospital Bill Analyzer can identify possible "
            "duplicate charges, arithmetic mismatches, "
            "and missing information.\n\n"

            "These warnings require verification."
        ),

        "example": (
            "Example:\n\n"

            "If the same service appears twice, "
            "ask whether two separate services "
            "were actually provided."
        ),
    },

    "claim_documents": {
        "keywords": [
            "documents required",
            "required documents",
            "missing documents",
            "claim checklist",
            "claim readiness",
        ],

        "answer": (
            "Common claim documents include:\n\n"

            "1. Claim form\n"
            "2. Policy details\n"
            "3. Hospital bill\n"
            "4. Payment receipts\n"
            "5. Discharge summary\n"
            "6. Medical reports\n\n"

            "Use Claim Readiness Checker for preparation."
        ),

        "simple": (
            "You usually need hospital bills, "
            "medical records, and claim details.\n\n"

            "Your insurer may ask for more documents."
        ),

        "short": (
            "Prepare your claim form, hospital bills, "
            "receipts, and medical records."
        ),

        "more": (
            "Document requirements depend on the claim type "
            "and insurer.\n\n"

            "Check whether each required document "
            "is available and complete."
        ),

        "example": (
            "Example:\n\n"

            "For a reimbursement claim, you may need "
            "the itemized bill, payment receipt, "
            "discharge summary, and claim form."
        ),
    },
}


# ============================================================
# ALL KNOWLEDGE BASES
# ============================================================

KNOWLEDGE_BASES = (
    (PLATFORM_KNOWLEDGE, "guidance"),
    (CONSUMER_GUIDANCE, "guidance"),
    (INSURANCE_KNOWLEDGE, "general"),
)


# ============================================================
# TOPIC MATCHING
# ============================================================

def find_matching_topic(
    question: str,
    knowledge: dict[str, dict[str, Any]],
) -> str | None:

    normalized = correct_spelling(question)

    if not normalized:
        return None

    for topic, information in knowledge.items():
        for keyword in information["keywords"]:
            keyword_text = correct_spelling(keyword)

            pattern = (
                r"(?<!\w)"
                + re.escape(keyword_text)
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):
                return topic

    words = normalized.split()

    best_topic = None
    best_score = 0.0

    for topic, information in knowledge.items():
        for keyword in information["keywords"]:
            keyword_words = correct_spelling(
                keyword
            ).split()

            size = len(keyword_words)

            if not size or len(words) < size:
                continue

            keyword_text = " ".join(keyword_words)

            for index in range(
                len(words) - size + 1
            ):
                candidate = " ".join(
                    words[index:index + size]
                )

                score = SequenceMatcher(
                    None,
                    candidate,
                    keyword_text,
                ).ratio()

                if score > best_score:
                    best_score = score
                    best_topic = topic

    if best_score >= FUZZY_THRESHOLD:
        return best_topic

    return None


def identify_topic(
    question: str,
) -> tuple[str, str] | None:

    for knowledge, response_type in KNOWLEDGE_BASES:
        topic = find_matching_topic(
            question,
            knowledge,
        )

        if topic:
            return topic, response_type

    return None


def get_topic_information(
    topic: str,
) -> dict[str, Any] | None:

    for knowledge, _ in KNOWLEDGE_BASES:
        if topic in knowledge:
            return knowledge[topic]

    return None


# ============================================================
# CONTEXT INSTRUCTION DETECTION
# ============================================================

SIMPLE_PATTERNS = [
    "say easily",
    "say simply",
    "explain simply",
    "explain in simple words",
    "simple words",
    "make it simple",
    "simplify",
    "easy language",
    "explain easily",
    "explain like a beginner",
    "explain that simply",
    "explain it simply",
    "make that simple",
]

SHORT_PATTERNS = [
    "make it short",
    "say shortly",
    "short answer",
    "in short",
    "summarize",
    "briefly",
    "in two lines",
    "keep it short",
]

MORE_PATTERNS = [
    "explain more",
    "tell me more",
    "more details",
    "explain further",
    "elaborate",
    "give more information",
]

EXAMPLE_PATTERNS = [
    "give an example",
    "show an example",
    "example please",
    "for example",
    "can you give example",
]


def detect_context_instruction(
    question: str,
) -> str | None:

    normalized = correct_spelling(question)

    groups = [
        ("simple", SIMPLE_PATTERNS),
        ("short", SHORT_PATTERNS),
        ("more", MORE_PATTERNS),
        ("example", EXAMPLE_PATTERNS),
    ]

    for instruction, patterns in groups:
        for phrase in patterns:
            phrase = correct_spelling(phrase)

            pattern = (
                r"(?<!\w)"
                + re.escape(phrase)
                + r"(?!\w)"
            )

            if re.search(pattern, normalized):
                return instruction

    return None


# ============================================================
# DOCUMENT QUESTION DETECTION
# ============================================================

DOCUMENT_TERMS = [
    "my policy",
    "this policy",
    "uploaded policy",
    "the document",
    "this document",
    "according to my policy",
    "according to the policy",
    "my coverage",
    "my waiting period",
    "my room rent",
    "my exclusion",
    "my sum insured",
    "in my policy",
    "in the policy",
]


FOLLOW_UP_PATTERNS = [
    r"^what about\b",
    r"^and what about\b",
    r"^how about\b",
    r"^does it\b",
    r"^is it\b",
    r"^what is its\b",
]


DOCUMENT_FOCUS = {
    "preexisting": (
        "pre existing",
        "preexisting",
        "pre existing conditions",
        "pre existing diseases",
        "pre existing disease",
        "pre existing condition",
    ),

    "waiting": (
        "waiting period",
        "initial waiting",
    ),

    "copayment": (
        "co payment",
        "copayment",
        "copay",
    ),

    "room": (
        "room rent",
        "room limit",
        "room category",
    ),

    "exclusion": (
        "exclusion",
        "excluded",
        "not covered",
    ),

    "cataract": (
        "cataract",
    ),

    "dental": (
        "dental",
    ),
}


def is_document_question(
    question: str,
) -> bool:

    normalized = correct_spelling(question)

    return any(
        re.search(
            r"(?<!\w)"
            + re.escape(normalize_question(term))
            + r"(?!\w)",
            normalized,
        )
        for term in DOCUMENT_TERMS
    )


def is_follow_up(
    question: str,
) -> bool:

    normalized = correct_spelling(question)

    return any(
        re.search(pattern, normalized)
        for pattern in FOLLOW_UP_PATTERNS
    )


def focus_terms(
    question: str,
) -> set[str]:
    text = correct_spelling(question)

    result = set()

    for key, phrases in DOCUMENT_FOCUS.items():
        for phrase in phrases:
            pattern = (
                r"(?<!\w)"
                + re.escape(phrase)
                + r"(?!\w)"
            )

            if re.search(pattern, text):
                result.add(key)
                break

    return result


# ============================================================
# CONVERSATION HISTORY
# ============================================================

def is_context_only_message(
    question: str,
) -> bool:

    return detect_context_instruction(question) is not None


def previous_user_question(
    history: list[ChatHistoryMessage],
) -> str | None:

    for message in reversed(history):
        if message.role != "user":
            continue

        if is_context_only_message(message.content):
            continue

        return message.content

    return None


def get_previous_topic(
    history: list[ChatHistoryMessage],
) -> str | None:

    for message in reversed(history):
        if message.role != "user":
            continue

        if is_context_only_message(message.content):
            continue

        identified = identify_topic(message.content)

        if identified:
            return identified[0]

    return None


def prior_document_question(
    history: list[ChatHistoryMessage],
) -> str | None:

    for message in reversed(history):
        if message.role != "user":
            continue

        if is_context_only_message(message.content):
            continue

        if is_document_question(message.content):
            return message.content

        if is_follow_up(message.content):
            return message.content

    return None


# ============================================================
# FOLLOW-UP RESOLUTION
# ============================================================

def resolve_follow_up(
    question: str,
    history: list[ChatHistoryMessage],
) -> str:

    if not is_follow_up(question):
        return question

    previous = prior_document_question(history)

    if not previous:
        return question

    current_focus = focus_terms(question)

    if "preexisting" in current_focus:
        return "preexisting conditions waiting period"

    if current_focus:
        return question

    previous_focus = focus_terms(previous)

    if previous_focus:
        return previous

    return question


# ============================================================
# BM25 DOCUMENT RETRIEVAL
# ============================================================

def retrieve_document_sources(
    question: str,
    pages: list[dict[str, Any]],
) -> list[ChatSource]:
    if not pages:
        return []

    chunks = create_chunks(pages)

    if not chunks:
        return []

    results = retrieve_relevant_chunks(
        question,
        chunks,
        limit=MAX_SOURCES,
    )

    sources: list[ChatSource] = []
    seen: set[tuple[int, str]] = set()

    preexisting_query = (
        "preexisting" in correct_spelling(question)
        or "pre existing" in correct_spelling(question)
    )

    for result in results:
        score = float(result.get("score", 0))
        text = str(result.get("text", "")).strip()
        page = result.get("page")

        if score < MIN_RELEVANCE_SCORE:
            continue

        if not text or not isinstance(page, int):
            continue

        if preexisting_query:
            normalized_text = correct_spelling(text)

            if (
                "preexisting" not in normalized_text
                and "pre existing" not in normalized_text
            ):
                continue

        key = (
            page,
            re.sub(r"\s+", " ", text.lower()),
        )

        if key in seen:
            continue

        seen.add(key)

        sources.append(
            ChatSource(
                page=page,
                text=text[:MAX_SOURCE_TEXT_LENGTH],
                score=score,
            )
        )

    return sources


# ============================================================
# DOCUMENT ANSWER
# ============================================================

def generate_document_answer(
    sources: list[ChatSource],
) -> str:

    if not sources:
        return (
            "I could not find sufficiently relevant "
            "information in the uploaded policy.\n\n"
            "Try asking a more specific question "
            "or check the original document."
        )

    count = len(sources)

    pages = sorted({
        source.page
        for source in sources
    })

    page_labels = ", ".join(
        str(page)
        for page in pages
    )

    passage_word = (
        "passage" if count == 1 else "passages"
    )

    page_word = (
        "page" if len(pages) == 1 else "pages"
    )

    return (
        f"I found {count} potentially relevant "
        f"policy {passage_word} on "
        f"{page_word} {page_labels}.\n\n"
        "Review the retrieved policy sources below "
        "for exact wording and page references."
    )


# ============================================================
# DOCUMENT RESPONSE
# ============================================================


def document_response(
    question: str,
    search_question: str,
    pages: list[dict[str, Any]],
    instruction: str | None = None,
) -> ChatResponse:

    if not pages:
        return ChatResponse(
            question=question,
            answer="Please upload your insurance policy PDF.",
            response_type="document",
            topic="policy_document",
            document_used=False,
        )

    sources = retrieve_document_sources(
        search_question,
        pages,
    )

    if not sources:
        return ChatResponse(
            question=question,
            answer=generate_document_answer([]),
            response_type="document",
            sources=[],
            topic="policy_document",
            document_used=True,
        )

    answer = generate_document_answer(sources)

    # Evidence-aware explanations use actual retrieved text.
    if instruction in {"simple", "short", "more", "example"}:

        primary = sources[0]
        evidence = re.sub(
            r"\s+",
            " ",
            primary.text,
        ).strip()

        normalized = correct_spelling(evidence)

        # Extract a duration only if present in the evidence.
        duration_match = re.search(
            r"\b(\d+(?:\.\d+)?)\s*[- ]?\s*"
            r"(days?|months?|years?)\b",
            evidence,
            re.IGNORECASE,
        )

        duration = (
            duration_match.group(0)
            if duration_match
            else None
        )

        is_preexisting = (
            "pre existing" in normalized
            or "preexisting" in normalized
        )

        is_waiting = (
            "waiting period" in normalized
        )

        is_copayment = (
            "copayment" in normalized
            or "co payment" in normalized
        )

        is_fictional = any(
            word in normalized
            for word in (
                "fictional",
                "invented",
                "illustrative",
                "testing",
                "demonstration",
            )
        )

        qualifier = (
            "fictional "
            if is_fictional
            else ""
        )

        if is_preexisting and duration:
            summary = (
                "The uploaded policy mentions a "
                f"{qualifier}{duration} waiting period "
                "for pre-existing conditions."
            )

        elif is_waiting and duration:
            summary = (
                "The uploaded policy mentions a "
                f"{qualifier}{duration} waiting period."
            )

        elif is_copayment:
            percentage = re.search(
                r"\b\d+(?:\.\d+)?\s*%",
                evidence,
            )

            if percentage:
                summary = (
                    "The uploaded policy mentions "
                    f"a co-payment of {percentage.group(0)}."
                )
            else:
                summary = (
                    "The uploaded policy contains "
                    "co-payment information."
                )

        else:
            # No unsupported interpretation.
            summary = (
                "The uploaded policy states: "
                + evidence[:350]
            )

        source_reference = (
            f"Source: Page {primary.page}."
        )

        if instruction == "simple":

            answer = (
                summary
                + "\n\n"
                + "This is information found in your "
                "document, not confirmation of coverage."
                + "\n\n"
                + source_reference
            )

        elif instruction == "short":

            answer = (
                summary
                + " "
                + source_reference
            )

        elif instruction == "more":

            answer = (
                summary
                + "\n\n"
                + "Relevant wording: "
                + evidence
                + "\n\n"
                + source_reference
                + "\n\n"
                + "Check the original policy for "
                "conditions and exceptions."
            )

        elif instruction == "example":

            answer = (
                "For illustration, a waiting period "
                "can affect when certain benefits "
                "become available. This does not "
                "establish your eligibility."
                + "\n\n"
                + summary
                + "\n\n"
                + source_reference
            )

    return ChatResponse(
        question=question,
        answer=answer,
        response_type="document",
        sources=sources,
        topic="policy_document",
        document_used=True,
    )



# ============================================================
# CONTEXT-AWARE RESPONSE
# ============================================================

def generate_context_response(
    question: str,
    history: list[ChatHistoryMessage],
    pages: list[dict[str, Any]] | None = None,
) -> ChatResponse | None:

    instruction = detect_context_instruction(question)

    if not instruction:
        return None

    previous = previous_user_question(history)

    if (
        pages
        and previous
        and (
            is_document_question(previous)
            or is_follow_up(previous)
        )
    ):
        search_question = resolve_follow_up(
            correct_spelling(previous),
            history[:-1],
        )

        return document_response(
            question,
            search_question,
            pages,
            instruction,
        )

    topic = get_previous_topic(history)

    if topic:
        information = get_topic_information(topic)

        if information:
            response_type = (
                "general"
                if topic in INSURANCE_KNOWLEDGE
                else "guidance"
            )

            return ChatResponse(
                question=question,
                answer=information.get(
                    instruction,
                    information["answer"],
                ),
                response_type=response_type,
                topic=topic,
            )

    return ChatResponse(
        question=question,
        answer=(
            "What would you like me to explain?\n\n"
            "You can ask about an insurance term "
            "or your uploaded policy."
        ),
        response_type="fallback",
    )


# ============================================================
# GENERAL KNOWLEDGE RESPONSE
# ============================================================

def generate_rule_based_response(
    question: str,
) -> ChatResponse | None:

    identified = identify_topic(question)

    if not identified:
        return None

    topic, response_type = identified

    information = get_topic_information(topic)

    if information is None:
        return None

    return ChatResponse(
        question=question,
        answer=information["answer"],
        response_type=response_type,
        topic=topic,
    )


# ============================================================
# FALLBACK
# ============================================================

def generate_fallback_response(
    question: str,
) -> ChatResponse:

    return ChatResponse(
        question=question,
        answer=(
            "I can help you understand insurance "
            "and use AI Health Guardian.\n\n"

            "Try asking about co-payment, waiting periods, "
            "claim rejection, or how this platform works.\n\n"

            "You can also upload a policy PDF "
            "for document-specific questions."
        ),
        response_type="fallback",
    )


# ============================================================
# MAIN CHATBOT ENGINE
# ============================================================

def generate_chat_response(
    question: str,
    history: list[ChatHistoryMessage] | None = None,
    pages: list[dict[str, Any]] | None = None,
) -> ChatResponse:

    question = question.strip()

    if not question:
        raise ValueError(
            "Question cannot be empty."
        )

    if len(question) > MAX_QUESTION_LENGTH:
        raise ValueError(
            "Question must not exceed 500 characters."
        )

    history = (
        history or []
    )[-MAX_HISTORY_MESSAGES:]

    pages = pages or []

    corrected = correct_spelling(question)

    # ========================================================
    # CONTEXT-AWARE INSTRUCTIONS
    # ========================================================

    context_response = generate_context_response(
        question,
        history,
        pages,
    )

    if context_response is not None:
        return context_response

    # ========================================================
    # DOCUMENT FOLLOW-UP QUESTIONS
    # ========================================================

    previous_document = prior_document_question(
        history
    )

    follow_up = is_follow_up(corrected)

    if (
        is_document_question(corrected)
        or (
            pages
            and follow_up
            and previous_document
        )
    ):
        resolved = resolve_follow_up(
            corrected,
            history,
        )

        return document_response(
            question,
            resolved,
            pages,
        )

    # ========================================================
    # GENERAL INSURANCE AND PLATFORM QUESTIONS
    # ========================================================

    response = generate_rule_based_response(
        corrected
    )

    if response is not None:
        return response.model_copy(
            update={"question": question}
        )

    # ========================================================
    # OPTIONAL DOCUMENT RETRIEVAL
    # ========================================================

    if pages:
        sources = retrieve_document_sources(
            corrected,
            pages,
        )

        if sources:
            return document_response(
                question,
                corrected,
                pages,
            )

    # ========================================================
    # FALLBACK
    # ========================================================

    return generate_fallback_response(question)