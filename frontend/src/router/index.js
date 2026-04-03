import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/auth/Login.vue'),
    meta: { guest: true },
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/auth/Register.vue'),
    meta: { guest: true },
  },
  {
    path: '/manual',
    name: 'UserManualPublic',
    component: () => import('@/views/help/UserManual.vue'),
    meta: { guest: true },
  },
  {
    path: '/',
    component: () => import('@/layouts/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('@/views/Dashboard.vue'),
        meta: { title: '工作台' },
      },
      {
        path: 'help',
        name: 'UserManual',
        component: () => import('@/views/help/UserManual.vue'),
        meta: { title: '使用说明' },
      },
      // 日报
      {
        path: 'daily',
        name: 'DailyList',
        component: () => import('@/views/daily/DailyList.vue'),
        meta: { title: '全员日报' },
      },
      {
        path: 'daily/write',
        name: 'DailyWrite',
        component: () => import('@/views/daily/DailyWrite.vue'),
        meta: { title: '写日报' },
      },
      {
        path: 'daily/my',
        name: 'DailyMy',
        component: () => import('@/views/daily/DailyMy.vue'),
        meta: { title: '我的日报' },
      },
      /* 静态路径必须写在 daily/:id 之前，否则 /daily/summary 会被当成 id=summary */
      {
        path: 'daily/summary',
        name: 'DailySummary',
        component: () => import('@/views/daily/DailySummary.vue'),
        meta: { title: '员工日报汇总' },
      },
      {
        path: 'daily/:id',
        name: 'DailyDetail',
        component: () => import('@/views/daily/DailyDetail.vue'),
        meta: { title: '日报详情' },
      },
      // 周报
      {
        path: 'weekly',
        name: 'WeeklyList',
        component: () => import('@/views/weekly/WeeklyList.vue'),
        meta: { title: '全员周报' },
      },
      {
        path: 'weekly/write',
        name: 'WeeklyWrite',
        component: () => import('@/views/weekly/WeeklyWrite.vue'),
        meta: { title: '写周报' },
      },
      {
        path: 'weekly/my',
        name: 'WeeklyMy',
        component: () => import('@/views/weekly/WeeklyMy.vue'),
        meta: { title: '我的周报' },
      },
      {
        path: 'weekly/:id',
        name: 'WeeklyDetail',
        component: () => import('@/views/weekly/WeeklyDetail.vue'),
        meta: { title: '周报详情' },
      },
      // 月报
      {
        path: 'monthly',
        name: 'MonthlyList',
        component: () => import('@/views/monthly/MonthlyList.vue'),
        meta: { title: '全员月报' },
      },
      {
        path: 'monthly/write',
        name: 'MonthlyWrite',
        component: () => import('@/views/monthly/MonthlyWrite.vue'),
        meta: { title: '写月报' },
      },
      {
        path: 'monthly/my',
        name: 'MonthlyMy',
        component: () => import('@/views/monthly/MonthlyMy.vue'),
        meta: { title: '我的月报' },
      },
      {
        path: 'monthly/:id',
        name: 'MonthlyDetail',
        component: () => import('@/views/monthly/MonthlyDetail.vue'),
        meta: { title: '月报详情' },
      },
      // 任务管理
      {
        path: 'tasks',
        name: 'TaskKanban',
        component: () => import('@/views/task/TaskKanban.vue'),
        meta: { title: '任务看板' },
      },
      {
        path: 'tasks/my',
        name: 'TaskMy',
        component: () => import('@/views/task/TaskMy.vue'),
        meta: { title: '我的任务' },
      },
      {
        path: 'tasks/assign',
        name: 'TaskAssign',
        component: () => import('@/views/task/TaskAssign.vue'),
        meta: { title: '任务分配' },
      },
      // 统计与分析
      {
        path: 'stats',
        name: 'Stats',
        component: () => import('@/views/stats/StatsPage.vue'),
        meta: { title: '排名与统计' },
      },
      {
        path: 'analysis',
        name: 'Analysis',
        component: () => import('@/views/analysis/TaskBoard.vue'),
        meta: { title: '工作分析' },
      },
      {
        path: 'analysis/task/:id',
        name: 'TaskDetail',
        component: () => import('@/views/analysis/TaskDetail.vue'),
        meta: { title: '任务详情' },
      },
      {
        path: 'analysis/personal',
        name: 'PersonalProfile',
        component: () => import('@/views/analysis/PersonalProfile.vue'),
        meta: { title: '个人画像' },
      },
      {
        path: 'analysis/team',
        name: 'TeamAnalysis',
        component: () => import('@/views/analysis/TeamAnalysis.vue'),
        meta: { title: '团队分析' },
      },
      {
        path: 'analysis/timeline',
        name: 'WorkTimeline',
        component: () => import('@/views/analysis/WorkTimeline.vue'),
        meta: { title: '工作追踪' },
      },
      // 设置
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/settings/UserSettings.vue'),
        meta: { title: '个人设置' },
      },
      // 管理
      {
        path: 'admin/users',
        name: 'AdminUsers',
        component: () => import('@/views/admin/UserManage.vue'),
        meta: { title: '用户管理', admin: true },
      },
      {
        path: 'admin/org',
        name: 'AdminOrg',
        component: () => import('@/views/admin/OrgManage.vue'),
        meta: { title: '组织架构', admin: true },
      },
      {
        path: 'admin/tags',
        name: 'AdminTags',
        component: () => import('@/views/admin/TagManage.vue'),
        meta: { title: '标签管理', admin: true },
      },
      {
        path: 'admin/config',
        name: 'AdminConfig',
        component: () => import('@/views/admin/SystemConfig.vue'),
        meta: { title: '系统配置', admin: true },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, from, next) => {
  const userStore = useUserStore()
  if (to.meta.guest) {
    next()
  } else if (!userStore.isLoggedIn) {
    next('/login')
  } else if (to.meta.admin && !userStore.isAdmin) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
