from datetime import UTC, date, datetime, time, timedelta
from io import BytesIO
from uuid import UUID

import qrcode
from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    AuditLog,
    Patient,
    Specimen,
    SpecimenEligibilityCheck,
    SpecimenStatus,
    User,
    UserRole,
)
from core.databases.schemas import (
    RecollectionRequestCreate,
    SpecimenCreate,
    SpecimenEligibilityCreate,
    SpecimenEligibilityRead,
    SpecimenRead,
    SpecimenRegistrationCreate,
    SpecimenRegistrationRead,
    SpecimenScan,
)
from core.services.auth import current_lab_technician, current_user, require_roles
from core.services.events import audit
from core.services.laboran import (
    get_or_create_quota,
    request_recollection,
    scan_specimen,
)
from core.services.specimens import (
    WIB,
    create_specimen,
    get_specimen,
    get_specimen_eligibility,
    record_specimen_eligibility,
    register_specimens,
)
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/specimens",
    tags=["specimens"],
    dependencies=[Depends(current_user)],
)


@router.post("", response_model=SpecimenRead, status_code=201)
def create_specimen_route(
    specimen_data: SpecimenCreate,
    user: User = Depends(current_lab_technician),
    db: Session = Depends(get_db),
) -> Specimen:
    row = create_specimen(db, specimen_data, user)
    db.commit()
    return row


