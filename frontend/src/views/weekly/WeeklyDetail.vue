<template>
  <div class="weekly-detail" v-loading="loading">
    <template v-if="report">
      <PageHeader :title="`第 ${report.week_number} 周 周报`" :subtitle="dateRangeText">
        <button
          v-if="isOwner && report.status === 'draft'"
          class="btn-outline"
          @click="$router.push(`/weekly/write?id=${report.id}`)"
        >
          <el-icon><Edit /></el-icon>
          <span>编辑</span>
        </button>
      </PageHeader>

      <!-- 作者信息 -->
      <div class="section-card">
        <div class="author-row">
          <UserAvatar
            :name="report.user_name"
            size="large"
            show-name
            :desc="authorDesc"
          />
          <div class="author-meta">
            <TagBadge
              :label="report.status === 'submitted' ? '已提交' : '草稿'"
              :variant="report.status === 'submitted' ? 'success' : 'warning'"
              dot
            />
            <span class="submit-time">{{ formatTime(report.created_at) }}</span>
          </div>
        </div>
      </div>

      <!-- 本周总结 -->
      <div v-if="report.summary" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--primary">
            <el-icon><List /></el-icon>
          </span>
          本周工作总结
        </div>
        <div class="section-text">{{ report.summary }}</div>
      </div>

      <!-- 下周计划 -->
      <div v-if="report.next_week_plan" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--info">
            <el-icon><Calendar /></el-icon>
          </span>
          下周计划
        </div>
        <div class="section-text">{{ report.next_week_plan }}</div>
      </div>

      <!-- 项目进展 -->
      <div v-if="report.project_progress" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--success">
            <el-icon><TrendCharts /></el-icon>
          </span>
          项目进展
        </div>
        <div class="section-text">{{ report.project_progress }}</div>
      </div>

      <!-- 需要协调 -->
      <div v-if="report.coordination" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--warning">
            <el-icon><Connection /></el-icon>
          </span>
          需要协调
        </div>
        <div class="section-text">{{ report.coordination }}</div>
      </div>

      <!-- 心得建议 -->
      <div v-if="report.reflection" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--default">
            <el-icon><ChatLineSquare /></el-icon>
          </span>
          心得建议
        </div>
        <div class="section-text">{{ report.reflection }}</div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { weeklyApi } from '@/api'
import { useUserStore } from '@/stores/user'
import dayjs from 'dayjs'
import isoWeek from 'dayjs/plugin/isoWeek'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'

dayjs.extend(isoWeek)

const route = useRoute()
const userStore = useUserStore()
const loading = ref(false)
const report = ref(null)

const currentUser = computed(() => userStore.user)
const isOwner = computed(() => report.value?.user_id === currentUser.value?.id)

const authorDesc = computed(() => {
  if (!report.value) return ''
  return [report.value.department_name, report.value.team_name].filter(Boolean).join(' · ')
})

const dateRangeText = computed(() => {
  if (!report.value) return ''
  if (report.value.start_date && report.value.end_date) {
    return `${dayjs(report.value.start_date).format('M月D日')} - ${dayjs(report.value.end_date).format('M月D日')}`
  }
  const start = dayjs().year(report.value.year).isoWeek(report.value.week_number).startOf('isoWeek')
  const end = start.endOf('isoWeek')
  return `${start.format('M月D日')} - ${end.format('M月D日')}`
})

function formatTime(t) {
  if (!t) return ''
  return dayjs(t).format('YYYY年M月D日 HH:mm')
}

async function loadReport() {
  loading.value = true
  try {
    report.value = await weeklyApi.get(route.params.id)
  } finally {
    loading.value = false
  }
}

onMounted(loadReport)
</script>

<style scoped>
.weekly-detail {
  max-width: 800px;
  margin: 0 auto;
}

/* ---- Buttons ---- */
.btn-outline {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  background: var(--color-surface);
  color: var(--color-text-primary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-outline:hover {
  border-color: var(--color-primary);
  color: var(--color-primary);
  background: var(--color-primary-bg);
}

/* ---- Section Card ---- */
.section-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  margin-bottom: var(--space-lg);
}

.section-title {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin-bottom: var(--space-lg);
}

.section-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-md);
  font-size: var(--text-base);
}

.section-icon--primary {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.section-icon--info {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.section-icon--success {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.section-icon--warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.section-icon--default {
  background: var(--color-surface-active);
  color: var(--color-text-secondary);
}

.section-text {
  font-size: var(--text-base);
  color: var(--color-text-regular);
  line-height: var(--leading-relaxed);
  white-space: pre-wrap;
}

/* ---- Author ---- */
.author-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.author-meta {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.submit-time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}
</style>
