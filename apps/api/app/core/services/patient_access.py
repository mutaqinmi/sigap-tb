from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.models import Patient, PatientCaregiver, User, UserRole


def accessible_patients(db: Session, user: User) -> list[Patient]:
    if user.role == UserRole.patient:
        stmt = select(Patient).where(Patient.user_id == user.id)
    elif user.role == UserRole.caregiver and user.is_caregiver:
        stmt = (
            select(Patient)
            .join(PatientCaregiver, PatientCaregiver.patient_id == Patient.id)
            .where(PatientCaregiver.caregiver_user_id == user.id)
        )
    else:
        raise HTTPException(status_code=403, detail="Patient or caregiver role required")

    return db.scalars(
        stmt.where(Patient.deleted_at.is_(None)).order_by(Patient.name)
    ).all()


def get_accessible_patient(
    db: Session,
    patient_id: UUID,
    user: User,
    *,
    staff_roles: tuple[UserRole, ...] = (),
) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")

    if user.role == UserRole.patient:
        if patient.user_id != user.id:
            raise HTTPException(status_code=404, detail="Patient not found")
        return patient

    if user.role == UserRole.caregiver:
        if not user.is_caregiver:
            raise HTTPException(status_code=403, detail="Caregiver account is disabled")
        assignment = db.get(
            PatientCaregiver,
            {
                "patient_id": patient.id,
                "caregiver_user_id": user.id,
            },
        )
        if assignment is None:
            raise HTTPException(status_code=404, detail="Patient not found")
        return patient

    if user.role == UserRole.admin and UserRole.admin in staff_roles:
        return patient

    if user.role in staff_roles:
        if user.cluster_id is None or patient.cluster_id != user.cluster_id:
            raise HTTPException(status_code=404, detail="Patient not found")
        return patient

    raise HTTPException(status_code=403, detail="Insufficient role")
