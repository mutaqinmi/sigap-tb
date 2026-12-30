import secrets
from datetime import datetime, timedelta, timezone
from math import ceil
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.models import (
    AuditLog,
    Cluster,
    Patient,
    Specimen,
    SpecimenEligibilityCheck,
    SpecimenStatus,
    SpecimenStorageMethod,
    User,
    Gender,
    PatientScreening,
    SpecimenCategory,
)
from core.databases.schemas import (
    SpecimenCreate,
    SpecimenEligibilityCreate,
    SpecimenRegistrationCreate,
)

WIB = timezone(timedelta(hours=7))
STORAGE_DURATIONS = {
    SpecimenStorageMethod.room_temperature: timedelta(hours=24),
    SpecimenStorageMethod.refrigerator: timedelta(days=7),
}
QR_CODE_PREFIXES = {
    SpecimenCategory.morning: "PG",
    SpecimenCategory.spot: "SW",
}
# Same unambiguous alphabet as the web label generator (no 0, O, 1, I, L)
QR_CODE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"
QR_CODE_BODY_LENGTH = 6


def generate_qr_code(
    db: Session,
    category: SpecimenCategory,
    reserved_codes: set[str] | None = None,
) -> str:
    """Generate a unique short QR code like PG-4M8T2X or SW-7K3Q9D."""
    prefix = QR_CODE_PREFIXES[category]
    for _ in range(20):
        body = "".join(
            secrets.choice(QR_CODE_ALPHABET) for _ in range(QR_CODE_BODY_LENGTH)
        )
        qr_code = f"{prefix}-{body}"
        if (reserved_codes is None or qr_code not in reserved_codes) and db.scalar(
            select(Specimen.id).where(Specimen.qr_code == qr_code)
        ) is None:
            if reserved_codes is not None:
                reserved_codes.add(qr_code)
            return qr_code
    raise HTTPException(status_code=500, detail="Unable to generate a unique specimen QR code")


def calculate_storage_deadline(
    collected_at: datetime,
    storage_method: SpecimenStorageMethod | None,
) -> datetime | None:
    if storage_method is None:
        return None
    return collected_at + STORAGE_DURATIONS[storage_method]


def create_specimen(db: Session, specimen_data: SpecimenCreate) -> Specimen:
    """Create a specimen and calculate its storage deadline."""
    patient = db.get(Patient, specimen_data.patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")

    for cluster_id in (
        specimen_data.origin_cluster_id,
        specimen_data.examining_cluster_id,
    ):
        if db.get(Cluster, cluster_id) is None:
            raise HTTPException(status_code=404, detail="Health facility not found")

    collected_at = datetime.combine(
        specimen_data.collected_date,
        specimen_data.collected_time,
        tzinfo=WIB,
    )
    if collected_at > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=422,
            detail="Specimen collection time cannot be in the future",
        )
    specimen_id = uuid4()
    specimen = Specimen(
        id=specimen_id,
        qr_code=generate_qr_code(db, specimen_data.category),
        patient_id=specimen_data.patient_id,
        test_method=specimen_data.test_method,
        collected_at=collected_at,
        storage_method=specimen_data.storage_method,
        storage_deadline_at=calculate_storage_deadline(
            collected_at, specimen_data.storage_method
        ),
        origin_cluster_id=specimen_data.origin_cluster_id,
        examining_cluster_id=specimen_data.examining_cluster_id,
        notes=specimen_data.notes,
        category=specimen_data.category,
    )
    db.add(specimen)
    db.commit()
    db.refresh(specimen)
    return specimen


def get_specimen(db: Session, qr_code: str) -> Specimen:
    """Get one specimen by its QR code. Raises HTTPException if not found or deleted."""
    specimen = db.scalars(
        select(Specimen).where(
            Specimen.qr_code == qr_code,
            Specimen.deleted_at.is_(None),
        )
    ).first()
    if specimen is None:
        raise HTTPException(status_code=404, detail="Specimen not found")
    return specimen


