from uuid import UUID

from fastapi import APIRouter, Depends

from core.databases.models import UserRole
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/sample-batches",
    tags=["sample-batches"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/proposals",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def propose_sample_batch() -> dict:
    return {"message": "hello world"}


@router.post(
    "/{batch_id}/approval",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def approve_sample_batch(batch_id: UUID) -> dict:
    return {"message": "hello world"}


@router.post(
    "/{batch_id}/dispatch",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
)
def confirm_sample_batch_dispatch(batch_id: UUID) -> dict:
    return {"message": "hello world"}
