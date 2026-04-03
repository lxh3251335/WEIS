<template>
  <div class="task-assign">
    <PageHeader title="任务分配" subtitle="按成员查看和分配任务 · 支持主任务拆分子任务">
      <div class="header-actions">
        <router-link to="/tasks" class="header-btn">
          <el-icon><Grid /></el-icon>
          看板视图
        </router-link>
      </div>
    </PageHeader>

    <!-- 无权限提示 -->
    <div v-if="permissionError" class="permission-error">
      <el-empty description="需要组长及以上权限才能使用任务分配功能">
        <el-button type="primary" @click="$router.push('/tasks')">返回任务看板</el-button>
      </el-empty>
    </div>

    <div v-else v-loading="loading" class="assign-content">
      <!-- 主任务分配区 -->
      <div class="main-tasks-section">
        <div class="section-header">
          <h3 class="section-title">主任务列表</h3>
          <span class="section-hint">点击主任务可展开子任务，支持批量添加子任务并分配给成员</span>
        </div>
        <div class="main-tasks-list">
          <div
            v-for="task in mainTasks"
            :key="task.id"
            class="main-task-card"
            :class="{ 'main-task-card--expanded': expandedTaskId === task.id }"
          >
            <div class="main-task-card__header" @click="toggleExpandTask(task)">
              <el-icon class="expand-icon"><ArrowRight /></el-icon>
              <span class="main-task-card__priority" :class="`priority--${task.priority}`">
                {{ priorityLabel(task.priority) }}
              </span>
              <span class="main-task-card__title">{{ task.title }}</span>
              <span class="main-task-card__owner" v-if="task.owner_name">
                <el-icon><User /></el-icon>{{ task.owner_name }}
              </span>
              <div class="main-task-card__progress">
                <div class="progress-mini">
                  <div class="progress-mini__fill" :style="{ width: task.progress + '%' }"></div>
                </div>
                <span>{{ task.progress }}%</span>
              </div>
              <span class="main-task-card__subtask-count" v-if="task.subtask_count > 0">
                {{ task.completed_subtask_count }}/{{ task.subtask_count }} 子任务
              </span>
              <el-button
                type="primary"
                link
                size="small"
                @click.stop="openAddSubtasksDialog(task)"
              >
                <el-icon><Plus /></el-icon>添加子任务
              </el-button>
            </div>
            
            <!-- 子任务列表 -->
            <div v-if="expandedTaskId === task.id" class="subtask-list">
              <div v-if="expandedSubtasks.length === 0" class="subtask-empty">
                暂无子任务，点击"添加子任务"开始分解任务
              </div>
              <div
                v-for="sub in expandedSubtasks"
                :key="sub.id"
                class="subtask-row"
                :class="{ 'subtask-row--done': sub.status === 'done' }"
              >
                <el-checkbox
                  :model-value="sub.status === 'done'"
                  @change="(v) => toggleSubtaskDone(sub, v)"
                />
                <span class="subtask-row__title">{{ sub.title }}</span>
                <span class="subtask-row__priority" :class="`priority--${sub.priority}`">
                  {{ priorityLabel(sub.priority) }}
                </span>
                <span class="subtask-row__assignee">
                  <el-select
                    v-model="sub.assignee_id"
                    placeholder="分配给..."
                    size="small"
                    clearable
                    @change="(v) => assignSubtask(sub, v)"
                  >
                    <el-option
                      v-for="m in members"
                      :key="m.user_id"
                      :label="m.user_name"
                      :value="m.user_id"
                    />
                  </el-select>
                </span>
                <span class="subtask-row__due">{{ sub.due_date || '无截止' }}</span>
                <span class="subtask-row__progress">{{ sub.progress }}%</span>
              </div>
            </div>
          </div>
          
          <div v-if="mainTasks.length === 0" class="no-main-tasks">
            暂无主任务，请先在任务看板创建主任务
          </div>
        </div>
      </div>

      <!-- 未分配任务池 -->
      <div class="unassigned-pool">
        <div class="pool-header">
          <h3 class="pool-title">待分配子任务</h3>
          <span class="pool-count">{{ unassigned.length }}</span>
        </div>
        <div 
          class="pool-body"
          @dragover.prevent
          @drop="onDropToUnassigned"
        >
          <div
            v-for="task in unassigned"
            :key="task.id"
            class="task-chip"
            :class="`priority--${task.priority}`"
            draggable="true"
            @dragstart="onDragStart($event, task)"
          >
            <span class="task-chip__priority">{{ priorityIcon(task.priority) }}</span>
            <span class="task-chip__title">{{ task.title }}</span>
            <span class="task-chip__progress">{{ task.progress }}%</span>
          </div>
          <div v-if="!unassigned.length" class="pool-empty">
            没有待分配的子任务
          </div>
        </div>
      </div>

      <!-- 成员卡片网格 -->
      <div class="member-grid">
        <div
          v-for="member in members"
          :key="member.user_id"
          class="member-card"
          @dragover.prevent
          @drop="onDropToMember($event, member.user_id)"
        >
          <div class="member-card__header">
            <div class="member-card__avatar">
              {{ member.user_name?.[0] || '?' }}
            </div>
            <div class="member-card__info">
              <span class="member-card__name">{{ member.user_name }}</span>
              <span class="member-card__count">{{ member.task_count }} 个任务</span>
            </div>
          </div>
          <div class="member-card__tasks">
            <div
              v-for="task in member.tasks"
              :key="task.id"
              class="task-chip task-chip--small"
              :class="`priority--${task.priority}`"
              draggable="true"
              @dragstart="onDragStart($event, task)"
              @click="openTask(task.id)"
            >
              <span class="task-chip__priority">{{ priorityIcon(task.priority) }}</span>
              <span class="task-chip__title">{{ task.title }}</span>
              <span class="task-chip__progress">{{ task.progress }}%</span>
            </div>
            <div v-if="!member.tasks.length" class="member-card__empty">
              拖拽任务到此处分配
            </div>
          </div>
          <div class="member-card__workload">
            <div class="workload-bar">
              <div 
                class="workload-bar__fill" 
                :style="{ width: Math.min(member.task_count * 20, 100) + '%' }"
                :class="{ 'workload-bar__fill--high': member.task_count > 4 }"
              />
            </div>
            <span class="workload-label">工作负载</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 批量添加子任务弹窗 -->
    <el-dialog
      v-model="addSubtasksDialogVisible"
      :title="`为「${currentMainTask?.title || ''}」添加子任务`"
      width="700px"
      destroy-on-close
    >
      <div class="batch-subtasks">
        <div class="batch-subtasks__hint">
          添加多个子任务并分配给团队成员，每行一个子任务
        </div>
        <div v-for="(st, idx) in newSubtasks" :key="idx" class="batch-subtask-row">
          <span class="batch-subtask-row__num">{{ idx + 1 }}</span>
          <el-input
            v-model="st.title"
            placeholder="子任务标题"
            class="batch-subtask-row__title"
          />
          <el-select
            v-model="st.assignee_id"
            placeholder="执行人"
            clearable
            class="batch-subtask-row__assignee"
          >
            <el-option
              v-for="m in members"
              :key="m.user_id"
              :label="m.user_name"
              :value="m.user_id"
            />
          </el-select>
          <el-date-picker
            v-model="st.due_date"
            type="date"
            placeholder="截止日期"
            format="MM-DD"
            value-format="YYYY-MM-DD"
            class="batch-subtask-row__due"
          />
          <el-select v-model="st.priority" class="batch-subtask-row__priority">
            <el-option value="low" label="低" />
            <el-option value="medium" label="中" />
            <el-option value="high" label="高" />
            <el-option value="urgent" label="紧急" />
          </el-select>
          <el-button type="danger" link @click="removeSubtaskRow(idx)">
            <el-icon><Delete /></el-icon>
          </el-button>
        </div>
        <el-button type="primary" link @click="addSubtaskRow">
          <el-icon><Plus /></el-icon>添加一行
        </el-button>
      </div>
      <template #footer>
        <el-button @click="addSubtasksDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingSubtasks" @click="saveSubtasksBatch">
          批量创建
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { taskApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { Grid, Plus, Delete, ArrowRight, User } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'

const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const members = ref([])
const unassigned = ref([])
const mainTasks = ref([])
const permissionError = ref(false)

const expandedTaskId = ref(null)
const expandedSubtasks = ref([])

const addSubtasksDialogVisible = ref(false)
const currentMainTask = ref(null)
const newSubtasks = ref([])
const savingSubtasks = ref(false)

const isLeaderOrAbove = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager' || role === 'admin'
})

