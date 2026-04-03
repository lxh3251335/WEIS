<template>
  <div class="login-page">
    <!-- 背景层 -->
    <div class="login-bg">
      <div class="login-bg__overlay"></div>
      <div class="login-bg__pattern"></div>
      <div class="login-bg__glow login-bg__glow--1"></div>
      <div class="login-bg__glow login-bg__glow--2"></div>
      <div class="login-bg__glow login-bg__glow--3"></div>
    </div>

    <!-- 主内容 -->
    <div class="login-container">
      <!-- 左侧品牌区 -->
      <div class="login-brand">
        <div class="login-brand__header">
          <div class="login-brand__logo">
            <svg width="56" height="56" viewBox="0 0 56 56" fill="none">
              <rect width="56" height="56" rx="14" fill="url(#logo-gradient)"/>
              <path d="M16 20h24M16 28h18M16 36h12" stroke="white" stroke-width="3" stroke-linecap="round"/>
              <circle cx="42" cy="36" r="6" fill="rgba(255,255,255,0.3)"/>
              <path d="M40 36l2 2 4-4" stroke="white" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
              <defs>
                <linearGradient id="logo-gradient" x1="0" y1="0" x2="56" y2="56">
                  <stop offset="0%" stop-color="#6366F1"/>
                  <stop offset="100%" stop-color="#4F46E5"/>
                </linearGradient>
              </defs>
            </svg>
          </div>
          <div class="login-brand__company">
            <h1 class="login-brand__name">工作效率管理系统</h1>
            <p class="login-brand__corp">天津天商酷凌科技有限公司</p>
          </div>
        </div>

        <div class="login-brand__slogan">
          <div class="login-brand__slogan-main">高效协作 · 智慧管理 · 卓越执行</div>
          <div class="login-brand__slogan-sub">让每一天的工作都有迹可循，让每一份努力都被看见</div>
        </div>

        <div class="login-brand__features">
          <div class="feature-card">
            <div class="feature-card__icon">
              <el-icon><EditPen /></el-icon>
            </div>
            <div class="feature-card__content">
              <h3>智能日报</h3>
              <p>结构化记录，标签分类，工时追踪</p>
            </div>
          </div>
          <div class="feature-card">
            <div class="feature-card__icon feature-card__icon--success">
              <el-icon><Finished /></el-icon>
            </div>
            <div class="feature-card__content">
              <h3>任务管理</h3>
              <p>看板视图，进度追踪，协同分配</p>
            </div>
          </div>
          <div class="feature-card">
            <div class="feature-card__icon feature-card__icon--warning">
              <el-icon><TrendCharts /></el-icon>
            </div>
            <div class="feature-card__content">
              <h3>数据洞察</h3>
              <p>工作分析，绩效排名，团队概览</p>
            </div>
          </div>
          <div class="feature-card">
            <div class="feature-card__icon feature-card__icon--info">
              <el-icon><Bell /></el-icon>
            </div>
            <div class="feature-card__content">
              <h3>实时提醒</h3>
              <p>钉钉推送，站内通知，不遗漏</p>
            </div>
          </div>
        </div>

        <div class="login-brand__motto">
          <div class="motto-icon">💪</div>
          <div class="motto-text">
            <span class="motto-highlight">团结一心，追求卓越</span>
            <span class="motto-sub">每一次进步，都是团队力量的见证</span>
          </div>
        </div>
      </div>

      <!-- 右侧登录区 -->
      <div class="login-form-area">
        <div class="login-form-card">
          <div class="login-form__header">
            <h2 class="login-form__title">欢迎回来</h2>
            <p class="login-form__subtitle">登录您的账号，开启高效工作之旅</p>
          </div>

          <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="handleLogin" size="large">
            <el-form-item prop="email">
              <el-input 
                v-model="form.email" 
                placeholder="请输入邮箱地址" 
                :prefix-icon="Message"
                class="login-input"
              />
            </el-form-item>
            <el-form-item prop="password">
              <el-input
                v-model="form.password"
                type="password"
                placeholder="请输入登录密码"
                :prefix-icon="Lock"
                show-password
                class="login-input"
                @keyup.enter="handleLogin"
              />
            </el-form-item>
            <el-form-item>
              <el-button 
                type="primary" 
                :loading="loading" 
                @click="handleLogin" 
                class="login-btn"
              >
                <span v-if="!loading">登 录</span>
                <span v-else>登录中...</span>
              </el-button>
            </el-form-item>
          </el-form>

          <div class="login-form__footer">
            <div class="login-form__hint">
              <el-icon><InfoFilled /></el-icon>
              <span>如需账号，请联系系统管理员开通</span>
            </div>
            <router-link class="login-form__manual" to="/manual">查看使用说明书（无需登录）</router-link>
          </div>
        </div>

        <div class="login-footer">
          <div class="login-footer__copyright">
            © 2024-2026 天津天商酷凌科技有限公司
          </div>
          <div class="login-footer__version">
            版本 v1.0.0
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import { ElMessage } from 'element-plus'
import { Message, Lock, InfoFilled } from '@element-plus/icons-vue'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref()
const loading = ref(false)
const form = ref({ email: '', password: '' })
const rules = {
  email: [{ required: true, message: '请输入邮箱地址', trigger: 'blur' }],
  password: [{ required: true, message: '请输入登录密码', trigger: 'blur' }],
}

