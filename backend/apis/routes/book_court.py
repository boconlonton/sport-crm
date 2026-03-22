from fastapi import APIRouter
from pydantic import BaseModel

from langgraph.types import Command

from services.agentic.book_court.workflow import graph
from services.agentic.book_court.state import BookCourtState
from services.agentic.book_court_v2.workflow import graph as graph_v2
from services.agentic.book_court_v2.state import BookingState

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    user_id: str
    thread_id: str


@router.post("/chat")
async def chat(body: ChatRequest):
    config = {"configurable": {"thread_id": body.thread_id}}

    state = graph.get_state(config)
    is_interrupted = bool(state.next)

    if is_interrupted:
        result = graph.invoke(Command(resume=body.message), config=config)
    else:
        initial_state = BookCourtState(
            messages=[],
            user_id=body.user_id,
            original_message=body.message,
            number_of_steps=0,
            status="pending",
            response=None,
            booking_date=None,
            booking_time_from=None,
            booking_time_to=None,
            number_of_courts=None,
            available_courts=None,
            confirmed=None,
        )
        result = graph.invoke(initial_state, config=config)

    return {"response": result["messages"][-1].content, "thread_id": body.thread_id}


@router.post("/v2/chat")
async def chat_v2(body: ChatRequest):
    config = {"configurable": {"thread_id": body.thread_id}}

    state = graph_v2.get_state(config)
    is_interrupted = bool(state.next)

    if is_interrupted:
        result = graph_v2.invoke(Command(resume=body.message), config=config)
    else:
        initial_state = BookingState(
            messages=[body.message],
            user_id=body.user_id,
            original_message=body.message,
            number_of_steps=0,
            status="pending",
            response=None,
            booking={},
        )
        result = graph_v2.invoke(initial_state, config=config)
        print(result)

    return {"response": result["messages"][-1].content, "thread_id": body.thread_id}

