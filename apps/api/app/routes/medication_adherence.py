from datetime import date, datetime
from uuid import UUID

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    AdherenceMonitoringNote,
    MedicationIntakeConfirmation,
    MedicationSchedule,
    User,
    UserRole,
)
from core.databases.schemas import (
    AdherenceMonitoringCreate,
    MedicationIntakeConfirmationCreate,
)
from core.services.auth import current_user, require_roles
from core.services.patient_access import get_accessible_patient
from core.services.specimens import WIB
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/medication-adherence",
    tags=["medication-adherence"],
    dependencies=[Depends(current_user)],
)

STAFF_ROLES = (UserRole.tb_programmer, UserRole.doctor)


@router.get(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.tb_programmer,
                UserRole.doctor,
                UserRole.patient,
                UserRole.caregiver,
            )
        )
    ],
    response_model=responses.Adherence,
    response_model_exclude_unset=True,
)
def get_patient_adherence(
    patient_id: UUID,
    from_date: date | None = None,
    to_date: date | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            UserRole.tb_programmer,
            UserRole.doctor,
            UserRole.patient,
            UserRole.caregiver,
        )
    ),
) -> dict:
    get_accessible_patient(db, patient_id, user, staff_roles=STAFF_ROLES)

    schedules = db.scalars(
        select(MedicationSchedule)
        .where(MedicationSchedule.patient_id == patient_id)
        .order_by(MedicationSchedule.start_date.desc())
    ).all()
    schedule_ids = [schedule.id for schedule in schedules]
    confirmations = (
        db.scalars(
            select(MedicationIntakeConfirmation)
            .where(MedicationIntakeConfirmation.schedule_id.in_(schedule_ids))
            .order_by(
                MedicationIntakeConfirmation.confirmation_date.desc(),
                MedicationIntakeConfirmation.confirmed_at.desc(),
            )
        ).all()
        if schedule_ids
        else []
    )
    notes = db.scalars(
        select(AdherenceMonitoringNote)
        .where(AdherenceMonitoringNote.patient_id == patient_id)
        .order_by(
            AdherenceMonitoringNote.monitoring_date.desc(),
            AdherenceMonitoringNote.created_at.desc(),
        )
    ).all()

    if from_date or to_date:
        start, end = from_date or date.min, to_date or date.max
        if end < start:
            raise HTTPException(422, "Invalid range")
        confirmations = [c for c in confirmations if start <= c.confirmation_date <= end]
        notes = [n for n in notes if start <= n.monitoring_date <= end]
        schedules = [
            s for s in schedules if s.start_date <= end and (not s.end_date or s.end_date >= start)
        ]
    taken = sum(confirmation.status.value == "diminum" for confirmation in confirmations)
    missed = sum(confirmation.status.value == "terlewat" for confirmation in confirmations)
    postponed = sum(confirmation.status.value == "ditunda" for confirmation in confirmations)

    return {
        "patient_id": str(patient_id),
        "summary": {
            "total_confirmations": len(confirmations),
            "taken": taken,
            "missed": missed,
            "postponed": postponed,
        },
        "schedules": [
            {
                "id": str(schedule.id),
                "medication_name": schedule.medication_name,
                "dose": schedule.dose,
                "intake_time": schedule.intake_time.isoformat(),
                "start_date": schedule.start_date.isoformat(),
                "end_date": schedule.end_date.isoformat() if schedule.end_date else None,
                "is_active": schedule.is_active,
            }
            for schedule in schedules
        ],
        "confirmations": [
            {
                "id": str(confirmation.id),
                "schedule_id": str(confirmation.schedule_id),
                "confirmation_date": confirmation.confirmation_date.isoformat(),
                "status": confirmation.status.value,
                "confirmed_by_id": confirmation.confirmed_by_id,
                "confirmed_role": confirmation.confirmed_role,
                "confirmed_at": confirmation.confirmed_at.isoformat(),
                "notes": confirmation.notes,
            }
            for confirmation in confirmations
        ],
        "monitoring_notes": [
            {
                "id": str(note.id),
                "monitoring_date": note.monitoring_date.isoformat(),
                "status": note.status.value,
                "notes": note.notes,
                "monitored_by_id": str(note.monitored_by_id) if note.monitored_by_id else None,
                "created_at": note.created_at.isoformat(),
            }
            for note in notes
        ],
    }


@router.post(
    "/confirmations",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
    response_model=responses.Confirmation,
    response_model_exclude_unset=True,
)
def confirm_medication_intake(
    payload: MedicationIntakeConfirmationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    schedule = db.get(MedicationSchedule, payload.schedule_id, with_for_update=True)
    if schedule is None:
        raise HTTPException(status_code=404, detail="Schedule not found")
    get_accessible_patient(db, schedule.patient_id, user)
    if not schedule.is_active:
        raise HTTPException(status_code=409, detail="Schedule is not active")
    if payload.confirmation_date < schedule.start_date or (
        schedule.end_date is not None and payload.confirmation_date > schedule.end_date
    ):
        raise HTTPException(
            status_code=422,
            detail="Confirmation date is outside the schedule period",
        )
    if datetime.combine(payload.confirmation_date, schedule.intake_time, WIB) > datetime.now(WIB):
        raise HTTPException(409, "Future dose")
    existing = db.scalars(
        select(MedicationIntakeConfirmation).where(
            MedicationIntakeConfirmation.schedule_id == schedule.id,
            MedicationIntakeConfirmation.confirmation_date == payload.confirmation_date,
        )
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Medication intake has already been confirmed for this date",
        )

    confirmation = MedicationIntakeConfirmation(
        confirmed_by_id=user.id,
        confirmed_role=user.reporting_role,
        schedule_id=schedule.id,
        confirmation_date=payload.confirmation_date,
        status=payload.status,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(confirmation)
    db.commit()
    db.refresh(confirmation)
    return {
        "id": str(confirmation.id),
        "schedule_id": str(confirmation.schedule_id),
        "confirmation_date": confirmation.confirmation_date.isoformat(),
        "status": confirmation.status.value,
        "confirmed_by_id": confirmation.confirmed_by_id,
        "confirmed_at": confirmation.confirmed_at.isoformat(),
        "confirmed_role": confirmation.confirmed_role,
        "notes": confirmation.notes,
    }


@router.post(
    "/patients/{patient_id}/monitoring",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.caregiver))],
    response_model=responses.Monitoring,
    response_model_exclude_unset=True,
)
def record_adherence_monitoring(
    patient_id: UUID,
    payload: AdherenceMonitoringCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.caregiver)),
) -> dict:
    patient = get_accessible_patient(
        db,
        patient_id,
        user,
        staff_roles=(UserRole.tb_programmer,),
    )
    if user.role == UserRole.caregiver and (payload.notes is None or not payload.notes.strip()):
        raise HTTPException(
            status_code=422,
            detail="Caregiver monitoring notes are required",
        )
    note = AdherenceMonitoringNote(
        patient_id=patient.id,
        monitored_by_id=user.id,
        monitoring_date=payload.monitoring_date,
        status=payload.status,
        notes=payload.notes.strip() if payload.notes else None,
    )
    db.add(note)
    db.commit()
    db.refresh(note)
    return {
        "id": str(note.id),
        "patient_id": str(note.patient_id),
        "monitoring_date": note.monitoring_date.isoformat(),
        "status": note.status.value,
        "notes": note.notes,
        "monitored_by_id": str(note.monitored_by_id) if note.monitored_by_id else None,
        "created_at": note.created_at.isoformat(),
    }
