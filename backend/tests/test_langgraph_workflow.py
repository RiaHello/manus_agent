"""
Test LangGraph workflow integration.
"""

import json
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from langchain_core.messages import HumanMessage
from src.core.agent_state import create_initial_state
from src.core.executor import executor_node
from src.core.llm_client import LLMClient
from src.core.planner import planner_node
from src.core.synthesizer import synthesizer_node
from src.core.workflow import build_workflow, run_workflow, should_loop_to_planner


@pytest.mark.asyncio
class TestLLMClient:
    """Test LLM client with retry logic."""

    async def test_llm_client_success(self):
        """Test successful LLM call."""
        client = LLMClient(
            api_key="test-key", base_url="https://api.test.com", max_retries=1
        )

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [{"message": {"content": "Test response"}}]
        }

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                return_value=mock_response
            )

            result = await client.call([{"role": "user", "content": "Test"}])
            assert result == "Test response"

    async def test_llm_client_retry_on_timeout(self):
        """Test LLM client retries on timeout."""
        client = LLMClient(
            api_key="test-key", base_url="https://api.test.com", max_retries=2
        )

        import httpx

        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post = AsyncMock(
                side_effect=httpx.TimeoutException("Timeout")
            )

            with pytest.raises(RuntimeError, match="failed after 2 retries"):
                await client.call([{"role": "user", "content": "Test"}])

    async def test_llm_client_no_api_key(self):
        """Test LLM client fails without API key."""
        client = LLMClient(api_key="", base_url="https://api.test.com")

        with pytest.raises(RuntimeError, match="API key not configured"):
            await client.call([{"role": "user", "content": "Test"}])


