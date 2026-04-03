<template>
  <div class="daily-list">
    <PageHeader title="全员日报" subtitle="查看团队成员的每日工作汇报">
      <div class="daily-list__filters">
        <el-select
          v-model="filterUser"
          filterable
          clearable
          placeholder="全部人员"
          style="width: 140px"
          @change="loadReports"
        >
          <el-option v-for="u in users" :key="u.id" :label="u.name" :value="u.id" />
        </el-select>

        <el-select
          v-model="filterTag"
          filterable
          clearable
          placeholder="全部标签"
          style="width: 140px"
          @change="loadReports"
        >
          <el-option-group v-for="g in groupedTags" :key="g.category_name" :label="g.category_name">
            <el-option v-for="t in g.tags" :key="t.id" :label="t.name" :value="t.id" />
          </el-option-group>
        </el-select>

        <!-- 日期范围选择 -->
        <el-select
          v-model="dateRangeType"
          style="width: 120px"
          @change="handleDateRangeChange"
        >
          <el-option label="今天" value="today" />
          <el-option label="昨天" value="yesterday" />
          <el-option label="近7天" value="last7days" />
          <el-option label="本周" value="thisWeek" />
          <el-option label="上周" value="lastWeek" />
          <el-option label="本月" value="thisMonth" />
          <el-option label="自定义" value="custom" />
        </el-select>

        <el-date-picker
          v-if="dateRangeType === 'custom'"
          v-model="customDateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          value-format="YYYY-MM-DD"
          style="width: 240px"
          @change="handleCustomDateChange"
        />

        <div class="daily-list__search">
          <el-icon class="daily-list__search-icon"><Search /></el-icon>
          <input
            v-model="keyword"
            class="daily-list__search-input"
            type="text"
            placeholder="搜索内容..."
            @keyup.enter="handleSearch"
          />
        </div>
        
        <button v-if="isLeader && submissionStatus?.not_submitted_count > 0" class="daily-list__btn-remind" @click="showReminderDialog = true">
          <el-icon><Bell /></el-icon>
          提醒 ({{ submissionStatus.not_submitted_count }})
        </button>
        
        <button class="daily-list__btn-write" @click="$router.push('/daily/write')">
          <el-icon><EditPen /></el-icon>
          写日报
        </button>
      </div>
    </PageHeader>
    
    <!-- 当前筛选范围提示 -->
    <div class="daily-list__date-hint">
      <el-icon><Calendar /></el-icon>
      <span>{{ dateRangeHint }}</span>
    </div>
    
    <!-- 提醒弹窗 -->
    <el-dialog v-model="showReminderDialog" title="发送日报提交提醒" width="500px">
      <div class="reminder-content">
        <p class="reminder-date">{{ startDate }} 未提交日报的成员：</p>
        <div class="reminder-users">
          <el-checkbox-group v-model="selectedRemindUsers">
            <el-checkbox
              v-for="u in submissionStatus?.not_submitted || []"
              :key="u.id"
              :label="u.id"
            >
              {{ u.name }}
            </el-checkbox>
          </el-checkbox-group>
        </div>
        <div class="reminder-actions">
          <el-button size="small" @click="selectAllUnsubmitted">全选</el-button>
        </div>
      </div>
      <template #footer>
        <el-button @click="showReminderDialog = false">取消</el-button>
        <el-button type="primary" :loading="sendingReminder" @click="sendReminder">
          发送提醒
        </el-button>
      </template>
    </el-dialog>

    <div class="daily-list__body" v-loading="loading">
      <template v-if="reports.length > 0">
        <div class="daily-list__grid">
          <ReportCard
            v-for="report in reports"
            :key="report.id"
            :report="report"
            @click="$router.push(`/daily/${report.id}`)"
            @like="handleLike(report)"
          />
        </div>

        <div class="daily-list__footer">
          <span class="daily-list__total">共 {{ total }} 条日报</span>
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

      <EmptyState v-else text="暂无日报数据">
        <template #action>
          <button class="daily-list__btn-write" @click="$router.push('/daily/write')">
            <el-icon><EditPen /></el-icon>
            写一篇日报
          </button>
        </template>
      </EmptyState>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { dailyApi, orgApi, tagApi, notificationApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { Bell, Calendar } from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import PageHeader from '@/components/PageHeader.vue'
import ReportCard from '@/components/ReportCard.vue'
import EmptyState from '@/components/EmptyState.vue'

dayjs.extend(isoWeek)

const userStore = useUserStore()
const loading = ref(false)
const reports = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = 20

// 日期筛选
const dateRangeType = ref('today')
const customDateRange = ref(null)
const startDate = ref(dayjs().format('YYYY-MM-DD'))
const endDate = ref(dayjs().format('YYYY-MM-DD'))

const keyword = ref('')
const filterUser = ref(null)
const filterTag = ref(null)

const users = ref([])
const groupedTags = ref([])

// 日期范围提示
const dateRangeHint = computed(() => {
  if (startDate.value === endDate.value) {
    return `${dayjs(startDate.value).format('YYYY年M月D日')} (${getDayOfWeek(startDate.value)})`
  }
  return `${dayjs(startDate.value).format('M月D日')} - ${dayjs(endDate.value).format('M月D日')}，共 ${dayjs(endDate.value).diff(startDate.value, 'day') + 1} 天`
})

function getDayOfWeek(date) {
  const weekdays = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
  return weekdays[dayjs(date).day()]
}

function handleDateRangeChange() {
  const today = dayjs()
  switch (dateRangeType.value) {
    case 'today':
      startDate.value = today.format('YYYY-MM-DD')
      endDate.value = today.format('YYYY-MM-DD')
      break
    case 'yesterday':
      startDate.value = today.subtract(1, 'day').format('YYYY-MM-DD')
      endDate.value = today.subtract(1, 'day').format('YYYY-MM-DD')
      break
    case 'last7days':
      startDate.value = today.subtract(6, 'day').format('YYYY-MM-DD')
      endDate.value = today.format('YYYY-MM-DD')
      break
    case 'thisWeek':
      startDate.value = today.startOf('isoWeek').format('YYYY-MM-DD')
      endDate.value = today.format('YYYY-MM-DD')
      break
    case 'lastWeek':
      const lastWeekStart = today.subtract(1, 'week').startOf('isoWeek')
      startDate.value = lastWeekStart.format('YYYY-MM-DD')
      endDate.value = lastWeekStart.endOf('isoWeek').format('YYYY-MM-DD')
      break
    case 'thisMonth':
      startDate.value = today.startOf('month').format('YYYY-MM-DD')
      endDate.value = today.format('YYYY-MM-DD')
      break
    case 'custom':
      // 自定义模式，等待用户选择日期范围
      return
  }
  page.value = 1
  loadReports()
  loadSubmissionStatus()
}

function handleCustomDateChange() {
  if (customDateRange.value && customDateRange.value.length === 2) {
    startDate.value = customDateRange.value[0]
    endDate.value = customDateRange.value[1]
    page.value = 1
    loadReports()
  }
}

// 提醒相关
const isLeader = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager' || role === 'admin'
})
const submissionStatus = ref(null)
const showReminderDialog = ref(false)
const selectedRemindUsers = ref([])
const sendingReminder = ref(false)

