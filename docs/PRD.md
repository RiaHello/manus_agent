# PRD：Manus Agent - LangGraph 多智能体旅行规划演示系统

---

## 1. 背景与调研结论

### 1.1 产品定位

**Manus Agent** 是一个面向开发者的 **LangGraph 多智能体系统可视化演示工具**，通过旅行规划场景展示 Planner（COT）和 Executor（ReAct）的协作流程。

### 1.2 核心价值

- **可视化架构**：实时展示 Agent 状态流转（Planner ↔ Executor 循环）
- **透明推理过程**：结构化日志记录每一步的 Thought、Tool 调用和 Observation
- **真实工具集成**：接入高德天气/POI、Tavily 搜索等真实 API，而非 Mock 数据

### 1.3 竞品调研结论

基于对 LangGraph 官方示例、LangSmith Playground、ChatGPT 等产品的调研，选择**方案 A（开发者友好型）**：

- **左侧**：Agent 流转图（实时状态更新）
- **右侧**：结构化日志流（时间戳 + 节点 + 动作 + 参数 + 结果）
- **顶部**：Query 输入框
- **底部**：最终回答（Markdown 渲染）

---

## 2. 页面清单与跳转逻辑

### 2.1 页面清单

| 序号 | 页面名称 | 页面类型 | 可见角色 | 入口来源 | 跳转去向 |
|------|---------|---------|---------|---------|---------|
| P01 | 主页（对话页） | 对话页 + 可视化页 | 所有访问者 | 根路径 `/` | 无跳转（单页应用） |

### 2.2 页面布局说明

**P01 主页布局**：

```
┌─────────────────────────────────────────────────────────────┐
│  顶部：Query 输入区                                          │
│  ┌───────────────────────────────────────────────────┐      │
│  │ [输入框] 帮我规划一下北京3日游                      │ [发送]│
│  └───────────────────────────────────────────────────┘      │
├─────────────────────────────────────────────────────────────┤
│  左侧（40%）：Agent 流转图       │  右侧（60%）：实时日志   │
│  ┌─────────────────────────┐   │  ┌─────────────────────┐ │
│  │      START              │   │  │ [时间戳] 日志内容   │ │
│  │        ↓                │   │  │ • Planner 开始     │ │
│  │  ┌─────────┐            │   │  │ • 子任务1: 查天气  │ │
│  │  │Planner  │            │   │  │ • Executor 执行... │ │
│  │  │ (COT)   │ 迭代 2/4   │   │  │                     │ │
│  │  └─────────┘            │   │  │ [自动滚动]         │ │
│  │      ↓  ↑  双向箭头     │   │  └─────────────────────┘ │
│  │      ↓  ↑  (方向高亮)   │   │                           │
│  │  ┌─────────┐            │   │  底部：最终回答区         │
│  │  │Executor │            │   │  ┌─────────────────────┐ │
│  │  │(ReAct)  │ 子任务3/5  │   │  │ 📝 为您规划的北京... │ │
│  │  └─────────┘            │   │  └─────────────────────┘ │
│  │        ↓                │   │                           │
│  │       END               │   │                           │
│  └─────────────────────────┘   │                           │
└─────────────────────────────────────────────────────────────┘

说明：
- Planner 和 Executor 之间有双向箭头（↓ 和 ↑）
- 当 Planner → Executor 时，向下箭头高亮（蓝色动画）
- 当 Executor → Planner 时，向上箭头高亮（绿色动画）
- 节点下方显示进度：Planner 显示"迭代 X/4"，Executor 显示"子任务 X/总数"
```

### 2.3 页面跳转图

无跳转（单页应用，无需路由）

---

## 3. 主要功能定义与分析

### 3.1 页面：P01 主页（对话页）

#### 3.1.1 功能清单

| 功能编号 | 功能名称 | 一句话描述 | 用户可感知的完成标准 |
|---------|---------|-----------|-------------------|
| F-01-01 | Query 输入与提交 | 用户输入旅行问题并发送给后端 | 输入框支持多行文本，点击"发送"按钮后禁用输入框并显示加载状态 |
| F-01-02 | Agent 流转图实时更新 | 可视化展示 Planner/Executor 的循环流转状态 | 流转图显示节点（START → Planner ↔ Executor → END），Planner 和 Executor 之间有双向箭头，流转时箭头高亮（向下蓝色/向上绿色），节点显示进度（迭代次数/子任务数），当前节点高亮，已完成节点显示✓ |
| F-01-03 | 实时日志流展示 | 以时间戳 + 结构化格式展示后端日志 | 日志区域实时追加内容，包含：时间戳、节点名称、动作类型、输入参数、输出结果，支持自动滚动到最新 |
| F-01-04 | 最终回答展示 | 展示 Agent 汇总后的旅行计划 | 日志下方独立区域展示 Markdown 格式的最终回答，支持折叠/展开 |
| F-01-05 | 错误处理与提示（简化版） | 当后端出错或连接中断时显示提示 | V1 使用 `alert` + 控制台错误，V2 实现友好 UI |
| F-01-06 | 重置对话（延后至 V2） | 清空当前对话，重新开始新问题 | V1 用刷新页面替代 |

#### 3.1.2 功能边界（做什么 / 不做什么）

| 功能编号 | 包含 | 不包含 |
|---------|------|--------|
| F-01-01 | 文本输入、发送按钮、Enter 快捷键提交、禁用输入框防重复提交 | 不支持语音输入、不支持上传文件、不支持多轮对话历史保存 |
| F-01-02 | 固定流程图（START → Planner ↔ Executor → END），双向箭头高亮显示流转方向，节点显示进度（迭代次数/子任务数），实时状态更新（等待/进行中/已完成/错误） | 不支持动态生成流转图、不支持手动干预节点、不支持分支流程可视化、不支持拖拽重排节点 |
| F-01-03 | 结构化日志（JSON 解析后分类展示），自动滚动、时间戳、语法高亮 | 不支持日志筛选、不支持日志导出、不支持日志搜索 |
| F-01-04 | Markdown 渲染（标题、列表、加粗），折叠/展开功能 | 不支持编辑回答、不支持复制到剪贴板、不支持分享链接 |
| F-01-05 | WebSocket 断线重连（最多 3 次），错误信息展示 | 不支持离线缓存、不支持错误恢复重试 |

#### 3.1.3 交互细节补充

