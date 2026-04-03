<template>
  <div class="notion-write">
    <!-- 顶部 -->
    <header class="nw-header">
      <div class="nw-header__left">
        <h1 class="nw-title">{{ isEdit ? '编辑日报' : '工作日报' }}</h1>
        <el-date-picker
          v-model="form.report_date"
          type="date"
          placeholder="选择日期"
          value-format="YYYY-MM-DD"
          :disabled="isEdit"
          :clearable="false"
          class="nw-date-picker"
        />
      </div>
      <div class="nw-header__actions">
        <button v-if="!isEdit" class="nw-btn nw-btn--text" @click="copyYesterday" :disabled="copyLoading">
          <el-icon><DocumentCopy /></el-icon> 复制昨日
        </button>
        <button class="nw-btn nw-btn--text" @click="handleSubmit('draft')" :disabled="loading">
          暂存草稿
        </button>
        <button class="nw-btn nw-btn--primary" @click="handleSubmit('submitted')" :disabled="loading">
          {{ loading ? '提交中...' : '提交日报' }}
        </button>
      </div>
    </header>

    <main class="nw-main">
      <!-- 1. 今日完成 -->
      <section class="nw-section">
        <div class="nw-section-header">
          <h2 class="nw-section-title">
            <span class="nw-icon">✨</span> 今日完成
          </h2>
          <div class="nw-section-header__right">
            <!-- 快捷标签：提供一键创建带标签的任务项 -->
            <div v-if="frequentTags.length" class="nw-quick-tags">
              <span class="nw-quick-tags__label">快捷：</span>
              <button v-for="tag in frequentTags" :key="tag.id" class="nw-quick-tag" @click="addItemWithTag(tag)">
                + {{ tag.name }}
              </button>
            </div>
            <button class="nw-add-btn-header" @click="addItem">
              <el-icon><Plus /></el-icon> 新增内容
            </button>
          </div>
        </div>

        <div class="nw-list">
          <div v-for="(item, idx) in form.items" :key="item._key" class="nw-row">
            <div class="nw-row__handle">{{ idx + 1 }}.</div>
            <div class="nw-row__main">
              <textarea
                v-model="item.content"
                class="nw-input nw-textarea"
                placeholder="输入完成的工作内容... (Ctrl+Enter新建)"
                rows="1"
                @input="autoResize($event)"
                @keydown.ctrl.enter="addItem"
              />
            </div>
            <div class="nw-row__meta">
              <!-- 任务关联选择 -->
              <el-select
                v-model="item.task_id"
                filterable
                clearable
                placeholder="关联任务"
                class="nw-task-select"
                @change="onTaskSelect(item, $event)"
              >
                <el-option
                  v-for="t in myTasks"
                  :key="t.id"
                  :label="t.title"
                  :value="t.id"
                >
                  <span class="task-option">
                    <span v-if="t.parent_id" class="task-option__sub">子</span>
                    <span v-else-if="t.is_parent" class="task-option__main">主</span>
                    <span class="task-option__priority" :class="`p-${t.priority}`">{{ t.priority === 'urgent' ? '!' : '' }}</span>
                    <span class="task-option__title">{{ t.title }}</span>
                    <span class="task-option__progress">{{ t.progress }}%</span>
                  </span>
                </el-option>
              </el-select>

              <!-- 标签选择：胶囊样式，支持打字回车快速创建 -->
              <el-select
                v-model="item.tag_name"
                filterable
                allow-create
                default-first-option
                clearable
                placeholder="+标签可输入"
                class="nw-tag-select"
                @change="() => item.tag_id = null"
              >
                <el-option-group v-for="g in groupedTags" :key="g.category_name" :label="g.category_name">
                  <el-option v-for="t in g.tags" :key="t.id" :label="t.name" :value="t.name" />
                </el-option-group>
              </el-select>
              
              <!-- 进度控制：带 +- 按钮 -->
              <div class="nw-progress-ctrl">
                <button class="nw-progress-ctrl__btn" @click="item.progress = Math.max(0, item.progress - 10)" tabindex="-1">-</button>
                <input
                  v-model.number="item.progress"
                  type="number"
                  min="0"
                  max="100"
                  step="10"
                  class="nw-progress-ctrl__input"
                />
                <span class="nw-progress-ctrl__unit">%</span>
                <button class="nw-progress-ctrl__btn" @click="item.progress = Math.min(100, item.progress + 10)" tabindex="-1">+</button>
              </div>

              <button class="nw-row__del" @click="removeItem(idx)" :disabled="form.items.length <= 1" title="删除">
                <el-icon><Close /></el-icon>
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- 2. 今日遇到问题及解决方案 -->
      <section class="nw-section">
        <div class="nw-section-header">
          <h2 class="nw-section-title">
            <span class="nw-icon">🛠️</span> 问题与解决方案
          </h2>
          <div class="nw-section-header__right">
            <button class="nw-add-btn-header" @click="addIssue">
              <el-icon><Plus /></el-icon> 新增问题
            </button>
          </div>
        </div>
        <div class="nw-list">
          <div v-for="(issue, idx) in form.issues" :key="issue._key" class="nw-row nw-row--issue">
            <div class="nw-row__handle">{{ idx + 1 }}.</div>
            <div class="nw-row__main nw-row__main--split">
              <textarea
                v-model="issue.problem"
                class="nw-input nw-textarea"
                placeholder="输入遇到问题... (Ctrl+Enter新建)"
                rows="1"
                @input="autoResize($event)"
              />
              <div class="nw-divider"></div>
              <textarea
                v-model="issue.solution"
                class="nw-input nw-textarea"
                placeholder="输入解决方案..."
                rows="1"
                @input="autoResize($event)"
                @keydown.ctrl.enter="addIssue"
              />
            </div>
            <div class="nw-row__meta">
              <!-- 进度控制：带 +- 按钮 -->
              <div class="nw-progress-ctrl">
                <button class="nw-progress-ctrl__btn" @click="issue.progress = Math.max(0, issue.progress - 10)" tabindex="-1">-</button>
                <input
                  v-model.number="issue.progress"
                  type="number"
                  min="0"
                  max="100"
                  step="10"
                  class="nw-progress-ctrl__input"
                />
                <span class="nw-progress-ctrl__unit">%</span>
                <button class="nw-progress-ctrl__btn" @click="issue.progress = Math.min(100, issue.progress + 10)" tabindex="-1">+</button>
              </div>
              <button class="nw-row__del" @click="removeIssue(idx)" title="删除">
                <el-icon><Close /></el-icon>
              </button>
            </div>
          </div>
        </div>
      </section>

      <!-- 3. 明日工作计划 -->
      <section class="nw-section">
        <h2 class="nw-section-title">
          <span class="nw-icon">📅</span> 明日计划
        </h2>
        <div class="nw-plan-grid">
          <div class="nw-plan-card">
            <h3 class="nw-plan-title"><span class="dot dot-red"></span>优先事项</h3>
            <textarea
              v-model="form.plan_priority"
              class="nw-input nw-textarea nw-textarea--plan"
              placeholder="1.&#10;2.&#10;3.&#10;必须完成的核心任务..."
              rows="4"
              @input="autoResize($event)"
            />
          </div>
          <div class="nw-plan-card">
            <h3 class="nw-plan-title"><span class="dot dot-blue"></span>常规事项</h3>
            <textarea
              v-model="form.plan_regular"
              class="nw-input nw-textarea nw-textarea--plan"
              placeholder="日常例行推进的工作..."
              rows="4"
              @input="autoResize($event)"
            />
          </div>
          <div class="nw-plan-card">
            <h3 class="nw-plan-title"><span class="dot dot-gray"></span>待跟进</h3>
            <textarea
              v-model="form.plan_followup"
              class="nw-input nw-textarea nw-textarea--plan"
              placeholder="需要跟进、协调或等待他人反馈的事项..."
              rows="4"
              @input="autoResize($event)"
            />
          </div>
        </div>
      </section>

      <!-- 4. 备注/心得 & 附件 -->
      <section class="nw-section">
        <h2 class="nw-section-title">
          <span class="nw-icon">💡</span> 其他备注 / 心得
        </h2>
        <textarea
          v-model="form.remark"
          class="nw-input nw-textarea nw-textarea--bg"
          placeholder="有什么想要补充或分享的经验心得？"
          rows="3"
          @input="autoResize($event)"
        />
        
        <div class="nw-upload-area" style="margin-top: 16px;">
          <input ref="fileInputRef" type="file" multiple hidden @change="handleFileSelect" />
          <button class="nw-btn nw-btn--outline" @click="triggerFileInput">
            <el-icon><Upload /></el-icon> 添加附件
          </button>
          <div v-if="fileList.length" class="nw-files">
            <span v-for="(f, i) in fileList" :key="i" class="nw-file-item">
              {{ f.name }}
              <el-icon class="nw-file-del" @click="removeFile(i)"><Close /></el-icon>
            </span>
          </div>
        </div>
      </section>

    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { dailyApi, tagApi, uploadApi, taskApi } from '@/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const copyLoading = ref(false)
