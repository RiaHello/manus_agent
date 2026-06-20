"""
LangGraph workflow: StateGraph with Planner, Executor, and Synthesizer nodes.
"""

from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from pycore.core import get_logger
from src.core.agent_state import AgentState, create_initial_state
from src.core.executor import executor_node
from src.core.planner import planner_node
from src.core.synthesizer import synthesizer_node

logger = get_logger()


def should_continue(state: AgentState) -> Literal["executor", "synthesizer", "end"]:
    """
    Routing function to decide next node.

    Rules:
    - If error exists → end
    - If iteration >= max_iterations → synthesizer
    - Otherwise → executor. Planner has just reset executor state.

    Args:
        state: Current agent state

    Returns:
        Next node name: "executor", "synthesizer", or "end"
    """
    # Check for errors
    if state.get("error"):
        logger.info("Routing: error detected, ending workflow")
        return "end"

    # Check iteration limit
    if state["iteration"] >= state["max_iterations"]:
        logger.info(
            "Routing: max iterations reached, going to synthesizer",
            iteration=state["iteration"],
            max_iterations=state["max_iterations"],
        )
        return "synthesizer"

    # Continue to executor
    logger.info(
        "Routing: continuing to executor",
        iteration=state["iteration"],
        executor_round=state["executor_round"],
    )
    return "executor"


def should_loop_to_planner(state: AgentState) -> Literal["planner", "synthesizer", "executor"]:
    """
    Routing function after executor to decide next step.

    Rules:
    - If error exists → synthesizer
    - If Executor explicitly sets next_route → follow that route
    - Executor round limit is only a safety fallback
    - Otherwise → synthesizer (final answer)

    Args:
        state: Current agent state

    Returns:
        Next node name: "planner", "synthesizer", or "executor"
    """
    if state.get("error"):
        return "synthesizer"

    explicit_next_route = state.get("next_route")
    if explicit_next_route == "planner":
        if state["iteration"] < state["max_iterations"]:
            logger.info(
                "Routing: executor requested planner replanning",
                iteration=state["iteration"],
                executor_round=state["executor_round"],
            )
            return "planner"
        logger.info("Routing: executor requested planner but max iterations reached")
        return "synthesizer"

    if explicit_next_route == "executor":
        logger.info(
            "Routing: executor requested next executor round",
            iteration=state["iteration"],
            executor_round=state["executor_round"],
        )
        return "executor"

    if explicit_next_route == "synthesizer":
        logger.info("Routing: executor requested synthesizer")
        return "synthesizer"

    # Continue executing if not reached max executor rounds
    if state["executor_round"] < state["max_executor_rounds"]:
        logger.info(
            "Routing: continuing executor for next round",
            executor_round=state["executor_round"],
            max_executor_rounds=state["max_executor_rounds"],
        )
        return "executor"

    # Loop back to planner if more iterations available
    if state["executor_round"] >= state["max_executor_rounds"]:
        if state["iteration"] < state["max_iterations"]:
            logger.info("Routing: looping back to planner for next iteration")
            return "planner"

    logger.info("Routing: going to synthesizer for final answer")
    return "synthesizer"


def build_workflow() -> StateGraph:
    """
    Build LangGraph StateGraph with nodes and edges.

    Workflow structure:
    START → Planner → Executor ↔ Planner (loop) → Synthesizer → END

    Returns:
        Compiled StateGraph
    """
    logger.info("Building LangGraph workflow...")

    # Create StateGraph
    workflow = StateGraph(AgentState)

    # Add nodes
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("synthesizer", synthesizer_node)

    # Add edges
    workflow.add_edge(START, "planner")
    workflow.add_conditional_edges(
        "planner",
        should_continue,
        {
            "executor": "executor",
            "synthesizer": "synthesizer",
            "end": END,
        },
    )
    workflow.add_conditional_edges(
        "executor",
        should_loop_to_planner,
        {
            "planner": "planner",
            "synthesizer": "synthesizer",
            "executor": "executor",
        },
    )
    workflow.add_edge("synthesizer", END)

    logger.info("LangGraph workflow built successfully")
    return workflow


async def run_workflow(query: str, callback: Any | None = None, manual_control: bool = False) -> AgentState:
    """
    Run the workflow with initial query.

    Args:
        query: User's input question
        callback: Optional callback function for WebSocket updates
        manual_control: Enable manual step control (wait for user clicks)

    Returns:
        Final state after workflow completion
    """
    logger.info("Starting workflow", query=query, manual_control=manual_control)

    # Create initial state
    initial_state = create_initial_state(query, callback, manual_control)

    # Build and compile workflow
    workflow = build_workflow()
    app = workflow.compile()

    # Run workflow
    try:
        final_state_result = await app.ainvoke(initial_state)
        # Type cast to AgentState
        final_state: AgentState = final_state_result  # type: ignore[assignment]
        final_answer = final_state.get("final_answer") or ""
        logger.info(
            "Workflow completed",
            final_answer_length=len(final_answer),
            error=final_state.get("error"),
        )
        return final_state

    except Exception as e:
        logger.error("Workflow execution failed", error_type=type(e).__name__, detail=str(e))
        raise


async def run_workflow_with_connection(
    query: str,
    callback: Any | None = None,
    manual_control: bool = False,
    next_step_event: Any | None = None,
) -> AgentState:
    """
    Run the workflow with connection-specific next_step event.

    Args:
        query: User's input question
        callback: Optional callback function for WebSocket updates
        manual_control: Enable manual step control (wait for user clicks)
        next_step_event: AsyncIO Event for manual control (must be provided if manual_control=True)

    Returns:
        Final state after workflow completion
    """
    logger.info("Starting workflow with connection", query=query, manual_control=manual_control)

    # Create initial state
    initial_state = create_initial_state(query, callback, manual_control)

    # Override next_step_event if provided
    if next_step_event is not None:
        initial_state["next_step_event"] = next_step_event

    # Build and compile workflow
    workflow = build_workflow()
    app = workflow.compile()

    # Run workflow
    try:
        final_state_result = await app.ainvoke(initial_state)
        # Type cast to AgentState
        final_state: AgentState = final_state_result  # type: ignore[assignment]
        final_answer = final_state.get("final_answer") or ""
        logger.info(
            "Workflow completed",
            final_answer_length=len(final_answer),
            error=final_state.get("error"),
        )
        return final_state

    except Exception as e:
        logger.error("Workflow execution failed", error_type=type(e).__name__, detail=str(e))
        raise


# Cached compiled workflow for reuse
_compiled_workflow: Any | None = None


def get_compiled_workflow() -> Any:
    """Get or create compiled workflow singleton."""
    global _compiled_workflow
    if _compiled_workflow is None:
        workflow = build_workflow()
        _compiled_workflow = workflow.compile()
        logger.info("Compiled workflow cached")
    return _compiled_workflow
