from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import ReportStatus, SpecimenStatus, TestMethod, TestResultStatus, _enum


class Specimen(Base):
    __tablename__ = "specimens"
    __table_args__ = (
        CheckConstraint(
            "lab_received_at IS NULL OR lab_received_at >= collected_at",
            name="ck_specimens_lab_received_after_collection",
        ),
        Index("ix_specimens_patient_id", "patient_id"),
        Index("ix_specimens_status", "status"),
        Index("ix_specimens_storage_deadline_at", "storage_deadline_at"),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    qr_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    patient_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("patients.id"), nullable=False
    )
    cluster_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="SET NULL")
    )
    created_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    received_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    status: Mapped[SpecimenStatus] = mapped_column(
        _enum(SpecimenStatus, "specimen_status"),
        nullable=False,
        server_default=text("'dikumpulkan'"),
    )
    collected_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    lab_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    storage_deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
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
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SpecimenEligibilityCheck(Base):
    __tablename__ = "specimen_eligibility_checks"
    __table_args__ = (
        CheckConstraint(
            "eligible OR rejection_reason IS NOT NULL",
            name="ck_specimen_eligibility_rejection_reason",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    specimen_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("specimens.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    eligible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    checked_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    checked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class TestResult(Base):
    __tablename__ = "test_results"
    __table_args__ = (Index("ix_test_results_specimen_id", "specimen_id"),)

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    specimen_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False
    )
    method: Mapped[TestMethod] = mapped_column(
        _enum(TestMethod, "test_method"), nullable=False
    )
    result: Mapped[TestResultStatus] = mapped_column(
        _enum(TestResultStatus, "test_result_status"), nullable=False
    )
    value: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    entered_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    tested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


class TestReport(Base):
    __tablename__ = "test_reports"
    __table_args__ = (
        CheckConstraint(
            "status <> 'final' OR (final_content IS NOT NULL AND approved_by_id IS NOT NULL)",
            name="ck_test_reports_final_approval",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    specimen_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("specimens.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    ai_draft: Mapped[str | None] = mapped_column(Text)
    final_content: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ReportStatus] = mapped_column(
        _enum(ReportStatus, "report_status"),
        nullable=False,
        server_default=text("'draft'"),
    )
    ai_log_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("ai_logs.id", ondelete="SET NULL")
    )
    edited_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL")
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
