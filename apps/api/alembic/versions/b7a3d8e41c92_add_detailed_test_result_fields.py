"""Add detailed result fields to test results.

Revision ID: b7a3d8e41c92
Revises: 9c15ef1b27a4
Create Date: 2026-12-21

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b7a3d8e41c92"
down_revision: Union[str, Sequence[str], None] = "9c15ef1b27a4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add detailed examination and result fields."""
    indication_enum = postgresql.ENUM(
        "terdeteksi",
        "tidak terdeteksi",
        "tidak valid",
        name="mycobacterium_tuberculosis_indication",
    )
    quantity_enum = postgresql.ENUM(
        "rendah", "sedang", "tinggi", name="test_result_quantity"
    )
    rifampicin_enum = postgresql.ENUM(
        "terdeteksi",
        "indeterminate",
        "tidak terdeteksi",
        name="rifampicin_resistance",
    )
    indication_enum.create(op.get_bind(), checkfirst=True)
    quantity_enum.create(op.get_bind(), checkfirst=True)
    rifampicin_enum.create(op.get_bind(), checkfirst=True)

    op.add_column(
        "test_results",
        sa.Column("patient_id", sa.Uuid(), nullable=True),
    )
    op.add_column("test_results", sa.Column("exam_date", sa.Date(), nullable=True))
    op.add_column("test_results", sa.Column("exam_time", sa.Time(), nullable=True))
    op.add_column(
        "test_results",
        sa.Column(
            "mycobacterium_tuberculosis_indication",
            postgresql.ENUM(
                "terdeteksi",
                "tidak terdeteksi",
                "tidak valid",
                name="mycobacterium_tuberculosis_indication",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "test_results",
        sa.Column(
            "quantity",
            postgresql.ENUM(
                "rendah",
                "sedang",
                "tinggi",
                name="test_result_quantity",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "test_results",
        sa.Column(
            "rifampicin_resistance",
            postgresql.ENUM(
                "terdeteksi",
                "indeterminate",
                "tidak terdeteksi",
                name="rifampicin_resistance",
                create_type=False,
            ),
            nullable=True,
        ),
    )

    op.execute(
        sa.text(
            """
            UPDATE test_results AS tr
            SET patient_id = specimen.patient_id,
                exam_date = tr.tested_at::date,
                exam_time = tr.tested_at::time,
                mycobacterium_tuberculosis_indication =
                    CASE tr.result::text
                        WHEN 'positif' THEN 'terdeteksi'
                        WHEN 'rif_resisten' THEN 'terdeteksi'
                        WHEN 'trace' THEN 'terdeteksi'
                        WHEN 'negatif' THEN 'tidak terdeteksi'
                        WHEN 'invalid' THEN 'tidak valid'
                    END::mycobacterium_tuberculosis_indication,
                quantity = CASE tr.result::text
                    WHEN 'trace' THEN 'rendah'
                END::test_result_quantity,
                rifampicin_resistance = CASE tr.result::text
                    WHEN 'rif_resisten' THEN 'terdeteksi'
                END::rifampicin_resistance
            FROM specimens AS specimen
            WHERE specimen.id = tr.specimen_id
            """
        )
    )

    op.alter_column("test_results", "patient_id", nullable=False)
    op.alter_column("test_results", "exam_date", nullable=False)
    op.alter_column("test_results", "exam_time", nullable=False)
    op.alter_column(
        "test_results",
        "mycobacterium_tuberculosis_indication",
        nullable=False,
    )
    op.create_foreign_key(
        "fk_test_results_patient_id_patients",
        "test_results",
        "patients",
        ["patient_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(
        "ix_test_results_patient_id", "test_results", ["patient_id"], unique=False
    )


def downgrade() -> None:
    """Remove detailed examination and result fields."""
    op.drop_index("ix_test_results_patient_id", table_name="test_results")
    op.drop_constraint(
        "fk_test_results_patient_id_patients", "test_results", type_="foreignkey"
    )
    op.drop_column("test_results", "rifampicin_resistance")
    op.drop_column("test_results", "quantity")
    op.drop_column("test_results", "mycobacterium_tuberculosis_indication")
    op.drop_column("test_results", "exam_time")
    op.drop_column("test_results", "exam_date")
    op.drop_column("test_results", "patient_id")
    postgresql.ENUM(name="rifampicin_resistance").drop(
        op.get_bind(), checkfirst=True
    )
    postgresql.ENUM(name="test_result_quantity").drop(
        op.get_bind(), checkfirst=True
    )
    postgresql.ENUM(name="mycobacterium_tuberculosis_indication").drop(
        op.get_bind(), checkfirst=True
    )
