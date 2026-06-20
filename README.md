# manus_agent - LangGraph Agent 可视化平台

基于 LangGraph 的多智能体旅行规划助手，提供实时 Agent 流转可视化和详细日志。

## 🚀 快速开始

### 方式一：使用启动脚本（推荐）

```bash
# 1. 启动所有服务
./start.sh

# 2. 查看服务状态
./status.sh

# 3. 停止所有服务
./stop.sh
```

### 方式二：手动启动

**终端 1 - 后端**：
```bash
cd backend
PYTHONPATH=.. python3.11 -m uvicorn src.main:app --host 127.0.0.1 --port 8099 --reload
```

**终端 2 - 前端**：
```bash
cd frontend
npm run dev
```

---

## 📋 脚本说明

### `start.sh` - 启动脚本

**功能**：
- ✅ 自动检查 Python、Node.js 环境
- ✅ 自动检查并安装缺失的依赖
- ✅ 检查端口占用情况
- ✅ 后台启动前后端服务
- ✅ 日志输出到文件（`backend.log`、`frontend.log`）
- ✅ 支持 Ctrl+C 优雅停止

**使用方法**：
```bash
./start.sh
```

**启动后访问**：http://localhost:5175

---

### `stop.sh` - 停止脚本

**功能**：
- 🛑 停止所有前后端服务
- 🧹 可选清理日志文件

**使用方法**：
```bash
# 停止服务
./stop.sh

# 停止服务并清理日志
./stop.sh --clean-logs
```

---

### `status.sh` - 状态检查脚本

**功能**：
- 📊 检查前后端服务运行状态
- 🔍 检查端口占用情况
- 💚 HTTP 健康检查
- 📝 查看最近日志

**使用方法**：
```bash
# 查看服务状态
./status.sh

# 查看状态 + 最近 20 条日志
./status.sh --logs 20

# 查看状态 + 最近 50 条日志
./status.sh --logs 50
```

---

## 🛠️ 开发命令

### 前端开发

```bash
cd frontend

# 开发模式（热重载）
npm run dev

# 类型检查
npm run type-check

# 单元测试
npm run test

# 监听模式运行测试
npm run test:watch

# 构建生产版本
npm run build

# 预览生产构建
npm run preview
```

### 后端开发

```bash
cd backend

# 运行所有测试
PYTHONPATH=. python3.11 -m pytest tests/ -v

# 运行 WebSocket 测试
PYTHONPATH=. python3.11 -m pytest tests/test_websocket.py -v

# 运行错误处理测试
PYTHONPATH=. python3.11 -m pytest tests/ -k error -v

# 运行集成测试
PYTHONPATH=. python3.11 -m pytest tests/ -k integration -v

# 代码检查
python3.11 -m ruff check src/ tests/

# 类型检查
python3.11 -m mypy src/ tests/
```

---

## 📁 项目结构

```
manus_agent/
├── backend/                 # 后端（FastAPI + LangGraph）
│   ├── src/
│   │   ├── api/            # API 路由和 WebSocket
│   │   ├── core/           # LangGraph 节点和工作流
│   │   ├── models/         # Pydantic 模型
│   │   └── tools/          # 外部 API 工具
│   ├── tests/              # 后端测试
│   ├── requirements.txt    # Python 依赖
│   └── .env                # 后端配置
│
├── frontend/               # 前端（Vue 3 + TypeScript）
│   ├── src/
│   │   ├── components/     # Vue 组件
│   │   ├── services/       # WebSocket 服务
│   │   ├── stores/         # Pinia 状态管理
│   │   └── types/          # TypeScript 类型
│   ├── package.json        # Node 依赖
│   └── .env                # 前端配置
│
├── docs/                   # 项目文档
│   ├── PRD.md             # 产品需求文档
│   ├── api-contracts.md   # API 契约
│   └── Plan.md            # 开发计划
│
├── .sdd/                   # 开发记录
│   ├── tasks.json         # 任务列表
│   ├── experience.md      # 开发经验
│   └── bug_fix/           # Bug 修复报告
│
├── start.sh               # 启动脚本 ⭐
├── stop.sh                # 停止脚本 ⭐
├── status.sh              # 状态检查脚本 ⭐
└── README.md              # 本文件
```

---

## ✨ 功能特性

### 1. Agent 流转可视化

- **节点状态实时更新**：Planner、Executor、Synthesizer
- **双向箭头高亮**：可视化 Planner ↔ Executor 循环
- **进度显示**：迭代次数、子任务执行进度

### 2. 手动控制模式

- **逐步执行**：每个节点执行前等待用户确认
- **详细日志**：显示每个节点的输入、输出和状态信息
- **暂停继续**：通过"下一步"按钮控制流程

### 3. 实时日志

- **分节点日志**：Planner、Executor、Synthesizer 独立显示
- **详细信息**：输入、输出、State 状态
- **错误高亮**：错误日志红色显示

