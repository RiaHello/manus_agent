"""
Executor node: ReAct loop to execute subtasks with tool calls.
"""

import json
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any, Literal

from langchain_core.messages import HumanMessage

from pycore.core import get_logger
from src.core.agent_state import AgentState, agent_state_snapshot, normalize_subtask
from src.core.llm_client import get_llm_client
from src.tools import (
    cloth_advice,
    search_attractions,
    search_restaurants,
    temperature_search,
    web_search,
)

logger = get_logger()


# Tool registry: maps tool names to callable functions
TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    "temperature_search": temperature_search,
    "cloth_advice": cloth_advice,
    "search_restaurants": search_restaurants,
    "search_attractions": search_attractions,
    "web_search": web_search,
}


EXECUTOR_SYSTEM_PROMPT = """你是一个任务执行专家，负责执行具体的子任务。

你当前拥有以下工具：
1. temperature_search - 查询目的地天气（参数：location, days）
2. cloth_advice - 提供穿衣建议（参数：temperature_range, weather；示例：{"temperature_range": {"low": 17, "high": 28}, "weather": "多云"}）
3. search_restaurants - 搜索餐厅（参数：location, keywords, limit）
4. search_attractions - 搜索景点（参数：location, keyword, limit）
5. web_search - 网页搜索（参数：query, limit）

你的任务是：
1. 理解当前抽象任务目标和 done_criteria
2. 根据已有工具观察记录，判断还缺什么信息
3. 自主选择下一步工具调用，或判断当前抽象任务已经完成

输出格式要求（必须是合法的 JSON）：
{
    "thought": "我需要查询北京的天气",
    "decision": "call_tool",
    "tool": "temperature_search",
    "tool_input": {"location": "北京", "days": 3}
}

如果你判断当前抽象任务已经满足 done_criteria，可以输出：
{
    "thought": "已有天气和风险信息，足以完成当前目标",
    "decision": "finish",
    "completion_assessment": "已满足：获得三天天气趋势；已识别中雨会影响户外安排"
}

注意事项：
- 每一步最多只能调用一个工具
- 一个抽象任务内可以连续多步调用工具，系统会把历史 observation 再交给你判断
- 只输出 JSON，不要包含其他文本
- 不要自己构造 observation 字段，系统会自动填充工具结果
"""


EXECUTOR_REFLECTION_PROMPT = """你是一个执行复盘专家。你已经完成了一个抽象任务内的一组工具调用，现在需要判断这些结果是否真的满足当前任务的 done_criteria。

请只输出合法 JSON，格式如下：
{
    "status": "success | partial | failed",
    "finding": "从工具结果中得到的关键结论，1-3 句话",
    "evidence": ["关键证据1", "关键证据2"],
    "planner_feedback": "回传给 Planner 的判断：哪些信息已完成，哪些还缺，下一轮应该避免什么或补什么",
    "next_action_suggestion": "建议 Planner 下一步安排的任务"
}

判断标准：
- success：工具结果足以完成当前子任务
- partial：工具结果有用但信息不足
- failed：工具失败、参数错误、未知工具或结果不可用
- 不要编造工具结果里没有的信息
"""


MAX_TOOL_STEPS_PER_SUBTASK = 3
AVAILABLE_TOOL_EDGES = list(TOOL_REGISTRY.keys())
ExecutorRoute = Literal["executor", "planner", "synthesizer"]

USER_INPUT_REQUIRED_KEYWORDS = [
    "用户偏好",
    "用户明确",
    "用户具体",
    "用户交互",
    "收集用户",
    "询问用户",
    "确认用户",
    "同行人数",
    "年龄结构",
]


async def _push_executor_log(
    state: AgentState,
    *,
    action: str,
    input_data: object,
    output_data: object,
    node: str = "executor",
) -> None:
    """Push one decision-flow log to frontend."""
    if not state.get("callback"):
        return

    await state["callback"]({
        "type": "log",
        "payload": {
            "node": node,
            "action": action,
            "input": input_data,
            "output": output_data,
            "state": agent_state_snapshot(state),
            "timestamp": datetime.now(UTC).isoformat(),
        },
    })


