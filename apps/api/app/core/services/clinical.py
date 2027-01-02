"""Transactional durable complaint inbox. One job and at most one action per complaint."""

from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from core.agent.checkpoints import run_graph
from core.agent.clinical import Assessment, clinical_graph, topics
from core.agent.clinical_tools import STAFF, check_access, read_tool
from core.databases.models import Complaint, ComplaintStatus, Patient, User, UserRole
from core.databases.models.workflows import ClinicalReview
from core.services.events import audit
from core.services.visits import AppointmentProposal, candidate_slots, upcoming
from fastapi import HTTPException
from langgraph.types import Command
from pydantic import BaseModel
from sqlalchemy import select


class ReviewRead(BaseModel):
    thread_id: UUID
    version: int
    status: Literal[
        "queued", "pending", "complete", "approved", "rejected", "stale", "failed", "expired"
    ]
    action_id: UUID | None
    expires_at: datetime | None
    assessment: Assessment | None


def slot_matches(plan, slots):
    return any(
        item["session_id"] == str(plan.session_id)
        and item["session_version"] == plan.session_version
        and datetime.fromisoformat(item["starts_at"]) == plan.starts_at
        and datetime.fromisoformat(item["ends_at"]) == plan.ends_at
        for item in slots
    )


def review_for_staff(db, user, complaint):
    if user.role not in STAFF:
        return None
    patient = check_access(db, user, complaint)
    row = db.scalar(select(ClinicalReview).where(ClinicalReview.complaint_id == complaint.id))
    if not row:
        return None
    status = row.status
    if status == "pending":
        if row.expires_at <= datetime.now(UTC):
            status = "expired"
        elif row.complaint_updated_at != complaint.updated_at:
            status = "stale"
        elif row.assessment.get("appointment"):
            plan = AppointmentProposal.model_validate(row.assessment["appointment"])
            visits = upcoming(db, patient)
            slots = candidate_slots(db, patient)
            expected = row.assessment.get(
                "existing_visit_ids", [str(plan.visit_id)] if plan.visit_id else []
            )
            if (
                not slot_matches(plan, slots)
                or [v["visit_id"] for v in visits] != expected
                or (plan.visit_id and visits and visits[0]["visit_version"] != plan.visit_version)
            ):
                status = "stale"
    if row.patient_facility != user.cluster_id:
        return None
    assessment = Assessment.model_validate(row.assessment) if row.assessment else None
    if assessment and assessment.appointment and status == "pending":
        assessment.alternatives = [
            option for option in assessment.alternatives if slot_matches(option, slots)
        ]
    return ReviewRead(
        thread_id=row.id,
        version=row.version,
        status=status,
        expires_at=row.expires_at,
        action_id=row.action_id if status == "pending" else None,
        assessment=assessment,
    )


def requested_check(complaint):
    return (
        complaint.status == ComplaintStatus.follow_up
        and complaint.proposal == "periksa"
        and complaint.follow_up_by_id is not None
        and complaint.triaged_at is None
    )


def current_case(db, row, *, lock=False, recover_queued=False):
    complaint = db.get(Complaint, row.complaint_id, with_for_update=lock, populate_existing=True)
    if not complaint:
        raise HTTPException(404, "Missing complaint")
    patient = db.get(Patient, complaint.patient_id, with_for_update=lock, populate_existing=True)
    reporter = db.get(User, complaint.reported_by_id, populate_existing=True)
    check_access(db, reporter, complaint)
    # The previous decision endpoint left queued reviews at the pre-decision timestamp.
    if recover_queued and requested_check(complaint) and row.status == "queued":
        row.complaint_updated_at = complaint.updated_at
    if (
        patient.cluster_id != row.patient_facility
        or (complaint.status != ComplaintStatus.new and not requested_check(complaint))
        or complaint.updated_at != row.complaint_updated_at
    ):
        raise HTTPException(409, "Complaint changed")
    return complaint, reporter


def plan_review(db, row, complaint, actor):
    result = run_graph(clinical_graph(db, actor, complaint, row), row, {"facts": {}}, retain=False)
    # Recheck the snapshot before publishing a proposal.
    current_case(db, row, lock=True)
    row.assessment = result["assessment"]
    row.status = "complete"
    if result.get("__interrupt__"):
        row.status = "pending"
        row.action_id = uuid4()
        row.expires_at = datetime.now(UTC) + timedelta(hours=24)
        if row.assessment.get("appointment"):
            plan = AppointmentProposal.model_validate(row.assessment["appointment"])
            row.expires_at = min(
                row.expires_at, plan.starts_at, plan.previous_start or plan.starts_at
            )
    db.flush()


