<template>
  <div class="manual" :class="{ 'manual--standalone': isStandalone }">
    <header v-if="isStandalone" class="manual__bar">
      <div class="manual__bar-inner">
        <span class="manual__bar-title">工作效率管理系统 · 使用说明书</span>
        <div class="manual__bar-actions">
          <el-button v-if="userStore.isLoggedIn" type="primary" link @click="$router.push('/dashboard')">
            进入系统
          </el-button>
          <el-button v-else type="primary" @click="$router.push('/login')">返回登录</el-button>
        </div>
      </div>
    </header>

    <div class="manual__wrap">
      <aside v-if="!isStandalone" class="manual__toc">
        <div class="manual__toc-title">目录</div>
        <el-scrollbar max-height="calc(100vh - 200px)">
          <a
            v-for="item in toc"
            :key="item.id"
            :href="'#' + item.id"
            class="manual__toc-link"
            @click.prevent="scrollTo(item.id)"
          >
            {{ item.label }}
          </a>
        </el-scrollbar>
      </aside>

      <!-- 独立访问页：文内目录 -->
      <div v-if="isStandalone" class="manual__toc-inline-wrap">
        <div class="manual__toc-inline">
          <span class="manual__toc-inline-label">目录</span>
          <div class="manual__toc-inline-links">
            <a
              v-for="item in toc"
              :key="item.id"
              href="#"
              class="manual__toc-chip"
              @click.prevent="scrollTo(item.id)"
            >
              {{ item.short }}
            </a>
          </div>
        </div>
      </div>

      <el-scrollbar :max-height="isStandalone ? 'calc(100vh - 56px)' : 'calc(100vh - 120px)'" class="manual__scroll">
        <article class="manual__article">
          <header class="manual__hero">
            <h1 class="manual__h1">工作效率管理系统</h1>
            <p class="manual__subtitle">使用说明书（在线版）</p>
            <p class="manual__meta">
              天津天商酷凌科技有限公司 · 文档版本与系统版本一致 · v1.0.0
            </p>
          </header>

          <section v-if="isStandalone" class="manual__block">
            <p class="manual__lead">
              登录后可通过左侧导航「使用说明」随时打开本页；未登录时也可阅读本说明书。
            </p>
          </section>

          <section id="overview" class="manual__block">
            <h2 class="manual__h2">一、系统简介</h2>
            <p>
              本系统面向团队日常协作，支持<strong>日报 / 周报 / 月报</strong>的撰写与查阅、<strong>任务看板与分配</strong>、<strong>统计与工作分析</strong>、<strong>消息通知</strong>等能力，帮助个人沉淀工作记录、管理者掌握团队进展。
            </p>
            <ul class="manual__list">
              <li>员工：写日报、关联任务、查看「我的任务」与通知。</li>
              <li>主管 / 经理 / 管理员：除上述外，可使用任务分配、员工汇总、工作追踪及更多分析能力（以实际角色权限为准）。</li>
            </ul>
          </section>

          <section id="login" class="manual__block">
            <h2 class="manual__h2">二、登录与账号</h2>
            <ul class="manual__list">
              <li>使用管理员分配的<strong>邮箱与密码</strong>登录；系统<strong>不提供自助注册</strong>，开通账号请联系管理员。</li>
              <li>在<strong>个人设置</strong>中可修改登录密码。</li>
              <li>忘记密码请联系管理员重置。</li>
            </ul>
          </section>

          <section id="dashboard" class="manual__block">
            <h2 class="manual__h2">三、工作台</h2>
            <p>登录后默认进入工作台，可快速了解概览与常用入口（以当前版本页面为准）。</p>
          </section>

          <section id="daily" class="manual__block">
            <h2 class="manual__h2">四、日报</h2>
            <h3 class="manual__h3">我的日报</h3>
            <ul class="manual__list">
              <li>左侧日历可选日期，右侧为日报列表；点击日期可定位到对应日报。</li>
              <li>列表展示提交日期与时间，便于核对是否已提交。</li>
              <li>页面提供<strong>写日报</strong>入口（通常在日期旁）。</li>
            </ul>
            <h3 class="manual__h3">写日报</h3>
            <ul class="manual__list">
              <li>按区块填写：<strong>今日完成</strong>、<strong>问题与解决方案</strong>、<strong>明日计划</strong>、<strong>其他备注 / 心得与附件</strong>等（以页面为准）。</li>
              <li>可关联<strong>任务</strong>；列表中会区分主任务与子任务，便于说明当日推进的是哪一项工作。</li>
              <li>支持标签、优先级、进度等辅助信息（若页面提供）。</li>
            </ul>
            <h3 class="manual__h3">全员日报</h3>
            <ul class="manual__list">
              <li>可按<strong>成员、标签</strong>等条件筛选；支持按<strong>单日 / 某周 / 某月 / 近 7 天</strong>等范围查看（以页面筛选项为准）。</li>
              <li>动态列表展示提交时间；可进行收藏、评论等互动（若已开启）。</li>
            </ul>
            <h3 class="manual__h3">员工日报汇总</h3>
            <p>具备相应权限的主管或管理员可查看团队日报汇总，用于管理与复盘。</p>
          </section>

          <section id="weekly-monthly" class="manual__block">
            <h2 class="manual__h2">五、周报与月报</h2>
            <ul class="manual__list">
              <li><strong>我的周报 / 我的月报</strong>：查看本人历史记录与撰写入口。</li>
              <li><strong>写周报 / 写月报</strong>：通常包含工作总结、需协调事项、下期计划、心得建议等区块；可<strong>导入本周日报</strong>或按角色导入团队日报（主管周报能力以权限为准）。</li>
              <li><strong>全员周报 / 全员月报</strong>：浏览他人已提交的周报、月报（权限范围内）。</li>
            </ul>
          </section>

          <section id="tasks" class="manual__block">
            <h2 class="manual__h2">六、任务管理</h2>
            <h3 class="manual__h3">任务看板</h3>
            <ul class="manual__list">
              <li>看板列对应任务状态：<strong>待办、进行中、阻塞、已完成</strong>。</li>
              <li>可将卡片在列之间<strong>拖动</strong>以变更状态。</li>
              <li><strong>新建主任务</strong>：填写名称、描述、优先级、负责人、截止日期、标签等；主任务可有<strong>总负责人</strong>。</li>
              <li><strong>子任务</strong>：在主任务下添加，可指定<strong>执行人</strong>与截止时间；主任务进度可根据子任务完成情况自动汇总。</li>
              <li>删除<strong>主任务</strong>时，其下<strong>子任务会一并删除</strong>。</li>
            </ul>
            <h3 class="manual__h3">状态说明</h3>
            <table class="manual__table">
              <thead>
                <tr><th>状态</th><th>含义</th></tr>
              </thead>
              <tbody>
                <tr><td>待办</td><td>已创建，尚未开始处理。</td></tr>
                <tr><td>进行中</td><td>正在执行。</td></tr>
                <tr><td>阻塞</td><td>因依赖、资源或外部原因暂时无法推进。</td></tr>
                <tr><td>已完成</td><td>工作已结束并验收完毕。</td></tr>
              </tbody>
            </table>
            <h3 class="manual__h3">我的任务</h3>
            <p>查看「我负责的主任务」与「分配给我的任务（含子任务）」，可勾选完成子任务等操作。</p>
            <h3 class="manual__h3">任务分配</h3>
            <p>具备权限的用户可在任务分配页维护主任务、批量添加子任务、指定执行人等（以页面功能为准）。</p>
          </section>

          <section id="stats-analysis" class="manual__block">
            <h2 class="manual__h2">七、统计与工作分析</h2>
            <ul class="manual__list">
              <li><strong>排名统计</strong>：查看与工作相关的排行与统计数据。</li>
              <li><strong>工作分析</strong>：图表与看板类分析；<strong>个人画像</strong>等入口需具备对应权限方可使用。</li>
              <li><strong>团队分析</strong>：面向管理者或授权角色的团队维度视图。</li>
              <li><strong>工作追踪</strong>：按时间线等方式查看工作脉络（权限内）。</li>
            </ul>
          </section>

          <section id="notify" class="manual__block">
            <h2 class="manual__h2">八、消息与提醒</h2>
            <ul class="manual__list">
              <li>顶部铃铛可查看<strong>站内通知</strong>；未提交日报等场景可能收到<strong>提醒类通知</strong>（与后台配置一致）。</li>
              <li>若集成钉钉等渠道，以系统管理员的实际配置为准。</li>
            </ul>
          </section>

          <section id="settings" class="manual__block">
            <h2 class="manual__h2">九、个人设置</h2>
            <p>在侧边栏用户区域进入<strong>个人设置</strong>，可维护个人信息与<strong>修改密码</strong>等。</p>
          </section>

          <section id="admin" class="manual__block">
            <h2 class="manual__h2">十、系统管理（管理员）</h2>
            <ul class="manual__list">
              <li><strong>用户管理</strong>：创建与维护账号（无公开注册）。</li>
              <li><strong>组织架构</strong>：维护部门 / 团队结构。</li>
              <li><strong>标签管理</strong>：维护全局标签。</li>
              <li><strong>系统配置</strong>：系统级参数与集成相关配置。</li>
            </ul>
          </section>

          <section id="tips" class="manual__block">
            <h2 class="manual__h2">十一、使用建议</h2>
            <ul class="manual__list">
              <li>日报尽量在当日完成填写，便于提醒与汇总准确。</li>
              <li>复杂工作使用<strong>主任务 + 子任务</strong>拆解，并在日报中关联对应任务，形成「任务—日报」追溯。</li>
              <li>遇到权限不足提示时，联系管理员确认角色是否包含该功能。</li>
            </ul>
          </section>

          <footer class="manual__footer">
            <p>© 天津天商酷凌科技有限公司 · 工作效率管理系统 v1.0.0</p>
            <p class="manual__footer-note">界面与菜单可能随版本迭代微调，请以线上环境为准。</p>
          </footer>
        </article>
      </el-scrollbar>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const userStore = useUserStore()

