# 开发计划 - Manus Agent

> **设计阶段与开发阶段的衔接文件。所有开发进度以本文件为准。**

---

## 一、功能清单总览

| 序号 | 功能名称 | 一句话描述 | 对应页面 | 优先级 | 状态 |
|------|---------|-----------|---------|--------|------|
| F-01-01 | Query 输入与提交 | 用户输入问题并提交给后端 | P01 主页 | MVP | 待开发 |
| F-01-02 | Agent 流转图实时更新 | 实时显示 Planner/Executor 节点状态和双向箭头高亮 | P01 主页 | MVP | 待开发 |
| F-01-03 | 实时日志流展示 | 实时追加后端推送的 LangGraph 日志 | P01 主页 | MVP | 待开发 |
| F-01-04 | 最终回答展示 | 展示 Agent 生成的旅行规划 Markdown 内容 | P01 主页 | MVP | 待开发 |
| F-01-05 | WebSocket 连接管理 | 管理 WebSocket 连接、重连、错误处理 | P01 主页 | MVP | 待开发 |
| F-01-06 | 错误提示与处理 | 显示工具调用失败、连接断开等错误 | P01 主页 | MVP | 待开发 |

---

## 二、数据契约摘要

> 完整数据契约见 `PRD.md`；接口契约见 `api-contracts.md`

### 统一响应格式

- **成功**：`{"code": 200, "message": "success", "data": { ... }}`
- **错误**：`{"code": <错误码>, "message": "<错误描述>", "data": null}`

### WebSocket 消息类型

| 消息类型 | 方向 | 用途 |
|---------|------|------|
| `query` | 前端 → 后端 | 发送用户问题 |
| `node_status` | 后端 → 前端 | 推送节点状态变更 |
| `edge_highlight` | 后端 → 前端 | 推送箭头高亮 |
| `log` | 后端 → 前端 | 推送实时日志 |
| `final_answer` | 后端 → 前端 | 推送最终回答 |
| `error` | 后端 → 前端 | 推送错误信息 |

---

## 二点五、外部服务与测试权限清单

> **进入多智能体自动化开发前必须确认。真实 Key / Token / Secret 不写入本文档或任何 `docs/**`、`.sdd/**` 可读产物，只记录字段名、用途和配置状态；真实值只能进入 `.env` 等配置文件。**

| 服务 | 用途 | 配置项字段 | MVP 必需 | Tester 完整联调权限 | 缺失时策略 | 状态 |
|------|------|------------|----------|--------------------|------------|------|
| **DeepSeek Chat** | Planner COT 推理、Executor ReAct 推理、穿衣建议工具 | `DEEPSEEK_API_KEY`, `DEEPSEEK_BASE_URL` | **是** | 测试 Key + 可调用额度 | Mock 静态回复，仅可标记降级验收 | ✅ 已配置 |
| **高德天气 API** | 查询目的地天气（温度、天气状况） | `AMAP_API_KEY` | **是** | 测试 Key + 可调用额度 | Mock 静态数据，仅可标记降级验收 | ✅ 已配置 |
| **高德 POI API** | 搜索餐厅、景点 | `AMAP_API_KEY` | **是** | 测试 Key + 可调用额度 | Mock 静态数据，仅可标记降级验收 | ✅ 已配置 |
| **Tavily Search API** | 网页搜索（旅行攻略、实时信息） | `TAVILY_API_KEY` | **是** | 测试 Key + 可调用额度 | Mock 静态数据，仅可标记降级验收 | ✅ 已配置 |

### 外部服务测试策略

1. **真实 API 联调**：优先使用真实 API Key 进行联调（已配置）
2. **降级 Mock**：如果 API Key 失效或限流，工具层实现 Mock 降级方案
3. **验收标准**：
   - 真实 API 联调成功：验收通过
   - Mock 降级：标记"降级验收"，提示用户更新 Key 后重测

---