def register_patient_and_specimens(
    db: Session,
    payload: SpecimenRegistrationCreate,
    lab_user: User,
) -> dict:
    cluster_id = lab_user.cluster_id
    if cluster_id is None:
        raise HTTPException(status_code=403, detail="Laboran facility is not configured")

    patient_data = payload.patient
    gender_value = patient_data.gender.strip().upper()
    if gender_value not in {"L", "P"}:
        raise HTTPException(status_code=422, detail="Gender must be L or P")

    origin_cluster = db.get(Cluster, payload.origin_cluster_id)
    examining_cluster = db.get(Cluster, payload.examining_cluster_id)
    if origin_cluster is None or examining_cluster is None:
        raise HTTPException(status_code=404, detail="Health facility not found")
    if payload.examining_cluster_id != cluster_id:
        raise HTTPException(
            status_code=403,
            detail="Examining facility must match the authenticated Laboran facility",
        )

    patient = None
    if patient_data.patient_id is not None:
        patient = db.get(Patient, patient_data.patient_id)
        if patient is None or patient.deleted_at is not None:
            raise HTTPException(status_code=404, detail="Patient not found")
        patient.name = patient_data.name
        patient.gender = Gender(gender_value)
        patient.date_of_birth = patient_data.date_of_birth
        patient.phone_number = patient_data.phone_number
        if patient_data.medical_record_number:
            patient.medical_record_number = patient_data.medical_record_number
    else:
        if not patient_data.name.strip():
            raise HTTPException(status_code=422, detail="Patient name is required")
        if not patient_data.phone_number.strip():
            raise HTTPException(status_code=422, detail="Patient phone number is required")
        if patient_data.medical_record_number:
            existing_patient = db.scalars(
                select(Patient).where(
                    Patient.medical_record_number == patient_data.medical_record_number,
                    Patient.deleted_at.is_(None),
                )
            ).first()
            if existing_patient is not None:
                raise HTTPException(
                    status_code=409,
                    detail="Medical record number already exists; provide patient_id",
                )
        patient = Patient(
            id=uuid4(),
            cluster_id=cluster_id,
            medical_record_number=patient_data.medical_record_number,
            name=patient_data.name.strip(),
            gender=Gender(gender_value),
            date_of_birth=patient_data.date_of_birth,
            phone_number=patient_data.phone_number.strip(),
        )
        db.add(patient)
        db.flush()

    screening = PatientScreening(
        patient_id=patient.id,
        diabetes_mellitus=payload.screening.diabetes_mellitus,
        hiv_status=payload.screening.hiv_status,
        smoking=payload.screening.smoking,
        passive_smoking=payload.screening.passive_smoking,
        previous_tb_treatment=payload.screening.previous_tb_treatment,
        last_tb_medication_date=payload.screening.last_tb_medication_date,
        recent_complaints=payload.screening.recent_complaints,
        checked_by_id=lab_user.id,
    )
    db.add(screening)
    db.flush()

    categories = list(dict.fromkeys(payload.categories))
    if not categories:
        raise HTTPException(status_code=422, detail="At least one specimen category is required")
    if len(categories) > 2:
        raise HTTPException(status_code=422, detail="Maximum two specimen categories are allowed")

    collected_at = datetime.combine(
        payload.collected_date,
        payload.collected_time,
        tzinfo=WIB,
    )
    if collected_at > datetime.now(timezone.utc):
        raise HTTPException(status_code=422, detail="Specimen collection time cannot be in the future")

    specimens = []
    reserved_codes: set[str] = set()
    for category in categories:
        specimen_id = uuid4()
        specimen = Specimen(
            id=specimen_id,
            qr_code=generate_qr_code(db, category, reserved_codes),
            patient_id=patient.id,
            origin_cluster_id=payload.origin_cluster_id,
            examining_cluster_id=payload.examining_cluster_id,
            created_by_id=lab_user.id,
            status=SpecimenStatus.collected,
            collected_at=collected_at,
            test_method=payload.test_method,
            storage_method=payload.storage_method,
            storage_deadline_at=calculate_storage_deadline(
                collected_at,
                payload.storage_method,
            ),
            category=category,
            notes=payload.notes,
        )
        db.add(specimen)
        specimens.append(specimen)

    db.commit()
    db.refresh(patient)
    db.refresh(screening)
    for specimen in specimens:
        db.refresh(specimen)
    return {
        "patient": {
            "id": str(patient.id),
            "name": patient.name,
            "gender": patient.gender.value,
            "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
            "phone_number": patient.phone_number,
            "medical_record_number": patient.medical_record_number,
        },
        "screening": {
            "id": str(screening.id),
            "patient_id": str(screening.patient_id),
            "diabetes_mellitus": screening.diabetes_mellitus,
            "hiv_status": screening.hiv_status,
            "smoking": screening.smoking,
            "passive_smoking": screening.passive_smoking,
            "previous_tb_treatment": screening.previous_tb_treatment,
            "last_tb_medication_date": screening.last_tb_medication_date,
            "recent_complaints": screening.recent_complaints,
            "checked_at": screening.checked_at,
        },
        "specimens": specimens,
    }


