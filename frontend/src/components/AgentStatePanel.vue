<!--
  AgentState 时间线面板
  独立展示每次节点执行后 AgentState 的快照变化
-->

<template>
  <div class="state-panel">
    <div class="state-header">
      <h2 class="text-lg font-bold text-text-primary">🧾 AgentState 时间线</h2>
      <span class="state-count">{{ entries.length }} 条</span>
    </div>

    <div ref="stateContainer" class="state-container">
      <div
        v-for="entry in entries"
        :key="entry.id"
        class="state-entry"
        :class="{ 'state-entry-latest': entry.id === latestEntryId }"
      >
        <div class="state-entry-header">
          [{{ formatTimestamp(entry.timestamp) }}] {{ formatNode(entry.node) }} | {{ entry.action }}
        </div>
        <div class="state-changes">
          变更字段：{{ formatChangedFields(entry.changedFields) }}
        </div>
        <pre class="state-data"><code>{{ formatState(entry.state) }}</code></pre>
      </div>

      <div v-if="entries.length === 0" class="text-text-secondary text-sm text-center py-8">
        等待 AgentState 更新...
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { AgentStateEntry } from '../stores/agent'
import { formatReadableData } from '../utils/formatData'

const props = defineProps<{
  entries: AgentStateEntry[]
}>()

const stateContainer = ref<HTMLElement | null>(null)

const latestEntryId = computed(() => {
  return props.entries.length > 0 ? props.entries[props.entries.length - 1].id : null
})

function formatTimestamp(timestamp: string): string {
  const date = new Date(timestamp)
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${hours}:${minutes}:${seconds}`
}

function formatNode(node: string): string {
  const nodeNames: Record<string, string> = {
    planner: 'Planner',
    executor: 'Executor',
    synthesizer: 'Synthesizer',
  }
  return nodeNames[node] ?? node
}

function formatState(state: object): string {
  return formatReadableData(state)
}

function formatChangedFields(fields: string[]): string {
  return fields.length > 0 ? fields.join(', ') : '无'
}

watch(
  () => props.entries.length,
  async () => {
    await nextTick()
    if (stateContainer.value) {
      stateContainer.value.scrollTop = stateContainer.value.scrollHeight
    }
  }
)
</script>

<style scoped>
.state-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.state-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.state-count {
  flex-shrink: 0;
  border-radius: 999px;
  background: #eff6ff;
  color: #2563eb;
  font-size: 12px;
  font-weight: 700;
  padding: 4px 10px;
}

.state-container {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.state-entry {
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  background: #f8fafc;
  padding: 10px;
}

.state-entry-latest {
  border-color: #3b82f6;
  background: #eff6ff;
}

.state-entry-header {
  color: #1d4ed8;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 12px;
  font-weight: 700;
  line-height: 1.5;
  margin-bottom: 8px;
  word-break: break-word;
}

.state-changes {
  display: inline-flex;
  max-width: 100%;
  border-radius: 999px;
  background: #dbeafe;
  color: #1e40af;
  font-size: 12px;
  font-weight: 700;
  line-height: 1.5;
  margin-bottom: 8px;
  padding: 3px 10px;
  word-break: break-word;
}

.state-data {
  max-height: 360px;
  overflow: auto;
  margin: 0;
  padding: 10px 12px;
  border: 1px solid #dbeafe;
  border-radius: 6px;
  background: #ffffff;
  color: #1f2937;
  font-family: 'JetBrains Mono', 'Fira Code', monospace;
  font-size: 12px;
  line-height: 1.5;
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  tab-size: 2;
}

.state-container::-webkit-scrollbar,
.state-data::-webkit-scrollbar {
  width: 6px;
  height: 6px;
}

.state-container::-webkit-scrollbar-track,
.state-data::-webkit-scrollbar-track {
  background: #f3f4f6;
  border-radius: 3px;
}

.state-container::-webkit-scrollbar-thumb,
.state-data::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.state-container::-webkit-scrollbar-thumb:hover,
.state-data::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
