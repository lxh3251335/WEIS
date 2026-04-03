<template>
  <div class="weekly-write">
    <!-- 顶部工具栏 -->
    <div class="ww-toolbar">
      <div class="ww-toolbar__left">
        <h1 class="ww-toolbar__title">{{ isEdit ? '编辑周报' : '写周报' }}</h1>
        <div class="ww-toolbar__week">
          <el-date-picker
            v-model="filterYear"
            type="year"
            placeholder="年份"
            value-format="YYYY"
            :disabled="isEdit"
            size="small"
            style="width: 100px"
          />
          <el-select v-model="form.week_number" placeholder="周次" :disabled="isEdit" size="small" style="width: 100px">
            <el-option
              v-for="w in weekOptions"
              :key="w"
              :label="`第 ${w} 周`"
              :value="w"
            />
          </el-select>
        </div>
      </div>
      <div class="ww-toolbar__right">
        <el-dropdown v-if="isManager" @command="handleImportDaily" :disabled="importing">
          <button class="ww-toolbar__btn ww-toolbar__btn--secondary">
            <el-icon v-if="!importing"><Download /></el-icon>
            <el-icon v-else class="is-loading"><Loading /></el-icon>
            导入日报 <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="personal">导入个人日报</el-dropdown-item>
              <el-dropdown-item command="team">导入团队日报</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
        <button
          v-else
          class="ww-toolbar__btn ww-toolbar__btn--secondary"
          :disabled="importing"
          @click="handleImportDaily('personal')"
        >
          <el-icon v-if="!importing"><Download /></el-icon>
          <el-icon v-else class="is-loading"><Loading /></el-icon>
          导入日报
        </button>
        <button
          class="ww-toolbar__btn ww-toolbar__btn--smart"
          :disabled="generating"
          @click="handleSmartGenerate"
        >
          <el-icon v-if="!generating"><MagicStick /></el-icon>
          <el-icon v-else class="is-loading"><Loading /></el-icon>
          智能生成
        </button>
        <button class="ww-toolbar__btn ww-toolbar__btn--ghost" :disabled="loading" @click="handleSubmit('draft')">
          暂存草稿
        </button>
        <button class="ww-toolbar__btn ww-toolbar__btn--primary" :disabled="loading" @click="handleSubmit('submitted')">
          <template v-if="loading">
            <el-icon class="is-loading"><Loading /></el-icon>
          </template>
          <template v-else>提交周报</template>
        </button>
      </div>
    </div>

    <!-- 主要内容区域 - 双栏布局 -->
    <div class="ww-content">
      <!-- 左栏：核心内容 -->
      <div class="ww-main">
        <!-- 本周工作总结 -->
        <div class="ww-card ww-card--primary">
          <div class="ww-card__header">
            <span class="ww-card__icon">📋</span>
            <h3 class="ww-card__title">本周工作总结 <span class="ww-required">*</span></h3>
          </div>
          <textarea
            v-model="form.summary"
            class="ww-editor ww-editor--large"
            placeholder="详细描述本周完成的主要工作内容...&#10;&#10;建议格式：&#10;1. 【项目/模块】完成xxx功能开发&#10;2. 【优化】解决xxx性能问题&#10;3. 【协作】配合xxx完成联调"
          />
        </div>

        <!-- 下周计划 -->
        <div class="ww-card">
          <div class="ww-card__header">
            <span class="ww-card__icon">📅</span>
            <h3 class="ww-card__title">下周计划</h3>
          </div>
          <textarea
            v-model="form.next_week_plan"
            class="ww-editor ww-editor--medium"
            placeholder="规划下周要完成的重点工作...&#10;&#10;建议按优先级排列：&#10;P0: 必须完成的核心任务&#10;P1: 计划完成的重要任务&#10;P2: 尽量完成的辅助任务"
          />
        </div>
      </div>

      <!-- 右栏：辅助信息 -->
      <div class="ww-aside">
        <!-- 项目进展 -->
        <div class="ww-card">
          <div class="ww-card__header">
            <span class="ww-card__icon">🚀</span>
            <h3 class="ww-card__title">项目进展</h3>
          </div>
          <textarea
            v-model="form.project_progress"
            class="ww-editor"
            placeholder="描述负责项目的整体进展..."
          />
        </div>

        <!-- 需要协调 -->
        <div class="ww-card ww-card--warning">
          <div class="ww-card__header">
            <span class="ww-card__icon">🤝</span>
            <h3 class="ww-card__title">需要协调</h3>
            <span class="ww-card__badge">选填</span>
          </div>
          <textarea
            v-model="form.coordination"
            class="ww-editor"
            placeholder="需要上级或跨部门协助的事项..."
          />
        </div>

        <!-- 心得建议 -->
        <div class="ww-card ww-card--info">
          <div class="ww-card__header">
            <span class="ww-card__icon">💡</span>
            <h3 class="ww-card__title">心得建议</h3>
            <span class="ww-card__badge">选填</span>
          </div>
          <textarea
            v-model="form.reflection"
            class="ww-editor"
            placeholder="工作心得、流程改进建议..."
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { weeklyApi } from '@/api'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'

