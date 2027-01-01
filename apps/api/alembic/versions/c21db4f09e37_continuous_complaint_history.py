"""Separate complaint conversation history from LangGraph working memory."""

import sqlalchemy as sa
from alembic import op
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

revision = "c21db4f09e37"
down_revision = "b51071ce20fd"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("agent_threads", sa.Column("chat_state", sa.String()))
    op.create_check_constraint(
        "ck_chat_state", "agent_threads", "chat_state IN ('draft','submitted','closed')"
    )
    messages = op.create_table(
        "agent_messages",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "thread_id",
            sa.Uuid(),
            sa.ForeignKey("agent_threads.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("request_key", sa.String(), nullable=False),
        sa.Column("message", sa.String(), nullable=False),
        sa.Column("reply", sa.String(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("thread_id", "request_key"),
    )
    db = op.get_bind()
    codec = JsonPlusSerializer(allowed_msgpack_modules=[])
    # Legacy turns only have a thread creation time. Preserve their array order.
    rows = db.execute(
        sa.text("""
        SELECT id, created_at, checkpoint,
               row_number() OVER (PARTITION BY owner_id, patient_id ORDER BY created_at DESC,id DESC) AS position
        FROM agent_threads WHERE purpose='complaint' AND NOT simulation
          AND patient_id IS NOT NULL AND checkpoint IS NOT NULL
        ORDER BY created_at,id
    """)
    )
    for row in rows:
        checkpoint, _, _ = codec.loads_typed(("msgpack", bytes(row.checkpoint)))
        state = checkpoint["channel_values"]
        turns = state.get("turns", [])
        if turns:
            db.execute(
                messages.insert(),
                [
                    dict(
                        thread_id=row.id,
                        request_key=t["key"],
                        message=t["message"],
                        reply=t["reply"],
                        created_at=row.created_at,
                    )
                    for t in turns
                ],
            )
        status = "closed"
        if row.position == 1:
            status = "draft" if state.get("pending") else "submitted"
        db.execute(
            sa.text("UPDATE agent_threads SET chat_state=:status WHERE id=:id"),
            dict(status=status, id=row.id),
        )
    op.create_index(
        "uq_open_complaint_chat",
        "agent_threads",
        ["owner_id", "patient_id"],
        unique=True,
        postgresql_where=sa.text("chat_state IN ('draft','submitted')"),
    )


def downgrade():
    op.drop_index("uq_open_complaint_chat", table_name="agent_threads")
    op.drop_table("agent_messages")
    op.drop_constraint("ck_chat_state", "agent_threads", type_="check")
    op.drop_column("agent_threads", "chat_state")
