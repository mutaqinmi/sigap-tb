from typing import Annotated
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import PatientScreening, User, UserRole
from core.databases.schemas import PatientScreeningCreate, PatientScreeningRead
from core.services.auth import current_user, require_roles
from core.services.patient_access import get_accessible_patient
from core.services.screening import save_screening
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(tags=["screenings"])
staff = (UserRole.lab_technician, UserRole.tb_programmer, UserRole.doctor)
DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


class Verification(BaseModel):
    corrections: PatientScreeningCreate | None = None
    correction_notes: str | None = None


@router.post("/screenings", response_model=PatientScreeningRead, status_code=201)
def submit_tb_screening(patient_id: UUID, payload: PatientScreeningCreate, db: DB, user: Actor):
    patient = get_accessible_patient(db, patient_id, user, staff_roles=staff)
    row = save_screening(db, patient, user, payload)
    db.commit()
    return row


@router.post(
    "/screenings/{screening_id}/verification", response_model=PatientScreeningRead, status_code=201
)
def verify(
    screening_id: UUID,
    payload: Verification,
    db: DB,
    user: Annotated[User, Depends(require_roles(*staff))],
):
    source = db.get(PatientScreening, screening_id, with_for_update=True)
    if not source:
        raise HTTPException(404, "Screening not found")
    patient = get_accessible_patient(db, source.patient_id, user, staff_roles=staff)
    if source.verified_at or db.scalar(
        select(PatientScreening.id).where(PatientScreening.source_id == source.id)
    ):
        raise HTTPException(409, "Already verified")
    if payload.corrections and not (payload.correction_notes or "").strip():
        raise HTTPException(422, "Correction notes required")
    row = save_screening(
        db,
        patient,
        user,
        payload.corrections or PatientScreeningCreate(),
        True,
        source,
        payload.correction_notes,
    )
    db.commit()
    return row


@router.get("/patients/{patient_id}/screenings", response_model=list[PatientScreeningRead])
def history(
    patient_id: UUID,
    db: DB,
    user: Actor,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    get_accessible_patient(db, patient_id, user, staff_roles=staff)
    return db.scalars(
        select(PatientScreening)
        .where(PatientScreening.patient_id == patient_id)
        .order_by(
            PatientScreening.version.desc(), PatientScreening.checked_at.desc(), PatientScreening.id
        )
        .limit(limit)
        .offset(offset)
    ).all()


@router.get("/screenings/{patient_id}", response_model=PatientScreeningRead)
def get_patient_screening(patient_id: UUID, db: DB, user: Actor):
    rows = history(patient_id, db, user, 1, 0)
    if not rows:
        raise HTTPException(404, "Screening not found")
    return rows[0]
