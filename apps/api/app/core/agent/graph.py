from typing import Literal

from langchain_core.decisions import Choice, Noul
from core.agent.models import conversational_llm, reasoning_llm, decision_model, tools, SENSITIVE
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

SYSTEM_PROMPT = (
    "You're an AI assistant that can execute commands in the terminal.\n"
    "- Call tool just for need data or real action from user's computer.\n"
    "- Don't call tool for just narration or status (like echo).\n"
    "- For general question, use the LLM directly.\n"
    "- if you want to measure something, run a command that can measure it, don't just guess.\n"
)

# States
class AgentState(MessagesState):
    route: Literal["conversational", "reasoning"]
    needs_human_review: bool
    confidence: float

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
                    }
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
    llm = conversational_llm if state["route"] == "conversational" else reasoning_llm

    res = llm.invoke([SystemMessage(content=SYSTEM_PROMPT)] + state["messages"])
    return {
        "messages": [res],
    }

def approval(state: AgentState) -> Command[Literal["tools", "call_llm"]]:
    last = state["messages"][-1]
    risky = [c for c in last.tool_calls if c["name"] in SENSITIVE]

    if risky:
        decision = interrupt({"actions": risky})
        if decision != "approve":
            rejected = [
                ToolMessage(content="Rejected, tool action not approved.",
                            tool_call_id=c["id"])
                for c in last.tool_calls
            ]
            return Command(goto="call_llm", update={"messages": rejected})

    return Command(goto="tools")

def should_continue(state: AgentState):
    last = state["messages"][-1]
    return "approval" if getattr(last, "tool_calls", None) else END

# Graph
builder = StateGraph(AgentState)
builder.add_node("route_llm", route_llm)
builder.add_node("call_llm", call_llm)
builder.add_node("approval", approval)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "route_llm")
builder.add_conditional_edges("call_llm", should_continue, ["approval", END])
builder.add_edge("tools", "call_llm")

graph = builder.compile(checkpointer=MemorySaver())