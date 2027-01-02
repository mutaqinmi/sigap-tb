from datetime import datetime

from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    MedicationIntakeConfirmation,
    MedicationSchedule,
    User,
    UserRole,
)
from core.services.auth import current_user, require_roles
from core.services.patient_access import accessible_patients
from core.services.specimens import WIB
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/reminders",
    tags=["reminders"],
    dependencies=[Depends(current_user)],
)


@router.get(
    "/me",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
    response_model=responses.Reminders,
    response_model_exclude_unset=True,
)
def get_my_reminders(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    today = datetime.now(WIB).date()
    patients = accessible_patients(db, user)
    if not patients:
        return {"date": today.isoformat(), "reminders": []}

    patient_by_id = {patient.id: patient for patient in patients}
    schedules = db.scalars(
        select(MedicationSchedule)
        .where(
            MedicationSchedule.patient_id.in_(patient_by_id),
            MedicationSchedule.is_active.is_(True),
            (MedicationSchedule.end_date.is_(None)) | (MedicationSchedule.end_date >= today),
        )
        .order_by(MedicationSchedule.start_date, MedicationSchedule.intake_time)
    ).all()
    next_dates = {schedule.id: max(today, schedule.start_date) for schedule in schedules}
    confirmations = (
        db.scalars(
            select(MedicationIntakeConfirmation).where(
                MedicationIntakeConfirmation.schedule_id.in_(next_dates),
                MedicationIntakeConfirmation.confirmation_date.in_(set(next_dates.values())),
            )
        ).all()
        if next_dates
        else []
    )
    confirmation_by_schedule_date = {
        (confirmation.schedule_id, confirmation.confirmation_date): confirmation
        for confirmation in confirmations
    }

    return {
        "date": today.isoformat(),
        "reminders": [
            {
                "patient_id": str(schedule.patient_id),
                "patient_name": patient_by_id[schedule.patient_id].name,
                "schedule_id": str(schedule.id),
                "medication_name": schedule.medication_name,
                "dose": schedule.dose,
                "intake_time": schedule.intake_time.isoformat(),
                "reminder_date": next_dates[schedule.id].isoformat(),
                "status": (
                    confirmation.status.value
                    if (
                        confirmation := confirmation_by_schedule_date.get(
                            (schedule.id, next_dates[schedule.id])
                        )
                    )
                    else "belum_dikonfirmasi"
                ),
                "confirmed_role": confirmation.confirmed_role if confirmation else None,
                "confirmed_at": confirmation.confirmed_at if confirmation else None,
            }
            for schedule in schedules
            if (schedule.end_date is None or next_dates[schedule.id] <= schedule.end_date)
        ],
    }
