<!--
  日志面板组件
  显示实时日志列表
-->

<template>
  <div class="log-panel">
    <h2 class="text-lg font-bold text-text-primary mb-1">🔊 节点决策流转日志</h2>
    <p class="text-xs text-text-secondary mb-4">
      只展示每个节点收到的输入与产出的输出；AgentState 变化见右侧时间线。
    </p>
    
    <div class="log-container">
      <LogEntry v-for="log in logs" :key="log.id" :log="log" />
      
      <div v-if="logs.length === 0" class="text-text-secondary text-sm text-center py-8">
        等待 Query 输入...
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import LogEntry from './LogEntry.vue'
import type { LogEntry as LogEntryType } from '../stores/agent'

const props = defineProps<{
  logs: LogEntryType[]
}>()
</script>

<style scoped>
.log-panel {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.log-container {
  flex: 1;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* 自定义滚动条 */
.log-container::-webkit-scrollbar {
  width: 6px;
}

.log-container::-webkit-scrollbar-track {
  background: #f3f4f6;
  border-radius: 3px;
}

.log-container::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.log-container::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
