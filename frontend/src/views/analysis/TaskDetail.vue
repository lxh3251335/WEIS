<template>
  <div class="task-detail">
    <PageHeader :title="detail.tag_name || '任务详情'" :subtitle="detail.category || ''">
      <router-link to="/analysis" class="back-btn">
        <el-icon><ArrowLeft /></el-icon>
        返回看板
      </router-link>
    </PageHeader>

    <!-- 顶部统计 -->
    <div class="stat-row" v-loading="loading">
      <StatCard
        label="累计耗时"
        :value="detail.total_hours ? detail.total_hours + 'h' : '--'"
        icon="Clock"
        color="var(--color-primary)"
      />
      <StatCard
        label="投入天数"
        :value="detail.work_days ?? '--'"
        icon="Calendar"
        color="var(--color-success)"
      />
      <StatCard
        label="参与人数"
        :value="detail.member_count ?? '--'"
        icon="User"
        color="var(--color-warning)"
      />
    </div>

    <!-- 参与人员 -->
    <div class="card">
      <div class="card__header">
        <h3 class="card__title">参与人员</h3>
      </div>
      <div class="card__body" v-loading="loading">
        <template v-if="(detail.members || []).length">
          <div
            v-for="member in detail.members"
            :key="member.user_id"
            class="member-row"
          >
            <UserAvatar :name="member.user_name" show-name />
            <div class="member-row__meta">
              <span class="member-row__info">{{ member.work_days }}天 / {{ member.total_hours }}h</span>
              <span class="member-row__range">{{ member.first_date }} ~ {{ member.last_date }}</span>
            </div>
            <div class="member-row__bar-wrap">
              <div class="member-row__bar">
                <div
                  class="member-row__bar-fill"
                  :style="{ width: member.percent + '%' }"
                />
              </div>
              <span class="member-row__percent">{{ member.percent }}%</span>
            </div>
          </div>
        </template>
        <EmptyState v-else text="暂无参与人员数据" />
      </div>
    </div>

    <!-- 时间线 -->
    <div class="card">
      <div class="card__header">
        <h3 class="card__title">工作记录</h3>
      </div>
      <div class="card__body" v-loading="loading">
        <template v-if="(detail.timeline || []).length">
          <div
            v-for="(day, idx) in detail.timeline"
            :key="day.date"
            class="timeline-day"
          >
            <div class="timeline-day__marker">
              <span class="timeline-day__dot" />
              <span v-if="idx < detail.timeline.length - 1" class="timeline-day__line" />
            </div>
            <div class="timeline-day__content">
              <div class="timeline-day__date">
                {{ day.date }}
                <span class="timeline-day__weekday">{{ day.weekday }}</span>
              </div>
              <div
                v-for="record in day.records"
                :key="record.id"
                class="timeline-record"
              >
                <UserAvatar :name="record.user_name" size="small" />
                <span class="timeline-record__text">{{ record.content }}</span>
                <span class="timeline-record__hours">{{ record.hours }}h</span>
              </div>
            </div>
          </div>
        </template>
        <EmptyState v-else text="暂无工作记录" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { analysisApi } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import EmptyState from '@/components/EmptyState.vue'

const route = useRoute()
const detail = ref({})
const loading = ref(false)

async function loadDetail() {
  loading.value = true
  try {
    detail.value = await analysisApi.taskDetail(route.params.id)
  } catch {
    detail.value = {}
  } finally {
    loading.value = false
  }
}

onMounted(loadDetail)
</script>

<style scoped>
.task-detail {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

.back-btn {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-secondary);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  text-decoration: none;
  transition: all 0.2s;
}

.back-btn:hover {
  color: var(--color-primary);
  border-color: var(--color-primary);
}

/* 统计行 */
.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
}

/* 卡片 */
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  margin-bottom: var(--space-lg);
  overflow: hidden;
}

.card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-xl) var(--space-2xl);
  border-bottom: 1px solid var(--color-divider);
}

.card__title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text-primary);
  margin: 0;
}

.card__body {
  padding: var(--space-lg) var(--space-2xl);
}

/* 参与人员行 */
.member-row {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-md) 0;
}

.member-row + .member-row {
  border-top: 1px solid var(--color-divider);
}

.member-row__meta {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 140px;
}

.member-row__info {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-primary);
  font-variant-numeric: tabular-nums;
}

.member-row__range {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.member-row__bar-wrap {
  flex: 1;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.member-row__bar {
  flex: 1;
  height: 8px;
  background: var(--color-bg);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.member-row__bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #818CF8, #4F46E5);
  border-radius: var(--radius-sm);
  transition: width 0.4s ease;
}

.member-row__percent {
  font-size: var(--text-xs);
  font-weight: 500;
  color: var(--color-text-secondary);
  min-width: 36px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* 时间线 */
.timeline-day {
  display: flex;
  gap: var(--space-lg);
}

.timeline-day__marker {
  display: flex;
  flex-direction: column;
  align-items: center;
  width: 20px;
  flex-shrink: 0;
  padding-top: 6px;
}

.timeline-day__dot {
  width: 10px;
  height: 10px;
  background: var(--color-primary);
  border-radius: 50%;
  flex-shrink: 0;
}

.timeline-day__line {
  width: 2px;
  flex: 1;
  background: var(--color-divider);
  margin-top: var(--space-xs);
}

.timeline-day__content {
  flex: 1;
  padding-bottom: var(--space-xl);
}

.timeline-day__date {
  font-size: var(--text-base);
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: var(--space-sm);
}

.timeline-day__weekday {
  font-size: var(--text-xs);
  font-weight: 400;
  color: var(--color-text-placeholder);
  margin-left: var(--space-sm);
}

.timeline-record {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-md);
  background: var(--color-bg);
  border-radius: var(--radius-md);
  margin-bottom: var(--space-xs);
}

.timeline-record__text {
  flex: 1;
  font-size: var(--text-sm);
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.timeline-record__hours {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-primary);
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}

@media (max-width: 768px) {
  .stat-row {
    grid-template-columns: 1fr;
  }
  .member-row {
    flex-wrap: wrap;
  }
  .member-row__bar-wrap {
    width: 100%;
  }
}
</style>
