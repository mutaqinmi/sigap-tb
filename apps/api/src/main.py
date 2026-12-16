from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langgraph.types import Command

from core.graph import graph

app = FastAPI()


class InvokeRequest(BaseModel):
    messages: str
    thread_id: str = "t1"


class ResumeRequest(BaseModel):
    thread_id: str
    resume: Any


async def jalankan(payload, thread_id: str):
    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = await graph.ainvoke(payload, config)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return {
        "messages": [msg.text for msg in result["messages"]],
        "__interrupt__": [
            {"id": i.id, "value": i.value}
            for i in result.get("__interrupt__", [])
        ],
    }


@app.post("/invoke")
async def invoke_graph(request: InvokeRequest):
    state = {"messages": [{"role": "user", "content": request.messages}]}
    return await jalankan(state, request.thread_id)


@app.post("/resume")
async def resume_graph(request: ResumeRequest):
    return await jalankan(Command(resume=request.resume), request.thread_id)