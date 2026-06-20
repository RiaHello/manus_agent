"""
AgentState definition for LangGraph workflow.
"""

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class AgentState(TypedDict):
    """
    State definition for the Manus Agent workflow.

    Fields:
    - query: User's input question (e.g., "帮我规划北京3日游")
    - subtasks: List of abstract subtasks decomposed by Planner
    - messages: Chat history (Planner COT reasoning + Executor observations)
    - iteration: Current Planner iteration count (1-4)
    - max_iterations: Maximum Planner iterations (fixed at 4)
    - executor_round: Current Executor round within one iteration (1-2)
    - max_executor_rounds: Maximum Executor rounds per iteration (fixed at 2)
    - next_route: Executor's explicit route decision after execution
    - final_answer: Final travel plan in Markdown format
    - error: Error message if any
    - callback: Callback function for WebSocket status updates
    - manual_control: Enable manual step control (wait for user to click "Next Step")
    - waiting_for_next: Currently waiting for user to trigger next step
    - next_step_event: AsyncIO Event for waiting/signaling next step
    """

    query: str
    subtasks: list[dict[str, Any]]
    messages: Annotated[list[BaseMessage], add_messages]
    iteration: int
    max_iterations: int
    executor_round: int
    max_executor_rounds: int
    next_route: str | None
    final_answer: str | None
    error: str | None
    callback: Any  # Callable for WebSocket updates
    manual_control: bool  # Enable manual step control
    waiting_for_next: bool  # Currently waiting for next step
    next_step_event: Any  # AsyncIO Event for next step signaling


def create_initial_state(
    query: str, callback: Any | None = None, manual_control: bool = False
) -> AgentState:
    """
    Create initial state for the workflow.

    Args:
        query: User's input question
        callback: Optional callback function for status updates
        manual_control: Enable manual step control (wait for user clicks)

    Returns:
        AgentState with default values
    """
    import asyncio

    return AgentState(
        query=query,
        subtasks=[],
        messages=[],
        iteration=0,
        max_iterations=4,
        executor_round=0,
        max_executor_rounds=2,
        next_route=None,
        final_answer=None,
        error=None,
        callback=callback,
        manual_control=manual_control,
        waiting_for_next=False,
        next_step_event=asyncio.Event(),
    )


def normalize_subtask(raw_subtask: Any, index: int = 0) -> dict[str, Any]:
    """
    Normalize legacy string subtasks and new structured subtasks.

    New Planner output should use:
    {
        "title": "...",
        "goal": "...",
        "done_criteria": ["...", "..."]
    }
    """
    if isinstance(raw_subtask, dict):
        title = str(raw_subtask.get("title") or raw_subtask.get("name") or f"子任务{index + 1}")
        goal = str(raw_subtask.get("goal") or title)
        raw_done_criteria = raw_subtask.get("done_criteria") or raw_subtask.get("doneCriteria") or []
        done_criteria = (
            [str(item) for item in raw_done_criteria]
            if isinstance(raw_done_criteria, list)
            else [str(raw_done_criteria)]
        )
        return {
            "title": title,
            "goal": goal,
            "done_criteria": done_criteria or [f"完成：{goal}"],
        }

    title = str(raw_subtask)
    return {
        "title": title,
        "goal": title,
        "done_criteria": [f"完成：{title}"],
    }


def agent_state_snapshot(state: AgentState) -> dict[str, Any]:
    """
    Build a frontend-safe snapshot of the current AgentState.

    Runtime-only fields such as callback and next_step_event are represented by
    readable status values instead of raw Python objects.
    """
    messages = state.get("messages", [])
    return {
        "query": state["query"],
        "subtasks": state["subtasks"],
        "messages": [
            str(message.content) if hasattr(message, "content") else str(message)
            for message in messages
        ],
        "messages_count": len(messages),
        "iteration": state["iteration"],
        "max_iterations": state["max_iterations"],
        "executor_round": state["executor_round"],
        "max_executor_rounds": state["max_executor_rounds"],
        "next_route": state.get("next_route"),
        "final_answer": state["final_answer"],
        "error": state["error"],
        "callback": "configured" if state.get("callback") else None,
        "manual_control": state.get("manual_control", False),
        "waiting_for_next": state.get("waiting_for_next", False),
        "next_step_event": (
            "set"
            if state.get("next_step_event") and state["next_step_event"].is_set()
            else "waiting"
        ),
    }
