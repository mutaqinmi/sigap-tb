from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/medication-adherence",
    tags=["medication-adherence"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def get_patient_adherence(patient_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/confirmations",
    dependencies=[
        Depends(require_roles(UserRole.patient, UserRole.caregiver))
    ],
)
def confirm_medication_intake() -> dict:
    return {"message": "hello world"}


@router.post(
    "/patients/{patient_id}/monitoring",
    dependencies=[Depends(require_roles(UserRole.tb_programmer))],
)
def record_adherence_monitoring(patient_id: UUID) -> dict:
    return {"message": "hello world"}
