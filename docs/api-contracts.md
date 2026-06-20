# 接口契约 - Manus Agent

> **前端 Mock 和后端实现的唯一对齐依据。任何变更必须同步更新本文件。**

---

## 通用约定

### 统一响应格式

**成功响应**：
```json
{
    "code": 200,
    "message": "success",
    "data": { ... }
}
```

**错误响应**：
```json
{
    "code": 400,
    "message": "错误描述",
    "data": null
}
```

### HTTP 状态码约定

| 状态码 | 说明 |
|--------|------|
| `200` | 成功 |
| `400` | 参数错误（如 Query 为空）|
| `500` | 服务器内部错误（如工具调用失败、LLM 错误）|

### WebSocket 连接

**连接端点**：`ws://localhost:8000/ws`

**心跳机制**：每 30 秒发送一次 ping，超过 3 次无响应则断线

---

## 接口清单

### 1. 健康检查

#### GET /health

**用途**：检查后端服务是否正常运行

**请求参数**：无

**响应（成功 200）**：
```json
{
    "code": 200,
    "message": "success",
    "data": {
        "status": "healthy",
        "version": "1.0.0",
        "timestamp": "2026-05-24T01:05:00.000Z"
    }
}
```

**响应（失败 500）**：
```json
{
    "code": 500,
    "message": "服务异常",
    "data": null
}
```

---

### 2. WebSocket 消息协议

#### WS /ws

**用途**：前后端实时双向通信

#### 2.1 前端 → 后端消息

##### 2.1.1 发送 Query

**消息类型**：`query`

**消息格式**：
```json
{
    "type": "query",
    "payload": {
        "query": "帮我规划一下北京3日游"
    }
}
```

**字段说明**：
- `type`：固定为 `"query"`
- `payload.query`：用户输入的问题，字符串类型，长度 1-500 字符

**前端发送时机**：用户点击"发送"按钮或按下 Enter 键

**后端处理**：
1. 验证 `query` 非空且长度合法
2. 启动 LangGraph Workflow
3. 开始推送实时状态和日志

---

#### 2.2 后端 → 前端消息

后端推送 5 种消息类型：

##### 2.2.1 节点状态变更（node_status）

**用途**：通知前端某个节点（Planner/Executor）的状态发生变化

**消息格式**：
```json
{
    "type": "node_status",
    "payload": {
        "node": "planner",
        "status": "running",
        "iteration": 2,
        "max_iterations": 4,
        "subtask_index": null,
        "total_subtasks": null,
        "timestamp": "2026-05-24T01:05:01.234Z"
    }
}
```

**字段说明**：
- `type`：固定为 `"node_status"`
- `payload.node`：节点名称，枚举值：`"planner"` | `"executor"`
- `payload.status`：节点状态，枚举值：`"idle"` | `"running"` | `"completed"` | `"error"`
- `payload.iteration`：Planner 专用，当前迭代次数（1-4），Executor 时为 `null`
- `payload.max_iterations`：Planner 专用，最大迭代次数（固定 4），Executor 时为 `null`
- `payload.subtask_index`：Executor 专用，当前子任务索引（从 1 开始），Planner 时为 `null`
- `payload.total_subtasks`：Executor 专用，总子任务数，Planner 时为 `null`
- `payload.timestamp`：ISO 8601 格式时间戳

**前端处理**：
- 更新 `nodeStatuses[payload.node]` 为 `payload.status`
- 如果是 Planner，更新迭代进度显示
- 如果是 Executor，更新子任务进度显示

**示例**：
```json
// Planner 开始运行
{
    "type": "node_status",
    "payload": {
        "node": "planner",
        "status": "running",
        "iteration": 1,
        "max_iterations": 4,
        "subtask_index": null,
        "total_subtasks": null,
        "timestamp": "2026-05-24T01:05:01.234Z"
    }
}

// Executor 开始执行第 3 个子任务
{
    "type": "node_status",
    "payload": {
        "node": "executor",
        "status": "running",
        "iteration": null,
        "max_iterations": null,
        "subtask_index": 3,
        "total_subtasks": 5,
        "timestamp": "2026-05-24T01:05:05.678Z"
    }
}
```

---

##### 2.2.2 边高亮（edge_highlight）

**用途**：通知前端某个箭头需要高亮显示（表示节点间流转）

**消息格式**：
```json
{
    "type": "edge_highlight",
    "payload": {
        "from": "planner",
        "to": "executor",
        "direction": "down",
        "timestamp": "2026-05-24T01:05:02.345Z"
    }
}
```

