<template>
  <div class="layout">
    <!-- 侧边栏 -->
    <aside class="sidebar" :class="{ 'sidebar--collapsed': isCollapse }">
      <div class="sidebar__logo" @click="$router.push('/dashboard')">
        <div class="sidebar__logo-icon">
          <svg width="24" height="24" viewBox="0 0 24 24" fill="none">
            <rect x="3" y="3" width="18" height="18" rx="4" fill="var(--color-primary)" />
            <path d="M8 9h8M8 12h6M8 15h4" stroke="white" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </div>
        <transition name="fade">
          <span v-show="!isCollapse" class="sidebar__logo-text">工作效率管理系统</span>
        </transition>
      </div>

      <nav class="sidebar__nav">
        <!-- 工作台 -->
        <div class="sidebar__section">
          <router-link
            v-for="item in mainNav"
            :key="item.path"
            :to="item.path"
            class="sidebar__item"
            :class="{ 'sidebar__item--active': isActive(item.path) }"
          >
            <el-icon :size="20"><component :is="item.icon" /></el-icon>
            <transition name="fade">
              <span v-show="!isCollapse" class="sidebar__item-text">{{ item.label }}</span>
            </transition>
          </router-link>
        </div>

        <div class="sidebar__divider" />

        <!-- 我的工作 -->
        <div class="sidebar__section">
          <div v-show="!isCollapse" class="sidebar__section-title">我的工作</div>
          <router-link
            v-for="item in myWorkNav"
            :key="item.path"
            :to="item.path"
            class="sidebar__item"
            :class="{ 'sidebar__item--active': isActive(item.path) }"
          >
            <el-icon :size="20"><component :is="item.icon" /></el-icon>
            <transition name="fade">
              <span v-show="!isCollapse" class="sidebar__item-text">{{ item.label }}</span>
            </transition>
          </router-link>
        </div>

        <div class="sidebar__divider" />

        <!-- 团队协作 -->
        <div class="sidebar__section">
          <div v-show="!isCollapse" class="sidebar__section-title">团队协作</div>
          <router-link
            v-for="item in teamNav"
            :key="item.path"
            :to="item.path"
            class="sidebar__item"
            :class="{ 'sidebar__item--active': isActive(item.path) }"
          >
            <el-icon :size="20"><component :is="item.icon" /></el-icon>
            <transition name="fade">
              <span v-show="!isCollapse" class="sidebar__item-text">{{ item.label }}</span>
            </transition>
          </router-link>
        </div>

        <div class="sidebar__divider" />

        <!-- 数据分析 -->
        <div class="sidebar__section">
          <div v-show="!isCollapse" class="sidebar__section-title">数据分析</div>
          <router-link
            v-for="item in dataNav"
            :key="item.path"
            :to="item.path"
            class="sidebar__item"
            :class="{ 'sidebar__item--active': isActive(item.path) }"
          >
            <el-icon :size="20"><component :is="item.icon" /></el-icon>
            <transition name="fade">
              <span v-show="!isCollapse" class="sidebar__item-text">{{ item.label }}</span>
            </transition>
          </router-link>
        </div>

        <!-- 系统管理 (仅管理员可见) -->
        <template v-if="userStore.isAdmin">
          <div class="sidebar__divider" />
          <div class="sidebar__section">
            <div v-show="!isCollapse" class="sidebar__section-title">系统管理</div>
            <router-link
              v-for="item in adminNav"
              :key="item.path"
              :to="item.path"
              class="sidebar__item"
              :class="{ 'sidebar__item--active': isActive(item.path) }"
            >
              <el-icon :size="20"><component :is="item.icon" /></el-icon>
              <transition name="fade">
                <span v-show="!isCollapse" class="sidebar__item-text">{{ item.label }}</span>
              </transition>
            </router-link>
          </div>
        </template>
      </nav>

      <!-- 侧边栏底部用户区 -->
      <div class="sidebar__footer">
        <div class="sidebar__user" @click="$router.push('/settings')">
          <UserAvatar :name="userStore.user?.name" size="small" />
          <transition name="fade">
            <div v-show="!isCollapse" class="sidebar__user-info">
              <span class="sidebar__user-name">{{ userStore.user?.name }}</span>
              <span class="sidebar__user-role">{{ roleLabel }}</span>
            </div>
          </transition>
        </div>
      </div>
    </aside>

    <!-- 主内容区 -->
    <div class="main">
      <header class="header">
        <div class="header__left">
          <button class="header__collapse-btn" @click="isCollapse = !isCollapse">
            <el-icon :size="18"><Fold v-if="!isCollapse" /><Expand v-else /></el-icon>
          </button>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item v-if="$route.meta.title">{{ $route.meta.title }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header__right">
          <el-popover placement="bottom-end" :width="360" trigger="click">
            <template #reference>
              <el-badge :value="unreadCount" :hidden="!unreadCount" :max="99">
                <button class="header__icon-btn">
                  <el-icon :size="18"><Bell /></el-icon>
                </button>
              </el-badge>
            </template>
            <div class="notif-popover">
              <div class="notif-popover__header">
                <span class="notif-popover__title">消息通知</span>
                <el-button v-if="unreadCount" text size="small" @click="markAllRead">全部已读</el-button>
              </div>
              <div v-if="notifications.length === 0" class="notif-popover__empty">暂无通知</div>
              <div
                v-for="n in notifications.slice(0, 8)"
                :key="n.id"
                class="notif-popover__item"
                :class="{ 'notif-popover__item--unread': !n.is_read }"
                @click="readNotif(n)"
              >
                <div class="notif-popover__item-title">{{ n.title }}</div>
                <div class="notif-popover__item-content">{{ n.content }}</div>
                <div class="notif-popover__item-time">{{ formatTime(n.created_at) }}</div>
              </div>
            </div>
          </el-popover>

          <el-dropdown @command="handleCommand">
            <button class="header__user-btn">
              <UserAvatar :name="userStore.user?.name" size="small" />
              <el-icon class="header__user-arrow"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="settings">
                  <el-icon><Setting /></el-icon>个人设置
                </el-dropdown-item>
                <el-dropdown-item command="logout" divided>
                  <el-icon><SwitchButton /></el-icon>退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </header>

      <main class="content">
        <router-view />
      </main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { notificationApi } from '@/api'
import UserAvatar from '@/components/UserAvatar.vue'
import dayjs from 'dayjs'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const isCollapse = ref(false)
const unreadCount = ref(0)
const notifications = ref([])

const mainNav = [
  { path: '/dashboard', icon: 'HomeFilled', label: '工作台' },
  { path: '/help', icon: 'Reading', label: '使用说明' },
]

const isLeaderOrAbove = computed(() => {
  const role = userStore.user?.role
  return role === 'leader' || role === 'manager' || role === 'admin'
})

// 我的工作：个人日常使用的功能
const myWorkNav = [
  { path: '/daily/my', icon: 'Notebook', label: '我的日报' },
  { path: '/weekly/my', icon: 'Calendar', label: '我的周报' },
  { path: '/monthly/my', icon: 'Document', label: '我的月报' },
  { path: '/tasks/my', icon: 'Finished', label: '我的任务' },
]

// 团队协作：查看团队动态和协作
const teamNav = computed(() => {
  const items = [
    { path: '/daily', icon: 'EditPen', label: '全员日报' },
    { path: '/weekly', icon: 'Calendar', label: '全员周报' },
    { path: '/monthly', icon: 'Document', label: '全员月报' },
    { path: '/tasks', icon: 'List', label: '任务看板' },
  ]
  if (isLeaderOrAbove.value) {
    items.push({ path: '/tasks/assign', icon: 'UserFilled', label: '任务分配' })
  }
  return items
})

// 数据分析：统计和分析功能
const dataNav = computed(() => {
  const items = [
    { path: '/stats', icon: 'TrendCharts', label: '排名统计' },
    { path: '/analysis', icon: 'DataAnalysis', label: '工作分析' },
  ]
  if (isLeaderOrAbove.value) {
    items.push({ path: '/daily/summary', icon: 'DataBoard', label: '员工汇总' })
    items.push({ path: '/analysis/timeline', icon: 'Timer', label: '工作追踪' })
  }
  return items
})

// 系统管理：仅管理员可见
const adminNav = [
  { path: '/admin/users', icon: 'User', label: '用户管理' },
  { path: '/admin/org', icon: 'OfficeBuilding', label: '组织架构' },
  { path: '/admin/tags', icon: 'PriceTag', label: '标签管理' },
  { path: '/admin/config', icon: 'Setting', label: '系统配置' },
]

const roleMap = { admin: '管理员', manager: '部门经理', leader: '团队主管', employee: '员工' }
const roleLabel = computed(() => roleMap[userStore.user?.role] || '员工')

function isActive(path) {
  if (path === '/dashboard') return route.path === '/dashboard'
  if (path === '/help') return route.path === '/help'
  return route.path.startsWith(path)
}

const formatTime = (t) => dayjs(t).format('MM-DD HH:mm')

async function loadNotifications() {
  try {
    const countRes = await notificationApi.unreadCount()
    unreadCount.value = countRes.count
    const list = await notificationApi.list({ page_size: 20 })
    notifications.value = list
  } catch { /* handled by global interceptor */ }
}

async function readNotif(n) {
  if (!n.is_read) {
    await notificationApi.markRead(n.id)
    n.is_read = true
    unreadCount.value = Math.max(0, unreadCount.value - 1)
  }
  if (n.link) router.push(n.link)
}

async function markAllRead() {
  await notificationApi.markAllRead()
  notifications.value.forEach(n => (n.is_read = true))
  unreadCount.value = 0
}

function handleCommand(cmd) {
  if (cmd === 'logout') {
    userStore.logout()
    router.push('/login')
  } else if (cmd === 'settings') {
    router.push('/settings')
  }
}

onMounted(() => {
  loadNotifications()
  setInterval(() => notificationApi.unreadCount().then(r => (unreadCount.value = r.count)).catch(() => {}), 60000)
})
</script>

<style scoped>
/* ========== 布局 ========== */
.layout {
  display: flex;
  height: 100vh;
  background: var(--color-bg);
}

/* ========== 侧边栏 ========== */
.sidebar {
  width: var(--sidebar-width);
  background: var(--color-bg-white);
  border-right: 1px solid var(--color-border-light);
  display: flex;
  flex-direction: column;
  transition: width var(--transition-slow);
  flex-shrink: 0;
  overflow: hidden;
}

.sidebar--collapsed {
  width: var(--sidebar-collapsed-width);
}

.sidebar__logo {
  height: var(--header-height);
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: 0 var(--space-lg);
  cursor: pointer;
  flex-shrink: 0;
}

.sidebar__logo-icon {
  flex-shrink: 0;
  display: flex;
}

.sidebar__logo-text {
  font-size: var(--text-lg);
  font-weight: var(--font-bold);
  color: var(--color-text-primary);
  white-space: nowrap;
}

.sidebar__nav {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: var(--space-sm) var(--space-md);
}

.sidebar__section {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.sidebar__section-title {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  text-transform: uppercase;
  letter-spacing: 0.05em;
  font-weight: var(--font-semibold);
  padding: var(--space-sm) var(--space-md);
  margin-top: var(--space-xs);
}

.sidebar__divider {
  height: 1px;
  background: var(--color-divider);
  margin: var(--space-sm) var(--space-md);
}

.sidebar__item {
  display: flex;
  align-items: center;
  gap: var(--space-md);
  padding: var(--space-sm) var(--space-md);
  border-radius: var(--radius-md);
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  text-decoration: none;
  transition: all var(--transition-fast);
  white-space: nowrap;
  min-height: 36px;
}

.sidebar__item:hover {
  background: var(--color-surface-hover);
  color: var(--color-text-primary);
}

.sidebar__item--active {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.sidebar__item--active:hover {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.sidebar__item-text {
  white-space: nowrap;
}

.sidebar__footer {
  border-top: 1px solid var(--color-divider);
  padding: var(--space-md);
  flex-shrink: 0;
}

.sidebar__user {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.sidebar__user:hover {
  background: var(--color-surface-hover);
}

.sidebar__user-info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.sidebar__user-name {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.sidebar__user-role {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

/* ========== 主区域 ========== */
.main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.header {
  height: var(--header-height);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 var(--space-2xl);
  background: var(--color-bg-white);
  border-bottom: 1px solid var(--color-border-light);
  flex-shrink: 0;
}

.header__left {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
}

.header__collapse-btn {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: none;
  color: var(--color-text-secondary);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.header__collapse-btn:hover {
  background: var(--color-surface-hover);
  color: var(--color-text-primary);
}

.header__right {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.header__icon-btn {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: none;
  color: var(--color-text-secondary);
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.header__icon-btn:hover {
  background: var(--color-surface-active);
  color: var(--color-text-primary);
}

.header__user-btn {
  display: flex;
  align-items: center;
  gap: var(--space-xs);
  border: none;
  background: none;
  cursor: pointer;
  padding: var(--space-xs);
  border-radius: var(--radius-md);
  transition: background var(--transition-fast);
}

.header__user-btn:hover {
  background: var(--color-surface-hover);
}

.header__user-arrow {
  color: var(--color-text-placeholder);
  font-size: 12px;
}

.content {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-2xl);
}

/* ========== 通知弹出 ========== */
.notif-popover__header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: var(--space-md);
  border-bottom: 1px solid var(--color-divider);
  margin-bottom: var(--space-md);
}

.notif-popover__title {
  font-weight: var(--font-semibold);
  font-size: var(--text-base);
}

.notif-popover__empty {
  text-align: center;
  color: var(--color-text-placeholder);
  padding: var(--space-3xl) 0;
}

.notif-popover__item {
  padding: var(--space-md);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background var(--transition-fast);
}

.notif-popover__item:hover {
  background: var(--color-surface-hover);
}

.notif-popover__item--unread {
  background: var(--color-primary-bg);
}

.notif-popover__item-title {
  font-weight: var(--font-medium);
  font-size: var(--text-sm);
  margin-bottom: 2px;
}

.notif-popover__item-content {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notif-popover__item-time {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  margin-top: var(--space-xs);
}

/* ========== 过渡动画 ========== */
.fade-enter-active,
.fade-leave-active {
  transition: opacity var(--transition-fast);
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
