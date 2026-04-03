<template>
  <div class="work-timeline">
    <PageHeader title="工作追踪" subtitle="按标签或任务查看工作持续输出">
      <div class="header-actions">
        <el-select v-model="trackType" placeholder="追踪类型" @change="handleTypeChange">
          <el-option label="按标签追踪" value="tag" />
          <el-option label="按任务追踪" value="task" />
        </el-select>
        <el-select
          v-if="trackType === 'tag'"
          v-model="selectedTagId"
          placeholder="选择标签"
          filterable
          @change="loadTimeline"
        >
          <el-option
            v-for="tag in tags"
            :key="tag.tag_id"
            :label="tag.tag_name"
            :value="tag.tag_id"
          >
            <span>{{ tag.tag_name }}</span>
            <span class="option-hours">{{ tag.total_hours }}h</span>
          </el-option>
        </el-select>
        <el-select
          v-else
          v-model="selectedTaskId"
          placeholder="选择任务"
          filterable
          @change="loadTimeline"
        >
          <el-option
            v-for="task in tasks"
            :key="task.id"
            :label="task.title"
            :value="task.id"
          />
        </el-select>
      </div>
    </PageHeader>

    <div v-loading="loading" class="timeline-content">
      <template v-if="timelineData">
        <!-- 概览卡片 -->
        <div class="overview-cards">
          <div class="overview-card">
            <div class="overview-card__icon">
              <el-icon><Timer /></el-icon>
            </div>
            <div class="overview-card__data">
              <span class="overview-card__value">{{ timelineData.total_hours }}h</span>
              <span class="overview-card__label">累计耗时</span>
            </div>
          </div>
          <div class="overview-card">
            <div class="overview-card__icon overview-card__icon--success">
              <el-icon><Calendar /></el-icon>
            </div>
            <div class="overview-card__data">
              <span class="overview-card__value">{{ timelineData.work_days }}d</span>
              <span class="overview-card__label">投入天数</span>
            </div>
          </div>
          <div class="overview-card">
            <div class="overview-card__icon overview-card__icon--info">
              <el-icon><User /></el-icon>
            </div>
            <div class="overview-card__data">
              <span class="overview-card__value">{{ timelineData.participant_count }}</span>
              <span class="overview-card__label">参与人数</span>
            </div>
          </div>
        </div>

        <!-- 参与人员 -->
        <div v-if="timelineData.participants?.length" class="participants-section">
          <h3 class="section-title">参与人员</h3>
          <div class="participants-list">
            <div v-for="p in timelineData.participants" :key="p.user_id" class="participant-card">
              <div class="participant-avatar">{{ p.user_name?.[0] }}</div>
              <div class="participant-info">
                <span class="participant-name">{{ p.user_name }}</span>
                <span class="participant-stats">{{ p.work_days }}天 · {{ p.total_hours }}h</span>
              </div>
              <div class="participant-range">
                {{ formatDate(p.first_date) }} - {{ formatDate(p.last_date) }}
              </div>
            </div>
          </div>
        </div>

        <!-- 时间线 -->
        <div class="timeline-section">
          <h3 class="section-title">工作时间线</h3>
          <div class="timeline">
            <div v-for="(group, dateStr) in groupedTimeline" :key="dateStr" class="timeline-group">
              <div class="timeline-date">
                <span class="timeline-date__day">{{ formatDay(dateStr) }}</span>
                <span class="timeline-date__weekday">{{ formatWeekday(dateStr) }}</span>
              </div>
              <div class="timeline-items">
                <div v-for="(item, idx) in group" :key="idx" class="timeline-item">
                  <div class="timeline-item__user">{{ item.user_name }}</div>
                  <div class="timeline-item__content">{{ item.content }}</div>
                  <div class="timeline-item__meta">
                    <span v-if="item.hours" class="timeline-item__hours">{{ item.hours }}h</span>
                    <span class="timeline-item__status" :class="item.status">
                      {{ item.status === 'completed' ? '已完成' : '进行中' }}
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          <EmptyState v-if="Object.keys(groupedTimeline).length === 0" message="暂无时间线数据" />
        </div>
      </template>
      <EmptyState v-else-if="!loading" message="请选择要追踪的标签或任务" />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { analysisApi, taskApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Timer, Calendar, User } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import dayjs from 'dayjs'

const loading = ref(false)
const trackType = ref('tag')
const selectedTagId = ref(null)
const selectedTaskId = ref(null)
const tags = ref([])
const tasks = ref([])
const timelineData = ref(null)

