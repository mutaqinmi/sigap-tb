from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/reports",
    tags=["reports"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/drafts",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def create_report_draft() -> dict:
    return {"message": "hello world"}


@router.get(
    "/{report_id}",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def get_report(report_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{report_id}/approval",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def approve_report(report_id: UUID) -> dict:
    return {"message": "hello world"}