**字段说明**：
- `type`：固定为 `"edge_highlight"`
- `payload.from`：起始节点，枚举值：`"planner"` | `"executor"`
- `payload.to`：目标节点，枚举值：`"planner"` | `"executor"`
- `payload.direction`：箭头方向，枚举值：`"down"` (Planner → Executor) | `"up"` (Executor → Planner)
- `payload.timestamp`：ISO 8601 格式时间戳

**前端处理**：
- 如果 `direction === "down"`，向下箭头变为蓝色高亮（`#3B82F6`），向上箭头变灰色
- 如果 `direction === "up"`，向上箭头变为绿色高亮（`#10B981`），向下箭头变灰色
- 3 秒后自动取消高亮

---

##### 2.2.3 日志推送（log）

**用途**：推送实时日志给前端展示

**消息格式**：
```json
{
    "type": "log",
    "payload": {
        "timestamp": "2026-05-24T01:05:01.234Z",
        "node": "planner",
        "action": "分解子任务",
        "input": "帮我规划一下北京3日游",
        "output": ["查询北京天气", "推荐热门景点", "推荐特色餐厅"]
    }
}
```

**字段说明**：
- `type`：固定为 `"log"`
- `payload.timestamp`：ISO 8601 格式时间戳
- `payload.node`：节点名称，枚举值：`"planner"` | `"executor"`
- `payload.action`：动作描述，字符串，如 "分解子任务"、"Tool: temperature_search"
- `payload.input`：输入数据，可以是字符串、对象或数组
- `payload.output`：输出数据，可以是字符串、对象或数组

**前端处理**：
- 追加到日志列表
- 格式化显示：`[时间戳] 图标 节点名 | 动作`
- 自动滚动到最新日志

**示例**：
```json
// Planner 分解子任务
{
    "type": "log",
    "payload": {
        "timestamp": "2026-05-24T01:05:01.234Z",
        "node": "planner",
        "action": "分解子任务",
        "input": "帮我规划一下北京3日游",
        "output": ["查询北京天气", "推荐热门景点", "推荐特色餐厅"]
    }
}

// Executor 调用工具
{
    "type": "log",
    "payload": {
        "timestamp": "2026-05-24T01:05:03.567Z",
        "node": "executor",
        "action": "Tool: temperature_search",
        "input": {"location": "北京", "days": 3},
        "output": {"weather": "晴", "temperature": "20-28°C"}
    }
}
```

---

##### 2.2.4 最终回答（final_answer）

**用途**：推送 Planner 汇总生成的最终回答

**消息格式**：
```json
{
    "type": "final_answer",
    "payload": {
        "answer": "📝 为您规划的北京3日游：\n\n**天气概况**：未来3天晴，20-28°C，适合出行\n\n**穿衣建议**：短袖衬衫 + 薄外套，早晚温差较大注意保暖\n\n**第一天：历史文化之旅**\n- 上午：故宫博物院（9:00-12:00）\n- 午餐：全聚德烤鸭（天安门店）\n- 下午：天坛公园（14:00-17:00）\n\n**第二天：长城一日游**\n- 上午：八达岭长城（8:00-12:00）\n- 午餐：长城脚下农家菜\n- 下午：颐和园（14:00-17:30）\n\n**第三天：现代北京**\n- 上午：鸟巢、水立方（9:00-11:00）\n- 午餐：三里屯美食街\n- 下午：798艺术区（14:00-17:00）\n\n**餐厅推荐**：全聚德、便宜坊、大董烤鸭",
        "timestamp": "2026-05-24T01:05:15.789Z"
    }
}
```

**字段说明**：
- `type`：固定为 `"final_answer"`
- `payload.answer`：最终回答内容，Markdown 格式字符串
- `payload.timestamp`：ISO 8601 格式时间戳

**前端处理**：
- 展示在回答卡片中
- 使用 Markdown 渲染器渲染内容
- 回答卡片自动展开
- 输入框重新启用

---

##### 2.2.5 错误推送（error）

**用途**：推送错误信息给前端

**消息格式**：
```json
{
    "type": "error",
    "payload": {
        "message": "工具调用超时：temperature_search",
        "node": "executor",
        "error_code": "TOOL_TIMEOUT",
        "timestamp": "2026-05-24T01:05:10.123Z"
    }
}
```

**字段说明**：
- `type`：固定为 `"error"`
- `payload.message`：错误描述，字符串
- `payload.node`：发生错误的节点，枚举值：`"planner"` | `"executor"` | `null`（全局错误）
- `payload.error_code`：错误代码，枚举值：
  - `"TOOL_TIMEOUT"`：工具调用超时
  - `"TOOL_FAILED"`：工具调用失败
  - `"LLM_ERROR"`：LLM 调用错误
  - `"MAX_ITERATIONS"`：超过最大迭代次数
  - `"INVALID_INPUT"`：输入验证失败
  - `"UNKNOWN"`：未知错误