const groupedTags = ref([])
const frequentTags = ref([])
const myTasks = ref([])
const fileList = ref([])
const uploadedAttachments = ref([])
const isEdit = computed(() => !!route.query.id)
const fileInputRef = ref(null)

let keyCounter = 0
const genKey = () => ++keyCounter

const form = ref({
  report_date: dayjs().format('YYYY-MM-DD'),
  items: [createEmptyItem()],
  issues: [],
  plan_priority: '',
  plan_regular: '',
  plan_followup: '',
  remark: '',
})

function createEmptyItem() {
  return { _key: genKey(), tag_name: '', tag_id: null, task_id: null, content: '', progress: 100, sync_task_progress: true }
}

function createEmptyIssue() {
  return { _key: genKey(), problem: '', solution: '', progress: 100 }
}

function autoResize(e) {
  const el = e.target
  el.style.height = 'auto'
  el.style.height = el.scrollHeight + 'px'
}

function addItem() {
  form.value.items.push(createEmptyItem())
  nextTick(() => {
    const textareas = document.querySelectorAll('.nw-list .nw-textarea')
    if (textareas.length) {
      textareas[textareas.length - 1].focus()
    }
  })
}

function addItemWithTag(tag) {
  const item = createEmptyItem()
  item.tag_name = tag.name
  item.tag_id = tag.id
  form.value.items.push(item)
  nextTick(() => {
    const textareas = document.querySelectorAll('.nw-list .nw-textarea')
    if (textareas.length) {
      textareas[textareas.length - 1].focus()
    }
  })
}

