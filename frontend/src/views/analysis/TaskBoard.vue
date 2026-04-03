<template>
  <div class="task-board">
    <PageHeader title="工作分析" subtitle="追踪任务耗时与团队工作分布">
      <router-link to="/analysis/personal" class="header-btn">
        <el-icon><User /></el-icon>
        个人画像
      </router-link>
      <router-link to="/analysis/team" class="header-btn header-btn--primary">
        <el-icon><DataLine /></el-icon>
        团队分析
      </router-link>
    </PageHeader>

    <!-- 搜索与筛选 -->
    <div class="toolbar">
      <div class="search-box">
        <el-icon class="search-box__icon"><Search /></el-icon>
        <input
          v-model="keyword"
          class="search-box__input"
          placeholder="搜索任务标签..."
          @input="onSearch"
        />
      </div>
      <div class="filter-group">
        <button
          v-for="cat in categories"
          :key="cat.value"
          class="filter-btn"
          :class="{ active: activeCategory === cat.value }"
          @click="activeCategory = cat.value; loadTasks()"
        >{{ cat.label }}</button>
      </div>
    </div>

    <!-- 任务卡片网格 -->
    <div v-loading="loading" class="task-grid">
      <template v-if="tasks.length">
        <div
          v-for="task in tasks"
          :key="task.tag_id"
          class="task-card"
          @click="$router.push(`/analysis/task/${task.tag_id}`)"
        >
          <div class="task-card__header">
            <TagBadge :label="task.category || '未分类'" variant="primary" />
            <span class="task-card__status" :class="statusClass(task)">
              <span class="task-card__status-dot" />
              {{ statusText(task) }}
            </span>
          </div>
          <h3 class="task-card__name">{{ task.tag_name }}</h3>
          <div class="task-card__stats">
            <div class="task-card__stat">
              <span class="task-card__stat-value">{{ task.total_hours }}h</span>
              <span class="task-card__stat-label">累计耗时</span>
            </div>
            <div class="task-card__stat">
              <span class="task-card__stat-value">{{ task.work_days }}d</span>
              <span class="task-card__stat-label">投入天数</span>
            </div>
            <div class="task-card__stat">
              <span class="task-card__stat-value">{{ task.member_count }}</span>
              <span class="task-card__stat-label">参与人数</span>
            </div>
          </div>
          <div class="task-card__footer">
            <div class="task-card__avatars">
              <el-avatar
                v-for="(m, i) in (task.members || []).slice(0, 3)"
                :key="i"
                :size="24"
                :style="{ marginLeft: i > 0 ? '-6px' : '0', zIndex: 3 - i }"
              >{{ m[0] }}</el-avatar>
              <span v-if="(task.members || []).length > 3" class="task-card__more">
                +{{ task.members.length - 3 }}
              </span>
            </div>
            <span class="task-card__date">{{ task.last_update }}</span>
          </div>
        </div>
      </template>
      <EmptyState v-else text="暂无匹配的任务数据" />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { analysisApi, tagApi } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

const keyword = ref('')
const activeCategory = ref('')
const categories = ref([{ label: '全部', value: '' }])
const tasks = ref([])
const loading = ref(false)
let searchTimer = null

function statusClass(task) {
  if (task.days_since_update <= 3) return 'task-card__status--active'
  if (task.days_since_update <= 14) return 'task-card__status--idle'
  return 'task-card__status--stale'
}

function statusText(task) {
  if (task.days_since_update <= 3) return '活跃'
  if (task.days_since_update <= 14) return '闲置'
  return '停滞'
}

function onSearch() {
  clearTimeout(searchTimer)
  searchTimer = setTimeout(() => loadTasks(), 300)
}

async function loadTasks() {
  loading.value = true
  try {
    const params = {}
    if (keyword.value) params.keyword = keyword.value
    if (activeCategory.value) params.category = activeCategory.value
    tasks.value = await analysisApi.tasks(params)
  } catch {
    tasks.value = []
  } finally {
    loading.value = false
  }
}