@pytest.mark.asyncio
class TestPlannerNode:
    """Test Planner node."""

    async def test_planner_success(self):
        """Test Planner successfully decomposes subtasks."""
        state = create_initial_state("帮我规划北京3日游")

        mock_llm = AsyncMock()
        mock_llm.call.return_value = """
        {
          "subtasks": [
            {
              "title": "评估北京三日游基础约束",
              "goal": "确认天气和出行风险",
              "done_criteria": ["获得三天天气", "识别户外风险"]
            },
            {
              "title": "形成行程骨架",
              "goal": "设计每天主题和区域",
              "done_criteria": ["每天有主题", "景点顺路"]
            },
            {
              "title": "补齐餐饮建议",
              "goal": "推荐符合行程的特色餐厅",
              "done_criteria": ["覆盖北京特色", "匹配每日区域"]
            }
          ]
        }
        """

        with patch("src.core.planner.get_llm_client", return_value=mock_llm):
            result = await planner_node(state)

            assert result["iteration"] == 1
            assert len(result["subtasks"]) == 3
            assert result["subtasks"][0]["title"] == "评估北京三日游基础约束"
            assert "获得三天天气" in result["subtasks"][0]["done_criteria"]
            assert "error" not in result or result["error"] is None

    async def test_planner_max_iterations(self):
        """Test Planner stops at max iterations."""
        state = create_initial_state("帮我规划北京3日游")
        state["iteration"] = 4  # Already at max

        result = await planner_node(state)

        assert "error" in result
        assert "迭代超过" in result["error"]

    async def test_planner_subtasks_limit(self):
        """Test Planner enforces subtasks limit (10)."""
        import json

        state = create_initial_state("帮我规划北京3日游")

        # Mock response with 12 subtasks (exceeds limit)
        subtasks = [f"子任务{i}" for i in range(1, 13)]
        mock_response = json.dumps({"subtasks": subtasks}, ensure_ascii=False)

        mock_llm = AsyncMock()
        mock_llm.call.return_value = mock_response

        with patch("src.core.planner.get_llm_client", return_value=mock_llm):
            result = await planner_node(state)

            # Should return error (not truncate)
            assert result.get("error") is not None
            assert "子任务数量超过 10 个" in result["error"]

    async def test_planner_uses_executor_history(self):
        """Test Planner prompt includes Executor reports from AgentState messages."""
        state = create_initial_state("帮我规划北京3日游")
        state["iteration"] = 1
        state["messages"] = [
            HumanMessage(
                content='{"type":"executor_report","subtask":"查询北京天气","report":{"status":"success","planner_feedback":"天气已完成，下一轮不要重复查询天气。"}}'
            )
        ]

        mock_llm = AsyncMock()
        mock_llm.call.return_value = """
        {
          "subtasks": [
            {"title": "推荐热门景点", "goal": "补齐景点候选", "done_criteria": ["有景点清单"]},
            {"title": "推荐特色餐厅", "goal": "补齐餐饮候选", "done_criteria": ["有餐厅清单"]},
            {"title": "规划每日路线", "goal": "形成每日路线", "done_criteria": ["每天路线明确"]}
          ]
        }
        """

        with patch("src.core.planner.get_llm_client", return_value=mock_llm):
            result = await planner_node(state)

            prompt_messages = mock_llm.call.call_args.args[0]
            planner_user_prompt = prompt_messages[1]["content"]

            assert result["iteration"] == 2
            assert "已有执行历史" in planner_user_prompt
            assert "天气已完成" in planner_user_prompt

    async def test_planner_can_emit_unavailable_user_input_task(self):
        """Test Planner may emit tasks that Executor later rejects."""
        state = create_initial_state("帮我规划北京3日游")
        state["iteration"] = 1
        state["messages"] = [
            HumanMessage(
                content='{"type":"executor_report","report":{"status":"failed","planner_feedback":"工具集无法获取用户个人偏好、预算、出行人数和交通方式。"}}'
            )
        ]

        mock_llm = AsyncMock()
        mock_llm.call.return_value = """
        {
          "subtasks": [
            {
              "title": "收集用户偏好与旅行目标",
              "goal": "通过用户交互获取兴趣方向、预算范围、出行人数和交通方式偏好",
              "done_criteria": ["获得用户明确的兴趣方向", "确认预算范围", "了解出行人数"]
            },
            {"title": "形成三日行程骨架", "goal": "安排每日主题", "done_criteria": ["每天有主题"]},
            {"title": "规划餐饮交通", "goal": "补齐吃住行", "done_criteria": ["有餐饮", "有交通"]}
          ]
        }
        """

        with patch("src.core.planner.get_llm_client", return_value=mock_llm):
            result = await planner_node(state)

            titles = [subtask["title"] for subtask in result["subtasks"]]
            assert "收集用户偏好与旅行目标" in titles
            assert "形成三日行程骨架" in titles
            assert len(result["subtasks"]) >= 3