def list_lab_specimens(db: Session, cluster_id: UUID) -> list[Specimen]:
    return list(
        db.scalars(
            select(Specimen)
            .where(
                Specimen.examining_cluster_id == cluster_id,
                Specimen.deleted_at.is_(None),
            )
            .order_by(Specimen.storage_deadline_at.asc().nulls_last())
        )
    )


def get_specimen_eligibility(specimen: Specimen) -> dict:
    deadline = specimen.storage_deadline_at or calculate_storage_deadline(
        specimen.collected_at, specimen.storage_method
    )
    now = datetime.now(timezone.utc)
    expired = None if deadline is None else now >= deadline
    remaining_seconds = (
        max(0, ceil((deadline - now).total_seconds()))
        if deadline is not None
        else None
    )
    return {
        "specimen": specimen,
        "is_expired": expired,
        "remaining_seconds": remaining_seconds,
    }


def record_specimen_eligibility(
    db: Session,
    specimen: Specimen,
    check_data: SpecimenEligibilityCreate,
    checked_by: User,
) -> SpecimenEligibilityCheck:
    deadline = specimen.storage_deadline_at or calculate_storage_deadline(
        specimen.collected_at, specimen.storage_method
    )
    if deadline is None:
        raise HTTPException(
            status_code=409,
            detail="Storage method is required to determine specimen shelf life",
        )

    checked_at = datetime.now(timezone.utc)
    if specimen.collected_at > checked_at:
        raise HTTPException(
            status_code=409,
            detail="Specimen collection time is in the future",
        )
    if specimen.status in {SpecimenStatus.tested, SpecimenStatus.completed}:
        raise HTTPException(
            status_code=409,
            detail="Specimen eligibility cannot be changed after testing",
        )
    expired = checked_at >= deadline
    eligible = check_data.eligible and not expired
    rejection_reason = check_data.rejection_reason
    if expired and check_data.eligible:
        rejection_reason = "Batas simpan spesimen telah terlewati."
    elif not eligible and not (rejection_reason or "").strip():
        if expired:
            rejection_reason = "Batas simpan spesimen telah terlewati."
        else:
            raise HTTPException(
                status_code=422,
                detail="Rejection reason is required for an ineligible specimen",
            )

    check = SpecimenEligibilityCheck(
        specimen_id=specimen.id,
        eligible=eligible,
        rejection_reason=rejection_reason,
        checked_by_id=checked_by.id,
        checked_at=checked_at,
    )
    old_status = specimen.status.value
    old_lab_received_at = (
        specimen.lab_received_at.isoformat() if specimen.lab_received_at else None
    )
    specimen.status = SpecimenStatus.eligible if eligible else SpecimenStatus.ineligible
    if specimen.lab_received_at is None:
        specimen.lab_received_at = checked_at
        specimen.received_by_id = checked_by.id
    db.add(check)
    db.add(
        AuditLog(
            user_id=checked_by.id,
            action="eligibility_checked",
            table_name="specimens",
            record_id=str(specimen.id),
            old_data={
                "status": old_status,
                "lab_received_at": old_lab_received_at,
            },
            new_data={
                "status": specimen.status.value,
                "eligible": eligible,
                "rejection_reason": rejection_reason,
                "storage_deadline_at": deadline.isoformat(),
                "lab_received_at": specimen.lab_received_at.isoformat(),
            },
        )
    )
    db.commit()
    db.refresh(check)
    return check
