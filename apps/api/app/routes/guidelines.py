from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/guidelines",
    tags=["guidelines"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/query",
    dependencies=[
        Depends(
            require_roles(
                UserRole.lab_technician,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def query_tb_guidelines() -> dict:
    return {"message": "hello world"}
