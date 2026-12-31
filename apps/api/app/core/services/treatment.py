from datetime import datetime, time, timedelta

from core.databases.models import MedicationIntakeConfirmation, MedicationSchedule
from core.databases.models.workflows import Medication
from core.services.specimens import WIB
from fastapi import HTTPException
from sqlalchemy import select


def generate_doses(db, rx, episode, from_now=False):
    medication = db.get(Medication, rx.medication_id)
    if not medication:
        raise HTTPException(404, "Medication not found")
    if (
        episode.status != "active"
        or rx.start_date < episode.start_date
        or rx.end_date < rx.start_date
        or (rx.end_date - rx.start_date).days > 730
    ):
        raise HTTPException(422, "Invalid prescription dates or episode")
    day = rx.start_date
    now = datetime.now(WIB)
    for offset in range((rx.end_date - day).days + 1):
        day = rx.start_date + timedelta(days=offset)
        for value in rx.times:
            at = time.fromisoformat(value)
            if from_now and datetime.combine(day, at, WIB) <= now:
                continue
            db.add(
                MedicationSchedule(
                    patient_id=episode.patient_id,
                    doctor_id=rx.doctor_id,
                    medication_name=medication.name,
                    dose=f"{rx.dose} {rx.unit}",
                    start_date=day,
                    end_date=day,
                    intake_time=at,
                    prescription_id=rx.id,
                    prescription_version=rx.version,
                    notes=rx.meal_relation,
                )
            )


def retire_future(db, rx):
    now = datetime.now(WIB)
    rows = db.scalars(
        select(MedicationSchedule)
        .where(
            MedicationSchedule.prescription_id == rx.id,
            MedicationSchedule.is_active,
            MedicationSchedule.start_date >= now.date(),
        )
        .with_for_update()
    ).all()
    confirmed = set(
        db.scalars(
            select(MedicationIntakeConfirmation.schedule_id).where(
                MedicationIntakeConfirmation.schedule_id.in_([r.id for r in rows])
            )
        )
    )
    for row in rows:
        if datetime.combine(row.start_date, row.intake_time, WIB) > now and row.id not in confirmed:
            row.is_active = False
