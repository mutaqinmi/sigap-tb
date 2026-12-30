from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi import status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import (
    Cluster,
    MycobacteriumTuberculosisIndication,
    Patient,
    ReportStatus,
    TestReport,
    TestResult,
    User,
    UserRole,
)
from core.databases.schemas import PatientCreate, PatientListItem, PatientRead, PatientUpdate
from core.services.auth import current_user

router = APIRouter(
    prefix="/patients",
    tags=["patients"],
    dependencies=[Depends(current_user)],
)

LIST_ROLES = {
    UserRole.admin,
    UserRole.doctor,
    UserRole.tb_programmer,
}
WRITE_ROLES = {UserRole.admin, UserRole.tb_programmer}


def require_role(user: User, roles: set[UserRole]) -> None:
    if user.role not in roles:
        raise HTTPException(status_code=403, detail="Insufficient role")


def scoped_patient(db: Session, patient_id: UUID, user: User) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.role != UserRole.admin:
        if user.cluster_id is None or patient.cluster_id != user.cluster_id:
            raise HTTPException(status_code=404, detail="Patient not found")
    return patient


def check_identifiers(
    db: Session,
    *,
    national_id: str | None,
    medical_record_number: str | None,
    exclude_patient_id: UUID | None = None,
) -> None:
    for field, value in (
        ("national_id", national_id),
        ("medical_record_number", medical_record_number),
    ):
        if value is None:
            continue
        stmt = select(Patient.id).where(getattr(Patient, field) == value)
        if exclude_patient_id is not None:
            stmt = stmt.where(Patient.id != exclude_patient_id)
        if db.scalar(stmt) is not None:
            label = "NIK" if field == "national_id" else "Medical record number"
            raise HTTPException(status_code=409, detail=f"{label} is already registered")


def commit_patient(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Patient NIK or medical record number is already registered",
        ) from exc


@router.get("", response_model=list[PatientListItem])
def list_patients(
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> list[PatientListItem]:
    require_role(user, LIST_ROLES)

    stmt = select(Patient).where(Patient.deleted_at.is_(None))
    if user.role != UserRole.admin:
        if user.cluster_id is None:
            raise HTTPException(
                status_code=403,
                detail="User facility is not configured",
            )
        stmt = stmt.where(Patient.cluster_id == user.cluster_id)

    patients = db.scalars(stmt.order_by(Patient.name, Patient.id)).all()
    patient_ids = [patient.id for patient in patients]
    if patient_ids:
        indicated_ids = set(
            db.scalars(
                select(TestResult.patient_id)
                .where(
                    TestResult.patient_id.in_(patient_ids),
                    TestResult.mycobacterium_tuberculosis_indication
                    == MycobacteriumTuberculosisIndication.detected,
                )
                .distinct()
            ).all()
        )
        patients_with_results = set(
            db.scalars(
                select(TestReport.patient_id)
                .where(
                    TestReport.patient_id.in_(patient_ids),
                    TestReport.status == ReportStatus.final,
                )
                .distinct()
            ).all()
        )
    else:
        indicated_ids = set()
        patients_with_results = set()

    return [
        PatientListItem(
            id=patient.id,
            code=patient.medical_record_number or str(patient.id),
            medical_record_number=patient.medical_record_number,
            national_id=patient.national_id,
            name=patient.name,
            gender=patient.gender.value if patient.gender else None,
            date_of_birth=patient.date_of_birth,
            phone_number=patient.phone_number,
            stage="terindikasi" if patient.id in indicated_ids else "terduga",
            has_result=patient.id in patients_with_results,
        )
        for patient in patients
    ]


@router.post("", response_model=PatientRead, status_code=status.HTTP_201_CREATED)
def create_patient(
    payload: PatientCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Patient:
    require_role(user, WRITE_ROLES)
    if user.role == UserRole.admin:
        cluster_id = payload.cluster_id
        if cluster_id is None or db.get(Cluster, cluster_id) is None:
            raise HTTPException(status_code=422, detail="Valid cluster_id is required")
    else:
        if user.cluster_id is None:
            raise HTTPException(
                status_code=403,
                detail="User facility is not configured",
            )
        if payload.cluster_id is not None and payload.cluster_id != user.cluster_id:
            raise HTTPException(status_code=403, detail="Cannot create patient in another facility")
        cluster_id = user.cluster_id

    check_identifiers(
        db,
        national_id=payload.national_id,
        medical_record_number=payload.medical_record_number,
    )
    patient = Patient(
        id=uuid4(),
        cluster_id=cluster_id,
        name=payload.name,
        national_id=payload.national_id,
        medical_record_number=payload.medical_record_number,
        gender=payload.gender,
        date_of_birth=payload.date_of_birth,
        phone_number=payload.phone_number,
        address=payload.address,
    )
    db.add(patient)
    commit_patient(db)
    db.refresh(patient)
    return patient


@router.get("/{patient_id}", response_model=PatientRead)
def get_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Patient:
    require_role(user, LIST_ROLES)
    return scoped_patient(db, patient_id, user)


@router.patch("/{patient_id}", response_model=PatientRead)
def update_patient(
    patient_id: UUID,
    payload: PatientUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Patient:
    require_role(user, WRITE_ROLES)
    patient = scoped_patient(db, patient_id, user)
    updates = payload.model_dump(exclude_unset=True)
    check_identifiers(
        db,
        national_id=updates.get("national_id", patient.national_id),
        medical_record_number=updates.get(
            "medical_record_number", patient.medical_record_number
        ),
        exclude_patient_id=patient.id,
    )
    for field, value in updates.items():
        setattr(patient, field, value)
    commit_patient(db)
    db.refresh(patient)
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> None:
    require_role(user, WRITE_ROLES)
    patient = scoped_patient(db, patient_id, user)
    patient.deleted_at = datetime.now(timezone.utc)
    commit_patient(db)
