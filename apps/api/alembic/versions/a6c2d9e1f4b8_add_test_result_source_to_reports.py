"""Add source result snapshot to test reports.

Revision ID: a6c2d9e1f4b8
Revises: f3a8c1d4e7b2
Create Date: 2026-12-24

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "a6c2d9e1f4b8"
down_revision: Union[str, Sequence[str], None] = "f3a8c1d4e7b2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "test_reports",
        sa.Column("source_test_result_id", sa.Uuid(), nullable=True),
    )
    op.add_column(
        "test_reports",
        sa.Column("source_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.create_foreign_key(
        "fk_test_reports_source_test_result_id_test_results",
        "test_reports",
        "test_results",
        ["source_test_result_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_unique_constraint(
        "uq_test_reports_source_test_result_id",
        "test_reports",
        ["source_test_result_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_test_reports_source_test_result_id",
        "test_reports",
        type_="unique",
    )
    op.drop_constraint(
        "fk_test_reports_source_test_result_id_test_results",
        "test_reports",
        type_="foreignkey",
    )
    op.drop_column("test_reports", "source_data")
    op.drop_column("test_reports", "source_test_result_id")
