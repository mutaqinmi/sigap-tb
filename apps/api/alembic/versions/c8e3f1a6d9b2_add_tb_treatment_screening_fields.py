"""Add previous TB treatment screening fields.

Revision ID: c8e3f1a6d9b2
Revises: b2d7e4f9a1c6
Create Date: 2026-12-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c8e3f1a6d9b2"
down_revision: Union[str, Sequence[str], None] = "b2d7e4f9a1c6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "patient_screenings",
        sa.Column(
            "previous_tb_treatment",
            postgresql.ENUM(
                "ya",
                "tidak",
                "tidak_diketahui",
                name="screening_answer",
                create_type=False,
            ),
            server_default=sa.text("'tidak_diketahui'"),
            nullable=False,
        ),
    )
    op.add_column(
        "patient_screenings",
        sa.Column("last_tb_medication_date", sa.Date(), nullable=True),
    )
    op.add_column(
        "patient_screenings",
        sa.Column("recent_complaints", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("patient_screenings", "recent_complaints")
    op.drop_column("patient_screenings", "last_tb_medication_date")
    op.drop_column("patient_screenings", "previous_tb_treatment")
