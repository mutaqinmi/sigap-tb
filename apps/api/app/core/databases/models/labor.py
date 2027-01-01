from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from .base import Base
from .enums import (
    DailyPlanStatus,
    RecollectionStatus,
    SampleBatchStatus,
    _enum,
)


class LabDailyQuota(Base):
    __tablename__ = "lab_daily_quotas"
    __table_args__ = (
        UniqueConstraint("cluster_id", "quota_date"),
        Index("ix_lab_daily_quotas_cluster_date", "cluster_id", "quota_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    cluster_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="CASCADE"), nullable=False)
    quota_date: Mapped[date] = mapped_column(Date, nullable=False)
    daily_limit: Mapped[int] = mapped_column(Integer, nullable=False)
    used_count: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class SpecimenRecollectionRequest(Base):
    __tablename__ = "specimen_recollection_requests"
    __table_args__ = (
        Index("ix_specimen_recollection_requests_specimen", "specimen_id"),
        Index("ix_specimen_recollection_requests_status", "status"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    specimen_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False)
    requested_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[RecollectionStatus] = mapped_column(_enum(RecollectionStatus, "recollection_status"), nullable=False, server_default=text("'diminta'"))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class DailySamplePlan(Base):
    __tablename__ = "daily_sample_plans"
    __table_args__ = (
        UniqueConstraint("cluster_id", "plan_date"),
        Index("ix_daily_sample_plans_cluster_date", "cluster_id", "plan_date"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    cluster_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="CASCADE"), nullable=False)
    plan_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[DailyPlanStatus] = mapped_column(_enum(DailyPlanStatus, "daily_plan_status"), nullable=False, server_default=text("'draft'"))
    priority_specimen_ids: Mapped[list[str]] = mapped_column(JSONB, nullable=False, server_default=text("'[]'::jsonb"))
    rationale: Mapped[str | None] = mapped_column(Text)
    ai_log_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("ai_logs.id", ondelete="SET NULL"))
    generated_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    finalized_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class SampleBatch(Base):
    __tablename__ = "sample_batches"
    version: Mapped[int] = mapped_column(server_default="1")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        Index("ix_sample_batches_cluster_status", "cluster_id", "status"),
        CheckConstraint("approved_at IS NULL OR approved_by_id IS NOT NULL", name="ck_sample_batches_approval"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    cluster_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("clusters.id", ondelete="CASCADE"), nullable=False)
    proposed_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    approved_by_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"))
    status: Mapped[SampleBatchStatus] = mapped_column(_enum(SampleBatchStatus, "sample_batch_status"), nullable=False, server_default=text("'diusulkan'"))
    proposed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    dispatched_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())


class SampleBatchItem(Base):
    __tablename__ = "sample_batch_items"
    __table_args__ = (UniqueConstraint("batch_id", "specimen_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    batch_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("sample_batches.id", ondelete="CASCADE"), nullable=False)
    specimen_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("specimens.id", ondelete="CASCADE"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class GuidelineDocument(Base):
    __tablename__ = "guideline_documents"
    __table_args__ = (UniqueConstraint("source_code", "version"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_code: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(50), nullable=False)
    publisher: Mapped[str | None] = mapped_column(String(255))
    source_url: Mapped[str | None] = mapped_column(String(500))
    published_at: Mapped[date | None] = mapped_column(Date)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("TRUE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class GuidelineChunk(Base):
    page: Mapped[int | None]
    embedding: Mapped[list[float] | None] = mapped_column(Vector(768))
    __tablename__ = "guideline_chunks"
    __table_args__ = (Index("ix_guideline_chunks_document", "document_id"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    document_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("guideline_documents.id", ondelete="CASCADE"), nullable=False)
    chunk_number: Mapped[int] = mapped_column(Integer, nullable=False)
    section_title: Mapped[str | None] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    citation: Mapped[str] = mapped_column(String(500), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


