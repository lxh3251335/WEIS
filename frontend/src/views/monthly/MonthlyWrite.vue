<template>
  <div class="monthly-write">
    <!-- 顶部工具栏 -->
    <div class="mw-toolbar">
      <div class="mw-toolbar__left">
        <h1 class="mw-toolbar__title">{{ isEdit ? '编辑月报' : '写月报' }}</h1>
        <el-date-picker
          v-model="filterYearMonth"
          type="month"
          placeholder="选择月份"
          value-format="YYYY-MM"
          :disabled="isEdit"
          size="small"
          style="width: 140px"
          @change="handleMonthChange"
        />
      </div>
      <div class="mw-toolbar__right">
        <button
          class="mw-toolbar__btn mw-toolbar__btn--secondary"
          :disabled="importing"
          @click="handleImportWeekly"
        >
          <el-icon v-if="!importing"><Download /></el-icon>
          <el-icon v-else class="is-loading"><Loading /></el-icon>
          导入周报
        </button>
        <button class="mw-toolbar__btn mw-toolbar__btn--ghost" :disabled="loading" @click="handleSubmit('draft')">
          暂存草稿
        </button>
        <button class="mw-toolbar__btn mw-toolbar__btn--primary" :disabled="loading" @click="handleSubmit('submitted')">
          <template v-if="loading">
            <el-icon class="is-loading"><Loading /></el-icon>
          </template>
          <template v-else>提交月报</template>
        </button>
      </div>
    </div>

    <!-- 主要内容区域 - 双栏布局 -->
    <div class="mw-content">
      <!-- 左栏：核心内容 -->
      <div class="mw-main">
        <!-- 本月工作总结 -->
        <div class="mw-card mw-card--primary">
          <div class="mw-card__header">
            <span class="mw-card__icon">📋</span>
            <h3 class="mw-card__title">本月工作总结 <span class="mw-required">*</span></h3>
          </div>
          <textarea
            v-model="form.summary"
            class="mw-editor mw-editor--large"
            placeholder="详细描述本月完成的主要工作内容...&#10;&#10;建议格式：&#10;1. 【项目/模块】完成xxx功能开发&#10;2. 【优化】解决xxx性能问题&#10;3. 【协作】配合xxx完成联调"
          />
        </div>

        <!-- 关键成果 -->
        <div class="mw-card mw-card--success">
          <div class="mw-card__header">
            <span class="mw-card__icon">🏆</span>
            <h3 class="mw-card__title">关键成果</h3>
          </div>
          <textarea
            v-model="form.key_results"
            class="mw-editor mw-editor--medium"
            placeholder="描述本月取得的关键成果和里程碑...&#10;&#10;例如：&#10;- 完成xxx项目上线，用户增长20%&#10;- 优化系统性能，响应时间降低50%&#10;- 获得xxx认证/奖项"
          />
        </div>

        <!-- 下月计划 -->
        <div class="mw-card">
          <div class="mw-card__header">
            <span class="mw-card__icon">📅</span>
            <h3 class="mw-card__title">下月计划</h3>
          </div>
          <textarea
            v-model="form.next_month_plan"
            class="mw-editor mw-editor--medium"
            placeholder="规划下月要完成的重点工作...&#10;&#10;建议按优先级排列：&#10;P0: 必须完成的核心任务&#10;P1: 计划完成的重要任务&#10;P2: 尽量完成的辅助任务"
          />
        </div>
      </div>

      <!-- 右栏：辅助信息 -->
      <div class="mw-aside">
        <!-- 问题与建议 -->
        <div class="mw-card mw-card--warning">
          <div class="mw-card__header">
            <span class="mw-card__icon">⚠️</span>
            <h3 class="mw-card__title">问题与建议</h3>
            <span class="mw-card__badge">选填</span>
          </div>
          <textarea
            v-model="form.issues_suggestions"
            class="mw-editor"
            placeholder="工作中遇到的问题及改进建议...&#10;&#10;例如：&#10;- 资源不足：需要增加xx人力&#10;- 流程改进：建议优化xx流程&#10;- 技术债务：需要重构xx模块"
          />
        </div>

        <!-- 个人成长 -->
        <div class="mw-card mw-card--info">
          <div class="mw-card__header">
            <span class="mw-card__icon">🌱</span>
            <h3 class="mw-card__title">个人成长</h3>
            <span class="mw-card__badge">选填</span>
          </div>
          <textarea
            v-model="form.personal_growth"
            class="mw-editor"
            placeholder="本月个人技能提升、学习收获...&#10;&#10;例如：&#10;- 学习了xxx技术/框架&#10;- 阅读了《xxx》书籍&#10;- 参加了xxx培训/分享"
          />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { monthlyApi } from '@/api'
import { ElMessage } from 'element-plus'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const importing = ref(false)
const isEdit = computed(() => !!route.query.id)

const filterYearMonth = ref(dayjs().format('YYYY-MM'))

const form = ref({
  year: Number(dayjs().format('YYYY')),
  month: Number(dayjs().format('M')),
  summary: '',
  key_results: '',
  next_month_plan: '',
  issues_suggestions: '',
  personal_growth: '',
})

function handleMonthChange(val) {
  if (val) {
    const d = dayjs(val + '-01')
    form.value.year = d.year()
    form.value.month = d.month() + 1
  }
}

