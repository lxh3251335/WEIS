<template>
  <div class="daily-summary">
    <PageHeader title="员工日报汇总" subtitle="查看员工近期工作内容">
      <div class="header-actions">
        <el-select v-model="selectedUserId" placeholder="选择员工" filterable @change="loadSummary">
          <el-option
            v-for="u in users"
            :key="u.id"
            :label="u.name"
            :value="u.id"
          />
        </el-select>
        <el-date-picker
          v-model="dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          :shortcuts="shortcuts"
          @change="loadSummary"
        />
      </div>
    </PageHeader>

    <div v-loading="loading" class="summary-content">
      <template v-if="summaryData">
        <!-- 统计卡片 -->
        <div class="stats-row">
          <div class="stat-card">
            <div class="stat-card__icon">
              <el-icon><Document /></el-icon>
            </div>
            <div class="stat-card__info">
              <span class="stat-card__value">{{ summaryData.report_count }}</span>
              <span class="stat-card__label">日报数量</span>
            </div>
          </div>
          <div class="stat-card">
            <div class="stat-card__icon stat-card__icon--success">
              <el-icon><Check /></el-icon>
            </div>
            <div class="stat-card__info">
              <span class="stat-card__value">{{ summaryData.completed_items }}</span>
              <span class="stat-card__label">完成项目</span>
            </div>
          </div>
          <div class="stat-card">
            <div class="stat-card__icon stat-card__icon--warning">
              <el-icon><Timer /></el-icon>
            </div>
            <div class="stat-card__info">
              <span class="stat-card__value">{{ summaryData.total_hours }}h</span>
              <span class="stat-card__label">累计耗时</span>
            </div>
          </div>
          <div class="stat-card">
            <div class="stat-card__icon stat-card__icon--info">
              <el-icon><PriceTag /></el-icon>
            </div>
            <div class="stat-card__info">
              <div class="top-tags">
                <span v-for="tag in summaryData.top_tags" :key="tag.name" class="top-tag">
                  {{ tag.name }} ({{ tag.count }})
                </span>
              </div>
              <span class="stat-card__label">工作标签</span>
            </div>
          </div>
        </div>

        <!-- 日报时间线 -->
        <div class="timeline-section">
          <h3 class="section-title">日报详情</h3>
          <div class="timeline">
            <div v-for="report in summaryData.reports" :key="report.id" class="timeline-item">
              <div class="timeline-item__date">
                <span class="date-day">{{ formatDay(report.report_date) }}</span>
                <span class="date-weekday">{{ formatWeekday(report.report_date) }}</span>
              </div>
              <div class="timeline-item__line">
                <div class="timeline-dot" />
              </div>
              <div class="timeline-item__content">
                <div class="report-card">
                  <div class="report-card__header">
                    <span class="report-card__status" :class="report.status">
                      {{ report.status === 'submitted' ? '已提交' : '草稿' }}
                    </span>
                    <span class="report-card__time">
                      {{ report.submitted_at ? formatTime(report.submitted_at) : '' }}
                    </span>
                  </div>
                  <div class="report-card__items">
                    <div v-for="item in report.items" :key="item.id" class="work-item">
                      <div class="work-item__status" :class="{ done: item.progress >= 100 }">
                        <el-icon v-if="item.progress >= 100"><Check /></el-icon>
                        <span v-else>{{ item.progress }}%</span>
                      </div>
                      <div class="work-item__content">
                        <span class="work-item__text">{{ item.content }}</span>
                        <span v-if="item.tag_name" class="work-item__tag">{{ item.tag_name }}</span>
                      </div>
                      <span v-if="item.hours" class="work-item__hours">{{ item.hours }}h</span>
                    </div>
                  </div>
                  <div v-if="report.plan_priority || report.plan_regular" class="report-card__plan">
                    <span class="plan-label">明日计划:</span>
                    <span v-if="report.plan_priority" class="plan-item plan-item--priority">
                      {{ report.plan_priority }}
                    </span>
                    <span v-if="report.plan_regular" class="plan-item">
                      {{ report.plan_regular }}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <EmptyState v-if="!summaryData.reports.length" message="该时间段内没有日报" />
        </div>
      </template>
      <EmptyState v-else-if="permissionError" message="需要组长及以上权限才能查看员工日报汇总" />
      <EmptyState v-else-if="!loading" message="请选择员工查看日报汇总" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { dailyApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { Document, Check, Timer, PriceTag } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import dayjs from 'dayjs'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const users = ref([])
const selectedUserId = ref(null)
const dateRange = ref([])
const summaryData = ref(null)
const permissionError = ref(false)

const isLeaderOrAbove = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager' || role === 'admin'
})

const shortcuts = [
  { text: '本周', value: () => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - start.getDay() + 1)
    return [start, end]
  }},
  { text: '上周', value: () => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - start.getDay() - 6)
    end.setDate(end.getDate() - end.getDay())
    return [start, end]
  }},
  { text: '本月', value: () => {
    const end = new Date()
    const start = new Date(end.getFullYear(), end.getMonth(), 1)
    return [start, end]
  }},
  { text: '最近7天', value: () => {
    const end = new Date()
    const start = new Date()
    start.setDate(start.getDate() - 6)
    return [start, end]
  }},
]

