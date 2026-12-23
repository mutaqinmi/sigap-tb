from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/complaints",
    tags=["complaints"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def submit_complaint() -> dict:
    return {"message": "hello world"}


@router.get(
    "",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def list_complaints() -> dict:
    return {"message": "hello world"}


@router.post(
    "/{complaint_id}/triage",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def triage_complaint(complaint_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{complaint_id}/escalation",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def escalate_complaint(complaint_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{complaint_id}/follow-up",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def follow_up_complaint(complaint_id: UUID) -> dict:
    return {"message": "hello world"}