async function handleImportWeekly() {
  importing.value = true
  try {
    const res = await monthlyApi.importWeekly({
      year: form.value.year,
      month: form.value.month,
    })
    if (res.summary) {
      form.value.summary = res.summary
    }
    ElMessage.success('已导入本月周报内容')
  } catch {
    ElMessage.error('导入失败，请重试')
  } finally {
    importing.value = false
  }
}

async function handleSubmit(status) {
  if (!form.value.summary?.trim()) {
    ElMessage.warning('请填写本月工作总结')
    return
  }

  loading.value = true
  try {
    const payload = {
      ...form.value,
      status,
    }

    if (isEdit.value) {
      await monthlyApi.update(route.query.id, payload)
    } else {
      await monthlyApi.create(payload)
    }

    ElMessage.success(status === 'submitted' ? '提交成功' : '已暂存草稿')
    router.push('/monthly/my')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  if (route.query.id) {
    try {
      const report = await monthlyApi.get(route.query.id)
      filterYearMonth.value = `${report.year}-${String(report.month).padStart(2, '0')}`
      form.value.year = report.year
      form.value.month = report.month
      form.value.summary = report.summary || ''
      form.value.key_results = report.key_results || ''
      form.value.next_month_plan = report.next_month_plan || ''
      form.value.issues_suggestions = report.issues_suggestions || ''
      form.value.personal_growth = report.personal_growth || ''
    } catch {}
  }
})
</script>

<style scoped>
.monthly-write {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 60px);
  overflow: hidden;
}

/* ===== 顶部工具栏 ===== */
.mw-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-md) var(--space-xl);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border-light);
  flex-shrink: 0;
}

.mw-toolbar__left {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.mw-toolbar__title {
  font-size: var(--text-xl);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
}

.mw-toolbar__right {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.mw-toolbar__btn {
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

.mw-toolbar__btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.mw-toolbar__btn--secondary {
  background: var(--color-primary-bg);
  color: var(--color-primary);
  border: 1px solid var(--color-primary-lighter);
}

.mw-toolbar__btn--secondary:hover:not(:disabled) {
  background: var(--color-primary);
  color: #fff;
}

.mw-toolbar__btn--ghost {
  background: transparent;
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
}

.mw-toolbar__btn--ghost:hover:not(:disabled) {
  border-color: var(--color-border-hover);
  color: var(--color-text-primary);
}

.mw-toolbar__btn--primary {
  background: var(--color-primary);
  color: #fff;
}

.mw-toolbar__btn--primary:hover:not(:disabled) {
  background: var(--color-primary-dark);
}

/* ===== 主内容区 ===== */
.mw-content {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: var(--space-lg);
  padding: var(--space-lg);
  overflow: hidden;
  background: var(--color-bg);
}

.mw-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
  overflow-y: auto;
  padding-right: var(--space-sm);
}

.mw-aside {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
  overflow-y: auto;
  padding-right: var(--space-sm);
}

/* ===== 卡片 ===== */
.mw-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-lg);
  padding: var(--space-lg);
  display: flex;
  flex-direction: column;
}

.mw-card--primary {
  flex: 1;
  min-height: 200px;
  border-left: 3px solid var(--color-primary);
}

.mw-card--success {
  border-left: 3px solid var(--color-success);
}

.mw-card--warning {
  border-left: 3px solid var(--color-warning);
  flex: 1;
}

.mw-card--info {
  border-left: 3px solid #17a2b8;
  flex: 1;
}

.mw-card__header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-md);
  flex-shrink: 0;
}

.mw-card__icon {
  font-size: 18px;
}

.mw-card__title {
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
  flex: 1;
}

.mw-card__badge {
  font-size: 11px;
  padding: 2px 8px;
  background: var(--color-bg-muted);
  color: var(--color-text-tertiary);
  border-radius: var(--radius-full);
}

.mw-required {
  color: var(--color-danger);
  margin-left: 2px;
}

/* ===== 编辑器 ===== */
.mw-editor {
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

.mw-editor--large {
  min-height: 180px;
}

.mw-editor--medium {
  min-height: 140px;
}

.mw-editor::placeholder {
  color: var(--color-text-placeholder);
  line-height: 1.7;
}

.mw-editor:focus {
  border-color: var(--color-primary);
  background: var(--color-surface);
  box-shadow: 0 0 0 3px var(--color-primary-bg);
}

/* ===== 响应式 ===== */
@media (max-width: 1200px) {
  .mw-content {
    grid-template-columns: 1fr;
  }
  
  .mw-aside {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: var(--space-md);
  }
  
  .mw-card--primary {
    min-height: 180px;
  }
}

@media (max-width: 900px) {
  .mw-toolbar {
    flex-wrap: wrap;
    gap: var(--space-md);
  }
  
  .mw-toolbar__right {
    flex-wrap: wrap;
  }
  
  .mw-aside {
    grid-template-columns: 1fr;
  }
}

/* 滚动条美化 */
.mw-main::-webkit-scrollbar,
.mw-aside::-webkit-scrollbar {
  width: 6px;
}

.mw-main::-webkit-scrollbar-track,
.mw-aside::-webkit-scrollbar-track {
  background: transparent;
}

.mw-main::-webkit-scrollbar-thumb,
.mw-aside::-webkit-scrollbar-thumb {
  background: var(--color-border);
  border-radius: 3px;
}

.mw-main::-webkit-scrollbar-thumb:hover,
.mw-aside::-webkit-scrollbar-thumb:hover {
  background: var(--color-border-hover);
}
</style>
