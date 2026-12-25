"""Copy test result fields into test reports.

Revision ID: b2d7e4f9a1c6
Revises: a6c2d9e1f4b8
Create Date: 2026-12-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b2d7e4f9a1c6"
down_revision: Union[str, Sequence[str], None] = "a6c2d9e1f4b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("test_reports", sa.Column("patient_id", sa.Uuid(), nullable=True))
    op.add_column("test_reports", sa.Column("exam_date", sa.Date(), nullable=True))
    op.add_column("test_reports", sa.Column("exam_time", sa.Time(), nullable=True))
    op.add_column(
        "test_reports",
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
        "test_reports",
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
        "test_reports",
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
    op.add_column(
        "test_reports",
        sa.Column(
            "method",
            postgresql.ENUM(
                "tcm", "bta", "kultur", "lainnya",
                name="test_method",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column(
        "test_reports",
        sa.Column(
            "result",
            postgresql.ENUM(
                "positif", "negatif", "rif_resisten", "trace", "invalid",
                name="test_result_status",
                create_type=False,
            ),
            nullable=True,
        ),
    )
    op.add_column("test_reports", sa.Column("value", sa.String(length=100), nullable=True))
    op.add_column("test_reports", sa.Column("notes", sa.Text(), nullable=True))
    op.add_column("test_reports", sa.Column("entered_by_id", sa.Uuid(), nullable=True))
    op.add_column(
        "test_reports",
        sa.Column("tested_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_test_reports_patient_id_patients",
        "test_reports",
        "patients",
        ["patient_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_test_reports_entered_by_id_users",
        "test_reports",
        "users",
        ["entered_by_id"],
        ["id"],
        ondelete="SET NULL",
    )

    op.execute(
        """
        UPDATE test_reports AS report
        SET source_test_result_id = (
            SELECT result.id
            FROM test_results AS result
            WHERE result.specimen_id = report.specimen_id
            ORDER BY result.tested_at DESC, result.created_at DESC
            LIMIT 1
        )
        WHERE report.source_test_result_id IS NULL
        """
    )
    op.execute(
        """
        UPDATE test_reports AS report
        SET patient_id = result.patient_id,
            exam_date = result.exam_date,
            exam_time = result.exam_time,
            mycobacterium_tuberculosis_indication =
                result.mycobacterium_tuberculosis_indication,
            quantity = result.quantity,
            rifampicin_resistance = result.rifampicin_resistance,
            method = result.method,
            result = result.result,
            value = result.value,
            notes = result.notes,
            entered_by_id = result.entered_by_id,
            tested_at = result.tested_at
        FROM test_results AS result
        WHERE report.source_test_result_id = result.id
        """
    )
    op.drop_column("test_reports", "source_data")


def downgrade() -> None:
    op.add_column(
        "test_reports",
        sa.Column("source_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.execute(
        """
        UPDATE test_reports
        SET source_data = jsonb_build_object(
            'patient_id', patient_id,
            'exam_date', exam_date,
            'exam_time', exam_time,
            'mycobacterium_tuberculosis_indication', mycobacterium_tuberculosis_indication,
            'quantity', quantity,
            'rifampicin_resistance', rifampicin_resistance,
            'method', method,
            'result', result,
            'value', value,
            'notes', notes,
            'entered_by_id', entered_by_id,
            'tested_at', tested_at
        )
        """
    )
    op.drop_constraint("fk_test_reports_entered_by_id_users", "test_reports", type_="foreignkey")
    op.drop_constraint("fk_test_reports_patient_id_patients", "test_reports", type_="foreignkey")
    for column in (
        "tested_at",
        "entered_by_id",
        "notes",
        "value",
        "result",
        "method",
        "rifampicin_resistance",
        "quantity",
        "mycobacterium_tuberculosis_indication",
        "exam_time",
        "exam_date",
        "patient_id",
    ):
        op.drop_column("test_reports", column)