- `payload.timestamp`：ISO 8601 格式时间戳

**前端处理**：
- 在日志区域显示错误日志（红色）
- 如果有 `node`，将对应节点标记为错误状态（红色边框 + ✗）
- 显示 `alert` 提示用户："发生错误：{message}，请刷新页面重试"
- 输入框重新启用

---

## 错误码总结

| 错误码 | HTTP 状态码 | 说明 | 示例消息 |
|--------|------------|------|---------|
| `TOOL_TIMEOUT` | 500 | 工具调用超时（> 30s） | "工具调用超时：temperature_search" |
| `TOOL_FAILED` | 500 | 工具调用失败（API 错误） | "工具调用失败：高德 API 返回 401" |
| `LLM_ERROR` | 500 | LLM 调用错误 | "DeepSeek API 错误：rate limit exceeded" |
| `MAX_ITERATIONS` | 500 | 超过最大迭代次数 | "Planner 迭代超过 4 次，强制结束" |
| `INVALID_INPUT` | 400 | 输入验证失败 | "Query 不能为空" |
| `UNKNOWN` | 500 | 未知错误 | "系统错误，请联系管理员" |

---

## 前端 Mock 数据示例

在前端开发阶段，使用以下 Mock 数据模拟 WebSocket 推送：

```typescript
// frontend/src/mocks/websocket.mock.ts

const mockMessages = [
  // 1. Planner 开始
  {
    type: "node_status",
    payload: {
      node: "planner",
      status: "running",
      iteration: 1,
      max_iterations: 4,
      subtask_index: null,
      total_subtasks: null,
      timestamp: new Date().toISOString()
    }
  },
  
  // 2. Planner 日志
  {
    type: "log",
    payload: {
      timestamp: new Date().toISOString(),
      node: "planner",
      action: "分解子任务",
      input: "帮我规划一下北京3日游",
      output: ["查询北京天气", "推荐热门景点", "推荐特色餐厅"]
    }
  },
  
  // 3. 向下箭头高亮
  {
    type: "edge_highlight",
    payload: {
      from: "planner",
      to: "executor",
      direction: "down",
      timestamp: new Date().toISOString()
    }
  },
  
  // 4. Executor 开始
  {
    type: "node_status",
    payload: {
      node: "executor",
      status: "running",
      iteration: null,
      max_iterations: null,
      subtask_index: 1,
      total_subtasks: 3,
      timestamp: new Date().toISOString()
    }
  },
  
  // 5. Executor 日志
  {
    type: "log",
    payload: {
      timestamp: new Date().toISOString(),
      node: "executor",
      action: "Tool: temperature_search",
      input: { location: "北京", days: 3 },
      output: { weather: "晴", temperature: "20-28°C" }
    }
  },
  
  // 6. 向上箭头高亮
  {
    type: "edge_highlight",
    payload: {
      from: "executor",
      to: "planner",
      direction: "up",
      timestamp: new Date().toISOString()
    }
  },
  
  // 7. 最终回答
  {
    type: "final_answer",
    payload: {
      answer: "📝 为您规划的北京3日游：\n\n**天气概况**：未来3天晴，20-28°C，适合出行\n\n...",
      timestamp: new Date().toISOString()
    }
  }
];

export function mockWebSocketMessages() {
  let index = 0;
  const interval = setInterval(() => {
    if (index >= mockMessages.length) {
      clearInterval(interval);
      return;
    }
    // 模拟推送消息给前端
    window.dispatchEvent(new CustomEvent('ws-message', {
      detail: mockMessages[index]
    }));
    index++;
  }, 2000); // 每 2 秒推送一条消息
}
```

---

## 后端实现检查清单

在后端实现时，必须确保：

- [ ] WebSocket 连接端点为 `/ws`
- [ ] 支持 WebSocket 心跳（30 秒间隔）
- [ ] 所有消息格式严格遵守本文档定义
- [ ] 所有字段类型、枚举值与文档一致
- [ ] 错误码使用文档定义的枚举值
- [ ] Timestamp 使用 ISO 8601 格式
- [ ] 实现输入验证（Query 长度 1-500）
- [ ] 实现超时控制（工具调用 30s）
- [ ] 实现循环控制（Planner 4 次、Executor 2 次、子任务 10 个）

---

**文档版本**：V1.0  
**创建时间**：2026-05-24 01:05  
**状态**：已定稿
