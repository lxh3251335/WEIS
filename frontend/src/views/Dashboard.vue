<template>
  <div class="dashboard">
    <PageHeader title="工作台" :subtitle="greeting" />

    <!-- 统计卡片 -->
    <div class="stat-grid">
      <StatCard label="今日提交率" :value="overview.today_rate + '%'" icon="DataLine" color="var(--color-primary)" />
      <StatCard label="本月提交率" :value="overview.month_rate + '%'" icon="TrendCharts" color="var(--color-success)" />
      <StatCard label="今日已提交" :value="`${overview.today_submitted}/${overview.today_total}`" icon="Finished" color="var(--color-warning)" />
      <StatCard label="我的排名" :value="myRank" icon="Trophy" color="#E11D48" />
    </div>

    <!-- 快速操作提示 -->
    <div v-if="!todaySubmitted" class="quick-action">
      <div class="quick-action__info">
        <el-icon :size="20" color="var(--color-warning)"><WarningFilled /></el-icon>
        <span>您今日尚未提交日报</span>
      </div>
      <el-button type="primary" round @click="$router.push('/daily/write')">
        <el-icon><EditPen /></el-icon>立即写日报
      </el-button>
    </div>

    <div class="dashboard__grid">
      <!-- 未提交公示 -->
      <div class="dashboard__card">
        <div class="dashboard__card-header">
          <h3 class="dashboard__card-title">今日未提交</h3>
          <el-tag type="danger" size="small" round>{{ unsubmitted.length }} 人</el-tag>
        </div>
        <div v-if="unsubmitted.length === 0" class="dashboard__card-body">
          <EmptyState text="全员已提交，太棒了！" />
        </div>
        <div v-else class="dashboard__card-body">
          <div v-for="item in unsubmitted" :key="item.user_id" class="unsub-item">
            <UserAvatar :name="item.user_name" size="small" />
            <span class="unsub-item__name">{{ item.user_name }}</span>
            <span class="unsub-item__dept">{{ item.department_name || '' }} {{ item.team_name || '' }}</span>
          </div>
        </div>
      </div>

      <!-- 提交排名 -->
      <div class="dashboard__card">
        <div class="dashboard__card-header">
          <h3 class="dashboard__card-title">本月排名 TOP10</h3>
          <el-button text size="small" @click="$router.push('/stats')">查看全部</el-button>
        </div>
        <div class="dashboard__card-body">
          <RankItem
            v-for="item in ranking.slice(0, 10)"
            :key="item.user_id"
            :rank="item.rank"
            :name="item.user_name"
            :dept="item.department_name || ''"
            :rate="item.submit_rate"
            :days="`${item.submitted_days}/${item.required_days}天`"
            :streak="item.streak_days"
          />
          <EmptyState v-if="ranking.length === 0" text="暂无排名数据" />
        </div>
      </div>
    </div>

    <!-- 全员日报动态 -->
    <div class="dashboard__section">
      <div class="dashboard__section-header">
        <h3 class="dashboard__card-title">全员日报动态</h3>
        <el-button text @click="$router.push('/daily')">查看更多</el-button>
      </div>
      <div v-if="recentReports.length === 0" class="dashboard__card">
        <EmptyState text="今日暂无日报" />
      </div>
      <div class="report-list">
        <ReportCard
          v-for="report in recentReports"
          :key="report.id"
          :report="report"
          @click="$router.push(`/daily/${report.id}`)"
          @like="handleLike(report)"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { statsApi, dailyApi } from '@/api'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import EmptyState from '@/components/EmptyState.vue'
import RankItem from '@/components/RankItem.vue'
import ReportCard from '@/components/ReportCard.vue'
import dayjs from 'dayjs'

const userStore = useUserStore()
const overview = ref({ today_submitted: 0, today_total: 0, today_rate: 0, month_rate: 0 })
const unsubmitted = ref([])
const ranking = ref([])
const recentReports = ref([])
const todaySubmitted = ref(false)

const greeting = computed(() => {
  const hour = new Date().getHours()
  const name = userStore.user?.name || ''
  if (hour < 12) return `${name}，早上好`
  if (hour < 18) return `${name}，下午好`
  return `${name}，晚上好`
})

const myRank = computed(() => {
  const me = ranking.value.find(r => r.user_id === userStore.user?.id)
  return me ? `#${me.rank}` : '-'
})

async function handleLike(report) {
  try {
    const res = await dailyApi.toggleLike(report.id)
    report.is_liked = res.liked
    report.like_count += res.liked ? 1 : -1
  } catch { /* handled by global interceptor */ }
}

onMounted(async () => {
  try {
    const [ov, unsub, rank, reports] = await Promise.all([
      statsApi.overview(),
      statsApi.unsubmitted({ period: 'today' }),
      statsApi.ranking({ period: 'month' }),
      dailyApi.list({ report_date: dayjs().format('YYYY-MM-DD'), page_size: 10 }),
    ])
    overview.value = ov
    unsubmitted.value = unsub
    ranking.value = rank
    recentReports.value = reports.items
    todaySubmitted.value = !unsub.find(u => u.user_id === userStore.user?.id)
  } catch { /* handled by global interceptor */ }
})
</script>

<style scoped>
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
}

.quick-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-lg) var(--space-xl);
  background: var(--color-warning-bg);
  border: 1px solid #FDE68A;
  border-radius: var(--radius-xl);
  margin-bottom: var(--space-2xl);
}

.quick-action__info {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
}

.dashboard__grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
}

.dashboard__card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  overflow: hidden;
}

.dashboard__card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-lg) var(--space-xl);
  border-bottom: 1px solid var(--color-divider);
}

.dashboard__card-title {
  font-size: var(--text-md);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
}

.dashboard__card-body {
  padding: var(--space-lg) var(--space-xl);
  max-height: 400px;
  overflow-y: auto;
}

.unsub-item {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-sm) 0;
}

.unsub-item + .unsub-item {
  border-top: 1px solid var(--color-divider);
}

.unsub-item__name {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  flex: 1;
}

.unsub-item__dept {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.dashboard__section {
  margin-bottom: var(--space-2xl);
}

.dashboard__section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-lg);
}

.report-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-md);
}

@media (max-width: 1024px) {
  .stat-grid {
    grid-template-columns: repeat(2, 1fr);
  }

  .dashboard__grid {
    grid-template-columns: 1fr;
  }
}
</style>
