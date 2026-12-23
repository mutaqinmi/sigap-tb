"""Add Laboran workflow tables.

Revision ID: e4b7c5a1d2f0
Revises: d2e18a4c6f90
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "e4b7c5a1d2f0"
down_revision: Union[str, Sequence[str], None] = "d2e18a4c6f90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE recollection_status AS ENUM "
        "('menunggu', 'diminta', 'selesai', 'dibatalkan'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE daily_plan_status AS ENUM ('draft', 'final'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE sample_batch_status AS ENUM "
        "('diusulkan', 'disetujui', 'dikirim', 'dibatalkan'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    recollection_status = postgresql.ENUM(
        "menunggu", "diminta", "selesai", "dibatalkan",
        name="recollection_status",
        create_type=False,
    )
    daily_plan_status = postgresql.ENUM(
        "draft", "final", name="daily_plan_status", create_type=False
    )
    batch_status = postgresql.ENUM(
        "diusulkan", "disetujui", "dikirim", "dibatalkan",
        name="sample_batch_status",
        create_type=False,
    )

    op.create_table(
        "lab_daily_quotas",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cluster_id", sa.Uuid(), nullable=False),
        sa.Column("quota_date", sa.Date(), nullable=False),
        sa.Column("daily_limit", sa.Integer(), nullable=False),
        sa.Column("used_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["cluster_id"], ["clusters.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cluster_id", "quota_date"),
    )
    op.create_index("ix_lab_daily_quotas_cluster_date", "lab_daily_quotas", ["cluster_id", "quota_date"])

    op.create_table(
        "specimen_recollection_requests",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("specimen_id", sa.Uuid(), nullable=False),
        sa.Column("requested_by_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("status", recollection_status, server_default=sa.text("'diminta'"), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["specimen_id"], ["specimens.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_specimen_recollection_requests_specimen", "specimen_recollection_requests", ["specimen_id"])
    op.create_index("ix_specimen_recollection_requests_status", "specimen_recollection_requests", ["status"])

    op.create_table(
        "daily_sample_plans",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cluster_id", sa.Uuid(), nullable=False),
        sa.Column("plan_date", sa.Date(), nullable=False),
        sa.Column("status", daily_plan_status, server_default=sa.text("'draft'"), nullable=False),
        sa.Column("priority_specimen_ids", postgresql.JSONB(astext_type=sa.Text()), server_default=sa.text("'[]'::jsonb"), nullable=False),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("ai_log_id", sa.BigInteger(), nullable=True),
        sa.Column("generated_by_id", sa.Uuid(), nullable=True),
        sa.Column("finalized_by_id", sa.Uuid(), nullable=True),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["ai_log_id"], ["ai_logs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["cluster_id"], ["clusters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["generated_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["finalized_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cluster_id", "plan_date"),
    )
    op.create_index("ix_daily_sample_plans_cluster_date", "daily_sample_plans", ["cluster_id", "plan_date"])

    op.create_table(
        "sample_batches",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("cluster_id", sa.Uuid(), nullable=False),
        sa.Column("proposed_by_id", sa.Uuid(), nullable=True),
        sa.Column("approved_by_id", sa.Uuid(), nullable=True),
        sa.Column("status", batch_status, server_default=sa.text("'diusulkan'"), nullable=False),
        sa.Column("proposed_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("approved_at IS NULL OR approved_by_id IS NOT NULL", name="ck_sample_batches_approval"),
        sa.ForeignKeyConstraint(["approved_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["cluster_id"], ["clusters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["proposed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_sample_batches_cluster_status", "sample_batches", ["cluster_id", "status"])

    op.create_table(
        "sample_batch_items",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("batch_id", sa.Uuid(), nullable=False),
        sa.Column("specimen_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["batch_id"], ["sample_batches.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["specimen_id"], ["specimens.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("batch_id", "specimen_id"),
    )

    op.create_table(
        "guideline_documents",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("source_code", sa.String(100), nullable=False),
        sa.Column("version", sa.String(50), nullable=False),
        sa.Column("publisher", sa.String(255), nullable=True),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("published_at", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("TRUE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_code", "version"),
    )
    op.create_table(
        "guideline_chunks",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_number", sa.Integer(), nullable=False),
        sa.Column("section_title", sa.String(255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citation", sa.String(500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["document_id"], ["guideline_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_guideline_chunks_document", "guideline_chunks", ["document_id"])


def downgrade() -> None:
    op.drop_table("guideline_chunks")
    op.drop_table("guideline_documents")
    op.drop_table("sample_batch_items")
    op.drop_table("sample_batches")
    op.drop_table("daily_sample_plans")
    op.drop_table("specimen_recollection_requests")
    op.drop_table("lab_daily_quotas")
    postgresql.ENUM(name="recollection_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="daily_plan_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="sample_batch_status").drop(op.get_bind(), checkfirst=True)
