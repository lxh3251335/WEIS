<template>
  <div class="weekly-list">
    <PageHeader title="全员周报" subtitle="查看团队成员的每周工作汇报">
      <div class="weekly-list__filters">
        <div class="weekly-list__year-week">
          <el-date-picker
            v-model="filterYear"
            type="year"
            placeholder="选择年份"
            value-format="YYYY"
            clearable
            @change="handleFilterChange"
          />
          <el-select
            v-model="filterWeek"
            placeholder="选择周次"
            clearable
            @change="handleFilterChange"
          >
            <el-option
              v-for="w in weekOptions"
              :key="w"
              :label="`第 ${w} 周`"
              :value="w"
            />
          </el-select>
        </div>
        <button class="weekly-list__btn-write" @click="$router.push('/weekly/write')">
          <el-icon><EditPen /></el-icon>
          写周报
        </button>
      </div>
    </PageHeader>

    <div class="weekly-list__body" v-loading="loading">
      <template v-if="reports.length > 0">
        <div class="weekly-list__grid">
          <div
            v-for="report in reports"
            :key="report.id"
            class="weekly-card"
            @click="$router.push(`/weekly/${report.id}`)"
          >
            <div class="weekly-card__header">
              <UserAvatar :name="report.user_name" size="default" show-name :desc="report.department_name" />
              <TagBadge
                :label="report.status === 'submitted' ? '已提交' : '草稿'"
                :variant="report.status === 'submitted' ? 'success' : 'warning'"
                dot
              />
            </div>
            <div class="weekly-card__meta">
              <span class="weekly-card__week">第 {{ report.week_number }} 周</span>
              <span class="weekly-card__time">{{ formatTime(report.created_at) }}</span>
            </div>
            <div v-if="report.summary" class="weekly-card__summary">{{ report.summary }}</div>
          </div>
        </div>

        <div class="weekly-list__footer">
          <span class="weekly-list__total">共 {{ total }} 条周报</span>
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

      <EmptyState v-else text="暂无周报数据">
        <template #action>
          <button class="weekly-list__btn-write" @click="$router.push('/weekly/write')">
            <el-icon><EditPen /></el-icon>
            写一篇周报
          </button>
        </template>
      </EmptyState>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { weeklyApi } from '@/api'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

dayjs.extend(isoWeek)

const loading = ref(false)
const reports = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20
const filterYear = ref(dayjs().format('YYYY'))
const filterWeek = ref(null)

const weekOptions = computed(() => {
  const weeks = []
  for (let i = 1; i <= 53; i++) weeks.push(i)
  return weeks
})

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
    if (filterWeek.value) params.week_number = filterWeek.value
    const res = await weeklyApi.list(params)
    reports.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

onMounted(loadReports)
</script>

<style scoped>
.weekly-list {
  max-width: var(--content-max-width);
  margin: 0 auto;
}

.weekly-list__filters {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.weekly-list__year-week {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.weekly-list__btn-write {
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

.weekly-list__btn-write:hover {
  background: var(--color-primary-dark);
}

.weekly-list__body {
  min-height: 300px;
}

.weekly-list__grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.weekly-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.weekly-card:hover {
  border-color: var(--color-primary-lighter);
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
}

.weekly-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-md);
}

.weekly-card__meta {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  margin-bottom: var(--space-sm);
}

.weekly-card__week {
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
  color: var(--color-primary);
  background: var(--color-primary-bg);
  padding: 2px var(--space-sm);
  border-radius: var(--radius-sm);
}

.weekly-card__time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.weekly-card__summary {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  line-height: var(--leading-relaxed);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.weekly-list__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.weekly-list__total {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}
</style>
