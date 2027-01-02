"""Persist the patient list stage independently of subsequent lab results."""

import sqlalchemy as sa
from alembic import op

revision = "e752baf1d903"
down_revision = "c21db4f09e37"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("patients", sa.Column("stage", sa.String(), nullable=False, server_default="terduga"))
    op.create_check_constraint(
        "ck_patients_stage", "patients", "stage IN ('terduga', 'terindikasi')"
    )
    # Preserve the previous list membership without fabricating a manual confirmation.
    op.execute("""
        UPDATE patients SET stage = 'terindikasi'
        WHERE EXISTS (
            SELECT 1 FROM test_results
            WHERE test_results.patient_id = patients.id
              AND test_results.mycobacterium_tuberculosis_indication = 'terdeteksi'
        )
    """)


def downgrade():
    op.drop_constraint("ck_patients_stage", "patients", type_="check")
    op.drop_column("patients", "stage")
