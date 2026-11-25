from main import app

from hospital_bill_api import router as hospital_bill_router
from claim_analyzer_api import router as claim_router
from combined_claim_api import router as combined_claim_router


app.include_router(hospital_bill_router)
app.include_router(claim_router)
app.include_router(combined_claim_router)