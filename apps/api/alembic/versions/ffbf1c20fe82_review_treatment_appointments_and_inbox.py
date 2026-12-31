"""review treatment appointments and inbox

Revision ID: ffbf1c20fe82
Revises: fc2a6fdb1c22
Create Date: 2026-12-31 01:01:30.031090

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "ffbf1c20fe82"
down_revision: Union[str, Sequence[str], None] = "fc2a6fdb1c22"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    for label in ("submitted", "returned"):
        op.execute(f"ALTER TYPE report_status ADD VALUE IF NOT EXISTS '{label}'")
    for label in ("trace", "sangat_rendah"):
        op.execute(f"ALTER TYPE test_result_quantity ADD VALUE IF NOT EXISTS '{label}'")
    op.create_table(
        "medications",
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "clinic_sessions",
        sa.Column("cluster_id", sa.Uuid(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("quota", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), server_default="open", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint("quota>=0 AND ends_at>starts_at"),
        sa.ForeignKeyConstraint(
            ["cluster_id"],
            ["clusters.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_clinic_sessions_cluster_id"), "clinic_sessions", ["cluster_id"], unique=False
    )
    op.create_table(
        "notifications",
        sa.Column("recipient_id", sa.Uuid(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["recipient_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("recipient_id", "event", "subject_id"),
    )
    op.create_table(
        "agent_threads",
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("patient_id", sa.Uuid(), nullable=True),
        sa.Column("purpose", sa.String(), nullable=False),
        sa.Column("simulation", sa.Boolean(), nullable=False),
        sa.Column("action_id", sa.Uuid(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["patients.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "appointments",
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("session_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="scheduled", nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["patients.id"],
        ),
        sa.ForeignKeyConstraint(
            ["session_id"],
            ["clinic_sessions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_appointments_patient_id"), "appointments", ["patient_id"], unique=False
    )
    op.create_index(
        op.f("ix_appointments_session_id"), "appointments", ["session_id"], unique=False
    )
    op.create_index(
        "uq_session_patient",
        "appointments",
        ["session_id", "patient_id"],
        unique=True,
        postgresql_where=sa.text("status!='cancelled'"),
    )
    op.create_table(
        "treatments",
        sa.Column("patient_id", sa.Uuid(), nullable=False),
        sa.Column("doctor_id", sa.Uuid(), nullable=False),
        sa.Column("decision_reference", sa.String(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("phase", sa.String(), nullable=False),
        sa.Column("status", sa.String(), server_default="active", nullable=False),
        sa.Column("outcome", sa.String(), nullable=True),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["doctor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["patient_id"],
            ["patients.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_active_treatment",
        "treatments",
        ["patient_id"],
        unique=True,
        postgresql_where=sa.text("status='active'"),
    )
    op.create_table(
        "prescriptions",
        sa.Column("treatment_id", sa.Uuid(), nullable=False),
        sa.Column("medication_id", sa.Uuid(), nullable=False),
        sa.Column("doctor_id", sa.Uuid(), nullable=False),
        sa.Column("dose", sa.String(), nullable=False),
        sa.Column("unit", sa.String(), nullable=False),
        sa.Column("times", sa.JSON(), nullable=False),
        sa.Column("meal_relation", sa.String(), nullable=True),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
        sa.Column("discontinued_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["doctor_id"],
            ["users.id"],
        ),
        sa.ForeignKeyConstraint(
            ["medication_id"],
            ["medications.id"],
        ),
        sa.ForeignKeyConstraint(
            ["treatment_id"],
            ["treatments.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_prescriptions_treatment_id"), "prescriptions", ["treatment_id"], unique=False
    )
    op.create_table(
        "result_attachments",
        sa.Column("result_id", sa.Uuid(), nullable=False),
        sa.Column("uploaded_by_id", sa.Uuid(), nullable=False),
        sa.Column("size", sa.Integer(), nullable=False),
        sa.Column("content", sa.LargeBinary(), nullable=False),
        sa.Column("id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["result_id"],
            ["test_results.id"],
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_id"],
            ["users.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_result_attachments_result_id"), "result_attachments", ["result_id"], unique=False
    )
    op.add_column("complaints", sa.Column("reported_by_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("source", sa.String(), nullable=True))
    op.add_column("complaints", sa.Column("thread_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("destination_id", sa.Uuid(), nullable=True))
    op.add_column("complaints", sa.Column("request_key", sa.String(), nullable=True))
    op.add_column("complaints", sa.Column("proposal", sa.String(), nullable=True))
    op.create_unique_constraint(
        "uq_complaint_request", "complaints", ["reported_by_id", "request_key"]
    )
    op.create_foreign_key(
        "fk_complaint_thread", "complaints", "agent_threads", ["thread_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_complaint_reporter", "complaints", "users", ["reported_by_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_complaint_destination", "complaints", "clusters", ["destination_id"], ["id"]
    )
    op.add_column(
        "medication_intake_confirmations", sa.Column("confirmed_by_id", sa.Uuid(), nullable=True)
    )
    op.create_foreign_key(
        "fk_confirmation_user",
        "medication_intake_confirmations",
        "users",
        ["confirmed_by_id"],
        ["id"],
    )
    op.add_column(
        "medication_schedule_change_requests",
        sa.Column("schedule_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column("medication_schedules", sa.Column("prescription_id", sa.Uuid(), nullable=True))
    op.add_column(
        "medication_schedules", sa.Column("prescription_version", sa.Integer(), nullable=True)
    )
    op.add_column(
        "medication_schedules",
        sa.Column("version", sa.Integer(), server_default="1", nullable=False),
    )
    op.create_index(
        op.f("ix_medication_schedules_prescription_id"),
        "medication_schedules",
        ["prescription_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_schedule_rx", "medication_schedules", "prescriptions", ["prescription_id"], ["id"]
    )
    op.add_column(
        "test_reports", sa.Column("version", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column(
        "test_reports",
        sa.Column("source_version", sa.Integer(), server_default="1", nullable=False),
    )
    op.add_column("test_reports", sa.Column("edited_content", sa.String(), nullable=True))
    op.add_column("test_reports", sa.Column("returned_reason", sa.String(), nullable=True))
    op.add_column("test_reports", sa.Column("submitted_by_id", sa.Uuid(), nullable=True))
    op.add_column(
        "test_reports", sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_foreign_key(
        "fk_report_submitter", "test_reports", "users", ["submitted_by_id"], ["id"]
    )
    op.add_column(
        "test_results", sa.Column("version", sa.Integer(), server_default="1", nullable=False)
    )
    op.add_column("test_results", sa.Column("technical_outcome", sa.String(), nullable=True))
    op.add_column("test_results", sa.Column("previous_attempt_id", sa.Uuid(), nullable=True))
    op.add_column("test_results", sa.Column("reviewer_id", sa.Uuid(), nullable=True))
    op.create_foreign_key("fk_result_reviewer", "test_results", "users", ["reviewer_id"], ["id"])
    op.create_foreign_key(
        "fk_result_previous", "test_results", "test_results", ["previous_attempt_id"], ["id"]
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_result_previous", "test_results", type_="foreignkey")
    op.drop_constraint("fk_result_reviewer", "test_results", type_="foreignkey")
    op.drop_column("test_results", "reviewer_id")
    op.drop_column("test_results", "previous_attempt_id")
    op.drop_column("test_results", "technical_outcome")
    op.drop_column("test_results", "version")
    op.drop_constraint("fk_report_submitter", "test_reports", type_="foreignkey")
    op.drop_column("test_reports", "submitted_at")
    op.drop_column("test_reports", "submitted_by_id")
    op.drop_column("test_reports", "returned_reason")
    op.drop_column("test_reports", "edited_content")
    op.drop_column("test_reports", "source_version")
    op.drop_column("test_reports", "version")
    op.drop_constraint("fk_schedule_rx", "medication_schedules", type_="foreignkey")
    op.drop_index(
        op.f("ix_medication_schedules_prescription_id"), table_name="medication_schedules"
    )
    op.drop_column("medication_schedules", "version")
    op.drop_column("medication_schedules", "prescription_version")
    op.drop_column("medication_schedules", "prescription_id")
    op.drop_column("medication_schedule_change_requests", "schedule_version")
    op.drop_constraint(
        "fk_confirmation_user", "medication_intake_confirmations", type_="foreignkey"
    )
    op.drop_column("medication_intake_confirmations", "confirmed_by_id")
    op.drop_constraint("fk_complaint_destination", "complaints", type_="foreignkey")
    op.drop_constraint("fk_complaint_reporter", "complaints", type_="foreignkey")
    op.drop_constraint("fk_complaint_thread", "complaints", type_="foreignkey")
    op.drop_constraint("uq_complaint_request", "complaints", type_="unique")
    op.drop_column("complaints", "proposal")
    op.drop_column("complaints", "request_key")
    op.drop_column("complaints", "destination_id")
    op.drop_column("complaints", "thread_id")
    op.drop_column("complaints", "source")
    op.drop_column("complaints", "reported_by_id")
    op.drop_index(op.f("ix_result_attachments_result_id"), table_name="result_attachments")
    op.drop_table("result_attachments")
    op.drop_index(op.f("ix_prescriptions_treatment_id"), table_name="prescriptions")
    op.drop_table("prescriptions")
    op.drop_index(
        "uq_active_treatment", table_name="treatments", postgresql_where=sa.text("status='active'")
    )
    op.drop_table("treatments")
    op.drop_index(
        "uq_session_patient",
        table_name="appointments",
        postgresql_where=sa.text("status!='cancelled'"),
    )
    op.drop_index(op.f("ix_appointments_session_id"), table_name="appointments")
    op.drop_index(op.f("ix_appointments_patient_id"), table_name="appointments")
    op.drop_table("appointments")
    op.drop_table("agent_threads")
    op.drop_table("notifications")
    op.drop_index(op.f("ix_clinic_sessions_cluster_id"), table_name="clinic_sessions")
    op.drop_table("clinic_sessions")
    op.drop_table("medications")
