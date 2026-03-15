from fastapi import APIRouter
from pydantic import BaseModel

from langgraph.types import Command

from services.agentic.book_court.workflow import graph
from services.agentic.book_court.state import BookCourtState

router = APIRouter()


class BookCourtRequest(BaseModel):
    message: str
    user_id: str
    thread_id: str


class BookCourtConfirmRequest(BaseModel):
    thread_id: str
    message: str


@router.post("/book-court")
async def book_court(body: BookCourtRequest):
    config = {"configurable": {"thread_id": body.thread_id}}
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


@router.post("/book-court/confirm")
async def confirm_booking(body: BookCourtConfirmRequest):
    config = {"configurable": {"thread_id": body.thread_id}}
    result = graph.invoke(Command(resume=body.message), config=config)
    return {"response": result["messages"][-1].content}
