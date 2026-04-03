<template>
  <div class="personal-profile">
    <PageHeader title="个人工作画像" subtitle="查看个人工时分布与工作趋势">
      <router-link to="/analysis" class="back-btn">
        <el-icon><ArrowLeft /></el-icon>
        返回看板
      </router-link>
    </PageHeader>

    <!-- 筛选栏 -->
    <div class="toolbar">
      <el-select
        v-model="selectedUser"
        placeholder="选择人员"
        filterable
        style="width: 180px"
        @change="loadData"
      >
        <el-option
          v-for="u in userList"
          :key="u.id"
          :label="u.name"
          :value="u.id"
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

    <!-- 顶部统计 -->
    <div class="stat-row" v-loading="loading">
      <StatCard
        label="总工时"
        :value="stats.total_hours ? stats.total_hours + 'h' : '--'"
        icon="Clock"
        color="var(--color-primary)"
      />
      <StatCard
        label="工作日数"
        :value="stats.work_days ?? '--'"
        icon="Calendar"
        color="var(--color-success)"
      />
      <StatCard
        label="日均工时"
        :value="stats.avg_hours ? stats.avg_hours + 'h' : '--'"
        icon="TrendCharts"
        color="var(--color-warning)"
      />
    </div>

    <div class="content-columns">
      <!-- 时间分布表 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">时间分布</h3>
        </div>
        <div class="card__body" v-loading="loading">
          <template v-if="(stats.tags || []).length">
            <div
              v-for="tag in stats.tags"
              :key="tag.tag_name"
              class="dist-row"
            >
              <span class="dist-row__name">{{ tag.tag_name }}</span>
              <div class="dist-row__bar-wrap">
                <div class="dist-row__bar">
                  <div
                    class="dist-row__bar-fill"
                    :style="{ width: tag.percent + '%', background: tag.color || 'var(--color-primary)' }"
                  />
                </div>
              </div>
              <span class="dist-row__hours">{{ tag.hours }}h</span>
              <span class="dist-row__percent">{{ tag.percent }}%</span>
            </div>
          </template>
          <EmptyState v-else text="暂无时间分布数据" />
        </div>
      </div>

      <!-- ECharts 饼图 -->
      <div class="card">
        <div class="card__header">
          <h3 class="card__title">工时占比</h3>
        </div>
        <div class="card__body">
          <div ref="chartRef" class="chart-container" />
          <EmptyState v-if="!loading && !(stats.tags || []).length" text="暂无图表数据" />
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import dayjs from 'dayjs'
import * as echarts from 'echarts'
import { analysisApi, orgApi } from '@/api'
import { useUserStore } from '@/stores/user'
import PageHeader from '@/components/PageHeader.vue'
import StatCard from '@/components/StatCard.vue'
import EmptyState from '@/components/EmptyState.vue'

const userStore = useUserStore()
const selectedUser = ref(userStore.user?.id || '')
const month = ref(dayjs().format('YYYY-MM'))
const stats = ref({})
const userList = ref([])
const loading = ref(false)
const chartRef = ref(null)
let chart = null
let resizeObserver = null

const pieColors = ['#4F46E5', '#22C55E', '#F59E0B', '#EF4444', '#0EA5E9', '#8B5CF6', '#EC4899', '#14B8A6']

const isLeaderOrAbove = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager' || role === 'admin'
})

async function loadUsers() {
  try {
    if (isLeaderOrAbove.value) {
      // 组长及以上可以查看所有人
      const list = await orgApi.listUsers()
      userList.value = list.map(u => ({ id: u.id, name: u.name }))
    } else {
      // 普通员工只能看自己
      userList.value = [{ id: userStore.user?.id, name: userStore.user?.name }]
    }
  } catch { /* fallback */ }
}

async function loadData() {
  if (!selectedUser.value) return
  loading.value = true
  try {
    stats.value = await analysisApi.personal({
      user_id: selectedUser.value,
      month: month.value,
    })
    await nextTick()
    renderChart()
  } catch {
    stats.value = {}
  } finally {
    loading.value = false
  }
}

function renderChart() {
  const tags = stats.value.tags || []
  if (!tags.length) {
    chart?.clear()
    return
  }
  if (!chart && chartRef.value) {
    chart = echarts.init(chartRef.value)
    resizeObserver = new ResizeObserver(() => chart?.resize())
    resizeObserver.observe(chartRef.value)
  }
  if (!chart) return

  chart.setOption({
    tooltip: {
      trigger: 'item',
      formatter: '{b}: {c}h ({d}%)',
    },
    legend: {
      orient: 'vertical',
      right: 16,
      top: 'center',
      textStyle: { color: '#6B7280', fontSize: 13 },
    },
    series: [{
      type: 'pie',
      radius: ['45%', '72%'],
      center: ['35%', '50%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 6,
        borderColor: '#fff',
        borderWidth: 2,
      },
      label: { show: false },
      emphasis: {
        label: { show: true, fontSize: 14, fontWeight: 'bold' },
      },
      data: tags.map((t, i) => ({
        value: t.hours,
        name: t.tag_name,
        itemStyle: { color: pieColors[i % pieColors.length] },
      })),
    }],
  })
}

onMounted(() => {
  loadUsers()
  loadData()
})

onBeforeUnmount(() => {
  resizeObserver?.disconnect()
  chart?.dispose()
})
</script>

<style scoped>
.personal-profile {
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

.stat-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--space-lg);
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

.card__body {
  padding: var(--space-lg) var(--space-2xl);
}

/* 分布行 */
.dist-row {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-sm) 0;
}

.dist-row + .dist-row {
  border-top: 1px solid var(--color-divider);
}

.dist-row__name {
  font-size: var(--text-sm);
  font-weight: 500;
  color: var(--color-text-primary);
  min-width: 80px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.dist-row__bar-wrap {
  flex: 1;
}

.dist-row__bar {
  height: 8px;
  background: var(--color-bg);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.dist-row__bar-fill {
  height: 100%;
  border-radius: var(--radius-sm);
  transition: width 0.4s ease;
}

.dist-row__hours {
  font-size: var(--text-sm);
  font-weight: 600;
  color: var(--color-text-primary);
  min-width: 44px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.dist-row__percent {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  min-width: 36px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* 图表 */
.chart-container {
  width: 100%;
  height: 320px;
}

@media (max-width: 1024px) {
  .content-columns {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .stat-row {
    grid-template-columns: 1fr;
  }
  .toolbar {
    flex-direction: column;
    align-items: stretch;
  }
}
</style>
