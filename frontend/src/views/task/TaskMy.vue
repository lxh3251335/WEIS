<template>
  <div class="task-my">
    <PageHeader title="我的任务" subtitle="查看和管理分配给我的任务">
      <div class="header-actions">
        <el-checkbox v-model="includeCreated" @change="loadTasks">
          包含我创建的
        </el-checkbox>
        <el-checkbox v-model="includeDone" @change="loadTasks">
          显示已完成
        </el-checkbox>
        <router-link to="/tasks" class="header-btn header-btn--primary">
          <el-icon><Grid /></el-icon>
          看板视图
        </router-link>
      </div>
    </PageHeader>

    <!-- 我负责的主任务 -->
    <div v-if="ownedTasks.length > 0" class="task-section">
      <div class="section-header">
        <h3 class="section-title">
          <el-icon><Folder /></el-icon>
          我负责的主任务
        </h3>
        <span class="section-count">{{ ownedTasks.length }}</span>
      </div>
      <div class="task-list task-list--owned">
        <div
          v-for="task in ownedTasks"
          :key="task.id"
          class="task-item task-item--parent"
          :class="{ 'task-item--done': task.status === 'done' }"
          @click="goToKanban"
        >
          <div class="task-item__content">
            <div class="task-item__header">
              <el-icon class="parent-icon"><Folder /></el-icon>
              <span class="task-item__priority" :class="`priority--${task.priority}`">
                {{ priorityLabel(task.priority) }}
              </span>
              <h4 class="task-item__title">{{ task.title }}</h4>
              <span v-if="task.subtask_count > 0" class="task-item__subtask-info">
                {{ task.completed_subtask_count }}/{{ task.subtask_count }} 子任务
              </span>
            </div>
            <div class="task-item__meta">
              <span v-if="task.due_date" class="task-item__due" :class="{ overdue: isOverdue(task) }">
                <el-icon><Calendar /></el-icon>
                {{ task.due_date }}
              </span>
              <div class="task-item__progress-bar">
                <div class="progress-bar-mini">
                  <div class="progress-bar-mini__fill" :style="{ width: task.progress + '%' }"></div>
                </div>
                <span>{{ task.progress }}%</span>
              </div>
            </div>
          </div>
          <div class="task-item__status">
            <TagBadge :label="statusLabel(task.status)" :variant="statusVariant(task.status)" />
          </div>
        </div>
      </div>
    </div>

    <!-- 分配给我的子任务 -->
    <div class="task-section">
      <div class="section-header">
        <h3 class="section-title">
          <el-icon><Finished /></el-icon>
          分配给我的任务
        </h3>
        <span class="section-count">{{ assignedTasks.length }}</span>
      </div>
      <div v-loading="loading" class="task-list">
        <template v-if="assignedTasks.length">
          <div
            v-for="task in assignedTasks"
            :key="task.id"
            class="task-item"
            :class="{ 'task-item--done': task.status === 'done', 'task-item--subtask': task.parent_id }"
            @click="goToKanban"
          >
            <div class="task-item__check">
              <el-checkbox
                :model-value="task.status === 'done'"
                @change="toggleDone(task)"
                @click.stop
              />
            </div>
            <div class="task-item__content">
              <div class="task-item__header">
                <span v-if="task.parent_id" class="subtask-indicator">子任务</span>
                <span class="task-item__priority" :class="`priority--${task.priority}`">
                  {{ priorityLabel(task.priority) }}
                </span>
                <h4 class="task-item__title">{{ task.title }}</h4>
              </div>
              <div class="task-item__meta">
                <span v-if="task.due_date" class="task-item__due" :class="{ overdue: isOverdue(task) }">
                  <el-icon><Calendar /></el-icon>
                  {{ task.due_date }}
                </span>
                <span class="task-item__progress">
                  进度: {{ task.progress }}%
                </span>
                <span v-for="tag in (task.tags || []).slice(0, 3)" :key="tag" class="task-tag">
                  {{ tag }}
                </span>
              </div>
            </div>
            <div class="task-item__status">
              <TagBadge :label="statusLabel(task.status)" :variant="statusVariant(task.status)" />
            </div>
          </div>
        </template>
        <EmptyState v-else message="暂无分配给我的任务" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { taskApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Calendar, Grid, Folder, Finished } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'
import dayjs from 'dayjs'

