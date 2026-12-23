"""Add patient screening and specimen category.

Revision ID: f3a8c1d4e7b2
Revises: e4b7c5a1d2f0
Create Date: 2026-12-23

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "f3a8c1d4e7b2"
down_revision: Union[str, Sequence[str], None] = "e4b7c5a1d2f0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE screening_answer AS ENUM "
        "('ya', 'tidak', 'tidak_diketahui'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )
    op.execute(
        "DO $$ BEGIN "
        "CREATE TYPE specimen_category AS ENUM ('pagi', 'sewaktu'); "
        "EXCEPTION WHEN duplicate_object THEN NULL; END $$;"
    )

    op.create_table(
        "patient_screenings",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column(
            "diabetes_mellitus",
            postgresql.ENUM("ya", "tidak", "tidak_diketahui", name="screening_answer", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "hiv_status",
            postgresql.ENUM("ya", "tidak", "tidak_diketahui", name="screening_answer", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "smoking",
            postgresql.ENUM("ya", "tidak", "tidak_diketahui", name="screening_answer", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "passive_smoking",
            postgresql.ENUM("ya", "tidak", "tidak_diketahui", name="screening_answer", create_type=False),
            nullable=False,
        ),
        sa.Column("checked_by_id", sa.Uuid(), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["checked_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["patient_id"], ["patients.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_patient_screenings_patient_id", "patient_screenings", ["patient_id"])
    op.create_index("ix_patient_screenings_checked_at", "patient_screenings", ["checked_at"])

    op.add_column(
        "specimens",
        sa.Column(
            "category",
            postgresql.ENUM("pagi", "sewaktu", name="specimen_category", create_type=False),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("specimens", "category")
    op.drop_index("ix_patient_screenings_checked_at", table_name="patient_screenings")
    op.drop_index("ix_patient_screenings_patient_id", table_name="patient_screenings")
    op.drop_table("patient_screenings")
    postgresql.ENUM(name="specimen_category").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="screening_answer").drop(op.get_bind(), checkfirst=True)
