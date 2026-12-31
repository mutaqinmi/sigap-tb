"""screening provenance and specimen collection

Revision ID: fc2a6fdb1c22
Revises: d134ea0ab40b
Create Date: 2026-12-31 00:59:49.790997

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "fc2a6fdb1c22"
down_revision: Union[str, Sequence[str], None] = "d134ea0ab40b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "registration_keys",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("user_id", "key"),
    )
    op.add_column(
        "patient_screenings", sa.Column("version", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column("patient_screenings", sa.Column("source_id", sa.Uuid(), nullable=True))
    op.add_column("patient_screenings", sa.Column("reported_by_user_id", sa.Uuid(), nullable=True))
    op.add_column("patient_screenings", sa.Column("reported_role", sa.String(), nullable=True))
    op.add_column(
        "patient_screenings", sa.Column("reported_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column(
        "patient_screenings", sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("patient_screenings", sa.Column("correction_notes", sa.String(), nullable=True))
    op.add_column(
        "patient_screenings", sa.Column("previous_treatment_status", sa.String(), nullable=True)
    )
    op.add_column(
        "patient_screenings", sa.Column("last_treatment_period", sa.String(), nullable=True)
    )
    op.add_column("patient_screenings", sa.Column("symptoms", sa.JSON(), nullable=True))
    op.add_column("patient_screenings", sa.Column("other_symptom", sa.String(), nullable=True))
    op.create_unique_constraint("uq_screening_source", "patient_screenings", ["source_id"])
    op.create_foreign_key(
        "fk_screening_reporter", "patient_screenings", "users", ["reported_by_user_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_screening_source", "patient_screenings", "patient_screenings", ["source_id"], ["id"]
    )
    op.add_column(
        "specimen_eligibility_checks", sa.Column("container_intact", sa.Boolean(), nullable=True)
    )
    op.add_column(
        "specimen_eligibility_checks", sa.Column("label_match", sa.Boolean(), nullable=True)
    )
    op.add_column(
        "specimen_eligibility_checks", sa.Column("sufficient_volume", sa.Boolean(), nullable=True)
    )
    op.add_column(
        "specimen_eligibility_checks", sa.Column("storage_compliant", sa.Boolean(), nullable=True)
    )
    op.add_column("specimens", sa.Column("examination_period", sa.String(), nullable=True))
    op.add_column("specimens", sa.Column("screening_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_specimen_screening", "specimens", "patient_screenings", ["screening_id"], ["id"]
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_specimen_screening", "specimens", type_="foreignkey")
    op.drop_column("specimens", "screening_id")
    op.drop_column("specimens", "examination_period")
    op.drop_column("specimen_eligibility_checks", "storage_compliant")
    op.drop_column("specimen_eligibility_checks", "sufficient_volume")
    op.drop_column("specimen_eligibility_checks", "label_match")
    op.drop_column("specimen_eligibility_checks", "container_intact")
    op.drop_constraint("fk_screening_source", "patient_screenings", type_="foreignkey")
    op.drop_constraint("fk_screening_reporter", "patient_screenings", type_="foreignkey")
    op.drop_constraint("uq_screening_source", "patient_screenings", type_="unique")
    op.drop_column("patient_screenings", "other_symptom")
    op.drop_column("patient_screenings", "symptoms")
    op.drop_column("patient_screenings", "last_treatment_period")
    op.drop_column("patient_screenings", "previous_treatment_status")
    op.drop_column("patient_screenings", "correction_notes")
    op.drop_column("patient_screenings", "verified_at")
    op.drop_column("patient_screenings", "reported_at")
    op.drop_column("patient_screenings", "reported_role")
    op.drop_column("patient_screenings", "reported_by_user_id")
    op.drop_column("patient_screenings", "source_id")
    op.drop_column("patient_screenings", "version")
    op.drop_table("registration_keys")