let draggedTask = null

const priorityIcon = (p) => ({
  urgent: '!!!',
  high: '!!',
  medium: '!',
  low: '',
}[p] || '')

const priorityLabel = (p) => ({
  urgent: '紧急',
  high: '高',
  medium: '中',
  low: '低',
}[p] || p)

function onDragStart(e, task) {
  draggedTask = task
  e.dataTransfer.effectAllowed = 'move'
}

async function onDropToMember(e, userId) {
  if (!draggedTask) return
  if (draggedTask.assignee_id === userId) return
  
  try {
    await taskApi.assign(draggedTask.id, userId)
    ElMessage.success('任务已分配')
    loadData()
  } catch (err) {
    ElMessage.error('分配失败')
  }
  draggedTask = null
}

async function onDropToUnassigned(e) {
  if (!draggedTask) return
  if (!draggedTask.assignee_id) return
  
  try {
    await taskApi.assign(draggedTask.id, null)
    ElMessage.success('任务已取消分配')
    loadData()
  } catch (err) {
    ElMessage.error('操作失败')
  }
  draggedTask = null
}

function openTask(taskId) {
  router.push('/tasks')
}

async function toggleExpandTask(task) {
  if (expandedTaskId.value === task.id) {
    expandedTaskId.value = null
    expandedSubtasks.value = []
  } else {
    expandedTaskId.value = task.id
    try {
      const subtasks = await taskApi.listSubtasks(task.id)
      expandedSubtasks.value = subtasks
    } catch {
      expandedSubtasks.value = []
    }
  }
}