async function handleLogin() {
  await formRef.value.validate()
  loading.value = true
  try {
    await userStore.login(form.value.email, form.value.password)
    ElMessage.success('登录成功，欢迎回来！')
    router.push('/dashboard')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
/* ========== 页面基础 ========== */
.login-page {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

/* ========== 背景层 ========== */
.login-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
}

.login-bg__overlay {
  position: absolute;
  inset: 0;
  background: 
    radial-gradient(ellipse at 20% 20%, rgba(99, 102, 241, 0.15) 0%, transparent 50%),
    radial-gradient(ellipse at 80% 80%, rgba(139, 92, 246, 0.1) 0%, transparent 50%),
    radial-gradient(ellipse at 50% 50%, rgba(59, 130, 246, 0.08) 0%, transparent 60%);
}

.login-bg__pattern {
  position: absolute;
  inset: 0;
  background-image: 
    linear-gradient(rgba(255, 255, 255, 0.02) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.02) 1px, transparent 1px);
  background-size: 60px 60px;
}

.login-bg__glow {
  position: absolute;
  border-radius: 50%;
  filter: blur(80px);
  animation: float 20s ease-in-out infinite;
}

.login-bg__glow--1 {
  width: 600px;
  height: 600px;
  background: rgba(99, 102, 241, 0.2);
  top: -200px;
  left: -100px;
  animation-delay: 0s;
}

.login-bg__glow--2 {
  width: 500px;
  height: 500px;
  background: rgba(139, 92, 246, 0.15);
  bottom: -150px;
  right: -100px;
  animation-delay: -7s;
}

.login-bg__glow--3 {
  width: 400px;
  height: 400px;
  background: rgba(59, 130, 246, 0.1);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  animation-delay: -14s;
}

@keyframes float {
  0%, 100% { transform: translate(0, 0) scale(1); }
  25% { transform: translate(30px, -30px) scale(1.05); }
  50% { transform: translate(-20px, 20px) scale(0.95); }
  75% { transform: translate(20px, 30px) scale(1.02); }
}

/* ========== 主容器 ========== */
.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  width: 100%;
  max-width: 1200px;
  min-height: 700px;
  margin: 40px;
  background: rgba(255, 255, 255, 0.03);
  backdrop-filter: blur(20px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 24px;
  overflow: hidden;
  box-shadow: 
    0 25px 50px -12px rgba(0, 0, 0, 0.5),
    0 0 0 1px rgba(255, 255, 255, 0.05) inset;
}

/* ========== 左侧品牌区 ========== */
.login-brand {
  flex: 1;
  padding: 48px;
  display: flex;
  flex-direction: column;
  color: white;
  position: relative;
}

.login-brand__header {
  display: flex;
  align-items: center;
  gap: 20px;
  margin-bottom: 48px;
}

.login-brand__logo {
  flex-shrink: 0;
}

.login-brand__company {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.login-brand__name {
  font-size: 28px;
  font-weight: 700;
  letter-spacing: -0.02em;
  margin: 0;
  background: linear-gradient(135deg, #fff 0%, rgba(255,255,255,0.8) 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.login-brand__corp {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.6);
  margin: 0;
  font-weight: 500;
}

/* ========== Slogan ========== */
.login-brand__slogan {
  margin-bottom: 48px;
  padding: 24px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.2) 0%, rgba(139, 92, 246, 0.1) 100%);
  border: 1px solid rgba(99, 102, 241, 0.3);
  border-radius: 16px;
  position: relative;
  overflow: hidden;
}

.login-brand__slogan::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: linear-gradient(90deg, transparent, rgba(99, 102, 241, 0.8), transparent);
}

.login-brand__slogan-main {
  font-size: 22px;
  font-weight: 700;
  margin-bottom: 8px;
  background: linear-gradient(135deg, #a5b4fc 0%, #c4b5fd 50%, #93c5fd 100%);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.login-brand__slogan-sub {
  font-size: 14px;
  color: rgba(255, 255, 255, 0.7);
  line-height: 1.6;
}

/* ========== 功能卡片 ========== */
.login-brand__features {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  margin-bottom: 32px;
}

.feature-card {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 14px;
  transition: all 0.3s ease;
}

.feature-card:hover {
  background: rgba(255, 255, 255, 0.08);
  border-color: rgba(255, 255, 255, 0.15);
  transform: translateY(-2px);
}

.feature-card__icon {
  width: 42px;
  height: 42px;
  background: linear-gradient(135deg, rgba(99, 102, 241, 0.3) 0%, rgba(99, 102, 241, 0.1) 100%);
  border: 1px solid rgba(99, 102, 241, 0.3);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 20px;
  color: #a5b4fc;
  flex-shrink: 0;
}

.feature-card__icon--success {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.3) 0%, rgba(34, 197, 94, 0.1) 100%);
  border-color: rgba(34, 197, 94, 0.3);
  color: #86efac;
}