## 三、前端开发清单

| 序号 | 页面名称 | 涉及功能 | Mock 数据来源 | 状态 |
|------|---------|---------|--------------|------|
| P01 | 主页（对话页） | F-01-01, F-01-02, F-01-03, F-01-04, F-01-05, F-01-06 | `api-contracts.md` 第 "前端 Mock 数据示例" 章节 | 待开发 |

### 前端自动验收标准

- [ ] 所有页面 UI 与原型一致
- [ ] 所有页面使用 Mock 数据可正常交互
- [ ] Mock 数据格式与 `api-contracts.md` 完全一致
- [ ] WebSocket 连接、重连、错误处理正常
- [ ] 节点状态、箭头高亮、日志追加、最终回答展示正常
- [ ] **Agent/Tester 自动验收通过**

> **前端 Mock 页面完成后触发用户门禁**，由用户验收 UI/UX 效果；用户确认后自动进入后端基础设施开发。  
> **前端 Mock 只用于前端 MVP 和接口契约对齐**；后端业务任务完成时，必须把对应前端 service/page 切到 `VITE_USE_MOCK=false` 的真实后端联调路径。

---

## 四、后端开发清单

| 序号 | 功能名称 | 依赖 | 对应接口 | 状态 |
|------|---------|------|---------|------|
| **B00** | **基础设施** | 无 | `GET /health`<br>`WS /ws` | 待开发 |
| B00-01 | 项目初始化（目录结构、依赖安装） | 无 | - | 待开发 |
| B00-02 | 配置管理（读取 `.env`，配置类） | B00-01 | - | 待开发 |
| B00-03 | 日志系统（结构化日志、文件输出） | B00-02 | - | 待开发 |
| B00-04 | FastAPI 应用骨架（健康检查） | B00-03 | `GET /health` | 待开发 |
| B00-05 | WebSocket 服务端（连接管理、心跳） | B00-04 | `WS /ws` | 待开发 |
| **B01** | **LangGraph Workflow** | B00 | - | 待开发 |
| B01-01 | 定义 AgentState（状态类） | B00-02 | - | 待开发 |
| B01-02 | 实现 Planner 节点（COT 推理） | B01-01 | - | 待开发 |
| B01-03 | 实现 Executor 节点（ReAct 循环） | B01-01 | - | 待开发 |
| B01-04 | 构建 StateGraph（节点 + 边 + 条件路由） | B01-02, B01-03 | - | 待开发 |
| **B02** | **工具层实现** | B01 | - | 待开发 |
| B02-01 | `temperature_search`（高德天气 API） | B00-02 | - | 待开发 |
| B02-02 | `cloth_advice`（DeepSeek Chat） | B00-02 | - | 待开发 |
| B02-03 | `search_restaurants`（高德 POI API） | B00-02 | - | 待开发 |
| B02-04 | `search_attractions`（高德 POI API） | B00-02 | - | 待开发 |
| B02-05 | `web_search`（Tavily Search API） | B00-02 | - | 待开发 |
| **B03** | **WebSocket 消息推送** | B01, B00-05 | `WS /ws` | 待开发 |
| B03-01 | 实现 `node_status` 推送 | B01-04 | - | 待开发 |
| B03-02 | 实现 `edge_highlight` 推送 | B01-04 | - | 待开发 |
| B03-03 | 实现 `log` 推送 | B01-04 | - | 待开发 |
| B03-04 | 实现 `final_answer` 推送 | B01-04 | - | 待开发 |
| B03-05 | 实现 `error` 推送 | B01-04 | - | 待开发 |
| **B04** | **前后端联调** | B03, P01 | `WS /ws` | 待开发 |
| B04-01 | 前端切换到真实后端（`VITE_USE_MOCK=false`） | B03-05 | - | 待开发 |
| B04-02 | 完整流程验收（输入 Query → 显示流转 → 展示回答） | B04-01 | - | 待开发 |
| **B05** | **错误处理与优化** | B04 | - | 待开发 |
| B05-01 | 工具调用超时处理（30s） | B02 | - | 待开发 |
| B05-02 | LLM 调用失败重试（最多 3 次） | B01-02, B01-03 | - | 待开发 |
| B05-03 | 循环控制（Planner 4 次、Executor 2 次、子任务 10 个） | B01-04 | - | 待开发 |
| B05-04 | WebSocket 断线重连（前端 + 后端） | B00-05 | - | 待开发 |

