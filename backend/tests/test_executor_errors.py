"""
测试 Executor 和 Planner 错误处理
覆盖工具超时、LLM 错误、最大迭代等错误路径
"""

import json
from unittest.mock import patch

import pytest
from src.core.agent_state import AgentState
from src.core.executor import executor_node
from src.core.planner import planner_node


@pytest.mark.error
@pytest.mark.asyncio
async def test_executor_tool_timeout_error():
    """
    测试工具超时错误推送
    """
    # Mock 状态
    state: AgentState = {
        "query": "测试工具超时",
        "subtasks": ["测试任务1"],
        "current_subtask_index": 0,
        "messages": [],
        "iteration": 1,
        "max_iterations": 4,
        "executor_round": 1,
        "max_executor_rounds": 2,
        "final_answer": None,
        "error": None,
        "callback": None,
    }

    # Mock 超时的工具调用
    async def mock_timeout_tool(**kwargs):
        import asyncio
        await asyncio.sleep(35)  # 超过 30s 超时限制
        return {"result": "不应该返回"}

    # Mock LLM 客户端响应（指示使用工具）
    class MockLLMClient:
        async def call(self, messages, temperature=0.5):
            return json.dumps({
                "thought": "需要查询天气",
                "tool": "temperature_search",
                "tool_input": {"location": "北京", "days": 3},
            }, ensure_ascii=False)

    callback_messages = []

    async def test_callback(message: dict):
        callback_messages.append(message)

    state["callback"] = test_callback

    with patch("src.core.executor.get_llm_client", return_value=MockLLMClient()):
        with patch("src.core.executor.TOOL_REGISTRY", {"temperature_search": mock_timeout_tool}):
            result = await executor_node(state)

    # 验证返回了错误
    assert result["error"] is not None
    assert "TOOL_TIMEOUT" in result["error"] or "超时" in result["error"]

    # 验证 callback 中推送了 error 消息
    error_messages = [msg for msg in callback_messages if msg.get("type") == "error"]
    assert len(error_messages) > 0
    assert error_messages[0]["payload"]["error_code"] == "TOOL_TIMEOUT"


@pytest.mark.error
@pytest.mark.asyncio
async def test_executor_llm_error():
    """
    测试 LLM 调用失败错误推送
    """
    # Mock 状态
    state: AgentState = {
        "query": "测试 LLM 错误",
        "subtasks": ["测试任务1"],
        "current_subtask_index": 0,
        "messages": [],
        "iteration": 1,
        "max_iterations": 4,
        "executor_round": 1,
        "max_executor_rounds": 2,
        "final_answer": None,
        "error": None,
        "callback": None,
    }

    callback_messages = []

    async def test_callback(message: dict):
        callback_messages.append(message)

    state["callback"] = test_callback

    # Mock LLM 客户端调用失败
    class MockLLMClient:
        async def call(self, messages, temperature=0.5):
            raise RuntimeError("LLM API 调用失败")

    with patch("src.core.executor.get_llm_client", return_value=MockLLMClient()):
        result = await executor_node(state)

    # 验证返回了错误
    assert result["error"] is not None
    assert "LLM" in result["error"] or "调用失败" in result["error"]

    # 验证 callback 中推送了 error 消息
    error_messages = [msg for msg in callback_messages if msg.get("type") == "error"]
    assert len(error_messages) > 0
    assert error_messages[0]["payload"]["error_code"] == "LLM_ERROR"


@pytest.mark.error
@pytest.mark.asyncio
async def test_planner_max_iterations_error():
    """
    测试 Planner 达到最大迭代次数错误
    """
    # Mock 状态（已达到最大迭代次数）
    state: AgentState = {
        "query": "测试最大迭代",
        "subtasks": [],
        "current_subtask_index": 0,
        "messages": [],
        "iteration": 4,  # 已达到 max_iterations
        "max_iterations": 4,
        "executor_round": 0,
        "max_executor_rounds": 2,
        "final_answer": None,
        "error": None,
        "callback": None,
    }

    callback_messages = []

    async def test_callback(message: dict):
        callback_messages.append(message)

    state["callback"] = test_callback

    result = await planner_node(state)

    # 验证返回了错误
    assert result["error"] is not None
    assert "迭代" in result["error"]  # 实际错误消息包含"迭代"而不是"最大迭代"

    # 验证 callback 中推送了 error 消息
    error_messages = [msg for msg in callback_messages if msg.get("type") == "error"]
    assert len(error_messages) > 0
    assert error_messages[0]["payload"]["error_code"] == "MAX_ITERATIONS"
