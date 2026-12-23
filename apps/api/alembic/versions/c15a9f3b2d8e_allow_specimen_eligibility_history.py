"""Allow multiple specimen eligibility checks over time.

Revision ID: c15a9f3b2d8e
Revises: b7a3d8e41c92
Create Date: 2026-12-22

"""
from typing import Sequence, Union

from alembic import op


revision: str = "c15a9f3b2d8e"
down_revision: Union[str, Sequence[str], None] = "b7a3d8e41c92"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        UPDATE specimens
        SET storage_deadline_at = collected_at + CASE storage_method::text
            WHEN 'suhu_ruangan' THEN INTERVAL '24 hours'
            WHEN 'refrigerator' THEN INTERVAL '7 days'
        END
        WHERE storage_deadline_at IS NULL
          AND storage_method IS NOT NULL
        """
    )
    op.drop_constraint(
        "specimen_eligibility_checks_specimen_id_key",
        "specimen_eligibility_checks",
        type_="unique",
    )
    op.create_index(
        "ix_specimen_eligibility_checks_specimen_id",
        "specimen_eligibility_checks",
        ["specimen_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_specimen_eligibility_checks_specimen_id",
        table_name="specimen_eligibility_checks",
    )
    op.create_unique_constraint(
        "specimen_eligibility_checks_specimen_id_key",
        "specimen_eligibility_checks",
        ["specimen_id"],
    )
