from uuid import UUID

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.databases.engine import get_db
from core.databases.models import (
    Complaint,
    ComplaintStatus,
    ComplaintTriageLevel,
    Patient,
    User,
    UserRole,
)
from core.databases.schemas import (
    ComplaintCreate,
    ComplaintEscalationCreate,
    ComplaintFollowUpCreate,
    ComplaintTriageCreate,
)
from core.services.auth import current_user, require_roles
from core.services.patient_access import get_accessible_patient

router = APIRouter(
    prefix="/complaints",
    tags=["complaints"],
    dependencies=[Depends(current_user)],
)


def get_complaint_for_user(
    db: Session,
    complaint_id: UUID,
    user: User,
) -> tuple[Complaint, Patient]:
    complaint = db.get(Complaint, complaint_id)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")
    patient = db.get(Patient, complaint.patient_id)
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if user.cluster_id is not None and patient.cluster_id != user.cluster_id:
        raise HTTPException(status_code=404, detail="Complaint not found")
    return complaint, patient


def serialize_complaint(item: Complaint, patient: Patient | None = None) -> dict:
    return {
        "id": str(item.id),
        "patient_id": str(item.patient_id),
        "patient_name": patient.name if patient is not None else None,
        "national_id": patient.national_id if patient is not None else None,
        "content": item.content,
        "status": item.status.value,
        "triage_level": item.triage_level.value if item.triage_level else None,
        "triage_notes": item.triage_notes,
        "triaged_at": item.triaged_at.isoformat() if item.triaged_at else None,
        "escalation_destination": item.escalation_destination,
        "escalation_reason": item.escalation_reason,
        "escalated_at": item.escalated_at.isoformat() if item.escalated_at else None,
        "follow_up_notes": item.follow_up_notes,
        "follow_up_at": item.follow_up_at.isoformat() if item.follow_up_at else None,
        "read_by_doctor_at": item.read_by_doctor_at.isoformat() if item.read_by_doctor_at else None,
        "created_at": item.created_at.isoformat(),
        "updated_at": item.updated_at.isoformat(),
    }


@router.post(
    "",
    dependencies=[Depends(require_roles(UserRole.patient, UserRole.caregiver))],
)
def submit_complaint(
    payload: ComplaintCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    patient = get_accessible_patient(db, payload.patient_id, user)
    complaint = Complaint(
        patient_id=patient.id,
        content=payload.content,
        status=ComplaintStatus.new,
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint, patient)


@router.get(
    "",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def list_complaints(
    patient_id: UUID | None = None,
    status: ComplaintStatus | None = None,
    triage_level: ComplaintTriageLevel | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> list[dict]:
    stmt = select(Complaint).join(Patient, Patient.id == Complaint.patient_id)
    if patient_id is not None:
        stmt = stmt.where(Complaint.patient_id == patient_id)
    if status is not None:
        stmt = stmt.where(Complaint.status == status)
    if triage_level is not None:
        stmt = stmt.where(Complaint.triage_level == triage_level)
    if user.cluster_id is not None:
        stmt = stmt.where(Patient.cluster_id == user.cluster_id)
    stmt = stmt.order_by(Complaint.created_at.desc())
    complaints = db.scalars(stmt).all()
    return [
        serialize_complaint(item, db.get(Patient, item.patient_id))
        for item in complaints
    ]


@router.post(
    "/{complaint_id}/triage",
    dependencies=[Depends(require_roles(UserRole.tb_programmer))],
)
def triage_complaint(
    complaint_id: UUID,
    payload: ComplaintTriageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user)
    complaint.triage_level = payload.triage_level
    complaint.triage_notes = payload.notes.strip() if payload.notes else None
    complaint.triage_by_id = user.id
    complaint.triaged_at = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.triaged
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)


@router.post(
    "/{complaint_id}/escalation",
    dependencies=[Depends(require_roles(UserRole.tb_programmer))],
)
def escalate_complaint(
    complaint_id: UUID,
    payload: ComplaintEscalationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user)
    complaint.escalation_destination = payload.destination_facility.strip()
    complaint.escalation_reason = payload.reason.strip() if payload.reason else None
    complaint.escalated_by_id = user.id
    complaint.escalated_at = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.escalated
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)


@router.post(
    "/{complaint_id}/follow-up",
    dependencies=[
        Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))
    ],
)
def follow_up_complaint(
    complaint_id: UUID,
    payload: ComplaintFollowUpCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user)
    complaint.follow_up_notes = payload.notes.strip() if payload.notes else None
    complaint.follow_up_by_id = user.id
    complaint.follow_up_at = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.follow_up
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)
