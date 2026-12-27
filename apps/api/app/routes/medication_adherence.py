from uuid import UUID

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import (
    AdherenceMonitoringNote,
    MedicationIntakeConfirmation,
    MedicationSchedule,
    Patient,
    User,
    UserRole,
)
from core.databases.schemas import AdherenceMonitoringCreate
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/medication-adherence",
    tags=["medication-adherence"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/patients/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def get_patient_adherence(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.cluster_id is not None and patient.cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Patient not found")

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


@router.post("/confirmations",dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],)
def confirm_medication_intake() -> dict:
    return {"message": "hello world"}


@router.post("/patients/{patient_id}/monitoring",dependencies=[Depends(require_roles(UserRole.tb_programmer))],)
def record_adherence_monitoring(
    patient_id: UUID,
    payload: AdherenceMonitoringCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer)),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.cluster_id is not None and patient.cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Patient not found")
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