async function loadOptions() {
  try {
    const [usersRes, tagsRes] = await Promise.all([
      orgApi.listUsers(),
      tagApi.listGrouped()
    ])
    users.value = usersRes
    groupedTags.value = tagsRes
  } catch (err) {
    console.error('Failed to load options', err)
  }
}

async function loadSubmissionStatus() {
  // 只有单日筛选时才加载提交状态
  if (!isLeader.value || startDate.value !== endDate.value) {
    submissionStatus.value = null
    return
  }
  try {
    submissionStatus.value = await dailyApi.getSubmissionStatus({ report_date: startDate.value })
  } catch {
    submissionStatus.value = null
  }
}

async function loadReports() {
  loading.value = true
  try {
    const params = { page: page.value, page_size: pageSize }
    // 支持日期范围查询
    if (startDate.value === endDate.value) {
      params.report_date = startDate.value
    } else {
      params.start_date = startDate.value
      params.end_date = endDate.value
    }
    if (filterUser.value) params.user_id = filterUser.value
    if (filterTag.value) params.tag_id = filterTag.value
    if (keyword.value.trim()) params.keyword = keyword.value.trim()
    const res = await dailyApi.list(params)
    reports.value = res.items
    total.value = res.total
  } finally {
    loading.value = false
  }
}

