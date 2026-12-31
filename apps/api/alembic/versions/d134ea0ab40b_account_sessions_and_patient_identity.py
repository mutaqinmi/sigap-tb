"""account sessions and patient identity

Revision ID: d134ea0ab40b
Revises: f7ea04f47c27
Create Date: 2026-12-31 00:57:57.345309

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d134ea0ab40b"
down_revision: Union[str, Sequence[str], None] = "f7ea04f47c27"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "guideline_documents",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("source_code", sa.String(length=100), nullable=False),
        sa.Column("version", sa.String(length=50), nullable=False),
        sa.Column("publisher", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("published_at", sa.Date(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("TRUE"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_code", "version"),
    )
    op.create_table(
        "guideline_chunks",
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_number", sa.Integer(), nullable=False),
        sa.Column("section_title", sa.String(length=255), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("citation", sa.String(length=500), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["document_id"], ["guideline_documents.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_guideline_chunks_document", "guideline_chunks", ["document_id"], unique=False
    )
    op.add_column("patients", sa.Column("email", sa.String(length=150), nullable=True))
    op.add_column(
        "patients",
        sa.Column(
            "code",
            sa.String(length=36),
            server_default=sa.text("gen_random_uuid()::text"),
            nullable=False,
        ),
    )
    op.add_column("patients", sa.Column("clinical_status", sa.String(), nullable=True))
    op.create_unique_constraint("uq_patients_code", "patients", ["code"])
    op.add_column("users", sa.Column("phone_number", sa.String(length=20), nullable=True))
    op.add_column(
        "users", sa.Column("session_version", sa.Integer(), server_default="0", nullable=False)
    )
    op.add_column(
        "users",
        sa.Column(
            "must_change_password", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "must_change_password")
    op.drop_column("users", "session_version")
    op.drop_column("users", "phone_number")
    op.drop_constraint("uq_patients_code", "patients", type_="unique")
    op.drop_column("patients", "clinical_status")
    op.drop_column("patients", "code")
    op.drop_column("patients", "email")
    op.drop_index("ix_guideline_chunks_document", table_name="guideline_chunks")
    op.drop_table("guideline_chunks")
    op.drop_table("guideline_documents")
