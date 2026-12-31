from typing import Literal, Optional

from core.agent.models import (
    SENSITIVE,
    conversational_llm,
    decision_model,
    reasoning_llm,
    tools,
)
from core.agent.retriever import search_guidelines
from langchain_core.decisions import Choice, Noul
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt


# States
class AgentState(MessagesState):
    route: Literal["conversational", "reasoning"]
    needs_human_review: bool
    confidence: float
    retrieved_context: Optional[str]
    citations: Optional[list[dict]]
    allow_guidelines: bool


# Nodes
def route_llm(state: AgentState) -> Command[Literal["call_llm"]]:
    """Route LLM to conversational mode or reasoning mode based on the tasks complexity."""
    last_message = state["messages"][-1].content

    decision = decision_model.invoke(
        {
            "state": last_message,
            "questions": {
                "route": Choice(
                    instructions="Determine the appropriate LLM route based on the complexity of the task.",
                    criteria={
                        "conversational": "general question, greetings, schedule, or summary",
                        "reasoning": "deep clinical analysis, drug interactions, comorbidities, or risk evaluation",
                    },
                ),
                "is_emergency": Noul(
                    instructions="Is input indicated as a medical emergency / need human intervention.",
                ),
            },
        }
    )

    routed_model = decision.choices["route"]
    emergency_prob = decision.nouls["is_emergency"].noul

    return Command(
        goto="call_llm",
        update={
            "route": routed_model.choice,
            "needs_human_review": emergency_prob > 0.5,
            "confidence": routed_model.confidence,
        },
    )


def call_llm(state: AgentState) -> dict:
    """LLM decides whether to call a tool or not"""

    context = state.get("retrieved_context", "")
    system_prompt = f"""Kamu adalah asisten triase klinis TB (SIGAP-TB).
        Gunakan referensi pedoman medis berikut sebagai dasar jawabanmu. Jika informasi tidak ada di referensi, katakan dengan jelas bahwa perlu konfirmasi dokter/nakes.

        REFERENSI PEDOMAN:
        {context}
    """

    llm = conversational_llm if state["route"] == "conversational" else reasoning_llm

    res = llm.invoke([SystemMessage(content=system_prompt)] + state["messages"])
    return {
        "messages": [res],
    }


def retrieve(state: AgentState) -> dict:
    last_message = state["messages"][-1]
    query = last_message.content if hasattr(last_message, "content") else str(last_message)

    results = search_guidelines(query, top_k=4) if state.get("allow_guidelines") else []

    if not results:
        return {
            "retrieved_context": "",
            "citations": [],
        }

    context_blocks = []
    for i, item in enumerate(results, start=1):
        page_info = f" (hal. {item['page']})" if item.get("page") else ""
        context_blocks.append(f"[Sumber {i}: {item['source']}{page_info}]\n{item['content']}")

    return {
        "retrieved_context": "\n\n---\n\n".join(context_blocks),
        "citations": results,
    }


def approval(state: AgentState) -> Command[Literal["tools", "call_llm"]]:
    last = state["messages"][-1]
    risky = last.tool_calls

    if risky:
        decision = interrupt({"actions": risky})
        if decision != "approve" or any(c["name"] not in SENSITIVE for c in risky):
            rejected = [
                ToolMessage(content="Rejected, tool action not approved.", tool_call_id=c["id"])
                for c in last.tool_calls
            ]
            return Command(goto="call_llm", update={"messages": rejected})

    return Command(goto="tools")


def should_continue(state: AgentState):
    last = state["messages"][-1]
    return "approval" if getattr(last, "tool_calls", None) else END


# Graph
builder = StateGraph(AgentState)
builder.add_node("retrieve", retrieve)
builder.add_node("route_llm", route_llm)
builder.add_node("call_llm", call_llm)
builder.add_node("approval", approval)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "route_llm")
builder.add_conditional_edges("call_llm", should_continue, ["approval", END])
builder.add_edge("tools", "call_llm")

graph = builder.compile(checkpointer=MemorySaver())
