<!--
  节点卡片组件
  显示 Planner 或 Executor 节点的状态
-->

<template>
  <div
    class="node-card"
    :class="{
      'border-planner': node === 'planner',
      'border-executor': node === 'executor',
      'border-error': statusInfo.status === 'error',
      'border-completed': statusInfo.status === 'completed',
    }"
  >
    <!-- 顶部行：节点名称 + 状态图标 -->
    <div class="flex items-center justify-between mb-3">
      <h3 class="text-lg font-bold text-text-primary">
        {{ nodeDisplayName }}
      </h3>
      <span class="text-2xl" :style="statusIconStyle">{{ statusIcon }}</span>
    </div>

    <!-- 副标题 -->
    <div class="text-sm text-text-secondary mb-3">
      {{ nodeSubtitle }}
    </div>

    <!-- 进度 Badge -->
    <div v-if="progressText" class="progress-badge" :class="badgeClass">
      {{ progressText }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import type { NodeName } from '../types/websocket'
import type { NodeStatusInfo } from '../stores/agent'

const props = defineProps<{
  node: NodeName
  statusInfo: NodeStatusInfo
}>()

/**
 * 节点显示名称
 */
const nodeDisplayName = computed(() => {
  return props.node === 'planner' ? 'Planner' : 'Executor'
})

/**
 * 节点副标题
 */
const nodeSubtitle = computed(() => {
  return props.node === 'planner' ? '(COT)' : '(ReAct)'
})

/**
 * 状态图标
 */
const statusIcon = computed(() => {
  switch (props.statusInfo.status) {
    case 'running':
      return '⏳'
    case 'completed':
      return '✓'
    case 'error':
      return '✗'
    default:
      return '○'
  }
})

/**
 * 进度文本
 */
const progressText = computed(() => {
  const { status, iteration, maxIterations, subtaskIndex, totalSubtasks } = props.statusInfo

  if (status === 'idle') return null

  if (props.node === 'planner') {
    if (iteration && maxIterations) {
      return `迭代 ${iteration}/${maxIterations}`
    }
  }

  if (props.node === 'executor') {
    if (subtaskIndex && totalSubtasks) {
      return `子任务 ${subtaskIndex}/${totalSubtasks}`
    }
  }

  return null
})

/**
 * Badge 样式类
 */
const badgeClass = computed(() => {
  if (props.node === 'planner') {
    return 'badge-planner'
  }
  return 'badge-executor'
})

/**
 * 状态图标样式
 */
const statusIconStyle = computed(() => {
  if (props.statusInfo.status === 'completed') {
    return { color: '#22C55E' }
  }
  return {}
})
</script>

<style scoped>
.node-card {
  width: 240px;
  height: 140px;
  background: #ffffff;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  padding: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  transition: border-color 0.3s ease;
}

.border-planner {
  border-color: #3b82f6;
}

.border-executor {
  border-color: #10b981;
}

.border-completed {
  border-color: #22c55e;
}

.border-error {
  border-color: #ef4444;
}

.progress-badge {
  border-radius: 6px;
  padding: 6px 12px;
  font-size: 13px;
  font-weight: 600;
}

.badge-planner {
  background: #eff6ff;
  color: #3b82f6;
}

.badge-executor {
  background: #f0fdf4;
  color: #10b981;
}
</style>
