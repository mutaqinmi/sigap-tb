"""Record self-reported activity and isolate shared-account chat contexts."""

import sqlalchemy as sa
from alembic import op

revision = "a70b816fb032"
down_revision = "e752baf1d903"
branch_labels = None
depends_on = None


def open_chat_index(columns):
    op.create_index(
        "uq_open_complaint_chat",
        "agent_threads",
        columns,
        unique=True,
        postgresql_where=sa.text("chat_state IN ('draft','submitted')"),
    )


def upgrade():
    op.add_column("complaints", sa.Column("reported_role", sa.String()))
    op.add_column("medication_intake_confirmations", sa.Column("confirmed_role", sa.String()))
    op.add_column(
        "agent_threads",
        sa.Column("is_companion", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.drop_index("uq_open_complaint_chat", table_name="agent_threads")
    open_chat_index(["owner_id", "patient_id", "is_companion"])


def downgrade():
    op.drop_index("uq_open_complaint_chat", table_name="agent_threads")
    # Archive companion drafts instead of resuming them as the patient.
    op.execute("""
        UPDATE agent_threads SET chat_state = 'closed', checkpoint = NULL
        WHERE is_companion AND chat_state IN ('draft','submitted')
    """)
    open_chat_index(["owner_id", "patient_id"])
    op.drop_column("agent_threads", "is_companion")
    op.drop_column("medication_intake_confirmations", "confirmed_role")
    op.drop_column("complaints", "reported_role")