**流转图节点状态定义**：
- **START**：固定显示，灰色
- **Planner (COT)**：
  - 等待：灰色虚线框
  - 进行中：蓝色实线框 + 旋转图标 ⏳
  - 已完成：绿色实线框 + 打勾 ✓
  - 错误：红色实线框 + 叉号 ✗
  - 显示进度：节点下方显示 "迭代 2/4"（当前迭代/最大迭代）
- **Executor (ReAct)**：同上状态规则
  - 显示进度：节点下方显示 "子任务 3/5"（当前子任务/总子任务）
- **END**：只有在流程完成时显示，绿色

**流转图箭头高亮规则**：
- **Planner 和 Executor 之间有双向箭头**（↓ 向下、↑ 向上）
- **向下箭头（Planner → Executor）**：
  - 默认：灰色 `#D1D5DB`
  - 激活：蓝色 `#3B82F6`，带流动动画
  - 触发时机：Planner 完成任务分解，Executor 开始执行
- **向上箭头（Executor → Planner）**：
  - 默认：灰色 `#D1D5DB`
  - 激活：绿色 `#10B981`，带流动动画
  - 触发时机：Executor 完成子任务，回到 Planner 评估下一步
- **其他箭头（START → Planner、Executor → END）**：
  - 单向箭头，流转时高亮为蓝色

**日志格式示例**：
```
[12:00:01.234] 🧠 Planner | 分解子任务
  Input: "帮我规划一下北京3日游"
  Output: ["查询北京天气", "推荐热门景点", "推荐特色餐厅"]

[12:00:03.567] 🤖 Executor | Tool: temperature_search
  Input: {"location": "北京", "days": 3}
  Output: {"weather": "晴", "temperature": "20-28°C"}

[12:00:05.890] 🤖 Executor | Tool: search_attractions
  Input: {"location": "北京", "limit": 5}
  Output: ["故宫", "长城", "颐和园", "天坛", "鸟巢"]
```

**最终回答示例**：
```markdown
📝 为您规划的北京3日游：

**天气概况**：未来3天晴，20-28°C，适合出行

**第一天：历史文化之旅**
- 上午：故宫（9:00-12:00）
- 午餐：全聚德烤鸭（天安门店）
- 下午：天坛公园（14:00-17:00）

**第二天：长城一日游**
...
```

---

## 4. Mission、Persona、版本规划

### 4.1 Mission（产品使命）

为开发者提供一个**直观可视化的 LangGraph 多智能体系统演示工具**，通过旅行规划场景展示 Planner（COT）和 Executor（ReAct）的协作流程，帮助开发者理解多智能体架构的运行机制。

### 4.2 Persona（目标用户画像）

**开发者 Alex（AI 工程师）**
- **背景**：正在学习 LangGraph，想理解多智能体系统如何工作
- **痛点**：官方文档只有代码示例，看不到运行时的状态流转和日志
- **需求**：希望有一个可视化工具，能实时看到 Planner 如何分解任务、Executor 如何调用工具、以及中间的推理过程
- **使用场景**：在本地运行项目，输入问题，观察流转图和日志，学习架构设计

### 4.3 版本规划

#### 4.3.1 V1 / MVP（核心演示功能）

| 页面 | 包含功能 | 排除功能 | 理由 |
|------|---------|---------|------|
| P01 主页 | F-01-01 Query 输入与提交 | - | 核心交互入口，无法删减 |
| P01 主页 | F-01-02 Agent 流转图实时更新 | 动态流程图生成 | MVP 使用固定流程（START → Planner → Executor → Planner → END），满足演示需求 |
| P01 主页 | F-01-03 实时日志流展示 | 日志筛选、搜索、导出 | MVP 只展示原始日志流，V2 再增强交互能力 |
| P01 主页 | F-01-04 最终回答展示 | 编辑、分享、复制功能 | MVP 只展示结果，不需要二次操作 |
| P01 主页 | 基础错误提示（F-01-05 简化版） | F-01-05 完整错误处理 | MVP 使用 `alert` + 控制台错误即可，V2 再做友好的错误 UI |
| P01 主页 | - | F-01-06 重置对话 | MVP 用刷新页面替代，减少开发成本 |

**V1 技术实现范围**：
- 前端：Vue 3 + TypeScript + WebSocket 客户端
- 后端：FastAPI + LangGraph + WebSocket Server
- LLM：DeepSeek Chat（Planner COT + Executor ReAct + Cloth Advice 工具）
- 外部 API：高德天气/POI + Tavily 搜索
- 5 个工具：`temperature_search`、`cloth_advice`、`search_restaurants`、`search_attractions`、`web_search`

#### 4.3.2 V2+（增强功能）

| 功能 | 预计版本 | 延后理由 |
|------|---------|---------|
| F-01-05 完整错误处理与提示 | V1.1 | 需要设计错误 UI 组件（Toast、Modal），增加前端复杂度 |
| F-01-06 重置对话按钮 | V1.1 | MVP 刷新页面即可实现，优先级低 |
| 日志筛选与搜索 | V1.2 | 需要引入搜索库（如 Fuse.js）和筛选逻辑，非核心演示需求 |
| 日志导出为 JSON/TXT | V1.2 | 需要文件下载逻辑，开发者可直接查看控制台日志 |
| 多轮对话历史记录 | V2.0 | 需要引入数据库（SQLite/PostgreSQL）和用户系统，架构变更大 |
| 动态添加工具 | V2.0 | 需要设计工具配置 UI 和后端插件机制，超出 MVP 范围 |
| 流转图支持分支可视化 | V2.0 | 需要引入图布局算法（如 Dagre），当前固定流程已够用 |
| 性能指标展示（Token 消耗、时间） | V1.3 | 需要后端埋点和前端图表库，开发者可从日志推算 |

### 4.4 Business Rules（关键业务规则）

1. **单次对话限制**：每次只能处理一个 Query，必须等待完成或错误后才能提交新问题
2. **工具调用超时**：每个工具调用最多 30 秒，超时返回错误
3. **Planner 最大迭代次数**：4 次（防止 Planner ↔ Executor 无限循环）
4. **Executor 单任务最大尝试次数**：2 次（ReAct 循环上限）
5. **子任务总数上限**：10 个（防止 Planner 分解过多任务）
6. **WebSocket 心跳**：每 30 秒发送一次心跳，3 次无响应则断线重连
7. **日志大小限制**：单次对话日志最多保留 1000 条，超过则丢弃最旧的

