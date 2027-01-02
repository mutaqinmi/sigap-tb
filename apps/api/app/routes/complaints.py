import logging
from datetime import datetime, timezone
from uuid import UUID

from core.agent.retriever import intake_terms, search_guidelines
from core.databases import responses
from core.databases.engine import get_db
from core.databases.models import (
    Cluster,
    GuidelineChunk,
    GuidelineDocument,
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
from core.databases.models.workflows import ClinicalReview
from core.services.events import audit
from core.services.clinical import plan_check, requested_check, review_for_staff
from core.services.auth import current_user, require_roles
from core.services.complaints import SAFETY_MESSAGE, record_complaint, notify_staff
from core.services.patient_access import get_accessible_patient
from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

router = APIRouter(
    prefix="/complaints",
    tags=["complaints"],
    dependencies=[Depends(current_user)],
)


def get_complaint_for_user(
    db: Session,
    complaint_id: UUID,
    user: User,
    write: bool = False,
) -> tuple[Complaint, Patient]:
    complaint = db.get(Complaint, complaint_id, with_for_update=write, populate_existing=write)
    if complaint is None:
        raise HTTPException(status_code=404, detail="Complaint not found")
    patient = get_accessible_patient(
        db, complaint.patient_id, user, staff_roles=(UserRole.doctor, UserRole.tb_programmer)
    )
    if write and complaint.status == ComplaintStatus.completed:
        raise HTTPException(409, "Complaint closed")
    return complaint, patient


def serialize_complaint(item: Complaint, patient: Patient | None = None) -> dict:
    return {
        "id": str(item.id),
        "patient_id": str(item.patient_id),
        "patient_code": patient.code if patient else None,
        "next_action": item.proposal if item.proposal in ("periksa", "darurat") else None,
        "patient_name": patient.name if patient is not None else None,
        "source": item.source,
        "thread_id": item.thread_id,
        "reported_by_id": item.reported_by_id,
        "reported_role": item.reported_role,
        "review_status": "validated" if item.triaged_at or item.follow_up_at else "pending",
        "safety_message": SAFETY_MESSAGE,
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
    response_model=responses.ComplaintRead,
    response_model_exclude_unset=True,
)
def submit_complaint(
    payload: ComplaintCreate,
    key: str | None = Header(None, alias="Idempotency-Key", min_length=1, max_length=128),
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.patient, UserRole.caregiver)),
) -> dict:
    patient = get_accessible_patient(db, payload.patient_id, user)
    complaint = record_complaint(db, user, patient, payload.content, key)
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint, patient)


@router.get(
    "",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))],
    response_model=list[responses.ComplaintRead],
    response_model_exclude_unset=True,
)
def list_complaints(
    patient_id: UUID | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: ComplaintStatus | None = None,
    reviewed: bool | None = None,
    triage_level: ComplaintTriageLevel | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> list[dict]:
    stmt = (
        select(Complaint, Patient, ClinicalReview.assessment)
        .join(Patient, Patient.id == Complaint.patient_id)
        .outerjoin(
            ClinicalReview,
            (ClinicalReview.complaint_id == Complaint.id)
            & (ClinicalReview.patient_facility == user.cluster_id),
        )
    )
    if reviewed is not None:
        stmt = stmt.where(
            (Complaint.triaged_at.is_not(None) | Complaint.follow_up_at.is_not(None))
            if reviewed
            else (Complaint.triaged_at.is_(None) & Complaint.follow_up_at.is_(None))
        )
    if patient_id is not None:
        stmt = stmt.where(Complaint.patient_id == patient_id)
    if status is not None:
        stmt = stmt.where(Complaint.status == status)
    if triage_level is not None:
        stmt = stmt.where(Complaint.triage_level == triage_level)
    if user.cluster_id is not None:
        stmt = stmt.where(Patient.cluster_id == user.cluster_id)
    stmt = (
        stmt.where(Patient.deleted_at.is_(None))
        .order_by(Complaint.created_at.desc(), Complaint.id)
        .limit(limit)
        .offset(offset)
    )
    return [
        dict(serialize_complaint(item, patient), intake=(assessment or {}).get("intake"))
        for item, patient, assessment in db.execute(stmt)
    ]


@router.post(
    "/{complaint_id}/decision",
    response_model=responses.ComplaintRead,
    response_model_exclude_unset=True,
)
def decide_complaint(
    complaint_id: UUID,
    payload: responses.ComplaintDecision,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer)),
) -> dict:
    review = None
    if payload.action == "periksa":
        get_complaint_for_user(db, complaint_id, user)
        review = db.scalar(
            select(ClinicalReview)
            .where(ClinicalReview.complaint_id == complaint_id)
            .with_for_update()
        )
    complaint, patient = get_complaint_for_user(db, complaint_id, user, True)
    recover = (
        payload.action == "periksa"
        and requested_check(complaint)
        and review is not None
        and review.status != "approved"
        and not (review.assessment or {}).get("executed_visit_id")
    )
    if complaint.status != ComplaintStatus.new and not recover:
        raise HTTPException(409, "Complaint already reviewed")
    if review and (review.assessment or {}).get("executed_visit_id"):
        raise HTTPException(409, "Appointment already booked")
    if review and review.status == "pending" and (review.assessment or {}).get("appointment"):
        current = review_for_staff(db, user, complaint)
        if current and current.status == "pending":
            raise HTTPException(409, "Review the existing appointment first")
    complaint.proposal = payload.action
    if payload.action == "periksa":
        if not recover:
            complaint.follow_up_at = datetime.now(timezone.utc)
            complaint.follow_up_by_id = user.id
            complaint.status = ComplaintStatus.follow_up
        plan_check(db, user, complaint, patient, review)
    else:
        complaint.triage_level = ComplaintTriageLevel.emergency
        complaint.triage_by_id = user.id
        complaint.triaged_at = datetime.now(timezone.utc)
        complaint.status = ComplaintStatus.triaged
        notify_staff(db, patient, complaint, "complaint_emergency_marked")
    audit(db, user, complaint, "recover_periksa" if recover else payload.action)
    db.commit()
    result = serialize_complaint(complaint, patient)
    result["agent_review"] = review_for_staff(db, user, complaint)
    return result


