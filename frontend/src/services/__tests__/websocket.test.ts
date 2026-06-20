/**
 * WebSocket 服务测试
 * 测试心跳、重连逻辑
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest'
import { WebSocketService } from '../websocket'

// Mock WebSocket
class MockWebSocket {
  static OPEN = 1
  static CLOSED = 3

  url: string
  readyState = MockWebSocket.OPEN
  onopen: ((event: Event) => void) | null = null
  onmessage: ((event: MessageEvent) => void) | null = null
  onerror: ((event: Event) => void) | null = null
  onclose: ((event: CloseEvent) => void) | null = null

  constructor(url: string) {
    this.url = url
    // 模拟异步连接建立
    setTimeout(() => {
      if (this.onopen) {
        this.onopen(new Event('open'))
      }
    }, 10)
  }

  send(_data: string) {
    // Mock send
  }

  close() {
    this.readyState = MockWebSocket.CLOSED
    if (this.onclose) {
      this.onclose(new CloseEvent('close'))
    }
  }
}

describe('WebSocketService', () => {
  let service: WebSocketService
  let originalWebSocket: any

  beforeEach(() => {
    // 保存原始 WebSocket
    originalWebSocket = global.WebSocket as any
    // 替换为 Mock
    global.WebSocket = MockWebSocket as any

    // Mock import.meta.env
    ;(import.meta as any).env = {
      VITE_USE_MOCK: 'false',
      VITE_WS_URL: '/ws',
    }

    service = new WebSocketService()
  })

  afterEach(() => {
    service.close()
    global.WebSocket = originalWebSocket
  })

  it('应该建立连接并触发 connecting 状态', async () => {
    const onMessage = vi.fn()
    const onStatusChange = vi.fn((s) => {
      expect(s).toBeTruthy()
    })

    service.connect(onMessage, undefined, onStatusChange)

    // 初始状态应为 connecting
    expect(onStatusChange).toHaveBeenCalledWith('connecting')
  })

  it('应该在连接成功后触发 connected 状态', async () => {
    const statuses: string[] = []
    const onMessage = vi.fn()
    const onStatusChange = vi.fn((s) => {
      statuses.push(s)
    })

    service.connect(onMessage, undefined, onStatusChange)

    // 等待连接建立
    await new Promise((resolve) => setTimeout(resolve, 20))

    // 应该依次触发 connecting → connected
    expect(statuses).toContain('connecting')
    expect(statuses).toContain('connected')
  })

  it('重连间隔应为 3 秒', () => {
    // 验证重连间隔配置
    expect((service as any).reconnectInterval).toBe(3000)
  })

  it('最大重连次数应为 3', () => {
    // 验证最大重连次数配置
    expect((service as any).maxReconnectAttempts).toBe(3)
  })

  it('心跳间隔应为 30 秒', () => {
    // 验证心跳间隔配置
    expect((service as any).heartbeatInterval).toBe(30000)
  })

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
})
