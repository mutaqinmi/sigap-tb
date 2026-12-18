from typing import Literal
from apps.api.app.core.agent.llm import llm, tools, SENSITIVE
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.graph import StateGraph, MessagesState, START, END
from langgraph.prebuilt import ToolNode
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import interrupt, Command

# Nodes
def call_llm(state: MessagesState):
    """LLM decides whether to call a tool or not"""

    return {
        "messages": [
            llm.invoke([
                    SystemMessage(
                        "You're an AI assistant that can execute commands in the terminal.\n"
                        "- Call tool just for need data or real action from user's computer.\n"
                        "- Don't call tool for just narration or status (like echo).\n"
                        "- For general question, use the LLM directly.\n"
                        "- if you want to measure something, run a command that can measure it, don't just guess.\n"
                    )
                ]
                + state["messages"]
            )
        ]
    }

def approval(state: MessagesState) -> Command[Literal["tools", "call_llm"]]:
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

def should_continue(state: MessagesState):
    return "approval" if state["messages"][-1].tool_calls else END

# Graph
builder = StateGraph(MessagesState)
builder.add_node("call_llm", call_llm)
builder.add_node("approval", approval)
builder.add_node("tools", ToolNode(tools))

builder.add_edge(START, "call_llm")
builder.add_conditional_edges("call_llm", should_continue, ["approval", END])
builder.add_edge("tools", "call_llm")

graph = builder.compile(checkpointer=MemorySaver())