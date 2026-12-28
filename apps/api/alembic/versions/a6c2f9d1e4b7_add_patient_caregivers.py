"""Add caregiver flag and patient-caregiver assignments.

Revision ID: a6c2f9d1e4b7
Revises: 7f2a9c3e1d84
Create Date: 2026-12-27

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a6c2f9d1e4b7"
down_revision: Union[str, Sequence[str], None] = "7f2a9c3e1d84"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "is_caregiver",
            sa.Boolean(),
            server_default=sa.text("FALSE"),
            nullable=False,
        ),
    )
    op.execute(
        "UPDATE users SET is_caregiver = TRUE WHERE role::text = 'pendamping'"
    )
    op.create_table(
        "patient_caregivers",
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("caregiver_user_id", sa.Uuid(), nullable=False),
        sa.Column("assigned_by_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"], ["patients.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["caregiver_user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["assigned_by_id"], ["users.id"], ondelete="SET NULL"
        ),
        sa.PrimaryKeyConstraint("patient_id", "caregiver_user_id"),
    )
    op.create_index(
        "ix_patient_caregivers_caregiver_user_id",
        "patient_caregivers",
        ["caregiver_user_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_patient_caregivers_caregiver_user_id",
        table_name="patient_caregivers",
    )
    op.drop_table("patient_caregivers")
    op.drop_column("users", "is_caregiver")
