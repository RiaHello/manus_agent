# 测试报告：T-002 P01 主页 Mock 实现（旅行规划演示 UI）

**测试时间**：2026-05-24（第 2 次修复后第 3 轮复验）
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 第 2 次修复复验（Developer 声明的 2 项）

| # | 上轮问题 | 结果 | 证据 |
|---|----------|------|------|
| 1 | `mockErrorMessages` 未接入演示路径 | **已修复** | `websocket.mock.ts:322-347` 新增 `mockErrorWebSocketMessage`，经 `ws-mock-message` 派发 `mockErrorMessages[errorIndex]`；`App.vue:138-140` 当 Query 为「模拟错误」时调用 `mockErrorWebSocketMessage(0)` |
| 2 | 用户无法复现 Mock 错误 alert | **已修复** | 静态链路：`handleSendQuery` → `mockErrorWebSocketMessage(0)` → 1s 后 `CustomEvent` → `handleMockMessage` → `agent.ts:90-96` `alert(\`发生错误：${message.payload.message}，请刷新页面重试\`)` 且 `isLoading=false` |

### Mock 错误场景复现步骤（门禁用）

1. 确认 `VITE_USE_MOCK=true`（`.env` 或构建环境）
2. 打开主页，顶部可见「演示模式」条
3. 在 Query 输入框输入 **`模拟错误`**，点击发送或 Enter
4. 约 1 秒后浏览器弹出 alert：`发生错误：工具调用超时：temperature_search，请刷新页面重试`
5. 输入框恢复可编辑（`isLoading` 置 false）；executor 节点可进入 error 状态（若 payload.node 非 null）

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | 主页布局：Query、流转图、日志、回答区 | PASS | `App.vue` 顶部输入 + 左 `FlowDiagram` + 右 `LogPanel`/`AnswerCard` |
| 2 | 发送后加载态、2s 内 Planner 进行中、日志追加 | PASS | `mockWebSocketMessages(2000)`，首条 `node_status` planner running |
| 3 | 箭头高亮 3s、节点完成绿色勾 | PASS | `highlightEdge` `setTimeout(..., 3000)`；`NodeCard.vue:112-116` completed 色 `#22C55E` |
| 4 | 结束后 Markdown 渲染、输入框恢复 | PASS | `final_answer` 分支 `isLoading=false`；`AnswerCard` 使用 `marked` |
| 5 | 空/超长校验文案且不触发 Mock | PASS | 空：`Query 不能为空`；超长：`Query 过长` |
| 6 | 演示模式、不连真实 WS；Mock 错误场景 alert | PASS | 「演示模式」条 + `websocket.ts` Mock 不 `new WebSocket`；专用 Query「模拟错误」可触发 error alert |
| 7 | 无「重置对话」按钮 | PASS | 全 frontend 无「重置对话」文案 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | Typecheck passes | PASS | `npm run type-check` 退出码 0 |
| 2 | Lint passes | PASS | `npm run lint` 退出码 0 |
| 3 | Mock 字段与 api-contracts 一致 | PASS | `mockMessages` / `mockErrorMessages` 字段与 `docs/api-contracts.md` error 示例一致 |
| 4 | VITE_USE_MOCK=true 不连 8000/ws | PASS | `WebSocketService.connect` Mock 分支直接 return |
| 5 | 未调用真实外部 API | PASS | 前端无 DeepSeek/高德/Tavily 调用 |
| 6 | 响应式 1440/1280/1920 | PASS | `style.css` 含三档 `@media` |

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `error` 时未在日志区追加红色错误行（api-contracts 前端处理建议） | F-01-06 | 后续任务或联调阶段增强 |
| 2 | `errorMessage` ref 未绑定可见 UI（仅 alert） | agent store | V1 验收以 alert 为准，可后续补 UI |
