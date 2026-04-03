<template>
  <div class="monthly-list">
    <PageHeader title="全员月报" subtitle="查看团队成员的每月工作汇报">
      <div class="monthly-list__filters">
        <div class="monthly-list__year-month">
          <el-date-picker
            v-model="filterYear"
            type="year"
            placeholder="选择年份"
            value-format="YYYY"
            clearable
            @change="handleFilterChange"
          />
          <el-select
            v-model="filterMonth"
            placeholder="选择月份"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="m in 12"
              :key="m"
              :label="`${m} 月`"
              :value="m"
            />
          </el-select>
        </div>
        <button class="monthly-list__btn-write" @click="$router.push('/monthly/write')">
          <el-icon><EditPen /></el-icon>
          写月报
        </button>
      </div>
    </PageHeader>

    <div class="monthly-list__body" v-loading="loading">
      <template v-if="reports.length > 0">
        <div class="monthly-list__grid">
          <div
            v-for="report in reports"
            :key="report.id"
            class="monthly-card"
            @click="$router.push(`/monthly/${report.id}`)"
          >
            <div class="monthly-card__header">
              <UserAvatar :name="report.user_name" size="default" show-name :desc="report.department_name" />
              <TagBadge
                :label="report.status === 'submitted' ? '已提交' : '草稿'"
                :variant="report.status === 'submitted' ? 'success' : 'warning'"
                dot
              />
            </div>
            <div class="monthly-card__meta">
              <span class="monthly-card__month">{{ report.year }}.{{ String(report.month).padStart(2, '0') }}</span>
              <span class="monthly-card__time">{{ formatTime(report.created_at) }}</span>
            </div>
            <div v-if="report.summary" class="monthly-card__summary">{{ report.summary }}</div>
          </div>
        </div>

        <div class="monthly-list__footer">
          <span class="monthly-list__total">共 {{ total }} 条月报</span>
          <el-pagination
            v-if="total > pageSize"
            v-model:current-page="page"
            :page-size="pageSize"
            :total="total"
            layout="prev, pager, next"
            @current-change="loadReports"
          />
        </div>
      </template>

      <EmptyState v-else text="暂无月报数据">
        <template #action>
          <button class="monthly-list__btn-write" @click="$router.push('/monthly/write')">
            <el-icon><EditPen /></el-icon>
            写一篇月报
          </button>
        </template>
      </EmptyState>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { monthlyApi } from '@/api'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

const loading = ref(false)
const reports = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filterYear = ref(dayjs().format('YYYY'))
const filterMonth = ref(null)

function formatTime(t) {
  if (!t) return ''
  const d = dayjs(t)
  const now = dayjs()
  if (d.isSame(now, 'day')) return d.format('HH:mm')
  if (d.isSame(now, 'year')) return d.format('M月D日')
  return d.format('YYYY年M月D日')
}

function handleFilterChange() {
  page.value = 1
  loadReports()
}

async function loadReports() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize }
    if (filterYear.value) params.year = filterYear.value
    if (filterMonth.value) params.month = filterMonth.value
    const res = await monthlyApi.list(params)
    reports.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(loadReports)
</script>

<style scoped>
.monthly-list {
  max-width: var(--content-max-width);
  margin: 0 auto;
}

.monthly-list__filters {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.monthly-list__year-month {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.monthly-list__btn-write {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  height: 36px;
  padding: 0 var(--space-lg);
  background: var(--color-primary);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.monthly-list__btn-write:hover {
  background: var(--color-primary-dark);
}

.monthly-list__body {
  min-height: 300px;
}

.monthly-list__grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.monthly-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.monthly-card:hover {
  border-color: var(--color-primary-lighter);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.monthly-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-md);
}

.monthly-card__meta {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  margin-bottom: var(--space-sm);
}

.monthly-card__month {
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
  color: var(--color-primary);
  background: var(--color-primary-bg);
  padding: 2px var(--space-sm);
  border-radius: var(--radius-sm);
}

.monthly-card__time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.monthly-card__summary {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  line-height: var(--leading-relaxed);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.monthly-list__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.monthly-list__total {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}
</style>
