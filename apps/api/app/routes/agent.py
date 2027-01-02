from datetime import UTC, datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from core.services.conversations import active_thread, history, converse, close_chat
from core.agent.clinical import acknowledgement
from core.databases.engine import get_db
from core.databases.models import User, UserRole
from core.databases.models.workflows import AgentThread
from core.databases.schemas import Version
from core.services.auth import current_user
from core.services.clinical import resume_review
from core.services.complaints import SAFETY_MESSAGE, emergency, record_complaint
from core.services.events import audit
from core.services.patient_access import get_accessible_patient
from fastapi import APIRouter, Depends, Header, HTTPException, Query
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


class ChatTurn(BaseModel):
    id: int
    message: str
    reply: str


class ComplaintHistory(BaseModel):
    version: int | None = None
    draft: bool = False
    before: int | None = None
    thread_id: UUID | None
    turns: list[ChatTurn]


class ChatRequest(BaseModel):
    conversational: bool = False
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=4000)
    thread_id: UUID


class ResumeRequest(Version):
    model_config = ConfigDict(extra="forbid")
    thread_id: UUID
    action_id: UUID
    decision: Literal["approve", "reject"]
    expected_session_id: UUID | None = Field(
        None, description="Required when approving an appointment"
    )


class Action(BaseModel):
    name: Literal["lookup_guideline"]
    args: dict[str, str]


class Reply(BaseModel):
    chat_closed: bool = False
    draft: bool = False
    thread_id: UUID | None = None
    turn_id: int | None = None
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
    if not thread or thread.owner_id != user.id or thread.is_companion != bool(user.is_companion):
        raise HTTPException(404, "Thread not found")
    return thread, context(db, user, thread)


@agent_router.post("/threads", response_model=ThreadRead, status_code=201)
def new_thread(payload: ThreadCreate, db: DB, user: Actor):
    context(db, user, payload)
    thread = AgentThread(
        owner_id=user.id, is_companion=bool(user.is_companion), **payload.model_dump()
    )
    db.add(thread)
    db.commit()
    return thread


@agent_router.post("/threads/{thread_id}/close")
def close_complaint_chat(
    thread_id: UUID, payload: Version, db: DB, user: Actor
) -> ComplaintHistory:
    thread, _ = owned(db, user, thread_id)
    if (
        thread.purpose != "complaint"
        or thread.simulation
        or thread.chat_state not in ("draft", "submitted")
        or thread.version != payload.expected_version
    ):
        raise HTTPException(409, "Conversation changed. Reload the conversation.")
    close_chat(thread)
    db.commit()
    return ComplaintHistory(thread_id=None, turns=[])


@agent_router.get("/complaint-history")
def complaint_history(
    patient_id: UUID,
    db: DB,
    user: Actor,
    active_only: bool = False,
    before: int | None = Query(None, ge=1),
    limit: int = Query(40, ge=1, le=100),
) -> ComplaintHistory:
    get_accessible_patient(db, patient_id, user)
    thread = active_thread(db, user, patient_id)
    if active_only and not thread:
        return ComplaintHistory(thread_id=None, turns=[])
    rows, cursor = history(
        db, user, patient_id, before, limit, thread_id=thread.id if active_only else None
    )
    return ComplaintHistory(
        thread_id=thread.id if thread else None,
        version=thread.version if thread else None,
        draft=bool(thread and thread.chat_state == "draft"),
        before=cursor,
        turns=[ChatTurn(id=row.id, message=row.message, reply=row.reply) for row in rows],
    )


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
    from core.agent.checkpoints import run_graph
    from core.agent.graph import builder

    return run_graph(builder, thread, command)


def invoke(db, thread, command):
    try:
        result = invoke_graph(thread, command)
        data = _format_graph_result(result)
    except Exception:  # noqa: BLE001 - fail closed at the provider boundary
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
    if thread.purpose == "guideline":
        audit(
            db,
            db.get(User, thread.owner_id),
            thread,
            "guideline_response",
            status=reply.status,
            evidence=[r["id"] for r in result.get("citations") or []],
            action_id=str(thread.action_id) if thread.action_id else None,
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
    if thread.purpose != "complaint" and emergency(payload.message):
        return Reply(
            status="completed",
            simulation=thread.simulation,
            version=thread.version,
            route="emergency",
            needs_human_review=True,
            reply=SAFETY_MESSAGE,
        )
    if thread.action_id:
        if not thread.expires_at or thread.expires_at > datetime.now(UTC):
            raise HTTPException(409, "Pending review")
        thread.checkpoint = thread.expires_at = thread.action_id = None
    if thread.purpose == "complaint":
        if thread.simulation:
            return Reply(
                status="completed", simulation=True, version=thread.version, reply=SAFETY_MESSAGE
            )
        if not key:
            raise HTTPException(422, "Idempotency-Key required")
        if payload.conversational:
            thread, turn, complaint, urgent = converse(
                db, user, patient, thread, payload.message, key
            )
            db.commit()
            return Reply(
                status="completed",
                simulation=False,
                version=thread.version,
                thread_id=thread.id,
                turn_id=turn.id,
                chat_closed=thread.chat_state == "closed",
                draft=thread.chat_state == "draft",
                complaint_id=complaint.id if complaint else None,
                reply=turn.reply,
                route="emergency" if urgent else "complaint",
                needs_human_review=complaint is not None,
            )
        complaint = record_complaint(db, user, patient, payload.message, key, thread.id)
        thread.version += 1
        db.commit()
        return Reply(
            status="completed",
            simulation=False,
            version=thread.version,
            complaint_id=complaint.id,
            reply=acknowledgement(payload.message),
            route="emergency" if emergency(payload.message) else "complaint",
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
    review = resume_review(db, user, payload)
    if review:
        db.commit()
        approved = {
            "move_visit": "Jadwal kunjungan diubah.",
            "book_visit": "Kunjungan dijadwalkan.",
            "notify_health_worker": "Permintaan tindak lanjut dikirim.",
        }
        return Reply(
            status="completed",
            version=review.version,
            simulation=False,
            complaint_id=review.complaint_id,
            route="clinical_review",
            reply=approved[review.assessment["proposal"]]
            if review.status == "approved"
            else "Usulan ditolak.",
        )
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
    audit(
        db,
        user,
        thread,
        "guideline_decision",
        decision=payload.decision,
        action_id=str(thread.action_id),
    )
    return invoke(db, thread, Command(resume=payload.decision))
