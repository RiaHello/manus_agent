"""
Planner node: COT (Chain of Thought) reasoning to decompose tasks.
"""

import json
from datetime import UTC, datetime
from typing import Any

from langchain_core.messages import HumanMessage

from pycore.core import get_logger
from src.core.agent_state import AgentState, agent_state_snapshot, normalize_subtask
from src.core.llm_client import get_llm_client

logger = get_logger()


PLANNER_SYSTEM_PROMPT = """你是一个旅行规划专家，擅长将用户的旅行需求分解为可执行的子任务。

你的任务是：
1. 理解用户的旅行问题
2. 读取已有执行历史，判断哪些信息已经完成、哪些仍然缺失
3. 将下一轮要执行的问题分解为 3-10 个抽象任务目标
4. 每个任务应该描述“要达成什么结果”，不要直接写成工具调用动作

输出格式要求（必须是合法的 JSON）：
{
    "subtasks": [
        {
            "title": "评估北京三日游的基础约束",
            "goal": "确认天气、季节风险和出行限制，为后续行程安排提供约束",
            "done_criteria": ["获得三天天气趋势", "识别是否影响户外景点", "给出行程约束建议"]
        },
        {
            "title": "形成三日行程骨架",
            "goal": "基于旅行目标和约束设计每天的主题、区域和节奏",
            "done_criteria": ["每天有明确主题", "景点安排顺路", "强度适合三日游"]
        }
    ]
}

注意事项：
- 子任务数量：3-10 个（不能少于 3 个，不能超过 10 个）
- 每个子任务必须是抽象目标，不要写成“调用/查询某个工具”
- done_criteria 用来告诉 Executor 什么叫完成
- 子任务应该按照决策顺序排列（例如：先确定约束，再搭行程骨架，再补餐饮交通）
- 如果已有执行历史，不要重复已经完成且结果有效的子任务
- 如果某个工具失败，优先规划替代查询或补救任务
- Planner 可以提出必要任务，但如果当前工具集无法执行，Executor 会回传失败报告并要求重新规划
- 收到 Executor 的不可执行反馈后，应基于反馈调整后续任务，不要简单重复同一个不可执行任务
- 只输出 JSON，不要包含其他文本
"""


def _build_execution_history(state: AgentState) -> str:
    """Build readable execution history for Planner prompt."""
    history_items = [
        str(message.content) if hasattr(message, "content") else str(message)
        for message in state.get("messages", [])
    ]
    if not history_items:
        return "暂无执行历史。"
    return "\n".join(f"{index}. {item}" for index, item in enumerate(history_items[-8:], start=1))


def _build_execution_history_items(state: AgentState) -> list[str]:
    """Build frontend-friendly execution history items."""
    return [
        str(message.content) if hasattr(message, "content") else str(message)
        for message in state.get("messages", [])
    ][-8:]


def _build_planner_user_prompt(state: AgentState) -> str:
    """Build Planner user prompt with original query and execution history."""
    return f"""用户原始需求：
{state["query"]}

已有执行历史：
{_build_execution_history(state)}

请基于以上信息规划下一批子任务。"""