@pytest.mark.asyncio
class TestExecutorNode:
    """Test Executor node."""

    async def test_executor_success(self):
        """Test Executor successfully executes subtask."""
        state = create_initial_state("帮我规划北京3日游")
        state["subtasks"] = [
            {
                "title": "评估北京三日游基础约束",
                "goal": "确认天气和出行风险",
                "done_criteria": ["获得三天天气", "识别户外风险"],
            },
            {
                "title": "形成行程骨架",
                "goal": "设计每天主题和区域",
                "done_criteria": ["每天有主题", "景点顺路"],
            },
        ]
        state["iteration"] = 1

        mock_llm = AsyncMock()
        mock_llm.call.return_value = '{"thought": "需要查询天气", "tool": "temperature_search", "tool_input": {"location": "北京", "days": 3}}'

        with patch("src.core.executor.get_llm_client", return_value=mock_llm):
            result = await executor_node(state)

            assert result["executor_round"] == 1
            assert "executor_report" in result["messages"][0].content
            assert "planner_feedback" in result["messages"][0].content
            assert "error" not in result or result["error"] is None

    async def test_executor_max_rounds(self):
        """Test Executor stops at max rounds."""
        state = create_initial_state("帮我规划北京3日游")
        state["subtasks"] = [
            {
                "title": "评估北京三日游基础约束",
                "goal": "确认天气和出行风险",
                "done_criteria": ["获得三天天气"],
            }
        ]
        state["iteration"] = 1
        state["executor_round"] = 2  # Already at max

        result = await executor_node(state)

        # Should not increment round beyond max
        assert result["executor_round"] == 2
        assert result["next_route"] == "planner"

    async def test_executor_failed_report_routes_to_planner(self):
        """Test Executor asks Planner to replan when execution report fails."""
        state = create_initial_state("帮我规划北京3日游")
        state["subtasks"] = [
            {
                "title": "明确用户偏好与旅行目标",
                "goal": "了解用户兴趣、预算和出行方式",
                "done_criteria": ["确定用户主要兴趣", "确认预算范围"],
            },
            {
                "title": "形成行程骨架",
                "goal": "设计每天主题和区域",
                "done_criteria": ["每天有主题"],
            },
        ]
        state["iteration"] = 1

        mock_llm = AsyncMock()
        mock_llm.call.return_value = json.dumps(
            {
                "thought": "没有用户输入工具，只能尝试搜索通用偏好。",
                "decision": "call_tool",
                "tool": "web_search",
                "tool_input": {"query": "北京三日游 偏好 预算", "limit": 3},
            },
            ensure_ascii=False,
        )
        mock_tool = AsyncMock(return_value={"results": []})
        failed_report = {
            "status": "failed",
            "finding": "无法获得用户个人偏好。",
            "evidence": ["工具结果没有用户个人信息"],
            "planner_feedback": "当前工具集无法获取用户个人偏好，需要 Planner 改写任务。",
            "next_action_suggestion": "不要继续规划依赖用户输入的任务。",
        }

        with (
            patch("src.core.executor.get_llm_client", return_value=mock_llm),
            patch.dict("src.core.executor.TOOL_REGISTRY", {"web_search": mock_tool}),
            patch("src.core.executor._build_execution_report", AsyncMock(return_value=failed_report)),
        ):
            result = await executor_node(state)

        assert result["executor_round"] == 1
        assert result["next_route"] == "planner"
        assert should_loop_to_planner({**state, **result}) == "planner"

    async def test_executor_rejects_unexecutable_user_input_task(self):
        """Test Executor returns to Planner when no tool edge can execute a task."""
        state = create_initial_state("帮我规划北京3日游")
        state["subtasks"] = [
            {
                "title": "收集用户偏好与旅行目标",
                "goal": "通过用户交互获取兴趣方向、预算范围、出行人数和交通方式偏好",
                "done_criteria": ["获得用户明确的兴趣方向", "确认预算范围", "了解出行人数"],
            }
        ]
        state["iteration"] = 1

        with patch("src.core.executor.get_llm_client") as mock_get_llm_client:
            result = await executor_node(state)

        mock_get_llm_client.assert_not_called()
        assert result["executor_round"] == 1
        assert result["next_route"] == "planner"
        assert "没有用户输入接口" in result["messages"][0].content
        assert should_loop_to_planner({**state, **result}) == "planner"


@pytest.mark.asyncio
class TestSynthesizerNode:
    """Test Synthesizer node."""

    async def test_synthesizer_success(self):
        """Test Synthesizer generates final answer."""
        state = create_initial_state("帮我规划北京3日游")
        state["subtasks"] = [
            {
                "title": "评估北京三日游基础约束",
                "goal": "确认天气和出行风险",
                "done_criteria": ["获得三天天气"],
            },
            {
                "title": "形成行程骨架",
                "goal": "设计每天主题和区域",
                "done_criteria": ["每天有主题"],
            },
        ]
        state["iteration"] = 1

        mock_llm = AsyncMock()
        mock_llm.call.return_value = "📝 为您规划的北京3日游：\n\n**天气概况**：晴天"

        with patch("src.core.synthesizer.get_llm_client", return_value=mock_llm):
            result = await synthesizer_node(state)

            assert "final_answer" in result
            assert "北京3日游" in result["final_answer"]


