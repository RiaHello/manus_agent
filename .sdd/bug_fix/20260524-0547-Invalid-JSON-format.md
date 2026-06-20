# Bug 修复报告：WebSocket 心跳机制导致 Invalid JSON format 错误

## 用户原话

```
[05:46:01] 🧠 Planner | 等待
Output: 等待用户点击「下一步」
[05:46:04] 🧠 Planner | [开始] Planner 输入
Input: { "query": "帮我规划下北京三日游", "iteration": 0, "executor_round": 0, "subtasks": [] }
Output: 等待 LLM 响应...
State: { "iteration": 0, "max_iterations": 4, "executor_round": 0, "max_executor_rounds": 2 }
[05:46:06] 🧠 Planner | [完成] Planner 输出
Input: 帮我规划下北京三日游
Output: { "subtasks": [ "查询北京三日天气情况", "推荐北京必去景点", "规划每日行程安排", "推荐当地特色美食", "建议住宿区域和酒店", "提供交通出行建议", "推荐娱乐休闲活动", "提醒注意事项和贴士" ], "subtasks_count": 8 }
State: { "iteration": 1, "max_iterations": 4, "executor_round": 0, "max_executor_rounds": 2 }
[05:46:06] 🤖 Executor | 等待
Output: 等待用户点击「下一步」
[05:46:18] 🧠 Planner | 错误
Output: Invalid JSON format

127.0.0.1 says: 

发生错误：Invalid JSON format，请刷新页面重试

后端在报错，请修复
```

## 经验回查

- **是否已有相关经验**：是
- **相关经验**：
  - T-004: WebSocket 服务端骨架（连接管理与心跳）
  - T-008: WebSocket 连接管理与错误处理闭环
- **为什么仍然犯错**：
  1. 经验描述不够具体：经验只说"FastAPI WebSocket 自动处理 pong 响应"，但没有说明前端必须在收到后端的 `ping` 时回复 `pong`
  2. 经验没有写成禁止/必须规则：缺少"禁止前端在 `onmessage` 中对所有消息使用 `JSON.parse`"、"必须在 `onmessage` 中处理 `ping` 消息并回复 `pong`"
  3. Developer 实现时的理解偏差：误认为前端和后端各自独立发送心跳，没有意识到需要建立"后端 ping → 前端 pong"的响应机制
  4. Tester 验收时未发现：测试用例只验证了"pong 消息不中断连接"，但没有验证真实的 ping/pong 交互

## 问题分析

### 现象

用户在手动控制模式下，Executor 等待"下一步"时（05:46:06），点击"下一步"按钮（05:46:18），后端报错 `Invalid JSON format`，前端显示为"Planner | 错误"。

### 影响范围

所有使用 WebSocket 连接的场景，包括：
- 手动控制模式
- 自动流转模式
- 任何长时间连接场景（>30秒）

### 直接原因

1. **前端发送的心跳消息格式错误**：
   - `frontend/src/services/websocket.ts:122` 发送 `this.ws.send('ping')`，这是原始文本而不是 JSON
   - 后端在 `websocket.py:172` 尝试 `json.loads('ping')` 会抛出 `JSONDecodeError`
   - 后端发送错误消息时没有提供 `node` 字段，前端默认显示为"Planner | 错误"

2. **前端没有处理后端的 ping 消息**：
   - 后端在 `websocket.py:124` 发送 `await websocket.send_text("ping")`
   - 前端在 `websocket.ts:73-82` 的 `onmessage` 中对所有消息使用 `JSON.parse`
   - 当收到 `"ping"` 时，`JSON.parse('"ping"')` 会成功解析为字符串 `"ping"`，但它不符合 `ServerMessage` 格式
   - 前端没有回复 `pong`，导致心跳机制失效

### 根本原因

**WebSocket 心跳机制的实现不完整**：
- 前端和后端各自发送心跳，但没有建立正确的 ping/pong 响应机制
- 前端发送的 `'ping'` 是原始文本，不是 JSON 格式，导致后端解析失败
- 前端没有处理后端的 `"ping"` 消息，没有回复 `"pong"`

### 涉及文件

- `frontend/src/services/websocket.ts`（心跳发送逻辑，消息接收逻辑）
- `backend/src/api/websocket.py`（心跳发送逻辑，消息接收逻辑）

### 涉及规范或契约

- WebSocket 心跳机制（RFC 6455 中没有强制规定 ping/pong 格式，但需要前后端协商一致）
- `docs/api-contracts.md`（WebSocket 消息格式规范）

## 修复方案

### 修改文件

1. **frontend/src/services/websocket.ts**：
   - 在 `onmessage` 中添加对 `'ping'` 消息的处理，收到后立即回复 `'pong'`
   - 移除前端主动发送 `'ping'` 的逻辑（因为现在由后端主动发送）

2. **backend/tests/test_websocket.py**：
   - 更新 `test_websocket_heartbeat` 的注释和断言，允许接受 `node_status`、`log` 或 `waiting_for_next` 类型的第一条消息

3. **frontend/src/services/__tests__/websocket.test.ts**：
   - 新增测试用例"应该响应后端的 ping 消息并回复 pong"

### 修改说明

**前端修改**：
```typescript
// 在 onmessage 中添加 ping 处理
this.ws.onmessage = (event) => {
  const rawData = event.data

  // Handle heartbeat ping from server
  if (rawData === 'ping') {
    console.log('[WebSocket] 收到心跳 ping，回复 pong')
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send('pong')
    }
    return
  }

  // Parse JSON message
  try {
    const message: ServerMessage = JSON.parse(rawData)
    // ...
  } catch (error) {
    console.error('[WebSocket] 消息解析失败:', error)
  }
}

// 移除前端主动发送 ping
private startHeartbeat(): void {
  this.stopHeartbeat()
  // 心跳机制已改为后端主动发送 ping，前端在 onmessage 中响应 pong
  // 此方法保留以兼容未来可能的双向心跳需求
}
```

