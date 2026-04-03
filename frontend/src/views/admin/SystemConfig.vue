<template>
  <div class="system-config">
    <PageHeader title="系统配置" subtitle="管理系统全局参数与数据导出" />

    <div v-loading="loading" class="config-sections">
      <!-- 日报设置 -->
      <section class="config-card">
        <h2 class="card-title">日报设置</h2>
        <div class="form-grid">
          <div class="form-item">
            <label class="form-label">日报截止时间</label>
            <el-time-picker
              v-model="form.daily_deadline"
              format="HH:mm"
              value-format="HH:mm"
              placeholder="选择截止时间"
              style="width: 180px"
            />
          </div>
          <div class="form-item">
            <label class="form-label">允许补交</label>
            <el-switch v-model="form.allow_late_submit" />
          </div>
          <div class="form-item form-item--full">
            <label class="form-label">日报可见性</label>
            <el-radio-group v-model="form.daily_visibility">
              <el-radio value="all">全员公开</el-radio>
              <el-radio value="department">部门公开</el-radio>
              <el-radio value="team">团队公开</el-radio>
              <el-radio value="leader_only">仅上级可见</el-radio>
            </el-radio-group>
          </div>
        </div>
      </section>

      <!-- 周报月报设置 -->
      <section class="config-card">
        <h2 class="card-title">周报月报设置</h2>
        <div class="form-grid">
          <div class="form-item">
            <label class="form-label">周报截止</label>
            <el-input v-model="form.weekly_deadline" placeholder="如: 周日 23:59" style="width: 220px" />
          </div>
          <div class="form-item">
            <label class="form-label">月报截止</label>
            <el-input v-model="form.monthly_deadline" placeholder="如: 次月5日" style="width: 220px" />
          </div>
        </div>
      </section>

      <!-- 排名与公示 -->
      <section class="config-card">
        <h2 class="card-title">排名与公示设置</h2>
        <div class="form-grid">
          <div class="form-item">
            <label class="form-label">显示排名榜</label>
            <el-switch v-model="form.show_ranking" />
          </div>
          <div class="form-item">
            <label class="form-label">显示未提交公示</label>
            <el-switch v-model="form.show_unsubmitted" />
          </div>
        </div>
      </section>

      <!-- 工作日设置 -->
      <section class="config-card">
        <h2 class="card-title">工作日设置</h2>
        <div class="weekday-group">
          <el-checkbox
            v-for="day in weekdays"
            :key="day.value"
            v-model="form.workdays[day.value]"
            :label="day.label"
            class="weekday-checkbox"
          />
        </div>
      </section>

      <!-- 数据导出 -->
      <section class="config-card">
        <h2 class="card-title">数据导出</h2>
        <div class="export-rows">
          <div class="export-row">
            <span class="export-label">导出日报数据</span>
            <div class="export-controls">
              <el-date-picker
                v-model="exportDailyRange"
                type="daterange"
                range-separator="至"
                start-placeholder="开始日期"
                end-placeholder="结束日期"
                value-format="YYYY-MM-DD"
                style="width: 280px"
              />
              <el-button :loading="exportingDaily" @click="handleExportDaily">
                <el-icon><Download /></el-icon>
                导出
              </el-button>
            </div>
          </div>
          <div class="export-divider" />
          <div class="export-row">
            <span class="export-label">导出统计数据</span>
            <div class="export-controls">
              <el-date-picker
                v-model="exportStatsMonth"
                type="month"
                placeholder="选择月份"
                value-format="YYYY-MM"
                style="width: 180px"
              />
              <el-button :loading="exportingStats" @click="handleExportStats">
                <el-icon><Download /></el-icon>
                导出
              </el-button>
            </div>
          </div>
        </div>
      </section>
    </div>

    <!-- 底部保存 -->
    <div class="save-bar">
      <el-button type="primary" size="large" :loading="saving" @click="handleSave">
        保存配置
      </el-button>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Download } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import { configApi, exportApi } from '@/api'