async function loadCategories() {
  try {
    const list = await tagApi.listCategories()
    categories.value = [
      { label: '全部', value: '' },
      ...list.map(c => ({ label: c, value: c })),
    ]
  } catch { /* keep default */ }
}

onMounted(() => {
  loadTasks()
  loadCategories()
})
</script>

<style scoped>
.task-board {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

/* 顶部快捷按钮 */
.header-btn {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-lg);
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-secondary);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  text-decoration: none;
  transition: all 0.2s;
}

.header-btn:hover {
  color: var(--color-primary);
  border-color: var(--color-primary);
}

.header-btn--primary {
  color: #fff;
  background: var(--color-primary);
  border-color: var(--color-primary);
}

.header-btn--primary:hover {
  opacity: 0.9;
  color: #fff;
}

/* 工具栏 */
.toolbar {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
  flex-wrap: wrap;
}

.search-box {
  position: relative;
  flex: 1;
  min-width: 200px;
  max-width: 360px;
}

.search-box__icon {
  position: absolute;
  left: var(--space-md);
  top: 50%;
  transform: translateY(-50%);
  color: var(--color-text-placeholder);
  font-size: var(--text-lg);
}

.search-box__input {
  width: 100%;
  padding: var(--space-sm) var(--space-lg) var(--space-sm) 36px;
  font-size: var(--text-base);
  color: var(--color-text-primary);
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  outline: none;
  transition: border-color 0.2s;
}

.search-box__input::placeholder {
  color: var(--color-text-placeholder);
}

.search-box__input:focus {
  border-color: var(--color-primary);
}

.filter-group {
  display: flex;
  background: var(--color-bg);
  border-radius: var(--radius-md);
  padding: 2px;
}

.filter-btn {
  padding: var(--space-xs) var(--space-md);
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-secondary);
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s;
  white-space: nowrap;
}

.filter-btn.active {
  background: var(--color-surface);
  color: var(--color-text-primary);
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.filter-btn:hover:not(.active) {
  color: var(--color-text-primary);
}

/* 任务卡片网格 */
.task-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-lg);
}

.task-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  cursor: pointer;
  transition: all 0.2s;
}

.task-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
  border-color: var(--color-primary);
}

.task-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-md);
}

.task-card__status {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  font-size: var(--text-xs);
  font-weight: 500;
}

.task-card__status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
}

.task-card__status--active {
  color: var(--color-success);
}

.task-card__status--active .task-card__status-dot {
  background: var(--color-success);
}

.task-card__status--idle {
  color: var(--color-warning);
}

.task-card__status--idle .task-card__status-dot {
  background: var(--color-warning);
}

.task-card__status--stale {
  color: var(--color-text-placeholder);
}

.task-card__status--stale .task-card__status-dot {
  background: var(--color-text-placeholder);
}

.task-card__name {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text-primary);
  margin: 0 0 var(--space-lg);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-card__stats {
  display: flex;
  gap: var(--space-xl);
  padding: var(--space-md) 0;
  border-top: 1px solid var(--color-divider);
  border-bottom: 1px solid var(--color-divider);
  margin-bottom: var(--space-md);
}

.task-card__stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.task-card__stat-value {
  font-size: var(--text-lg);
  font-weight: 700;
  color: var(--color-text-primary);
  font-variant-numeric: tabular-nums;
}

.task-card__stat-label {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
}

.task-card__footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.task-card__avatars {
  display: flex;
  align-items: center;
}

.task-card__more {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  margin-left: var(--space-xs);
}

.task-card__date {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

@media (max-width: 1024px) {
  .task-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (max-width: 640px) {
  .task-grid {
    grid-template-columns: 1fr;
  }
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }
  .search-box {
    max-width: none;
  }
}
</style>