### 4. 外部 API 集成

- **天气查询**：高德地图 API
- **POI 搜索**：餐厅、景点推荐
- **网页搜索**：Tavily Search API
- **LLM 推理**：DeepSeek API

---

## 🌐 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端 | http://localhost:5175 | Vue 3 应用 |
| 后端 | http://127.0.0.1:8099 | FastAPI 服务 |
| 健康检查 | http://127.0.0.1:8099/health | 后端健康状态 |
| WebSocket | ws://127.0.0.1:8099/ws | 实时通信 |

---

## 🔧 配置说明

### 后端配置 (`backend/.env`)

```bash
# 服务配置
HOST=127.0.0.1
PORT=8099
DEBUG=true

# API Keys
DEEPSEEK_API_KEY=your_deepseek_key
AMAP_API_KEY=your_amap_key
TAVILY_API_KEY=your_tavily_key
```

### 前端配置 (`frontend/.env`)

```bash
# Mock 模式（开发测试用）
VITE_USE_MOCK=false

# 后端代理
VITE_BACKEND_PROXY_TARGET=http://localhost:8099
```

---

## 🧪 测试

### 前端测试

```bash
cd frontend
npm run test

# 测试覆盖：
# ✅ WebSocket 连接管理
# ✅ 心跳机制 (ping/pong)
# ✅ 重连逻辑
# ✅ 状态管理
```

### 后端测试

```bash
cd backend
PYTHONPATH=. python3.11 -m pytest tests/ -v

# 测试覆盖：
# ✅ WebSocket 连接和消息验证
# ✅ LangGraph 工作流
# ✅ 工具执行（天气、POI、搜索）
# ✅ 错误处理（超时、LLM 错误）
```

---

## 📝 日志文件

启动脚本会自动将日志输出到文件：

```bash
# 实时查看后端日志
tail -f backend.log

# 实时查看前端日志
tail -f frontend.log

# 查看最近 50 条后端日志
tail -n 50 backend.log

# 搜索错误日志
grep -i error backend.log
```

---

## 🐛 常见问题

### 1. 端口被占用

**错误**：`Address already in use`

**解决**：
```bash
# 查看占用端口的进程
lsof -i :8099  # 后端
lsof -i :5175  # 前端

# 杀死进程
kill -9 <PID>

# 或使用停止脚本
./stop.sh
```

### 2. WebSocket 连接失败

**检查**：
1. 后端是否正常启动：`./status.sh`
2. 浏览器控制台是否有错误
3. 清空浏览器缓存并刷新

### 3. Invalid JSON format 错误

这个问题已在最新修复中解决（2026-05-24）。如果仍然出现：
- 确保使用最新代码
- 清空浏览器缓存
- 重启服务：`./stop.sh && ./start.sh`

### 4. Python/Node 依赖问题

```bash
# 重新安装后端依赖
cd backend
pip3.11 install -r requirements.txt --force-reinstall

# 重新安装前端依赖
cd frontend
rm -rf node_modules package-lock.json
npm install
```

---

## 📚 相关文档

- **产品文档**：[docs/PRD.md](docs/PRD.md)
- **API 契约**：[docs/api-contracts.md](docs/api-contracts.md)
- **开发计划**：[docs/Plan.md](docs/Plan.md)
- **开发经验**：[.sdd/experience.md](.sdd/experience.md)
- **Bug 修复记录**：[.sdd/bug_fix/](.sdd/bug_fix/)

---

## 🎯 使用示例

### 自动流转模式

1. 访问 http://localhost:5175
2. 输入查询：`"帮我规划北京三日游"`
3. 点击"提交 Query"
4. 观察 Agent 自动流转：Planner → Executor → Synthesizer
5. 查看实时日志和最终回答

### 手动控制模式

1. 勾选"启用手动控制"
2. 输入查询并提交
3. 每个节点执行前会等待
4. 点击"下一步"按钮继续
5. 查看每个节点的详细输入、输出和状态

---

## 🤝 技术栈

### 后端

- **框架**：FastAPI + PyCore
- **Agent**：LangGraph + LangChain
- **LLM**：DeepSeek Chat API
- **外部 API**：高德地图、Tavily Search
- **测试**：pytest + pytest-asyncio

### 前端

- **框架**：Vue 3 + TypeScript
- **状态管理**：Pinia
- **样式**：Tailwind CSS v4
- **通信**：WebSocket (原生)
- **测试**：Vitest

---

## 📄 License

本项目仅用于学习和演示目的。

---

## 💡 提示

- 首次运行建议使用 `./start.sh`，会自动检查并安装依赖
- 开发时推荐手动启动（两个终端），便于实时查看日志
- 生产环境建议使用 Docker 或 PM2 管理进程
- 定期清理日志文件：`./stop.sh --clean-logs`

---

**Happy Coding! 🎉**