### 后端任务验收规则

- **基础设施任务（B00）**：
  - 禁止自己重写 `config.py`、`server.py`、`logger.py`
  - 配置管理使用 `pycore.core.ConfigManager`，服务器使用 `pycore.api.APIServer`
  - 数据库骨架从 `pycore/integrations/db/` 复制模板（本项目无数据库）
  - 验收标准：ruff/mypy 通过、单元测试通过、`GET /health` 返回 200
  - **自动连续执行，不触发用户门禁**

- **业务任务（B01-B05）**：
  - 必须在任务内完成真实联调验收，每个功能是一个完整闭环（后端 API + 前端 Mock 切真实）
  - 真实联调验收至少包含：
    - `VITE_USE_MOCK=false` 时前端调用真实后端 API
    - 对应页面核心操作可用
    - 页面不得展示该功能相关 `[Mock]` 数据、Mock 账号提示或 Mock-only 文案
    - Tester 能证明请求命中真实后端，而不是 `frontend/src/mocks/*`
  - **每个功能完成后触发用户门禁**

- **最终 E2E / 回归阶段**：
  - 只做全系统复查，不承担第一次前后端联调
  - 涉及外部服务的后端任务，必须引用「外部服务与测试权限清单」
  - 如果必要 Key / 权限缺失，只能标记 Mock/fallback 验收，不得宣称真实外部服务联调通过

---

## 五、功能详情（开发时逐个展开）

> 以下详情在开发阶段由 Developer 和 Tester 逐个展开和验收。

### 5.1 F-01-01：Query 输入与提交

**优先级**：MVP  
**对应页面**：P01 主页 - 顶部输入区  
**功能描述**：用户在输入框输入问题，点击"发送"按钮或按下 Enter 键后，前端通过 WebSocket 发送 `query` 消息给后端。

**前端实现要点**：
- 输入框组件：`QueryInput.vue`
- 长度限制：1-500 字符
- 发送按钮：点击或 Enter 触发
- 发送后禁用输入框，直到收到 `final_answer` 或 `error`
- WebSocket 消息格式：`{"type": "query", "payload": {"query": "..."}}`

**后端实现要点**：
- 接收 WebSocket 消息
- 验证 `query` 长度（1-500）
- 启动 LangGraph Workflow
- 如果验证失败，推送 `error` 消息

**验收标准**：
- [ ] 输入 "帮我规划北京3日游"，后端收到消息
- [ ] 输入空字符串，前端显示提示 "Query 不能为空"
- [ ] 输入超过 500 字符，前端显示提示 "Query 过长"
- [ ] 发送后输入框禁用，直到收到回答或错误

---

### 5.2 F-01-02：Agent 流转图实时更新

**优先级**：MVP  
**对应页面**：P01 主页 - 左侧流转图  
**功能描述**：实时显示 Planner/Executor 节点状态（idle/running/completed/error）和双向箭头高亮（蓝色向下、绿色向上）。

**前端实现要点**：
- 流转图组件：`FlowDiagram.vue`
- 节点卡片：`NodeCard.vue`（显示 Planner/Executor 状态 + 进度）
- 箭头指示器：`ArrowIndicator.vue`（双向箭头 + 高亮动画）
- 监听 `node_status` 和 `edge_highlight` 消息
- 状态映射：`idle` → 灰色，`running` → 蓝色 + 旋转图标，`completed` → 绿色 + ✓，`error` → 红色 + ✗
- 箭头高亮：`direction: "down"` → 向下箭头蓝色，`direction: "up"` → 向上箭头绿色
- 3 秒后自动取消箭头高亮

