<template>
  <div class="empty-state">
    <div class="empty-state__icon">
      <slot name="icon">
        <svg width="64" height="64" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
          <rect x="8" y="12" width="48" height="40" rx="4" stroke="currentColor" stroke-width="2" opacity="0.3" />
          <path d="M20 28h24M20 36h16" stroke="currentColor" stroke-width="2" stroke-linecap="round" opacity="0.3" />
        </svg>
      </slot>
    </div>
    <div class="empty-state__text">{{ text }}</div>
    <div v-if="$slots.action" class="empty-state__action">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup>
defineProps({
  text: { type: String, default: '暂无数据' },
})
</script>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: var(--space-4xl) var(--space-xl);
  min-height: 200px;
}

.empty-state__icon {
  color: var(--color-text-disabled);
  margin-bottom: var(--space-lg);
}

.empty-state__text {
  font-size: var(--text-base);
  color: var(--color-text-placeholder);
  text-align: center;
}

.empty-state__action {
  margin-top: var(--space-lg);
}
</style>
