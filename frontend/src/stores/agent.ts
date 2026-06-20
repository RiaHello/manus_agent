/**
 * Agent 状态管理 Store
 * 管理 LangGraph Agent 的节点状态、日志和回答
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import type { NodeName, NodeStatus, ServerMessage } from '../types/websocket'
import type { ConnectionStatus } from '../services/websocket'

/**
 * 日志条目接口
 */
export interface LogEntry {
  id: string
  timestamp: string
  node: string
  action: string
  input: string | object | Array<any>
  output: string | object | Array<any>
  isError?: boolean // 是否为错误日志
}

/**
 * AgentState 时间线条目
 */
export interface AgentStateEntry {
  id: string
  timestamp: string
  node: string
  action: string
  changedFields: string[]
  state: object
}

/**
 * 节点状态信息
 */
export interface NodeStatusInfo {
  status: NodeStatus
  iteration?: number | null
  maxIterations?: number | null
  subtaskIndex?: number | null
  totalSubtasks?: number | null
}

export const useAgentStore = defineStore('agent', () => {
  // 连接状态
  const connectionStatus = ref<ConnectionStatus>('disconnected')

  // 节点状态
  const nodeStatuses = ref<Record<NodeName, NodeStatusInfo>>({
    planner: { status: 'idle' },
    executor: { status: 'idle' },
  })

  // 日志列表
  const logs = ref<LogEntry[]>([])

  // AgentState 变更时间线
  const agentStateHistory = ref<AgentStateEntry[]>([])

  // 最终回答
  const finalAnswer = ref<string>('')

  // 当前激活的箭头方向
  const activeEdgeDirection = ref<'down' | 'up' | null>(null)

  // Executor 当前选择的工具边
  const selectedTool = ref<string | null>(null)

  // 错误信息
  const errorMessage = ref<string>('')

  // 输入框加载状态
  const isLoading = ref(false)

  // 手动控制状态
  const isWaitingForNext = ref(false)
  const waitingNode = ref<'planner' | 'executor' | 'synthesizer' | null>(null)

  /**
   * 处理服务端消息
   */
  function handleServerMessage(message: ServerMessage) {
    switch (message.type) {
      case 'node_status':
        updateNodeStatus(message.payload.node, {
          status: message.payload.status,
          iteration: message.payload.iteration,
          maxIterations: message.payload.max_iterations,
          subtaskIndex: message.payload.subtask_index,
          totalSubtasks: message.payload.total_subtasks,
        })
        break

      case 'edge_highlight':
        highlightEdge(message.payload.direction)
        break

      case 'log':
        updateSelectedToolFromLog(message.payload.action, message.payload.output)
        if (message.payload.state) {
          addAgentStateSnapshot(
            message.payload.timestamp,
            message.payload.node,
            message.payload.action,
            message.payload.state
          )
        }
        addLog({
          id: `${Date.now()}-${Math.random()}`,
          timestamp: message.payload.timestamp,
          node: message.payload.node,
          action: message.payload.action,
          input: message.payload.input,
          output: message.payload.output,
          isError: false,
        })
        break

      case 'final_answer':
        setFinalAnswer(message.payload.answer)
        isLoading.value = false
        break

      case 'error':
        setError(message.payload.message)
        // 添加错误日志
        addLog({
          id: `${Date.now()}-${Math.random()}`,
          timestamp: message.payload.timestamp,
          node: message.payload.node || 'planner',
          action: '错误',
          input: '',
          output: message.payload.message,
          isError: true,
        })
        alert(`发生错误：${message.payload.message}，请刷新页面重试`)
        if (message.payload.node) {
          updateNodeStatus(message.payload.node, { status: 'error' })
        }
        isLoading.value = false
        isWaitingForNext.value = false
        break

      case 'waiting_for_next':
        // 手动控制：等待用户点击"下一步"
        isWaitingForNext.value = true
        waitingNode.value = message.payload.node
        // 添加提示日志
        addLog({
          id: `${Date.now()}-${Math.random()}`,
          timestamp: message.payload.timestamp,
          node: message.payload.node as NodeName,
          action: '等待',
          input: '',
          output: message.payload.message,
          isError: false,
        })
        break
    }
  }

  /**
   * 更新连接状态
   */
  function updateConnectionStatus(status: ConnectionStatus) {
    connectionStatus.value = status
  }

  /**
   * 更新节点状态
   */
  function updateNodeStatus(node: NodeName, info: NodeStatusInfo) {
    nodeStatuses.value[node] = info
  }

  /**
   * 高亮箭头
   */
  function highlightEdge(direction: 'down' | 'up') {
    activeEdgeDirection.value = direction
    // 3 秒后取消高亮
    setTimeout(() => {
      activeEdgeDirection.value = null
    }, 3000)
  }

  /**
   * 从 Executor 决策日志里提取当前选择的工具
   */
  function updateSelectedToolFromLog(action: string, output: string | object | Array<any>) {
    if (!action.includes('Executor 决策输出')) {
      return
    }
    if (!output || typeof output !== 'object' || Array.isArray(output)) {
      return
    }

    const outputRecord = output as Record<string, unknown>
    const tool = outputRecord.tool
    selectedTool.value = typeof tool === 'string' && tool ? tool : null
  }

  /**
   * 添加日志
   */
  function addLog(log: LogEntry) {
    logs.value.push(log)
  }

  /**
   * 添加 AgentState 快照记录；只在状态发生变化时记录
   */
  function addAgentStateSnapshot(timestamp: string, node: string, action: string, state: object) {
    const previousState = agentStateHistory.value.at(-1)?.state
    const changedFields = getChangedFields(previousState, state)

    if (previousState && changedFields.length === 0) {
      return
    }

    agentStateHistory.value.push({
      id: `${Date.now()}-${Math.random()}`,
      timestamp,
      node,
      action,
      changedFields,
      state,
    })
  }

  /**
   * 对比 AgentState 顶层字段，帮助学生理解本轮修改了什么
   */
  function getChangedFields(previousState: object | undefined, currentState: object): string[] {
    if (!previousState) {
      return Object.keys(currentState)
    }

    const allFields = new Set([...Object.keys(previousState), ...Object.keys(currentState)])
    return Array.from(allFields).filter((field) => {
      const previousValue = previousState[field as keyof typeof previousState]
      const currentValue = currentState[field as keyof typeof currentState]
      return JSON.stringify(previousValue) !== JSON.stringify(currentValue)
    })
  }

  /**
   * 设置最终回答
   */
  function setFinalAnswer(answer: string) {
    finalAnswer.value = answer
  }

  /**
   * 设置错误信息
   */
  function setError(message: string) {
    errorMessage.value = message
  }

  /**
   * 清除等待状态（点击"下一步"后）
   */
  function clearWaitingState() {
    isWaitingForNext.value = false
    waitingNode.value = null
  }

  /**
   * 重置状态
   */
  function reset() {
    nodeStatuses.value = {
      planner: { status: 'idle' },
      executor: { status: 'idle' },
    }
    logs.value = []
    agentStateHistory.value = []
    finalAnswer.value = ''
    activeEdgeDirection.value = null
    selectedTool.value = null
    errorMessage.value = ''
    isLoading.value = false
    isWaitingForNext.value = false
    waitingNode.value = null
  }

  return {
    // State
    connectionStatus,
    nodeStatuses,
    logs,
    agentStateHistory,
    finalAnswer,
    activeEdgeDirection,
    selectedTool,
    errorMessage,
    isLoading,
    isWaitingForNext,
    waitingNode,

    // Actions
    handleServerMessage,
    updateConnectionStatus,
    updateNodeStatus,
    highlightEdge,
    addLog,
    addAgentStateSnapshot,
    setFinalAnswer,
    setError,
    clearWaitingState,
    reset,
  }
})
