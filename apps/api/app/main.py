from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from routes.auth import router as auth_router
from routes.specimens import router as specimens_router
from routes.agent import agent_router
from routes.sample_intake import router as sample_intake_router
from routes.sample_plans import router as sample_plans_router
from routes.sample_batches import router as sample_batches_router
from routes.test_results import router as test_results_router
from routes.reports import router as reports_router
from routes.screenings import router as screenings_router
from routes.medication_adherence import router as medication_adherence_router
from routes.schedules import router as schedules_router
from routes.complaints import router as complaints_router
from routes.case_summaries import router as case_summaries_router
from routes.guidelines import router as guidelines_router
from routes.reminders import router as reminders_router
from routes.patient_caregivers import router as patient_caregivers_router

app = FastAPI()
api_v1 = APIRouter(prefix="/api/v1")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

api_v1.include_router(auth_router)
api_v1.include_router(specimens_router)
api_v1.include_router(agent_router)
api_v1.include_router(sample_intake_router)
api_v1.include_router(sample_plans_router)
api_v1.include_router(sample_batches_router)
api_v1.include_router(test_results_router)
api_v1.include_router(reports_router)
api_v1.include_router(screenings_router)
api_v1.include_router(medication_adherence_router)
api_v1.include_router(schedules_router)
api_v1.include_router(complaints_router)
api_v1.include_router(case_summaries_router)
api_v1.include_router(guidelines_router)
api_v1.include_router(reminders_router)
api_v1.include_router(patient_caregivers_router)

app.include_router(api_v1)

@api_v1.get("/")
def root():
    return {"message": "Welcome to the SIGAP-TB API v1"}