function removeItem(idx) {
  form.value.items.splice(idx, 1)
}

function onTaskSelect(item, taskId) {
  if (taskId) {
    const task = myTasks.value.find(t => t.id === taskId)
    if (task) {
      item.progress = task.progress
      item.sync_task_progress = true
      if (!item.content) {
        item.content = task.title
      }
    }
  } else {
    item.sync_task_progress = false
  }
}

function addIssue() {
  form.value.issues.push(createEmptyIssue())
}

function removeIssue(idx) {
  form.value.issues.splice(idx, 1)
}

function triggerFileInput() {
  fileInputRef.value?.click()
}

function handleFileSelect(e) {
  const files = Array.from(e.target.files || [])
  for (const file of files.slice(0, 5 - fileList.value.length)) {
    if (file.size > 20 * 1024 * 1024) continue
    fileList.value.push({ name: file.name, file, status: 'pending' })
  }
  e.target.value = ''
}

function removeFile(idx) {
  fileList.value.splice(idx, 1)
}

async function copyYesterday() {
  copyLoading.value = true
  try {
    const report = await dailyApi.copyYesterday()
    if (!report) {
      ElMessage.info('未找到近期日报')
      return
    }
    form.value.items = report.items.map(i => ({
      _key: genKey(),
      tag_name: i.tag_name || '',
      tag_id: i.tag_id,
      content: i.content,
      progress: i.progress !== undefined ? i.progress : 100,
    }))
    if (form.value.items.length === 0) form.value.items.push(createEmptyItem())
    ElMessage.success('已导入近期工作项')
  } catch (err) {
    ElMessage.error('复制失败')
  } finally {
    copyLoading.value = false
  }
}

