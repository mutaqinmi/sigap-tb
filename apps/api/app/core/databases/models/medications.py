from datetime import date, datetime, time
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Time,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import (
    AdherenceMonitoringStatus,
    ChangeRequestStatus,
    IntakeConfirmationStatus,
    _enum,
)


class MedicationSchedule(Base):
    __tablename__ = "medication_schedules"
    prescription_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("prescriptions.id", name="fk_schedule_rx"), index=True
    )
    prescription_version: Mapped[int | None]
    version: Mapped[int] = mapped_column(server_default="1")

    __table_args__ = (
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_medication_schedules_end_date",
        ),
        Index("ix_medication_schedules_patient_id", "patient_id"),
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
    medication_name: Mapped[str] = mapped_column(String(150), nullable=False)
    dose: Mapped[str | None] = mapped_column(String(100))
    intake_time: Mapped[time] = mapped_column(Time, nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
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


class MedicationIntakeConfirmation(Base):
    __tablename__ = "medication_intake_confirmations"
    confirmed_role: Mapped[str | None]
    confirmed_by_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("users.id", name="fk_confirmation_user")
    )

    __table_args__ = (UniqueConstraint("schedule_id", "confirmation_date"),)

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    schedule_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("medication_schedules.id", ondelete="CASCADE"),
        nullable=False,
    )
    confirmation_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[IntakeConfirmationStatus] = mapped_column(
        _enum(IntakeConfirmationStatus, "intake_confirmation_status"), nullable=False
    )
    confirmed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    notes: Mapped[str | None] = mapped_column(Text)


class MedicationScheduleChangeRequest(Base):
    __tablename__ = "medication_schedule_change_requests"
    schedule_version: Mapped[int] = mapped_column(server_default="1")

    __table_args__ = (
        CheckConstraint(
            "new_time IS NOT NULL OR new_date IS NOT NULL",
            name="ck_schedule_change_request_content",
        ),
        Index("ix_schedule_change_requests_status", "status"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    schedule_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("medication_schedules.id", ondelete="CASCADE"),
        nullable=False,
    )
    requested_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    new_time: Mapped[time | None] = mapped_column(Time)
    new_date: Mapped[date | None] = mapped_column(Date)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[ChangeRequestStatus] = mapped_column(
        _enum(ChangeRequestStatus, "change_request_status"),
        nullable=False,
        server_default=text("'menunggu'"),
    )
    reviewed_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    doctor_notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class AdherenceMonitoringNote(Base):
    __tablename__ = "adherence_monitoring_notes"
    __table_args__ = (
        Index("ix_adherence_monitoring_patient_date", "patient_id", "monitoring_date"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
    )
    monitored_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    monitoring_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[AdherenceMonitoringStatus] = mapped_column(
        _enum(AdherenceMonitoringStatus, "adherence_monitoring_status"),
        nullable=False,
    )
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
