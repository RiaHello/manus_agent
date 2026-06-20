# 测试报告：T-005 LangGraph Workflow（AgentState / Planner / Executor）

**测试时间**：2026-05-24（第 2 次修复后第 3 轮复验）
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 第 2 次修复复验（Developer 声明的 2 项）

| # | 上轮问题 | 结果 | 证据 |
|---|----------|------|------|
| 1 | `.env` / 环境变量未加载到 `settings` | **已修复** | `config.py` 改为 `pydantic_settings.BaseSettings` + `SettingsConfigDict(env_file=...)`；`cwd=backend` 时 `AppSettings from backend/.env: True`（临时写入测试 key 后 `settings.deepseek_api_key` 匹配）；`DEEPSEEK_API_KEY` 环境变量覆盖：`env override works: True` |
| 2 | `test_workflow_mock` 全链路无 `final_answer` | **已修复** | mock 序列按 4×Planner + 6×Executor + Synthesizer（共 11 次 LLM 调用）；`pytest test_workflow_mock` PASS；stdout：`Final answer: 📝 为您规划的北京3日游：晴天，适合出行...`，`final_state` 含 `final_answer` 且无阻塞性 `error` |

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | AgentState 含 query、subtasks、messages、iteration 等字段 | PASS | `agent_state.py:28-37`；`create_initial_state` 默认 `max_iterations=4`、`max_executor_rounds=2` |
| 2 | 无前端跑通「北京3日游」Workflow，产出 Markdown `final_answer` | PASS | `test_workflow_mock` 断言 `final_answer` 非空且为 `str`；输出含 Markdown 符号（`📝`、中文规划文案） |
| 3 | 超过 Planner 4 次或子任务 10 个时强制结束并返回可识别错误 | PASS | `test_planner_max_iterations`、`test_planner_subtasks_limit` 在 `pytest -k langgraph` 中通过 |
| 4 | DeepSeek 从 `.env` 读取；失败有日志且重试最多 3 次 | PASS | `BaseSettings` 从 `backend/.env` 加载字段；`llm_client.py` `max_retries=3`、`trust_env=False`、`logger.warning/error`；当前 `.env` 中 `DEEPSEEK_API_KEY` 为空占位 → 运行时 `deepseek_api_key configured: False`（配置未填，非加载机制缺陷） |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | `pytest -k langgraph` | PASS | 11 passed, 1 skipped |
| 2 | `ruff check backend/src backend/tests` | PASS | All checks passed |
| 3 | `mypy backend/src backend/tests` | PASS（项目范围） | 无 `backend/` 错误；28 条均在 `pycore/*` |
| 4 | Key 未硬编码 | PASS | `backend/src` 无 `sk-` 硬编码 |
| 5 | DeepSeek 真实冒烟 | Mock/fallback | `REAL_API_TEST` 未设置；`.env` 中 Key 为空，跳过真实 API |
| 6 | 外部失败有日志、不吞错 | PASS | `LLMClient` / Planner / Executor 均有 `logger.error` 与 `RuntimeError` |

## 验证命令摘要

```text
# .env 加载（backend 目录）
PYTHONPATH=.. python3.11 -c "from src.core.config import settings; ..."
→ AppSettings from backend/.env: True

# 集成 mock
PYTHONPATH=. python3.11 -m pytest backend/tests/test_langgraph_workflow.py::test_workflow_mock -v -s
→ PASSED, final_answer 含「北京3日游」

# 全量 langgraph
PYTHONPATH=. python3.11 -m pytest backend/tests -k langgraph
→ 11 passed, 1 skipped
```

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `docs/PRD.md` 示例区出现 `sk-` 形态占位/示例值 | docs | 审计并改为 `your_*_here` 占位，避免与真实 Key 混淆 |
| 2 | `test_workflow_real_api` 注释仍写 `config.toml` | tests | 同步为 `.env` 说明 |
