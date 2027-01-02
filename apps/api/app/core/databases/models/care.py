from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import (
    ComplaintStatus,
    ComplaintTriageLevel,
    ReferralStatus,
    _enum,
)


class Complaint(Base):
    __tablename__ = "complaints"
    reported_role: Mapped[str | None]
    reported_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", name="fk_complaint_reporter")
    )
    source: Mapped[str | None]
    thread_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("agent_threads.id", name="fk_complaint_thread")
    )
    destination_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("clusters.id", name="fk_complaint_destination")
    )
    request_key: Mapped[str | None]
    proposal: Mapped[str | None]

    __table_args__ = (
        Index("ix_complaints_patient_id", "patient_id"),
        UniqueConstraint("reported_by_id", "request_key", name="uq_complaint_request"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    read_by_doctor_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[ComplaintStatus] = mapped_column(
        _enum(ComplaintStatus, "complaint_status"),
        nullable=False,
        server_default=text("'baru'"),
    )
    triage_level: Mapped[ComplaintTriageLevel | None] = mapped_column(
        _enum(ComplaintTriageLevel, "complaint_triage_level")
    )
    triage_notes: Mapped[str | None] = mapped_column(Text)
    triage_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    triaged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    escalation_destination: Mapped[str | None] = mapped_column(String(150))
    escalation_reason: Mapped[str | None] = mapped_column(Text)
    escalated_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    escalated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    follow_up_notes: Mapped[str | None] = mapped_column(Text)
    follow_up_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    follow_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Referral(Base):
    __tablename__ = "referrals"
    __table_args__ = (
        Index("ix_referrals_patient_id", "patient_id"),
        Index("ix_referrals_status", "status"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False
    )
    doctor_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    destination_facility: Mapped[str] = mapped_column(String(150), nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ReferralStatus] = mapped_column(
        _enum(ReferralStatus, "referral_status"),
        nullable=False,
        server_default=text("'diajukan'"),
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
