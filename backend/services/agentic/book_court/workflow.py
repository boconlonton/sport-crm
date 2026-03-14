from langgraph.graph import StateGraph, END
from langchain_core.messages import AIMessage

from services.agentic.state import AgentState


def stub_node(state: AgentState) -> AgentState:
    return {"messages": [AIMessage(content="Book court feature coming soon.")]}


workflow = StateGraph(AgentState)

workflow.add_node("stub", stub_node)

workflow.set_entry_point("stub")
workflow.add_edge("stub", END)

graph = workflow.compile()
