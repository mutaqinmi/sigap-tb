from typing import Literal
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from langgraph.types import Command
from core.agent.graph import graph
from core.services.auth import current_user

agent_router = APIRouter(
    prefix="/agent",
    tags=["agent"],
    dependencies=[Depends(current_user)],
)

class ChatRequest(BaseModel):
    message: str
    thread_id: str

class ResumeRequest(BaseModel):
    thread_id: str
    decision: Literal["approve", "reject"]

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


@agent_router.post("/chat")
def chat_agent(payload: ChatRequest) -> dict:
    config = {"configurable": {"thread_id": payload.thread_id}}
    result = graph.invoke(
        {"messages": [("user", payload.message)]},
        config=config,
    )
    return _format_graph_result(result)


@agent_router.post("/resume")
def resume_agent(payload: ResumeRequest) -> dict:
    config = {"configurable": {"thread_id": payload.thread_id}}
    result = graph.invoke(
        Command(resume=payload.decision),
        config=config,
    )
    return _format_graph_result(result)