dayjs.extend(isoWeek)

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const importing = ref(false)
const generating = ref(false)
const isEdit = computed(() => !!route.query.id)
const filterYear = ref(dayjs().format('YYYY'))

const isManager = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager'
})

const currentWeek = dayjs().isoWeek()

const form = ref({
  week_number: currentWeek,
  year: Number(dayjs().format('YYYY')),
  summary: '',
  next_week_plan: '',
  project_progress: '',
  coordination: '',
  reflection: '',
})

const weekOptions = computed(() => {
  const weeks = []
  for (let i = 1; i <= 53; i++) weeks.push(i)
  return weeks
})

async function handleImportDaily(scope = 'personal') {
  importing.value = true
  try {
    const res = await weeklyApi.importDaily({
      year: filterYear.value,
      week_number: form.value.week_number,
      scope: scope
    })
    if (res.summary) {
      if (form.value.summary) {
        form.value.summary += '\n\n' + res.summary
      } else {
        form.value.summary = res.summary
      }
    }
    ElMessage.success(scope === 'team' ? '已导入团队本周日报' : '已导入个人本周日报')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '导入失败，请重试')
  } finally {
    importing.value = false
  }
}

async function handleSmartGenerate() {
  generating.value = true
  try {
    const scope = isManager.value ? 'team' : 'personal'
    const res = await weeklyApi.smartGenerate({
      year: filterYear.value,
      week_number: form.value.week_number,
      scope: scope
    })
    
    // 填充表单
    form.value.summary = res.summary || ''
    if (res.next_week) {
      form.value.next_week_plan = res.next_week
    }
    
    ElMessage.success('已智能生成周报内容，请根据需要编辑完善')
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '生成失败，请重试')
  } finally {
    generating.value = false
  }
}

async function handleSubmit(status) {
  if (!form.value.summary?.trim()) {
    ElMessage.warning('请填写本周工作总结')
    return
  }

  loading.value = true
  try {
    const payload = {
      ...form.value,
      year: Number(filterYear.value),
      status,
    }

    if (isEdit.value) {
      await weeklyApi.update(route.query.id, payload)
    } else {
      await weeklyApi.create(payload)
    }

    ElMessage.success(status === 'submitted' ? '提交成功' : '已暂存草稿')
    router.push('/weekly/my')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  if (route.query.id) {
    try {
      const report = await weeklyApi.get(route.query.id)
      filterYear.value = String(report.year)
      form.value.week_number = report.week_number
      form.value.year = report.year
      form.value.summary = report.summary || ''
      form.value.next_week_plan = report.next_week_plan || ''
      form.value.project_progress = report.project_progress || ''
      form.value.coordination = report.coordination || ''
      form.value.reflection = report.reflection || ''
    } catch {}
  }
})
</script>

<style scoped>
.weekly-write {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px);
  overflow: hidden;
}

/* ===== 顶部工具栏 ===== */
.ww-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-md) var(--space-xl);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border-light);
  flex-shrink: 0;
}

