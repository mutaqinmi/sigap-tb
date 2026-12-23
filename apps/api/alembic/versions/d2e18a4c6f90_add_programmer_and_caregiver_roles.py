"""Add TB programmer and caregiver user roles.

Revision ID: d2e18a4c6f90
Revises: c15a9f3b2d8e
Create Date: 2026-12-22

"""
from typing import Sequence, Union

from alembic import op


revision: str = "d2e18a4c6f90"
down_revision: Union[str, Sequence[str], None] = "c15a9f3b2d8e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'programer_tb'")
    op.execute("ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'pendamping'")


def downgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM users
                WHERE role::text IN ('programer_tb', 'pendamping')
            ) THEN
                RAISE EXCEPTION
                    'Cannot downgrade while programmer or caregiver users exist';
            END IF;
        END
        $$
        """
    )
    op.drop_constraint(
        "ck_users_cluster_required_for_staff",
        "users",
        type_="check",
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN role TYPE VARCHAR(30) USING role::text"
    )
    op.execute(
        "CREATE TYPE user_role_legacy AS ENUM "
        "('admin', 'dokter', 'laboran', 'pasien')"
    )
    op.execute(
        "ALTER TABLE users ALTER COLUMN role TYPE user_role_legacy "
        "USING role::user_role_legacy"
    )
    op.execute("DROP TYPE user_role")
    op.execute("ALTER TYPE user_role_legacy RENAME TO user_role")
    op.create_check_constraint(
        "ck_users_cluster_required_for_staff",
        "users",
        "role IN ('admin', 'pasien') OR cluster_id IS NOT NULL",
    )
