from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import Patient, PatientScreening, User, UserRole
from core.databases.schemas import PatientScreeningCreate
from core.services.auth import current_user, require_roles

router = APIRouter(
    prefix="/screenings",
    tags=["screenings"],
    dependencies=[Depends(current_user)],
)


@router.post(
    "",
    dependencies=[
        Depends(
            require_roles(
                UserRole.lab_technician,
                UserRole.tb_programmer,
                UserRole.patient,
            )
        )
    ],
)
def submit_tb_screening(
    patient_id: UUID,
    payload: PatientScreeningCreate,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            UserRole.lab_technician,
            UserRole.tb_programmer,
            UserRole.patient,
        )
    ),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.role in (
        UserRole.lab_technician,
        UserRole.tb_programmer,
    ) and user.cluster_id is not None:
        if patient.cluster_id != user.cluster_id:
            raise HTTPException(status_code=404, detail="Patient not found")
    if user.role == UserRole.patient and patient.user_id != user.id:
        raise HTTPException(status_code=404, detail="Patient not found")
    screening = PatientScreening(
        patient_id=patient.id,
        diabetes_mellitus=payload.diabetes_mellitus,
        hiv_status=payload.hiv_status,
        smoking=payload.smoking,
        passive_smoking=payload.passive_smoking,
        previous_tb_treatment=payload.previous_tb_treatment,
        last_tb_medication_date=payload.last_tb_medication_date,
        recent_complaints=payload.recent_complaints,
        checked_by_id=user.id,
    )
    db.add(screening)
    db.commit()
    db.refresh(screening)
    return {
        "id": str(screening.id),
        "patient_id": str(screening.patient_id),
        "diabetes_mellitus": screening.diabetes_mellitus.value,
        "hiv_status": screening.hiv_status.value,
        "smoking": screening.smoking.value,
        "passive_smoking": screening.passive_smoking.value,
        "previous_tb_treatment": screening.previous_tb_treatment.value,
        "last_tb_medication_date": (
            screening.last_tb_medication_date.isoformat()
            if screening.last_tb_medication_date
            else None
        ),
        "recent_complaints": screening.recent_complaints,
        "checked_at": screening.checked_at.isoformat(),
    }


@router.get(
    "/{patient_id}",
    dependencies=[
        Depends(
            require_roles(
                UserRole.lab_technician,
                UserRole.patient,
                UserRole.tb_programmer,
                UserRole.doctor,
            )
        )
    ],
)
def get_patient_screening(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(
            UserRole.lab_technician,
            UserRole.patient,
            UserRole.tb_programmer,
            UserRole.doctor,
        )
    ),
) -> dict:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.role in (
        UserRole.lab_technician,
        UserRole.tb_programmer,
        UserRole.doctor,
    ) and user.cluster_id is not None:
        if patient.cluster_id != user.cluster_id:
            raise HTTPException(status_code=404, detail="Patient not found")
    if user.role == UserRole.patient and patient.user_id != user.id:
        raise HTTPException(status_code=404, detail="Patient not found")
    screening = db.scalars(
        select(PatientScreening)
        .where(PatientScreening.patient_id == patient_id)
        .order_by(PatientScreening.checked_at.desc())
        .limit(1)
    ).first()
    if screening is None:
        raise HTTPException(status_code=404, detail="Screening not found")
    return {
        "id": str(screening.id),
        "patient_id": str(screening.patient_id),
        "diabetes_mellitus": screening.diabetes_mellitus.value,
        "hiv_status": screening.hiv_status.value,
        "smoking": screening.smoking.value,
        "passive_smoking": screening.passive_smoking.value,
        "previous_tb_treatment": screening.previous_tb_treatment.value,
        "last_tb_medication_date": (
            screening.last_tb_medication_date.isoformat()
            if screening.last_tb_medication_date
            else None
        ),
        "recent_complaints": screening.recent_complaints,
        "checked_at": screening.checked_at.isoformat(),
    }
