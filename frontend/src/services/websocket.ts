/**
 * WebSocket 服务
 * 负责建立 WebSocket 连接和消息处理
 */

import type { QueryMessage, NextStepMessage, ServerMessage } from '../types/websocket'

export type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'reconnecting' | 'failed'

/**
 * WebSocket 连接管理器
 */
export class WebSocketService {
  private ws: WebSocket | null = null
  private useMock: boolean
  private wsUrl: string
  public reconnectAttempts = 0
  private maxReconnectAttempts = 3
  private reconnectInterval = 3000 // 3 秒
  public readonly heartbeatInterval = 30000 // 30 秒
  private heartbeatTimer: number | null = null
  private onMessageCallback: ((message: ServerMessage) => void) | null = null
  private onErrorCallback: ((error: Event) => void) | null = null
  private onStatusChangeCallback: ((status: ConnectionStatus) => void) | null = null
  private shouldReconnect = true

  constructor() {
    this.useMock = import.meta.env.VITE_USE_MOCK === 'true'
    this.wsUrl = import.meta.env.VITE_WS_URL || '/ws'
  }

  /**
   * 建立 WebSocket 连接
   */
  connect(
    onMessage: (message: ServerMessage) => void,
    onError?: (error: Event) => void,
    onStatusChange?: (status: ConnectionStatus) => void
  ): void {
    if (this.useMock) {
      console.log('[WebSocket] Mock 模式已启用，不建立真实连接')
      if (onStatusChange) {
        onStatusChange('connected') // Mock 模式视为已连接
      }
      return
    }

    // 保存回调
    this.onMessageCallback = onMessage
    this.onErrorCallback = onError ?? null
    this.onStatusChangeCallback = onStatusChange ?? null

    // 更新状态为连接中
    this.updateStatus(this.reconnectAttempts > 0 ? 'reconnecting' : 'connecting')

    // 构造完整 WebSocket URL
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = window.location.host
    const fullUrl = `${protocol}//${host}${this.wsUrl}`

    console.log(`[WebSocket] ${this.reconnectAttempts > 0 ? '重新' : ''}连接到:`, fullUrl)

    try {
      this.ws = new WebSocket(fullUrl)

      this.ws.onopen = () => {
        console.log('[WebSocket] 连接已建立')
        this.reconnectAttempts = 0
        this.updateStatus('connected')
        this.startHeartbeat()
      }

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
          if (this.onMessageCallback) {
            this.onMessageCallback(message)
          }
        } catch (error) {
          console.error('[WebSocket] 消息解析失败:', error)
        }
      }

      this.ws.onerror = (error) => {
        console.error('[WebSocket] 连接错误:', error)
        if (this.onErrorCallback) {
          this.onErrorCallback(error)
        }
      }

      this.ws.onclose = () => {
        console.log('[WebSocket] 连接已关闭')
        this.stopHeartbeat()
        this.updateStatus('disconnected')
        this.attemptReconnect()
      }
    } catch (error) {
      console.error('[WebSocket] 创建连接失败:', error)
      this.updateStatus('disconnected')
      this.attemptReconnect()
    }
  }

  /**
   * 更新连接状态
   */
  private updateStatus(status: ConnectionStatus): void {
    if (this.onStatusChangeCallback) {
      this.onStatusChangeCallback(status)
    }
  }

  /**
   * 启动心跳（注意：现在由后端主动发送 ping，前端只需回复 pong）
   * 前端不再主动发送 ping
   */
  private startHeartbeat(): void {
    this.stopHeartbeat()
    // 心跳机制已改为后端主动发送 ping，前端在 onmessage 中响应 pong
    // 此方法保留以兼容未来可能的双向心跳需求
  }

  /**
   * 停止心跳
   */
  private stopHeartbeat(): void {
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }

  /**
   * 尝试重连
   */
  private attemptReconnect(): void {
    if (!this.shouldReconnect) {
      return
    }

    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`[WebSocket] 尝试重连 (${this.reconnectAttempts}/${this.maxReconnectAttempts})...`)
      this.updateStatus('reconnecting')

      setTimeout(() => {
        if (this.onMessageCallback) {
          this.connect(
            this.onMessageCallback,
            this.onErrorCallback ?? undefined,
            this.onStatusChangeCallback ?? undefined
          )
        }
      }, this.reconnectInterval)
    } else {
      console.error('[WebSocket] 重连失败，已达到最大重试次数')
      this.updateStatus('failed')
      if (this.onErrorCallback) {
        this.onErrorCallback(new Event('max_reconnect_attempts_reached'))
      }
    }
  }

  /**
   * 发送消息（通用）
   */
  send(message: QueryMessage | NextStepMessage): void {
    if (this.useMock) {
      console.log('[WebSocket] Mock 模式，不发送消息:', message)
      return
    }

    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(message))
    } else {
      console.error('[WebSocket] 连接未建立或已关闭')
    }
  }

  /**
   * 发送"下一步"消息（手动控制）
   */
  sendNextStep(): void {
    const message: NextStepMessage = {
      type: 'next_step',
      payload: {},
    }
    this.send(message)
  }

  /**
   * 关闭连接
   */
  close(): void {
    this.shouldReconnect = false
    this.stopHeartbeat()
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.updateStatus('disconnected')
  }

  /**
   * 获取连接状态
   */
  get isConnected(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }

  /**
   * 获取是否为 Mock 模式
   */
  get isMockMode(): boolean {
    return this.useMock
  }
}

/**
 * 单例 WebSocket 服务实例
 */
export const wsService = new WebSocketService()
