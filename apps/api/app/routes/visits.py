from datetime import UTC, datetime
from typing import Annotated, Literal
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.workflows import Appointment, ClinicSession, Notification
from core.databases.schemas import Version
from core.services.auth import require_roles
from core.services.events import audit
from core.services.patient_access import get_accessible_patient
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

router = APIRouter(tags=["visits"])
roles = (UserRole.tb_programmer, UserRole.doctor)
Staff = Annotated[User, Depends(require_roles(*roles))]
DB = Annotated[Session, Depends(get_db)]
Kind = Literal["pickup", "follow_up"]
Quota = Annotated[int, Field(ge=0, le=100000)]


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    quota: Quota


class SessionUpdate(Version):
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    quota: Quota | None = None


class SessionRead(SessionCreate):
    id: UUID
    cluster_id: UUID
    version: int
    status: str
    reserved: int = 0


class Book(BaseModel):
    model_config = ConfigDict(extra="forbid")
    patient_id: UUID
    session_id: UUID
    kind: Kind


class Move(Version):
    model_config = ConfigDict(extra="forbid")
    session_id: UUID | None = None
    kind: Kind | None = None


class Visit(Book):
    id: UUID
    status: str
    version: int
    starts_at: datetime
    ends_at: datetime


def reserved(db, sid):
    return db.scalar(
        select(func.count())
        .select_from(Appointment)
        .where(Appointment.session_id == sid, Appointment.status != "cancelled")
    )


def session_read(db, row):
    data = SessionRead.model_validate(row, from_attributes=True)
    data.reserved = reserved(db, row.id)
    return data


def lock_session(db, user, sid):
    session = db.get(ClinicSession, sid, with_for_update=True)
    if not session or session.cluster_id != user.cluster_id:
        raise HTTPException(404, "Session not found")
    if session.status != "open":
        raise HTTPException(409, "Session cancelled")
    return session


def save_session(db, user, row, action):
    if row.ends_at <= row.starts_at:
        raise HTTPException(422, "Invalid interval")
    db.add(row)
    db.flush()
    audit(db, user, row, action, version=row.version)
    db.commit()
    return session_read(db, row)


@router.get("/clinic-sessions")
def sessions(
    db: DB, user: Staff, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0)
) -> list[SessionRead]:
    return [
        session_read(db, s)
        for s in db.scalars(
            select(ClinicSession)
            .where(ClinicSession.cluster_id == user.cluster_id)
            .order_by(ClinicSession.starts_at, ClinicSession.id)
            .limit(limit)
            .offset(offset)
        )
    ]


@router.post("/clinic-sessions", status_code=201)
def create_session(payload: SessionCreate, db: DB, user: Staff) -> SessionRead:
    return save_session(
        db, user, ClinicSession(cluster_id=user.cluster_id, **payload.model_dump()), "opened"
    )


@router.patch("/clinic-sessions/{session_id}")
def update_session(session_id: UUID, payload: SessionUpdate, db: DB, user: Staff) -> SessionRead:
    row = lock_session(db, user, session_id)
    used = reserved(db, row.id)
    if (
        row.version != payload.expected_version
        or (used and (payload.starts_at or payload.ends_at))
        or (payload.quota is not None and payload.quota < used)
    ):
        raise HTTPException(409, "Session changed or booked")
    for k, v in payload.model_dump(exclude_none=True, exclude={"expected_version"}).items():
        setattr(row, k, v)
    row.version += 1
    return save_session(db, user, row, "updated")


@router.post("/clinic-sessions/{session_id}/cancel")
def cancel_session(session_id: UUID, payload: Version, db: DB, user: Staff) -> SessionRead:
    row = lock_session(db, user, session_id)
    if row.version != payload.expected_version:
        raise HTTPException(409, "Stale session")
    row.status = "cancelled"
    row.version += 1
    for visit in db.scalars(
        select(Appointment)
        .where(Appointment.session_id == row.id, Appointment.status == "scheduled")
        .with_for_update()
    ):
        visit.status = "cancelled"
        visit.version += 1
        audit(db, user, visit, "session_cancelled")
    return save_session(db, user, row, "cancelled")


def visit_read(row, session):
    return Visit(
        id=row.id,
        patient_id=row.patient_id,
        session_id=row.session_id,
        kind=row.kind,
        status=row.status,
        version=row.version,
        starts_at=session.starts_at,
        ends_at=session.ends_at,
    )


def available(db, s):
    if s.ends_at <= datetime.now(UTC) or reserved(db, s.id) >= s.quota:
        raise HTTPException(409, "Session unavailable")


@router.post("/schedules", status_code=201)
def book(payload: Book, db: DB, user: Staff) -> Visit:
    patient = get_accessible_patient(db, payload.patient_id, user, staff_roles=roles)
    session = lock_session(db, user, payload.session_id)
    available(db, session)
    row = Appointment(**payload.model_dump())
    db.add(row)
    db.flush()
    audit(db, user, row, "booked")
    if patient.user_id:
        db.add(Notification(recipient_id=patient.user_id, event="visit_booked", subject_id=row.id))
    db.commit()
    return visit_read(row, session)


def change_visit(db, user, schedule_id, payload, status):
    sid = db.scalar(select(Appointment.session_id).where(Appointment.id == schedule_id))
    if not sid:
        raise HTTPException(404, "Appointment not found")
    target = getattr(payload, "session_id", None) or sid
    locked = {key: lock_session(db, user, key) for key in sorted({sid, target})}
    row = db.get(Appointment, schedule_id, with_for_update=True)
    get_accessible_patient(db, row.patient_id, user, staff_roles=roles)
    if (
        row.session_id != sid
        or row.status != "scheduled"
        or row.version != payload.expected_version
    ):
        raise HTTPException(409, "Visit changed")
    if target != sid:
        available(db, locked[target])
        row.session_id = target
    if status == "scheduled":
        row.kind = payload.kind or row.kind
    if status == "completed" and locked[sid].starts_at > datetime.now(UTC):
        raise HTTPException(409, "Visit has not started")
    row.status = status
    row.version += 1
    audit(db, user, row, status, version=row.version)
    db.commit()
    return visit_read(row, locked[target])


@router.patch("/schedules/{schedule_id}")
def move(schedule_id: UUID, payload: Move, db: DB, user: Staff) -> Visit:
    return change_visit(db, user, schedule_id, payload, "scheduled")


@router.post("/schedules/{schedule_id}/cancel")
def cancel(schedule_id: UUID, payload: Version, db: DB, user: Staff) -> Visit:
    return change_visit(db, user, schedule_id, payload, "cancelled")


@router.post("/schedules/{schedule_id}/complete")
def complete(schedule_id: UUID, payload: Version, db: DB, user: Staff) -> Visit:
    return change_visit(db, user, schedule_id, payload, "completed")
