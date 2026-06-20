"""
Synthesizer node: Summarize execution results into final answer.
"""

import json
from datetime import UTC, datetime
from typing import Any

from pycore.core import get_logger
from src.core.agent_state import AgentState, agent_state_snapshot
from src.core.llm_client import get_llm_client

logger = get_logger()


SYNTHESIZER_SYSTEM_PROMPT = """你是一个旅行规划专家，负责将执行结果汇总成最终的旅行规划方案。

你的任务是：
1. 综合所有子任务的执行结果
2. 生成一份完整的旅行规划方案
3. 使用 Markdown 格式输出

输出格式要求：
- 使用 Markdown 格式
- 包含标题、列表、加粗等元素
- 结构清晰，易于阅读
- 包含天气、穿衣建议、景点、餐厅等要素

示例输出：
📝 为您规划的北京3日游：

**天气概况**：未来3天晴，20-28°C，适合出行

**穿衣建议**：短袖衬衫 + 薄外套，早晚温差较大注意保暖

**第一天：历史文化之旅**
- 上午：故宫博物院（9:00-12:00）
- 午餐：全聚德烤鸭（天安门店）
- 下午：天坛公园（14:00-17:00）

...
"""


async def synthesizer_node(state: AgentState) -> dict[str, Any]:
    """
    Synthesizer node: Generate final travel plan in Markdown format.

    Args:
        state: Current agent state

    Returns:
        Updated state with final_answer
    """
    logger.info("Synthesizer node started", iteration=state["iteration"])

    # Manual control: Wait for user to click "Next Step" before execution
    if state.get("manual_control"):
        # Send waiting status
        if state.get("callback"):
            await state["callback"]({
                "type": "waiting_for_next",
                "payload": {
                    "node": "synthesizer",
                    "message": "等待用户点击「下一步」",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        logger.info("Waiting for user to click 'Next Step' (Synthesizer)", iteration=state["iteration"])

        # Wait for next_step_event
        await state["next_step_event"].wait()
        state["next_step_event"].clear()

        logger.info("User clicked 'Next Step', continuing Synthesizer execution", iteration=state["iteration"])

    # Log detailed input (State information)
    messages_history = [
        str(msg.content) if hasattr(msg, "content") else str(msg)
        for msg in state.get("messages", [])
    ]

    logger.info(
        "Synthesizer input (详细)",
        node="synthesizer",
        query=state["query"],
        subtasks=state["subtasks"],
        messages_count=len(messages_history),
        iteration=state["iteration"],
    )

    # Build synthesis prompt
    query = state["query"]
    subtasks = state["subtasks"]
    messages_history = [
        str(msg.content) if hasattr(msg, "content") else str(msg)
        for msg in state.get("messages", [])
    ]

    prompt_content = f"""用户问题：{query}

子任务列表：
{json.dumps(subtasks, ensure_ascii=False, indent=2)}

执行历史：
{chr(10).join(messages_history)}

请根据以上信息，生成一份完整的旅行规划方案（Markdown 格式）。
"""

    messages = [
        {"role": "system", "content": SYNTHESIZER_SYSTEM_PROMPT},
        {"role": "user", "content": prompt_content},
    ]

    # Call LLM with retry logic
    try:
        llm_client = get_llm_client()
        final_answer = await llm_client.call(messages, temperature=0.7, max_tokens=3000)

        logger.info(
            "Synthesizer completed",
            iteration=state["iteration"],
            final_answer_length=len(final_answer),
        )

        # Log detailed output
        logger.info(
            "Synthesizer output (详细)",
            node="synthesizer",
            final_answer_length=len(final_answer),
            final_answer_preview=final_answer[:300] if len(final_answer) > 300 else final_answer,
        )

        # Push detailed log to frontend
        if state.get("callback"):
            await state["callback"]({
                "type": "log",
                "payload": {
                    "node": "synthesizer",
                    "action": "Synthesizer 最终汇总输出",
                    "input": {
                        "query": state["query"],
                        "subtasks": state["subtasks"],
                        "messages_history": messages_history,
                        "messages_count": len(messages_history),
                    },
                    "output": {
                        "decision": "生成最终 Markdown 答案",
                        "selected_edge": "synthesizer -> end",
                        "final_answer": final_answer,
                        "answer_length": len(final_answer),
                    },
                    "state": {
                        **agent_state_snapshot(state),
                        "final_answer": final_answer,
                    },
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        # Trigger callback: Final answer
        if state.get("callback"):
            await state["callback"]({
                "type": "final_answer",
                "payload": {
                    "answer": final_answer,
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "final_answer": final_answer,
        }

    except Exception as e:
        error_msg = f"Synthesizer LLM 调用失败: {str(e)}"
        logger.error(error_msg, iteration=state["iteration"], error_type=type(e).__name__)

        # Trigger callback: Error
        if state.get("callback"):
            await state["callback"]({
                "type": "error",
                "payload": {
                    "message": error_msg,
                    "node": None,
                    "error_code": "LLM_ERROR",
                    "timestamp": datetime.now(UTC).isoformat(),
                },
            })

        return {
            "error": error_msg,
        }
