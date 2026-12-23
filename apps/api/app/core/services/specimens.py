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
)
from core.databases.schemas import SpecimenCreate, SpecimenEligibilityCreate

WIB = timezone(timedelta(hours=7))
STORAGE_DURATIONS = {
    SpecimenStorageMethod.room_temperature: timedelta(hours=24),
    SpecimenStorageMethod.refrigerator: timedelta(days=7),
}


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
        qr_code=f"SIGAP-TB:SPUTUM:{specimen_id}",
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
    )
    db.add(specimen)
    db.commit()
    db.refresh(specimen)
    return specimen


def get_specimen(db: Session, specimen_id: UUID) -> Specimen:
    """Get one specimen by its ID. Raises HTTPException if not found or deleted."""
    specimen = db.get(Specimen, specimen_id)
    if specimen is None or specimen.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Specimen not found")
    return specimen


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
