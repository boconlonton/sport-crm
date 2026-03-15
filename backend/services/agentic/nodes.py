from langchain_core.messages import ToolMessage
from langchain_core.runnables import RunnableConfig

from services.agentic.state import BaseAgentState as AgentState
from services.agentic.models.hf_model import model


def call_model(state: AgentState, config: RunnableConfig):
    response = model.invoke(state["messages"], config=config)
    return {"messages": response}


def make_call_tool(tools: list):
    tools_by_name = {tool.name: tool for tool in tools}

    def call_tool(state: AgentState):
        outputs = []
        for tool_call in state["messages"][-1].tool_calls:
            tool = tools_by_name[tool_call["name"]]
            result = tool.invoke(tool_call["args"])
            outputs.append(ToolMessage(content=str(result), tool_call_id=tool_call["id"]))
        return {"messages": outputs}

    return call_tool


def should_continue(state: AgentState):
    messages = state["messages"]
    if not messages[-1].tool_calls:
        return "end"
    return "continue"
