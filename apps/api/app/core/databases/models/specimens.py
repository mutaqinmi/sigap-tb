from datetime import date, datetime, time
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    Time,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base
from .enums import (
    MycobacteriumTuberculosisIndication,
    ReportStatus,
    RifampicinResistance,
    SpecimenStatus,
    SpecimenCategory,
    SpecimenStorageMethod,
    SpecimenTestMethod,
    TestMethod,
    TestResultQuantity,
    TestResultStatus,
    _enum,
)


class Specimen(Base):
    __tablename__ = "specimens"
    examination_period: Mapped[str | None]
    screening_id: Mapped[UUID | None] = mapped_column(ForeignKey("patient_screenings.id", name="fk_specimen_screening"))

    __table_args__ = (
        CheckConstraint("lab_received_at IS NULL OR lab_received_at >= collected_at", name="ck_specimens_lab_received_after_collection"),
        Index("ix_specimens_patient_id", "patient_id"),
        Index("ix_specimens_status", "status"),
        Index("ix_specimens_storage_deadline_at", "storage_deadline_at"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    qr_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    patient_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    origin_cluster_id: Mapped[UUID | None] = mapped_column("cluster_id", Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="SET NULL"))
    examining_cluster_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="SET NULL", name="fk_specimens_examining_cluster_id_clusters"))
    created_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    received_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[SpecimenStatus] = mapped_column(_enum(SpecimenStatus, "specimen_status"), nullable=False, server_default=text("'dikumpulkan'"))
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    test_method: Mapped[SpecimenTestMethod | None] = mapped_column(_enum(SpecimenTestMethod, "specimen_test_method"))
    storage_method: Mapped[SpecimenStorageMethod | None] = mapped_column(_enum(SpecimenStorageMethod, "specimen_storage_method"))
    lab_received_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    storage_deadline_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    category: Mapped[SpecimenCategory | None] = mapped_column(
        _enum(SpecimenCategory, "specimen_category")
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


    @property
    def display_code(self) -> str:
        return self.qr_code


class SpecimenEligibilityCheck(Base):
    __tablename__ = "specimen_eligibility_checks"
    container_intact: Mapped[bool | None]
    label_match: Mapped[bool | None]
    sufficient_volume: Mapped[bool | None]
    storage_compliant: Mapped[bool | None]

    __table_args__ = (
        CheckConstraint(
            "eligible OR rejection_reason IS NOT NULL",
            name="ck_specimen_eligibility_rejection_reason",
        ),
        Index("ix_specimen_eligibility_checks_specimen_id", "specimen_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    specimen_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False)
    eligible: Mapped[bool] = mapped_column(Boolean, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    checked_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class TestResult(Base):
    __tablename__ = "test_results"
    version: Mapped[int] = mapped_column(server_default="1")
    technical_outcome: Mapped[str | None]
    previous_attempt_id: Mapped[UUID | None] = mapped_column(ForeignKey("test_results.id", name="fk_result_previous"))
    reviewer_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", name="fk_result_reviewer"))

    __table_args__ = (
        Index("ix_test_results_specimen_id", "specimen_id"),
        Index("ix_test_results_patient_id", "patient_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    specimen_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False)
    patient_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    exam_date: Mapped[date] = mapped_column(Date, nullable=False)
    exam_time: Mapped[time] = mapped_column(Time, nullable=False)
    mycobacterium_tuberculosis_indication: Mapped[MycobacteriumTuberculosisIndication] = mapped_column(
        _enum(MycobacteriumTuberculosisIndication, "mycobacterium_tuberculosis_indication"),
        nullable=False,
    )
    quantity: Mapped[TestResultQuantity | None] = mapped_column(
        _enum(TestResultQuantity, "test_result_quantity")
    )
    rifampicin_resistance: Mapped[RifampicinResistance | None] = mapped_column(
        _enum(RifampicinResistance, "rifampicin_resistance")
    )
    method: Mapped[TestMethod] = mapped_column(_enum(TestMethod, "test_method"), nullable=False)
    result: Mapped[TestResultStatus] = mapped_column(_enum(TestResultStatus, "test_result_status"), nullable=False)
    value: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    entered_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    tested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class TestReport(Base):
    __tablename__ = "test_reports"
    version: Mapped[int] = mapped_column(server_default="1")
    source_version: Mapped[int] = mapped_column(server_default="1")
    edited_content: Mapped[str | None]
    returned_reason: Mapped[str | None]
    submitted_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", name="fk_report_submitter"))
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (CheckConstraint("status <> 'final' OR (final_content IS NOT NULL AND approved_by_id IS NOT NULL)", name="ck_test_reports_final_approval"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    specimen_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False, unique=True)
    source_test_result_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("test_results.id", ondelete="SET NULL"),
        unique=True,
    )
    patient_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("patients.id", ondelete="SET NULL"),
    )
    exam_date: Mapped[date | None] = mapped_column(Date)
    exam_time: Mapped[time | None] = mapped_column(Time)
    mycobacterium_tuberculosis_indication: Mapped[MycobacteriumTuberculosisIndication | None] = mapped_column(
        _enum(MycobacteriumTuberculosisIndication, "mycobacterium_tuberculosis_indication")
    )
    quantity: Mapped[TestResultQuantity | None] = mapped_column(
        _enum(TestResultQuantity, "test_result_quantity")
    )
    rifampicin_resistance: Mapped[RifampicinResistance | None] = mapped_column(
        _enum(RifampicinResistance, "rifampicin_resistance")
    )
    method: Mapped[TestMethod | None] = mapped_column(_enum(TestMethod, "test_method"))
    result: Mapped[TestResultStatus | None] = mapped_column(
        _enum(TestResultStatus, "test_result_status")
    )
    value: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    entered_by_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
    )
    tested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    ai_draft: Mapped[str | None] = mapped_column(Text)
    final_content: Mapped[str | None] = mapped_column(Text)
    status: Mapped[ReportStatus] = mapped_column(_enum(ReportStatus, "report_status"), nullable=False, server_default=text("'draft'"))
    ai_log_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ai_logs.id", ondelete="SET NULL"))
    edited_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())
