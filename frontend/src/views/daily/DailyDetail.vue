<template>
  <div class="daily-detail" v-loading="loading">
    <template v-if="report">
      <PageHeader :title="`${report.report_date} 日报`" :subtitle="statusText">
        <button
          v-if="isOwner"
          class="btn-outline"
          @click="$router.push(`/daily/write?id=${report.id}`)"
        >
          <el-icon><Edit /></el-icon>
          <span>编辑</span>
        </button>
        <button
          class="btn-like"
          :class="{ 'btn-like--active': report.is_liked }"
          @click="handleLike"
        >
          <el-icon><Star /></el-icon>
          <span>{{ report.like_count || 0 }}</span>
        </button>
      </PageHeader>

      <!-- 作者信息卡片 -->
      <div class="section-card">
        <div class="author-row">
          <UserAvatar
            :name="report.user_name"
            size="large"
            show-name
            :desc="authorDesc"
          />
          <div class="author-meta">
            <span v-if="report.submitted_at" class="submit-time">提交于 {{ formatTime(report.submitted_at) }}</span>
            <TagBadge
              :label="report.status === 'submitted' ? '已提交' : '草稿'"
              :variant="report.status === 'submitted' ? 'success' : 'warning'"
              dot
            />
          </div>
        </div>
      </div>

      <!-- 今日工作 -->
      <div class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--primary">
            <el-icon><List /></el-icon>
          </span>
          今日工作内容
          <span class="section-count">{{ report.items?.length || 0 }} 项</span>
        </div>
        <div class="work-list">
          <div v-for="item in report.items" :key="item.id" class="work-item">
            <span class="work-status" :class="item.status === 'completed' ? 'is-done' : 'is-wip'" />
            <div class="work-body">
              <div class="work-main">
                <TagBadge v-if="item.tag_name" :label="item.tag_name" variant="primary" />
                <span class="work-content">{{ item.content }}</span>
              </div>
              <span v-if="item.hours" class="work-hours">{{ item.hours }}h</span>
            </div>
          </div>
          <div v-if="!report.items?.length" class="section-empty">暂无工作项</div>
        </div>
      </div>

      <!-- 明日计划 -->
      <div v-if="report.tomorrow_plan" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--info">
            <el-icon><Calendar /></el-icon>
          </span>
          明日工作计划
        </div>
        <div class="section-text">{{ report.tomorrow_plan }}</div>
      </div>

      <!-- 需要协调 -->
      <div v-if="report.coordination" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--warning">
            <el-icon><Connection /></el-icon>
          </span>
          需要协调的事项
        </div>
        <div class="section-text">{{ report.coordination }}</div>
      </div>

      <!-- 备注 -->
      <div v-if="report.remark" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--default">
            <el-icon><Document /></el-icon>
          </span>
          备注
        </div>
        <div class="section-text">{{ report.remark }}</div>
      </div>

      <!-- 附件 -->
      <div v-if="report.attachments?.length" class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--default">
            <el-icon><Paperclip /></el-icon>
          </span>
          附件
          <span class="section-count">{{ report.attachments.length }} 个</span>
        </div>
        <div class="attachment-list">
          <a
            v-for="att in report.attachments"
            :key="att.id"
            :href="att.file_url"
            target="_blank"
            class="attachment-item"
          >
            <span class="attachment-icon">
              <el-icon><Document /></el-icon>
            </span>
            <span class="attachment-info">
              <span class="attachment-name">{{ att.original_name }}</span>
              <span class="attachment-size">{{ formatSize(att.file_size) }}</span>
            </span>
            <el-icon class="attachment-download"><Download /></el-icon>
          </a>
        </div>
      </div>

      <!-- 评论区 -->
      <div class="section-card">
        <div class="section-title">
          <span class="section-icon section-icon--primary">
            <el-icon><ChatDotRound /></el-icon>
          </span>
          评论
          <span class="section-count">{{ report.comments?.length || 0 }}</span>
        </div>

        <div class="comment-list">
          <div v-for="cmt in report.comments" :key="cmt.id" class="comment-item">
            <UserAvatar :name="cmt.user_name" size="small" />
            <div class="comment-body">
              <div class="comment-header">
                <span class="comment-author">{{ cmt.user_name }}</span>
                <span class="comment-time">{{ formatTime(cmt.created_at) }}</span>
              </div>
              <div class="comment-text">{{ cmt.content }}</div>
            </div>
          </div>
          <div v-if="!report.comments?.length" class="section-empty">暂无评论，来说两句吧</div>
        </div>

        <div class="comment-input">
          <UserAvatar :name="currentUser?.name || ''" size="small" />
          <div class="comment-input__body">
            <textarea
              v-model="commentText"
              class="comment-textarea"
              placeholder="写下你的评论..."
              rows="2"
              @keydown.ctrl.enter="submitComment"
              @keydown.meta.enter="submitComment"
            />
            <div class="comment-input__footer">
              <span class="comment-hint">Ctrl + Enter 发送</span>
              <button
                class="btn-primary btn-sm"
                :disabled="!commentText.trim()"
                @click="submitComment"
              >发送</button>
            </div>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { dailyApi } from '@/api'
import { ElMessage } from 'element-plus'
import { useUserStore } from '@/stores/user'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const loading = ref(false)
const report = ref(null)
const commentText = ref('')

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
  const d = dayjs(t)
  const now = dayjs()
  if (d.isSame(now, 'day')) return d.format('HH:mm')
  if (d.isSame(now, 'year')) return d.format('M月D日 HH:mm')
  return d.format('YYYY年M月D日 HH:mm')
}