.feature-card__icon--warning {
  background: linear-gradient(135deg, rgba(245, 158, 11, 0.3) 0%, rgba(245, 158, 11, 0.1) 100%);
  border-color: rgba(245, 158, 11, 0.3);
  color: #fcd34d;
}

.feature-card__icon--info {
  background: linear-gradient(135deg, rgba(14, 165, 233, 0.3) 0%, rgba(14, 165, 233, 0.1) 100%);
  border-color: rgba(14, 165, 233, 0.3);
  color: #7dd3fc;
}

.feature-card__content h3 {
  font-size: 15px;
  font-weight: 600;
  margin: 0 0 4px 0;
  color: rgba(255, 255, 255, 0.95);
}

.feature-card__content p {
  font-size: 12px;
  color: rgba(255, 255, 255, 0.55);
  margin: 0;
  line-height: 1.5;
}

/* ========== 团队口号 ========== */
.login-brand__motto {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px 24px;
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.15) 0%, rgba(16, 185, 129, 0.08) 100%);
  border: 1px solid rgba(34, 197, 94, 0.25);
  border-radius: 14px;
  margin-top: auto;
}

.motto-icon {
  font-size: 32px;
}

.motto-text {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.motto-highlight {
  font-size: 18px;
  font-weight: 700;
  color: #86efac;
}

.motto-sub {
  font-size: 13px;
  color: rgba(255, 255, 255, 0.6);
}

/* ========== 右侧登录区 ========== */
.login-form-area {
  width: 440px;
  flex-shrink: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 48px;
  background: rgba(255, 255, 255, 0.98);
  position: relative;
}

.login-form-card {
  width: 100%;
}

.login-form__header {
  margin-bottom: 36px;
  text-align: center;
}

.login-form__title {
  font-size: 28px;
  font-weight: 700;
  color: #1e293b;
  margin: 0 0 8px 0;
}

.login-form__subtitle {
  font-size: 15px;
  color: #64748b;
  margin: 0;
}

/* ========== 表单样式 ========== */
.login-input :deep(.el-input__wrapper) {
  padding: 4px 16px;
  border-radius: 12px;
  box-shadow: none;
  border: 2px solid #e2e8f0;
  transition: all 0.2s ease;
}

.login-input :deep(.el-input__wrapper:hover) {
  border-color: #cbd5e1;
}

.login-input :deep(.el-input__wrapper.is-focus) {
  border-color: #6366f1;
  box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1);
}

.login-input :deep(.el-input__inner) {
  height: 48px;
  font-size: 15px;
}

.login-input :deep(.el-input__prefix) {
  font-size: 18px;
  color: #94a3b8;
}

.login-btn {
  width: 100%;
  height: 52px;
  font-size: 16px;
  font-weight: 600;
  border-radius: 12px;
  background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
  border: none;
  box-shadow: 0 4px 14px rgba(99, 102, 241, 0.35);
  transition: all 0.3s ease;
}

.login-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(99, 102, 241, 0.45);
}

.login-btn:active {
  transform: translateY(0);
}

/* ========== 底部信息 ========== */
.login-form__footer {
  margin-top: 24px;
}

.login-form__hint {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 13px;
  color: #94a3b8;
  padding: 12px 16px;
  background: #f8fafc;
  border-radius: 10px;
}

.login-form__hint .el-icon {
  font-size: 16px;
  color: #6366f1;
}

.login-form__manual {
  display: block;
  text-align: center;
  margin-top: 14px;
  font-size: 13px;
  color: #6366f1;
  text-decoration: none;
}

.login-form__manual:hover {
  text-decoration: underline;
}

.login-footer {
  position: absolute;
  bottom: 24px;
  left: 48px;
  right: 48px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 16px;
  border-top: 1px solid #e2e8f0;
}

.login-footer__copyright {
  font-size: 12px;
  color: #94a3b8;
}

.login-footer__version {
  font-size: 12px;
  color: #cbd5e1;
  padding: 4px 10px;
  background: #f1f5f9;
  border-radius: 6px;
}

/* ========== 响应式 ========== */
@media (max-width: 1024px) {
  .login-container {
    flex-direction: column;
    max-width: 480px;
    min-height: auto;
    margin: 20px;
  }

  .login-brand {
    padding: 32px;
  }

  .login-brand__features {
    grid-template-columns: 1fr;
  }

  .login-brand__motto {
    display: none;
  }

  .login-form-area {
    width: 100%;
    padding: 32px;
  }

  .login-footer {
    position: static;
    margin-top: 32px;
    flex-direction: column;
    gap: 8px;
  }
}

@media (max-width: 640px) {
  .login-container {
    margin: 0;
    border-radius: 0;
    min-height: 100vh;
  }

  .login-brand {
    display: none;
  }

  .login-form-area {
    min-height: 100vh;
    justify-content: center;
  }
}
</style>