---

## 5. 关键功能实现思路

### 5.1 LangGraph 架构设计（选项 B：Planner 多次介入）

#### 5.1.1 StateGraph 结构

```python
from langgraph.graph import StateGraph, END
from typing import TypedDict, List, Optional

class AgentState(TypedDict):
    query: str                          # 用户输入
    subtasks: List[str]                 # Planner 当前分解的子任务描述
    current_subtask_index: int          # 当前执行索引
    subtask_results: List[dict]         # 子任务执行结果（工具输出）
    planner_iterations: int             # Planner 运行次数（防止无限循环）
    executor_attempts: int              # Executor 当前子任务的尝试次数
    final_answer: str                   # 最终回答
    error: Optional[str]                # 错误信息

workflow = StateGraph(AgentState)
workflow.add_node("planner", planner_node)
workflow.add_node("executor", executor_node)

workflow.set_entry_point("planner")
workflow.add_edge("planner", "executor")
workflow.add_conditional_edges(
    "executor",
    should_continue,
    {
        "back_to_planner": "planner",  # Executor 完成后回到 Planner 评估
        "finish": END                   # Planner 判断任务完成
    }
)
```

#### 5.1.2 Planner 实现（COT - Chain of Thought）

Planner 在每次进入时评估当前状态：
- **第一次进入**：分解用户 Query 为初始子任务
- **后续进入**：根据 Executor 的结果判断是否需要更多子任务，或生成最终回答

```python
async def planner_node(state: AgentState):
    if state['current_subtask_index'] == 0:
        # 第一次：分解初始任务
        prompt = f"""
        用户问题：{state['query']}
        
        请分析这个旅行规划问题，将其分解为 2-5 个子任务。
        可用工具：temperature_search, cloth_advice, search_restaurants, 
                 search_attractions, web_search
        
        输出格式（JSON）：
        {{
            "subtasks": ["查询北京天气", "推荐北京景点", "推荐北京餐厅"]
        }}
        """
        response = await deepseek_client.chat(prompt)
        return {"subtasks": parse_json(response)['subtasks']}
    else:
        # 后续：评估是否完成或需要更多子任务
        prompt = f"""
        用户问题：{state['query']}
        已完成的子任务结果：{state['subtask_results']}
        
        请判断：
        1. 如果信息已足够，生成最终的旅行规划回答
        2. 如果需要更多信息，列出新的子任务
        
        输出格式（JSON）：
        {{
            "status": "complete" 或 "continue",
            "final_answer": "..." (如果 status=complete),
            "new_subtasks": [...] (如果 status=continue)
        }}
        """
        response = await deepseek_client.chat(prompt)
        result = parse_json(response)
        
        if result['status'] == 'complete':
            return {"final_answer": result['final_answer']}
        else:
            return {"subtasks": state['subtasks'] + result['new_subtasks']}
```

#### 5.1.3 Executor 实现（ReAct - Reason + Act）

Executor 根据当前子任务描述，自主选择工具并调用：

```python
async def executor_node(state: AgentState):
    current_subtask = state['subtasks'][state['current_subtask_index']]
    
    # ReAct 循环（最多 2 次）
    for attempt in range(2):
        # Thought: Executor 决定调用哪个工具
        thought_prompt = f"""
        当前子任务：{current_subtask}
        可用工具：temperature_search, cloth_advice, search_restaurants, 
                 search_attractions, web_search
        
        请思考：应该调用哪个工具？参数是什么？
        输出 JSON：{{"tool": "工具名", "params": {{...}}}}
        """
        thought_response = await deepseek_client.chat(thought_prompt)
        tool_choice = parse_json(thought_response)
        
        # Act: 调用工具
        observation = await call_tool(tool_choice['tool'], tool_choice['params'])
        
        # Finish 判断
        finish_prompt = f"工具结果：{observation}，是否完成子任务'{current_subtask}'？"
        finish_decision = await deepseek_client.chat(finish_prompt)
        
        if "完成" in finish_decision or "yes" in finish_decision.lower():
            return {
                "subtask_results": state['subtask_results'] + [observation],
                "current_subtask_index": state['current_subtask_index'] + 1
            }
    
    # 超过 2 轮，返回错误
    return {"error": f"Executor 在子任务 '{current_subtask}' 上循环超时"}
```

#### 5.1.4 循环控制函数

```python
def should_continue(state: AgentState) -> str:
    # 检查 Planner 迭代次数
    if state['planner_iterations'] >= 4:
        return "finish"
    
    # 检查子任务总数
    if len(state['subtasks']) >= 10:
        return "finish"
    
    # 检查是否有错误
    if state.get('error'):
        return "finish"
    
    # 检查是否有最终回答
    if state.get('final_answer'):
        return "finish"
    
    # 检查是否所有子任务已完成
    if state['current_subtask_index'] >= len(state['subtasks']):
        return "back_to_planner"
    
    # 继续执行子任务
    return "back_to_planner"
```

---

### 5.2 工具实现（全部真实 API）

#### 5.2.1 `temperature_search`（高德天气 API）

```python
import httpx

async def temperature_search(location: str, days: int = 3):
    """查询指定城市的天气预报"""
    url = "https://restapi.amap.com/v3/weather/weatherInfo"
    params = {
        "key": AMAP_API_KEY,
        "city": location,
        "extensions": "all"  # 预报天气
    }
    
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.get(url, params=params, timeout=30)
        data = response.json()
        
        if data['status'] == '1':
            forecasts = data['forecasts'][0]['casts'][:days]
            return {
                "location": location,
                "forecast": [
                    {
                        "date": f['date'],
                        "weather": f['dayweather'],
                        "temperature_high": int(f['daytemp']),
                        "temperature_low": int(f['nighttemp']),
                        "wind": f['daywind']
                    }
                    for f in forecasts
                ]
            }
        else:
            raise Exception(f"高德天气 API 错误: {data.get('info')}")
```

#### 5.2.2 `cloth_advice`（DeepSeek Chat API）

```python
async def cloth_advice(temperature_range: dict, weather: str):
    """根据温度和天气推荐穿衣"""
    prompt = f"""
    当前天气：{weather}
    温度范围：{temperature_range['low']}°C - {temperature_range['high']}°C
    
    请推荐适合的穿衣搭配，输出 JSON 格式：
    {{
        "advice": "简短建议",
        "clothes": ["衣物1", "衣物2", ...]
    }}
    """
    
    response = await deepseek_client.chat.completions.create(
        model="deepseek-chat",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    
    return parse_json(response.choices[0].message.content)
```

