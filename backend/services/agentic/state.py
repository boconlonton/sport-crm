from typing import Annotated,Sequence, TypedDict, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages  # helper function to add messages to the state


class BaseAgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    number_of_steps: int
    user_id: str
    original_message: str
    response: str | None
    status: Literal["pending", "success", "error"]