const router = useRouter()
const loading = ref(false)
const tasks = ref([])
const includeCreated = ref(false)
const includeDone = ref(false)

const priorityLabels = { low: '低', medium: '中', high: '高', urgent: '紧急' }
const priorityLabel = (p) => priorityLabels[p] || p

const statusLabels = { todo: '待办', in_progress: '进行中', blocked: '阻塞', done: '已完成' }
const statusLabel = (s) => statusLabels[s] || s
const statusVariant = (s) => ({ todo: 'info', in_progress: 'primary', blocked: 'warning', done: 'success' }[s] || 'info')

const isOverdue = (task) => {
  if (!task.due_date || task.status === 'done') return false
  return dayjs(task.due_date).isBefore(dayjs(), 'day')
}

const ownedTasks = computed(() => tasks.value.filter(t => t.is_parent && t.owner_id))
const assignedTasks = computed(() => tasks.value.filter(t => t.assignee_id && (!t.is_parent || !t.owner_id)))

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await taskApi.listMy({
      include_created: includeCreated.value,
      include_owned: true,
      include_done: includeDone.value,
    })
  } catch (err) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

async function toggleDone(task) {
  const newStatus = task.status === 'done' ? 'todo' : 'done'
  try {
    await taskApi.updateStatus(task.id, newStatus)
    task.status = newStatus
    if (newStatus === 'done') task.progress = 100
    ElMessage.success(newStatus === 'done' ? '已完成' : '已恢复')
    loadTasks()
  } catch (err) {
    ElMessage.error('操作失败')
  }
}

function goToKanban() {
  router.push('/tasks')
}

onMounted(loadTasks)
</script>

<style scoped>
.task-my {
  padding: 0 0 24px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 16px;
}

.header-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  text-decoration: none;
  color: var(--text-primary);
  background: var(--bg-secondary);
  transition: background 0.2s;
}

.header-btn:hover {
  background: var(--bg-tertiary);
}

.header-btn--primary {
  background: var(--color-primary);
  color: #fff;
}

.header-btn--primary:hover {
  background: var(--color-primary-dark);
}

.task-list {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 8px;
  min-height: 400px;
}

.task-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px;
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s;
}

.task-item:hover {
  background: var(--bg-secondary);
}

.task-item--done {
  opacity: 0.6;
}

.task-item--done .task-item__title {
  text-decoration: line-through;
}

.task-item__check {
  flex-shrink: 0;
}

.task-item__content {
  flex: 1;
  min-width: 0;
}

.task-item__header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.task-item__priority {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 500;
  flex-shrink: 0;
}

.priority--low { background: var(--bg-tertiary); color: var(--text-secondary); }
.priority--medium { background: #e0f2fe; color: #0369a1; }
.priority--high { background: #fef3c7; color: #b45309; }
.priority--urgent { background: #fee2e2; color: #dc2626; }

.task-item__title {
  font-size: 14px;
  font-weight: 500;
  margin: 0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.task-item__meta {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 12px;
  color: var(--text-secondary);
}

.task-item__due {
  display: flex;
  align-items: center;
  gap: 4px;
}

.task-item__due.overdue {
  color: var(--color-danger);
}

.task-tag {
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
}

.task-item__status {
  flex-shrink: 0;
}

/* 任务分区 */
.task-section {
  margin-bottom: 24px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  font-weight: 600;
  margin: 0;
  color: var(--text-primary);
}

.section-count {
  background: var(--color-primary);
  color: #fff;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
}

/* 主任务样式 */
.task-list--owned {
  background: linear-gradient(135deg, rgba(var(--color-primary-rgb), 0.05), transparent);
}

.task-item--parent {
  border-left: 3px solid var(--color-primary);
}

.parent-icon {
  color: var(--color-primary);
  font-size: 16px;
}

.task-item__subtask-info {
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-tertiary);
  padding: 2px 8px;
  border-radius: 10px;
  margin-left: auto;
}

.task-item__progress-bar {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

.progress-bar-mini {
  width: 80px;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-bar-mini__fill {
  height: 100%;
  background: var(--color-primary);
}

/* 子任务样式 */
.task-item--subtask {
  border-left: 3px solid var(--color-info);
}

.subtask-indicator {
  font-size: 10px;
  color: var(--color-info);
  background: rgba(var(--color-info-rgb), 0.1);
  padding: 2px 6px;
  border-radius: 4px;
}
</style>