#### 5.2.3 `search_restaurants`（高德 POI API）

```python
async def search_restaurants(location: str, keywords: str = "", limit: int = 5):
    """搜索餐厅"""
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key": AMAP_API_KEY,
        "keywords": f"{keywords} 餐厅" if keywords else "餐厅",
        "city": location,
        "types": "050000",  # 餐饮服务
        "offset": limit
    }
    
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.get(url, params=params, timeout=30)
        data = response.json()
        
        if data['status'] == '1':
            return {
                "restaurants": [
                    {
                        "name": poi['name'],
                        "address": poi['address'],
                        "rating": float(poi.get('rating', 0)),
                        "cuisine": poi.get('type', '未知'),
                        "price_range": "价格未知"
                    }
                    for poi in data['pois']
                ]
            }
        else:
            raise Exception(f"高德 POI API 错误: {data.get('info')}")
```

#### 5.2.4 `search_attractions`（高德 POI API）

```python
async def search_attractions(location: str, limit: int = 5):
    """搜索景点"""
    url = "https://restapi.amap.com/v3/place/text"
    params = {
        "key": AMAP_API_KEY,
        "keywords": "景点",
        "city": location,
        "types": "110000",  # 风景名胜
        "offset": limit
    }
    
    async with httpx.AsyncClient(trust_env=False) as client:
        response = await client.get(url, params=params, timeout=30)
        data = response.json()
        
        if data['status'] == '1':
            return {
                "attractions": [
                    {
                        "name": poi['name'],
                        "address": poi['address'],
                        "rating": float(poi.get('rating', 0)),
                        "category": poi.get('type', '未知'),
                        "opening_hours": "营业时间未知",
                        "ticket_price": "价格未知"
                    }
                    for poi in data['pois']
                ]
            }
        else:
            raise Exception(f"高德 POI API 错误: {data.get('info')}")
```

#### 5.2.5 `web_search`（Tavily Search API）

```python
from tavily import TavilyClient

async def web_search(query: str, max_results: int = 3):
    """网页搜索"""
    tavily_client = TavilyClient(api_key=TAVILY_API_KEY)
    
    response = tavily_client.search(
        query=query,
        max_results=max_results
    )
    
    return {
        "results": [
            {
                "title": result['title'],
                "url": result['url'],
                "snippet": result['content']
            }
            for result in response['results']
        ]
    }
```

---

### 5.3 WebSocket 通信协议

#### 5.3.1 前端 → 后端（发送 Query）

```json
{
    "type": "query",
    "payload": {
        "query": "帮我规划一下北京3日游"
    }
}
```

#### 5.3.2 后端 → 前端（实时推送）

**节点状态变更**：
```json
{
    "type": "node_status",
    "payload": {
        "node": "planner",
        "status": "running",
        "iteration": 2,               // Planner 专用：当前迭代次数
        "max_iterations": 4,          // Planner 专用：最大迭代次数
        "subtask_index": 3,           // Executor 专用：当前子任务索引
        "total_subtasks": 5,          // Executor 专用：总子任务数
        "timestamp": "2026-05-24T00:26:01.234Z"
    }
}
```

**边高亮（箭头激活）**：
```json
{
    "type": "edge_highlight",
    "payload": {
        "from": "planner",            // 起始节点
        "to": "executor",             // 目标节点
        "direction": "down",          // "down" (向下) 或 "up" (向上)
        "timestamp": "2026-05-24T00:26:02.345Z"
    }
}
```

**日志推送**：
```json
{
    "type": "log",
    "payload": {
        "timestamp": "2026-05-24T00:26:01.234Z",
        "node": "planner",
        "action": "分解子任务",
        "input": "帮我规划一下北京3日游",
        "output": ["查询北京天气", "推荐热门景点", "推荐特色餐厅"]
    }
}
```

**最终回答**：
```json
{
    "type": "final_answer",
    "payload": {
        "answer": "📝 为您规划的北京3日游：\n\n**天气概况**：...",
        "timestamp": "2026-05-24T00:26:15.789Z"
    }
}
```

**错误推送**：
```json
{
    "type": "error",
    "payload": {
        "message": "工具调用超时",
        "node": "executor",
        "timestamp": "2026-05-24T00:26:10.123Z"
    }
}
```

**完整流转消息序列示例**：
```json
// 1. Planner 开始运行
{"type": "node_status", "payload": {"node": "planner", "status": "running", "iteration": 1, "max_iterations": 4, ...}}

// 2. Planner 完成
{"type": "node_status", "payload": {"node": "planner", "status": "completed", "iteration": 1, ...}}

// 3. 高亮向下箭头（Planner → Executor）
{"type": "edge_highlight", "payload": {"from": "planner", "to": "executor", "direction": "down", ...}}

// 4. Executor 开始运行
{"type": "node_status", "payload": {"node": "executor", "status": "running", "subtask_index": 1, "total_subtasks": 3, ...}}

// 5. Executor 完成子任务
{"type": "node_status", "payload": {"node": "executor", "status": "completed", "subtask_index": 1, ...}}

// 6. 高亮向上箭头（Executor → Planner）
{"type": "edge_highlight", "payload": {"from": "executor", "to": "planner", "direction": "up", ...}}

// 7. Planner 再次运行（第2轮）
{"type": "node_status", "payload": {"node": "planner", "status": "running", "iteration": 2, ...}}
```

---

### 5.4 前端状态管理（Vue 3 + Pinia）

