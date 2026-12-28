from uuid import UUID

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import (
    ChangeRequestStatus,
    MedicationSchedule,
    MedicationScheduleChangeRequest,
    Patient,
    User,
    UserRole,
)
from core.databases.schemas import (
    ScheduleChangeRequestCreate,
    ScheduleChangeReviewCreate,
)
from core.services.auth import current_user, require_roles
from core.services.patient_access import accessible_patients, get_accessible_patient

router = APIRouter(
    prefix="/schedules",
    tags=["schedules"],
    dependencies=[Depends(current_user)],
)


STAFF_ROLES = (UserRole.tb_programmer, UserRole.doctor)


def serialize_patient_schedule(db: Session, patient: Patient) -> dict:
    schedules = db.scalars(
        select(MedicationSchedule)
        .where(MedicationSchedule.patient_id == patient.id)
        .order_by(MedicationSchedule.start_date.desc())
    ).all()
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
        "schedules": [
            {
                "id": str(schedule.id),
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
)
def get_my_schedule(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    return {
        "patients": [
            serialize_patient_schedule(db, patient)
            for patient in accessible_patients(db, user)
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
)
def get_patient_schedule(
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
    patient = get_accessible_patient(
        db, patient_id, user, staff_roles=STAFF_ROLES
    )
    return serialize_patient_schedule(db, patient)


@router.post(
    "/{schedule_id}/change-requests",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def request_schedule_change(
    schedule_id: UUID,
    payload: ScheduleChangeRequestCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    schedule = db.get(MedicationSchedule, schedule_id)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    get_accessible_patient(db, schedule.patient_id, user)
    if not schedule.is_active:
        raise HTTPException(status_code=409, detail="Schedule is not active")

    request = MedicationScheduleChangeRequest(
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
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def review_schedule_change(
    schedule_id: UUID,
    request_id: UUID,
    payload: ScheduleChangeReviewCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    schedule = db.get(MedicationSchedule, schedule_id)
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
    request.doctor_notes = (
        payload.doctor_notes.strip() if payload.doctor_notes else None
    )
    if payload.approved:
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