const formatDay = (d) => dayjs(d).format('MM-DD')
const formatWeekday = (d) => ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][dayjs(d).day()]
const formatTime = (t) => dayjs(t).format('HH:mm')

async function loadUsers() {
  try {
    // 使用权限过滤后的用户列表
    users.value = await dailyApi.getVisibleUsers()
    permissionError.value = false
  } catch (err) {
    if (err.response?.status === 403) {
      permissionError.value = true
      ElMessage.warning('需要组长及以上权限才能查看员工日报汇总')
    }
  }
}

async function loadSummary() {
  if (!selectedUserId.value) return
  
  loading.value = true
  try {
    const params = {}
    if (dateRange.value?.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    summaryData.value = await dailyApi.getUserSummary(selectedUserId.value, params)
  } catch (err) {
    if (err.response?.status === 403) {
      ElMessage.error('无权查看该用户的日报')
    } else {
      ElMessage.error('加载失败')
    }
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  // 权限检查
  if (!isLeaderOrAbove.value) {
    permissionError.value = true
    return
  }
  loadUsers()
  // 默认选择本周
  const end = new Date()
  const start = new Date()
  start.setDate(start.getDate() - 6)
  dateRange.value = [dayjs(start).format('YYYY-MM-DD'), dayjs(end).format('YYYY-MM-DD')]
})
</script>

<style scoped>
.daily-summary {
  padding: 0 0 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.summary-content {
  min-height: 400px;
}

/* 统计卡片 */
.stats-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 16px;
  margin-bottom: 24px;
}

.stat-card {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: var(--shadow-sm);
}

.stat-card__icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  background: rgba(var(--color-primary-rgb), 0.1);
  color: var(--color-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.stat-card__icon--success {
  background: rgba(34, 197, 94, 0.1);
  color: #22c55e;
}

.stat-card__icon--warning {
  background: rgba(245, 158, 11, 0.1);
  color: #f59e0b;
}

.stat-card__icon--info {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.stat-card__info {
  display: flex;
  flex-direction: column;
}

.stat-card__value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}

.stat-card__label {
  font-size: 12px;
  color: var(--text-secondary);
  margin-top: 4px;
}

.top-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

.top-tag {
  font-size: 11px;
  background: var(--bg-tertiary);
  padding: 2px 6px;
  border-radius: 4px;
  color: var(--text-secondary);
}

/* 时间线 */
.section-title {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 16px;
}

.timeline {
  display: flex;
  flex-direction: column;
}

.timeline-item {
  display: flex;
  gap: 16px;
}

.timeline-item__date {
  width: 60px;
  text-align: right;
  flex-shrink: 0;
  padding-top: 4px;
}

.date-day {
  display: block;
  font-weight: 600;
  font-size: 14px;
}

.date-weekday {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
}

.timeline-item__line {
  width: 20px;
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
}

.timeline-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--color-primary);
  margin-top: 6px;
}

.timeline-item__line::after {
  content: '';
  flex: 1;
  width: 2px;
  background: var(--border-light);
  margin-top: 4px;
}

.timeline-item:last-child .timeline-item__line::after {
  display: none;
}

.timeline-item__content {
  flex: 1;
  padding-bottom: 24px;
}

/* 日报卡片 */
.report-card {
  background: var(--bg-card);
  border-radius: 10px;
  padding: 16px;
  box-shadow: var(--shadow-sm);
}

.report-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.report-card__status {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 4px;
  background: var(--color-success);
  color: #fff;
}

.report-card__status.draft {
  background: var(--color-warning);
}

.report-card__time {
  font-size: 12px;
  color: var(--text-tertiary);
}

.report-card__items {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.work-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px;
  background: var(--bg-secondary);
  border-radius: 6px;
}

.work-item__status {
  width: 28px;
  height: 20px;
  border-radius: 4px;
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  font-size: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.work-item__status.done {
  background: var(--color-success);
  color: #fff;
}

.work-item__content {
  flex: 1;
  min-width: 0;
}

.work-item__text {
  font-size: 13px;
  line-height: 1.5;
}

.work-item__tag {
  display: inline-block;
  margin-left: 6px;
  font-size: 11px;
  padding: 1px 6px;
  background: rgba(var(--color-primary-rgb), 0.1);
  color: var(--color-primary);
  border-radius: 4px;
}

.work-item__hours {
  font-size: 12px;
  color: var(--text-tertiary);
  flex-shrink: 0;
}

.report-card__plan {
  margin-top: 12px;
  padding-top: 12px;
  border-top: 1px dashed var(--border-light);
  font-size: 12px;
}

.plan-label {
  color: var(--text-secondary);
  margin-right: 8px;
}

.plan-item {
  display: inline-block;
  padding: 2px 6px;
  background: var(--bg-tertiary);
  border-radius: 4px;
  margin-right: 6px;
}

.plan-item--priority {
  background: rgba(239, 68, 68, 0.1);
  color: #ef4444;
}
</style>