**后端实现要点**：
- 在 Planner 节点开始/结束时推送 `node_status`
- 在 Executor 节点开始/结束时推送 `node_status`
- 在 Planner → Executor 流转时推送 `edge_highlight` (`direction: "down"`)
- 在 Executor → Planner 流转时推送 `edge_highlight` (`direction: "up"`)

**验收标准**：
- [ ] Planner 开始时，节点变蓝色 + 旋转图标
- [ ] Planner → Executor 时，向下箭头变蓝色 3 秒
- [ ] Executor 开始时，节点变蓝色 + 旋转图标
- [ ] Executor → Planner 时，向上箭头变绿色 3 秒
- [ ] Planner 完成时，节点变绿色 + ✓
- [ ] 如果出现错误，对应节点变红色 + ✗

---

### 5.3 F-01-03：实时日志流展示

**优先级**：MVP  
**对应页面**：P01 主页 - 右侧日志卡片  
**功能描述**：实时追加后端推送的 LangGraph 日志，包括 Planner 分解子任务、Executor 调用工具、工具返回结果等。

**前端实现要点**：
- 日志面板组件：`LogPanel.vue`
- 单条日志组件：`LogEntry.vue`
- 监听 `log` 消息
- 日志格式：`[时间戳] 图标 节点名 | 动作`
- 图标映射：`planner` → 🧠，`executor` → 🛠️
- 自动滚动到最新日志
- 超过 1000 条日志时启用虚拟滚动（性能优化）

**后端实现要点**：
- 在 Planner 分解子任务时推送 `log`
- 在 Executor 选择工具时推送 `log`
- 在工具调用返回时推送 `log`
- 日志字段：`timestamp`, `node`, `action`, `input`, `output`

**验收标准**：
- [ ] Planner 分解子任务后，日志显示 "分解子任务"
- [ ] Executor 调用工具后，日志显示 "Tool: temperature_search"
- [ ] 工具返回结果后，日志显示输入输出
- [ ] 日志自动滚动到最新一条
- [ ] 日志按时间戳倒序排列

---

### 5.4 F-01-04：最终回答展示

**优先级**：MVP  
**对应页面**：P01 主页 - 右侧回答卡片  
**功能描述**：展示 Agent 生成的旅行规划 Markdown 内容。

**前端实现要点**：
- 回答卡片组件：`AnswerCard.vue`
- 监听 `final_answer` 消息
- 使用 Markdown 渲染器（如 `marked` + `highlight.js`）
- 回答卡片初始隐藏，收到消息后自动展开
- 输入框重新启用

**后端实现要点**：
- Planner 汇总结果后生成 Markdown 格式回答
- 推送 `final_answer` 消息
- 消息字段：`answer`（Markdown 字符串）

**验收标准**：
- [ ] 收到 `final_answer` 后，回答卡片展开
- [ ] Markdown 正确渲染（标题、列表、粗体等）
- [ ] 输入框重新启用，可以发送下一个 Query
- [ ] 回答内容包含天气、穿衣、景点、餐厅推荐

---

### 5.5 F-01-05：WebSocket 连接管理

**优先级**：MVP  
**对应页面**：P01 主页（全局）  
**功能描述**：管理 WebSocket 连接、重连、错误处理。

**前端实现要点**：
- WebSocket 客户端封装：`services/websocket.ts`
- 连接端点：`ws://localhost:8000/ws`
- 心跳机制：每 30 秒发送一次 ping
- 断线重连：最多 3 次，每次间隔 3 秒
- 连接失败后显示错误提示："连接失败，请刷新页面重试"

**后端实现要点**：
- WebSocket 服务端：`api/websocket.py`
- 心跳响应：收到 ping 后回复 pong
- 连接管理：记录活跃连接，断线时清理

