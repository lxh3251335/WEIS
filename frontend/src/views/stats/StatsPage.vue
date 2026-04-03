<template>
  <div class="stats-page">
    <PageHeader title="数据统计" subtitle="查看团队提交情况与工作分析" />

    <!-- 概览卡片 -->
    <div class="stats-overview">
      <StatCard
        label="公司提交率"
        :value="overview.submit_rate ? overview.submit_rate + '%' : '--'"
        icon="DataLine"
        color="var(--color-primary)"
        :trend="overview.rate_trend"
      />
      <StatCard
        label="本月最佳"
        :value="overview.top_user || '--'"
        icon="Trophy"
        color="var(--color-warning)"
      />
      <StatCard
        label="未提交人数"
        :value="overview.unsubmitted_count ?? '--'"
        icon="WarningFilled"
        color="var(--color-danger)"
      />
      <StatCard
        label="团队数"
        :value="overview.team_count ?? '--'"
        icon="OfficeBuilding"
        color="var(--color-success)"
      />
    </div>

    <!-- 排名 + 未提交 -->
    <div class="stats-columns">
      <!-- 提交排名 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">提交排名</h3>
          <div class="segment-control">
            <button
              v-for="opt in periodOptions"
              :key="opt.value"
              class="segment-control__btn"
              :class="{ active: period === opt.value }"
              @click="period = opt.value; loadRanking()"
            >{{ opt.label }}</button>
          </div>
        </div>
        <div class="card__body" v-loading="loading.ranking">
          <template v-if="ranking.length">
            <RankItem
              v-for="item in ranking"
              :key="item.user_id"
              :rank="item.rank"
              :name="item.user_name"
              :dept="item.department_name || ''"
              :rate="item.submit_rate"
              :days="`${item.submitted_days}/${item.required_days}天`"
              :streak="item.streak_days"
            />
          </template>
          <EmptyState v-else text="暂无排名数据" />
        </div>
      </div>

      <!-- 未提交统计 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">未提交统计</h3>
          <div class="segment-control">
            <button
              v-for="opt in unsubPeriodOptions"
              :key="opt.value"
              class="segment-control__btn"
              :class="{ active: unsubPeriod === opt.value }"
              @click="unsubPeriod = opt.value; loadUnsubmitted()"
            >{{ opt.label }}</button>
          </div>
        </div>
        <div class="card__body" v-loading="loading.unsub">
          <template v-if="unsubmitted.length">
            <div
              v-for="item in unsubmitted"
              :key="item.user_id"
              class="unsub-row"
            >
              <UserAvatar :name="item.user_name" size="small" show-name />
              <TagBadge
                v-if="item.department_name || item.team_name"
                :label="[item.department_name, item.team_name].filter(Boolean).join(' / ')"
                variant="info"
              />
              <span class="spacer" />
              <span v-if="item.missing_days" class="unsub-row__missing">缺{{ item.missing_days }}天</span>
            </div>
          </template>
          <EmptyState v-else text="全员已提交" />
        </div>
      </div>
    </div>

    <!-- 团队统计表 -->
    <div class="card">
      <div class="card__header">
        <h3 class="card__title">团队提交率</h3>
      </div>
      <div class="card__body card__body--table" v-loading="loading.team">
        <el-table :data="teamStats" class="modern-table">
          <el-table-column prop="team_name" label="团队" min-width="120" />
          <el-table-column prop="department_name" label="部门" min-width="120" />
          <el-table-column prop="total_members" label="总人数" width="90" align="center" />
          <el-table-column label="今日提交率" width="200">
            <template #default="{ row }">
              <div class="rate-bar">
                <div class="rate-bar__fill" :style="{ width: row.today_rate + '%' }" />
                <span class="rate-bar__text">{{ row.today_rate }}%</span>
              </div>
            </template>
          </el-table-column>
          <el-table-column label="本月提交率" width="200">
            <template #default="{ row }">
              <div class="rate-bar">
                <div class="rate-bar__fill rate-bar__fill--secondary" :style="{ width: row.month_rate + '%' }" />
                <span class="rate-bar__text">{{ row.month_rate }}%</span>
              </div>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <!-- ECharts 图表 -->
    <div class="card">
      <div class="card__header">
        <h3 class="card__title">工作时间分析</h3>
        <el-date-picker
          v-model="chartMonth"
          type="month"
          placeholder="选择月份"
          value-format="YYYY-MM"
          size="default"
          style="width: 160px"
          @change="loadChartData"
        />
      </div>
      <div class="card__body" v-loading="loading.chart">
        <div ref="chartRef" class="chart-container" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted, onBeforeUnmount, nextTick } from 'vue'
import { statsApi } from '@/api'
import * as echarts from 'echarts'
import dayjs from 'dayjs'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import RankItem from '@/components/RankItem.vue'
import EmptyState from '@/components/EmptyState.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'

const periodOptions = [
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
]
const unsubPeriodOptions = [
  { label: '今日', value: 'today' },
  { label: '本周', value: 'week' },
  { label: '本月', value: 'month' },
]

const loading = reactive({ ranking: false, unsub: false, team: false, chart: false })
const period = ref('month')
const unsubPeriod = ref('today')
const chartMonth = ref(dayjs().format('YYYY-MM'))
const overview = ref({})
const ranking = ref([])
const unsubmitted = ref([])
const teamStats = ref([])
const chartRef = ref(null)
let chart = null
let resizeObserver = null

