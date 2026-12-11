"""
AI Health Guardian v4.0
FastAPI Application Entry Point
"""

from main import app

from security import (
    configure_security,
    RequestBodyLimitMiddleware,
    RateLimitMiddleware,
)

from hospital_bill_api import router as hospital_bill_router
from claim_analyzer_api import router as claim_router
from combined_claim_api import router as combined_claim_router
from claim_readiness_api import router as claim_readiness_router
from report_api import router as report_router
from claim_appeal_api import router as claim_appeal_router
from appeal_letter_api import router as appeal_download_router

from policy_comparison_api import (
    router as policy_comparison_router
)

from policy_comparison_upload_api import (
    router as policy_comparison_upload_router
)

from policy_comparison_download_api import (
    router as policy_comparison_download_router
)

from insurance_chatbot_api import (
    router as insurance_chatbot_router
)


# Centralized security configuration
configure_security(app)


# Existing application routes
app.include_router(hospital_bill_router)
app.include_router(claim_router)
app.include_router(combined_claim_router)
app.include_router(claim_readiness_router)
app.include_router(report_router)
app.include_router(claim_appeal_router)
app.include_router(appeal_download_router)
app.include_router(policy_comparison_router)
app.include_router(policy_comparison_upload_router)
app.include_router(policy_comparison_download_router)
app.include_router(insurance_chatbot_router)


# Global HTTP request-size protection
app.add_middleware(RequestBodyLimitMiddleware)


# ============================================================
# CENTRALIZED API RATE LIMITING
# ============================================================

app.add_middleware(RateLimitMiddleware)