const isStandalone = computed(() => route.path === '/manual')

const toc = [
  { id: 'overview', label: '一、系统简介', short: '简介' },
  { id: 'login', label: '二、登录与账号', short: '登录' },
  { id: 'dashboard', label: '三、工作台', short: '工作台' },
  { id: 'daily', label: '四、日报', short: '日报' },
  { id: 'weekly-monthly', label: '五、周报与月报', short: '周月报' },
  { id: 'tasks', label: '六、任务管理', short: '任务' },
  { id: 'stats-analysis', label: '七、统计与分析', short: '分析' },
  { id: 'notify', label: '八、消息与提醒', short: '消息' },
  { id: 'settings', label: '九、个人设置', short: '设置' },
  { id: 'admin', label: '十、系统管理', short: '管理' },
  { id: 'tips', label: '十一、使用建议', short: '建议' },
]

function scrollTo(id) {
  const el = document.getElementById(id)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}
</script>

<style scoped>
.manual {
  min-height: 100%;
  background: var(--color-bg, #f5f7fa);
}

.manual--standalone {
  min-height: 100vh;
}

.manual__bar {
  position: sticky;
  top: 0;
  z-index: 10;
  background: var(--bg-card, #fff);
  border-bottom: 1px solid var(--border-light, #ebeef5);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.06);
}

.manual__bar-inner {
  max-width: 1100px;
  margin: 0 auto;
  padding: 12px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.manual__bar-title {
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.manual__wrap {
  display: flex;
  max-width: 1100px;
  margin: 0 auto;
  gap: 28px;
  padding: 20px 20px 40px;
  align-items: flex-start;
}

.manual--standalone .manual__wrap {
  flex-direction: column;
  max-width: 900px;
}

.manual__toc-inline-wrap {
  width: 100%;
}

.manual__toc-inline {
  background: var(--bg-card, #fff);
  border: 1px solid var(--border-light, #ebeef5);
  border-radius: 12px;
  padding: 14px 16px;
  margin-bottom: 4px;
}

.manual__toc-inline-label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: var(--text-tertiary, #909399);
  margin-bottom: 10px;
}

.manual__toc-inline-links {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.manual__toc-chip {
  font-size: 13px;
  padding: 6px 12px;
  border-radius: 20px;
  background: var(--bg-secondary, #f5f7fa);
  color: var(--text-regular, #606266);
  text-decoration: none;
  border: 1px solid var(--border-light, #ebeef5);
}

.manual__toc-chip:hover {
  color: var(--color-primary, #409eff);
  border-color: var(--color-primary, #409eff);
}

.manual__toc {
  flex: 0 0 200px;
  position: sticky;
  top: 72px;
  padding: 16px;
  background: var(--bg-card, #fff);
  border-radius: 12px;
  border: 1px solid var(--border-light, #ebeef5);
}

.manual__toc-title {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary, #606266);
  margin-bottom: 12px;
}

.manual__toc-link {
  display: block;
  font-size: 13px;
  color: var(--text-regular, #606266);
  text-decoration: none;
  padding: 8px 10px;
  margin: 0 -6px;
  border-radius: 8px;
  line-height: 1.4;
}

.manual__toc-link:hover {
  color: var(--color-primary, #409eff);
  background: var(--bg-secondary, #f5f7fa);
}

.manual__scroll {
  flex: 1;
  min-width: 0;
}

.manual__article {
  background: var(--bg-card, #fff);
  border-radius: 12px;
  border: 1px solid var(--border-light, #ebeef5);
  padding: 32px 40px 48px;
  max-width: 820px;
}

.manual__hero {
  margin-bottom: 32px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-light, #ebeef5);
}

.manual__h1 {
  margin: 0 0 8px;
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary, #303133);
  letter-spacing: -0.02em;
}

.manual__subtitle {
  margin: 0 0 12px;
  font-size: 16px;
  color: var(--text-secondary, #606266);
}

.manual__meta {
  margin: 0;
  font-size: 13px;
  color: var(--text-tertiary, #909399);
}

.manual__block {
  scroll-margin-top: 88px;
  margin-bottom: 28px;
}

.manual__h2 {
  margin: 0 0 14px;
  font-size: 18px;
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.manual__h3 {
  margin: 20px 0 10px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-secondary, #606266);
}

.manual__block p,
.manual__lead {
  margin: 0 0 12px;
  font-size: 14px;
  line-height: 1.75;
  color: var(--text-regular, #606266);
}

.manual__list {
  margin: 0;
  padding-left: 20px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-regular, #606266);
}

.manual__list li {
  margin-bottom: 6px;
}

.manual__table {
  width: 100%;
  border-collapse: collapse;
  font-size: 14px;
  margin: 12px 0;
}

.manual__table th,
.manual__table td {
  border: 1px solid var(--border-light, #ebeef5);
  padding: 10px 14px;
  text-align: left;
}

.manual__table th {
  background: var(--bg-secondary, #f5f7fa);
  font-weight: 600;
  color: var(--text-primary, #303133);
}

.manual__table td {
  color: var(--text-regular, #606266);
}

.manual__footer {
  margin-top: 40px;
  padding-top: 24px;
  border-top: 1px solid var(--border-light, #ebeef5);
  font-size: 13px;
  color: var(--text-tertiary, #909399);
}

.manual__footer p {
  margin: 0 0 6px;
}

.manual__footer-note {
  font-size: 12px;
}

@media (max-width: 900px) {
  .manual__wrap {
    flex-direction: column;
  }

  .manual__toc {
    position: static;
    width: 100%;
    flex: none;
  }

  .manual__article {
    padding: 24px 20px 36px;
  }
}
</style>