```typescript
// store/agent.ts
import { defineStore } from 'pinia'

interface LogEntry {
    timestamp: string
    node: string
    action: string
    input: any
    output: any
}

interface NodeStatus {
    status: 'idle' | 'running' | 'completed' | 'error'
    iteration?: number          // Planner 专用
    maxIterations?: number      // Planner 专用
    subtaskIndex?: number       // Executor 专用
    totalSubtasks?: number      // Executor 专用
}

interface EdgeStatus {
    active: boolean
    direction: 'down' | 'up' | null
}

export const useAgentStore = defineStore('agent', {
    state: () => ({
        nodes: {
            planner: {
                status: 'idle',
                iteration: 0,
                maxIterations: 4
            } as NodeStatus,
            executor: {
                status: 'idle',
                subtaskIndex: 0,
                totalSubtasks: 0
            } as NodeStatus
        },
        edges: {
            plannerToExecutor: {
                active: false,
                direction: null
            } as EdgeStatus
        },
        logs: [] as LogEntry[],
        finalAnswer: '',
        isProcessing: false,
        error: null as string | null
    }),
    
    actions: {
        onNodeStatus(payload: any) {
            const node = this.nodes[payload.node]
            if (node) {
                node.status = payload.status
                if (payload.iteration !== undefined) {
                    node.iteration = payload.iteration
                    node.maxIterations = payload.max_iterations
                }
                if (payload.subtask_index !== undefined) {
                    node.subtaskIndex = payload.subtask_index
                    node.totalSubtasks = payload.total_subtasks
                }
            }
        },
        
        onEdgeHighlight(payload: any) {
            const edge = this.edges.plannerToExecutor
            edge.active = true
            edge.direction = payload.direction
            
            // 3秒后自动取消高亮
            setTimeout(() => {
                edge.active = false
                edge.direction = null
            }, 3000)
        },
        
        onLog(payload: LogEntry) {
            this.logs.push(payload)
            if (this.logs.length > 1000) {
                this.logs.shift()
            }
        },
        
        onFinalAnswer(payload: any) {
            this.finalAnswer = payload.answer
            this.isProcessing = false
        },
        
        onError(payload: any) {
            this.error = payload.message
            this.isProcessing = false
        },
        
        reset() {
            this.nodes.planner = { status: 'idle', iteration: 0, maxIterations: 4 }
            this.nodes.executor = { status: 'idle', subtaskIndex: 0, totalSubtasks: 0 }
            this.edges.plannerToExecutor = { active: false, direction: null }
            this.logs = []
            this.finalAnswer = ''
            this.error = null
        }
    }
})
```

#### Vue 组件使用示例

```vue
<template>
  <div class="flow-diagram">
    <!-- START -->
    <div class="node start">START</div>
    
    <!-- Arrow: START → Planner -->
    <div class="arrow arrow-down"></div>
    
    <!-- Planner -->
    <div 
      class="node" 
      :class="nodeClass('planner')"
    >
      <div class="node-title">Planner (COT)</div>
      <div class="node-progress">
        迭代 {{ nodes.planner.iteration }}/{{ nodes.planner.maxIterations }}
      </div>
    </div>
    
    <!-- Double Arrow: Planner ↔ Executor -->
    <div class="arrow-group">
      <div 
        class="arrow arrow-down" 
        :class="{ active: edges.plannerToExecutor.active && edges.plannerToExecutor.direction === 'down' }"
      ></div>
      <div 
        class="arrow arrow-up" 
        :class="{ active: edges.plannerToExecutor.active && edges.plannerToExecutor.direction === 'up' }"
      ></div>
    </div>
    
    <!-- Executor -->
    <div 
      class="node" 
      :class="nodeClass('executor')"
    >
      <div class="node-title">Executor (ReAct)</div>
      <div class="node-progress">
        子任务 {{ nodes.executor.subtaskIndex }}/{{ nodes.executor.totalSubtasks }}
      </div>
    </div>
    
    <!-- Arrow: Executor → END -->
    <div class="arrow arrow-down"></div>
    
    <!-- END -->
    <div class="node end">END</div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useAgentStore } from '@/store/agent'

const store = useAgentStore()
const nodes = computed(() => store.nodes)
const edges = computed(() => store.edges)

const nodeClass = (node: 'planner' | 'executor') => {
  const status = nodes.value[node].status
  return {
    'node-running': status === 'running',
    'node-completed': status === 'completed',
    'node-error': status === 'error'
  }
}
</script>

<style scoped>
/* 箭头默认状态 */
.arrow-down, .arrow-up {
    stroke: #D1D5DB;
    stroke-width: 2px;
    transition: all 0.3s ease;
}

/* 向下箭头激活（Planner → Executor） */
.arrow-down.active {
    stroke: #3B82F6;
    stroke-width: 3px;
    animation: flow-down 1s ease-in-out infinite;
}

/* 向上箭头激活（Executor → Planner） */
.arrow-up.active {
    stroke: #10B981;
    stroke-width: 3px;
    animation: flow-up 1s ease-in-out infinite;
}

@keyframes flow-down {
    0%, 100% { stroke-dashoffset: 0; }
    50% { stroke-dashoffset: -10; }
}

@keyframes flow-up {
    0%, 100% { stroke-dashoffset: 0; }
    50% { stroke-dashoffset: 10; }
}
</style>
```

---

## 6. 数据契约确认清单

### 6.1 工具输入输出契约

#### ✅ 6.1.1 `temperature_search`（天气查询）

**输入**：
- `location` (string)：城市名称
- `days` (int)：查询天数，范围 1-7

**输出**：
```json
{
    "location": "北京",
    "forecast": [
        {
            "date": "2026-05-24",
            "weather": "晴",
            "temperature_high": 28,
            "temperature_low": 20,
            "wind": "东南风 3级"
        }
    ]
}
```

**外部 API**：高德天气 API

---

#### ✅ 6.1.2 `cloth_advice`（穿衣建议）

**输入**：
- `temperature_range` (object)：`{"low": 20, "high": 28}`
- `weather` (string)：天气状况

**输出**：
```json
{
    "advice": "当前温度 20-28°C，建议穿短袖衬衫+薄外套...",
    "clothes": ["短袖衬衫", "薄外套", "长裤", "运动鞋"]
}
```

**实现**：DeepSeek Chat API

---

#### ✅ 6.1.3 `search_restaurants`（餐厅搜索）

**输入**：
- `location` (string)：城市或区域
- `keywords` (string, optional)：关键词
- `limit` (int)：返回数量，默认 5

**输出**：
```json
{
    "restaurants": [
        {
            "name": "全聚德烤鸭店",
            "address": "北京市东城区前门大街30号",
            "rating": 4.5,
            "cuisine": "北京菜",
            "price_range": "100-200元/人"
        }
    ]
}
```

**外部 API**：高德 POI API（类型 `050000`）

---

#### ✅ 6.1.4 `search_attractions`（景点搜索）

**输入**：
- `location` (string)：城市
- `limit` (int)：返回数量，默认 5

