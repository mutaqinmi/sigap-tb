from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/sample-intake",
    tags=["sample-intake"],
    dependencies=[Depends(current_user)],
)


@router.post("/scan", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def scan_specimen_qr() -> dict:
    return {"message": "hello world"}


@router.post(
    "/{specimen_id}/recollection",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def request_specimen_recollection(specimen_id: UUID) -> dict:
    return {"message": "hello world"}
