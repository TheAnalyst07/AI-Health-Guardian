"""
AI Health Guardian v3.6
Hybrid Insurance Chatbot FastAPI

Features:
- General insurance questions
- Consumer claim guidance
- Optional insurance policy PDF upload
- BM25 document retrieval
- Basic conversation history
- Source page references
- Input validation

No Ollama or external LLM required.
"""

import json
import logging

from typing import Annotated

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile
)

from pydantic import ValidationError

from main import (
    extract_pdf,
    is_potential_policy
)

from insurance_chatbot import (
    ChatHistoryMessage,
    ChatResponse,
    generate_chat_response,
    MAX_QUESTION_LENGTH,
    MAX_HISTORY_MESSAGES
)


# ============================================================
# CONFIGURATION
# ============================================================

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/insurance-chatbot",
    tags=["Hybrid Insurance Chatbot"]
)

MAX_HISTORY_JSON_LENGTH = 45000


# ============================================================
# PARSE CONVERSATION HISTORY
# ============================================================

def parse_chat_history(
    history_json: str
) -> list[ChatHistoryMessage]:

    """
    Convert JSON conversation history into
    validated ChatHistoryMessage objects.

    Expected JSON:

    [
        {
            "role": "user",
            "content": "What is co-payment?"
        },
        {
            "role": "assistant",
            "content": "Co-payment is..."
        }
    ]
    """

    if not history_json.strip():
        return []

    if len(history_json) > MAX_HISTORY_JSON_LENGTH:

        raise HTTPException(
            status_code=400,
            detail="Conversation history is too large."
        )

    try:

        history_data = json.loads(
            history_json
        )

    except json.JSONDecodeError:

        raise HTTPException(
            status_code=400,
            detail="Conversation history must be valid JSON."
        )

    if not isinstance(history_data, list):

        raise HTTPException(
            status_code=400,
            detail="Conversation history must be a JSON array."
        )

    if len(history_data) > MAX_HISTORY_MESSAGES:

        raise HTTPException(
            status_code=400,
            detail=(
                "Conversation history must not exceed "
                f"{MAX_HISTORY_MESSAGES} messages."
            )
        )

    validated_history = []

    for index, item in enumerate(history_data):

        try:

            message = ChatHistoryMessage.model_validate(
                item
            )

            validated_history.append(
                message
            )

        except ValidationError:

            raise HTTPException(
                status_code=422,
                detail=(
                    "Invalid conversation history "
                    f"message at index {index}."
                )
            )

    return validated_history


# ============================================================
# VALIDATE QUESTION
# ============================================================

def validate_question(
    question: str
) -> str:

    cleaned_question = question.strip()

    if not cleaned_question:

        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    if len(cleaned_question) > MAX_QUESTION_LENGTH:

        raise HTTPException(
            status_code=400,
            detail=(
                "Question must not exceed "
                f"{MAX_QUESTION_LENGTH} characters."
            )
        )

    return cleaned_question


# ============================================================
# HYBRID CHAT ENDPOINT
# ============================================================

@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Ask the Hybrid Insurance Chatbot"
)
async def chat_with_insurance_assistant(

    question: Annotated[
        str,
        Form(
            description=(
                "Consumer insurance question, "
                "maximum 500 characters."
            )
        )
    ],

    history: Annotated[
        str,
        Form(
            description=(
                "Optional JSON array of previous "
                "conversation messages."
            )
        )
    ] = "[]",

    policy_file: UploadFile | None = File(
        default=None,
        description=(
            "Optional health insurance policy PDF."
        )
    )

) -> ChatResponse:

    """
    Hybrid insurance chatbot endpoint.

    Without a PDF:
        Answers general insurance questions
        using predefined knowledge and guidance.

    With a PDF:
        Can retrieve relevant policy passages
        using the existing BM25 engine.

    Conversation history:
        Supports simple follow-up interpretation.

    Returns:
        ChatResponse containing answer,
        response type, topic, and sources.
    """

    # ========================================================
    # VALIDATE QUESTION
    # ========================================================

    cleaned_question = validate_question(
        question
    )

    # ========================================================
    # PARSE HISTORY
    # ========================================================

    conversation_history = parse_chat_history(
        history
    )

    # ========================================================
    # OPTIONAL PDF EXTRACTION
    # ========================================================

    pages = None

    if policy_file is not None:

        # Reuse existing PDF processing.
        #
        # extract_pdf already validates:
        # - PDF extension
        # - File size
        # - PDF signature
        # - Password protection
        # - Maximum page count

        pages = await extract_pdf(
            policy_file
        )

        # Check whether the uploaded document
        # resembles a health insurance policy.

        if not is_potential_policy(pages):

            raise HTTPException(
                status_code=422,
                detail=(
                    "The uploaded document could not "
                    "be confidently identified as a "
                    "health insurance policy."
                )
            )

    # ========================================================
    # GENERATE CHAT RESPONSE
    # ========================================================

    try:

        response = generate_chat_response(
            question=cleaned_question,
            history=conversation_history,
            pages=pages
        )

        return response

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        logger.exception(
            "Hybrid insurance chatbot processing failed"
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to process the chatbot request."
            )
        )


# ============================================================
# CHATBOT HEALTH ENDPOINT
# ============================================================

@router.get(
    "/health",
    summary="Check Hybrid Chatbot Availability"
)
def chatbot_health_check():

    return {
        "status": "healthy",
        "application": "AI Health Guardian",
        "module": "Hybrid Insurance Chatbot",
        "version": "3.6",
        "engine": "Rule-Based + BM25",
        "llm_required": False
    }