def _safe_json_loads(value: str) -> dict[str, Any] | None:
    """Parse a JSON object string safely."""
    try:
        data = json.loads(value)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def _fallback_execution_report(
    *,
    thought: str,
    tool: str,
    tool_input: dict[str, Any],
    observation: str,
) -> dict[str, object]:
    """Build a deterministic execution report when reflection LLM is unavailable."""
    failed = observation.startswith(("工具执行失败", "未知工具", "工具调用超时"))
    status = "failed" if failed else "success"
    finding = observation if len(observation) <= 300 else f"{observation[:300]}..."
    planner_feedback = (
        "当前工具调用失败，Planner 下一轮应调整任务或选择替代工具。"
        if failed
        else "当前子任务已有可用结果，Planner 下一轮应避免重复查询同一信息。"
    )
    next_action_suggestion = "规划替代查询或补救任务。" if failed else "继续规划下一个未完成子任务。"
    return {
        "status": status,
        "thought": thought,
        "tool": tool,
        "tool_input": tool_input,
        "finding": finding,
        "evidence": [finding],
        "planner_feedback": planner_feedback,
        "next_action_suggestion": next_action_suggestion,
    }


def _decide_next_route(
    *,
    execution_report: dict[str, object],
    new_executor_round: int,
    state: AgentState,
) -> tuple[ExecutorRoute, str]:
    """Decide the next graph route from Executor's own execution report."""
    status = str(execution_report.get("status", "")).lower()
    planner_feedback = str(execution_report.get("planner_feedback", ""))

    if status in {"failed", "partial"}:
        return (
            "planner",
            f"Executor 判断当前抽象任务状态为 {status}，需要 Planner 根据回传报告重新规划。",
        )

    if "需要用户" in planner_feedback or "无法获取" in planner_feedback:
        return (
            "planner",
            "Executor 判断当前任务依赖缺失能力或用户信息，需要 Planner 改写后续任务。",
        )

    if new_executor_round >= state["max_executor_rounds"]:
        if state["iteration"] < state["max_iterations"]:
            return (
                "planner",
                "Executor 已用完本轮执行次数，回 Planner 汇总结果并规划下一轮。",
            )
        return (
            "synthesizer",
            "已达到执行轮次和规划迭代上限，进入最终汇总。",
        )

    return "executor", "当前抽象任务执行成功，继续执行下一项子任务。"


def _detect_unexecutable_subtask(subtask: dict[str, Any]) -> str | None:
    """Detect subtasks that require capabilities not represented by tool edges."""
    searchable_text = json.dumps(subtask, ensure_ascii=False)
    if any(keyword in searchable_text for keyword in USER_INPUT_REQUIRED_KEYWORDS):
        return (
            "当前子任务需要获取用户个人偏好、同行信息或直接用户交互，"
            "但可用工具边只有天气、穿衣、景点、餐厅和网页搜索，没有用户输入接口。"
        )
    return None


def _build_unexecutable_execution_report(
    *,
    current_subtask: dict[str, Any],
    reason: str,
) -> dict[str, object]:
    """Build a Planner-facing report when Executor cannot execute a subtask."""
    return {
        "status": "failed",
        "thought": "Executor 接收到任务后先检查可用工具边，发现当前任务没有可执行工具路径。",
        "tool": None,
        "tool_input": {},
        "finding": reason,
        "evidence": [
            f"当前任务：{current_subtask['title']}",
            f"可用工具边：{', '.join(AVAILABLE_TOOL_EDGES)}",
        ],
        "planner_feedback": (
            f"{reason} Planner 需要重新决策：要么改写为现有工具可执行的任务，"
            "要么基于已知信息自行设定规划约束，不要继续把用户交互任务发给 Executor。"
        ),
        "next_action_suggestion": "回到 Planner 重新规划当前任务之后的任务链。",
    }


def _build_executor_user_prompt(
    subtask: dict[str, Any], tool_steps: list[dict[str, object]]
) -> str:
    """Build Executor prompt for one abstract subtask and current tool observations."""
    history = "暂无工具观察记录。"
    if tool_steps:
        history = json.dumps(tool_steps, ensure_ascii=False, indent=2)

    return f"""当前抽象任务：
{json.dumps(subtask, ensure_ascii=False, indent=2)}

已有工具观察记录：
{history}

请判断 done_criteria 是否已经满足：
- 如果未满足，选择下一步最有价值的工具调用。
- 如果已满足，输出 decision=finish。"""


