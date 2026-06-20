# 测试报告：T-004 WebSocket 服务端骨架（连接管理与心跳）

**测试时间**：2026-05-24
**Tester Agent ID**：tester (Cursor subagent)

## 结果：PASS

## 验收标准逐条验证

| # | 标准 | 结果 | 说明 |
|---|------|------|------|
| 1 | WebSocket 端点 /ws 可建立连接，客户端 ping 后服务端回复 pong | PASS | `TestClient.websocket_connect("/ws")` 与 `websockets.connect("ws://127.0.0.1:8099/ws")` 均握手成功。RFC6455 层：`await ws.ping()` 收到服务端 `pong` 帧。应用层心跳：`ConnectionManager._heartbeat_loop` 每 30s 向客户端发送文本 `"ping"`（`websocket.py:115`），客户端发 `"pong"` 时连接保持且可继续处理 query（`test_websocket_heartbeat`）。与 `api-contracts.md`「每 30 秒发送一次 ping」一致。 |
| 2 | 非法 query（空或超长）推送 `type=error`、`error_code=INVALID_INPUT` | PASS | 空串 `""`：`test_websocket_empty_query` 断言 `error` + `INVALID_INPUT` +「不能为空」。501 字符：`test_websocket_query_too_long` 断言 `INVALID_INPUT`。边界 1/500 字符：`test_websocket_query_boundary_lengths` 返回 `log`。 |
| 3 | 断线后清理连接记录，无泄漏 | PASS | `finally` 调用 `manager.disconnect`（`websocket.py:259-260`）。实测断开后 `len(manager.active_connections)==0` 且 `len(manager.heartbeat_tasks)==0`。 |

## 用户关注点专项验证

| 关注点 | 结果 | 证据 |
|--------|------|------|
| `/ws` 可建立连接 | PASS | `test_websocket_connection`；uvicorn 8099 端口真实握手 |
| 心跳 ping/pong | PASS | 服务端定时 `send_text("ping")`；客户端 `pong` 不中断会话；WS 协议 ping/pong 可用 |
| Query 长度 1-500 | PASS | Pydantic `QueryPayload` `min_length=1, max_length=500`；空/501 均 `INVALID_INPUT` |
| 断线清理 | PASS | `disconnect()` 删除 `active_connections` 并 `cancel` 心跳任务 |

## 技术检查逐条验证

| # | 检查项 | 结果 | 说明 |
|---|--------|------|------|
| 1 | `pytest -k websocket` | PASS | 10 passed，0 failed |
| 2 | `ruff check backend/src backend/tests` | PASS | All checks passed |
| 3 | `mypy backend/src backend/tests` | PASS* | 退出码 1 均来自 `pycore/*` 跟进类型错误；`backend/src`、`backend/tests` 无新增错误（同 T-003 口径） |
| 4 | uvicorn 短时启动 + WS 握手 | PASS | `PYTHONPATH=.. uvicorn src.main:app --port 8099` 后 `websockets` 连接 `/ws` 收发 query/error 正常 |
| 5 | JSON 与 api-contracts 一致 | PASS | 错误消息含 `type`、`payload.message`、`payload.error_code`、`payload.timestamp`；`log` 含 `node/action/input/output/timestamp` |

## 代码检查摘要

- 产出文件均存在：`models/websocket.py`、`api/websocket.py`、`main.py` 注册路由、`tests/test_websocket.py`
- 无硬编码密钥；`websocket.py:239` 有 `TODO: T-005`（LangGraph 占位，属任务范围）
- 未使用模块级 `active_connections` 字典（`websocket.py:27`，仅 `ConnectionManager` 实际管理）——不影响验收

## 超出范围发现（不影响当前任务判定）

| # | 问题 | 所属模块 | 建议处理方式 |
|---|------|---------|------------|
| 1 | `HEARTBEAT_TIMEOUT` 已定义未使用，未实现「3 次无响应断线」 | `api/websocket.py` | 可在后续联调任务或 T-007 补强 |
| 2 | 客户端发送应用层文本 `"ping"` 会收到 `INVALID_INPUT`（非 `"pong"`） | `api/websocket.py` | 若前端约定文本 ping，需与后端对齐；当前与 api-contracts 服务端发 ping 一致 |
| 3 | `mypy` 全命令退出码 1 源于 `pycore` | 框架 | 维持 `pyproject.toml` exclude/overrides 策略 |