const formatDate = (d) => d ? dayjs(d).format('MM-DD') : ''
const formatDay = (d) => dayjs(d).format('MM-DD')
const formatWeekday = (d) => ['周日', '周一', '周二', '周三', '周四', '周五', '周六'][dayjs(d).day()]

const groupedTimeline = computed(() => {
  if (!timelineData.value?.timeline) return {}
  const grouped = {}
  for (const item of timelineData.value.timeline) {
    const dateKey = item.date
    if (!grouped[dateKey]) grouped[dateKey] = []
    grouped[dateKey].push(item)
  }
  return grouped
})

function handleTypeChange() {
  timelineData.value = null
  selectedTagId.value = null
  selectedTaskId.value = null
}

async function loadTags() {
  try {
    const res = await analysisApi.tasks()
    tags.value = res.items || []
  } catch {}
}

async function loadTasks() {
  try {
    tasks.value = await taskApi.list({ include_done: true })
  } catch {}
}

async function loadTimeline() {
  if (trackType.value === 'tag' && !selectedTagId.value) return
  if (trackType.value === 'task' && !selectedTaskId.value) return
  
  loading.value = true
  try {
    if (trackType.value === 'tag') {
      timelineData.value = await analysisApi.taskDetail(selectedTagId.value)
    } else {
      // 任务时间线需要从任务详情中获取
      const task = await taskApi.get(selectedTaskId.value)
      // 模拟时间线数据结构
      timelineData.value = {
        total_hours: task.actual_hours || 0,
        work_days: 0,
        participant_count: 1,
        participants: task.assignee_name ? [{
          user_id: task.assignee_id,
          user_name: task.assignee_name,
          work_days: 0,
          total_hours: task.actual_hours || 0,
        }] : [],
        timeline: [],
      }
    }
  } catch (err) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadTags()
  loadTasks()
})
</script>

<style scoped>
.work-timeline {
  padding: 0 0 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.option-hours {
  float: right;
  color: var(--text-tertiary);
  font-size: 12px;
}

.timeline-content {
  min-height: 400px;
}

/* 概览卡片 */
.overview-cards {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
  margin-bottom: 24px;
}

.overview-card {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: var(--shadow-sm);
}

.overview-card__icon {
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

.overview-card__icon--success {
  background: rgba(34, 197, 94, 0.1);
  color: #22c55e;
}

.overview-card__icon--info {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}

.overview-card__data {
  display: flex;
  flex-direction: column;
}

.overview-card__value {
  font-size: 28px;
  font-weight: 700;
}

.overview-card__label {
  font-size: 12px;
  color: var(--text-secondary);
}

/* 参与人员 */
.section-title {
  font-size: 16px;
  font-weight: 600;
  margin: 0 0 16px;
}

.participants-section {
  margin-bottom: 24px;
}

.participants-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 12px;
}

.participant-card {
  background: var(--bg-card);
  border-radius: 10px;
  padding: 14px;
  display: flex;
  align-items: center;
  gap: 12px;
  box-shadow: var(--shadow-sm);
}

.participant-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--color-primary), var(--color-primary-dark));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
}

.participant-info {
  flex: 1;
  min-width: 0;
}

.participant-name {
  display: block;
  font-weight: 500;
  font-size: 14px;
}

.participant-stats {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
}

.participant-range {
  font-size: 11px;
  color: var(--text-tertiary);
}

/* 时间线 */
.timeline-section {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 20px;
}

.timeline {
  display: flex;
  flex-direction: column;
}

.timeline-group {
  display: flex;
  gap: 20px;
  padding: 16px 0;
  border-bottom: 1px solid var(--border-light);
}

.timeline-group:last-child {
  border-bottom: none;
}

.timeline-date {
  width: 70px;
  flex-shrink: 0;
  text-align: right;
}

.timeline-date__day {
  display: block;
  font-weight: 600;
  font-size: 14px;
}

.timeline-date__weekday {
  display: block;
  font-size: 12px;
  color: var(--text-secondary);
}

.timeline-items {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.timeline-item {
  background: var(--bg-secondary);
  border-radius: 8px;
  padding: 12px;
}

.timeline-item__user {
  font-weight: 500;
  font-size: 13px;
  margin-bottom: 4px;
  color: var(--color-primary);
}

.timeline-item__content {
  font-size: 14px;
  line-height: 1.5;
  margin-bottom: 8px;
}

.timeline-item__meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
}

.timeline-item__hours {
  color: var(--text-secondary);
}

.timeline-item__status {
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
}

.timeline-item__status.completed {
  background: rgba(34, 197, 94, 0.1);
  color: #22c55e;
}

.timeline-item__status.in_progress {
  background: rgba(59, 130, 246, 0.1);
  color: #3b82f6;
}
</style>