**验收标准**：
- [ ] 页面加载后自动连接 WebSocket
- [ ] 连接成功后显示 "已连接"（可选）
- [ ] 连接断开后自动重连（最多 3 次）
- [ ] 3 次重连失败后显示错误提示
- [ ] 心跳机制正常（无超时断线）

---

### 5.6 F-01-06：错误提示与处理

**优先级**：MVP  
**对应页面**：P01 主页（全局）  
**功能描述**：显示工具调用失败、连接断开等错误。

**前端实现要点**：
- 监听 `error` 消息
- 在日志区域显示错误日志（红色）
- 如果有 `node`，将对应节点标记为错误状态（红色边框 + ✗）
- 显示 `alert` 提示用户："发生错误：{message}，请刷新页面重试"
- 输入框重新启用

**后端实现要点**：
- 工具调用失败时推送 `error`
- LLM 调用失败时推送 `error`
- 超时、超过最大迭代次数时推送 `error`
- 错误消息字段：`message`, `node`, `error_code`

**验收标准**：
- [ ] 工具调用超时后，日志显示 "工具调用超时：temperature_search"
- [ ] 对应 Executor 节点变红色 + ✗
- [ ] 显示 `alert` 提示用户
- [ ] 输入框重新启用

---

## 六、开发顺序建议

> 以下顺序是默认推荐节奏，实际开发以 Planner 产出的 `tasks.json` 为准。

### **阶段 1：前端 MVP（Mock，用户先验收 UI/UX）**

1. 初始化前端项目（Vue 3 + TypeScript + Tailwind CSS）
2. 创建组件结构（`QueryInput.vue`, `FlowDiagram.vue`, `LogPanel.vue`, `AnswerCard.vue`）
3. 实现 Pinia Store（状态管理）
4. 实现 WebSocket 客户端封装（使用 Mock 数据）
5. 实现所有前端功能（F-01-01 → F-01-06）
6. 验收（用户门禁）：用户打开页面，确认布局、配色、交互与原型一致

**预计产物**：
- `frontend/src/App.vue`
- `frontend/src/components/*.vue`
- `frontend/src/store/agent.ts`
- `frontend/src/services/websocket.ts`
- `frontend/src/mocks/websocket.mock.ts`

---

### **阶段 2：后端基础设施（自动连续执行，不触发用户门禁）**

1. 初始化后端项目（FastAPI + LangGraph + 依赖安装）
2. 配置管理（读取 `.env`，配置类）
3. 日志系统（结构化日志、文件输出）
4. FastAPI 应用骨架（健康检查 `GET /health`）
5. WebSocket 服务端（连接管理、心跳）
6. 验收（Agent 自动）：ruff/mypy 通过、单元测试通过、`GET /health` 返回 200

**预计产物**：
- `backend/main.py`
- `backend/config.py`
- `backend/utils/logger.py`
- `backend/api/websocket.py`
- `backend/.env`

---

### **阶段 3：LangGraph Workflow + 工具层（逐功能闭环）**

1. 定义 `AgentState`（状态类）
2. 实现 Planner 节点（COT 推理，使用 DeepSeek）
3. 实现 Executor 节点（ReAct 循环，使用 DeepSeek）
4. 构建 StateGraph（节点 + 边 + 条件路由）
5. 实现 5 个工具（`temperature_search`, `cloth_advice`, `search_restaurants`, `search_attractions`, `web_search`）
6. 实现 WebSocket 消息推送（`node_status`, `edge_highlight`, `log`, `final_answer`, `error`）
7. 验收（用户门禁）：完整流程走通，前端切换到真实后端

**预计产物**：
- `backend/core/langgraph.py`
- `backend/core/planner.py`
- `backend/core/executor.py`
- `backend/tools/*.py`
- `backend/api/websocket.py`（完整版）

---

