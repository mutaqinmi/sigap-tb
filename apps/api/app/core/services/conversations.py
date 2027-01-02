"""Private complaint sessions with archived message history."""

import re

from fastapi import HTTPException
from sqlalchemy import select, update, func

from core.agent.intake import intake
from core.databases.models import Complaint, ComplaintStatus
from core.databases.models.workflows import AgentMessage, AgentThread, ClinicalReview, Notification
from core.services.complaints import emergency, record_complaint
from core.services.events import audit


def scope(owner, patient):
    return (
        AgentThread.owner_id == owner.id,
        AgentThread.is_companion == bool(owner.is_companion),
        AgentThread.patient_id == patient,
        AgentThread.purpose == "complaint",
        AgentThread.simulation.is_(False),
    )


def active_thread(db, owner, patient):
    return db.scalar(
        select(AgentThread).where(
            *scope(owner, patient), AgentThread.chat_state.in_(("draft", "submitted"))
        )
    )


def history(db, owner, patient, before, limit, *, thread_id=None):
    query = select(AgentMessage).join(AgentThread).where(*scope(owner, patient))
    if thread_id is not None:
        query = query.where(AgentMessage.thread_id == thread_id)
    if before is not None:
        query = query.where(AgentMessage.id < before)
    rows = list(db.scalars(query.order_by(AgentMessage.id.desc()).limit(limit + 1)))
    cursor = rows[limit - 1].id if len(rows) > limit else None
    return list(reversed(rows[:limit])), cursor


def close_chat(thread):
    thread.chat_state = "closed"
    thread.checkpoint = None
    thread.version += 1


def rotate(db, thread):
    close_chat(thread)
    db.flush()
    new = AgentThread(
        owner_id=thread.owner_id,
        is_companion=thread.is_companion,
        patient_id=thread.patient_id,
        purpose="complaint",
        simulation=False,
        chat_state="draft",
    )
    db.add(new)
    db.flush()
    return new


def append_report(db, user, patient, previous, content, assessment):
    # Use the same lock order as clinical approval. Never overwrite a reviewed report.
    review = db.scalar(
        select(ClinicalReview).where(ClinicalReview.complaint_id == previous.id).with_for_update()
    )
    db.refresh(previous, with_for_update=True)
    if (
        not review
        or review.patient_facility != patient.cluster_id
        or previous.status != ComplaintStatus.new
        or review.status in ("approved", "rejected")
    ):
        raise HTTPException(409, "Review changed. Reload the conversation.")
    previous.content = content
    previous.updated_at = func.clock_timestamp()
    db.flush()
    review.complaint_updated_at = previous.updated_at
    review.version += 1
    review.status = "queued"
    review.checkpoint = review.action_id = review.expires_at = None
    review.assessment = assessment
    db.execute(
        update(Notification)
        .where(Notification.subject_id == previous.id, Notification.event == "complaint_pending")
        .values(read_at=None, created_at=func.clock_timestamp())
    )
    audit(db, user, previous, "complaint_updated")
    return previous


CLOSING_QUESTION = "Ada keluhan lain?"


def answered_no(db, thread, message):
    if thread.chat_state != "submitted" or not re.fullmatch(
        r"(?:tidak(?: ada(?: lagi)?)?|sudah)(?:,? (?:terima kasih|makasih))?[.!]*",
        message.strip(),
        re.I,
    ):
        return False
    last = db.scalar(
        select(AgentMessage.reply)
        .where(AgentMessage.thread_id == thread.id)
        .order_by(AgentMessage.id.desc())
        .limit(1)
    )
    return bool(last and last.endswith(CLOSING_QUESTION))


def converse(db, user, patient, thread, message, key):
    active = active_thread(db, user, patient.id)
    if thread.chat_state == "closed" or (active and active.id != thread.id):
        raise HTTPException(409, "Conversation changed. Reload the conversation.")
    duplicate = db.scalar(
        select(AgentMessage.id)
        .join(AgentThread)
        .where(*scope(user, patient.id), AgentMessage.request_key == key)
        .limit(1)
    )
    if duplicate:
        raise HTTPException(409, "Message already received")
    if answered_no(db, thread, message):
        close_chat(thread)
        turn = AgentMessage(
            thread_id=thread.id,
            request_key=key,
            message=message,
            reply="Baik, percakapan selesai. Jika ada keluhan baru, silakan kirim pesan lagi.",
        )
        db.add(turn)
        db.flush()
        return thread, turn, None, False
    previous = None
    reset = bool(re.match(r"^keluhan baru\b", message, re.I))
    if thread.chat_state == "submitted" and not reset:
        last = db.execute(
            select(Complaint, ClinicalReview.status, ClinicalReview.assessment)
            .join(ClinicalReview)
            .where(
                Complaint.thread_id == thread.id,
                Complaint.reported_by_id == user.id,
                Complaint.patient_id == patient.id,
                ClinicalReview.patient_facility == patient.cluster_id,
            )
            .order_by(Complaint.created_at.desc(), Complaint.id.desc())
            .limit(1)
        ).first()
        if last:
            report, status, assessment = last
            if (
                report.status == ComplaintStatus.new
                and not emergency(report.content)
                and status not in ("approved", "rejected")
                and (assessment or {}).get("outcome") != "emergency"
            ):
                previous = report
    if (thread.chat_state == "submitted" and not previous) or (
        reset and thread.chat_state == "draft"
    ):
        thread = rotate(db, thread)
    if previous:
        thread.checkpoint = None
    result = intake(
        db, thread, patient, message, previous.content if previous else None,
        reporter=user.reporting_role,
    )
    if previous and not result.get("follow_up") and not result.get("greeting"):
        # Transfer only this turn's fresh draft. Prior report context was never checkpointed.
        checkpoint = thread.checkpoint
        thread = rotate(db, thread)
        thread.checkpoint = checkpoint
    complaint = None
    if result["submit"]:
        assessment = {
            "intake": result["intake"],
            "summary": result["intake"]["summary"],
            "outcome": "emergency" if result["urgent"] else "review",
        }
        if result.get("follow_up"):
            complaint = append_report(db, user, patient, previous, result["content"], assessment)
        else:
            complaint = record_complaint(
                db, user, patient, result["content"], key, thread.id, assessment=assessment
            )
        if not result["urgent"]:
            result["reply"] += " " + CLOSING_QUESTION
        thread.chat_state = "submitted"
        thread.checkpoint = None
    elif thread.chat_state != "submitted":
        thread.chat_state = "draft"
    thread.version += 1
    turn = AgentMessage(
        thread_id=thread.id, request_key=key, message=message, reply=result["reply"]
    )
    db.add(turn)
    db.flush()
    return thread, turn, complaint, result["urgent"]
