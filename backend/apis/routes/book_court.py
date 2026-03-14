from fastapi import APIRouter
from pydantic import BaseModel

from services.agentic.book_court.workflow import graph

router = APIRouter()


class BookCourtRequest(BaseModel):
    message: str


@router.post("/book-court")
async def book_court(body: BookCourtRequest):
    inputs = {"messages": [("user", body.message)]}

    result = graph.invoke(inputs)
    return {"response": result["messages"][-1].content}


