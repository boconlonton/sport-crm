from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from datetime import datetime

from services.agentic.check_weather.workflow import graph

router = APIRouter()


class InvokeRequest(BaseModel):
    message: str


@router.get("/check-weather")
async def stream_check_weather(message: str):
    inputs = {"messages": [("user", f"What is the weather in {message} on {datetime.today()}?")]}

    async def event_generator():
        async for state in graph.astream(inputs, stream_mode="values"):
            last = state["messages"][-1]
            if last.content:
                yield f"data: {last.content}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.post("/check-weather")
async def invoke_check_weather(body: InvokeRequest):
    inputs = {"messages": [("user", f"What is the weather in {body.message} on {datetime.today()}?")]}

    result = graph.invoke(inputs)
    return {"response": result["messages"][-1].content}
