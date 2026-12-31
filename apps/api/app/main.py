import os

from pydantic import BaseModel
from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from routes import accounts, overview, treatments, visits
from routes.agent import agent_router
from routes.auth import Message
from routes.auth import router as auth_router
from routes.case_summaries import router as case_summaries_router
from routes.complaints import router as complaints_router
from routes.guidelines import router as guidelines_router
from routes.medication_adherence import router as medication_adherence_router
from routes.patients import router as patients_router
from routes.reminders import router as reminders_router
from routes.reports import router as reports_router
from routes.sample_batches import router as sample_batches_router
from routes.sample_plans import router as sample_plans_router
from routes.schedules import router as schedules_router
from routes.screenings import router as screenings_router
from routes.specimens import intake
from routes.specimens import router as specimens_router
from routes.test_results import router as test_results_router
from sqlalchemy.exc import IntegrityError

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")


class ErrorDetail(BaseModel):
    detail: str


app = FastAPI(title="SIGAP-TB", version="1.0.0")


@app.middleware("http")
async def validate_origin(request: Request, call_next):
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if (origin and origin not in origins) or request.headers.get(
            "sec-fetch-site"
        ) == "cross-site":
            return JSONResponse({"detail": "Origin forbidden"}, 403)
    return await call_next(request)


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Conflicting record"}, 409)


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse(
        {
            "detail": [
                {"loc": e["loc"], "type": e["type"], "msg": "Invalid input"} for e in exc.errors()
            ]
        },
        422,
    )


api_v1 = APIRouter(
    prefix="/api/v1",
    responses={
        code: {"model": ErrorDetail, "description": description}
        for code, description in {
            401: "Missing or expired credentials",
            403: "Insufficient permissions or disallowed origin",
            404: "Resource unavailable in the current scope",
            409: "Conflicting state, version, quota or duplicate",
            429: "Too many requests",
            503: "Dependent service unavailable",
        }.items()
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

api_v1.include_router(auth_router)
api_v1.include_router(specimens_router)
api_v1.include_router(intake)
api_v1.include_router(agent_router)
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
api_v1.include_router(patients_router)


@api_v1.get("/", response_model=Message)
def root() -> dict[str, str]:
    return {"message": "Welcome to the SIGAP-TB API v1"}


api_v1.include_router(accounts.router)
api_v1.include_router(treatments.router)
api_v1.include_router(visits.router)
api_v1.include_router(overview.router)
app.include_router(api_v1)