async function toggleSubtaskDone(sub, done) {
  try {
    const newStatus = done ? 'done' : 'in_progress'
    await taskApi.updateStatus(sub.id, newStatus)
    sub.status = newStatus
    loadMainTasks()
  } catch {
    ElMessage.error('更新失败')
  }
}

async function assignSubtask(sub, assigneeId) {
  try {
    await taskApi.assign(sub.id, assigneeId)
    ElMessage.success('已分配')
    loadData()
  } catch {
    ElMessage.error('分配失败')
  }
}

function openAddSubtasksDialog(task) {
  currentMainTask.value = task
  newSubtasks.value = [createEmptySubtask()]
  addSubtasksDialogVisible.value = true
}

function createEmptySubtask() {
  return {
    title: '',
    assignee_id: null,
    due_date: null,
    priority: 'medium',
  }
}

function addSubtaskRow() {
  newSubtasks.value.push(createEmptySubtask())
}

function removeSubtaskRow(idx) {
  newSubtasks.value.splice(idx, 1)
  if (newSubtasks.value.length === 0) {
    newSubtasks.value.push(createEmptySubtask())
  }
}

async function saveSubtasksBatch() {
  const validSubtasks = newSubtasks.value.filter(st => st.title?.trim())
  if (validSubtasks.length === 0) {
    ElMessage.warning('请至少填写一个子任务标题')
    return
  }
  
  savingSubtasks.value = true
  try {
    await taskApi.createSubtasksBatch(currentMainTask.value.id, validSubtasks)
    ElMessage.success(`成功创建 ${validSubtasks.length} 个子任务`)
    addSubtasksDialogVisible.value = false
    loadData()
    // 自动展开该主任务
    expandedTaskId.value = currentMainTask.value.id
    const subtasks = await taskApi.listSubtasks(currentMainTask.value.id)
    expandedSubtasks.value = subtasks
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '创建失败')
  } finally {
    savingSubtasks.value = false
  }
}

