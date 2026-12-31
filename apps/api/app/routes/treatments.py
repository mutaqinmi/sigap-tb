from datetime import UTC, date, datetime, time
from typing import Annotated, Literal
from uuid import UUID

from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.workflows import Medication, Prescription, Treatment
from core.databases.schemas import Version
from core.services.auth import require_roles
from core.services.events import audit
from core.services.patient_access import get_accessible_patient
from core.services.treatment import generate_doses, retire_future
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(tags=["treatment"])
staff = (UserRole.doctor, UserRole.tb_programmer)
DB = Annotated[Session, Depends(get_db)]
Doctor = Annotated[User, Depends(require_roles(UserRole.doctor))]
Reader = Annotated[User, Depends(require_roles(*staff, UserRole.patient, UserRole.caregiver))]
Text = Annotated[str, Field(min_length=1, max_length=150)]


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    decision_reference: Text
    start_date: date
    phase: Text
    clinical_status: Text | None = None


class Episode(BaseModel):
    id: UUID
    patient_id: UUID
    doctor_id: UUID
    decision_reference: str
    start_date: date
    phase: str
    end_date: date | None
    status: str
    outcome: str | None
    version: int


class Change(Version):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    phase: Text | None = None
    status: Literal["active", "completed", "stopped"] = "active"
    end_date: date | None = None
    outcome: Text | None = None


class Drug(BaseModel):
    id: UUID
    name: str


class Regimen(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")
    medication_id: UUID
    dose: Annotated[str, Field(min_length=1, max_length=65)]
    unit: Annotated[str, Field(min_length=1, max_length=30)]
    times: list[time] = Field(
        min_length=1, max_length=12, description="Daily administration times in Asia/Jakarta"
    )
    start_date: date
    end_date: date
    meal_relation: Text | None = None

    @model_validator(mode="after")
    def local_times(self):
        if any(t.tzinfo for t in self.times) or len(set(self.times)) != len(self.times):
            raise ValueError("Distinct local times required")
        return self

    def fields(self):
        return dict(self.model_dump(), times=[t.isoformat() for t in self.times])


class Revision(Version):
    prescription: Regimen


class Rx(Regimen):
    id: UUID
    treatment_id: UUID
    doctor_id: UUID
    discontinued_at: datetime | None
    version: int


def episode_for(db, user, tid, lock=False):
    row = db.get(Treatment, tid, with_for_update=lock)
    if not row:
        raise HTTPException(404, "Treatment not found")
    get_accessible_patient(db, row.patient_id, user, staff_roles=staff)
    if lock and row.status != "active":
        raise HTTPException(409, "Treatment closed")
    return row


@router.get("/patients/{patient_id}/treatments", response_model=list[Episode])
def episodes(patient_id: UUID, db: DB, user: Reader):
    get_accessible_patient(db, patient_id, user, staff_roles=staff)
    return db.scalars(
        select(Treatment)
        .where(Treatment.patient_id == patient_id)
        .order_by(Treatment.start_date.desc(), Treatment.id)
    ).all()


@router.post("/patients/{patient_id}/treatments", response_model=Episode, status_code=201)
def start(patient_id: UUID, payload: Start, db: DB, user: Doctor):
    patient = get_accessible_patient(db, patient_id, user, staff_roles=staff)
    if payload.clinical_status:
        patient.clinical_status = payload.clinical_status
    episode = Treatment(
        patient_id=patient_id, doctor_id=user.id, **payload.model_dump(exclude={"clinical_status"})
    )
    db.add(episode)
    db.flush()
    audit(db, user, episode, "started")
    db.commit()
    return episode


@router.patch("/treatments/{treatment_id}", response_model=Episode)
def change(treatment_id: UUID, payload: Change, db: DB, user: Doctor):
    row = episode_for(db, user, treatment_id, True)
    if payload.expected_version != row.version:
        raise HTTPException(409, "Stale version")
    if payload.status != "active":
        if not payload.outcome or not payload.end_date or payload.end_date < row.start_date:
            raise HTTPException(422, "Valid end date and outcome required")
        for rx in db.scalars(
            select(Prescription)
            .where(Prescription.treatment_id == row.id, Prescription.discontinued_at.is_(None))
            .with_for_update()
        ):
            stop(db, user, rx)
    elif payload.end_date or payload.outcome or not payload.phase:
        raise HTTPException(422, "Phase required for active treatment")
    row.phase = payload.phase or row.phase
    row.status = payload.status
    row.outcome = payload.outcome
    row.end_date = payload.end_date
    row.version += 1
    audit(
        db,
        user,
        row,
        "treatment_updated",
        version=row.version,
        status=row.status,
        phase=row.phase,
        outcome=row.outcome,
    )
    db.commit()
    return row


@router.get("/medications", response_model=list[Drug])
def catalog(
    db: DB, user: Reader, limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0)
):
    return db.scalars(
        select(Medication).order_by(Medication.name).limit(limit).offset(offset)
    ).all()


@router.get("/treatments/{treatment_id}/prescriptions", response_model=list[Rx])
def prescriptions(treatment_id: UUID, db: DB, user: Reader):
    episode_for(db, user, treatment_id)
    return db.scalars(
        select(Prescription)
        .where(Prescription.treatment_id == treatment_id)
        .order_by(Prescription.created_at.desc())
    ).all()


@router.post("/treatments/{treatment_id}/prescriptions", response_model=Rx, status_code=201)
def prescribe(treatment_id: UUID, payload: Regimen, db: DB, user: Doctor):
    episode = episode_for(db, user, treatment_id, True)
    if not db.get(Medication, payload.medication_id):
        raise HTTPException(404, "Medication not found")
    rx = Prescription(treatment_id=treatment_id, doctor_id=user.id, **payload.fields())
    db.add(rx)
    db.flush()
    generate_doses(db, rx, episode)
    audit(db, user, rx, "prescribed", version=rx.version)
    db.commit()
    return rx


def locked_rx(db, user, pid, version):
    tid = db.scalar(select(Prescription.treatment_id).where(Prescription.id == pid))
    if not tid:
        raise HTTPException(404, "Prescription not found")
    episode = episode_for(db, user, tid, True)
    rx = db.get(Prescription, pid, with_for_update=True)
    if rx.discontinued_at or rx.version != version:
        raise HTTPException(409, "Stale or inactive prescription")
    return rx, episode


@router.patch("/prescriptions/{prescription_id}", response_model=Rx)
def revise(prescription_id: UUID, payload: Revision, db: DB, user: Doctor):
    rx, episode = locked_rx(db, user, prescription_id, payload.expected_version)
    audit(
        db,
        user,
        rx,
        "revised",
        previous=Rx.model_validate(rx, from_attributes=True).model_dump(mode="json"),
    )
    retire_future(db, rx)
    if not db.get(Medication, payload.prescription.medication_id):
        raise HTTPException(404, "Medication not found")
    for k, v in payload.prescription.fields().items():
        setattr(rx, k, v)
    rx.doctor_id = user.id
    rx.version += 1
    generate_doses(db, rx, episode, True)
    db.commit()
    return rx


def stop(db, user, rx):
    retire_future(db, rx)
    rx.discontinued_at = datetime.now(UTC)
    rx.version += 1
    audit(db, user, rx, "discontinued", version=rx.version)


@router.post("/prescriptions/{prescription_id}/discontinue", response_model=Rx)
def discontinue(prescription_id: UUID, payload: Version, db: DB, user: Doctor):
    rx, _ = locked_rx(db, user, prescription_id, payload.expected_version)
    stop(db, user, rx)
    db.commit()
    return rx
