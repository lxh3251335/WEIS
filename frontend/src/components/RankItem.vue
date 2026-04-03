<template>
  <div class="rank-item">
    <span class="rank-item__badge" :class="badgeClass">{{ rank }}</span>
    <UserAvatar :name="name" size="small" />
    <span class="rank-item__name">{{ name }}</span>
    <span class="rank-item__dept">{{ dept }}</span>
    <div class="rank-item__bar">
      <div class="rank-item__bar-fill" :style="{ width: rate + '%' }" />
    </div>
    <span class="rank-item__rate">{{ rate }}%</span>
    <span class="rank-item__days">{{ days }}</span>
    <span v-if="streak > 0" class="rank-item__streak">{{ streak }}天连续</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import UserAvatar from './UserAvatar.vue'

const props = defineProps({
  rank: { type: Number, required: true },
  name: { type: String, default: '' },
  dept: { type: String, default: '' },
  rate: { type: Number, default: 0 },
  days: { type: String, default: '' },
  streak: { type: Number, default: 0 },
})

const badgeClass = computed(() => ({
  'rank-item__badge--gold': props.rank === 1,
  'rank-item__badge--silver': props.rank === 2,
  'rank-item__badge--bronze': props.rank === 3,
}))
</script>

<style scoped>
.rank-item {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-sm) 0;
  font-size: var(--text-sm);
}

.rank-item + .rank-item {
  border-top: 1px solid var(--color-divider);
}

.rank-item__badge {
  width: 24px;
  height: 24px;
  border-radius: var(--radius-full);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  background: var(--color-surface-active);
  color: var(--color-text-secondary);
  flex-shrink: 0;
}

.rank-item__badge--gold {
  background: linear-gradient(135deg, #FCD34D, #F59E0B);
  color: white;
}

.rank-item__badge--silver {
  background: linear-gradient(135deg, #D1D5DB, #9CA3AF);
  color: white;
}

.rank-item__badge--bronze {
  background: linear-gradient(135deg, #FDBA74, #F97316);
  color: white;
}

.rank-item__name {
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  min-width: 60px;
}

.rank-item__dept {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  min-width: 60px;
}

.rank-item__bar {
  flex: 1;
  height: 6px;
  background: var(--color-primary-bg);
  border-radius: var(--radius-full);
  overflow: hidden;
  min-width: 80px;
}

.rank-item__bar-fill {
  height: 100%;
  background: linear-gradient(90deg, var(--color-primary), var(--color-primary-light));
  border-radius: var(--radius-full);
  transition: width var(--transition-slow);
}

.rank-item__rate {
  font-weight: var(--font-semibold);
  color: var(--color-primary);
  min-width: 40px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.rank-item__days {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  min-width: 50px;
  text-align: right;
}

.rank-item__streak {
  font-size: var(--text-xs);
  color: var(--color-warning);
  font-weight: var(--font-medium);
  white-space: nowrap;
}
</style>
