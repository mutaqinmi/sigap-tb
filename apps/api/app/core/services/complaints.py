import re

from core.databases.models import Complaint, User, UserRole
from core.databases.models.workflows import ClinicalReview, Notification
from sqlalchemy import select

SAFETY_MESSAGE = (
    "Dalam keadaan darurat, segera cari pertolongan medis. Jangan menunggu balasan aplikasi."
)


def emergency(text):
    # An explicit request for emergency help, never a rule for excluding emergencies.
    return bool(re.search(r"\b(darurat|emergency|gawat|sos)\b", text, re.IGNORECASE))


def record_complaint(db, user, patient, content, key, thread_id=None, *, assessment=None):
    row = Complaint(
        patient_id=patient.id,
        reported_by_id=user.id,
        reported_role=user.reporting_role,
        source="chat" if thread_id else "manual",
        thread_id=thread_id,
        content=content,
        request_key=key,
        proposal="pending",
    )
    db.add(row)
    db.flush()
    db.add(
        ClinicalReview(
            complaint_id=row.id,
            assessment=assessment,
            patient_facility=patient.cluster_id,
            complaint_updated_at=row.updated_at,
        )
    )
    event = (
        "complaint_emergency_reported"
        if emergency(content) or (assessment or {}).get("outcome") == "emergency"
        else "complaint_pending"
    )
    notify_staff(db, patient, row, event)
    return row


def notify_staff(db, patient, row, event):
    recipients = db.scalars(
        select(User.id).where(
            User.cluster_id == patient.cluster_id,
            User.role.in_([UserRole.doctor, UserRole.tb_programmer]),
            User.deleted_at.is_(None),
            User.is_active,
        )
    )
    recipients = recipients.all()
    for recipient in recipients:
        db.add(Notification(recipient_id=recipient, event=event, subject_id=row.id))
    return len(recipients)