async def _execute_tool_call(tool: str, tool_input: dict[str, Any]) -> str:
    """Execute one tool call and return observation string."""
    if tool not in TOOL_REGISTRY:
        logger.warning(
            "Unknown tool requested",
            tool=tool,
            available_tools=list(TOOL_REGISTRY.keys()),
        )
        return f"未知工具: {tool}"

    try:
        tool_function = TOOL_REGISTRY[tool]
        import asyncio

        tool_result = await asyncio.wait_for(tool_function(**tool_input), timeout=30.0)
        logger.info(
            "Tool execution successful",
            tool=tool,
            tool_input=tool_input,
            result_keys=list(tool_result.keys()) if isinstance(tool_result, dict) else None,
        )
        return json.dumps(tool_result, ensure_ascii=False, indent=2)
    except TimeoutError:
        logger.error(
            "Tool execution timeout",
            tool=tool,
            tool_input=tool_input,
            timeout_seconds=30.0,
        )
        return f"工具调用超时：{tool}"
    except Exception as tool_error:
        logger.error(
            "Tool execution failed",
            tool=tool,
            tool_input=tool_input,
            error_type=type(tool_error).__name__,
            error_detail=str(tool_error),
        )
        return f"工具执行失败: {str(tool_error)}"


async def _build_execution_report(
    *,
    llm_client: Any,
    current_subtask: dict[str, Any],
    thought: str,
    tool: str,
    tool_input: dict[str, Any],
    observation: str,
) -> dict[str, object]:
    """Ask Executor LLM to reflect on tool result and return Planner-facing report."""
    fallback = _fallback_execution_report(
        thought=thought,
        tool=tool,
        tool_input=tool_input,
        observation=observation,
    )

    reflection_input = {
        "subtask": current_subtask,
        "thought": thought,
        "tool": tool,
        "tool_input": tool_input,
        "observation": observation,
    }

    try:
        response_content = await llm_client.call(
            [
                {"role": "system", "content": EXECUTOR_REFLECTION_PROMPT},
                {
                    "role": "user",
                    "content": json.dumps(reflection_input, ensure_ascii=False, indent=2),
                },
            ],
            temperature=0.2,
            max_tokens=800,
        )
        parsed = _safe_json_loads(response_content)
        if not parsed:
            return fallback

        return {
            **fallback,
            "status": str(parsed.get("status") or fallback["status"]),
            "finding": str(parsed.get("finding") or fallback["finding"]),
            "evidence": parsed.get("evidence")
            if isinstance(parsed.get("evidence"), list)
            else fallback["evidence"],
            "planner_feedback": str(
                parsed.get("planner_feedback") or fallback["planner_feedback"]
            ),
            "next_action_suggestion": str(
                parsed.get("next_action_suggestion") or fallback["next_action_suggestion"]
            ),
        }
    except Exception as reflection_error:
        logger.warning(
            "Executor reflection failed, using fallback report",
            error_type=type(reflection_error).__name__,
            detail=str(reflection_error)[:200],
        )
        return fallback