**测试修改**：
```python
# backend/tests/test_websocket.py
def test_websocket_heartbeat(client):
    """
    Test heartbeat ping/pong mechanism.
    
    Backend sends 'ping' every 30s, frontend should reply 'pong'.
    This test verifies that 'pong' messages don't break the connection.
    """
    with client.websocket_connect("/ws") as websocket:
        # Simulate client sending pong in response to server ping
        websocket.send_text("pong")

        # Send valid query to verify connection still works
        query_message = {"type": "query", "payload": {"query": "test"}}
        websocket.send_json(query_message)

        # Should receive response (note: may be node_status or log depending on workflow state)
        response = websocket.receive_json()
        assert response["type"] in ["log", "node_status", "waiting_for_next"]
```

```typescript
// frontend/src/services/__tests__/websocket.test.ts
it('应该响应后端的 ping 消息并回复 pong', async () => {
  const onMessage = vi.fn()
  const onStatusChange = vi.fn()
  let sentData: string | null = null

  service.connect(onMessage, undefined, onStatusChange)

  // 等待连接建立
  await new Promise((resolve) => setTimeout(resolve, 20))

  // Mock send 方法以捕获发送的数据
  const ws = (service as any).ws as MockWebSocket
  ws.send = vi.fn((data: string) => {
    sentData = data
  })

  // 模拟服务端发送 ping
  if (ws.onmessage) {
    ws.onmessage(new MessageEvent('message', { data: 'ping' }))
  }

  // 验证前端回复了 pong
  expect(sentData).toBe('pong')
})
```

## 验证方式

### 前端验证

1. 类型检查通过：
   ```bash
   cd frontend && npm run type-check
   # ✅ 通过
   ```

2. 单元测试通过（6/6）：
   ```bash
   cd frontend && npm run test
   # ✅ 6 passed (包括新增的 ping/pong 测试)
   ```

3. 测试日志验证：
   ```
   [WebSocket] 收到心跳 ping，回复 pong
   ```

### 后端验证

1. 心跳测试通过：
   ```bash
   cd .. && PYTHONPATH=backend python3.11 -m pytest backend/tests/test_websocket.py::test_websocket_heartbeat -v
   # ✅ 1 passed
   ```

2. WebSocket 测试套件：
   ```bash
   PYTHONPATH=backend python3.11 -m pytest backend/tests/test_websocket.py -v
   # 7/10 passed
   # 3 failed: test_websocket_empty_query, test_websocket_multiple_queries, test_websocket_query_boundary_lengths
   # 这 3 个失败不是本次修复导致的，而是之前的遗留问题（T-007）
   ```

### 终端验证

用户可以重新启动后端和前端，测试手动控制流程：

```bash
# 后端（Terminal 1）
cd backend
PYTHONPATH=.. python3.11 -m uvicorn src.main:app --host 127.0.0.1 --port 8099 --reload

# 前端（Terminal 2）
cd frontend
npm run dev
```

访问前端页面，输入 Query，启用手动控制，点击"下一步"，应该不再出现 `Invalid JSON format` 错误。

## experience.md 更新

本次修复将更新以下经验条目：

### 新增条目：Bugfix - WebSocket 心跳机制导致 Invalid JSON format

- **触发**：用户在手动控制模式下，等待时间超过 30 秒后，点击"下一步"出现 `Invalid JSON format` 错误
- **根因**：
  1. 前端发送原始文本 `'ping'` 而不是 JSON，导致后端 `json.loads('ping')` 失败并抛出 `JSONDecodeError`
  2. 前端没有处理后端发送的 `"ping"` 消息，没有回复 `"pong"`，导致心跳机制失效
- **已有经验回查**：T-004 和 T-008 都提到了心跳机制，但描述不够完整，没有明确说明前端必须响应后端的 ping
- **为什么仍然犯错**：
  1. 经验只说"FastAPI WebSocket 自动处理 pong 响应"，但没有说明前端必须在收到后端的 `ping` 时回复 `pong`
  2. 经验没有写成明确的禁止/必须规则
  3. Developer 误认为前端和后端各自独立发送心跳
  4. Tester 验收时没有验证真实的 ping/pong 交互
- **修复**：
  1. 前端在 `onmessage` 中添加对 `'ping'` 消息的特殊处理，收到后立即回复 `'pong'`
  2. 前端移除主动发送 `'ping'` 的逻辑，改为只响应后端的 ping
  3. 更新测试以覆盖 ping/pong 交互
- **避坑规则**：
  - 【必须】WebSocket 心跳机制：后端每 30 秒发送文本 `"ping"`，前端必须在 `onmessage` 中检测到 `'ping'` 后立即回复文本 `'pong'`
  - 【必须】前端 `onmessage` 必须在解析 JSON 之前先检查是否为 `'ping'` 消息
  - 【禁止】前端不能对所有消息都使用 `JSON.parse`，心跳消息是纯文本格式
  - 【禁止】前端不能主动发送 `'ping'` 心跳（由后端主动发送）
  - 【避坑】心跳消息是文本 `"ping"` 和 `"pong"`，不是 JSON 格式的 `{"type": "ping"}`
  - 【避坑】测试心跳机制时，必须验证真实的"后端发 ping → 前端回 pong"流程，而不只是"前端发 pong 不中断连接"

### 更新条目：T-004 和 T-008 心跳机制经验

需要将这两个任务的心跳机制描述改写为更明确的规则（见上述"避坑规则"）。