@pytest.mark.asyncio
class TestWorkflow:
    """Test LangGraph workflow integration."""

    async def test_workflow_build(self):
        """Test workflow graph builds successfully."""
        workflow = build_workflow()
        assert workflow is not None

        # Compile workflow
        app = workflow.compile()
        assert app is not None

    @pytest.mark.skipif(
        not os.getenv("REAL_API_TEST"),
        reason="Skipping real API test (set REAL_API_TEST=1 to enable)",
    )
    async def test_workflow_real_api(self):
        """
        Integration test with real DeepSeek API.

        Requires: DEEPSEEK_API_KEY in backend/config.toml
        Enable with: REAL_API_TEST=1 pytest -k test_workflow_real_api
        """
        from src.core.config import settings

        if not settings.deepseek_api_key:
            pytest.skip("DEEPSEEK_API_KEY not configured")

        # Simple callback to collect messages
        messages = []

        async def test_callback(message):
            messages.append(message)
            print(f"\n[Callback] {message['type']}: {message.get('payload', {})}")

        # Run workflow with real API
        query = "帮我规划北京1日游"
        final_state = await run_workflow(query, callback=test_callback)

        # Assertions
        assert final_state is not None
        assert final_state.get("final_answer") is not None or final_state.get(
            "error"
        ) is not None

        # Check callback messages
        assert len(messages) > 0
        print(f"\nTotal callback messages: {len(messages)}")

        # Print final state
        final_answer = final_state.get("final_answer")
        if final_answer:
            print(f"\n✅ Final Answer:\n{final_answer[:200]}...")
        elif final_state.get("error"):
            print(f"\n❌ Error: {final_state['error']}")


@pytest.mark.integration
@pytest.mark.asyncio
async def test_workflow_mock():
    """Test workflow with mocked LLM calls (integration test)."""
    # Mock LLM client to avoid real API calls
    mock_llm = AsyncMock()

    # Planner response
    planner_response = """
    {
      "subtasks": [
        {"title": "评估基础约束", "goal": "确认天气和风险", "done_criteria": ["获得天气", "识别风险"]},
        {"title": "形成行程骨架", "goal": "安排每日主题", "done_criteria": ["每天有主题"]},
        {"title": "补齐餐饮交通", "goal": "完善吃住行建议", "done_criteria": ["有餐饮", "有交通"]}
      ]
    }
    """

    # Executor response
    executor_response = '{"thought": "需要查询天气", "tool": "temperature_search", "tool_input": {"location": "北京"}}'

    # Synthesizer response
    synthesizer_response = "📝 为您规划的北京3日游：晴天，适合出行"

    # Mock call method to return different responses based on prompt role.
    # Executor now performs two LLM decisions per round:
    # 1) choose tool and tool_input
    # 2) reflect on observation and generate Planner-facing feedback
    call_count = [0]

    async def mock_call(*args, **kwargs):
        call_count[0] += 1
        messages = args[0]
        system_prompt = messages[0]["content"]
        if "旅行规划专家" in system_prompt:
            return planner_response
        if "任务执行专家" in system_prompt:
            return executor_response
        if "执行复盘专家" in system_prompt:
            return '{"status": "success", "finding": "已获得天气信息", "evidence": ["北京天气"], "planner_feedback": "天气查询已完成，后续不要重复查询天气。", "next_action_suggestion": "继续查询景点或餐厅。"}'
        return synthesizer_response

    mock_llm.call = mock_call

    with patch("src.core.llm_client.get_llm_client", return_value=mock_llm):
        with patch("src.core.planner.get_llm_client", return_value=mock_llm):
            with patch("src.core.executor.get_llm_client", return_value=mock_llm):
                with patch(
                    "src.core.synthesizer.get_llm_client", return_value=mock_llm
                ):
                    query = "帮我规划北京3日游"
                    final_state = await run_workflow(query)

                    # Assertions
                    assert final_state is not None
                    # Must have final_answer (not just error)
                    assert final_state.get("final_answer") is not None
                    final_answer = final_state.get("final_answer")
                    assert isinstance(final_answer, str)
                    assert len(final_answer) > 0

                    print(f"\nFinal state keys: {final_state.keys()}")
                    print(f"Final answer: {final_answer[:100]}...")
                    print(f"Total LLM calls: {call_count[0]}")