def plan_check(db, actor, complaint, patient, row):
    # Caller locks review before complaint, matching worker and resume lock order.
    db.flush()
    if row is None:
        row = ClinicalReview(
            complaint_id=complaint.id,
            patient_facility=patient.cluster_id,
            complaint_updated_at=complaint.updated_at,
        )
        db.add(row)
        db.flush()
    if row.patient_facility != actor.cluster_id:
        raise HTTPException(409, "Facility changed")
    if row.status == "approved" and (row.assessment or {}).get("executed_visit_id"):
        return
    row.version += 1
    row.checkpoint = row.action_id = row.expires_at = None
    row.complaint_updated_at = complaint.updated_at
    plan_review(db, row, complaint, actor)


def process_next(db):
    row = db.scalar(
        select(ClinicalReview)
        .where(ClinicalReview.status == "queued")
        .order_by(ClinicalReview.created_at, ClinicalReview.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    if not row:
        return False
    try:
        with db.begin_nested():
            complaint, reporter = current_case(db, row, recover_queued=True)
            plan_review(db, row, complaint, reporter)
    except Exception as exc:  # noqa: BLE001 - quarantine a failed queue item
        # Roll back graph writes together. The ordinary staff inbox always remains.
        row.status = "stale" if isinstance(exc, HTTPException) else "failed"
        db.add(failure_log(row, type(exc).__name__))
    return True


def failure_log(row, category):
    from core.databases.models import AuditLog

    return AuditLog(
        table_name=row.__tablename__,
        record_id=str(row.id),
        action="clinical_worker_failed",
        new_data={"category": category},
    )


def resume_review(db, actor, payload):
    row = db.get(ClinicalReview, payload.thread_id, with_for_update=True, populate_existing=True)
    if not row:
        return None
    session_version = actor.session_version
    db.refresh(actor)
    if actor.session_version != session_version:
        raise HTTPException(401, "Session changed")
    if actor.role not in STAFF:
        raise HTTPException(403, "Staff required")
    complaint = db.get(Complaint, row.complaint_id)
    check_access(db, actor, complaint)
    if (
        row.status != "pending"
        or payload.expected_version != row.version
        or payload.action_id != row.action_id
        or not row.expires_at
        or row.expires_at <= datetime.now(UTC)
        or not row.checkpoint
    ):
        raise HTTPException(409, "Expired or stale action")
    complaint, _ = current_case(db, row, lock=True)
    check_access(db, actor, complaint)
    assessment = Assessment.model_validate(row.assessment)
    if assessment.appointment:
        if actor.role != UserRole.tb_programmer:
            raise HTTPException(403, "Programer required")
        plan = assessment.appointment
        if assessment.proposal != ("move_visit" if plan.visit_id else "book_visit"):
            raise HTTPException(409, "Invalid appointment")
        if payload.decision == "approve":
            plan = assessment.selected_appointment(payload.expected_session_id)
    elif assessment.proposal != "notify_health_worker" or payload.expected_session_id:
        raise HTTPException(409, "Invalid proposal")
    if assessment.outcome != "follow_up":
        raise HTTPException(409, "Invalid proposal")

    def validate(state):
        if state["assessment"] != row.assessment:
            raise HTTPException(409, "Proposal changed")
        if payload.decision == "approve":
            term = next(iter(topics(complaint.content)), "")
            for tool, old in state["facts"].items():
                try:
                    current = read_tool(db, actor, complaint, tool, term)
                except HTTPException:
                    raise
                except Exception as exc:
                    raise HTTPException(503, "Context unavailable") from exc
                if tool == "slots" and assessment.appointment:
                    if not slot_matches(plan, current["items"]):
                        raise HTTPException(409, "Proposed slot changed")
                elif current != old:
                    raise HTTPException(409, "Context changed")

    audit(
        db,
        actor,
        row,
        "clinical_decision",
        decision=payload.decision,
        action_id=str(row.action_id),
        version=row.version,
    )
    result = run_graph(
        clinical_graph(db, actor, complaint, row, selected_session_id=payload.expected_session_id),
        row,
        Command(resume=payload.decision),
        retain=False,
        validate=validate,
    )
    executed = (
        result.get("executed_visit_id") if assessment.appointment else result.get("delivered")
    )
    if (
        result.get("__interrupt__")
        or result.get("decision") != payload.decision
        or (payload.decision == "approve" and not executed)
    ):
        raise HTTPException(409, "Invalid checkpoint")
    row.status = "approved" if payload.decision == "approve" else "rejected"
    if row.status == "approved" and assessment.appointment:
        row.assessment = {
            **row.assessment,
            "appointment": plan.model_dump(mode="json"),
            "alternatives": [],
            "executed_visit_id": result["executed_visit_id"],
        }
    row.version += 1
    row.action_id = row.expires_at = None
    audit(
        db,
        actor,
        row,
        "clinical_result",
        status=row.status,
        delivered=result.get("delivered", 0),
        visit_id=result.get("executed_visit_id"),
    )
    db.flush()
    return row
