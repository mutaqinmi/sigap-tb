from datetime import UTC, datetime

from core.databases.models import Patient, PatientScreening
from core.databases.schemas import PatientScreeningCreate
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, select


def save_screening(db, patient, user, data, verified=False, source=None, notes=None):
    db.get(Patient, patient.id, with_for_update=True)
    version = (
        db.scalar(
            select(func.max(PatientScreening.version)).where(
                PatientScreening.patient_id == patient.id
            )
        )
        or 0
    )
    now = datetime.now(UTC)
    fields = {k: getattr(source, k) for k in PatientScreeningCreate.model_fields} if source else {}
    fields.update(data.model_dump(exclude_unset=True) if source else data.model_dump())
    try:
        values = PatientScreeningCreate.model_validate(fields).model_dump()
    except ValidationError:
        raise HTTPException(422, "Conflicting screening corrections") from None
    screening = PatientScreening(
        **values,
        patient_id=patient.id,
        version=version + 1,
        checked_at=now,
        reported_by_user_id=(source.reported_by_user_id or source.checked_by_id)
        if source
        else user.id,
        reported_role=source.reported_role if source else user.reporting_role,
        reported_at=(source.reported_at or source.checked_at) if source else now,
        source_id=source.id if source else None,
        correction_notes=notes,
        checked_by_id=user.id if verified else None,
        verified_at=now if verified else None,
    )
    db.add(screening)
    db.flush()
    return screening