.ww-toolbar__left {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.ww-toolbar__title {
  font-size: var(--text-xl);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
}

.ww-toolbar__week {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.ww-toolbar__right {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.ww-toolbar__btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 32px;
  padding: 0 var(--space-md);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
  border: none;
  white-space: nowrap;
}

.ww-toolbar__btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.ww-toolbar__btn--secondary {
  background: var(--color-primary-bg);
  color: var(--color-primary);
  border: 1px solid var(--color-primary-lighter);
}

.ww-toolbar__btn--secondary:hover:not(:disabled) {
  background: var(--color-primary);
  color: #fff;
}

.ww-toolbar__btn--smart {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.ww-toolbar__btn--smart:hover:not(:disabled) {
  box-shadow: 0 2px 8px rgba(102, 126, 234, 0.4);
}

.ww-toolbar__btn--ghost {
  background: transparent;
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
}

.ww-toolbar__btn--ghost:hover:not(:disabled) {
  border-color: var(--color-border-hover);
  color: var(--color-text-primary);
}

.ww-toolbar__btn--primary {
  background: var(--color-primary);
  color: #fff;
}

.ww-toolbar__btn--primary:hover:not(:disabled) {
  background: var(--color-primary-dark);
}

/* ===== 主内容区 ===== */
.ww-content {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: var(--space-lg);
  padding: var(--space-lg);
  overflow: hidden;
  background: var(--color-bg);
}

.ww-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  overflow-y: auto;
  padding-right: var(--space-sm);
}

.ww-aside {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  overflow-y: auto;
  padding-right: var(--space-sm);
}

/* ===== 卡片 ===== */
.ww-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  display: flex;
  flex-direction: column;
}

.ww-card--primary {
  flex: 1;
  min-height: 300px;
  border-left: 3px solid var(--color-primary);
}

.ww-card--warning {
  border-left: 3px solid var(--color-warning);
}

.ww-card--info {
  border-left: 3px solid #17a2b8;
}

.ww-card__header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-md);
  flex-shrink: 0;
}

.ww-card__icon {
  font-size: 18px;
}

.ww-card__title {
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
  flex: 1;
}

.ww-card__badge {
  font-size: 11px;
  padding: 2px 8px;
  background: var(--color-bg-muted);
  color: var(--color-text-tertiary);
  border-radius: var(--radius-full);
}

.ww-required {
  color: var(--color-danger);
  margin-left: 2px;
}

/* ===== 编辑器 ===== */
.ww-editor {
  flex: 1;
  width: 100%;
  min-height: 120px;
  padding: var(--space-md);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: var(--font-sans);
  color: var(--color-text-primary);
  background: var(--color-bg);
  resize: none;
  outline: none;
  transition: all var(--transition-fast);
  line-height: 1.7;
  box-sizing: border-box;
}

.ww-editor--large {
  min-height: 200px;
}

.ww-editor--medium {
  min-height: 160px;
}

.ww-editor::placeholder {
  color: var(--color-text-placeholder);
  line-height: 1.7;
}

.ww-editor:focus {
  border-color: var(--color-primary);
  background: var(--color-surface);
  box-shadow: 0 0 0 3px var(--color-primary-bg);
}

/* ===== 响应式 ===== */
@media (max-width: 1200px) {
  .ww-content {
    grid-template-columns: 1fr;
  }
  
  .ww-aside {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: var(--space-md);
  }
  
  .ww-card--primary {
    min-height: 250px;
  }
}

@media (max-width: 900px) {
  .ww-toolbar {
    flex-wrap: wrap;
    gap: var(--space-md);
  }
  
  .ww-toolbar__right {
    flex-wrap: wrap;
  }
  
  .ww-aside {
    grid-template-columns: 1fr;
  }
}

/* 滚动条美化 */
.ww-main::-webkit-scrollbar,
.ww-aside::-webkit-scrollbar {
  width: 6px;
}

.ww-main::-webkit-scrollbar-track,
.ww-aside::-webkit-scrollbar-track {
  background: transparent;
}

.ww-main::-webkit-scrollbar-thumb,
.ww-aside::-webkit-scrollbar-thumb {
  background: var(--color-border);
  border-radius: 3px;
}

.ww-main::-webkit-scrollbar-thumb:hover,
.ww-aside::-webkit-scrollbar-thumb:hover {
  background: var(--color-border-hover);
}
</style>
