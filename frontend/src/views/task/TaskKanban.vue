<template>
  <div class="task-kanban">
    <PageHeader title="任务管理" subtitle="看板视图 · 拖拽管理任务状态">
      <div class="header-actions">
        <el-input
          v-model="keyword"
          placeholder="搜索任务..."
          clearable
          :prefix-icon="Search"
          class="search-input"
          @input="onSearch"
        />
        <el-button type="primary" @click="openCreateModal(false)">
          <el-icon><Plus /></el-icon>
          新建主任务
        </el-button>
      </div>
    </PageHeader>

    <!-- 统计卡片 -->
    <div class="stats-row">
      <div class="stat-card stat-card--total">
        <span class="stat-card__value">{{ stats.total }}</span>
        <span class="stat-card__label">全部任务</span>
      </div>
      <div class="stat-card stat-card--todo">
        <span class="stat-card__value">{{ stats.todo }}</span>
        <span class="stat-card__label">待办</span>
      </div>
      <div class="stat-card stat-card--progress">
        <span class="stat-card__value">{{ stats.in_progress }}</span>
        <span class="stat-card__label">进行中</span>
      </div>
      <div class="stat-card stat-card--blocked">
        <span class="stat-card__value">{{ stats.blocked }}</span>
        <span class="stat-card__label">阻塞</span>
      </div>
      <div class="stat-card stat-card--done">
        <span class="stat-card__value">{{ stats.done }}</span>
        <span class="stat-card__label">已完成</span>
      </div>
      <div v-if="stats.overdue > 0" class="stat-card stat-card--overdue">
        <span class="stat-card__value">{{ stats.overdue }}</span>
        <span class="stat-card__label">已逾期</span>
      </div>
    </div>

    <!-- 看板 -->
    <div v-loading="loading" class="kanban-board">
      <div
        v-for="col in columns"
        :key="col.status"
        class="kanban-column"
        :class="`kanban-column--${col.status}`"
        @dragover.prevent
        @drop="onDrop($event, col.status)"
      >
        <div class="kanban-column__header">
          <span class="kanban-column__title">{{ col.label }}</span>
          <span class="kanban-column__count">{{ col.count }}</span>
        </div>
        <div class="kanban-column__body">
          <div
            v-for="task in col.tasks"
            :key="task.id"
            class="task-card"
            :class="{ 'task-card--overdue': isOverdue(task) }"
            @click="openTaskDetail(task.id)"
          >
            <!-- 仅手柄可拖，避免整卡 draggable 导致单击无法打开详情 -->
            <div
              class="task-card__drag-handle"
              title="从此处按住拖到其他列"
              draggable="true"
              @dragstart.stop="onDragStart($event, task)"
              @click.stop
            >
              <el-icon><Rank /></el-icon>
            </div>
            <div class="task-card__inner">
            <div class="task-card__header">
              <span class="task-card__priority" :class="`priority--${task.priority}`">
                {{ priorityLabel(task.priority) }}
              </span>
              <span v-if="isOverdue(task)" class="task-card__overdue-badge">逾期</span>
            </div>
            <h4 class="task-card__title">
              <el-icon v-if="task.is_parent" class="parent-icon" title="主任务"><Folder /></el-icon>
              {{ task.title }}
            </h4>
            <div class="task-card__meta">
              <div class="task-card__progress">
                <div class="progress-bar">
                  <div class="progress-bar__fill" :style="{ width: task.progress + '%' }" />
                </div>
                <span class="progress-text">{{ task.progress }}%</span>
              </div>
              <!-- 子任务进度指示 -->
              <div v-if="task.is_parent && task.subtask_count > 0" class="subtask-indicator">
                <el-icon><List /></el-icon>
                <span>{{ task.completed_subtask_count }}/{{ task.subtask_count }}</span>
              </div>
            </div>
            <div class="task-card__footer">
              <div class="task-card__tags">
                <span v-for="tag in (task.tags || []).slice(0, 2)" :key="tag" class="task-tag">
                  {{ tag }}
                </span>
              </div>
              <div class="task-card__info">
                <span v-if="task.due_date" class="task-card__due">
                  <el-icon><Calendar /></el-icon>
                  {{ formatDate(task.due_date) }}
                </span>
                <span v-if="task.owner_name" class="task-card__owner" title="负责人">
                  {{ task.owner_name }}
                </span>
              </div>
            </div>
            </div>
          </div>
          
          <div v-if="col.tasks.length === 0" class="kanban-column__empty">
            暂无任务
          </div>
        </div>
      </div>
    </div>

    <!-- 创建/编辑任务弹窗 - 规范正规风格 -->
    <el-dialog
      v-model="modalVisible"
      :title="getModalTitle()"
      width="760px"
      destroy-on-close
      class="formal-task-dialog"
      :close-on-click-modal="false"
    >
      <el-form label-position="top" class="formal-task-form">
        <!-- 标题 -->
        <el-form-item label="任务名称" class="form-item-title" required>
          <el-input
            v-model="taskForm.title"
            placeholder="请输入明确且简短的任务名称"
            maxlength="200"
            size="large"
            clearable
          />
        </el-form-item>

        <!-- 描述 -->
        <el-form-item label="任务描述" class="form-item-desc">
          <el-input
            v-model="taskForm.description"
            type="textarea"
            :rows="12"
            placeholder="请详细描述任务的背景、目标、具体要求和验收标准等内容..."
            resize="vertical"
          />
        </el-form-item>

        <div class="form-props-divider"></div>

        <!-- 属性区 -->
        <div class="form-props-grid">
          <!-- 优先级 -->
          <el-form-item label="优先级" class="form-item-prop">
            <el-select v-model="taskForm.priority" placeholder="选择优先级" class="full-width">
              <template #prefix>
                <span v-if="taskForm.priority" class="priority-dot" :class="`priority-dot--${taskForm.priority}`"></span>
              </template>
              <el-option
                v-for="p in priorityOptions"
                :key="p.value"
                :label="p.label"
                :value="p.value"
              >
                <div class="priority-option-item">
                  <span class="priority-dot" :class="`priority-dot--${p.value}`"></span>
                  <span>{{ p.label }}</span>
                </div>
              </el-option>
            </el-select>
          </el-form-item>

          <!-- 负责人（主任务） -->
          <el-form-item v-if="!isSubtaskMode" label="负责人" class="form-item-prop">
            <el-select
              v-model="taskForm.owner_id"
              placeholder="选择负责人"
              clearable
              filterable
              class="full-width"
            >
              <el-option
                v-for="u in users"
                :key="u.id"
                :label="u.name"
                :value="u.id"
              />
            </el-select>
          </el-form-item>

          <!-- 执行人（子任务） -->
          <el-form-item v-if="isSubtaskMode" label="执行人" class="form-item-prop">
            <el-select
              v-model="taskForm.assignee_id"
              placeholder="选择执行人"
              clearable
              filterable
              class="full-width"
            >
              <el-option
                v-for="u in users"
                :key="u.id"
                :label="u.name"
                :value="u.id"
              />
            </el-select>
          </el-form-item>

          <!-- 截止日期 -->
          <el-form-item label="截止日期" class="form-item-prop">
            <el-date-picker
              v-model="taskForm.due_date"
              type="date"
              placeholder="选择截止日期"
              format="YYYY-MM-DD"
              value-format="YYYY-MM-DD"
              class="full-width"
            />
          </el-form-item>

          <!-- 标签 -->
          <el-form-item v-if="!isSubtaskMode" label="标签" class="form-item-prop">
            <el-select
              v-model="taskForm.tags"
              multiple
              filterable
              allow-create
              default-first-option
              placeholder="选择或输入标签"
              class="full-width"
            >
              <el-option
                v-for="tag in availableTags"
                :key="tag"
                :label="tag"
                :value="tag"
              />
            </el-select>
          </el-form-item>
        </div>
      </el-form>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="modalVisible = false" size="large">取消</el-button>
          <el-button type="primary" :loading="saving" @click="saveTask" size="large">
            {{ editingTask ? '保存更改' : (isSubtaskMode ? '创建子任务' : '创建主任务') }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 任务详情侧边栏 -->
    <el-drawer
      v-model="detailVisible"
      :title="currentTask?.title || '任务详情'"
      size="480px"
      direction="rtl"
    >
      <template v-if="currentTask">
        <div class="task-detail">
          <div class="detail-section">
            <div class="detail-row">
              <span class="detail-label">状态</span>
              <el-select v-model="currentTask.status" @change="onStatusChange">
                <el-option value="todo" label="待办" />
                <el-option value="in_progress" label="进行中" />
                <el-option value="blocked" label="阻塞" />
                <el-option value="done" label="已完成" />
              </el-select>
            </div>
            <div class="detail-row">
              <span class="detail-label">优先级</span>
              <span class="priority-badge" :class="`priority--${currentTask.priority}`">
                {{ priorityLabel(currentTask.priority) }}
              </span>
            </div>
            <div class="detail-row">
              <span class="detail-label">进度</span>
              <div class="progress-edit">
                <el-slider v-model="currentTask.progress" :step="10" @change="onProgressChange" />
                <span>{{ currentTask.progress }}%</span>
              </div>
            </div>
            <div v-if="currentTask.is_parent" class="detail-row">
              <span class="detail-label">总负责人</span>
              <span>{{ currentTask.owner_name || '未分配' }}</span>
            </div>
            <div v-else class="detail-row">
              <span class="detail-label">执行人</span>
              <span>{{ currentTask.assignee_name || '未分配' }}</span>
            </div>
            <div class="detail-row">
              <span class="detail-label">截止日期</span>
              <span :class="{ 'text-danger': isOverdue(currentTask) }">
                {{ currentTask.due_date || '无' }}
              </span>
            </div>
            <div class="detail-row">
              <span class="detail-label">创建人</span>
              <span>{{ currentTask.creator_name }}</span>
            </div>
            <div class="detail-row">
              <span class="detail-label">创建时间</span>
              <span>{{ formatDateTime(currentTask.created_at) }}</span>
            </div>
          </div>

          <div v-if="currentTask.description" class="detail-section">
            <h4 class="detail-section__title">描述</h4>
            <p class="detail-description">{{ currentTask.description }}</p>
          </div>

          <!-- 子任务列表（主任务才显示） -->
          <div v-if="currentTask.is_parent" class="detail-section">
            <h4 class="detail-section__title">
              子任务
              <span class="section-badge">{{ currentTask.completed_subtask_count }}/{{ currentTask.subtask_count }}</span>
              <el-button type="primary" link size="small" @click="openCreateModal(true)">
                <el-icon><Plus /></el-icon>添加
              </el-button>
            </h4>
            <div v-if="currentTask.subtasks && currentTask.subtasks.length > 0" class="subtask-list">
              <div
                v-for="sub in currentTask.subtasks"
                :key="sub.id"
                class="subtask-item"
                :class="{ 'subtask-item--done': sub.status === 'done' }"
              >
                <el-checkbox
                  :model-value="sub.status === 'done'"
                  @change="(v) => toggleSubtaskDone(sub, v)"
                />
                <div class="subtask-item__content">
                  <span class="subtask-item__title">{{ sub.title }}</span>
                  <div class="subtask-item__meta">
                    <span v-if="sub.assignee_name" class="subtask-item__assignee">{{ sub.assignee_name }}</span>
                    <span v-if="sub.due_date" class="subtask-item__due">{{ formatDate(sub.due_date) }}</span>
                    <span class="subtask-item__progress">{{ sub.progress }}%</span>
                  </div>
                </div>
                <span class="subtask-item__priority" :class="`priority--${sub.priority}`">
                  {{ priorityLabel(sub.priority) }}
                </span>
              </div>
            </div>
            <div v-else class="empty-subtasks">暂无子任务，点击上方添加</div>
          </div>

          <!-- 关联日报 -->
          <div v-if="taskDailyReports && taskDailyReports.reports.length > 0" class="detail-section">
            <h4 class="detail-section__title">
              关联日报 
              <span class="section-badge">{{ taskDailyReports.report_count }}条 · {{ taskDailyReports.total_hours }}h</span>
            </h4>
            <div class="linked-reports">
              <div v-for="r in taskDailyReports.reports" :key="r.report_id" class="linked-report-item">
                <div class="linked-report-item__header">
                  <span class="linked-report-item__date">{{ r.report_date }}</span>
                  <span class="linked-report-item__user">{{ r.user_name }}</span>
                  <span class="linked-report-item__hours">{{ r.hours }}h</span>
                </div>
                <p class="linked-report-item__content">{{ r.content }}</p>
              </div>
            </div>
          </div>

          <div class="detail-section">
            <h4 class="detail-section__title">进度更新</h4>
            <div class="comment-input">
              <el-input
                v-model="commentText"
                type="textarea"
                :rows="2"
                placeholder="添加进度说明..."
              />
              <el-button type="primary" size="small" :loading="commenting" @click="addComment">
                发送
              </el-button>
            </div>
            <div class="comment-list">
              <div v-for="c in comments" :key="c.id" class="comment-item">
                <div class="comment-header">
                  <span class="comment-user">{{ c.user_name }}</span>
                  <span class="comment-time">{{ formatDateTime(c.created_at) }}</span>
                </div>
                <p class="comment-content">{{ c.content }}</p>
                <div v-if="c.progress_after !== null" class="comment-change">
                  进度: {{ c.progress_before }}% → {{ c.progress_after }}%
                </div>
                <div v-if="c.status_after" class="comment-change">
                  状态: {{ c.status_before }} → {{ c.status_after }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </template>
      <template #footer>
        <el-button @click="openEditModal">编辑</el-button>
        <el-popconfirm title="确定删除此任务？" @confirm="deleteTask">
          <template #reference>
            <el-button type="danger">删除</el-button>
          </template>
        </el-popconfirm>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { taskApi, orgApi, tagApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Search, Plus, Calendar, Folder, List, Rank } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import dayjs from 'dayjs'

const loading = ref(false)
const saving = ref(false)
const commenting = ref(false)
const keyword = ref('')

const columns = ref([])
const stats = ref({ total: 0, todo: 0, in_progress: 0, blocked: 0, done: 0, overdue: 0 })

const modalVisible = ref(false)
const detailVisible = ref(false)
const editingTask = ref(null)
const currentTask = ref(null)
const comments = ref([])
const commentText = ref('')
const taskDailyReports = ref(null)

const users = ref([])
const availableTags = ref([])

const isSubtaskMode = ref(false)
const parentTaskId = ref(null)

const taskForm = ref({
  title: '',
  description: '',
  priority: 'medium',
  owner_id: null,
  assignee_id: null,
  due_date: null,
  tags: [],
  estimated_hours: null,
  is_parent: false,
})

const getModalTitle = () => {
  if (editingTask.value) return '编辑任务'
  if (isSubtaskMode.value) return '添加子任务'
  return '新建主任务'
}

const priorityLabels = { low: '低', medium: '中', high: '高', urgent: '紧急' }
const priorityLabel = (p) => priorityLabels[p] || p

const priorityOptions = [
  { value: 'low', label: '低' },
  { value: 'medium', label: '中' },
  { value: 'high', label: '高' },
  { value: 'urgent', label: '紧急' },
]

const formatDate = (d) => d ? dayjs(d).format('MM-DD') : ''
const formatDateTime = (d) => d ? dayjs(d).format('YYYY-MM-DD HH:mm') : ''

const isOverdue = (task) => {
  if (!task.due_date || task.status === 'done' || task.status === 'cancelled') return false
  return dayjs(task.due_date).isBefore(dayjs(), 'day')
}

let draggedTask = null

const onDragStart = (e, task) => {
  draggedTask = task
  e.dataTransfer.effectAllowed = 'move'
}

const onDrop = async (e, newStatus) => {
  if (!draggedTask || draggedTask.status === newStatus) return
  try {
    await taskApi.updateStatus(draggedTask.id, newStatus)
    ElMessage.success('状态已更新')
    loadKanban()
  } catch (err) {
    ElMessage.error('更新失败')
  }
  draggedTask = null
}

async function loadKanban() {
  loading.value = true
  try {
    const data = await taskApi.getKanban()
    columns.value = data.columns
    stats.value = data.stats
  } catch (err) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  try {
    const [usersData, tagsData] = await Promise.all([
      orgApi.listUsers(),
      tagApi.list(),
    ])
    users.value = usersData
    availableTags.value = tagsData.map(t => t.name)
  } catch { /* ignore */ }
}

function openCreateModal(subtaskMode = false) {
  editingTask.value = null
  isSubtaskMode.value = subtaskMode
  parentTaskId.value = subtaskMode && currentTask.value ? currentTask.value.id : null
  
  taskForm.value = {
    title: '',
    description: '',
    priority: 'medium',
    owner_id: null,
    assignee_id: null,
    due_date: null,
    tags: [],
    estimated_hours: null,
    is_parent: !subtaskMode,
  }
  modalVisible.value = true
}

function openEditModal() {
  if (!currentTask.value) return
  editingTask.value = currentTask.value
  isSubtaskMode.value = !!currentTask.value.parent_id
  parentTaskId.value = currentTask.value.parent_id
  
  taskForm.value = {
    title: currentTask.value.title,
    description: currentTask.value.description || '',
    priority: currentTask.value.priority,
    owner_id: currentTask.value.owner_id,
    assignee_id: currentTask.value.assignee_id,
    due_date: currentTask.value.due_date,
    tags: currentTask.value.tags || [],
    estimated_hours: currentTask.value.estimated_hours,
    is_parent: currentTask.value.is_parent,
  }
  detailVisible.value = false
  modalVisible.value = true
}

async function saveTask() {
  if (!taskForm.value.title?.trim()) {
    ElMessage.warning('请输入任务标题')
    return
  }
  saving.value = true
  try {
    if (editingTask.value) {
      await taskApi.update(editingTask.value.id, taskForm.value)
      ElMessage.success('保存成功')
    } else if (isSubtaskMode.value && parentTaskId.value) {
      // 创建子任务
      await taskApi.createSubtask(parentTaskId.value, {
        title: taskForm.value.title,
        description: taskForm.value.description,
        priority: taskForm.value.priority,
        assignee_id: taskForm.value.assignee_id,
        due_date: taskForm.value.due_date,
        estimated_hours: taskForm.value.estimated_hours,
      })
      ElMessage.success('子任务创建成功')
      // 刷新父任务详情
      if (detailVisible.value && currentTask.value?.id === parentTaskId.value) {
        const taskData = await taskApi.get(parentTaskId.value)
        currentTask.value = taskData
      }
    } else {
      // 创建主任务
      await taskApi.create({ ...taskForm.value, is_parent: true })
      ElMessage.success('主任务创建成功')
    }
    modalVisible.value = false
    loadKanban()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  } finally {
    saving.value = false
  }
}

async function toggleSubtaskDone(subtask, done) {
  try {
    const newStatus = done ? 'done' : 'in_progress'
    await taskApi.updateStatus(subtask.id, newStatus)
    // 刷新父任务详情
    if (currentTask.value) {
      const taskData = await taskApi.get(currentTask.value.id)
      currentTask.value = taskData
    }
    loadKanban()
  } catch (err) {
    ElMessage.error('更新失败')
  }
}

const emptyDailyReports = () => ({
  task_id: null,
  reports: [],
  report_count: 0,
  total_hours: 0,
})

async function openTaskDetail(taskId) {
  try {
    const taskData = await taskApi.get(taskId)
    currentTask.value = taskData
    comments.value = []
    taskDailyReports.value = emptyDailyReports()
    detailVisible.value = true

    const [commentsRes, dailyRes] = await Promise.allSettled([
      taskApi.listComments(taskId),
      taskApi.getDailyReports(taskId),
    ])
    if (commentsRes.status === 'fulfilled') {
      comments.value = commentsRes.value
    }
    if (dailyRes.status === 'fulfilled') {
      taskDailyReports.value = dailyRes.value
    }
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '加载详情失败')
  }
}

async function onStatusChange(newStatus) {
  try {
    await taskApi.updateStatus(currentTask.value.id, newStatus)
    ElMessage.success('状态已更新')
    loadKanban()
  } catch (err) {
    ElMessage.error('更新失败')
  }
}

async function onProgressChange(newProgress) {
  try {
    await taskApi.update(currentTask.value.id, { progress: newProgress })
  } catch { /* ignore */ }
}

async function addComment() {
  if (!commentText.value.trim()) return
  commenting.value = true
  try {
    await taskApi.addComment(currentTask.value.id, { content: commentText.value })
    commentText.value = ''
    comments.value = await taskApi.listComments(currentTask.value.id)
    ElMessage.success('已添加')
  } catch (err) {
    ElMessage.error('添加失败')
  } finally {
    commenting.value = false
  }
}

async function deleteTask() {
  try {
    await taskApi.delete(currentTask.value.id)
    ElMessage.success('已删除')
    detailVisible.value = false
    loadKanban()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '删除失败')
  }
}