async function loadMainTasks() {
  try {
    const tasks = await taskApi.list({ parent_only: true, include_done: false })
    mainTasks.value = tasks.filter(t => t.is_parent || !t.parent_id)
  } catch { /* ignore */ }
}

async function loadData() {
  if (!isLeaderOrAbove.value) {
    permissionError.value = true
    return
  }
  loading.value = true
  try {
    const [assigneeData] = await Promise.all([
      taskApi.getByAssignee(),
      loadMainTasks(),
    ])
    members.value = assigneeData.members
    unassigned.value = assigneeData.unassigned
  } catch (err) {
    if (err.response?.status === 403) {
      permissionError.value = true
    } else {
      ElMessage.error('加载失败')
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.task-assign {
  padding: 0 0 24px;
}

.header-actions {
  display: flex;
  gap: 12px;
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

.assign-content {
  display: flex;
  flex-direction: column;
  gap: 24px;
}

/* 待分配任务池 */
.unassigned-pool {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 16px;
  border: 2px dashed var(--border-light);
}

.pool-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.pool-title {
  font-size: 14px;
  font-weight: 600;
  margin: 0;
}

.pool-count {
  background: var(--color-warning);
  color: #fff;
  padding: 2px 8px;
  border-radius: 10px;
  font-size: 12px;
}

.pool-body {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  min-height: 48px;
  padding: 8px;
  background: var(--bg-secondary);
  border-radius: 8px;
}

.pool-empty {
  color: var(--text-tertiary);
  font-size: 13px;
  padding: 12px;
  width: 100%;
  text-align: center;
}

/* 成员卡片网格 */
.member-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 16px;
}

.member-card {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 16px;
  box-shadow: var(--shadow-sm);
  border: 2px solid transparent;
  transition: border-color 0.2s, box-shadow 0.2s;
}

.member-card:hover {
  border-color: var(--color-primary);
  box-shadow: var(--shadow-md);
}

.member-card__header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.member-card__avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, var(--color-primary), var(--color-primary-dark));
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 600;
  font-size: 16px;
}

.member-card__info {
  display: flex;
  flex-direction: column;
}

.member-card__name {
  font-weight: 600;
  font-size: 15px;
}

.member-card__count {
  font-size: 12px;
  color: var(--text-secondary);
}

.member-card__tasks {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 80px;
  padding: 8px;
  background: var(--bg-secondary);
  border-radius: 8px;
  margin-bottom: 12px;
}

.member-card__empty {
  color: var(--text-tertiary);
  font-size: 12px;
  text-align: center;
  padding: 20px;
}

/* 任务卡片 */
.task-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 12px;
  background: var(--bg-card);
  border-radius: 6px;
  cursor: grab;
  border-left: 3px solid var(--color-info);
  transition: transform 0.15s, box-shadow 0.15s;
}

.task-chip:hover {
  transform: translateY(-1px);
  box-shadow: var(--shadow-sm);
}

.task-chip:active {
  cursor: grabbing;
}

.task-chip--small {
  padding: 6px 10px;
}

.task-chip.priority--urgent {
  border-left-color: #dc2626;
}
.task-chip.priority--high {
  border-left-color: #f59e0b;
}
.task-chip.priority--medium {
  border-left-color: #3b82f6;
}
.task-chip.priority--low {
  border-left-color: #9ca3af;
}

.task-chip__priority {
  font-weight: bold;
  font-size: 11px;
  color: var(--color-danger);
  min-width: 20px;
}

