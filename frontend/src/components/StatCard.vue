<template>
  <div class="stat-card" :style="{ '--accent': color }">
    <div class="stat-card__icon">
      <slot name="icon">
        <el-icon :size="22"><component :is="icon" /></el-icon>
      </slot>
    </div>
    <div class="stat-card__content">
      <div class="stat-card__value">{{ value }}</div>
      <div class="stat-card__label">{{ label }}</div>
    </div>
    <div v-if="trend !== undefined" class="stat-card__trend" :class="trendClass">
      <el-icon v-if="trend > 0"><Top /></el-icon>
      <el-icon v-else-if="trend < 0"><Bottom /></el-icon>
      <span v-if="trend !== 0">{{ Math.abs(trend) }}%</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  icon: { type: String, default: 'DataLine' },
  color: { type: String, default: 'var(--color-primary)' },
  trend: { type: Number, default: undefined },
})

const trendClass = computed(() => ({
  'stat-card__trend--up': props.trend > 0,
  'stat-card__trend--down': props.trend < 0,
}))
</script>

<style scoped>
.stat-card {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-xl);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  transition: box-shadow var(--transition-base);
}

.stat-card:hover {
  box-shadow: var(--shadow-sm);
}

.stat-card__icon {
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-lg);
  background: color-mix(in srgb, var(--accent) 10%, transparent);
  color: var(--accent);
  flex-shrink: 0;
}

.stat-card__content {
  flex: 1;
  min-width: 0;
}

.stat-card__value {
  font-size: var(--text-3xl);
  font-weight: var(--font-bold);
  color: var(--color-text-primary);
  line-height: var(--leading-tight);
}

.stat-card__label {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  margin-top: 2px;
}

.stat-card__trend {
  display: flex;
  align-items: center;
  gap: 2px;
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  padding: var(--space-xs) var(--space-sm);
  border-radius: var(--radius-sm);
}

.stat-card__trend--up {
  color: var(--color-success);
  background: var(--color-success-bg);
}

.stat-card__trend--down {
  color: var(--color-danger);
  background: var(--color-danger-bg);
}
</style>
