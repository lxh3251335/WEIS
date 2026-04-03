<template>
  <div class="report-card" @click="$emit('click')">
    <!-- 紧凑头部：用户名 + 日期 + 提交时间 + 互动 -->
    <div class="report-card__header">
      <div class="report-card__user">
        <UserAvatar :name="report.user_name" size="small" />
        <span class="report-card__name">{{ report.user_name }}</span>
        <span v-if="deptTeam" class="report-card__dept">{{ deptTeam }}</span>
      </div>
      <div class="report-card__info">
        <span class="report-card__date">{{ report.report_date }}</span>
        <span v-if="report.submitted_at" class="report-card__time">{{ formatTime(report.submitted_at) }}</span>
        <span class="report-card__divider">|</span>
        <span class="report-card__action" :class="{ 'report-card__action--active': report.is_liked }" @click.stop="$emit('like')">
          <el-icon><Star /></el-icon>{{ report.like_count || 0 }}
        </span>
        <span class="report-card__action">
          <el-icon><ChatDotRound /></el-icon>{{ report.comments?.length || 0 }}
        </span>
      </div>
    </div>

    <!-- 工作内容列表 -->
    <div class="report-card__body">
      <div v-for="item in displayItems" :key="item.id" class="report-card__item">
        <span class="report-card__status" :class="item.status === 'completed' ? 'is-done' : 'is-wip'" />
        <span v-if="item.tag_name" class="report-card__tag">{{ item.tag_name }}</span>
        <span class="report-card__content">{{ item.content }}</span>
        <span v-if="item.hours" class="report-card__hours">{{ item.hours }}h</span>
      </div>
      <div v-if="report.items?.length > 3" class="report-card__more">
        +{{ report.items.length - 3 }} 项工作
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import dayjs from 'dayjs'
import UserAvatar from './UserAvatar.vue'

const props = defineProps({
  report: { type: Object, required: true },
})

defineEmits(['click', 'like'])

const deptTeam = computed(() => {
  const parts = [props.report.department_name, props.report.team_name].filter(Boolean)
  return parts.join(' · ')
})

const displayItems = computed(() => (props.report.items || []).slice(0, 3))

const formatTime = (timeStr) => {
  return dayjs(timeStr).format('HH:mm')
}
</script>

<style scoped>
.report-card {
  padding: var(--space-md) var(--space-lg);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: all var(--transition-base);
}

.report-card:hover {
  box-shadow: var(--shadow-sm);
  border-color: var(--color-border);
}

/* 紧凑头部 */
.report-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-sm);
  gap: var(--space-md);
}

.report-card__user {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  min-width: 0;
}

.report-card__name {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-primary);
  white-space: nowrap;
}

.report-card__dept {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.report-card__info {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  flex-shrink: 0;
}

.report-card__date {
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-text-secondary);
  white-space: nowrap;
}

.report-card__time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  white-space: nowrap;
}

.report-card__divider {
  color: var(--color-border);
  font-size: var(--text-xs);
}

.report-card__action {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  cursor: pointer;
  padding: 2px 4px;
  border-radius: var(--radius-xs);
  transition: all var(--transition-fast);
}

.report-card__action:hover {
  color: var(--color-text-secondary);
  background: var(--color-surface-active);
}

.report-card__action--active {
  color: var(--color-danger) !important;
}

.report-card__action .el-icon {
  font-size: 12px;
}

/* 内容区 */
.report-card__body {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-left: 32px;
}

.report-card__item {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-sm);
  color: var(--color-text-regular);
  line-height: 1.5;
}

.report-card__status {
  width: 5px;
  height: 5px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.report-card__status.is-done {
  background: var(--color-success);
}

.report-card__status.is-wip {
  background: var(--color-warning);
}

.report-card__tag {
  display: inline-flex;
  padding: 0 6px;
  background: var(--color-primary-bg);
  color: var(--color-primary);
  font-size: 11px;
  font-weight: 500;
  border-radius: var(--radius-xs);
  white-space: nowrap;
  line-height: 18px;
}

.report-card__content {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.report-card__hours {
  font-size: 11px;
  color: var(--color-text-placeholder);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.report-card__more {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}
</style>
