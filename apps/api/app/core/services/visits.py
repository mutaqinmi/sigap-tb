"""Shared visit operations. Callers own the surrounding transaction."""

from datetime import UTC, datetime
from typing import Literal
from uuid import UUID

from core.databases.models import Patient, UserRole
from core.databases.models.workflows import Appointment, ClinicSession, Notification
from core.services.events import audit
from core.services.patient_access import get_accessible_patient
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import aliased

roles = (UserRole.tb_programmer, UserRole.doctor)


class AppointmentProposal(BaseModel):
    session_id: UUID
    session_version: int
    starts_at: datetime
    ends_at: datetime
    kind: Literal["pickup", "follow_up"]
    visit_id: UUID | None = None
    visit_version: int | None = None
    previous_start: datetime | None = None
    previous_end: datetime | None = None


def lock_patient(db, user, pid):
    if user.role not in roles:
        raise HTTPException(403, "Staff required")
    db.get(Patient, pid, with_for_update=True, populate_existing=True)
    return get_accessible_patient(db, pid, user, staff_roles=roles)


def reserved(db, sid):
    return db.scalar(
        select(func.count())
        .select_from(Appointment)
        .where(Appointment.session_id == sid, Appointment.status != "cancelled")
    )


def lock_session(db, user, sid):
    session = db.get(ClinicSession, sid, with_for_update=True, populate_existing=True)
    if not session or session.cluster_id != user.cluster_id:
        raise HTTPException(404, "Session not found")
    if session.status != "open":
        raise HTTPException(409, "Session cancelled")
    return session


def available(db, s):
    if s.ends_at <= datetime.now(UTC) or reserved(db, s.id) >= s.quota:
        raise HTTPException(409, "Session unavailable")


def upcoming(db, patient):
    visits = db.execute(
        select(Appointment, ClinicSession)
        .join(ClinicSession)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status == "scheduled",
            ClinicSession.cluster_id == patient.cluster_id,
            ClinicSession.status == "open",
            ClinicSession.starts_at > datetime.now(UTC),
        )
        .order_by(ClinicSession.starts_at, Appointment.id)
        .limit(5)
    )
    return [
        {
            "visit_id": str(v.id),
            "visit_version": v.version,
            "kind": v.kind,
            "previous_start": s.starts_at.isoformat(),
            "previous_end": s.ends_at.isoformat(),
        }
        for v, s in visits
    ]


def candidate_slots(db, patient):
    # Exclude overlapping bookings across all facilities and full sessions before limiting.
    busy = aliased(ClinicSession)
    conflict = (
        select(Appointment.id)
        .join(busy)
        .where(
            Appointment.patient_id == patient.id,
            Appointment.status == "scheduled",
            busy.starts_at < ClinicSession.ends_at,
            busy.ends_at > ClinicSession.starts_at,
        )
        .correlate(ClinicSession)
        .exists()
    )
    used = (
        select(func.count(Appointment.id))
        .where(
            Appointment.session_id == ClinicSession.id,
            Appointment.status != "cancelled",
        )
        .correlate(ClinicSession)
        .scalar_subquery()
    )
    slots = db.scalars(
        select(ClinicSession)
        .where(
            ClinicSession.cluster_id == patient.cluster_id,
            ClinicSession.status == "open",
            ClinicSession.starts_at > datetime.now(UTC),
            used < ClinicSession.quota,
            ~conflict,
        )
        .order_by(ClinicSession.starts_at, ClinicSession.id)
        .limit(10)
    )
    return [
        {
            "session_id": str(s.id),
            "session_version": s.version,
            "starts_at": s.starts_at.isoformat(),
            "ends_at": s.ends_at.isoformat(),
        }
        for s in slots
    ]


def validate_proposal(proposal, patient, session, db):
    if (
        session.starts_at <= datetime.now(UTC)
        or session.version != proposal.session_version
        or session.starts_at != proposal.starts_at
        or session.ends_at != proposal.ends_at
        or session.id != proposal.session_id
    ):
        raise HTTPException(409, "Proposed session changed")
    if not any(s["session_id"] == str(session.id) for s in candidate_slots(db, patient)):
        raise HTTPException(409, "Proposed slot unavailable")


def book_appointment(db, user, patient_id, session_id, kind, *, proposal=None):
    patient = lock_patient(db, user, patient_id)
    session = lock_session(db, user, session_id)
    if proposal:
        validate_proposal(proposal, patient, session, db)
    available(db, session)
    row = Appointment(patient_id=patient_id, session_id=session_id, kind=kind)
    db.add(row)
    db.flush()
    audit(db, user, row, "booked")
    if patient.user_id:
        db.add(Notification(recipient_id=patient.user_id, event="visit_booked", subject_id=row.id))
    return row, session


def change_appointment(
    db, user, schedule_id, status, expected_version, *, session_id=None, kind=None, proposal=None
):
    current = db.execute(
        select(Appointment.session_id, Appointment.patient_id).where(Appointment.id == schedule_id)
    ).one_or_none()
    if not current:
        raise HTTPException(404, "Appointment not found")
    sid, pid = current
    patient = lock_patient(db, user, pid)
    target = session_id or sid
    locked = {key: lock_session(db, user, key) for key in sorted({sid, target})}
    row = db.get(Appointment, schedule_id, with_for_update=True, populate_existing=True)
    if (
        not row
        or row.patient_id != pid
        or row.session_id != sid
        or row.status != "scheduled"
        or row.version != expected_version
    ):
        raise HTTPException(409, "Visit changed")
    if proposal:
        validate_proposal(proposal, patient, locked[target], db)
        if (
            locked[sid].starts_at <= datetime.now(UTC)
            or locked[sid].starts_at != proposal.previous_start
        ):
            raise HTTPException(409, "Original appointment changed")
    if target != sid:
        available(db, locked[target])
        row.session_id = target
        if patient.user_id:
            # One current rescheduling notice per visit, refreshed on each move.
            db.execute(
                insert(Notification)
                .values(recipient_id=patient.user_id, event="visit_rescheduled", subject_id=row.id)
                .on_conflict_do_update(
                    index_elements=["recipient_id", "event", "subject_id"],
                    set_={"read_at": None, "created_at": func.now()},
                )
            )
    if status == "scheduled":
        row.kind = kind or row.kind
    if status == "completed" and locked[sid].starts_at > datetime.now(UTC):
        raise HTTPException(409, "Visit has not started")
    row.status = status
    row.version += 1
    audit(db, user, row, status, version=row.version)
    db.flush()
    return row, locked[target]


def apply_proposal(db, actor, patient, plan):
    if actor.role != UserRole.tb_programmer:
        raise HTTPException(403, "Programer required")
    if plan.visit_id:
        if (
            db.scalar(select(Appointment.patient_id).where(Appointment.id == plan.visit_id))
            != patient.id
        ):
            raise HTTPException(409, "Appointment patient changed")
        row, _ = change_appointment(
            db,
            actor,
            plan.visit_id,
            "scheduled",
            plan.visit_version,
            session_id=plan.session_id,
            proposal=plan,
        )
    else:
        row, _ = book_appointment(db, actor, patient.id, plan.session_id, plan.kind, proposal=plan)
    return row.id