@router.post(
    "/{complaint_id}/triage",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))],
    response_model=responses.ComplaintRead,
    response_model_exclude_unset=True,
)
def triage_complaint(
    complaint_id: UUID,
    payload: ComplaintTriageCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user, True)
    complaint.triage_level = payload.triage_level
    complaint.triage_notes = payload.notes.strip() if payload.notes else None
    complaint.triage_by_id = user.id
    complaint.triaged_at = datetime.now(timezone.utc)
    if complaint.status == ComplaintStatus.new:
        complaint.status = ComplaintStatus.triaged
    audit(db, user, complaint, "triage_validated", level=payload.triage_level.value)
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)


@router.post(
    "/{complaint_id}/escalation",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))],
    response_model=responses.ComplaintRead,
    response_model_exclude_unset=True,
)
def escalate_complaint(
    complaint_id: UUID,
    payload: ComplaintEscalationCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user, True)
    facility = db.get(Cluster, payload.destination_facility)
    if not facility:
        raise HTTPException(404, "Facility not found")
    complaint.destination_id = facility.id
    complaint.escalation_destination = facility.name
    complaint.escalation_reason = payload.reason.strip() if payload.reason else None
    complaint.escalated_by_id = user.id
    complaint.escalated_at = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.escalated
    audit(db, user, complaint, "escalated", destination=str(facility.id))
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)


@router.post(
    "/{complaint_id}/follow-up",
    dependencies=[Depends(require_roles(UserRole.tb_programmer, UserRole.doctor))],
    response_model=responses.ComplaintRead,
    response_model_exclude_unset=True,
)
def follow_up_complaint(
    complaint_id: UUID,
    payload: ComplaintFollowUpCreate,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(UserRole.tb_programmer, UserRole.doctor)),
) -> dict:
    complaint, _ = get_complaint_for_user(db, complaint_id, user, True)
    complaint.follow_up_notes = payload.notes.strip() if payload.notes else None
    complaint.follow_up_by_id = user.id
    complaint.follow_up_at = datetime.now(timezone.utc)
    complaint.status = ComplaintStatus.follow_up
    audit(db, user, complaint, "follow_up")
    db.commit()
    db.refresh(complaint)
    return serialize_complaint(complaint)


def staff_guidelines(db, row, review):
    """Keep historical model quotes separate from present-day local search results."""
    assessment = review.assessment if review else None
    intake = assessment.intake if assessment else None
    quoted = intake.evidence if intake else []
    references = assessment.evidence if assessment else []
    ids = {UUID(ref.chunk_id) for ref in [*quoted, *references]}
    active = {}
    if ids:
        active = dict(
            db.execute(
                select(GuidelineChunk.id, GuidelineChunk.content)
                .join(GuidelineDocument)
                .where(GuidelineDocument.is_active, GuidelineChunk.id.in_(ids))
            ).all()
        )
    if intake:
        intake.evidence = [
            ref for ref in quoted if ref.quote in active.get(UUID(ref.chunk_id), "")
        ]
    if assessment:
        assessment.evidence = [ref for ref in references if UUID(ref.chunk_id) in active]
    if (intake and intake.evidence) or (assessment and assessment.evidence):
        return "available", []
    if not db.scalar(
        select(GuidelineChunk.id).join(GuidelineDocument).where(GuidelineDocument.is_active).limit(1)
    ):
        imported = db.scalar(select(GuidelineDocument.id).limit(1))
        return ("inactive" if imported else "empty"), []
    terms = intake_terms(row.content)
    hits = search_guidelines(terms, top_k=3, db=db, intake=True, allow_vectors=False)
    return ("available" if hits else "no_match"), [
        dict(chunk_id=hit["id"], citation=hit["source"], version=hit["version"], page=hit["page"])
        for hit in hits
    ]


@router.get(
    "/{complaint_id}", response_model=responses.ComplaintRead, response_model_exclude_unset=True
)
def detail(
    complaint_id: UUID, user: User = Depends(current_user), db: Session = Depends(get_db)
) -> dict:
    row, patient = get_complaint_for_user(db, complaint_id, user)
    result = serialize_complaint(row, patient)
    review = review_for_staff(db, user, row)
    if user.role in (UserRole.tb_programmer, UserRole.doctor):
        result["patient_stage"] = patient.stage
        try:
            with db.begin_nested():
                result["guideline_status"], result["related_guidelines"] = staff_guidelines(
                    db, row, review
                )
        except Exception as exc:
            logging.getLogger(__name__).warning("Staff retrieval failed (%s)", type(exc).__name__)
            # Keep the original complaint readable when the index is unavailable.
            result["guideline_status"] = "unavailable"
            if review and review.assessment:
                review.assessment.evidence = []
                if review.assessment.intake:
                    review.assessment.intake.evidence = []
    if review:
        result["agent_review"] = review
        if review.assessment:
            result["intake"] = review.assessment.intake
    if user.role in (UserRole.patient, UserRole.caregiver):
        for field in (
            "triage_notes",
            "escalation_reason",
            "follow_up_notes",
            "reported_by_id",
            "thread_id",
        ):
            result.pop(field)
    return result