async function handleSubmit(status) {
  const validItems = form.value.items.filter(i => i.content.trim())
  if (validItems.length === 0 && status === 'submitted') {
    ElMessage.warning('请至少填写一条今日完成内容')
    return
  }

  loading.value = true
  try {
    const validIssues = form.value.issues.filter(i => i.problem.trim() || i.solution.trim())
    const issuesJson = validIssues.length > 0 ? JSON.stringify(validIssues) : null

    const payload = {
      report_date: form.value.report_date,
      items: validItems.map((item, idx) => ({
        tag_name: item.tag_name,
        tag_id: item.tag_id,
        task_id: item.task_id,
        sync_task_progress: item.sync_task_progress && !!item.task_id,
        content: item.content,
        progress: item.progress || 0,
        status: item.progress >= 100 ? 'completed' : 'in_progress',
        sort_order: idx,
      })),
      issues: issuesJson,
      plan_priority: form.value.plan_priority,
      plan_regular: form.value.plan_regular,
      plan_followup: form.value.plan_followup,
      remark: form.value.remark,
      status,
    }

    let report
    if (isEdit.value) {
      report = await dailyApi.update(route.query.id, payload)
    } else {
      report = await dailyApi.create(payload)
    }

    // 上传附件
    for (const f of fileList.value) {
      if (f.status === 'pending' && f.file) {
        try {
          const res = await uploadApi.upload(f.file, 'daily', 0)
          await uploadApi.bindReport(res.id, report.id)
        } catch {}
      }
    }

    ElMessage.success(status === 'submitted' ? '提交成功' : '已暂存')
    router.push('/daily/my')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  try {
    const [grouped, frequent, tasks] = await Promise.all([
      tagApi.listGrouped(),
      tagApi.listFrequent(),
      taskApi.listMy({ include_done: false }),
    ])
    groupedTags.value = grouped
    frequentTags.value = frequent.slice(0, 6)
    myTasks.value = tasks
  } catch {}

  if (route.query.id) {
    try {
      const report = await dailyApi.get(route.query.id)
      form.value.report_date = report.report_date
      form.value.plan_priority = report.plan_priority || ''
      form.value.plan_regular = report.plan_regular || ''
      form.value.plan_followup = report.plan_followup || ''
      form.value.remark = report.remark || ''
      
      try {
        if (report.issues) {
          const parsedIssues = JSON.parse(report.issues)
          if (Array.isArray(parsedIssues)) {
            form.value.issues = parsedIssues.map(i => ({ 
              ...i, 
              _key: genKey(),
              progress: i.progress !== undefined ? i.progress : 100 
            }))
          }
        }
      } catch (e) {
        console.error('Failed to parse issues JSON', e)
      }

      form.value.items = report.items.map(i => ({
        _key: genKey(),
        tag_name: i.tag_name || '',
        tag_id: i.tag_id,
        task_id: i.task_id,
        content: i.content,
        progress: i.progress !== undefined ? i.progress : 100,
        sync_task_progress: false,
      }))
      if (form.value.items.length === 0) form.value.items.push(createEmptyItem())
      
      nextTick(() => {
        document.querySelectorAll('.nw-textarea').forEach(el => autoResize({ target: el }))
      })
    } catch {}
  }
})
</script>

