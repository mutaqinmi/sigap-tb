"""Add facility methods and batch expiry, preserve historical ordering."""

import sqlalchemy as sa

from alembic import op

revision = "ae84e120a813"
down_revision = "ffbf1c20fe82"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("clusters", sa.Column("supported_methods", sa.JSON()))
    op.add_column("sample_batches", sa.Column("expires_at", sa.DateTime(timezone=True)))
    op.add_column(
        "sample_batches", sa.Column("version", sa.Integer(), nullable=False, server_default="1")
    )
    op.execute("""
        WITH ranked AS (
            SELECT id, row_number() OVER (PARTITION BY patient_id ORDER BY checked_at,id) AS position
            FROM patient_screenings
        )
        UPDATE patient_screenings AS screening SET version=ranked.position
        FROM ranked WHERE ranked.id=screening.id
    """)
    op.execute("""
        UPDATE sample_batches AS batch SET expires_at=(
            SELECT min(s.storage_deadline_at) FROM sample_batch_items i
            JOIN specimens s ON s.id=i.specimen_id WHERE i.batch_id=batch.id
        )
    """)


def downgrade():
    op.drop_column("sample_batches", "version")
    op.drop_column("sample_batches", "expires_at")
    op.drop_column("clusters", "supported_methods")
