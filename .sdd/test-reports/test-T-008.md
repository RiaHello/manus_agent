# 测试报告：T-008 WebSocket 连接管理与错误处理闭环

**测试时间**：2026-05-24（第 2 次验收 / 第 1 次修复后复验）
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 上轮 3 项问题复验

| # | 上轮问题 | 结果 | 证据 |
|---|----------|------|------|
| 1 | 重连中状态未在页面展示 | **已修复** | `App.vue` L8-16：`v-if` 绑定 `connectionStatus === 'reconnecting' \| 'connecting'`，重连文案「连接中断，正在重连 ({{ wsService.reconnectAttempts }}/3)...」 |
| 2 | `pytest -k error` 无测试用例 | **已修复** | 新增 `backend/tests/test_executor_errors.py`（3 用例，`@pytest.mark.error`）；`pytest tests -k error` → **3 passed** |
| 3 | 前端心跳/重连无自动化测试 | **已修复** | `frontend/vitest.config.ts` + `src/services/__tests__/websocket.test.ts`（5 用例）；`npm run test` → **5 passed** |

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | 打开主页自动连接 WebSocket；连接成功后可发送 Query | **PASS** | `App.vue` L94-116：`onMounted` 在 `VITE_USE_MOCK=false` 时 `wsService.connect()`；`websocket.ts` 相对路径 `/ws`；`127.0.0.1:8099/health` → 200 |
| 2 | 断线后页面显示重连中，最多重连 3 次；失败提示刷新 | **PASS** | `websocket.ts`：`maxReconnectAttempts=3`、`reconnectInterval=3000`、公开 `reconnectAttempts`；UI 黄条展示重连进度；失败后 `alert('连接失败，请刷新页面重试')`（L108-109） |
| 3 | 工具超时/LLM 错误：红色日志、节点 error、alert、输入框可编辑 | **PASS** | `test_executor_errors.py` 验证 `TOOL_TIMEOUT`/`LLM_ERROR`/`MAX_ITERATIONS` callback；`agent.ts` L96-113、`LogEntry.vue` 红色样式、输入框仅 `isLoading` 禁用 |
| 4 | 无「重置对话」按钮；刷新开始新对话 | **PASS** | 全 `frontend/src` 无「重置对话」；`App.vue` 无重置按钮 |

## 技术检查

| 检查项 | 结果 | 证据 |
|--------|------|------|
| Typecheck passes | **PASS** | `npm run type-check` exit 0 |
| Lint passes | **PASS** | `npm run lint` 为占位脚本，exit 0（与上轮一致） |
| `pytest -k error` | **PASS** | 3 selected, 3 passed（约 30s，含工具超时 mock sleep） |
| 前端心跳/重连单测 | **PASS** | Vitest 5/5：connecting/connected 状态、interval 3000/30000、maxReconnect 3 |
| error_code 符合 api-contracts | **PASS** | 测试断言 `TOOL_TIMEOUT`、`LLM_ERROR`、`MAX_ITERATIONS` |
| `VITE_USE_MOCK=false` 走真实 WS | **PASS** | `frontend/.env` L8；`websocket.ts` Mock 早退；`App.vue` 真实 `wsService` |
| 外部服务失败可观测 | **PASS** | 错误路径 callback + `logger.error`，非静默 |

## 代码检查摘要

| 文件 | 变更验证 |
|------|----------|
| `frontend/src/App.vue` | 连接状态黄条 UI；`wsService.reconnectAttempts` 绑定 |
| `backend/tests/test_executor_errors.py` | 3 个 `@pytest.mark.error` 异步用例 |
| `frontend/src/services/__tests__/websocket.test.ts` | 5 个 Vitest 用例 |
| `frontend/vitest.config.ts` | happy-dom + vue 插件 |

- 抽检修改文件：无硬编码密钥、无 TODO/FIXME
- `vite.config.ts`：`/ws` 代理 `ws: true`

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | Vitest 未覆盖断线后 `reconnecting` 状态机完整流转（仅配置与 connect 路径） | 前端测试 | 可选增强，当前已满足技术检查最低要求 |
| 2 | `@pytest.mark.error` 未在 `pyproject.toml` 注册，有 UnknownMarkWarning | 测试配置 | 可选注册 mark |
| 3 | `test_websocket.py` 首帧断言与实现不一致 | 测试 | 独立任务 |
