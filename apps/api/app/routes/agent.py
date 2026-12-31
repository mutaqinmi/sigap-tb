from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.workflows import AgentThread
from core.databases.schemas import Version
from core.services.auth import current_user
from core.services.complaints import SAFETY_MESSAGE, record_complaint
from core.services.patient_access import get_accessible_patient
from fastapi import APIRouter, Depends, Header, HTTPException
from langgraph.types import Command
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

agent_router = APIRouter(
    prefix="/agent",
    tags=["agent"],
    dependencies=[Depends(current_user)],
)


class ThreadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    purpose: Literal["complaint", "guideline", "general"]
    patient_id: UUID | None = None
    simulation: bool = False


class ThreadRead(ThreadCreate):
    id: UUID
    version: int


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=4000)
    thread_id: UUID


class ResumeRequest(Version):
    model_config = ConfigDict(extra="forbid")
    thread_id: UUID
    action_id: UUID
    decision: Literal["approve", "reject"]


class Action(BaseModel):
    name: Literal["lookup_guideline"]
    args: dict[str, str]


class Reply(BaseModel):
    status: Literal["completed", "interrupted"]
    reply: str | None = None
    actions: list[Action] | None = None
    action_id: UUID | None = None
    version: int
    simulation: bool
    complaint_id: UUID | None = None
    route: str | None = None
    confidence: float | None = None
    needs_human_review: bool | None = None
    model_used: str | None = None
    sources: list[str] = []


DB = Annotated[Session, Depends(get_db)]
Actor = Annotated[User, Depends(current_user)]


def context(db, user, thread):
    if thread.purpose == "complaint":
        if not thread.patient_id:
            raise HTTPException(422, "Patient required")
        return get_accessible_patient(db, thread.patient_id, user)
    if thread.patient_id:
        raise HTTPException(422, "Unexpected patient")
    if thread.purpose == "guideline" and user.role not in (
        UserRole.tb_programmer,
        UserRole.doctor,
        UserRole.lab_technician,
    ):
        raise HTTPException(403, "Staff required")


def owned(db, user, tid):
    thread = db.get(AgentThread, tid, with_for_update=True)
    if not thread or thread.owner_id != user.id:
        raise HTTPException(404, "Thread not found")
    return thread, context(db, user, thread)


@agent_router.post("/threads", response_model=ThreadRead, status_code=201)
def new_thread(payload: ThreadCreate, db: DB, user: Actor):
    context(db, user, payload)
    thread = AgentThread(owner_id=user.id, **payload.model_dump())
    db.add(thread)
    db.commit()
    return thread


def _extract_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict) and block.get("type") == "text"
        )
    return str(content)


def _format_graph_result(result: dict) -> dict:
    if "__interrupt__" in result:
        intr = result["__interrupt__"][0]
        return {
            "status": "interrupted",
            "actions": intr.value["actions"],
            "reply": None,
            "route": result.get("route"),
            "confidence": result.get("confidence"),
            "needs_human_review": result.get("needs_human_review"),
            "model_used": None,
        }

    last_msg = result["messages"][-1]
    meta = getattr(last_msg, "response_metadata", {}) or {}

    return {
        "status": "completed",
        "actions": None,
        "reply": _extract_text(last_msg.content),
        "route": result.get("route"),
        "confidence": result.get("confidence"),
        "needs_human_review": result.get("needs_human_review"),
        "model_used": meta.get("model_name") or meta.get("model"),
    }


def invoke_graph(thread, command):
    from core.agent.graph import graph

    return graph.invoke(command, config={"configurable": {"thread_id": str(thread.id)}})


def invoke(db, thread, command):
    try:
        result = invoke_graph(thread, command)
        data = _format_graph_result(result)
    except Exception:
        raise HTTPException(503, "Agent unavailable") from None
    thread.version += 1
    thread.action_id = None
    thread.expires_at = None
    if data["status"] == "interrupted":
        actions = data["actions"]
        if (
            thread.simulation
            or thread.purpose != "guideline"
            or not actions
            or any(
                a.get("name") != "lookup_guideline"
                or set(a.get("args", {})) != {"question"}
                or not isinstance(a["args"]["question"], str)
                or not 1 <= len(a["args"]["question"]) <= 2000
                for a in actions
            )
        ):
            raise HTTPException(403, "Action not allowed")
        thread.action_id = uuid4()
        thread.expires_at = datetime.now(UTC) + timedelta(minutes=10)
    reply = Reply(
        **data,
        action_id=thread.action_id,
        version=thread.version,
        simulation=thread.simulation,
        sources=[r["source"] for r in result.get("citations") or []],
    )
    db.commit()
    return reply


@agent_router.post("/chat")
def chat_agent(
    payload: ChatRequest,
    db: DB,
    user: Actor,
    key: str | None = Header(None, alias="Idempotency-Key", min_length=1, max_length=128),
) -> Reply:
    thread, patient = owned(db, user, payload.thread_id)
    if thread.action_id:
        raise HTTPException(409, "Pending review")
    if thread.purpose == "complaint":
        if thread.simulation:
            return Reply(
                status="completed", simulation=True, version=thread.version, reply=SAFETY_MESSAGE
            )
        if not key:
            raise HTTPException(422, "Idempotency-Key required")
        complaint = record_complaint(db, user, patient, payload.message, key, thread.id)
        thread.version += 1
        db.commit()
        return Reply(
            status="completed",
            simulation=False,
            version=thread.version,
            complaint_id=complaint.id,
            reply="Keluhan diterima. " + SAFETY_MESSAGE,
            needs_human_review=True,
        )
    return invoke(
        db,
        thread,
        {
            "allow_guidelines": thread.purpose == "guideline" and not thread.simulation,
            "messages": [("user", payload.message)],
        },
    )


@agent_router.post("/resume")
def resume_agent(payload: ResumeRequest, db: DB, user: Actor) -> Reply:
    thread, _ = owned(db, user, payload.thread_id)
    if thread.simulation or thread.purpose != "guideline":
        raise HTTPException(403, "Action not allowed")
    if (
        thread.action_id != payload.action_id
        or thread.version != payload.expected_version
        or not thread.expires_at
        or thread.expires_at <= datetime.now(UTC)
    ):
        raise HTTPException(409, "Expired or stale action")
    return invoke(db, thread, Command(resume=payload.decision))