async def planner_node(state: AgentState) -> dict[str, Any]:
    """
    Planner node: Decompose user query into subtasks using COT reasoning.

    Args:
        state: Current agent state

    Returns:
        Updated state fields
    """
    logger.info("Planner node started", iteration=state["iteration"] + 1)

    # Manual control: Wait for user to click "Next Step" before execution
    if state.get("manual_control"):
        # Send waiting status
        if state.get("callback"):
            await state["callback"]({
                "type": "waiting_for_next",
                "payload": {
                    "node": "planner",
                    "message": "等待用户点击「下一步」",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        logger.info("Waiting for user to click 'Next Step' (Planner)", iteration=state["iteration"] + 1)

        # Wait for next_step_event
        await state["next_step_event"].wait()
        state["next_step_event"].clear()

        logger.info("User clicked 'Next Step', continuing Planner execution", iteration=state["iteration"] + 1)

    # Log detailed input (State information)
    execution_history_items = _build_execution_history_items(state)
    logger.info(
        "Planner input (详细)",
        node="planner",
        query=state["query"],
        current_iteration=state["iteration"],
        current_executor_round=state["executor_round"],
        subtasks_count=len(state["subtasks"]),
        messages_count=len(execution_history_items),
    )

    # Check iteration limit
    if state["iteration"] >= state["max_iterations"]:
        error_msg = f"Planner 迭代超过 {state['max_iterations']} 次，强制结束"
        logger.warning("Planner iteration limit reached", max_iterations=state["max_iterations"])

        # Trigger callback if available
        if state.get("callback"):
            await state["callback"]({
                "type": "error",
                "payload": {
                    "message": error_msg,
                    "node": "planner",
                    "error_code": "MAX_ITERATIONS",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "error": error_msg,
            "iteration": state["iteration"],
        }

    # Increment iteration counter
    new_iteration = state["iteration"] + 1

    # Trigger callback: Planner starts
    if state.get("callback"):
        await state["callback"]({
            "type": "node_status",
            "payload": {
                "node": "planner",
                "status": "running",
                "iteration": new_iteration,
                "max_iterations": state["max_iterations"],
                "subtask_index": None,
                "total_subtasks": None,
                "timestamp": datetime.now(UTC).isoformat(),
            },
        })

    # Build COT prompt
    planner_user_prompt = _build_planner_user_prompt(state)
    messages = [
        {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
        {"role": "user", "content": planner_user_prompt},
    ]

    # Call LLM with retry logic
    try:
        llm_client = get_llm_client()
        response_content = await llm_client.call(messages, temperature=0.7)

        # Parse JSON response
        try:
            response_data = json.loads(response_content)
            raw_subtasks = response_data.get("subtasks", [])
            if not isinstance(raw_subtasks, list):
                raise RuntimeError("Planner 输出格式错误（subtasks 必须是列表）")
            subtasks = [
                normalize_subtask(raw_subtask, index)
                for index, raw_subtask in enumerate(raw_subtasks)
            ]
        except json.JSONDecodeError as e:
            logger.error(
                "Failed to parse Planner response as JSON",
                response_content=response_content[:200],
                error_detail=str(e),
            )
            raise RuntimeError(f"Planner 输出格式错误（无法解析 JSON）: {str(e)}") from e

        # Validate subtasks count (3-10)
        if len(subtasks) < 3:
            error_msg = f"Planner 输出的子任务数量少于 3 个（实际：{len(subtasks)}）"
            logger.error(error_msg, subtasks=subtasks)
            raise RuntimeError(error_msg)

        if len(subtasks) > 10:
            error_msg = f"子任务数量超过 10 个（实际：{len(subtasks)}），强制结束"
            logger.error(error_msg, subtasks=subtasks)

            # Trigger callback if available
            if state.get("callback"):
                await state["callback"]({
                    "type": "error",
                    "payload": {
                        "message": error_msg,
                        "node": "planner",
                        "error_code": "MAX_SUBTASKS",
                        "timestamp": datetime.now(UTC).isoformat(),
                    },
                })

            return {
                "error": error_msg,
                "iteration": new_iteration,
            }

        logger.info(
            "Planner completed",
            iteration=new_iteration,
            subtasks_count=len(subtasks),
            subtasks=subtasks,
        )

        # Log detailed output
        logger.info(
            "Planner output (详细)",
            node="planner",
            new_iteration=new_iteration,
            subtasks=subtasks,
            subtasks_count=len(subtasks),
        )

        # Trigger callback: Planner log (detailed output)
        if state.get("callback"):
            await state["callback"]({
                "type": "log",
                "payload": {
                    "node": "planner",
                    "action": f"Planner 规划输出 Iteration {new_iteration}",
                    "input": {
                        "query": state["query"],
                        "previous_plan": state["subtasks"],
                        "received_executor_reports": execution_history_items,
                        "messages_count": len(execution_history_items),
                    },
                    "output": {
                        "decision": "生成/更新下一批抽象任务",
                        "subtasks": subtasks,
                        "subtasks_count": len(subtasks),
                        "selected_edge": "planner -> executor",
                    },
                    "state": {
                        **agent_state_snapshot(state),
                        "iteration": new_iteration,
                        "executor_round": 0,
                        "next_route": "executor",
                        "subtasks": subtasks,
                    },
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        # Trigger callback: Planner completed
        if state.get("callback"):
            await state["callback"]({
                "type": "node_status",
                "payload": {
                    "node": "planner",
                    "status": "completed",
                    "iteration": new_iteration,
                    "max_iterations": state["max_iterations"],
                    "subtask_index": None,
                    "total_subtasks": None,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        # Trigger callback: Edge highlight (Planner → Executor)
        if state.get("callback"):
            await state["callback"]({
                "type": "edge_highlight",
                "payload": {
                    "from": "planner",
                    "to": "executor",
                    "direction": "down",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "subtasks": subtasks,
            "iteration": new_iteration,
            "executor_round": 0,  # Reset executor round
            "next_route": "executor",
            "messages": [HumanMessage(content=f"Planner 迭代 {new_iteration}: {json.dumps(subtasks, ensure_ascii=False)}")],
        }

    except Exception as e:
        error_msg = f"Planner LLM 调用失败: {str(e)}"
        logger.error(error_msg, iteration=new_iteration, error_type=type(e).__name__)

        # Trigger callback: Error
        if state.get("callback"):
            await state["callback"]({
                "type": "error",
                "payload": {
                    "message": error_msg,
                    "node": "planner",
                    "error_code": "LLM_ERROR",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "error": error_msg,
            "iteration": new_iteration,
        }
