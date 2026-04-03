<template>
  <div class="daily-my">
    <PageHeader title="我的日报" :subtitle="`${filterMonth} 月共提交 ${submittedCount} 篇`">
      <div class="header-actions">
        <div class="month-picker">
          <button class="month-arrow" @click="changeMonth(-1)">
            <el-icon><ArrowLeft /></el-icon>
          </button>
          <span class="month-label">{{ displayMonth }}</span>
          <button class="month-arrow" @click="changeMonth(1)">
            <el-icon><ArrowRight /></el-icon>
          </button>
        </div>
        <button class="btn-write" @click="$router.push('/daily/write')">
          <el-icon><EditPen /></el-icon>
          <span>写日报</span>
        </button>
      </div>
    </PageHeader>

    <!-- 主内容区：左右分栏 -->
    <div class="daily-my-content">
      <!-- 左侧：月历 -->
      <div class="daily-my-sidebar">
        <div class="calendar-heatmap">
          <div class="calendar-heatmap__header">
            <span class="calendar-heatmap__title">提交日历</span>
            <div class="calendar-heatmap__legend">
              <span class="legend-item"><span class="legend-dot legend-dot--submitted" /> 已交</span>
              <span class="legend-item"><span class="legend-dot legend-dot--draft" /> 草稿</span>
              <span class="legend-item"><span class="legend-dot legend-dot--empty" /> 未交</span>
            </div>
          </div>
          <div class="calendar-grid">
            <div class="calendar-weekdays">
              <span v-for="d in ['一','二','三','四','五','六','日']" :key="d" class="weekday-label">{{ d }}</span>
            </div>
            <div class="calendar-days">
              <span
                v-for="(day, idx) in calendarDays"
                :key="idx"
                class="calendar-day"
                :class="{
                  'calendar-day--empty': !day.inMonth,
                  'calendar-day--submitted': day.status === 'submitted',
                  'calendar-day--draft': day.status === 'draft',
                  'calendar-day--today': day.isToday,
                  'calendar-day--future': day.isFuture,
                }"
                :title="day.inMonth ? `${day.date} ${day.status === 'submitted' ? '已提交' : day.status === 'draft' ? '草稿' : '未提交'}` : ''"
                @click="scrollToDate(day.date)"
              >
                {{ day.inMonth ? day.dayNum : '' }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：列表 -->
      <div class="daily-my-main" v-loading="loading">
        <template v-if="reports.length">
          <div class="report-table">
            <div class="report-table__head">
              <span class="col-date">日期</span>
              <span class="col-items">工作内容</span>
              <span class="col-status">状态</span>
              <span class="col-stats">互动</span>
              <span class="col-actions">操作</span>
            </div>
            <div
              v-for="row in reports"
              :key="row.id"
              class="report-table__row"
              :id="`report-row-${row.report_date}`"
              @click="$router.push(`/daily/${row.id}`)"
            >
            <span class="col-date">
              <span class="date-main">{{ formatDay(row.report_date) }}</span>
              <span class="date-weekday">{{ formatWeekday(row.report_date) }}</span>
            </span>
            <span class="col-items">
              <div v-for="item in (row.items || []).slice(0, 3)" :key="item.id" class="work-item-brief">
                <span class="work-dot" :class="item.status === 'completed' ? 'is-done' : 'is-wip'" />
                <TagBadge v-if="item.tag_name" :label="item.tag_name" variant="primary" />
                <span class="work-text">{{ item.content }}</span>
              </div>
              <span v-if="row.items?.length > 3" class="work-more">+{{ row.items.length - 3 }} 项</span>
            </span>
            <span class="col-status">
              <TagBadge
                :label="row.status === 'submitted' ? '已提交' : '草稿'"
                :variant="row.status === 'submitted' ? 'success' : 'warning'"
                dot
              />
              <span v-if="row.submitted_at" class="submit-time">{{ formatTime(row.submitted_at) }}</span>
            </span>
            <span class="col-stats">
              <span class="stat-item">
                <el-icon><Star /></el-icon>{{ row.like_count || 0 }}
              </span>
              <span class="stat-item">
                <el-icon><ChatDotRound /></el-icon>{{ row.comments?.length || 0 }}
              </span>
            </span>
            <span class="col-actions" @click.stop>
              <button class="action-btn" @click="$router.push(`/daily/${row.id}`)" title="查看">
                <el-icon><View /></el-icon>
              </button>
              <button
                v-if="row.status === 'draft'"
                class="action-btn"
                @click="$router.push(`/daily/write?id=${row.id}`)"
                title="编辑"
              >
                <el-icon><Edit /></el-icon>
              </button>
              <button class="action-btn action-btn--danger" @click="confirmDelete(row)" title="删除">
                <el-icon><Delete /></el-icon>
              </button>
            </span>
          </div>
        </div>
      </template>

      <EmptyState v-else-if="!loading" text="本月还没有日报记录">
        <template #action>
          <button class="btn-primary" @click="$router.push('/daily/write')">
            <el-icon><EditPen /></el-icon>
            <span>写一篇日报</span>
          </button>
        </template>
      </EmptyState>
      </div> <!-- end daily-my-main -->
    </div> <!-- end daily-my-content -->

    <!-- 删除确认弹窗 -->
    <Teleport to="body">
      <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
        <div class="modal-card">
          <div class="modal-title">确认删除</div>
          <div class="modal-body">确定要删除 {{ deleteTarget.report_date }} 的日报吗？此操作不可撤销。</div>
          <div class="modal-footer">
            <button class="btn-ghost" @click="deleteTarget = null">取消</button>
            <button class="btn-danger" @click="handleDelete">删除</button>
          </div>
        </div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { dailyApi } from '@/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

const loading = ref(false)
const reports = ref([])
const filterMonth = ref(dayjs().format('YYYY-MM'))
const deleteTarget = ref(null)

const displayMonth = computed(() => dayjs(filterMonth.value + '-01').format('YYYY 年 M 月'))

const submittedCount = computed(() =>
  reports.value.filter(r => r.status === 'submitted').length
)

function changeMonth(delta) {
  filterMonth.value = dayjs(filterMonth.value + '-01').add(delta, 'month').format('YYYY-MM')
  loadReports()
}

function formatDay(date) {
  return dayjs(date).format('M/D')
}

function formatWeekday(date) {
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  return '周' + weekdays[dayjs(date).day()]
}

function formatTime(dateStr) {
  return dayjs(dateStr).format('MM-DD HH:mm')
}

function scrollToDate(date) {
  const el = document.getElementById(`report-row-${date}`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'center' })
    // Optional highlight effect
    el.style.backgroundColor = 'var(--color-primary-bg)'
    setTimeout(() => { el.style.backgroundColor = '' }, 1500)
  }
}