<style scoped>
.notion-write {
  max-width: 960px;
  margin: 0 auto;
  padding: 40px 60px 100px;
  color: #37352f;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, "Apple Color Emoji", Arial, sans-serif;
}

/* ===== Typography & Core ===== */
.nw-title {
  font-size: 32px;
  font-weight: 700;
  margin: 0;
  letter-spacing: -0.02em;
}

.nw-section {
  margin-bottom: 32px;
  padding-bottom: 32px;
  border-bottom: 1px dashed rgba(55, 53, 47, 0.16);
}

.nw-section:last-child {
  border-bottom: none;
}

.nw-section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  margin-bottom: 16px;
  padding-bottom: 8px;
}

.nw-section-header__right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.nw-add-btn-header {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  color: rgba(55, 53, 47, 0.6);
  font-size: 13px;
  background: rgba(55, 53, 47, 0.04);
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}
.nw-add-btn-header:hover {
  background: rgba(55, 53, 47, 0.08);
  color: #37352f;
}

.nw-section-title {
  font-size: 20px;
  font-weight: 600;
  display: flex;
  align-items: center;
  margin: 0;
}

.nw-icon {
  margin-right: 8px;
  font-size: 22px;
}

/* ===== Quick Tags ===== */
.nw-quick-tags {
  display: flex;
  align-items: center;
  gap: 8px;
  padding-bottom: 2px;
}
.nw-quick-tags__label {
  font-size: 13px;
  color: rgba(55, 53, 47, 0.5);
}
.nw-quick-tag {
  padding: 2px 8px;
  font-size: 12px;
  background: rgba(55, 53, 47, 0.06);
  border: none;
  border-radius: 12px;
  color: rgba(55, 53, 47, 0.8);
  cursor: pointer;
  transition: background 0.2s;
}
.nw-quick-tag:hover {
  background: rgba(55, 53, 47, 0.12);
  color: #37352f;
}

/* ===== Shared Inputs ===== */
.nw-input {
  width: 100%;
  border: 1px solid transparent;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: 15px;
  padding: 6px 8px;
  border-radius: 4px;
  transition: background 0.2s, border-color 0.2s;
  outline: none;
}

.nw-input::placeholder {
  color: rgba(55, 53, 47, 0.4);
}

.nw-input:hover {
  background: rgba(55, 53, 47, 0.04);
}

.nw-input:focus {
  background: #fff;
  border-color: rgba(55, 53, 47, 0.16);
  box-shadow: 0 0 0 2px rgba(46, 170, 220, 0.2);
}

.nw-textarea {
  resize: none;
  line-height: 1.5;
  overflow: hidden;
}

.nw-textarea--bg {
  background: rgba(55, 53, 47, 0.03);
  border: 1px solid rgba(55, 53, 47, 0.06);
}
.nw-textarea--bg:hover {
  background: rgba(55, 53, 47, 0.06);
}
.nw-textarea--bg:focus {
  background: #fff;
}

/* ===== Buttons ===== */
.nw-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 4px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid transparent;
}

.nw-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.nw-btn--text {
  background: transparent;
  color: rgba(55, 53, 47, 0.65);
}
.nw-btn--text:hover:not(:disabled) {
  background: rgba(55, 53, 47, 0.08);
  color: #37352f;
}

.nw-btn--outline {
  border-color: rgba(55, 53, 47, 0.16);
  background: #fff;
}
.nw-btn--outline:hover {
  background: rgba(55, 53, 47, 0.04);
}

.nw-btn--primary {
  background: #2eaadc;
  color: #fff;
}
.nw-btn--primary:hover:not(:disabled) {
  background: #2099c8;
}

.nw-add-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  padding: 6px 8px;
  color: rgba(55, 53, 47, 0.5);
  font-size: 14px;
  background: transparent;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}
.nw-add-btn:hover {
  background: rgba(55, 53, 47, 0.08);
  color: #37352f;
}