**输出**：
```json
{
    "attractions": [
        {
            "name": "故宫博物院",
            "address": "北京市东城区景山前街4号",
            "rating": 4.8,
            "category": "历史遗迹",
            "opening_hours": "8:30-17:00",
            "ticket_price": "60元"
        }
    ]
}
```

**外部 API**：高德 POI API（类型 `110000`）

---

#### ✅ 6.1.5 `web_search`（网页搜索）

**输入**：
- `query` (string)：搜索关键词
- `max_results` (int)：返回数量，默认 3

**输出**：
```json
{
    "results": [
        {
            "title": "2026年北京旅游攻略",
            "url": "https://example.com/beijing-travel",
            "snippet": "北京是中国的首都，拥有丰富的历史文化遗产..."
        }
    ]
}
```

**外部 API**：Tavily Search API

---

### 6.2 LangGraph 状态定义

#### ✅ AgentState 字段

```python
class AgentState(TypedDict):
    query: str                          # 用户输入
    subtasks: List[str]                 # Planner 当前分解的子任务描述
    current_subtask_index: int          # 当前执行索引
    subtask_results: List[dict]         # 子任务执行结果（工具输出）
    planner_iterations: int             # Planner 运行次数（防止无限循环）
    executor_attempts: int              # Executor 当前子任务的尝试次数
    final_answer: str                   # 最终回答
    error: Optional[str]                # 错误信息
```

---

### 6.3 循环控制规则

#### ✅ 循环上限

- **Planner 最大迭代次数**：4 次
- **Executor 单任务最大尝试次数**：2 次
- **子任务总数上限**：10 个
- **工具调用超时**：30 秒
- **WebSocket 心跳间隔**：30 秒
- **日志保留上限**：1000 条

---

### 6.4 接口响应格式契约

#### ✅ 6.4.1 统一响应格式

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

#### ✅ 6.4.2 HTTP 状态码约定

- `200`：成功
- `400`：参数错误
- `401`：未认证
- `500`：服务器内部错误

#### ✅ 6.4.3 WebSocket 消息格式

已在 5.3 章节定义：
- `node_status`：节点状态变更（包含迭代次数、子任务进度）
- `edge_highlight`：边高亮（箭头方向激活）
- `log`：实时日志
- `final_answer`：最终回答
- `error`：错误推送

---

### 6.5 环境配置（API Key）

#### ✅ 所需 API Key

| 服务 | 环境变量名 | 用途 | 状态 |
|------|-----------|------|------|
| DeepSeek | `DEEPSEEK_API_KEY` | Planner + Executor + Cloth Advice | ✅ 已提供 |
| 高德开放平台 | `AMAP_API_KEY` | 天气 + 餐厅 + 景点 | ✅ 已提供 |
| Tavily Search | `TAVILY_API_KEY` | 网页搜索 | ✅ 已提供 |

#### ✅ `.env` 配置示例

```bash
# LLM
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1

# 高德开放平台
AMAP_API_KEY=your_amap_api_key_here

# Tavily Search
TAVILY_API_KEY=your_tavily_api_key_here

# 应用配置
BACKEND_HOST=0.0.0.0
BACKEND_PORT=8000
FRONTEND_URL=http://localhost:5173
```

---

## 7. 技术架构蓝图

### 7.1 整体架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端（Vue 3）                       │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 输入组件  │  │ 流转图    │  │ 日志组件  │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
│       │             │             │                      │
│       └─────────────┴─────────────┘                      │
│                     │                                    │
│              WebSocket 客户端                            │
└─────────────────────┬───────────────────────────────────┘
                      │ ws://
                      ↓
┌─────────────────────────────────────────────────────────┐
│                   后端（FastAPI）                        │
│  ┌──────────────────────────────────────────────────┐  │
│  │            WebSocket Server                       │  │
│  │  ┌────────────────────────────────────────────┐  │  │
│  │  │         LangGraph Workflow                 │  │  │
│  │  │  ┌─────────┐     ┌─────────┐              │  │  │
│  │  │  │ Planner │ ←→  │Executor │              │  │  │
│  │  │  │  (COT)  │     │ (ReAct) │              │  │  │
│  │  │  └────┬────┘     └────┬────┘              │  │  │
│  │  │       │               │                    │  │  │
│  │  │       └───────┬───────┘                    │  │  │
│  │  │               ↓                            │  │  │
│  │  │         Tool Executor                      │  │  │
│  │  └────────────────┬──────────────────────────┘  │  │
│  └───────────────────┼──────────────────────────────┘  │
│                      ↓                                  │
│  ┌──────────────────────────────────────────────────┐  │
│  │                 Tool 工具层                       │  │
│  │  ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐ │  │
│  │  │ 天气 │ │ 穿衣 │ │ 餐厅 │ │ 景点 │ │ 网搜 │ │  │
│  │  └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ └──┬───┘ │  │
│  └─────┼────────┼────────┼────────┼────────┼──────┘  │
└────────┼────────┼────────┼────────┼────────┼──────────┘
         ↓        ↓        ↓        ↓        ↓
    ┌────────┬────────┬────────┬────────┬────────┐
    │高德天气│DeepSeek│高德POI │高德POI │ Tavily │
    │  API   │  Chat  │  API   │  API   │  API   │
    └────────┴────────┴────────┴────────┴────────┘
```

### 7.2 技术分层

| 层次 | 技术栈 | 职责 |
|------|--------|------|
| **前端层** | Vue 3 + TypeScript + Tailwind CSS + Pinia | UI 渲染、状态管理、WebSocket 连接 |
| **通信层** | WebSocket（原生 API + FastAPI WebSocketEndpoint） | 前后端实时双向通信 |
| **应用层** | FastAPI + LangGraph | 请求路由、多智能体编排 |
| **业务层** | LangGraph StateGraph + Planner/Executor Nodes | 任务规划、工具调用 |
| **工具层** | httpx + 外部 API SDKs | 天气、POI、搜索、LLM 调用 |
| **外部服务层** | 高德 API + Tavily API + DeepSeek API | 数据源 |

### 7.3 部署方案

#### 7.3.1 开发环境

```
前端：Vite Dev Server（localhost:5173）
后端：Uvicorn（localhost:8000）
```

#### 7.3.2 生产环境（推荐）

```
前端：Nginx 静态托管
后端：Uvicorn + Gunicorn（多进程）
反向代理：Nginx
部署方式：Docker Compose
```

#### 7.3.3 Docker Compose 配置示例

```yaml
version: '3.8'
services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    env_file:
      - .env
    restart: unless-stopped
  
  frontend:
    build: ./frontend
    ports:
      - "5173:80"
    depends_on:
      - backend
    restart: unless-stopped
