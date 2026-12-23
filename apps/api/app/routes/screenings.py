from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/screenings",
    tags=["screenings"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "",
    dependencies=[
        Depends(require_roles(UserRole.patient, UserRole.tb_programmer))
    ],
)
def submit_tb_screening() -> dict:
    return {"message": "hello world"}


@router.get(
    "/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.patient,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def get_patient_screening(patient_id: UUID) -> dict:
    return {"message": "hello world"}
