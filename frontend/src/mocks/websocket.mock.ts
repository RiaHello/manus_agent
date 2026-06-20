/**
 * WebSocket Mock 数据
 * 用于前端开发阶段模拟后端推送
 * 严格遵守 docs/api-contracts.md 定义的消息格式
 */

import type { ServerMessage } from '../types/websocket'

/**
 * Mock 消息序列
 * 按照 api-contracts.md 示例顺序模拟一次完整的旅行规划流程
 */
export const mockMessages: ServerMessage[] = [
  // 1. Planner 开始运行
  {
    type: 'node_status',
    payload: {
      node: 'planner',
      status: 'running',
      iteration: 1,
      max_iterations: 4,
      subtask_index: null,
      total_subtasks: null,
      timestamp: new Date().toISOString(),
    },
  },

  // 2. Planner 分解子任务日志
  {
    type: 'log',
    payload: {
      timestamp: new Date().toISOString(),
      node: 'planner',
      action: '分解子任务',
      input: '帮我规划一下北京3日游',
      output: ['查询北京天气', '推荐热门景点', '推荐特色餐厅'],
    },
  },

  // 3. 向下箭头高亮（Planner → Executor）
  {
    type: 'edge_highlight',
    payload: {
      from: 'planner',
      to: 'executor',
      direction: 'down',
      timestamp: new Date().toISOString(),
    },
  },

  // 4. Executor 开始执行第一个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'running',
      iteration: null,
      max_iterations: null,
      subtask_index: 1,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 5. Executor 调用天气工具
  {
    type: 'log',
    payload: {
      timestamp: new Date().toISOString(),
      node: 'executor',
      action: 'Tool: temperature_search',
      input: { location: '北京', days: 3 },
      output: { weather: '晴', temperature: '20-28°C' },
    },
  },

  // 6. Executor 完成第一个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'completed',
      iteration: null,
      max_iterations: null,
      subtask_index: 1,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 7. 向上箭头高亮（Executor → Planner）
  {
    type: 'edge_highlight',
    payload: {
      from: 'executor',
      to: 'planner',
      direction: 'up',
      timestamp: new Date().toISOString(),
    },
  },

  // 8. 向下箭头高亮（Planner → Executor，第二轮）
  {
    type: 'edge_highlight',
    payload: {
      from: 'planner',
      to: 'executor',
      direction: 'down',
      timestamp: new Date().toISOString(),
    },
  },

  // 9. Executor 开始执行第二个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'running',
      iteration: null,
      max_iterations: null,
      subtask_index: 2,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 10. Executor 调用景点搜索工具
  {
    type: 'log',
    payload: {
      timestamp: new Date().toISOString(),
      node: 'executor',
      action: 'Tool: search_attractions',
      input: { location: '北京', limit: 5 },
      output: ['故宫博物院', '八达岭长城', '颐和园', '天坛公园', '鸟巢水立方'],
    },
  },

  // 11. Executor 完成第二个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'completed',
      iteration: null,
      max_iterations: null,
      subtask_index: 2,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 12. 向上箭头高亮（Executor → Planner）
  {
    type: 'edge_highlight',
    payload: {
      from: 'executor',
      to: 'planner',
      direction: 'up',
      timestamp: new Date().toISOString(),
    },
  },

  // 13. 向下箭头高亮（Planner → Executor，第三轮）
  {
    type: 'edge_highlight',
    payload: {
      from: 'planner',
      to: 'executor',
      direction: 'down',
      timestamp: new Date().toISOString(),
    },
  },

  // 14. Executor 开始执行第三个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'running',
      iteration: null,
      max_iterations: null,
      subtask_index: 3,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 15. Executor 调用餐厅搜索工具
  {
    type: 'log',
    payload: {
      timestamp: new Date().toISOString(),
      node: 'executor',
      action: 'Tool: search_restaurants',
      input: { location: '北京', keywords: '特色' },
      output: ['全聚德烤鸭', '便宜坊', '大董烤鸭'],
    },
  },

  // 16. Executor 完成第三个子任务
  {
    type: 'node_status',
    payload: {
      node: 'executor',
      status: 'completed',
      iteration: null,
      max_iterations: null,
      subtask_index: 3,
      total_subtasks: 3,
      timestamp: new Date().toISOString(),
    },
  },

  // 17. 向上箭头高亮（Executor → Planner）
  {
    type: 'edge_highlight',
    payload: {
      from: 'executor',
      to: 'planner',
      direction: 'up',
      timestamp: new Date().toISOString(),
    },
  },

  // 18. Planner 完成
  {
    type: 'node_status',
    payload: {
      node: 'planner',
      status: 'completed',
      iteration: 1,
      max_iterations: 4,
      subtask_index: null,
      total_subtasks: null,
      timestamp: new Date().toISOString(),
    },
  },

  // 19. 最终回答
  {
    type: 'final_answer',
    payload: {
      answer: `📝 为您规划的北京3日游：

**天气概况**：未来3天晴，20-28°C，适合出行

**穿衣建议**：短袖衬衫 + 薄外套，早晚温差较大注意保暖

**第一天：历史文化之旅**
- 上午：故宫博物院（9:00-12:00）
- 午餐：全聚德烤鸭（天安门店）
- 下午：天坛公园（14:00-17:00）

**第二天：长城一日游**
- 上午：八达岭长城（8:00-12:00）
- 午餐：长城脚下农家菜
- 下午：颐和园（14:00-17:30）

**第三天：现代北京**
- 上午：鸟巢、水立方（9:00-11:00）
- 午餐：三里屯美食街
- 下午：798艺术区（14:00-17:00）

**餐厅推荐**：全聚德、便宜坊、大董烤鸭`,
      timestamp: new Date().toISOString(),
    },
  },
]

