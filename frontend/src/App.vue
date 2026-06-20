<template>
  <div class="min-h-screen bg-background-page">
    <!-- 主内容区 -->
    <div class="flex flex-col h-screen">
      <!-- 顶部输入区 -->
      <div class="bg-white px-page py-6">
        <!-- 连接状态提示 -->
        <div
          v-if="agentStore.connectionStatus === 'reconnecting' || agentStore.connectionStatus === 'connecting'"
          class="mb-3 px-4 py-2 bg-yellow-50 border border-yellow-200 rounded text-sm text-yellow-800"
        >
          <span v-if="agentStore.connectionStatus === 'connecting'">正在连接...</span>
          <span v-else-if="agentStore.connectionStatus === 'reconnecting'">
            连接中断，正在重连 ({{ wsService.reconnectAttempts }}/3)...
          </span>
        </div>

        <!-- 输入框区域 -->
        <div class="flex items-center gap-4">
          <input
            v-model="queryInput"
            type="text"
            placeholder="输入旅行问题，例如：帮我规划一下北京3日游"
            class="flex-1 bg-background-alt border border-border rounded px-4 py-3 text-sm focus:outline-none focus:border-primary transition-colors"
            :disabled="agentStore.isLoading"
            @keyup.enter="handleSendQuery"
          />
          
          <!-- 手动控制开关 -->
          <label class="flex items-center gap-2 cursor-pointer">
            <input
              v-model="manualControl"
              type="checkbox"
              class="w-4 h-4 cursor-pointer"
              :disabled="agentStore.isLoading"
            />
            <span class="text-sm text-text-secondary">手动控制</span>
          </label>

          <button
            class="bg-primary text-white px-6 py-3 rounded font-semibold hover:bg-primary-dark transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            :disabled="agentStore.isLoading || !queryInput.trim()"
            @click="handleSendQuery"
          >
            {{ agentStore.isLoading ? '处理中...' : '发送' }}
          </button>
        </div>

        <!-- 手动控制：下一步按钮 -->
        <div
          v-if="agentStore.isWaitingForNext"
          class="mt-4 flex items-center justify-between px-4 py-3 bg-blue-50 border border-blue-200 rounded"
        >
          <span class="text-sm text-blue-800">
            正在等待：{{ agentStore.waitingNode }} 即将执行，点击「下一步」继续
          </span>
          <button
            class="bg-blue-600 text-white px-6 py-2 rounded font-semibold hover:bg-blue-700 transition-colors"
            @click="handleNextStep"
          >
            下一步
          </button>
        </div>
      </div>

      <!-- 主体内容区 -->
      <div class="flex-1 flex gap-4 p-page overflow-hidden">
        <!-- 左侧流转图 -->
        <div class="w-[360px] 2xl:w-[420px] bg-white rounded-lg">
          <FlowDiagram
            :node-statuses="agentStore.nodeStatuses"
            :active-edge-direction="agentStore.activeEdgeDirection"
            :selected-tool="agentStore.selectedTool"
          />
        </div>

        <!-- 右侧流转日志 -->
        <div class="flex-1 bg-white rounded-lg p-card overflow-hidden min-w-0">
          <LogPanel :logs="agentStore.logs" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { useAgentStore } from './stores/agent'
import { wsService } from './services/websocket'
import FlowDiagram from './components/FlowDiagram.vue'
import LogPanel from './components/LogPanel.vue'

const queryInput = ref('')
const manualControl = ref(false) // 手动控制开关
const isMockMode = import.meta.env.VITE_USE_MOCK === 'true'
const agentStore = useAgentStore()

let mockCleanup: (() => void) | null = null

// Dynamic import for Mock functions (only loaded in Mock mode)
let mockWebSocketMessages: ((delay: number) => () => void) | null = null
let mockErrorWebSocketMessage: ((errorIndex: number) => void) | null = null

// Load Mock functions dynamically if in Mock mode
if (isMockMode) {
  import('./mocks/websocket.mock').then((mockModule) => {
    mockWebSocketMessages = mockModule.mockWebSocketMessages
    mockErrorWebSocketMessage = mockModule.mockErrorWebSocketMessage
  })
}

/**
 * 初始化 WebSocket 连接
 */