async def executor_node(state: AgentState) -> dict[str, Any]:
    """
    Executor node: Execute subtasks using ReAct loop with tool calls.

    Args:
        state: Current agent state

    Returns:
        Updated state fields
    """
    logger.info(
        "Executor node started",
        iteration=state["iteration"],
        executor_round=state["executor_round"] + 1,
        subtasks_count=len(state["subtasks"]),
    )

    # Manual control: Wait for user to click "Next Step" before execution
    if state.get("manual_control"):
        # Send waiting status
        if state.get("callback"):
            await state["callback"]({
                "type": "waiting_for_next",
                "payload": {
                    "node": "executor",
                    "message": "等待用户点击「下一步」",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        logger.info("Waiting for user to click 'Next Step' (Executor)", executor_round=state["executor_round"] + 1)

        # Wait for next_step_event
        await state["next_step_event"].wait()
        state["next_step_event"].clear()

        logger.info("User clicked 'Next Step', continuing Executor execution", executor_round=state["executor_round"] + 1)

    # Check if subtasks exist
    if not state["subtasks"]:
        error_msg = "Executor: 没有可执行的子任务"
        logger.error(error_msg)
        return {"error": error_msg}

    # Check executor round limit
    if state["executor_round"] >= state["max_executor_rounds"]:
        logger.warning(
            "Executor round limit reached",
            executor_round=state["executor_round"],
            max_executor_rounds=state["max_executor_rounds"],
        )
        # Return to Planner for next iteration
        return {
            "executor_round": state["executor_round"],
            "next_route": "planner",
        }

    # Increment executor round
    new_executor_round = state["executor_round"] + 1

    # Get current subtask (simplified: execute first subtask)
    current_subtask_index = min(new_executor_round - 1, len(state["subtasks"]) - 1)
    current_subtask = normalize_subtask(state["subtasks"][current_subtask_index], current_subtask_index)

    # Log detailed input (State information)
    logger.info(
        "Executor input (详细)",
        node="executor",
        current_subtask=current_subtask,
        subtask_index=current_subtask_index + 1,
        total_subtasks=len(state["subtasks"]),
        all_subtasks=state["subtasks"],
        iteration=state["iteration"],
        executor_round=new_executor_round,
    )

    # Trigger callback: Executor starts
    if state.get("callback"):
        await state["callback"]({
            "type": "node_status",
            "payload": {
                "node": "executor",
                "status": "running",
                "iteration": None,
                "max_iterations": None,
                "subtask_index": current_subtask_index + 1,
                "total_subtasks": len(state["subtasks"]),
                "timestamp": datetime.now(UTC).isoformat(),
            },
        })

    unexecutable_reason = _detect_unexecutable_subtask(current_subtask)
    if unexecutable_reason:
        execution_report = _build_unexecutable_execution_report(
            current_subtask=current_subtask,
            reason=unexecutable_reason,
        )
        next_route, route_reason = _decide_next_route(
            execution_report=execution_report,
            new_executor_round=new_executor_round,
            state=state,
        )
        await _push_executor_log(
            state,
            action=f"Executor 发现任务不可执行 (Round {new_executor_round})",
            input_data={
                "abstract_subtask": current_subtask,
                "available_tool_edges": AVAILABLE_TOOL_EDGES,
            },
            output_data={
                "execution_report": execution_report,
                "selected_edge": f"executor -> {next_route}",
                "next_route": next_route,
                "route_reason": route_reason,
                "planner_will_receive": "该失败报告会写入 AgentState.messages，Planner 下一轮会读取后重新决策。",
            },
        )

        if state.get("callback"):
            await state["callback"]({
                "type": "edge_highlight",
                "payload": {
                    "from": "executor",
                    "to": "planner",
                    "direction": "up",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "executor_round": new_executor_round,
            "next_route": next_route,
            "messages": [
                HumanMessage(
                    content=json.dumps(
                        {
                            "type": "executor_report",
                            "iteration": state["iteration"],
                            "executor_round": new_executor_round,
                            "subtask": current_subtask,
                            "tool_steps": [],
                            "observation": {
                                "tool_steps": [],
                                "completion_assessment": unexecutable_reason,
                            },
                            "report": execution_report,
                            "next_route": next_route,
                            "route_reason": route_reason,
                        },
                        ensure_ascii=False,
                    )
                )
            ],
        }

    llm_client = get_llm_client()
    tool_steps: list[dict[str, object]] = []
    thought = ""
    tool = ""
    tool_input: dict[str, Any] = {}
    completion_assessment = ""

    # ReAct loop inside one abstract subtask
    try:
        for tool_step_index in range(1, MAX_TOOL_STEPS_PER_SUBTASK + 1):
            messages = [
                {"role": "system", "content": EXECUTOR_SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": _build_executor_user_prompt(current_subtask, tool_steps),
                },
            ]
            response_content = await llm_client.call(messages, temperature=0.5)

            response_data = _safe_json_loads(response_content)
            if not response_data:
                raise RuntimeError("Executor 输出格式错误（无法解析 JSON 对象）")

            thought = str(response_data.get("thought", ""))
            decision = str(response_data.get("decision") or "call_tool")
            completion_assessment = str(response_data.get("completion_assessment", ""))
            await _push_executor_log(
                state,
                action=f"Executor 决策输出 Step {tool_step_index}",
                input_data={
                    "abstract_subtask": current_subtask["title"],
                    "previous_observation_count": len(tool_steps),
                    "available_tool_edges": AVAILABLE_TOOL_EDGES,
                },
                output_data={
                    "thought": thought,
                    "decision": decision,
                    "selected_edge": f"executor -> tool:{response_data.get('tool')}"
                    if response_data.get("tool")
                    else "executor -> finish",
                    "tool": response_data.get("tool"),
                    "tool_input": response_data.get("tool_input"),
                    "completion_assessment": completion_assessment,
                },
            )

            if decision == "finish":
                logger.info(
                    "Executor decided abstract subtask is complete",
                    tool_step_index=tool_step_index,
                    completion_assessment=completion_assessment,
                )
                break

            tool = str(response_data.get("tool", ""))
            raw_tool_input = response_data.get("tool_input", {})
            if not isinstance(raw_tool_input, dict):
                raise RuntimeError("tool_input 必须是 JSON 对象")
            tool_input = raw_tool_input
            observation = await _execute_tool_call(tool, tool_input)
            await _push_executor_log(
                state,
                node=f"tool:{tool}",
                action=f"Tool 执行结果 Step {tool_step_index}",
                input_data={
                    "selected_edge": f"executor -> tool:{tool}",
                    "thought": thought,
                    "tool": tool,
                    "tool_input": tool_input,
                },
                output_data={
                    "observation": observation,
                    "observation_length": len(observation),
                },
            )
            tool_steps.append(
                {
                    "step": tool_step_index,
                    "thought": thought,
                    "tool": tool,
                    "tool_input": tool_input,
                    "observation": observation,
                }
            )

            if observation.startswith(("工具执行失败", "未知工具", "工具调用超时")):
                break

    except Exception as llm_error:
        error_msg = f"Executor LLM 调用失败: {str(llm_error)}"
        logger.error(
            "Executor LLM call failed",
            error_type=type(llm_error).__name__,
            error_detail=str(llm_error),
        )

        # Trigger callback: LLM error
        if state.get("callback"):
            await state["callback"]({
                "type": "error",
                "payload": {
                    "message": error_msg,
                    "node": "executor",
                    "error_code": "LLM_ERROR",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "error": error_msg,
            "executor_round": new_executor_round,
        }

    observation = json.dumps(
        {
            "tool_steps": tool_steps,
            "completion_assessment": completion_assessment,
        },
        ensure_ascii=False,
        indent=2,
    )

    timed_out_step = next(
        (
            step
            for step in tool_steps
            if str(step.get("observation", "")).startswith("工具调用超时")
        ),
        None,
    )
    if timed_out_step:
        error_msg = str(timed_out_step["observation"])
        if state.get("callback"):
            await state["callback"]({
                "type": "error",
                "payload": {
                    "message": error_msg,
                    "node": "executor",
                    "error_code": "TOOL_TIMEOUT",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })
        return {
            "error": error_msg,
            "executor_round": new_executor_round,
        }

    execution_report = await _build_execution_report(
        llm_client=llm_client,
        current_subtask=current_subtask,
        thought=str(thought),
        tool=str(tool),
        tool_input=tool_input,
        observation=observation,
    )
    next_route, route_reason = _decide_next_route(
        execution_report=execution_report,
        new_executor_round=new_executor_round,
        state=state,
    )
    await _push_executor_log(
        state,
        action=f"Executor 路由决策回传 (Round {new_executor_round})",
        input_data={
            "abstract_subtask": current_subtask,
            "tool_steps": tool_steps,
            "completion_assessment": completion_assessment,
        },
        output_data={
            "execution_report": execution_report,
            "selected_edge": f"executor -> {next_route}",
            "next_route": next_route,
            "route_reason": route_reason,
            "planner_will_receive": (
                "该报告会写入 AgentState.messages，Planner 下一轮会读取 execution_history。"
                if next_route == "planner"
                else None
            ),
        },
    )

    logger.info(
        "Executor completed",
        iteration=state["iteration"],
        executor_round=new_executor_round,
        subtask=current_subtask,
        tool=tool,
        tool_input=tool_input,
        report_status=execution_report["status"],
        next_route=next_route,
        observation=observation[:200] if len(observation) > 200 else observation,
    )

    # Log detailed output
    logger.info(
        "Executor output (详细)",
        node="executor",
        tool_steps=len(tool_steps),
        observation_length=len(observation),
        observation_preview=observation[:500] if len(observation) > 500 else observation,
    )

    # Trigger callback: Executor completed
    if state.get("callback"):
        await state["callback"]({
            "type": "node_status",
            "payload": {
                "node": "executor",
                "status": "completed",
                "iteration": None,
                "max_iterations": None,
                "subtask_index": current_subtask_index + 1,
                "total_subtasks": len(state["subtasks"]),
                "timestamp": datetime.now(UTC).isoformat(),
            },
        })

    # Highlight route decided by Executor.
    if next_route == "planner":
        # Trigger callback: Edge highlight (Executor → Planner)
        if state.get("callback"):
            await state["callback"]({
                "type": "edge_highlight",
                "payload": {
                    "from": "executor",
                    "to": "planner",
                    "direction": "up",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })
    elif next_route == "executor" and state.get("callback"):
        await state["callback"]({
            "type": "edge_highlight",
            "payload": {
                "from": "executor",
                "to": "executor",
                "direction": "loop",
                "timestamp": datetime.now(UTC).isoformat(),
            },
        })

    return {
        "executor_round": new_executor_round,
        "next_route": next_route,
        "messages": [
            HumanMessage(
                content=json.dumps(
                    {
                        "type": "executor_report",
                        "iteration": state["iteration"],
                        "executor_round": new_executor_round,
                        "subtask": current_subtask,
                        "tool_steps": tool_steps,
                        "observation": observation,
                        "report": execution_report,
                        "next_route": next_route,
                        "route_reason": route_reason,
                    },
                    ensure_ascii=False,
                )
            )
        ],
    }
