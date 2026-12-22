"""Add collection details to specimens.

Revision ID: 9c15ef1b27a4
Revises: e3e7e2dd9d40
Create Date: 2026-12-20

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "9c15ef1b27a4"
down_revision: Union[str, Sequence[str], None] = "e3e7e2dd9d40"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add specimen test, storage, and examining-facility fields."""
    specimen_test_method = postgresql.ENUM(
        "tcm", "mikroskopis", name="specimen_test_method"
    )
    specimen_storage_method = postgresql.ENUM(
        "suhu_ruangan", "refrigerator", name="specimen_storage_method"
    )
    specimen_test_method.create(op.get_bind(), checkfirst=True)
    specimen_storage_method.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "specimens",
        sa.Column(
            "test_method",
            postgresql.ENUM(
                "tcm",
                "mikroskopis",
                name="specimen_test_method",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "specimens",
        sa.Column(
            "storage_method",
            postgresql.ENUM(
                "suhu_ruangan",
                "refrigerator",
                name="specimen_storage_method",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "specimens",
        sa.Column("examining_cluster_id", sa.Uuid(), nullable=True),
    )
    op.create_foreign_key(
        "fk_specimens_examining_cluster_id_clusters",
        "specimens",
        "clusters",
        ["examining_cluster_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """Remove the added specimen collection fields."""
    op.drop_constraint(
        "fk_specimens_examining_cluster_id_clusters",
        "specimens",
        type_="foreignkey",
    )
    op.drop_column("specimens", "examining_cluster_id")
    op.drop_column("specimens", "storage_method")
    op.drop_column("specimens", "test_method")
    postgresql.ENUM(name="specimen_storage_method").drop(
        op.get_bind(), checkfirst=True
    )
    postgresql.ENUM(name="specimen_test_method").drop(
        op.get_bind(), checkfirst=True
    )