/* ===== Header ===== */
.nw-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 40px;
  position: sticky;
  top: 0;
  background: rgba(255,255,255,0.9);
  backdrop-filter: blur(8px);
  padding: 16px 0;
  z-index: 10;
  margin-top: -40px; /* offset padding */
}

.nw-header__left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.nw-header__actions {
  display: flex;
  gap: 8px;
}

.nw-date-picker :deep(.el-input__wrapper) {
  box-shadow: none !important;
  background: transparent;
  padding: 0 8px;
  font-size: 15px;
  color: rgba(55, 53, 47, 0.65);
  border-radius: 4px;
}
.nw-date-picker :deep(.el-input__wrapper:hover) {
  background: rgba(55, 53, 47, 0.06);
}
.nw-date-picker :deep(.el-input__inner) {
  font-weight: 600;
  cursor: pointer;
  color: #37352f;
}

/* ===== 1. Today List ===== */
.nw-list {
  display: flex;
  flex-direction: column;
}

.nw-row {
  display: flex;
  align-items: flex-start;
  padding: 4px 0;
}

.nw-row__handle {
  width: 28px;
  padding-top: 6px;
  color: rgba(55, 53, 47, 0.3);
  font-size: 14px;
  text-align: right;
  margin-right: 8px;
  user-select: none;
}

.nw-row__main {
  flex: 1;
  min-width: 0;
}

.nw-row__main--split {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.nw-divider {
  height: 1px;
  background: rgba(55, 53, 47, 0.06);
  margin: 0 8px;
}

.nw-row__meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-left: 16px;
  padding-top: 4px;
}

/* 任务关联选择 */
.nw-task-select {
  width: 140px;
}
.nw-task-select :deep(.el-input__wrapper) {
  box-shadow: none !important;
  background: rgba(46, 170, 220, 0.08);
  border-radius: 6px;
  padding: 0 10px;
  height: 26px;
}
.nw-task-select :deep(.el-input__wrapper:hover),
.nw-task-select :deep(.el-input__wrapper.is-focus) {
  background: rgba(46, 170, 220, 0.15);
}
.nw-task-select :deep(.el-input__inner) {
  font-size: 12px;
  color: #2eaadc;
  height: 26px;
  line-height: 26px;
}
.nw-task-select :deep(.el-input__inner::placeholder) {
  color: rgba(46, 170, 220, 0.6);
}

