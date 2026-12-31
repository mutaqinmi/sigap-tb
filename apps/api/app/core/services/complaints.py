from core.databases.models import Complaint, User, UserRole
from core.databases.models.workflows import Notification
from sqlalchemy import select

SAFETY_MESSAGE = (
    "Dalam keadaan darurat, segera cari pertolongan medis. Jangan menunggu balasan aplikasi."
)


def record_complaint(db, user, patient, content, key, thread_id=None):
    row = Complaint(
        patient_id=patient.id,
        reported_by_id=user.id,
        source="chat" if thread_id else "manual",
        thread_id=thread_id,
        content=content,
        request_key=key,
        proposal="pending",
    )
    db.add(row)
    db.flush()
    recipients = db.scalars(
        select(User.id).where(
            User.cluster_id == patient.cluster_id,
            User.role.in_([UserRole.doctor, UserRole.tb_programmer]),
            User.deleted_at.is_(None),
            User.is_active,
        )
    )
    for recipient in recipients:
        db.add(Notification(recipient_id=recipient, event="complaint_pending", subject_id=row.id))
    return row
