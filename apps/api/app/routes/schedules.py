from datetime import date, datetime, timezone
from typing import Annotated, Literal
from uuid import UUID

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    ChangeRequestStatus,
    MedicationSchedule,
    MedicationScheduleChangeRequest,
    Patient,
    User,
    UserRole,
)
from core.databases.models.workflows import Appointment, ClinicSession
from core.databases.schemas import (
    ScheduleChangeRequestCreate,
    ScheduleChangeReviewCreate,
)
from core.services.auth import current_user, require_roles
from core.services.patient_access import accessible_patients, get_accessible_patient
from core.services.specimens import WIB
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from routes.visits import Visit, visit_read
from sqlalchemy import select
from sqlalchemy.orm import Session


class ScheduleRead(BaseModel):
    patient_id: UUID
    schedules: list[responses.Schedule]
    change_requests: list[responses.ChangeRequest]
    appointments: list[Visit]


class MySchedule(BaseModel):
    patients: list[ScheduleRead]


router = APIRouter(
    prefix="/schedules",
    tags=["schedules"],
    dependencies=[Depends(current_user)],
)


STAFF_ROLES = (UserRole.tb_programmer, UserRole.doctor)


class ScheduleFilter(BaseModel):
    kind: Literal["medication", "pickup", "follow_up"] | None = None
    from_date: date | None = None
    to_date: date | None = None
    status: Literal["scheduled", "completed", "cancelled", "active", "inactive"] | None = None


Filters = Annotated[ScheduleFilter, Depends()]


def serialize_patient_schedule(db: Session, patient: Patient, filters: ScheduleFilter) -> dict:
    start, end = filters.from_date or date.min, filters.to_date or date.max
    if end < start:
        raise HTTPException(422, "Invalid date range")
    stmt = select(MedicationSchedule).where(
        MedicationSchedule.patient_id == patient.id,
        MedicationSchedule.start_date <= end,
        MedicationSchedule.end_date.is_(None) | (MedicationSchedule.end_date >= start),
    )
    if filters.status:
        stmt = stmt.where(MedicationSchedule.is_active == (filters.status == "active"))
    schedules = (
        db.scalars(
            stmt.order_by(
                MedicationSchedule.start_date.desc(),
                MedicationSchedule.intake_time,
                MedicationSchedule.id,
            )
        ).all()
        if filters.kind in (None, "medication") and filters.status in (None, "active", "inactive")
        else []
    )
    visits = (
        select(Appointment, ClinicSession)
        .join(ClinicSession)
        .where(Appointment.patient_id == patient.id)
    )
    if filters.kind:
        visits = visits.where(Appointment.kind == filters.kind)
    if filters.status:
        visits = visits.where(Appointment.status == filters.status)
    appointments = [
        visit_read(row, session)
        for row, session in db.execute(visits.order_by(ClinicSession.starts_at))
        if start <= session.starts_at.astimezone(WIB).date() <= end
    ]
    schedule_ids = [schedule.id for schedule in schedules]
    requests = (
        db.scalars(
            select(MedicationScheduleChangeRequest)
            .where(MedicationScheduleChangeRequest.schedule_id.in_(schedule_ids))
            .order_by(MedicationScheduleChangeRequest.created_at.desc())
        ).all()
        if schedule_ids
        else []
    )
    return {
        "patient_id": str(patient.id),
        "appointments": appointments,
        "schedules": [
            {
                "id": str(schedule.id),
                "prescription_id": schedule.prescription_id,
                "version": schedule.version,
                "medication_name": schedule.medication_name,
                "dose": schedule.dose,
                "intake_time": schedule.intake_time.isoformat(),
                "start_date": schedule.start_date.isoformat(),
                "end_date": schedule.end_date.isoformat() if schedule.end_date else None,
                "is_active": schedule.is_active,
                "notes": schedule.notes,
            }
            for schedule in schedules
        ],
        "change_requests": [
            {
                "id": str(request.id),
                "schedule_id": str(request.schedule_id),
                "new_time": request.new_time.isoformat() if request.new_time else None,
                "new_date": request.new_date.isoformat() if request.new_date else None,
                "reason": request.reason,
                "status": request.status.value,
                "doctor_notes": request.doctor_notes,
                "reviewed_at": request.reviewed_at.isoformat() if request.reviewed_at else None,
                "created_at": request.created_at.isoformat(),
            }
            for request in requests
        ],
    }