### **阶段 4：前后端联调 + 错误处理（逐功能闭环）**

1. 前端切换到真实后端（`VITE_USE_MOCK=false`）
2. 完整流程验收（输入 Query → 显示流转 → 展示回答）
3. 实现工具调用超时处理（30s）
4. 实现 LLM 调用失败重试（最多 3 次）
5. 实现循环控制（Planner 4 次、Executor 2 次、子任务 10 个）
6. 实现 WebSocket 断线重连（前端 + 后端）
7. 验收（用户门禁）：所有功能正常，无阻塞性 Bug

**预计产物**：
- 前端真实联调代码
- 后端错误处理代码
- 完整测试报告

---

### **阶段 5：E2E 回归测试**

1. 完整流程回归测试（多组 Query）
2. 边界测试（超长 Query、空 Query、特殊字符）
3. 性能测试（并发连接、长时间运行）
4. 错误恢复测试（断线重连、工具失败）
5. 验收（用户门禁）：全流程通过，无阻塞性 Bug

**预计产物**：
- 测试报告
- Bug 修复记录

---

## 七、技术栈与依赖

### 前端

| 依赖 | 版本 | 用途 |
|------|------|------|
| `vue` | ^3.4.0 | 前端框架 |
| `pinia` | ^2.1.0 | 状态管理 |
| `tailwindcss` | ^3.4.0 | 样式 |
| `typescript` | ^5.3.0 | 类型系统 |
| `vite` | ^5.0.0 | 构建工具 |
| `marked` | ^11.0.0 | Markdown 渲染 |
| `highlight.js` | ^11.9.0 | 代码高亮 |

### 后端

| 依赖 | 版本 | 用途 |
|------|------|------|
| `fastapi` | ^0.110.0 | Web 框架 |
| `uvicorn` | ^0.27.0 | ASGI 服务器 |
| `langgraph` | ^0.1.0 | 多智能体编排 |
| `httpx` | ^0.26.0 | HTTP 客户端（`trust_env=False`） |
| `openai` | ^1.10.0 | DeepSeek API 调用（OpenAI 兼容） |
| `tavily-python` | ^0.3.0 | Tavily 搜索 API |
| `pydantic` | ^2.6.0 | 数据验证 |
| `python-dotenv` | ^1.0.0 | 环境变量管理 |

---

## 八、风险与缓解

| 风险 | 等级 | 缓解措施 | 负责人 |
|------|------|---------|--------|
| **LangGraph 版本不稳定** | 中 | 固定版本号 `0.1.x`，等 0.2+ 稳定版 | Developer |
| **外部 API 限流** | 高 | 实现请求限流、缓存机制、降级 Mock | Developer |
| **DeepSeek API 不稳定** | 中 | 实现重试机制（最多 3 次），考虑备用 LLM | Developer |
| **WebSocket 断线** | 中 | 实现自动重连（最多 3 次），心跳检测 | Developer |
| **Planner/Executor 无限循环** | 低 | 设置硬限制（Planner 4 次、Executor 2 次） | Developer |

---

## 九、验收清单（最终交付前核对）

- [ ] 所有功能清单（F-01-01 → F-01-06）已实现
- [ ] 所有后端任务（B00 → B05）已完成
- [ ] 前端 UI 与原型一致
- [ ] 前端 Mock 数据与 `api-contracts.md` 一致
- [ ] 后端 WebSocket 消息格式与 `api-contracts.md` 一致
- [ ] 真实外部 API 联调成功（DeepSeek + 高德 + Tavily）
- [ ] 错误处理正常（超时、重试、循环控制）
- [ ] WebSocket 连接、重连、心跳正常
- [ ] E2E 回归测试通过
- [ ] ruff/mypy/单元测试通过
- [ ] 用户验收通过

---

**文档版本**：V1.0  
**创建时间**：2026-05-24 01:05  
**状态**：已定稿，待进入开发
