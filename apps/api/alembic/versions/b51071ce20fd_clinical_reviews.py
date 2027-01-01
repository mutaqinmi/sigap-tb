"""Durable agent reviews and optional document vectors."""

import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

from alembic import op

revision = "b51071ce20fd"
down_revision = "ae84e120a813"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.add_column("guideline_chunks", sa.Column("page", sa.Integer()))
    op.add_column("guideline_chunks", sa.Column("embedding", Vector(768)))
    op.add_column("agent_threads", sa.Column("checkpoint", sa.LargeBinary()))
    op.create_table(
        "clinical_reviews",
        sa.Column("id", sa.Uuid(), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "complaint_id",
            sa.Uuid(),
            sa.ForeignKey("complaints.id", ondelete="CASCADE"),
            unique=True,
            nullable=False,
        ),
        sa.Column("status", sa.String(), nullable=False, server_default="queued", index=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("action_id", sa.Uuid(), unique=True),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("assessment", sa.JSON()),
        sa.Column("checkpoint", sa.LargeBinary()),
        sa.Column("patient_facility", sa.Uuid()),
        sa.Column("complaint_updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("clinical_reviews")
    op.drop_column("agent_threads", "checkpoint")
    op.drop_column("guideline_chunks", "embedding")
    op.drop_column("guideline_chunks", "page")
