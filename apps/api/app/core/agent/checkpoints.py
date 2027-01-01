"""Persist the latest root checkpoint and interrupt writes with the business transaction."""

from collections import defaultdict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.types import Command


def run_graph(builder, row, command, *, retain=True, validate=None):
    # The caller holds the thread/review row lock. No SQLAlchemy session is handed
    # to LangGraph's parallel checkpoint writers. Only committed boundaries survive.
    saver = InMemorySaver(serde=JsonPlusSerializer(allowed_msgpack_modules=[]))
    config = {
        "configurable": {"thread_id": str(row.id), "checkpoint_ns": ""},
        "recursion_limit": 24,
    }
    if row.checkpoint:
        saved = saver.serde.loads_typed(("msgpack", row.checkpoint))
        checkpoint, metadata, pending = saved
        if validate:
            validate(checkpoint["channel_values"])
        current = saver.put(config, checkpoint, metadata, checkpoint["channel_versions"])
        writes = defaultdict(list)
        for task_id, channel, value in pending:
            writes[task_id].append((channel, value))
        for task_id, values in writes.items():
            saver.put_writes(current, values, task_id)
    elif isinstance(command, Command):
        raise ValueError("Missing checkpoint")
    graph = builder.compile(checkpointer=saver)
    result = graph.invoke(command, config, durability="sync")
    if retain or result.get("__interrupt__"):
        latest = saver.get_tuple(config)
        kind, data = saver.serde.dumps_typed(
            [latest.checkpoint, latest.metadata, latest.pending_writes or []]
        )
        if kind != "msgpack":
            raise ValueError("Unexpected checkpoint format")
        row.checkpoint = data
    else:
        row.checkpoint = None
    return result


def saved_turns(row):
    if not row or not row.checkpoint:
        return []
    serializer = JsonPlusSerializer(allowed_msgpack_modules=[])
    checkpoint, _, _ = serializer.loads_typed(("msgpack", row.checkpoint))
    return checkpoint["channel_values"].get("turns", [])