/**
 * 模拟 WebSocket 推送
 * 使用 CustomEvent 在 window 上派发消息事件
 * 
 * @param intervalMs 每条消息的间隔时间（毫秒）
 * @returns 清理函数，调用可停止推送
 */
export function mockWebSocketMessages(intervalMs: number = 2000): () => void {
  let index = 0
  let currentMessageIndex = 0

  const interval = setInterval(() => {
    if (index >= mockMessages.length) {
      clearInterval(interval)
      return
    }

    const message = mockMessages[index]
    
    // 更新时间戳为当前时间
    const updatedMessage = {
      ...message,
      payload: {
        ...message.payload,
        timestamp: new Date().toISOString(),
      },
    }

    // 派发自定义事件
    window.dispatchEvent(
      new CustomEvent('ws-mock-message', {
        detail: updatedMessage,
      })
    )

    index++
    currentMessageIndex++
  }, intervalMs)

  // 返回清理函数
  return () => {
    clearInterval(interval)
  }
}

/**
 * 模拟 WebSocket 错误消息推送
 * 用于演示错误场景的 alert 处理
 * 
 * @param errorIndex 要派发的错误消息索引（默认 0：工具超时错误）
 */
export function mockErrorWebSocketMessage(errorIndex: number = 0): void {
  if (errorIndex < 0 || errorIndex >= mockErrorMessages.length) {
    console.warn('[Mock] 错误消息索引超出范围，使用默认值 0')
    errorIndex = 0
  }

  const errorMessage = mockErrorMessages[errorIndex]
  
  // 更新时间戳为当前时间
  const updatedMessage = {
    ...errorMessage,
    payload: {
      ...errorMessage.payload,
      timestamp: new Date().toISOString(),
    },
  }

  // 延迟 1 秒后派发，模拟处理延迟
  setTimeout(() => {
    window.dispatchEvent(
      new CustomEvent('ws-mock-message', {
        detail: updatedMessage,
      })
    )
  }, 1000)
}

/**
 * Mock 错误消息示例
 */
export const mockErrorMessages: ServerMessage[] = [
  // 工具超时错误
  {
    type: 'error',
    payload: {
      message: '工具调用超时：temperature_search',
      node: 'executor',
      error_code: 'TOOL_TIMEOUT',
      timestamp: new Date().toISOString(),
    },
  },

  // LLM 错误
  {
    type: 'error',
    payload: {
      message: 'DeepSeek API 错误：rate limit exceeded',
      node: 'planner',
      error_code: 'LLM_ERROR',
      timestamp: new Date().toISOString(),
    },
  },

  // 超过最大迭代次数
  {
    type: 'error',
    payload: {
      message: 'Planner 迭代超过 4 次，强制结束',
      node: 'planner',
      error_code: 'MAX_ITERATIONS',
      timestamp: new Date().toISOString(),
    },
  },

  // 输入验证失败
  {
    type: 'error',
    payload: {
      message: 'Query 不能为空',
      node: null,
      error_code: 'INVALID_INPUT',
      timestamp: new Date().toISOString(),
    },
  },
]
