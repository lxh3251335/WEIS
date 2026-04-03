<template>
  <div class="team-analysis">
    <PageHeader title="团队工作分析" subtitle="查看团队任务分布与人员工时对比">
      <router-link to="/analysis" class="back-btn">
        <el-icon><ArrowLeft /></el-icon>
        返回看板
      </router-link>
    </PageHeader>

    <!-- 筛选栏 -->
    <div class="toolbar">
      <el-select
        v-model="selectedTeam"
        placeholder="选择团队"
        filterable
        style="width: 200px"
        @change="loadData"
      >
        <el-option
          v-for="t in teamList"
          :key="t.id"
          :label="t.name"
          :value="t.id"
        />
      </el-select>
      <el-date-picker
        v-model="month"
        type="month"
        placeholder="选择月份"
        value-format="YYYY-MM"
        style="width: 160px"
        @change="loadData"
      />
    </div>

    <div class="content-columns">
      <!-- 团队任务列表 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">团队任务</h3>
          <span class="card__count" v-if="data.tasks">{{ data.tasks.length }}项</span>
        </div>
        <div class="card__body" v-loading="loading">
          <template v-if="(data.tasks || []).length">
            <div
              v-for="task in data.tasks"
              :key="task.tag_id"
              class="team-task-row"
              @click="$router.push(`/analysis/task/${task.tag_id}`)"
            >
              <div class="team-task-row__info">
                <span class="team-task-row__name">{{ task.tag_name }}</span>
                <span class="team-task-row__meta">
                  <el-icon><User /></el-icon>
                  {{ task.member_count }}人
                </span>
              </div>
              <div class="team-task-row__hours">
                <span class="team-task-row__value">{{ task.total_hours }}h</span>
                <div class="team-task-row__bar">
                  <div
                    class="team-task-row__bar-fill"
                    :style="{ width: task.percent + '%' }"
                  />
                </div>
              </div>
            </div>
          </template>
          <EmptyState v-else text="暂无团队任务数据" />
        </div>
      </div>

      <!-- 人员工时对比 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">人员工时</h3>
        </div>
        <div class="card__body" v-loading="loading">
          <template v-if="(data.members || []).length">
            <div
              v-for="member in data.members"
              :key="member.user_id"
              class="member-bar-row"
            >
              <UserAvatar :name="member.user_name" size="small" show-name />
              <div class="member-bar-row__right">
                <div class="member-bar-row__bar">
                  <div
                    class="member-bar-row__bar-fill"
                    :style="{ width: memberPercent(member) + '%' }"
                  />
                </div>
                <span class="member-bar-row__hours">{{ member.total_hours }}h</span>
              </div>
            </div>
          </template>
          <EmptyState v-else text="暂无人员工时数据" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import dayjs from 'dayjs'
import { analysisApi, orgApi } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import EmptyState from '@/components/EmptyState.vue'

const selectedTeam = ref('')
const month = ref(dayjs().format('YYYY-MM'))
const teamList = ref([])
const data = ref({})
const loading = ref(false)

const maxHours = computed(() => {
  const members = data.value.members || []
  if (!members.length) return 1
  return Math.max(...members.map(m => m.total_hours), 1)
})

function memberPercent(member) {
  return Math.round((member.total_hours / maxHours.value) * 100)
}

async function loadTeams() {
  try {
    const list = await orgApi.listTeams()
    teamList.value = list.map(t => ({ id: t.id, name: t.name }))
    if (list.length && !selectedTeam.value) {
      selectedTeam.value = list[0].id
      loadData()
    }
  } catch { /* fallback */ }
}

async function loadData() {
  if (!selectedTeam.value) return
  loading.value = true
  try {
    data.value = await analysisApi.team({
      team_id: selectedTeam.value,
      month: month.value,
    })
  } catch {
    data.value = {}
  } finally {
    loading.value = false
  }
}

onMounted(loadTeams)
</script>

<style scoped>
.team-analysis {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

.back-btn {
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

.back-btn:hover {
  color: var(--color-primary);
  border-color: var(--color-primary);
}

.toolbar {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  margin-bottom: var(--space-2xl);
}

.content-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-lg);
}

/* 卡片 */
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  overflow: hidden;
}

.card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-xl) var(--space-2xl);
  border-bottom: 1px solid var(--color-divider);
}

.card__title {
  font-size: var(--text-lg);
  font-weight: 600;
  color: var(--color-text-primary);
  margin: 0;
}

.card__count {
  font-size: var(--text-sm);
  color: var(--color-text-placeholder);
}

.card__body {
  padding: var(--space-lg) var(--space-2xl);
}

/* 团队任务行 */
.team-task-row {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-md) 0;
  cursor: pointer;
  transition: background 0.15s;
  border-radius: var(--radius-md);
}

.team-task-row:hover {
  background: var(--color-bg);
  margin: 0 calc(-1 * var(--space-md));
  padding-left: var(--space-md);
  padding-right: var(--space-md);
}

.team-task-row + .team-task-row {
  border-top: 1px solid var(--color-divider);
}

.team-task-row__info {
  min-width: 120px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.team-task-row__name {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-primary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.team-task-row__meta {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.team-task-row__hours {
  flex: 1;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.team-task-row__value {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-primary);
  min-width: 44px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.team-task-row__bar {
  flex: 1;
  height: 8px;
  background: var(--color-bg);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.team-task-row__bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #818CF8, #4F46E5);
  border-radius: var(--radius-sm);
  transition: width 0.4s ease;
}

/* 人员工时行 */
.member-bar-row {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-md) 0;
}

.member-bar-row + .member-bar-row {
  border-top: 1px solid var(--color-divider);
}

.member-bar-row__right {
  flex: 1;
  display: flex;
  align-items: center;
  gap: var(--space-sm);
}

.member-bar-row__bar {
  flex: 1;
  height: 8px;
  background: var(--color-bg);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.member-bar-row__bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #6EE7B7, #22C55E);
  border-radius: var(--radius-sm);
  transition: width 0.4s ease;
}

.member-bar-row__hours {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-primary);
  min-width: 44px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

@media (max-width: 1024px) {
  .content-columns {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 640px) {
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
