from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/schedules",
    tags=["schedules"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/me",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def get_my_schedule() -> dict:
    return {"message": "hello world"}


@router.get(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.patient,
                UserRole.caregiver,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def get_patient_schedule(patient_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{schedule_id}/change-requests",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def request_schedule_change(schedule_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{schedule_id}/change-requests/{request_id}/review",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def review_schedule_change(schedule_id: UUID, request_id: UUID) -> dict:
    return {"message": "hello world"}
