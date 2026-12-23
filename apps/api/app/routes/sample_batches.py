from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import SampleBatch, SampleBatchItem, User, UserRole
from core.databases.schemas import SampleBatchApproval, SampleBatchCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import approve_batch, dispatch_batch, propose_batch, require_facility

router = APIRouter(
    prefix="/sample-batches",
    tags=["sample-batches"],
    dependencies=[Depends(current_user)],
)


@router.post("/proposals",dependencies=[Depends(require_roles(UserRole.lab_technician))],)
def propose_sample_batch(payload: SampleBatchCreate,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    batch = propose_batch(db, payload.specimen_ids, payload.notes, user)
    items = list(db.scalars(select(SampleBatchItem).where(SampleBatchItem.batch_id == batch.id).order_by(SampleBatchItem.position)))
    return {
        "id": str(batch.id),
        "status": batch.status.value,
        "specimen_ids": [str(item.specimen_id) for item in items],
        "notes": batch.notes,
    }


@router.post("/{batch_id}/approval",dependencies=[Depends(require_roles(UserRole.lab_technician))],)
def approve_sample_batch(batch_id: UUID,payload: SampleBatchApproval,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    batch = approve_batch(db, batch_id, payload.approved, payload.notes, user)
    return {
        "id": str(batch.id),
        "status": batch.status.value,
        "approved_at": batch.approved_at.isoformat() if batch.approved_at else None,
        "notes": batch.notes,
    }


@router.post("/{batch_id}/dispatch",dependencies=[Depends(require_roles(UserRole.lab_technician))],)
def confirm_sample_batch_dispatch(batch_id: UUID,db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> dict:
    batch = dispatch_batch(db, batch_id, user)
    return {
        "id": str(batch.id),
        "status": batch.status.value,
        "dispatched_at": batch.dispatched_at.isoformat() if batch.dispatched_at else None,
    }


@router.get("", dependencies=[Depends(require_roles(UserRole.lab_technician))])
def list_sample_batches(db: Session = Depends(get_db),user: User = Depends(require_roles(UserRole.lab_technician)),) -> list[dict]:
    cluster_id = require_facility(user)
    batches = list(db.scalars(select(SampleBatch).where(SampleBatch.cluster_id == cluster_id).order_by(SampleBatch.created_at.desc())))
    return [
        {
            "id": str(batch.id),
            "status": batch.status.value,
            "proposed_at": batch.proposed_at.isoformat(),
            "approved_at": batch.approved_at.isoformat() if batch.approved_at else None,
            "dispatched_at": batch.dispatched_at.isoformat() if batch.dispatched_at else None,
            "notes": batch.notes,
        }
        for batch in batches
    ]
