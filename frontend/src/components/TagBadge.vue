<template>
  <span class="tag-badge" :class="[`tag-badge--${variant}`]">
    <span v-if="dot" class="tag-badge__dot" />
    {{ label }}
  </span>
</template>

<script setup>
defineProps({
  label: { type: String, required: true },
  variant: { type: String, default: 'primary', validator: v => ['primary', 'success', 'warning', 'danger', 'info'].includes(v) },
  dot: { type: Boolean, default: false },
})
</script>

<style scoped>
.tag-badge {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: 2px var(--space-sm);
  font-size: var(--text-xs);
  font-weight: var(--font-medium);
  border-radius: var(--radius-sm);
  white-space: nowrap;
  line-height: 1.6;
}

.tag-badge__dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
}

.tag-badge--primary {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.tag-badge--primary .tag-badge__dot {
  background: var(--color-primary);
}

.tag-badge--success {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.tag-badge--success .tag-badge__dot {
  background: var(--color-success);
}

.tag-badge--warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.tag-badge--warning .tag-badge__dot {
  background: var(--color-warning);
}

.tag-badge--danger {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.tag-badge--danger .tag-badge__dot {
  background: var(--color-danger);
}

.tag-badge--info {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.tag-badge--info .tag-badge__dot {
  background: var(--color-info);
}
</style>
