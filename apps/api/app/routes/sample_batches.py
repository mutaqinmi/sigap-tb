from datetime import date, datetime, time, timedelta
from uuid import UUID

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    SampleBatch,
    SampleBatchItem,
    SampleBatchStatus,
    User,
    UserRole,
)
from core.databases.schemas import SampleBatchApproval, SampleBatchCreate
from core.services.auth import current_user, require_roles
from core.services.laboran import (
    approve_batch,
    dispatch_batch,
    propose_batch,
    require_facility,
)
from core.services.specimens import WIB
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/sample-batches",
    tags=["sample-batches"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "/proposals",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Batch,
    response_model_exclude_unset=True,
)
def propose_sample_batch(
    payload: SampleBatchCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    batch = propose_batch(db, payload.specimen_ids, payload.notes, user)
    items = list(
        db.scalars(
            select(SampleBatchItem)
            .where(SampleBatchItem.batch_id == batch.id)
            .order_by(SampleBatchItem.position)
        )
    )
    return {
        "id": str(batch.id),
        "version": batch.version,
        "expires_at": batch.expires_at,
        "status": batch.status.value,
        "specimen_ids": [str(item.specimen_id) for item in items],
        "notes": batch.notes,
    }


@router.post(
    "/{batch_id}/approval",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Batch,
    response_model_exclude_unset=True,
)
def approve_sample_batch(
    batch_id: UUID,
    payload: SampleBatchApproval,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    batch = approve_batch(db, batch_id, payload.approved, payload.notes, user)
    return {
        "id": str(batch.id),
        "version": batch.version,
        "expires_at": batch.expires_at,
        "status": batch.status.value,
        "approved_at": batch.approved_at.isoformat() if batch.approved_at else None,
        "notes": batch.notes,
    }


@router.post(
    "/{batch_id}/dispatch",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Batch,
    response_model_exclude_unset=True,
)
def confirm_sample_batch_dispatch(
    batch_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    batch = dispatch_batch(db, batch_id, user)
    return {
        "id": str(batch.id),
        "version": batch.version,
        "expires_at": batch.expires_at,
        "status": batch.status.value,
        "dispatched_at": batch.dispatched_at.isoformat() if batch.dispatched_at else None,
    }


@router.get(
    "",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=list[responses.Batch],
    response_model_exclude_unset=True,
)
def list_sample_batches(
    status: SampleBatchStatus | None = None,
    proposed_date: date | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> list[dict]:
    cluster_id = require_facility(user)
    stmt = select(SampleBatch).where(SampleBatch.cluster_id == cluster_id)
    if status:
        stmt = stmt.where(SampleBatch.status == status)
    if proposed_date:
        start = datetime.combine(proposed_date, time.min, WIB)
        stmt = stmt.where(
            SampleBatch.proposed_at >= start, SampleBatch.proposed_at < start + timedelta(days=1)
        )
    batches = db.scalars(
        stmt.order_by(SampleBatch.created_at.desc(), SampleBatch.id).limit(limit).offset(offset)
    ).all()
    contents = {batch.id: [] for batch in batches}
    for batch_id, specimen_id in db.execute(
        select(SampleBatchItem.batch_id, SampleBatchItem.specimen_id)
        .where(SampleBatchItem.batch_id.in_(contents))
        .order_by(SampleBatchItem.position)
    ):
        contents[batch_id].append(specimen_id)
    return [
        {
            "id": str(batch.id),
            "version": batch.version,
            "expires_at": batch.expires_at,
            "status": batch.status.value,
            "specimen_ids": contents[batch.id],
            "proposed_at": batch.proposed_at.isoformat(),
            "approved_at": batch.approved_at.isoformat() if batch.approved_at else None,
            "dispatched_at": batch.dispatched_at.isoformat() if batch.dispatched_at else None,
            "notes": batch.notes,
        }
        for batch in batches
    ]
