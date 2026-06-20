<!--
  回答卡片组件
  显示最终旅行规划回答
-->

<template>
  <div class="answer-card">
    <!-- 顶部行 -->
    <div class="flex items-center justify-between mb-4">
      <h2 class="text-lg font-bold text-text-primary">📝 旅行规划</h2>
      <span v-if="answer" class="text-xs text-text-secondary">▼</span>
    </div>

    <!-- 回答内容 -->
    <div v-if="answer" class="answer-content" v-html="renderedAnswer"></div>

    <!-- 空状态 -->
    <div v-else class="text-text-secondary text-sm text-center py-8">
      等待 Agent 生成旅行规划...
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { marked } from 'marked'

const props = defineProps<{
  answer: string
}>()

/**
 * 渲染 Markdown 为 HTML
 */
const renderedAnswer = computed(() => {
  if (!props.answer) return ''
  
  // 配置 marked
  marked.setOptions({
    breaks: true, // 支持换行
    gfm: true, // GitHub Flavored Markdown
  })

  return marked.parse(props.answer)
})
</script>

<style scoped>
.answer-card {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.answer-content {
  flex: 1;
  overflow-y: auto;
  font-size: 14px;
  line-height: 1.6;
  color: #111827;
}

/* Markdown 样式 */
.answer-content :deep(h1),
.answer-content :deep(h2),
.answer-content :deep(h3) {
  font-weight: 600;
  color: #111827;
  margin-top: 1em;
  margin-bottom: 0.5em;
}

.answer-content :deep(h1) {
  font-size: 1.25rem;
}

.answer-content :deep(h2) {
  font-size: 1.125rem;
}

.answer-content :deep(h3) {
  font-size: 1rem;
}

.answer-content :deep(p) {
  margin-bottom: 0.75em;
  color: #6b7280;
}

.answer-content :deep(strong) {
  font-weight: 600;
  color: #111827;
}

.answer-content :deep(ul),
.answer-content :deep(ol) {
  margin-left: 1.5em;
  margin-bottom: 0.75em;
}

.answer-content :deep(li) {
  margin-bottom: 0.25em;
  color: #6b7280;
}

/* 自定义滚动条 */
.answer-content::-webkit-scrollbar {
  width: 6px;
}

.answer-content::-webkit-scrollbar-track {
  background: #f3f4f6;
  border-radius: 3px;
}

.answer-content::-webkit-scrollbar-thumb {
  background: #d1d5db;
  border-radius: 3px;
}

.answer-content::-webkit-scrollbar-thumb:hover {
  background: #9ca3af;
}
</style>