.task-chip__title {
  flex: 1;
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.task-chip__progress {
  font-size: 11px;
  color: var(--text-tertiary);
}

/* 工作负载 */
.member-card__workload {
  display: flex;
  align-items: center;
  gap: 8px;
}

.workload-bar {
  flex: 1;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.workload-bar__fill {
  height: 100%;
  background: var(--color-success);
  transition: width 0.3s;
}

.workload-bar__fill--high {
  background: var(--color-danger);
}

.workload-label {
  font-size: 11px;
  color: var(--text-tertiary);
}

.permission-error {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
}

/* 主任务区域 */
.main-tasks-section {
  background: var(--bg-card);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 8px;
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  margin: 0;
}

.section-hint {
  font-size: 12px;
  color: var(--text-tertiary);
}

.main-tasks-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.main-task-card {
  background: var(--bg-secondary);
  border-radius: 8px;
  overflow: hidden;
  transition: box-shadow 0.2s;
}

.main-task-card:hover {
  box-shadow: var(--shadow-sm);
}

.main-task-card--expanded {
  box-shadow: var(--shadow-md);
}

.main-task-card__header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  cursor: pointer;
  transition: background 0.2s;
}

.main-task-card__header:hover {
  background: var(--bg-tertiary);
}

.expand-icon {
  transition: transform 0.2s;
  color: var(--text-tertiary);
}

.main-task-card--expanded .expand-icon {
  transform: rotate(90deg);
}

.main-task-card__priority {
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 500;
}

.main-task-card__title {
  flex: 1;
  font-size: 14px;
  font-weight: 500;
}

.main-task-card__owner {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  color: var(--color-primary);
}

.main-task-card__progress {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

.progress-mini {
  width: 60px;
  height: 4px;
  background: var(--bg-tertiary);
  border-radius: 2px;
  overflow: hidden;
}

.progress-mini__fill {
  height: 100%;
  background: var(--color-primary);
}

.main-task-card__subtask-count {
  font-size: 11px;
  color: var(--text-tertiary);
  background: var(--bg-tertiary);
  padding: 2px 8px;
  border-radius: 10px;
}

/* 子任务列表 */
.subtask-list {
  padding: 12px 16px 16px;
  background: var(--bg-card);
  border-top: 1px solid var(--border-light);
}

.subtask-empty {
  text-align: center;
  padding: 20px;
  color: var(--text-tertiary);
  font-size: 13px;
}

.subtask-row {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px dashed var(--border-light);
}

.subtask-row:last-child {
  border-bottom: none;
}

.subtask-row--done {
  opacity: 0.6;
}

.subtask-row--done .subtask-row__title {
  text-decoration: line-through;
}

.subtask-row__title {
  flex: 1;
  font-size: 13px;
}

.subtask-row__priority {
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 4px;
}

.subtask-row__assignee {
  width: 120px;
}

.subtask-row__assignee .el-select {
  width: 100%;
}

.subtask-row__due {
  font-size: 12px;
  color: var(--text-tertiary);
  min-width: 60px;
}

.subtask-row__progress {
  font-size: 11px;
  color: var(--text-secondary);
  min-width: 36px;
  text-align: right;
}

.no-main-tasks {
  text-align: center;
  padding: 32px;
  color: var(--text-tertiary);
}

/* 批量添加子任务弹窗 */
.batch-subtasks {
  max-height: 400px;
  overflow-y: auto;
}

.batch-subtasks__hint {
  font-size: 13px;
  color: var(--text-secondary);
  margin-bottom: 16px;
}

.batch-subtask-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.batch-subtask-row__num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg-tertiary);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: var(--text-secondary);
  flex-shrink: 0;
}

.batch-subtask-row__title {
  flex: 1;
}

.batch-subtask-row__assignee {
  width: 120px;
}

.batch-subtask-row__due {
  width: 120px;
}

.batch-subtask-row__priority {
  width: 80px;
}
</style>
