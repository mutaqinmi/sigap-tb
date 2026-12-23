from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/test-results",
    tags=["test-results"],
    dependencies=[Depends(current_user)],
)


@router.post("", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def enter_test_result() -> dict:
    return {"message": "hello world"}


@router.get(
    "/{result_id}",
    dependencies=[Depends(require_roles(UserRole.lab_technician, UserRole.doctor))],
)
def get_test_result(result_id: UUID) -> dict:
    return {"message": "hello world"}
