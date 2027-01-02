from datetime import datetime, timezone
from uuid import UUID, uuid4

from core.databases.engine import get_db
from core.databases.models import (
    Patient,
    PatientCaregiver,
    ReportStatus,
    TestReport,
    User,
    UserRole,
)
from core.databases.schemas import (
    PatientCaregiverCreate,
    PatientCreate,
    PatientListItem,
    PatientRead,
    PatientUpdate,
)
from core.services.auth import current_user
from core.services.events import audit
from core.services.patient_access import get_accessible_patient
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/patients",
    tags=["patients"],
    dependencies=[Depends(current_user)],
)

LIST_ROLES = {
    UserRole.lab_technician,
    UserRole.doctor,
    UserRole.tb_programmer,
}
WRITE_ROLES = {UserRole.doctor, UserRole.tb_programmer}


def require_role(user: User, roles: set[UserRole]) -> None:
    if user.role not in roles:
        raise HTTPException(status_code=403, detail="Insufficient role")


def scoped_patient(db: Session, patient_id: UUID, user: User) -> Patient:
    patient = db.get(Patient, patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")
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
    unlinked: bool = False,
    search: str = "",
    clinical_status: str | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> list[PatientListItem]:
    require_role(user, LIST_ROLES)

    stmt = select(Patient).where(Patient.deleted_at.is_(None))
    if user.cluster_id is None:
        raise HTTPException(403, "Facility required")
    stmt = stmt.where(Patient.cluster_id == user.cluster_id)
    if unlinked:
        require_role(user, {UserRole.tb_programmer})
        stmt = stmt.where(Patient.user_id.is_(None))
    if search:
        stmt = stmt.where(
            Patient.name.icontains(search, autoescape=True)
            | Patient.code.icontains(search, autoescape=True)
            | Patient.medical_record_number.icontains(search, autoescape=True)
        )
    if clinical_status:
        stmt = stmt.where(Patient.clinical_status == clinical_status)
    patients = db.scalars(stmt.order_by(Patient.name, Patient.id).limit(limit).offset(offset)).all()
    patient_ids = [patient.id for patient in patients]
    if patient_ids:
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
        patients_with_results = set()

    return [
        PatientListItem(
            id=patient.id,
            code=patient.code,
            medical_record_number=patient.medical_record_number,
            clinical_status=patient.clinical_status,
            name=patient.name,
            gender=patient.gender.value if patient.gender else None,
            date_of_birth=patient.date_of_birth,
            phone_number=patient.phone_number,
            stage=patient.stage,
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
    require_role(user, {UserRole.tb_programmer})
    if not user.cluster_id or payload.cluster_id not in (None, user.cluster_id):
        raise HTTPException(403, "Invalid patient facility")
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
        email=payload.email,
        national_id=payload.national_id,
        medical_record_number=payload.medical_record_number,
        gender=payload.gender,
        date_of_birth=payload.date_of_birth,
        phone_number=payload.phone_number,
        address=payload.address,
    )
    db.add(patient)
    audit(db, user, patient, "patient_saved")
    commit_patient(db)
    db.refresh(patient)
    return patient


@router.get("/{patient_id}", response_model=PatientRead)
def get_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> PatientRead:
    patient = get_accessible_patient(db, patient_id, user, staff_roles=tuple(LIST_ROLES))
    data = PatientRead.model_validate(patient)
    if user.role in (UserRole.caregiver, UserRole.lab_technician):
        data.national_id = data.address = data.email = data.user_id = None
    return data


@router.post("/{patient_id}/indicate", response_model=PatientRead)
def mark_indicated(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> Patient:
    require_role(user, {UserRole.tb_programmer})
    if not user.cluster_id:
        raise HTTPException(403, "Facility required")
    patient = db.scalar(
        select(Patient)
        .where(
            Patient.id == patient_id,
            Patient.cluster_id == user.cluster_id,
            Patient.deleted_at.is_(None),
        )
        .with_for_update()
    )
    if not patient:
        raise HTTPException(404, "Patient not found")
    if patient.stage == "terduga":
        patient.stage = "terindikasi"
        audit(db, user, patient, "patient_marked_indicated", stage=patient.stage)
        db.commit()
    return patient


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
        medical_record_number=updates.get("medical_record_number", patient.medical_record_number),
        exclude_patient_id=patient.id,
    )
    for field, value in updates.items():
        setattr(patient, field, value)
    audit(db, user, patient, "patient_saved")
    commit_patient(db)
    db.refresh(patient)
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_patient(
    patient_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> None:
    require_role(user, {UserRole.tb_programmer})
    patient = scoped_patient(db, patient_id, user)
    patient.deleted_at = datetime.now(timezone.utc)
    audit(db, user, patient, "patient_archived")
    commit_patient(db)


@router.get("/{patient_id}/caregivers")
def caregivers(
    patient_id: UUID, db: Session = Depends(get_db), user: User = Depends(current_user)
) -> list[UUID]:
    get_accessible_patient(db, patient_id, user, staff_roles=tuple(WRITE_ROLES))
    stmt = select(PatientCaregiver.caregiver_user_id).where(
        PatientCaregiver.patient_id == patient_id
    )
    if user.role == UserRole.caregiver:
        stmt = stmt.where(PatientCaregiver.caregiver_user_id == user.id)
    return list(db.scalars(stmt))


@router.post("/{patient_id}/caregivers", status_code=201)
def link(
    patient_id: UUID,
    payload: PatientCaregiverCreate,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
) -> PatientCaregiverCreate:
    require_role(user, WRITE_ROLES)
    patient = scoped_patient(db, patient_id, user)
    caregiver = db.get(User, payload.caregiver_user_id)
    if (
        not caregiver
        or caregiver.role != UserRole.caregiver
        or not caregiver.is_active
        or caregiver.deleted_at
        or not caregiver.is_caregiver
        or caregiver.cluster_id != patient.cluster_id
    ):
        raise HTTPException(404, "Caregiver not found")
    db.add(
        PatientCaregiver(
            patient_id=patient_id, caregiver_user_id=caregiver.id, assigned_by_id=user.id
        )
    )
    audit(db, user, patient, "caregiver_linked", caregiver=str(caregiver.id))
    db.commit()
    return payload


@router.delete("/{patient_id}/caregivers/{caregiver_user_id}", status_code=204)
def unlink(
    patient_id: UUID,
    caregiver_user_id: UUID,
    db: Session = Depends(get_db),
    user: User = Depends(current_user),
):
    require_role(user, WRITE_ROLES)
    patient = scoped_patient(db, patient_id, user)
    link = db.get(PatientCaregiver, (patient_id, caregiver_user_id))
    if not link:
        raise HTTPException(404, "Link not found")
    db.delete(link)
    audit(db, user, patient, "caregiver_unlinked", caregiver=str(caregiver_user_id))
    db.commit()