function formatSize(bytes) {
  if (!bytes) return ''
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

async function loadReport() {
  loading.value = true
  try {
    report.value = await dailyApi.get(route.params.id)
  } finally {
    loading.value = false
  }
}

async function handleLike() {
  const res = await dailyApi.toggleLike(report.value.id)
  report.value.is_liked = res.liked
  report.value.like_count += res.liked ? 1 : -1
}

async function submitComment() {
  if (!commentText.value.trim()) return
  const cmt = await dailyApi.addComment(report.value.id, { content: commentText.value })
  report.value.comments.push(cmt)
  commentText.value = ''
  ElMessage.success('评论成功')
}

onMounted(loadReport)
</script>

<style scoped>
.daily-detail {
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

.btn-like {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md);
  background: var(--color-surface);
  color: var(--color-text-secondary);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-like:hover {
  border-color: var(--color-danger);
  color: var(--color-danger);
  background: var(--color-danger-bg);
}

.btn-like--active {
  background: var(--color-danger-bg);
  color: var(--color-danger);
  border-color: var(--color-danger);
}

.btn-primary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  background: var(--color-primary);
  color: var(--color-text-inverse);
  border: none;
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.btn-primary:hover {
  background: var(--color-primary-dark);
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.btn-sm {
  padding: var(--space-xs) var(--space-md);
  font-size: var(--text-xs);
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

.section-icon--warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.section-icon--default {
  background: var(--color-surface-active);
  color: var(--color-text-secondary);
}

.section-count {
  font-size: var(--text-xs);
  font-weight: var(--font-normal);
  color: var(--color-text-placeholder);
  margin-left: auto;
}

.section-text {
  font-size: var(--text-base);
  color: var(--color-text-regular);
  line-height: var(--leading-relaxed);
  white-space: pre-wrap;
}

.section-empty {
  font-size: var(--text-sm);
  color: var(--color-text-placeholder);
  text-align: center;
  padding: var(--space-xl) 0;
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
  gap: var(--space-sm);
}

.submit-time {
  font-size: var(--text-sm);
  color: var(--color-text-placeholder);
}

/* ---- Work Items ---- */
.work-list {
  display: flex;
  flex-direction: column;
}

.work-item {
  display: flex;
  align-items: flex-start;
  gap: var(--space-md);
  padding: var(--space-md) 0;
  border-bottom: 1px solid var(--color-divider);
}

.work-item:last-child {
  border-bottom: none;
  padding-bottom: 0;
}

.work-item:first-child {
  padding-top: 0;
}

.work-status {
  width: 8px;
  height: 8px;
  border-radius: var(--radius-full);
  flex-shrink: 0;
  margin-top: 6px;
}

.work-status.is-done {
  background: var(--color-success);
}

.work-status.is-wip {
  background: var(--color-warning);
}

.work-body {
  flex: 1;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-md);
  min-width: 0;
}

.work-main {
  display: flex;
  align-items: flex-start;
  gap: var(--space-sm);
  flex: 1;
  min-width: 0;
}

.work-content {
  font-size: var(--text-base);
  color: var(--color-text-regular);
  line-height: var(--leading-normal);
}

.work-hours {
  flex-shrink: 0;
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  background: var(--color-surface-active);
  padding: 2px var(--space-sm);
  border-radius: var(--radius-sm);
  font-variant-numeric: tabular-nums;
}

/* ---- Attachments ---- */
.attachment-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.attachment-item {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-md);
  background: var(--color-bg);
  border-radius: var(--radius-md);
  text-decoration: none;
  transition: all var(--transition-fast);
}

.attachment-item:hover {
  background: var(--color-surface-active);
}

.attachment-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  background: var(--color-primary-bg);
  color: var(--color-primary);
  border-radius: var(--radius-sm);
  flex-shrink: 0;
}

.attachment-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.attachment-name {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.attachment-size {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.attachment-download {
  color: var(--color-text-placeholder);
  transition: color var(--transition-fast);
}

.attachment-item:hover .attachment-download {
  color: var(--color-primary);
}

/* ---- Comments ---- */
.comment-list {
  margin-bottom: var(--space-xl);
}

.comment-item {
  display: flex;
  gap: var(--space-md);
  padding: var(--space-md) 0;
  border-bottom: 1px solid var(--color-divider);
}

.comment-item:last-child {
  border-bottom: none;
}

.comment-body {
  flex: 1;
  min-width: 0;
}

.comment-header {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  margin-bottom: var(--space-xs);
}

.comment-author {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
}

.comment-time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.comment-text {
  font-size: var(--text-base);
  color: var(--color-text-regular);
  line-height: var(--leading-normal);
  white-space: pre-wrap;
}

/* ---- Comment Input ---- */
.comment-input {
  display: flex;
  gap: var(--space-md);
  padding-top: var(--space-lg);
  border-top: 1px solid var(--color-divider);
}

.comment-input__body {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.comment-textarea {
  width: 100%;
  padding: var(--space-md);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  font-size: var(--text-base);
  font-family: var(--font-sans);
  color: var(--color-text-primary);
  background: var(--color-bg);
  resize: vertical;
  min-height: 60px;
  outline: none;
  transition: border-color var(--transition-fast);
  line-height: var(--leading-normal);
}

.comment-textarea::placeholder {
  color: var(--color-text-placeholder);
}

.comment-textarea:focus {
  border-color: var(--color-primary);
  background: var(--color-surface);
}

.comment-input__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.comment-hint {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}
</style>