const loading = ref(false)
const saving = ref(false)
const exportingDaily = ref(false)
const exportingStats = ref(false)
const exportDailyRange = ref(null)
const exportStatsMonth = ref(null)

const weekdays = [
  { value: 'mon', label: '周一' },
  { value: 'tue', label: '周二' },
  { value: 'wed', label: '周三' },
  { value: 'thu', label: '周四' },
  { value: 'fri', label: '周五' },
  { value: 'sat', label: '周六' },
  { value: 'sun', label: '周日' },
]

const form = reactive({
  daily_deadline: '10:00',
  allow_late_submit: false,
  daily_visibility: 'all',
  weekly_deadline: '周日 23:59',
  monthly_deadline: '次月5日',
  show_ranking: true,
  show_unsubmitted: true,
  workdays: {
    mon: true,
    tue: true,
    wed: true,
    thu: true,
    fri: true,
    sat: false,
    sun: false,
  },
})

async function loadConfig() {
  loading.value = true
  try {
    const data = await configApi.getAll()
    if (data) {
      Object.keys(form).forEach((key) => {
        if (data[key] !== undefined) {
          if (key === 'workdays' && typeof data[key] === 'object') {
            Object.assign(form.workdays, data[key])
          } else {
            form[key] = data[key]
          }
        }
      })
    }
  } catch {
    /* 首次可能无配置 */
  } finally {
    loading.value = false
  }
}

async function handleSave() {
  saving.value = true
  try {
    await configApi.update({ ...form })
    ElMessage.success('配置已保存')
  } catch {
    ElMessage.error('保存失败，请重试')
  } finally {
    saving.value = false
  }
}

function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

async function handleExportDaily() {
  if (!exportDailyRange.value || exportDailyRange.value.length < 2) {
    ElMessage.warning('请选择日期范围')
    return
  }
  exportingDaily.value = true
  try {
    const blob = await exportApi.dailyReports({
      start_date: exportDailyRange.value[0],
      end_date: exportDailyRange.value[1],
    })
    downloadBlob(blob, `日报数据_${exportDailyRange.value[0]}_${exportDailyRange.value[1]}.xlsx`)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败')
  } finally {
    exportingDaily.value = false
  }
}

async function handleExportStats() {
  if (!exportStatsMonth.value) {
    ElMessage.warning('请选择月份')
    return
  }
  exportingStats.value = true
  try {
    const blob = await exportApi.stats({ month: exportStatsMonth.value })
    downloadBlob(blob, `统计数据_${exportStatsMonth.value}.xlsx`)
    ElMessage.success('导出成功')
  } catch {
    ElMessage.error('导出失败')
  } finally {
    exportingStats.value = false
  }
}

onMounted(loadConfig)
</script>

<style scoped>
.system-config {
  padding: var(--space-2xl);
  max-width: 860px;
  margin: 0 auto;
}

.config-sections {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
}

/* 卡片 */
.config-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-2xl);
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--color-text-primary);
  margin-bottom: var(--space-xl);
  padding-bottom: var(--space-md);
  border-bottom: 1px solid var(--color-divider);
}

/* 表单网格 */
.form-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-xl) var(--space-3xl);
  align-items: start;
}

.form-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.form-item--full {
  grid-column: 1 / -1;
}

.form-label {
  font-size: 13px;
  font-weight: 500;
  color: var(--color-text-secondary);
}

/* 工作日 */
.weekday-group {
  display: flex;
  gap: var(--space-xl);
  flex-wrap: wrap;
}

.weekday-checkbox {
  margin-right: 0 !important;
}

/* 数据导出 */
.export-rows {
  display: flex;
  flex-direction: column;
  gap: var(--space-lg);
}

.export-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-lg);
  flex-wrap: wrap;
}

.export-label {
  font-size: 14px;
  font-weight: 500;
  color: var(--color-text-primary);
  white-space: nowrap;
}

.export-controls {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.export-divider {
  height: 1px;
  background: var(--color-divider);
}

/* 保存栏 */
.save-bar {
  margin-top: var(--space-2xl);
  display: flex;
  justify-content: flex-end;
}
</style>