function handleSearch() {
  page.value = 1
  loadReports()
}

async function handleLike(report) {
  const res = await dailyApi.toggleLike(report.id)
  report.is_liked = res.liked
  report.like_count += res.liked ? 1 : -1
}

function selectAllUnsubmitted() {
  selectedRemindUsers.value = (submissionStatus.value?.not_submitted || []).map(u => u.id)
}

async function sendReminder() {
  if (selectedRemindUsers.value.length === 0) {
    ElMessage.warning('请选择要提醒的成员')
    return
  }
  sendingReminder.value = true
  try {
    const res = await notificationApi.sendReminder({
      user_ids: selectedRemindUsers.value,
      report_date: startDate.value,
    })
    ElMessage.success(res.message)
    showReminderDialog.value = false
    selectedRemindUsers.value = []
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '发送失败')
  } finally {
    sendingReminder.value = false
  }
}

onMounted(() => {
  loadOptions()
  loadReports()
  loadSubmissionStatus()
})
</script>

<style scoped>
.daily-list {
  max-width: var(--content-max-width);
  margin: 0 auto;
}

.daily-list__filters {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-md);
}

.daily-list__search {
  position: relative;
  display: flex;
  align-items: center;
}

.daily-list__search-icon {
  position: absolute;
  left: var(--space-md);
  color: var(--color-text-placeholder);
  font-size: var(--text-base);
  pointer-events: none;
}

.daily-list__search-input {
  height: 36px;
  width: 200px;
  padding: 0 var(--space-md) 0 var(--space-3xl);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  background: var(--color-surface);
  font-size: var(--text-sm);
  color: var(--color-text-primary);
  outline: none;
  transition: all var(--transition-fast);
}

.daily-list__search-input::placeholder {
  color: var(--color-text-placeholder);
}

.daily-list__search-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-bg);
}

.daily-list__btn-write {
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

.daily-list__btn-write:hover {
  background: var(--color-primary-dark);
}

.daily-list__body {
  min-height: 300px;
}

.daily-list__grid {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

.daily-list__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--space-2xl);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.daily-list__total {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.daily-list__btn-remind {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  height: 36px;
  padding: 0 var(--space-lg);
  background: var(--color-warning-bg);
  color: var(--color-warning);
  border: 1px solid var(--color-warning);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.daily-list__btn-remind:hover {
  background: var(--color-warning);
  color: #fff;
}

.reminder-content {
  padding: var(--space-md) 0;
}

.reminder-date {
  margin-bottom: var(--space-md);
  color: var(--color-text-secondary);
}

.reminder-users {
  max-height: 300px;
  overflow-y: auto;
  padding: var(--space-md);
  background: var(--color-bg);
  border-radius: var(--radius-md);
}

.reminder-users .el-checkbox {
  display: block;
  margin-bottom: var(--space-sm);
}

.reminder-actions {
  margin-top: var(--space-md);
}

/* 日期提示 */
.daily-list__date-hint {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  margin-bottom: var(--space-lg);
  background: var(--color-primary-bg);
  border: 1px solid rgba(79, 70, 229, 0.15);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--color-primary);
}

.daily-list__date-hint .el-icon {
  font-size: var(--text-base);
}
</style>