.task-option {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
}
.task-option__main {
  font-size: 10px;
  padding: 1px 4px;
  border-radius: 3px;
  background: var(--color-primary, #2eaadc);
  color: #fff;
  flex-shrink: 0;
}
.task-option__sub {
  font-size: 10px;
  padding: 1px 4px;
  border-radius: 3px;
  background: rgba(46, 170, 220, 0.2);
  color: #2eaadc;
  flex-shrink: 0;
}
.task-option__priority {
  font-weight: bold;
  color: #dc2626;
}
.task-option__title {
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
}
.task-option__progress {
  font-size: 11px;
  color: rgba(55, 53, 47, 0.5);
}

/* 标签：胶囊设计 */
.nw-tag-select {
  width: 110px;
}
.nw-tag-select :deep(.el-input__wrapper) {
  box-shadow: none !important;
  background: rgba(55, 53, 47, 0.06);
  border-radius: 14px; /* 胶囊圆角 */
  padding: 0 10px;
  height: 26px;
}
.nw-tag-select :deep(.el-input__wrapper:hover),
.nw-tag-select :deep(.el-input__wrapper.is-focus) {
  background: rgba(55, 53, 47, 0.12);
}
.nw-tag-select :deep(.el-input__inner) {
  font-size: 12px;
  color: rgba(55, 53, 47, 0.8);
  height: 26px;
  line-height: 26px;
}

/* 进度控制：带+- */
.nw-progress-ctrl {
  display: flex;
  align-items: center;
  background: rgba(55, 53, 47, 0.04);
  border-radius: 6px;
  height: 28px;
  overflow: hidden;
  border: 1px solid transparent;
}
.nw-progress-ctrl:hover,
.nw-progress-ctrl:focus-within {
  background: #fff;
  border-color: rgba(55, 53, 47, 0.16);
}
.nw-progress-ctrl--bg {
  background: #fff;
  border-color: rgba(55, 53, 47, 0.16);
}

.nw-progress-ctrl__btn {
  width: 24px;
  height: 100%;
  background: transparent;
  border: none;
  color: rgba(55, 53, 47, 0.6);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}
.nw-progress-ctrl__btn:hover {
  background: rgba(55, 53, 47, 0.08);
  color: #37352f;
}

.nw-progress-ctrl__input {
  width: 32px;
  height: 100%;
  border: none;
  background: transparent;
  text-align: center;
  font-size: 13px;
  color: #37352f;
  outline: none;
  padding: 0;
  -moz-appearance: textfield;
}
.nw-progress-ctrl__input::-webkit-outer-spin-button,
.nw-progress-ctrl__input::-webkit-inner-spin-button {
  -webkit-appearance: none;
  margin: 0;
}

.nw-progress-ctrl__unit {
  color: rgba(55, 53, 47, 0.5);
  font-size: 12px;
  padding-right: 6px;
  pointer-events: none;
}

.nw-row__del {
  color: rgba(55, 53, 47, 0.3);
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
  opacity: 0;
  transition: opacity 0.2s, background 0.2s;
  height: 28px;
  width: 28px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.nw-row:hover .nw-row__del,
.nw-issue-card:hover .nw-row__del {
  opacity: 1;
}
.nw-row__del:hover {
  background: rgba(55, 53, 47, 0.08);
  color: #e03e3e;
}
.nw-row__del:disabled {
  display: none;
}

/* ===== 2. Issues ===== */
.nw-issues {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.nw-issue-card {
  padding: 16px;
  border: 1px solid rgba(55, 53, 47, 0.09);
  border-radius: 6px;
  background: rgba(255, 255, 255, 0.5);
}

.nw-issue-card__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.nw-issue-index {
  font-size: 13px;
  font-weight: 600;
  color: rgba(55, 53, 47, 0.65);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.nw-issue-grid {
  display: flex;
  gap: 16px;
  align-items: flex-start;
}

.nw-issue-col {
  flex: 1;
}
.nw-issue-col--small {
  flex: 0 0 110px;
}

.nw-label {
  display: block;
  font-size: 12px;
  color: rgba(55, 53, 47, 0.6);
  margin-bottom: 6px;
}

/* ===== 3. Tomorrow's Plan ===== */
.nw-plan-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 24px;
}

.nw-plan-title {
  font-size: 15px;
  font-weight: 600;
  margin: 0 0 12px 0;
  display: flex;
  align-items: center;
}

.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
}
.dot-red { background: #e03e3e; }
.dot-blue { background: #2eaadc; }
.dot-gray { background: rgba(55, 53, 47, 0.3); }

.nw-textarea--plan {
  background: rgba(55, 53, 47, 0.02);
  border: 1px solid rgba(55, 53, 47, 0.05);
  min-height: 120px;
}

/* ===== Attachments ===== */
.nw-files {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.nw-file-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  background: rgba(55, 53, 47, 0.06);
  border-radius: 4px;
  font-size: 13px;
}

.nw-file-del {
  cursor: pointer;
  color: rgba(55, 53, 47, 0.4);
}
.nw-file-del:hover {
  color: #e03e3e;
}

/* ===== Responsive ===== */
@media (max-width: 768px) {
  .notion-write {
    padding: 24px;
  }
  .nw-section-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }
  .nw-row {
    flex-direction: column;
  }
  .nw-row__meta {
    margin-left: 36px;
    margin-top: 8px;
  }
  .nw-issue-grid {
    flex-direction: column;
  }
  .nw-issue-col--small {
    flex: none;
    width: auto;
  }
  .nw-plan-grid {
    grid-template-columns: 1fr;
  }
}
</style>
