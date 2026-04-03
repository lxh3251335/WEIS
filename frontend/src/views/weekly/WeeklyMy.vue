<template>
  <div class="weekly-my">
    <PageHeader title="我的周报" :subtitle="`${filterYear} 年共提交 ${submittedCount} 篇`">
      <div class="header-actions">
        <div class="year-picker">
          <button class="year-arrow" @click="changeYear(-1)">
            <el-icon><ArrowLeft /></el-icon>
          </button>
          <span class="year-label">{{ filterYear }} 年</span>
          <button class="year-arrow" @click="changeYear(1)">
            <el-icon><ArrowRight /></el-icon>
          </button>
        </div>
        <button class="btn-primary" @click="$router.push('/weekly/write')">
          <el-icon><EditPen /></el-icon>
          <span>写周报</span>
        </button>
      </div>
    </PageHeader>

    <div class="report-table-wrap" v-loading="loading">
      <template v-if="reports.length">
        <div class="report-table">
          <div class="report-table__head">
            <span class="col-week">周次</span>
            <span class="col-range">日期范围</span>
            <span class="col-summary">工作总结</span>
            <span class="col-status">状态</span>
            <span class="col-actions">操作</span>
          </div>
          <div
            v-for="row in reports"
            :key="row.id"
            class="report-table__row"
            @click="$router.push(`/weekly/${row.id}`)"
          >
            <span class="col-week">
              <span class="week-num">第 {{ row.week_number }} 周</span>
            </span>
            <span class="col-range">
              <span class="range-text">{{ formatDateRange(row) }}</span>
            </span>
            <span class="col-summary">
              <span class="summary-text">{{ row.summary || '暂无总结' }}</span>
            </span>
            <span class="col-status">
              <TagBadge
                :label="row.status === 'submitted' ? '已提交' : '草稿'"
                :variant="row.status === 'submitted' ? 'success' : 'warning'"
                dot
              />
            </span>
            <span class="col-actions" @click.stop>
              <button class="action-btn" @click="$router.push(`/weekly/${row.id}`)" title="查看">
                <el-icon><View /></el-icon>
              </button>
              <button
                v-if="row.status === 'draft'"
                class="action-btn"
                @click="$router.push(`/weekly/write?id=${row.id}`)"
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

      <EmptyState v-else-if="!loading" text="本年还没有周报记录">
        <template #action>
          <button class="btn-primary" @click="$router.push('/weekly/write')">
            <el-icon><EditPen /></el-icon>
            <span>写一篇周报</span>
          </button>
        </template>
      </EmptyState>
    </div>

    <Teleport to="body">
      <div v-if="deleteTarget" class="modal-overlay" @click.self="deleteTarget = null">
        <div class="modal-card">
          <div class="modal-title">确认删除</div>
          <div class="modal-body">确定要删除第 {{ deleteTarget.week_number }} 周的周报吗？此操作不可撤销。</div>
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
import { weeklyApi } from '@/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import PageHeader from '@/components/PageHeader.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

dayjs.extend(isoWeek)

const loading = ref(false)
const reports = ref([])
const filterYear = ref(dayjs().format('YYYY'))
const deleteTarget = ref(null)

const submittedCount = computed(() =>
  reports.value.filter(r => r.status === 'submitted').length
)

function changeYear(delta) {
  filterYear.value = String(Number(filterYear.value) + delta)
  loadReports()
}

function formatDateRange(row) {
  if (row.start_date && row.end_date) {
    return `${dayjs(row.start_date).format('M/D')} - ${dayjs(row.end_date).format('M/D')}`
  }
  const start = dayjs().year(row.year).isoWeek(row.week_number).startOf('isoWeek')
  const end = start.endOf('isoWeek')
  return `${start.format('M/D')} - ${end.format('M/D')}`
}

function confirmDelete(row) {
  deleteTarget.value = row
}

async function handleDelete() {
  if (!deleteTarget.value) return
  const id = deleteTarget.value.id
  deleteTarget.value = null
  await weeklyApi.delete(id)
  ElMessage.success('删除成功')
  loadReports()
}

async function loadReports() {
  loading.value = true
  try {
    const res = await weeklyApi.listMy({ year: filterYear.value })
    reports.value = res.items
  } finally {
    loading.value = false
  }
}

onMounted(loadReports)
</script>

<style scoped>
.weekly-my {
  max-width: var(--content-max-width);
  margin: 0 auto;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.year-picker {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  padding: var(--space-xs);
}

.year-arrow {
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

.year-arrow:hover {
  background: var(--color-surface-active);
  color: var(--color-text-primary);
}

.year-label {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  min-width: 80px;
  text-align: center;
  user-select: none;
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
  grid-template-columns: 100px 140px 1fr 100px 120px;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-xl);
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
  grid-template-columns: 100px 140px 1fr 100px 120px;
  gap: var(--space-sm);
  padding: var(--space-lg) var(--space-xl);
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

.week-num {
  font-size: var(--text-sm);
  font-weight: var(--font-semibold);
  color: var(--color-primary);
}

.range-text {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.summary-text {
  font-size: var(--text-sm);
  color: var(--color-text-regular);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  display: block;
  min-width: 0;
}

.col-status {
  display: flex;
  align-items: center;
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
