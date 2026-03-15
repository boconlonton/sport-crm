from langgraph.graph import StateGraph, END

from services.agentic.state import BaseAgentState
from services.agentic.nodes import call_model, make_call_tool, should_continue
from services.agentic.check_weather.tools import tools

workflow = StateGraph(BaseAgentState)

workflow.add_node("llm", call_model)
workflow.add_node("tools", make_call_tool(tools))

workflow.set_entry_point("llm")

workflow.add_conditional_edges(
    "llm",
    should_continue,
    {
        "continue": "tools",
        "end": END,
    },
)

workflow.add_edge("tools", "llm")

graph = workflow.compile()