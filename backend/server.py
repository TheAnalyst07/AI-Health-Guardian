from main import app
from hospital_bill_api import router as hospital_bill_router


app.include_router(hospital_bill_router)