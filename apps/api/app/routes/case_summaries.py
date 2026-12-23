from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/case-summaries",
    tags=["case-summaries"],
    dependencies=[Depends(current_user)],
)


@router.post(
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
def summarize_patient_case(patient_id: UUID) -> dict:
    return {"message": "hello world"}
