"""LangGraph model/tool loop for interview turns."""

from collections.abc import Callable

from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode


def build_interview_graph(
    model: BaseChatModel,
    tools: list[Callable],
):
    model_with_tools = model.bind_tools(tools)

    def call_model(state: MessagesState) -> dict:
        response = model_with_tools.invoke(state["messages"])
        return {"messages": [response]}

    def route_after_model(state: MessagesState) -> str:
        latest = state["messages"][-1]
        return "tools" if getattr(latest, "tool_calls", None) else END

    workflow = StateGraph(MessagesState)
    workflow.add_node("assistant", call_model)
    workflow.add_node("tools", ToolNode(tools))
    workflow.add_edge(START, "assistant")
    workflow.add_conditional_edges(
        "assistant",
        route_after_model,
        {"tools": "tools", END: END},
    )
    workflow.add_edge("tools", "assistant")
    return workflow.compile(checkpointer=InMemorySaver())
