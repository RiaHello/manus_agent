/**
 * WebSocket 消息类型定义
 * 严格遵守 docs/api-contracts.md 定义
 */

// ==================== 前端 → 后端消息 ====================

/**
 * 前端发送的 Query 消息
 */
export interface QueryMessage {
  type: 'query'
  payload: {
    query: string // 1-500 字符
    manual_control?: boolean // 是否启用手动控制（默认 false）
  }
}

/**
 * 前端发送的 Next Step 消息（手动控制）
 */
export interface NextStepMessage {
  type: 'next_step'
  payload: Record<string, never> // 空对象
}

// ==================== 后端 → 前端消息 ====================

/**
 * 节点名称枚举
 */
export type NodeName = 'planner' | 'executor'

/**
 * 节点状态枚举
 */
export type NodeStatus = 'idle' | 'running' | 'completed' | 'error'

/**
 * 箭头方向枚举
 */
export type EdgeDirection = 'down' | 'up'

/**
 * 错误码枚举
 */
export type ErrorCode =
  | 'TOOL_TIMEOUT'
  | 'TOOL_FAILED'
  | 'LLM_ERROR'
  | 'MAX_ITERATIONS'
  | 'INVALID_INPUT'
  | 'UNKNOWN'

/**
 * 节点状态变更消息
 */
export interface NodeStatusMessage {
  type: 'node_status'
  payload: {
    node: NodeName
    status: NodeStatus
    iteration: number | null // Planner 专用，当前迭代次数（1-4）
    max_iterations: number | null // Planner 专用，最大迭代次数（固定 4）
    subtask_index: number | null // Executor 专用，当前子任务索引（从 1 开始）
    total_subtasks: number | null // Executor 专用，总子任务数
    timestamp: string // ISO 8601 格式时间戳
  }
}

/**
 * 边高亮消息
 */
export interface EdgeHighlightMessage {
  type: 'edge_highlight'
  payload: {
    from: NodeName
    to: NodeName
    direction: EdgeDirection
    timestamp: string // ISO 8601 格式时间戳
  }
}

/**
 * 日志推送消息
 */
export interface LogMessage {
  type: 'log'
  payload: {
    timestamp: string // ISO 8601 格式时间戳
    node: string
    action: string // 动作描述
    input: string | object | Array<any> // 输入数据
    output: string | object | Array<any> // 输出数据
    state?: object // 可选的状态信息
  }
}

/**
 * 最终回答消息
 */
export interface FinalAnswerMessage {
  type: 'final_answer'
  payload: {
    answer: string // Markdown 格式字符串
    timestamp: string // ISO 8601 格式时间戳
  }
}

/**
 * 错误推送消息
 */
export interface ErrorMessage {
  type: 'error'
  payload: {
    message: string // 错误描述
    node: NodeName | null // 发生错误的节点，null 表示全局错误
    error_code: ErrorCode
    timestamp: string // ISO 8601 格式时间戳
  }
}

/**
 * 等待下一步消息（手动控制）
 */
export interface WaitingForNextMessage {
  type: 'waiting_for_next'
  payload: {
    node: 'planner' | 'executor' | 'synthesizer'
    message: string
    timestamp: string // ISO 8601 格式时间戳
  }
}

/**
 * 后端推送消息联合类型
 */
export type ServerMessage =
  | NodeStatusMessage
  | EdgeHighlightMessage
  | LogMessage
  | FinalAnswerMessage
  | ErrorMessage
  | WaitingForNextMessage

/**
 * 所有消息联合类型
 */
export type WebSocketMessage = QueryMessage | NextStepMessage | ServerMessage