onMounted(() => {
  if (isMockMode) {
    console.log('[App] Mock 模式已启用')
    // 监听 Mock 消息
    window.addEventListener('ws-mock-message', handleMockMessage)
  } else {
    // 连接真实 WebSocket
    wsService.connect(
      (message) => {
        agentStore.handleServerMessage(message)
      },
      (error) => {
        console.error('[App] WebSocket 错误:', error)
        // 重连失败时显示提示
        if (error.type === 'max_reconnect_attempts_reached' || agentStore.connectionStatus === 'failed') {
          alert('连接失败，请刷新页面重试')
        }
      },
      (status) => {
        console.log('[App] 连接状态变更:', status)
        agentStore.updateConnectionStatus(status)
      }
    )
  }
})

/**
 * 清理资源
 */
onUnmounted(() => {
  if (isMockMode) {
    window.removeEventListener('ws-mock-message', handleMockMessage)
    if (mockCleanup) {
      mockCleanup()
    }
  } else {
    wsService.close()
  }
})

/**
 * 处理 Mock 消息
 */
function handleMockMessage(event: Event) {
  const customEvent = event as CustomEvent
  agentStore.handleServerMessage(customEvent.detail)
}

/**
 * 发送 Query
 */
function handleSendQuery() {
  const query = queryInput.value.trim()

  // 验证输入
  if (!query) {
    alert('Query 不能为空')
    return
  }

  if (query.length > 500) {
    alert('Query 过长')
    return
  }

  // 重置状态
  agentStore.reset()
  agentStore.isLoading = true

  if (isMockMode) {
    // Mock 模式：检测是否触发错误场景
    if (query === '模拟错误' && mockErrorWebSocketMessage) {
      console.log('[App] 触发 Mock 错误场景')
      mockErrorWebSocketMessage(0)
    } else if (mockWebSocketMessages) {
      // 正常流程：启动模拟推送
      console.log('[App] 启动 Mock 推送')
      mockCleanup = mockWebSocketMessages(2000)
    }
  } else {
    // 真实模式：发送消息
    wsService.send({
      type: 'query',
      payload: {
        query,
        manual_control: manualControl.value,
      },
    })
  }

  console.log('[App] 发送 Query:', query, '手动控制:', manualControl.value)
}

/**
 * 点击"下一步"按钮
 */
function handleNextStep() {
  console.log('[App] 点击下一步')
  agentStore.clearWaitingState()
  wsService.sendNextStep()
}
</script>

<style>
/* Tailwind CSS 自定义变量 */
:root {
  --color-primary: #3b82f6;
  --color-primary-dark: #2563eb;
  --color-secondary: #10b981;
  --color-success: #22c55e;
  --color-background-page: #f3f4f6;
  --color-background: #ffffff;
  --color-background-alt: #f9fafb;
  --color-border: #e5e7eb;
  --color-text-primary: #111827;
  --color-text-secondary: #6b7280;
  --color-text-placeholder: #9ca3af;
}

.bg-primary {
  background-color: var(--color-primary);
}

.bg-primary-dark {
  background-color: var(--color-primary-dark);
}

.bg-secondary {
  background-color: var(--color-secondary);
}

.bg-success {
  background-color: var(--color-success);
}

.bg-background-page {
  background-color: var(--color-background-page);
}

.bg-background {
  background-color: var(--color-background);
}

.bg-background-alt {
  background-color: var(--color-background-alt);
}

.border-border {
  border-color: var(--color-border);
}

.text-text-primary {
  color: var(--color-text-primary);
}

.text-text-secondary {
  color: var(--color-text-secondary);
}

.text-text-placeholder {
  color: var(--color-text-placeholder);
}

.hover\:bg-primary-dark:hover {
  background-color: var(--color-primary-dark);
}

.focus\:border-primary:focus {
  border-color: var(--color-primary);
}

/* 间距 */
.px-page {
  padding-left: 24px;
  padding-right: 24px;
}

.py-page {
  padding-top: 24px;
  padding-bottom: 24px;
}

.p-page {
  padding: 24px;
}

.p-card {
  padding: 20px;
}

/* 圆角 */
.rounded-lg {
  border-radius: 12px;
}

.rounded {
  border-radius: 8px;
}
</style>
