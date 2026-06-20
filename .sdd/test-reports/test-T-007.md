# 测试报告：T-007 旅行规划全流程闭环（LangGraph + WebSocket 推送 + 前端切真实）

**测试时间**：2026-05-24（第 2 次复验）
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 本轮复验范围（第 1 次修复后）

| # | 验证项 | 结果 | 证据 |
|---|--------|------|------|
| 1 | `pytest -k integration` 能选中用例 | **PASS** | `--collect-only`：`2 selected / 41 deselected`；`test_workflow_mock`、`test_websocket_valid_query` |
| 2 | `pytest -k integration` 执行通过 | **PASS** | `2 passed` in 1.95s，exit code 0 |
| 3 | `App.vue` 移除静态 import mock | **PASS** | 无顶层 `from './mocks/websocket.mock'`；仅在 `isMockMode` 分支内 `import('./mocks/websocket.mock')`（L70-74） |

## 修复点代码证据

**`backend/tests/test_langgraph_workflow.py`** L225：`@pytest.mark.integration` on `test_workflow_mock`

**`backend/tests/test_websocket.py`** L31-42：`@pytest.mark.integration` on `test_websocket_valid_query`；首帧断言为 `node_status` 或 `log`

**`frontend/src/App.vue`** L60-74：Mock 通过 `VITE_USE_MOCK === 'true'` 条件 + 动态 `import()`；真实模式走 `wsService`（L86-95）

## 验收标准逐条验证（沿用第 1 轮 + 本轮回归）

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | 输入 Query 后输入框禁用直至最终回答或错误 | **PASS** | 第 1 轮真实 WS 联调已验证；本轮未回归 UI |
| 2 | Planner/Executor 进度与箭头高亮约 3s | **PASS** | 第 1 轮联调已验证 |
| 3 | 右侧日志区实时追加带时间戳结构化日志 | **PASS** | 第 1 轮联调已验证 |
| 4 | 结束后 Markdown 回答，输入框恢复 | **PASS** | 第 1 轮联调已验证 |
| 5 | 无 Mock-only 提示；DevTools 帧来自真实后端 | **PASS** | 第 1 轮 UI/WS 已验证；本轮 **mockExitCriteria** 静态 import 问题已修复 |

## 技术检查

| 检查项 | 结果 | 证据 |
|--------|------|------|
| `pytest -k integration` | **PASS** | 见上 |
| `mockExitCriteria` 不再静态 import mock | **PASS** | `App.vue` 动态 import |
| 其余（typecheck/lint/真实 WS/五种消息格式/Key） | **PASS** | 第 1 轮报告已记录，本轮无相关代码回退 |

## 第 1 轮 FAIL 问题关闭情况

| # | 问题 | 状态 |
|---|------|------|
| 1 | `pytest -k integration` 无选中用例 | **已修复** |
| 2 | `App.vue` 静态 import mock | **已修复** |

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `planner.py` 使用 `error_code: MAX_SUBTASKS` 未列入契约 | 后端/契约 | 后续任务同步 |
| 2 | `test_llm_client_no_api_key` 在 Key 清空时仍尝试网络 | 测试 | 独立修复 |