async function loadOverview() {
  try {
    overview.value = await statsApi.overview()
  } catch { /* fallback */ }
}

async function loadRanking() {
  loading.ranking = true
  try {
    ranking.value = await statsApi.ranking({ period: period.value })
  } finally {
    loading.ranking = false
  }
}

async function loadUnsubmitted() {
  loading.unsub = true
  try {
    unsubmitted.value = await statsApi.unsubmitted({ period: unsubPeriod.value })
  } finally {
    loading.unsub = false
  }
}

async function loadTeamStats() {
  loading.team = true
  try {
    teamStats.value = await statsApi.teamStats()
  } finally {
    loading.team = false
  }
}

function resizeChart() {
  chart?.resize()
}

async function loadChartData() {
  loading.chart = true
  try {
    const data = await statsApi.ranking({ period: 'month', month: chartMonth.value })
    await nextTick()

    if (!chart && chartRef.value) {
      chart = echarts.init(chartRef.value)
      window.addEventListener('resize', resizeChart)
      resizeObserver = new ResizeObserver(resizeChart)
      resizeObserver.observe(chartRef.value)
    }

    if (chart) {
      const names = data.map(d => d.user_name)
      const days = data.map(d => d.submitted_days)
      chart.setOption({
        tooltip: { trigger: 'axis', backgroundColor: 'var(--color-surface)', borderColor: 'var(--color-border-light)' },
        grid: { left: 48, right: 24, bottom: 48, top: 24 },
        xAxis: {
          type: 'category',
          data: names,
          axisLabel: { rotate: 30, fontSize: 12, color: '#6B7280' },
          axisLine: { lineStyle: { color: '#F3F4F6' } },
          axisTick: { show: false },
        },
        yAxis: {
          type: 'value',
          name: '提交天数',
          nameTextStyle: { color: '#6B7280', fontSize: 12 },
          axisLine: { show: false },
          axisTick: { show: false },
          splitLine: { lineStyle: { color: '#F3F4F6' } },
          axisLabel: { color: '#6B7280' },
        },
        series: [{
          type: 'bar',
          data: days,
          barMaxWidth: 32,
          itemStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: '#818CF8' },
              { offset: 1, color: '#4F46E5' },
            ]),
            borderRadius: [4, 4, 0, 0],
          },
        }],
      })
    }
  } finally {
    loading.chart = false
  }
}

onMounted(() => {
  loadOverview()
  loadRanking()
  loadUnsubmitted()
  loadTeamStats()
  loadChartData()
})

onBeforeUnmount(() => {
  window.removeEventListener('resize', resizeChart)
  resizeObserver?.disconnect()
  chart?.dispose()
})
</script>

<style scoped>
.stats-page {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

/* 概览卡片网格 */
.stats-overview {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
}

/* 两栏布局 */
.stats-columns {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-lg);
  margin-bottom: var(--space-lg);
}

/* 卡片 */
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  margin-bottom: var(--space-lg);
  overflow: hidden;
}

.stats-columns .card {
  margin-bottom: 0;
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
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
}

.card__body {
  padding: var(--space-lg) var(--space-2xl);
}

.card__body--table {
  padding: 0;
}

/* 分段控制器 */
.segment-control {
  display: flex;
  background: var(--color-bg);
  border-radius: var(--radius-md);
  padding: 2px;
}

.segment-control__btn {
  padding: var(--space-xs) var(--space-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-secondary);
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.segment-control__btn.active {
  background: var(--color-surface);
  color: var(--color-text-primary);
  box-shadow: var(--shadow-xs);
}

.segment-control__btn:hover:not(.active) {
  color: var(--color-text-primary);
}

/* 未提交行 */
.unsub-row {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-sm) 0;
}

.unsub-row + .unsub-row {
  border-top: 1px solid var(--color-divider);
}

.unsub-row__missing {
  font-size: var(--text-xs);
  font-weight: var(--font-medium);
  color: var(--color-danger);
}

.spacer {
  flex: 1;
}

/* 进度条 */
.rate-bar {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  width: 100%;
}

.rate-bar__fill {
  flex: 1;
  height: 6px;
  background: linear-gradient(90deg, #818CF8, #4F46E5);
  border-radius: var(--radius-full);
  position: relative;
}

.rate-bar__fill--secondary {
  background: linear-gradient(90deg, #6EE7B7, #22C55E);
}

.rate-bar {
  position: relative;
}

.rate-bar__fill {
  max-width: 100%;
}

.rate-bar__text {
  font-size: var(--text-xs);
  font-weight: var(--font-medium);
  color: var(--color-text-secondary);
  min-width: 36px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* 表格样式 */
.modern-table {
  --el-table-border-color: var(--color-divider);
  --el-table-header-bg-color: var(--color-bg);
  --el-table-header-text-color: var(--color-text-secondary);
  --el-table-text-color: var(--color-text-primary);
  --el-table-row-hover-bg-color: var(--color-bg);
  font-size: var(--text-sm);
}

:deep(.modern-table th.el-table__cell) {
  font-weight: var(--font-medium);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

/* 图表容器 */
.chart-container {
  width: 100%;
  height: 400px;
}

@media (max-width: 1024px) {
  .stats-overview {
    grid-template-columns: repeat(2, 1fr);
  }
  .stats-columns {
    grid-template-columns: 1fr;
  }
}
</style>
