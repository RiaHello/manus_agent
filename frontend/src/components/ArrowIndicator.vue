<!--
  箭头指示器组件
  显示节点之间的流转箭头
-->

<template>
  <div class="flex items-center justify-center gap-3">
    <!-- 向下箭头 -->
    <div
      class="arrow"
      :class="{
        'arrow-active-down': isDownActive,
        'arrow-inactive': !isDownActive,
      }"
    ></div>

    <!-- 向上箭头 -->
    <div
      class="arrow"
      :class="{
        'arrow-active-up': isUpActive,
        'arrow-inactive': !isUpActive,
      }"
    ></div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  activeDirection: 'down' | 'up' | null
}>()

/**
 * 向下箭头是否激活
 */
const isDownActive = computed(() => props.activeDirection === 'down')

/**
 * 向上箭头是否激活
 */
const isUpActive = computed(() => props.activeDirection === 'up')
</script>

<style scoped>
.arrow {
  width: 3px;
  height: 32px;
  border-radius: 2px;
  transition: all 0.3s ease;
}

.arrow-inactive {
  background: #e5e7eb;
}

.arrow-active-down {
  width: 4px;
  background: #3b82f6;
}

.arrow-active-up {
  width: 4px;
  background: #10b981;
}
</style>
