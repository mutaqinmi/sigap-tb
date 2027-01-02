from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    LargeBinary,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Record:
    id: Mapped[UUID] = mapped_column(primary_key=True, server_default=text("gen_random_uuid()"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Attachment(Record, Base):
    __tablename__ = "result_attachments"
    result_id: Mapped[UUID] = mapped_column(ForeignKey("test_results.id"), index=True)
    uploaded_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    size: Mapped[int]
    content: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)


class Treatment(Record, Base):
    __tablename__ = "treatments"
    __table_args__ = (
        Index(
            "uq_active_treatment",
            "patient_id",
            unique=True,
            postgresql_where=text("status='active'"),
        ),
    )
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id"))
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    decision_reference: Mapped[str]
    start_date: Mapped[date]
    end_date: Mapped[date | None]
    phase: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="active")
    outcome: Mapped[str | None]
    version: Mapped[int] = mapped_column(server_default="1")


class Medication(Record, Base):
    __tablename__ = "medications"
    name: Mapped[str] = mapped_column(unique=True)


class Prescription(Record, Base):
    __tablename__ = "prescriptions"
    treatment_id: Mapped[UUID] = mapped_column(ForeignKey("treatments.id"), index=True)
    medication_id: Mapped[UUID] = mapped_column(ForeignKey("medications.id"))
    doctor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    dose: Mapped[str]
    unit: Mapped[str]
    times: Mapped[list[str]] = mapped_column(JSON)
    meal_relation: Mapped[str | None]
    start_date: Mapped[date]
    end_date: Mapped[date]
    version: Mapped[int] = mapped_column(server_default="1")
    discontinued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class ClinicSession(Record, Base):
    __tablename__ = "clinic_sessions"
    __table_args__ = (CheckConstraint("quota>=0 AND ends_at>starts_at"),)
    cluster_id: Mapped[UUID] = mapped_column(ForeignKey("clusters.id"), index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    quota: Mapped[int]
    status: Mapped[str] = mapped_column(server_default="open")
    version: Mapped[int] = mapped_column(server_default="1")


class Appointment(Record, Base):
    __tablename__ = "appointments"
    __table_args__ = (
        Index(
            "uq_session_patient",
            "session_id",
            "patient_id",
            unique=True,
            postgresql_where=text("status!='cancelled'"),
        ),
    )
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id"), index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("clinic_sessions.id"), index=True)
    kind: Mapped[str]
    status: Mapped[str] = mapped_column(server_default="scheduled")
    version: Mapped[int] = mapped_column(server_default="1")


class Notification(Record, Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("recipient_id", "event", "subject_id"),)
    recipient_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    event: Mapped[str]
    subject_id: Mapped[UUID]
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AgentMessage(Base):
    """An accepted request and its reply are committed as a single exchange."""

    __tablename__ = "agent_messages"
    __table_args__ = (UniqueConstraint("thread_id", "request_key"),)
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    thread_id: Mapped[UUID] = mapped_column(
        ForeignKey("agent_threads.id", ondelete="CASCADE"), index=True
    )
    request_key: Mapped[str]
    message: Mapped[str]
    reply: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AgentThread(Record, Base):
    __table_args__ = (
        Index(
            "uq_open_complaint_chat",
            "owner_id",
            "patient_id",
            "is_companion",
            unique=True,
            postgresql_where=text("chat_state IN ('draft','submitted')"),
        ),
        CheckConstraint("chat_state IN ('draft','submitted','closed')", name="ck_chat_state"),
    )
    is_companion: Mapped[bool] = mapped_column(server_default=text("false"))
    chat_state: Mapped[str | None]
    checkpoint: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    __tablename__ = "agent_threads"
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    patient_id: Mapped[UUID | None] = mapped_column(ForeignKey("patients.id"))
    purpose: Mapped[str]
    simulation: Mapped[bool]
    action_id: Mapped[UUID | None]
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(server_default="1")


class ClinicalReview(Record, Base):
    __tablename__ = "clinical_reviews"
    complaint_id: Mapped[UUID] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), unique=True
    )
    status: Mapped[str] = mapped_column(index=True, server_default="queued")
    version: Mapped[int] = mapped_column(server_default="1")
    action_id: Mapped[UUID | None] = mapped_column(unique=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    assessment: Mapped[dict | None] = mapped_column(JSON)
    checkpoint: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    patient_facility: Mapped[UUID | None]
    complaint_updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
