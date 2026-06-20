<!--
  日志条目组件
  显示单条日志记录
-->

<template>
  <div class="log-entry" :class="{ 'log-entry-error': log.isError }">
    <!-- 时间戳和节点 -->
    <div class="log-header" :class="headerColorClass">
      [{{ formattedTimestamp }}] {{ nodeIcon }} {{ nodeDisplayName }} | {{ log.action }}
    </div>

    <!-- Input -->
    <div v-if="log.input" class="log-content">
      <div class="log-label">节点输入</div>
      <pre class="log-data"><code>{{ formattedInput }}</code></pre>
    </div>

    <!-- Output -->
    <div v-if="log.output" class="log-content">
      <div class="log-label">节点输出</div>
      <pre class="log-data"><code>{{ formattedOutput }}</code></pre>
    </div>

  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { LogEntry } from '../stores/agent'
import { formatReadableData } from '../utils/formatData'

const props = defineProps<{
  log: LogEntry
}>()

/**
 * 格式化时间戳
 */
const formattedTimestamp = computed(() => {
  const date = new Date(props.log.timestamp)
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${hours}:${minutes}:${seconds}`
})

/**
 * 节点图标
 */
const nodeIcon = computed(() => {
  if (props.log.node === 'planner') {
    return '🧠'
  }
  if (props.log.node === 'synthesizer') {
    return '📝'
  }
  if (props.log.node.startsWith('tool:')) {
    return '🛠️'
  }
  return '🤖'
})

/**
 * 节点显示名称
 */
const nodeDisplayName = computed(() => {
  if (props.log.node.startsWith('tool:')) {
    return `Tool: ${formatToolName(props.log.node.slice(5))}`
  }

  const nodeNames: Record<string, string> = {
    planner: 'Planner',
    executor: 'Executor',
    synthesizer: 'Synthesizer',
  }
  return nodeNames[props.log.node] ?? props.log.node
})

/**
 * 头部颜色类
 */
const headerColorClass = computed(() => {
  if (props.log.isError) {
    return 'log-header-error'
  }
  if (props.log.node === 'planner') {
    return 'log-header-planner'
  }
  if (props.log.node === 'synthesizer') {
    return 'log-header-synthesizer'
  }
  if (props.log.node.startsWith('tool:')) {
    return 'log-header-tool'
  }
  return 'log-header-executor'
})

function formatToolName(tool: string): string {
  const toolNames: Record<string, string> = {
    temperature_search: '天气查询',
    web_search: '网页搜索',
    search_attractions: '景点搜索',
    search_restaurants: '餐厅搜索',
    cloth_advice: '穿衣建议',
  }
  return toolNames[tool] ?? tool
}

/**
 * 格式化输入
 */
const formattedInput = computed(() => {
  return formatData(props.log.input)
})

/**
 * 格式化输出
 */
const formattedOutput = computed(() => {
  return formatData(props.log.output)
})

/**
 * 格式化数据为字符串
 */
function formatData(data: string | object | Array<any>): string {
  return formatReadableData(data)
}
</script>

<style scoped>
.log-entry {
  background: #f9fafb;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  padding: 12px;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 13px;
  line-height: 1.5;
  min-width: 0;
}

.log-entry-error {
  background: #fef2f2;
  border-left: 3px solid #ef4444;
}

.log-header {
  font-weight: 700;
  margin-bottom: 8px;
  word-break: break-word;
}

.log-header-planner {
  color: #3b82f6;
}

.log-header-executor {
  color: #10b981;
}

.log-header-synthesizer {
  color: #8b5cf6;
}

.log-header-tool {
  color: #f59e0b;
}

.log-header-error {
  color: #ef4444;
}

.log-content {
  color: #6b7280;
  margin-top: 10px;
}

.log-entry-error .log-content {
  color: #991b1b;
}

.log-label {
  font-weight: 600;
  color: #111827;
  margin-bottom: 4px;
}

.log-entry-error .log-label {
  color: #7f1d1d;
}

.log-data {
  max-height: 420px;
  overflow: auto;
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #e5e7eb;
  border-radius: 6px;
  background: #ffffff;
  color: #374151;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  tab-size: 2;
}

.log-entry-error .log-data {
  border-color: #fecaca;
  background: #fff7f7;
  color: #991b1b;
}
</style>
