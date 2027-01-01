import secrets
from datetime import datetime, timedelta, timezone
from math import ceil
from uuid import UUID, uuid4

from core.databases.models import (
    AuditLog,
    Cluster,
    Patient,
    PatientScreening,
    Specimen,
    SpecimenCategory,
    SpecimenEligibilityCheck,
    SpecimenStatus,
    SpecimenStorageMethod,
    User,
)
from core.databases.models.patients import RegistrationKey
from core.databases.schemas import (
    ExistingPatient,
    SpecimenCreate,
    SpecimenEligibilityCreate,
    SpecimenRegistrationCreate,
)
from core.services.events import audit
from core.services.screening import save_screening
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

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
        body = "".join(secrets.choice(QR_CODE_ALPHABET) for _ in range(QR_CODE_BODY_LENGTH))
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


def create_specimen(
    db: Session, specimen_data: SpecimenCreate, user: User, screening_id=None
) -> Specimen:
    """Create a specimen and calculate its storage deadline."""
    patient = db.get(Patient, specimen_data.patient_id)
    if patient is None or patient.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Patient not found")

    if (
        not user.cluster_id
        or patient.cluster_id != user.cluster_id
        or specimen_data.origin_cluster_id != user.cluster_id
    ):
        raise HTTPException(404, "Patient or facility not found")
    facility = db.get(Cluster, specimen_data.examining_cluster_id)
    if not facility or not db.get(Cluster, specimen_data.origin_cluster_id):
        raise HTTPException(404, "Health facility not found")

    if (
        facility.supported_methods is not None
        and specimen_data.test_method.value not in facility.supported_methods
    ):
        raise HTTPException(422, "Unsupported facility method")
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
        created_by_id=user.id,
        screening_id=screening_id,
        examination_period=specimen_data.examination_period,
        qr_code=generate_qr_code(db, specimen_data.category),
        patient_id=specimen_data.patient_id,
        test_method=specimen_data.test_method,
        collected_at=collected_at,
        storage_method=specimen_data.storage_method,
        storage_deadline_at=calculate_storage_deadline(collected_at, specimen_data.storage_method),
        origin_cluster_id=specimen_data.origin_cluster_id,
        examining_cluster_id=specimen_data.examining_cluster_id,
        notes=specimen_data.notes,
        category=specimen_data.category,
    )
    db.add(specimen)
    db.flush()
    audit(db, user, specimen, "collected", status=specimen.status.value)
    return specimen


def get_specimen(db, identifier, user, lock=False, *, tracking=False):
    try:
        identifier = UUID(str(identifier))
    except ValueError:
        pass
    condition = (
        Specimen.id == identifier
        if isinstance(identifier, UUID)
        else Specimen.qr_code == identifier
    )
    scope = Specimen.examining_cluster_id == user.cluster_id
    if tracking and not lock:
        scope |= Specimen.origin_cluster_id == user.cluster_id
    stmt = select(Specimen).where(condition, Specimen.deleted_at.is_(None), scope)
    specimen = db.scalar(stmt.with_for_update() if lock else stmt)
    if not specimen or not user.cluster_id:
        raise HTTPException(404, "Specimen not found")
    return specimen


def register_patient_and_specimens(
    db: Session, payload: SpecimenRegistrationCreate, lab_user: User, key: str
):
    cluster = lab_user.cluster_id
    if not cluster:
        raise HTTPException(403, "Facility required")
    db.add(RegistrationKey(user_id=lab_user.id, key=key))
    db.flush()
    if isinstance(payload.patient, ExistingPatient):
        patient = db.get(Patient, payload.patient.patient_id)
        if not patient or patient.deleted_at or patient.cluster_id != cluster:
            raise HTTPException(404, "Patient not found")
    else:
        if payload.patient.cluster_id not in (None, cluster):
            raise HTTPException(403, "Invalid facility")
        patient = Patient(**payload.patient.model_dump(exclude={"cluster_id"}), cluster_id=cluster)
        db.add(patient)
        db.flush()
    if payload.screening_id:
        screening = db.get(PatientScreening, payload.screening_id)
        if not screening or screening.patient_id != patient.id or not screening.verified_at:
            raise HTTPException(409, "Verified screening required")
    else:
        screening = save_screening(db, patient, lab_user, payload.screening, True)
    specimens = [
        create_specimen(
            db, SpecimenCreate(patient_id=patient.id, **item.model_dump()), lab_user, screening.id
        )
        for item in payload.specimens
    ]
    db.commit()
    return {"patient": patient, "screening": screening, "specimens": specimens}


def get_specimen_eligibility(specimen: Specimen) -> dict:
    deadline = specimen.storage_deadline_at or calculate_storage_deadline(
        specimen.collected_at, specimen.storage_method
    )
    now = datetime.now(timezone.utc)
    expired = None if deadline is None else now >= deadline
    remaining_seconds = (
        max(0, ceil((deadline - now).total_seconds())) if deadline is not None else None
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
    if specimen.status != SpecimenStatus.received:
        raise HTTPException(
            status_code=409,
            detail="Receipt required before eligibility",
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
        **check_data.model_dump(exclude={"eligible", "rejection_reason"}),
        rejection_reason=rejection_reason,
        checked_by_id=checked_by.id,
        checked_at=checked_at,
    )
    old_status = specimen.status.value
    old_lab_received_at = specimen.lab_received_at.isoformat() if specimen.lab_received_at else None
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
                "cluster_id": str(checked_by.cluster_id),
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