```

---

## 8. 原型说明

### 8.1 原型文件路径

| 序号 | 界面名称 | 原型文件 | 格式 |
|------|---------|---------|------|
| P01 | 主页（对话页） | `docs/prototypes/pencil-prompt.md` | Pencil 提示词 + .pen 文件 |

### 8.2 原型与功能对应关系

| 原型界面 | 对应功能 | PRD 章节 |
|---------|---------|---------|
| P01 主页 - 顶部输入区 | F-01-01 Query 输入与提交 | 3.1.1 |
| P01 主页 - 左侧流转图 | F-01-02 Agent 流转图实时更新 | 3.1.1 |
| P01 主页 - 右侧日志 | F-01-03 实时日志流展示 | 3.1.1 |
| P01 主页 - 右侧回答 | F-01-04 最终回答展示 | 3.1.1 |

### 8.3 原型设计规范

- **配色**：遵循 6.1 章节配色方案
- **字体**：Inter（UI）+ JetBrains Mono（日志）
- **圆角**：8-12px
- **间距**：24px（外边距）、20px（卡片内边距）
- **尺寸**：1440 × 900（桌面端）

---

## 9. 核心流程图

### 9.1 用户交互流程

```mermaid
sequenceDiagram
    participant U as 用户
    participant F as 前端
    participant WS as WebSocket Server
    participant P as Planner
    participant E as Executor
    participant T as Tools

    U->>F: 输入 Query "帮我规划北京3日游"
    F->>WS: {type: "query", payload: {query: "..."}}
    
    WS->>P: 启动 LangGraph Workflow
    P->>P: COT 推理，分解子任务
    P-->>WS: {type: "node_status", node: "planner", status: "running"}
    WS-->>F: 推送状态更新
    F-->>U: 流转图显示 Planner 运行中
    
    P->>E: 分配子任务1：查询天气
    P-->>WS: {type: "edge_highlight", direction: "down"}
    WS-->>F: 推送箭头高亮
    F-->>U: 向下箭头变蓝色
    
    E->>E: ReAct 循环，选择工具
    E-->>WS: {type: "node_status", node: "executor", status: "running"}
    E->>T: 调用 temperature_search
    T-->>E: 返回天气数据
    E-->>WS: {type: "log", payload: {...}}
    WS-->>F: 推送日志
    F-->>U: 日志区域追加内容
    
    E->>P: 返回结果
    E-->>WS: {type: "edge_highlight", direction: "up"}
    WS-->>F: 推送箭头高亮
    F-->>U: 向上箭头变绿色
    
    P->>P: 评估结果，决定下一步
    
    alt 还有子任务
        P->>E: 分配下一个子任务
        Note over P,E: 循环执行，最多 4 次 Planner 迭代
    else 任务完成
        P->>P: 汇总结果，生成最终回答
        P-->>WS: {type: "final_answer", payload: {answer: "..."}}
        WS-->>F: 推送最终回答
        F-->>U: 回答卡片展开显示内容
    end
```

### 9.2 错误处理流程

```mermaid
flowchart TD
    Start[用户提交 Query] --> ValidateInput{输入验证}
    ValidateInput -->|合法| SendToBackend[发送至后端]
    ValidateInput -->|非法| ShowInputError[显示输入错误提示]
    
    SendToBackend --> WebSocketConnect{WebSocket 连接}
    WebSocketConnect -->|成功| ExecuteWorkflow[执行 LangGraph Workflow]
    WebSocketConnect -->|失败| Reconnect{重连次数 < 3}
    
    Reconnect -->|是| SendToBackend
    Reconnect -->|否| ShowConnectionError[显示连接错误，提示刷新]
    
    ExecuteWorkflow --> ToolCall{工具调用}
    ToolCall -->|成功| ReturnResult[返回结果]
    ToolCall -->|超时| CheckRetry{尝试次数 < 2}
    ToolCall -->|失败| CheckRetry
    
    CheckRetry -->|是| ToolCall
    CheckRetry -->|否| LogError[记录错误日志]
    
    LogError --> PushErrorStatus[推送错误状态]
    PushErrorStatus --> ShowErrorUI[前端显示错误节点]
    ShowErrorUI --> End[流程结束]
    
    ReturnResult --> CheckIterations{Planner 迭代 < 4}
    CheckIterations -->|是| ContinueLoop[继续循环]
    CheckIterations -->|否| ForceFinish[强制结束，返回已有结果]
    
    ContinueLoop --> ExecuteWorkflow
    ForceFinish --> End
    ReturnResult --> End
```

---

## 10. 组件交互说明

### 10.1 前端组件结构

```
src/
├── App.vue                    # 根组件
├── components/
│   ├── QueryInput.vue         # 顶部输入框（F-01-01）
│   ├── FlowDiagram.vue        # 左侧流转图（F-01-02）
│   │   ├── NodeCard.vue       # 节点卡片（Planner/Executor）
│   │   └── ArrowIndicator.vue # 箭头指示器
│   ├── LogPanel.vue           # 右侧日志（F-01-03）
│   │   └── LogEntry.vue       # 单条日志
│   └── AnswerCard.vue         # 回答卡片（F-01-04）
├── store/
│   └── agent.ts               # Pinia Store（状态管理）
├── services/
│   └── websocket.ts           # WebSocket 客户端封装
└── types/
    └── agent.ts               # TypeScript 类型定义
```

### 10.2 后端模块结构

```
backend/
├── main.py                    # FastAPI 应用入口
├── api/
│   └── websocket.py           # WebSocket 路由
├── core/
│   ├── langgraph.py           # LangGraph Workflow 定义
│   ├── planner.py             # Planner 节点实现
│   └── executor.py            # Executor 节点实现
├── tools/
│   ├── temperature_search.py # 天气查询工具
│   ├── cloth_advice.py        # 穿衣建议工具
│   ├── search_restaurants.py # 餐厅搜索工具
│   ├── search_attractions.py # 景点搜索工具
│   └── web_search.py          # 网页搜索工具
├── config.py                  # 配置管理
└── utils/
    └── logger.py              # 日志工具
