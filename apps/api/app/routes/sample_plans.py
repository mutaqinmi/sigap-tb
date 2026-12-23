from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/sample-plans",
    tags=["sample-plans"],
    dependencies=[Depends(current_user)],
)


@router.get("/daily", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def get_daily_sample_plan() -> dict:
    return {"message": "hello world"}


@router.post(
    "/daily/generate",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def generate_daily_sample_plan() -> dict:
    return {"message": "hello world"}


@router.get("/quota", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def get_daily_testing_quota() -> dict:
    return {"message": "hello world"}