const calendarDays = computed(() => {
  const start = dayjs(filterMonth.value + '-01')
  const daysInMonth = start.daysInMonth()
  const startWeekday = start.day() === 0 ? 6 : start.day() - 1
  const today = dayjs().format('YYYY-MM-DD')

  const reportMap = {}
  reports.value.forEach(r => {
    reportMap[r.report_date] = r.status
  })

  const days = []
  for (let i = 0; i < startWeekday; i++) {
    days.push({ inMonth: false })
  }
  for (let d = 1; d <= daysInMonth; d++) {
    const date = start.date(d).format('YYYY-MM-DD')
    days.push({
      inMonth: true,
      dayNum: d,
      date,
      status: reportMap[date] || null,
      isToday: date === today,
      isFuture: date > today,
    })
  }
  const remaining = 7 - (days.length % 7)
  if (remaining < 7) {
    for (let i = 0; i < remaining; i++) {
      days.push({ inMonth: false })
    }
  }
  return days
})

function confirmDelete(row) {
  deleteTarget.value = row
}

async function handleDelete() {
  if (!deleteTarget.value) return
  const id = deleteTarget.value.id
  deleteTarget.value = null
  await dailyApi.delete(id)
  ElMessage.success('删除成功')
  loadReports()
}

async function loadReports() {
  loading.value = true
  try {
    const res = await dailyApi.listMy({ month: filterMonth.value })
    reports.value = res.items
  } finally {
    loading.value = false
  }
}

onMounted(loadReports)
</script>

<style scoped>
.daily-my {
  max-width: var(--content-max-width);
  margin: 0 auto;
  height: calc(100vh - 120px);
  display: flex;
  flex-direction: column;
}

.daily-my-content {
  display: flex;
  gap: var(--space-xl);
  flex: 1;
  min-height: 0;
}

.daily-my-sidebar {
  width: 320px;
  flex-shrink: 0;
}

.daily-my-main {
  flex: 1;
  min-width: 0;
  overflow-y: auto;
  padding-right: var(--space-md);
}

/* 隐藏滚动条但保留功能 */
.daily-my-main::-webkit-scrollbar {
  width: 6px;
}
.daily-my-main::-webkit-scrollbar-thumb {
  background: var(--color-border);
  border-radius: 3px;
}

/* ---- Header actions ---- */
.header-actions {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.month-picker {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  padding: var(--space-xs);
}

.month-arrow {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.month-arrow:hover {
  background: var(--color-surface-active);
  color: var(--color-text-primary);
}

.month-label {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  min-width: 100px;
  text-align: center;
  user-select: none;
}

.btn-write {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  background: var(--color-primary);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
  box-shadow: 0 2px 8px rgba(79, 70, 229, 0.25);
}

.btn-write:hover {
  background: var(--color-primary-dark);
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.35);
  transform: translateY(-1px);
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  background: var(--color-primary);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-primary:hover {
  background: var(--color-primary-dark);
}

/* ---- Calendar Heatmap ---- */
.calendar-heatmap {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-lg);
  padding: var(--space-md) var(--space-lg);
}

.calendar-heatmap__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-sm);
}

