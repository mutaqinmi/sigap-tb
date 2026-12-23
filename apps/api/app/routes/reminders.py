from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/reminders",
    tags=["reminders"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/me",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def get_my_reminders() -> dict:
    return {"message": "hello world"}