@router.post("/registration", response_model=SpecimenRegistrationRead, status_code=201)
def register_patient_specimens_route(
    payload: SpecimenRegistrationCreate,
    key: str = Header(alias="Idempotency-Key", min_length=1, max_length=128),
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    return register_specimens(db, payload, user, key)


@router.get("", response_model=list[SpecimenEligibilityRead])
def list_specimens_for_lab(
    collected_date: date | None = None,
    status: SpecimenStatus | None = None,
    search: str = "",
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> list[dict]:
    if user.cluster_id is None:
        raise HTTPException(status_code=403, detail="Laboran facility is not configured")
    stmt = select(Specimen).where(
        (Specimen.examining_cluster_id == user.cluster_id)
        | (Specimen.origin_cluster_id == user.cluster_id),
        Specimen.deleted_at.is_(None),
    )
    if collected_date:
        start = datetime.combine(collected_date, time.min, WIB)
        stmt = stmt.where(
            Specimen.collected_at >= start, Specimen.collected_at < start + timedelta(days=1)
        )
    if status:
        stmt = stmt.where(Specimen.status == status)
    if search:
        stmt = stmt.where(Specimen.qr_code.icontains(search, autoescape=True))
    return [
        assessment(db, row)
        if row.examining_cluster_id == user.cluster_id
        else get_specimen_eligibility(row)
        for row in db.scalars(
            stmt.order_by(Specimen.storage_deadline_at, Specimen.id).limit(limit).offset(offset)
        )
    ]


def assessment(db, row):
    data = get_specimen_eligibility(row)
    data["latest_check"] = db.scalar(
        select(SpecimenEligibilityCheck)
        .where(SpecimenEligibilityCheck.specimen_id == row.id)
        .order_by(SpecimenEligibilityCheck.checked_at.desc())
    )
    return data


@router.get("/{specimen_id}", response_model=SpecimenRead)
def get_specimen_route(
    specimen_id: UUID | str,
    user: User = Depends(current_lab_technician),
    db: Session = Depends(get_db),
) -> Specimen:
    return get_specimen(db, specimen_id, user, tracking=True)


@router.get("/{specimen_id}/eligibility", response_model=SpecimenEligibilityRead)
def get_specimen_eligibility_route(
    specimen_id: UUID | str,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    specimen = get_specimen(db, specimen_id, user)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    data = assessment(db, specimen)
    # The receiving lab only needs a patient code and the origin's review contacts.
    data["patient_code"] = db.scalar(
        select(Patient.code).where(Patient.id == specimen.patient_id, Patient.deleted_at.is_(None))
    )
    data["reviewers"] = db.execute(
        select(User.id, User.full_name)
        .where(
            User.cluster_id == (specimen.origin_cluster_id or specimen.examining_cluster_id),
            User.role == UserRole.tb_programmer,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
        .order_by(User.full_name, User.id)
    ).mappings().all()
    return data


@router.post("/{specimen_id}/eligibility", response_model=SpecimenEligibilityRead)
def check_specimen_eligibility_route(
    specimen_id: UUID | str,
    check_data: SpecimenEligibilityCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
) -> dict:
    specimen = get_specimen(db, specimen_id, user)
    if specimen.examining_cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Specimen not found")
    db.refresh(specimen, with_for_update=True)
    check = record_specimen_eligibility(db, specimen, check_data, user)
    result = get_specimen_eligibility(specimen)
    result["latest_check"] = check
    return result


intake = APIRouter(prefix="/sample-intake", tags=["sample-intake"])


@intake.post("/scan", response_model=responses.Scan, response_model_exclude_unset=True)
@router.post(
    "/scan",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Scan,
    response_model_exclude_unset=True,
)
def scan_specimen_qr(
    payload: SpecimenScan,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    specimen = scan_specimen(db, payload.qr_code, user)
    return {
        "id": str(specimen.id),
        "status": specimen.status.value,
        "lab_received_at": specimen.lab_received_at.isoformat()
        if specimen.lab_received_at
        else None,
    }


@intake.post(
    "/{specimen_id}/recollection",
    response_model=responses.Recollection,
    response_model_exclude_unset=True,
)
@router.post(
    "/{specimen_id}/recollection",
    dependencies=[Depends(require_roles(UserRole.lab_technician))],
    response_model=responses.Recollection,
    response_model_exclude_unset=True,
)
def request_specimen_recollection(
    specimen_id: UUID,
    payload: RecollectionRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.lab_technician)),
) -> dict:
    request = request_recollection(db, specimen_id, payload.reason, user)
    return {
        "id": str(request.id),
        "specimen_id": str(request.specimen_id),
        "status": request.status.value,
        "reason": request.reason,
        "created_at": request.created_at.isoformat(),
    }


@router.get(
    "/{specimen_id}/qrcode",
    response_class=Response,
    responses={200: {"content": {"image/png": {"schema": {"type": "string", "format": "binary"}}}}},
)
def qr(
    specimen_id: UUID | str,
    db: Session = Depends(get_db),
    user: User = Depends(current_lab_technician),
):
    specimen = get_specimen(db, specimen_id, user, tracking=True)
    output = BytesIO()
    qrcode.make(specimen.qr_code).save(output, format="PNG")
    return Response(output.getvalue(), media_type="image/png")


class Event(BaseModel):
    action: str
    created_at: datetime
    user_id: UUID | None
    cluster_id: UUID | None


@router.get("/{specimen_id}/timeline")
def timeline(
    specimen_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(UserRole.doctor, UserRole.tb_programmer, UserRole.lab_technician)
    ),
) -> list[Event]:
    get_specimen(db, specimen_id, user, tracking=True)
    events = db.scalars(
        select(AuditLog)
        .where(AuditLog.table_name == "specimens", AuditLog.record_id == str(specimen_id))
        .order_by(AuditLog.created_at, AuditLog.id)
    )
    return [
        Event(
            action=e.action,
            user_id=e.user_id,
            created_at=e.created_at,
            cluster_id=(e.new_data or {}).get("cluster_id"),
        )
        for e in events
    ]


@router.post("/{specimen_id}/receive", response_model=SpecimenRead)
def receive(
    specimen_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_lab_technician)
):
    row = get_specimen(db, specimen_id, user, True)
    if row.status == SpecimenStatus.received:
        return row
    if row.status == SpecimenStatus.collected:
        from core.databases.models import (
            SampleBatch,
            SampleBatchItem,
            SampleBatchStatus,
        )

        if db.scalar(
            select(SampleBatchItem.id)
            .join(SampleBatch)
            .where(
                SampleBatchItem.specimen_id == row.id,
                SampleBatch.status.in_([SampleBatchStatus.proposed, SampleBatchStatus.approved]),
            )
        ):
            raise HTTPException(409, "Dispatch pending")
    if row.status != SpecimenStatus.in_transit and not (
        row.status == SpecimenStatus.collected and row.origin_cluster_id == user.cluster_id
    ):
        raise HTTPException(409, "Dispatch required")
    row.status = SpecimenStatus.received
    row.lab_received_at = datetime.now(UTC)
    row.received_by_id = user.id
    audit(db, user, row, "received")
    db.commit()
    return row


@router.post("/{specimen_id}/start-testing", response_model=SpecimenRead)
def start_testing(
    specimen_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_lab_technician)
):
    row = get_specimen(db, specimen_id, user, True)
    if row.status == SpecimenStatus.tested:
        return row
    now = datetime.now(WIB)
    if (
        row.status != SpecimenStatus.eligible
        or not row.storage_deadline_at
        or row.storage_deadline_at <= now
    ):
        raise HTTPException(409, "Eligible unexpired specimen required")
    quota = get_or_create_quota(db, user.cluster_id, now.date())
    if quota.used_count >= quota.daily_limit:
        raise HTTPException(409, "Testing quota exhausted")
    quota.used_count += 1
    row.status = SpecimenStatus.tested
    audit(db, user, row, "testing_started")
    db.commit()
    return row