function onSearch() {
  // TODO: implement search
}

onMounted(() => {
  loadKanban()
  loadOptions()
})
</script>

<style scoped>
.task-kanban {
  padding: 0 0 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
  align-items: center;
}

.search-input {
  width: 200px;
}

/* 统计卡片 */
.stats-row {
  display: flex;
  gap: 16px;
  margin-bottom: 24px;
  flex-wrap: wrap;
}

.stat-card {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 16px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  min-width: 100px;
  box-shadow: var(--shadow-sm);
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

.stat-card--total .stat-card__value { color: var(--text-primary); }
.stat-card--todo .stat-card__value { color: var(--color-info); }
.stat-card--progress .stat-card__value { color: var(--color-primary); }
.stat-card--blocked .stat-card__value { color: var(--color-warning); }
.stat-card--done .stat-card__value { color: var(--color-success); }
.stat-card--overdue .stat-card__value { color: var(--color-danger); }

/* 看板 */
.kanban-board {
  display: flex;
  gap: 16px;
  overflow-x: auto;
  padding-bottom: 16px;
  min-height: 500px;
}

.kanban-column {
  flex: 1;
  min-width: 280px;
  max-width: 320px;
  background: var(--bg-secondary);
  border-radius: 12px;
  display: flex;
  flex-direction: column;
}

.kanban-column__header {
  padding: 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid var(--border-light);
}

.kanban-column__title {
  font-weight: 600;
  font-size: 14px;
}

.kanban-column__count {
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
}

.kanban-column--todo .kanban-column__title { color: var(--color-info); }
.kanban-column--in_progress .kanban-column__title { color: var(--color-primary); }
.kanban-column--blocked .kanban-column__title { color: var(--color-warning); }
.kanban-column--done .kanban-column__title { color: var(--color-success); }

.kanban-column__body {
  flex: 1;
  padding: 12px;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.kanban-column__empty {
  text-align: center;
  padding: 32px 16px;
  color: var(--text-tertiary);
  font-size: 13px;
}

/* 任务卡片 */
.task-card {
  display: flex;
  align-items: stretch;
  gap: 0;
  background: var(--bg-card);
  border-radius: 10px;
  padding: 0;
  cursor: pointer;
  box-shadow: var(--shadow-sm);
  transition: transform 0.15s, box-shadow 0.15s;
  border: 1px solid transparent;
}

.task-card__drag-handle {
  flex: 0 0 28px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-tertiary);
  cursor: grab;
  border-radius: 10px 0 0 10px;
  background: var(--bg-secondary);
}

.task-card__drag-handle:active {
  cursor: grabbing;
}

.task-card__drag-handle:hover {
  color: var(--color-primary);
}

.task-card__inner {
  flex: 1;
  min-width: 0;
  padding: 14px 14px 14px 8px;
}

.task-card:hover {
  transform: translateY(-2px);
  box-shadow: var(--shadow-md);
}

.task-card--overdue {
  border-color: var(--color-danger);
}

.task-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.task-card__priority {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 500;
}

.priority--low { background: var(--bg-tertiary); color: var(--text-secondary); }
.priority--medium { background: #e0f2fe; color: #0369a1; }
.priority--high { background: #fef3c7; color: #b45309; }
.priority--urgent { background: #fee2e2; color: #dc2626; }

.task-card__overdue-badge {
  font-size: 10px;
  background: var(--color-danger);
  color: #fff;
  padding: 2px 6px;
  border-radius: 4px;
}

.task-card__title {
  font-size: 14px;
  font-weight: 500;
  margin: 0 0 10px;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.task-card__meta {
  margin-bottom: 10px;
}

.task-card__progress {
  display: flex;
  align-items: center;
  gap: 8px;
}

.progress-bar {
  flex: 1;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-bar__fill {
  height: 100%;
  background: var(--color-primary);
  transition: width 0.3s;
}

.progress-text {
  font-size: 11px;
  color: var(--text-secondary);
  min-width: 32px;
}

.task-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
}

.task-card__tags {
  display: flex;
  gap: 4px;
}

.task-tag {
  background: var(--bg-tertiary);
  color: var(--text-secondary);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 11px;
}

.task-card__info {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-tertiary);
}

.task-card__due {
  display: flex;
  align-items: center;
  gap: 2px;
}

/* ===== 规范正规风格任务弹窗 ===== */
.formal-task-dialog :deep(.el-dialog) {
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 20px 40px -10px rgba(0,0,0,0.1), 0 10px 20px -10px rgba(0,0,0,0.05);
}

.formal-task-dialog :deep(.el-dialog__header) {
  padding: 20px 24px;
  margin: 0;
  border-bottom: 1px solid var(--border-light);
  background-color: var(--bg-card);
}

.formal-task-dialog :deep(.el-dialog__title) {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

.formal-task-dialog :deep(.el-dialog__body) {
  padding: 24px;
  background-color: var(--bg-background);
}

.formal-task-dialog :deep(.el-dialog__footer) {
  padding: 16px 24px;
  border-top: 1px solid var(--border-light);
  background-color: var(--bg-card);
  margin: 0;
}

.formal-task-form .el-form-item__label {
  font-weight: 500;
  color: var(--text-secondary);
  padding-bottom: 8px;
}

/* 标题 */
.form-item-title :deep(.el-input__wrapper) {
  box-shadow: none;
  border: 1px solid var(--border-base);
  border-radius: 8px;
  padding: 8px 16px;
  background-color: var(--bg-card);
  transition: all 0.2s;
}

.form-item-title :deep(.el-input__wrapper.is-focus) {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.1);
}

.form-item-title :deep(.el-input__inner) {
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
}

/* 描述 */
.form-item-desc {
  margin-top: 24px;
  margin-bottom: 0;
}

.form-item-desc :deep(.el-textarea__inner) {
  border-radius: 8px;
  padding: 16px;
  font-size: 14px;
  line-height: 1.6;
  background-color: var(--bg-card);
  border-color: var(--border-base);
  min-height: 200px !important;
  transition: all 0.2s;
}

.form-item-desc :deep(.el-textarea__inner:focus) {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.1);
}

/* 分割线 */
.form-props-divider {
  height: 1px;
  background-color: var(--border-light);
  margin: 28px 0;
}

/* 属性网格 */
.form-props-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  column-gap: 32px;
  row-gap: 20px;
}

.form-item-prop {
  margin-bottom: 0;
}

.full-width {
  width: 100%;
}

.full-width :deep(.el-input__wrapper) {
  border-radius: 8px;
  background-color: var(--bg-card);
}

/* 优先级下拉框美化 */
.priority-option-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.priority-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  margin-right: 6px;
}

.priority-dot--low { background-color: #909399; }
.priority-dot--medium { background-color: #409EFF; }
.priority-dot--high { background-color: #E6A23C; }
.priority-dot--urgent { background-color: #F56C6C; }

/* 底部按钮 */
.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.dialog-footer .el-button {
  border-radius: 8px;
  padding: 10px 24px;
  font-weight: 500;
}

/* 旧表单样式保留兼容 */
.task-form .el-select {
  width: 100%;
}

.form-hint {
  margin-left: 8px;
  color: var(--text-tertiary);
  font-size: 13px;
}

/* 详情侧边栏 */
.task-detail {
  padding: 0 8px;
}

.detail-section {
  padding: 16px 0;
  border-bottom: 1px solid var(--border-light);
}

.detail-section:last-child {
  border-bottom: none;
}

.detail-section__title {
  font-size: 13px;
  font-weight: 600;
  margin: 0 0 12px;
  color: var(--text-secondary);
}

.detail-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 0;
}

.detail-label {
  color: var(--text-secondary);
  font-size: 13px;
}

.priority-badge {
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 500;
}

.progress-edit {
  display: flex;
  align-items: center;
  gap: 12px;
  flex: 1;
  max-width: 200px;
}

.progress-edit .el-slider {
  flex: 1;
}

.detail-description {
  font-size: 14px;
  line-height: 1.6;
  color: var(--text-primary);
  margin: 0;
  white-space: pre-wrap;
}

/* 评论 */
.comment-input {
  display: flex;
  gap: 8px;
  margin-bottom: 16px;
}

.comment-input .el-textarea {
  flex: 1;
}

.comment-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  max-height: 300px;
  overflow-y: auto;
}

.comment-item {
  background: var(--bg-secondary);
  padding: 12px;
  border-radius: 8px;
}

.comment-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.comment-user {
  font-weight: 500;
  font-size: 13px;
}

.comment-time {
  font-size: 11px;
  color: var(--text-tertiary);
}

.comment-content {
  font-size: 13px;
  margin: 0;
  line-height: 1.5;
}

.comment-change {
  font-size: 11px;
  color: var(--color-primary);
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed var(--border-light);
}

.text-danger {
  color: var(--color-danger);
}

/* 关联日报 */
.section-badge {
  font-size: 11px;
  font-weight: 400;
  color: var(--text-tertiary);
  margin-left: 8px;
}

.linked-reports {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
}

.linked-report-item {
  background: var(--bg-secondary);
  padding: 10px 12px;
  border-radius: 6px;
  border-left: 3px solid var(--color-primary);
}

.linked-report-item__header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 12px;
}

.linked-report-item__date {
  color: var(--color-primary);
  font-weight: 500;
}

.linked-report-item__user {
  color: var(--text-secondary);
}

.linked-report-item__hours {
  margin-left: auto;
  color: var(--text-tertiary);
}

.linked-report-item__content {
  font-size: 13px;
  line-height: 1.5;
  margin: 0;
  color: var(--text-primary);
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 主任务图标 */
.parent-icon {
  color: var(--color-primary);
  margin-right: 4px;
  vertical-align: middle;
}

/* 子任务进度指示 */
.subtask-indicator {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
  color: var(--text-secondary);
  margin-top: 6px;
}

.subtask-indicator .el-icon {
  font-size: 12px;
}

/* 负责人样式 */
.task-card__owner {
  font-weight: 500;
  color: var(--color-primary);
}

/* 子任务列表 */
.subtask-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  max-height: 240px;
  overflow-y: auto;
}

.subtask-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  background: var(--bg-secondary);
  border-radius: 8px;
  transition: background 0.2s;
}

.subtask-item:hover {
  background: var(--bg-tertiary);
}

.subtask-item--done {
  opacity: 0.6;
}

.subtask-item--done .subtask-item__title {
  text-decoration: line-through;
  color: var(--text-tertiary);
}

.subtask-item__content {
  flex: 1;
  min-width: 0;
}

.subtask-item__title {
  font-size: 13px;
  font-weight: 500;
  line-height: 1.4;
  display: block;
  word-break: break-word;
}

.subtask-item__meta {
  display: flex;
  gap: 10px;
  margin-top: 4px;
  font-size: 11px;
  color: var(--text-tertiary);
}

.subtask-item__assignee {
  color: var(--color-primary);
}

.subtask-item__priority {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 500;
  flex-shrink: 0;
}

.empty-subtasks {
  text-align: center;
  padding: 20px;
  color: var(--text-tertiary);
  font-size: 13px;
}

.detail-section__title .el-button {
  margin-left: auto;
}

.detail-section__title {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
