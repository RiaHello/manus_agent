# Manus Agent - 前端项目

LangGraph 多智能体旅行规划演示系统的前端部分。

## 技术栈

- **框架**: Vue 3 (Composition API)
- **语言**: TypeScript
- **状态管理**: Pinia
- **样式**: Tailwind CSS
- **构建工具**: Vite
- **HTTP 客户端**: Axios

## 项目结构

```
frontend/
├── src/
│   ├── components/      # 可复用组件
│   ├── stores/          # Pinia 状态管理
│   ├── services/        # API 调用封装
│   ├── mocks/           # Mock 数据
│   ├── types/           # TypeScript 类型定义
│   ├── utils/           # 工具函数
│   ├── App.vue          # 主应用组件
│   ├── main.ts          # 应用入口
│   └── style.css        # 全局样式
├── .env                 # 环境变量
├── .env.example         # 环境变量示例
├── vite.config.ts       # Vite 配置
├── tailwind.config.js   # Tailwind 配置
└── package.json         # 依赖配置
```

## 环境变量

项目使用环境变量控制 Mock 模式和后端连接：

```env
# API 基础路径（使用相对路径，由 Vite 代理）
VITE_API_BASE_URL=/api

# WebSocket 路径（使用相对路径，由 Vite 代理）
VITE_WS_URL=/ws

# Mock 模式开关（true: 使用 Mock 数据，false: 连接真实后端）
VITE_USE_MOCK=true

# 后端代理目标（默认指向 Agent/Tester 自动验证端口 8099）
# 用户门禁验收时改为 http://localhost:8003
VITE_BACKEND_PROXY_TARGET=http://localhost:8099
```

### 如何切换 Mock/真实后端？

1. **使用 Mock 数据**（前端开发阶段）:
   ```env
   VITE_USE_MOCK=true
   ```

2. **连接真实后端**（后端开发完成后）:
   ```env
   VITE_USE_MOCK=false
   ```

## 开发命令

### 安装依赖

```bash
npm install
```

### 开发模式（Agent/Tester 自动验证端口）

```bash
npm run dev -- --host 127.0.0.1 --port 5199
```

默认代理到后端 `http://localhost:8099`。

### 用户门禁验收模式

```bash
VITE_BACKEND_PROXY_TARGET=http://localhost:8003 npm run dev -- --host 127.0.0.1 --port 5175
```

代理到用户验收端口 `http://localhost:8003`。

### 类型检查

```bash
npm run type-check
```

### 代码检查

```bash
npm run lint
```

### 生产构建

```bash
npm run build
```

## 端口说明

- **Agent/Tester 自动验证端口**:
  - 前端: `5199`
  - 后端: `8099`

- **用户门禁验收端口**:
  - 前端: `5175`
  - 后端: `8003`

## WebSocket 消息类型

项目严格遵守 `docs/api-contracts.md` 中定义的 WebSocket 消息协议。

### 前端 → 后端

- `query`: 发送旅行规划问题

### 后端 → 前端

- `node_status`: 节点状态变更
- `edge_highlight`: 边高亮
- `log`: 实时日志推送
- `final_answer`: 最终回答
- `error`: 错误推送

详细定义见 `src/types/websocket.ts`。

## Mock 数据

Mock 数据集中存放在 `src/mocks/` 目录：

- `websocket.mock.ts`: WebSocket 消息 Mock

使用 `mockWebSocketMessages()` 函数模拟完整的旅行规划流程。

## 响应式布局

项目支持以下分辨率：

- 1280px
- 1440px (主要目标)
- 1920px

## 注意事项

1. **所有环境变量必须以 `VITE_` 前缀开头**，否则 Vite 不会注入到客户端
2. **前端代码永远使用相对路径 `/api` 和 `/ws`**，不得硬编码后端端口
3. **修改 `vite.config.ts` 或 `.env` 后必须重启开发服务器**
4. **Mock 数据字段必须与 `api-contracts.md` 一致**

## 开发规范

详细开发规范请参考：

- `harness-core/dev-standards/frontend.md`
- `docs/api-contracts.md`
- `docs/prototypes/` (设计原型)
