"""Merge migration heads and add TB programmer workflow tables.

Revision ID: 7f2a9c3e1d84
Revises: c8e3f1a6d9b2, 328aa1c6bec2
Create Date: 2026-12-26

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "7f2a9c3e1d84"
down_revision: Union[str, Sequence[str], None] = (
    "c8e3f1a6d9b2",
    "328aa1c6bec2",
)
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE complaint_status AS ENUM "
        "('baru', 'ditriase', 'dieskalasi', 'follow_up', 'selesai'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE complaint_triage_level AS ENUM "
        "('rendah', 'sedang', 'tinggi', 'darurat'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE adherence_monitoring_status AS ENUM "
        "('baik', 'kurang', 'tidak_patuh', 'tidak_diketahui'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )

    complaint_status = postgresql.ENUM(
        "baru",
        "ditriase",
        "dieskalasi",
        "follow_up",
        "selesai",
        name="complaint_status",
        create_type=False,
    )
    triage_status = postgresql.ENUM(
        "rendah",
        "sedang",
        "tinggi",
        "darurat",
        name="complaint_triage_level",
        create_type=False,
    )
    monitoring_status = postgresql.ENUM(
        "baik",
        "kurang",
        "tidak_patuh",
        "tidak_diketahui",
        name="adherence_monitoring_status",
        create_type=False,
    )

    op.add_column("complaints", sa.Column("status", complaint_status, server_default=sa.text("'baru'"), nullable=False))
    op.add_column("complaints", sa.Column("triage_level", triage_status, nullable=True))
    op.add_column("complaints", sa.Column("triage_notes", sa.Text(), nullable=True))
    op.add_column("complaints", sa.Column("triage_by_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("triaged_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("complaints", sa.Column("escalation_destination", sa.String(length=150), nullable=True))
    op.add_column("complaints", sa.Column("escalation_reason", sa.Text(), nullable=True))
    op.add_column("complaints", sa.Column("escalated_by_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("escalated_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("complaints", sa.Column("follow_up_notes", sa.Text(), nullable=True))
    op.add_column("complaints", sa.Column("follow_up_by_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("follow_up_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("complaints", sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False))
    op.create_foreign_key("fk_complaints_triage_by_id_users", "complaints", "users", ["triage_by_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key("fk_complaints_escalated_by_id_users", "complaints", "users", ["escalated_by_id"], ["id"], ondelete="SET NULL")
    op.create_foreign_key("fk_complaints_follow_up_by_id_users", "complaints", "users", ["follow_up_by_id"], ["id"], ondelete="SET NULL")

    op.create_table(
        "adherence_monitoring_notes",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("monitored_by_id", sa.Uuid(), nullable=True),
        sa.Column("monitoring_date", sa.Date(), nullable=False),
        sa.Column("status", monitoring_status, nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["monitored_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_adherence_monitoring_patient_date",
        "adherence_monitoring_notes",
        ["patient_id", "monitoring_date"],
    )


def downgrade() -> None:
    op.drop_index("ix_adherence_monitoring_patient_date", table_name="adherence_monitoring_notes")
    op.drop_table("adherence_monitoring_notes")
    op.drop_constraint("fk_complaints_follow_up_by_id_users", "complaints", type_="foreignkey")
    op.drop_constraint("fk_complaints_escalated_by_id_users", "complaints", type_="foreignkey")
    op.drop_constraint("fk_complaints_triage_by_id_users", "complaints", type_="foreignkey")
    for column in (
        "updated_at",
        "follow_up_at",
        "follow_up_by_id",
        "follow_up_notes",
        "escalated_at",
        "escalated_by_id",
        "escalation_reason",
        "escalation_destination",
        "triaged_at",
        "triage_by_id",
        "triage_notes",
        "triage_level",
        "status",
    ):
        op.drop_column("complaints", column)
    postgresql.ENUM(name="adherence_monitoring_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="complaint_triage_level").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="complaint_status").drop(op.get_bind(), checkfirst=True)
