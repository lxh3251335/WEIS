<template>
  <div class="monthly-detail" v-loading="loading">
    <template v-if="report">
      <PageHeader :title="`${report.year} 年 ${report.month} 月 月报`" :subtitle="statusText">
        <button
          v-if="isOwner && report.status === 'draft'"
          class="btn-outline"
          @click="$router.push(`/monthly/write?id=${report.id}`)"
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

      <!-- 本月总结 -->
      <div v-if="report.summary" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--primary">
            <el-icon><List /></el-icon>
          </span>
          本月工作总结
        </div>
        <div class="section-text">{{ report.summary }}</div>
      </div>

      <!-- 关键成果 -->
      <div v-if="report.key_results" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--success">
            <el-icon><Trophy /></el-icon>
          </span>
          关键成果
        </div>
        <div class="section-text">{{ report.key_results }}</div>
      </div>

      <!-- 下月计划 -->
      <div v-if="report.next_month_plan" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--info">
            <el-icon><Calendar /></el-icon>
          </span>
          下月计划
        </div>
        <div class="section-text">{{ report.next_month_plan }}</div>
      </div>

      <!-- 问题与建议 -->
      <div v-if="report.issues_suggestions" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--warning">
            <el-icon><Warning /></el-icon>
          </span>
          问题与建议
        </div>
        <div class="section-text">{{ report.issues_suggestions }}</div>
      </div>

      <!-- 个人成长 -->
      <div v-if="report.personal_growth" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--default">
            <el-icon><User /></el-icon>
          </span>
          个人成长
        </div>
        <div class="section-text">{{ report.personal_growth }}</div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { monthlyApi } from '@/api'
import { useUserStore } from '@/stores/user'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'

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

const statusText = computed(() => {
  if (!report.value) return ''
  return report.value.status === 'submitted' ? '已提交' : '草稿'
})

function formatTime(t) {
  if (!t) return ''
  return dayjs(t).format('YYYY年M月D日 HH:mm')
}

async function loadReport() {
  loading.value = true
  try {
    report.value = await monthlyApi.get(route.params.id)
  } finally {
    loading.value = false
  }
}

onMounted(loadReport)
</script>

<style scoped>
.monthly-detail {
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