```

### 10.3 调用关系

```
QueryInput.vue
    → WebSocket 发送 query
        → backend/api/websocket.py 接收
            → core/langgraph.py 启动 Workflow
                → core/planner.py 分解任务
                    → core/executor.py 执行子任务
                        → tools/*.py 调用外部 API
                            → 返回结果给 Executor
                        → Executor 推送日志（WebSocket）
                            → LogPanel.vue 接收并渲染
                    → Planner 推送节点状态（WebSocket）
                        → FlowDiagram.vue 接收并更新
                → Workflow 完成，推送最终回答（WebSocket）
                    → AnswerCard.vue 接收并渲染
```

### 10.4 影响模块

| 模块 | 影响类型 | 说明 |
|------|---------|------|
| 前端全部组件 | 新增 | 从零开始创建 |
| 后端全部模块 | 新增 | 从零开始创建 |

**无已有模块受影响**（新项目）。

---

## 11. 技术选型与风险

### 11.1 技术选型

| 模块 | 技术选型 | 理由 |
|------|---------|------|
| **前端框架** | Vue 3 + TypeScript | 轻量、响应式强、TypeScript 类型安全 |
| **状态管理** | Pinia | Vue 3 官方推荐，API 简洁 |
| **样式** | Tailwind CSS | 快速开发，原子化 CSS |
| **后端框架** | FastAPI | 高性能、自动文档、WebSocket 原生支持 |
| **多智能体框架** | LangGraph | 专为 Agent 设计，状态机清晰 |
| **LLM** | DeepSeek Chat | 性价比高，API 兼容 OpenAI |
| **WebSocket** | 原生 WebSocket API | 无需额外库，性能最优 |

### 11.2 关键依赖库

#### 前端

| 库 | 版本 | 用途 |
|---|------|------|
| `vue` | ^3.4.0 | 前端框架 |
| `pinia` | ^2.1.0 | 状态管理 |
| `tailwindcss` | ^3.4.0 | 样式 |
| `typescript` | ^5.3.0 | 类型系统 |
| `vite` | ^5.0.0 | 构建工具 |

#### 后端

| 库 | 版本 | 用途 |
|---|------|------|
| `fastapi` | ^0.110.0 | Web 框架 |
| `uvicorn` | ^0.27.0 | ASGI 服务器 |
| `langgraph` | ^0.1.0 | 多智能体编排 |
| `httpx` | ^0.26.0 | HTTP 客户端（`trust_env=False`） |
| `openai` | ^1.10.0 | DeepSeek API 调用（OpenAI 兼容） |
| `tavily-python` | ^0.3.0 | Tavily 搜索 API |
| `pydantic` | ^2.6.0 | 数据验证 |
| `python-dotenv` | ^1.0.0 | 环境变量管理 |

### 11.3 风险与缓解

| 风险 | 等级 | 影响 | 缓解措施 |
|------|------|------|---------|
| **LangGraph 版本不稳定** | 中 | 可能遇到 Breaking Changes | 固定版本号，等 0.2+ 稳定版 |
| **外部 API 限流** | 高 | 天气/POI/搜索 API 调用频率限制 | 实现请求限流、缓存机制 |
| **DeepSeek API 不稳定** | 中 | Planner/Executor 失败 | 实现重试机制（最多 3 次），考虑备用 LLM（如 OpenAI） |
| **WebSocket 断线** | 中 | 用户体验中断 | 实现自动重连（最多 3 次），心跳检测 |
| **Planner/Executor 无限循环** | 低 | 资源耗尽 | 设置硬限制（Planner 4 次、Executor 2 次、子任务 10 个） |
| **高德 API Key 失效** | 中 | 天气/POI 工具不可用 | 提供 Mock 数据降级方案，提示用户更新 Key |
| **前端 WebSocket 连接失败** | 低 | 无法使用 | 显示友好错误提示，引导刷新页面 |

### 11.4 性能优化

| 优化点 | 方案 |
|--------|------|
| **LLM 调用延迟** | 流式输出（Streaming），前端实时展示 |
| **工具调用并发** | Executor 使用 `asyncio.gather` 并发调用多个工具 |
| **前端渲染性能** | 日志虚拟滚动（超过 1000 条时） |
| **WebSocket 消息压缩** | 启用 `permessage-deflate` 扩展 |

---

## 12. 技术栈总结

| 模块 | 技术选型 |
|------|---------|
| 前端框架 | Vue 3 + TypeScript |
| 状态管理 | Pinia |
| 样式 | Tailwind CSS |
| WebSocket 客户端 | 原生 WebSocket API |
| 后端框架 | FastAPI |
| 异步框架 | asyncio + httpx（`trust_env=False`） |
| 多智能体框架 | LangGraph |
| LLM | DeepSeek Chat |
| 天气 API | 高德天气 API |
| POI 搜索 | 高德 POI API |
| 网页搜索 | Tavily Search API |
| 包管理 | 前端 pnpm / 后端 pip |

---

## 13. PRD 完成状态

✅ **PRD 已定稿**，包含：

### 产品定义
- [x] 背景与调研结论（方案 A：开发者友好型）
- [x] 页面清单与跳转逻辑（1 个主页）
- [x] 功能定义与边界（6 个核心功能）
- [x] Mission、Persona、版本规划（MVP + V2+）

### 技术设计
- [x] 关键实现思路（LangGraph 选项 B：Planner 多次介入）
- [x] 工具实现（5 个真实 API）
- [x] WebSocket 通信协议（5 种消息类型）
- [x] 数据契约确认（工具 I/O + 状态定义 + 循环控制）
- [x] 技术架构蓝图（整体架构 + 分层 + 部署方案）
- [x] 核心流程图（用户交互流程 + 错误处理流程）
- [x] 组件交互说明（前后端模块结构 + 调用关系）
- [x] 技术选型与风险（关键库 + 风险缓解 + 性能优化）

### 原型与契约
- [x] 原型说明（文件路径 + 功能对应关系）
- [x] API Key 配置（DeepSeek + 高德 + Tavily）
- [x] 技术栈总结（10 个关键技术）

### 下一步
- [x] 阶段 A：PRD 初稿 ✅
- [x] 阶段 B1：UI 设计说明书 ✅
- [x] 阶段 B2：原型设计 ✅
- [ ] 阶段 C：API 契约（api-contracts.md）+ 开发计划（Plan.md）

---

**文档版本**：V2.0（定稿版）  
**最后更新**：2026-05-24 01:05  
**状态**：PRD 已定稿，待输出 API 契约和开发计划
