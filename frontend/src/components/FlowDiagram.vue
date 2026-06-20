<!--
  流转图组件
  显示 Agent 节点流转过程：START → Planner ↔ Executor → Tools → END
-->

<template>
  <div class="flow-diagram">
    <!-- START 节点 -->
    <div class="node-badge node-start">START</div>

    <!-- 箭头 1: START → Planner -->
    <div class="arrow-single"></div>

    <!-- Planner 节点 -->
    <NodeCard node="planner" :status-info="nodeStatuses.planner" />

    <!-- 双向箭头: Planner ↔ Executor -->
    <ArrowIndicator :active-direction="activeEdgeDirection" />

    <!-- Executor 节点 -->
    <NodeCard node="executor" :status-info="nodeStatuses.executor" />

    <!-- Executor → Tools -->
    <div class="tool-edge-group">
      <div class="tool-edge-label">Executor 选择工具 Edge</div>
      <div class="tool-edge-line" :class="{ 'tool-edge-line-active': selectedTool }"></div>
    </div>

    <!-- Tool 节点 -->
    <div class="tool-grid">
      <div
        v-for="tool in tools"
        :key="tool.name"
        class="tool-node"
        :class="{ 'tool-node-active': selectedTool === tool.name }"
      >
        <span class="tool-icon">{{ tool.icon }}</span>
        <span class="tool-name">{{ tool.label }}</span>
      </div>
    </div>

    <!-- 箭头 2: Executor → END -->
    <div class="arrow-single"></div>

    <!-- END 节点 -->
    <div
      class="node-badge"
      :class="{
        'node-end-active': isWorkflowCompleted,
        'node-end': !isWorkflowCompleted,
      }"
    >
      END
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import NodeCard from './NodeCard.vue'
import ArrowIndicator from './ArrowIndicator.vue'
import type { NodeName } from '../types/websocket'
import type { NodeStatusInfo } from '../stores/agent'

const props = defineProps<{
  nodeStatuses: Record<NodeName, NodeStatusInfo>
  activeEdgeDirection: 'down' | 'up' | null
  selectedTool: string | null
}>()

const tools = [
  { name: 'temperature_search', label: '天气', icon: '🌤️' },
  { name: 'web_search', label: '网页搜索', icon: '🔎' },
  { name: 'search_attractions', label: '景点', icon: '🏛️' },
  { name: 'search_restaurants', label: '餐厅', icon: '🍜' },
  { name: 'cloth_advice', label: '穿衣', icon: '🧥' },
]

/**
 * 判断工作流是否完成
 */
const isWorkflowCompleted = computed(() => {
  return (
    props.nodeStatuses.planner.status === 'completed' &&
    props.nodeStatuses.executor.status === 'completed'
  )
})
</script>

<style scoped>
.flow-diagram {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 24px;
  padding: 32px;
}

.node-badge {
  width: 120px;
  height: 40px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
  transition: all 0.3s ease;
}

.node-start {
  background: #f3f4f6;
  color: #6b7280;
}

.node-end {
  background: #f3f4f6;
  color: #6b7280;
}

.node-end-active {
  background: #22c55e;
  color: #ffffff;
}

.arrow-single {
  width: 3px;
  height: 32px;
  background: #e5e7eb;
  border-radius: 2px;
}

.tool-edge-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
}

.tool-edge-label {
  color: #6b7280;
  font-size: 12px;
  font-weight: 700;
}

.tool-edge-line {
  width: 3px;
  height: 28px;
  border-radius: 2px;
  background: #e5e7eb;
  transition: all 0.3s ease;
}

.tool-edge-line-active {
  width: 4px;
  background: #f59e0b;
  box-shadow: 0 0 0 4px #fef3c7;
}

.tool-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
  width: 240px;
}

.tool-node {
  min-height: 54px;
  border: 1px solid #e5e7eb;
  border-radius: 10px;
  background: #f9fafb;
  color: #6b7280;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px;
  text-align: center;
  transition: all 0.2s ease;
}

.tool-node-active {
  border-color: #f59e0b;
  background: #fffbeb;
  color: #92400e;
  box-shadow: 0 0 0 3px #fef3c7;
}

.tool-icon {
  font-size: 18px;
}

.tool-name {
  font-size: 12px;
  font-weight: 700;
}
</style>