.calendar-heatmap__title {
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
}

.calendar-heatmap__legend {
  display: flex;
  gap: var(--space-xs);
  flex-wrap: wrap;
  justify-content: flex-end;
}

.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--color-text-secondary);
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: var(--radius-sm);
}

.legend-dot--submitted {
  background: #10b981;
}

.legend-dot--draft {
  background: #f59e0b;
}

.legend-dot--empty {
  background: var(--color-bg);
  border: 1px solid var(--color-border-light);
}

.calendar-grid {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.calendar-weekdays {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: var(--space-xs);
  margin-bottom: 2px;
}

.weekday-label {
  text-align: center;
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  font-weight: var(--font-medium);
}

.calendar-days {
  display: grid;
  grid-template-columns: repeat(7, 1fr);
  gap: 4px;
}

.calendar-day {
  height: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  border-radius: var(--radius-sm);
  transition: all var(--transition-fast);
  background: var(--color-bg);
  border: 1px solid var(--color-border-light);
  cursor: pointer;
  max-width: 100%;
}
.calendar-day:hover:not(.calendar-day--empty) {
  border-color: var(--color-primary);
  opacity: 0.9;
}

.calendar-day--empty {
  visibility: hidden;
}

.calendar-day--submitted {
  background: #10b981;
  border-color: #059669;
  color: #fff;
  font-weight: var(--font-medium);
}

.calendar-day--draft {
  background: #fef3c7;
  border-color: #f59e0b;
  color: #d97706;
  font-weight: var(--font-medium);
}

.calendar-day--today {
  box-shadow: 0 0 0 2px var(--color-primary);
  font-weight: var(--font-bold);
}

.calendar-day--future {
  color: var(--color-text-disabled);
  background: transparent;
  border-color: transparent;
}

/* ---- Report Table ---- */
.report-table-wrap {
  min-height: 200px;
}

.report-table {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  overflow: hidden;
}

.report-table__head {
  display: grid;
  grid-template-columns: 80px 1fr 80px 80px 100px;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  background: var(--color-bg);
  font-size: var(--text-xs);
  font-weight: var(--font-semibold);
  color: var(--color-text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.02em;
  border-bottom: 1px solid var(--color-border-light);
}

.report-table__row {
  display: grid;
  grid-template-columns: 80px 1fr 80px 80px 100px;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  align-items: center;
  cursor: pointer;
  transition: background var(--transition-fast);
  border-bottom: 1px solid var(--color-divider);
}

.report-table__row:last-child {
  border-bottom: none;
}

.report-table__row:hover {
  background: var(--color-surface-hover);
}

.col-date {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.date-main {
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
}

.date-weekday {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.col-items {
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
  min-width: 0;
}

.work-item-brief {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  min-width: 0;
}

.work-dot {
  width: 6px;
  height: 6px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.work-dot.is-done {
  background: var(--color-success);
}

.work-dot.is-wip {
  background: var(--color-warning);
}

.work-text {
  font-size: var(--text-sm);
  color: var(--color-text-regular);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;
}

.work-more {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  padding-left: 14px;
}

.col-status {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: flex-start;
  gap: 4px;
}

.submit-time {
  font-size: 11px;
  color: var(--color-text-placeholder);
}

.col-stats {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.stat-item {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.col-actions {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
}

.action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  border: none;
  background: transparent;
  border-radius: var(--radius-sm);
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
  font-size: var(--text-base);
}

.action-btn:hover {
  background: var(--color-surface-active);
  color: var(--color-primary);
}

.action-btn--danger:hover {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

/* ---- Modal ---- */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
}

.modal-card {
  background: var(--color-surface);
  border-radius: var(--radius-xl);
  padding: var(--space-2xl);
  width: 400px;
  max-width: 90vw;
  box-shadow: var(--shadow-xl);
}

.modal-title {
  font-size: var(--text-lg);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin-bottom: var(--space-md);
}

.modal-body {
  font-size: var(--text-base);
  color: var(--color-text-secondary);
  line-height: var(--leading-relaxed);
  margin-bottom: var(--space-2xl);
}

.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-sm);
}

.btn-ghost {
  padding: var(--space-sm) var(--space-lg);
  background: transparent;
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-ghost:hover {
  background: var(--color-surface-hover);
  color: var(--color-text-primary);
}

.btn-danger {
  padding: var(--space-sm) var(--space-lg);
  background: var(--color-danger);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-danger:hover {
  opacity: 0.9;
}
</style>