@router.get(
    "/me",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
    response_model=MySchedule,
    response_model_exclude_unset=True,
)
def get_my_schedule(
    filters: Filters,
    patient_id: UUID | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    return {
        "patients": [
            serialize_patient_schedule(db, patient, filters)
            for patient in (
                [get_accessible_patient(db, patient_id, user)]
                if patient_id
                else accessible_patients(db, user)
            )
        ]
    }


@router.get(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.patient,
                UserRole.caregiver,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
    response_model=ScheduleRead,
    response_model_exclude_unset=True,
)
def get_patient_schedule(
    filters: Filters,
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            UserRole.patient,
            UserRole.caregiver,
            UserRole.tb_programmer,
            UserRole.doctor,
        )
    ),
) -> dict:
    patient = get_accessible_patient(db, patient_id, user, staff_roles=STAFF_ROLES)
    return serialize_patient_schedule(db, patient, filters)


@router.post(
    "/{schedule_id}/change-requests",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
    response_model=responses.ChangeRequest,
    response_model_exclude_unset=True,
)
def request_schedule_change(
    schedule_id: UUID,
    payload: ScheduleChangeRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    schedule = db.get(MedicationSchedule, schedule_id, with_for_update=True)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    get_accessible_patient(db, schedule.patient_id, user)
    if not schedule.is_active:
        raise HTTPException(status_code=409, detail="Schedule is not active")

    if schedule.version != payload.expected_version or (
        payload.new_date in (None, schedule.start_date)
        and payload.new_time in (None, schedule.intake_time)
    ):
        raise HTTPException(409, "Stale or unchanged schedule")
    request = MedicationScheduleChangeRequest(
        schedule_version=schedule.version,
        schedule_id=schedule.id,
        requested_by_id=user.id,
        new_time=payload.new_time,
        new_date=payload.new_date,
        reason=payload.reason,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return {
        "id": str(request.id),
        "schedule_id": str(request.schedule_id),
        "new_time": request.new_time.isoformat() if request.new_time else None,
        "new_date": request.new_date.isoformat() if request.new_date else None,
        "reason": request.reason,
        "status": request.status.value,
        "created_at": request.created_at.isoformat(),
    }


@router.post(
    "/{schedule_id}/change-requests/{request_id}/review",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))],
    response_model=responses.ChangeRequest,
    response_model_exclude_unset=True,
)
def review_schedule_change(
    schedule_id: UUID,
    request_id: UUID,
    payload: ScheduleChangeReviewCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    schedule = db.get(MedicationSchedule, schedule_id, with_for_update=True)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    patient = db.get(Patient, schedule.patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    if user.cluster_id is None or patient.cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Schedule not found")
    request = db.get(MedicationScheduleChangeRequest, request_id)
    if request is None or request.schedule_id != schedule_id:
        raise HTTPException(status_code=404, detail="Change request not found")
    if request.status != ChangeRequestStatus.pending:
        raise HTTPException(status_code=409, detail="Change request has already been reviewed")

    request.status = (
        ChangeRequestStatus.approved if payload.approved else ChangeRequestStatus.rejected
    )
    request.reviewed_by_id = user.id
    request.reviewed_at = datetime.now(timezone.utc)
    request.doctor_notes = payload.doctor_notes.strip() if payload.doctor_notes else None
    if payload.approved:
        if user.role != UserRole.doctor:
            raise HTTPException(403, "Doctor required")
        if (
            not schedule.is_active
            or request.schedule_version != schedule.version
            or schedule.prescription_id
        ):
            raise HTTPException(409, "Stale schedule or prescription revision required")
        schedule.version += 1
        if (
            request.new_date is not None
            and schedule.end_date is not None
            and request.new_date > schedule.end_date
        ):
            raise HTTPException(
                status_code=409,
                detail="Requested start date is after the schedule end date",
            )
        if request.new_time is not None:
            schedule.intake_time = request.new_time
        if request.new_date is not None:
            schedule.start_date = request.new_date
    db.commit()
    db.refresh(request)
    db.refresh(schedule)
    return {
        "id": str(request.id),
        "schedule_id": str(request.schedule_id),
        "new_time": request.new_time.isoformat() if request.new_time else None,
        "new_date": request.new_date.isoformat() if request.new_date else None,
        "reason": request.reason,
        "status": request.status.value,
        "doctor_notes": request.doctor_notes,
        "reviewed_at": request.reviewed_at.isoformat() if request.reviewed_at else None,
    }
