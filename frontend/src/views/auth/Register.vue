<template>
  <div class="auth-page">
    <div class="auth-brand">
      <div class="auth-brand__content">
        <div class="auth-brand__logo">
          <svg width="48" height="48" viewBox="0 0 24 24" fill="none">
            <rect x="3" y="3" width="18" height="18" rx="4" fill="white" />
            <path d="M8 9h8M8 12h6M8 15h4" stroke="var(--color-primary)" stroke-width="1.5" stroke-linecap="round" />
          </svg>
        </div>
        <h1 class="auth-brand__title">加入我们</h1>
        <p class="auth-brand__subtitle">创建账号，开始高效的工作汇报之旅</p>
      </div>
    </div>

    <div class="auth-form-area">
      <div class="auth-form-wrapper">
        <h2 class="auth-form__title">创建账号</h2>
        <p class="auth-form__subtitle">填写信息完成注册</p>

        <el-form :model="form" :rules="rules" ref="formRef" @submit.prevent="handleRegister" size="large">
          <el-form-item prop="name">
            <el-input v-model="form.name" placeholder="请输入姓名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="email">
            <el-input v-model="form.email" placeholder="请输入邮箱" :prefix-icon="Message" />
          </el-form-item>
          <el-form-item prop="phone">
            <el-input v-model="form.phone" placeholder="手机号（选填）" :prefix-icon="Phone" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input v-model="form.password" type="password" placeholder="请设置密码" :prefix-icon="Lock" show-password />
          </el-form-item>
          <el-form-item prop="confirmPassword">
            <el-input v-model="form.confirmPassword" type="password" placeholder="确认密码" :prefix-icon="Lock" show-password @keyup.enter="handleRegister" />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" :loading="loading" @click="handleRegister" class="auth-form__btn">注 册</el-button>
          </el-form-item>
        </el-form>

        <div class="auth-form__footer">
          已有账号？<router-link to="/login">立即登录</router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { authApi } from '@/api'
import { ElMessage } from 'element-plus'
import { User, Message, Phone, Lock } from '@element-plus/icons-vue'

const router = useRouter()
const formRef = ref()
const loading = ref(false)
const form = ref({ name: '', email: '', phone: '', password: '', confirmPassword: '' })

const validateConfirm = (rule, value, callback) => {
  if (value !== form.value.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入有效邮箱', trigger: 'blur' },
  ],
  password: [
    { required: true, message: '请设置密码', trigger: 'blur' },
    { min: 6, message: '密码至少6位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请确认密码', trigger: 'blur' },
    { validator: validateConfirm, trigger: 'blur' },
  ],
}

async function handleRegister() {
  await formRef.value.validate()
  loading.value = true
  try {
    await authApi.register({
      name: form.value.name,
      email: form.value.email,
      phone: form.value.phone,
      password: form.value.password,
    })
    ElMessage.success('注册成功，请登录')
    router.push('/login')
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  height: 100vh;
  display: flex;
}

.auth-brand {
  flex: 1;
  background: linear-gradient(135deg, var(--color-primary-light) 0%, var(--color-primary-dark) 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4xl);
  position: relative;
  overflow: hidden;
}

.auth-brand::before {
  content: '';
  position: absolute;
  top: -50%;
  right: -20%;
  width: 600px;
  height: 600px;
  border-radius: 50%;
  background: rgba(255, 255, 255, 0.05);
}

.auth-brand__content {
  position: relative;
  z-index: 1;
  color: white;
  max-width: 420px;
}

.auth-brand__logo {
  width: 64px;
  height: 64px;
  background: rgba(255, 255, 255, 0.15);
  border-radius: var(--radius-xl);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: var(--space-2xl);
}

.auth-brand__title {
  font-size: var(--text-4xl);
  font-weight: var(--font-bold);
  margin-bottom: var(--space-sm);
}

.auth-brand__subtitle {
  font-size: var(--text-lg);
  opacity: 0.8;
}

.auth-form-area {
  width: 480px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4xl);
  background: var(--color-bg-white);
  flex-shrink: 0;
  overflow-y: auto;
}

.auth-form-wrapper {
  width: 100%;
  max-width: 360px;
}

.auth-form__title {
  font-size: var(--text-3xl);
  font-weight: var(--font-bold);
  color: var(--color-text-primary);
  margin-bottom: var(--space-xs);
}

.auth-form__subtitle {
  font-size: var(--text-base);
  color: var(--color-text-secondary);
  margin-bottom: var(--space-3xl);
}

.auth-form__btn {
  width: 100%;
  height: 44px;
  font-size: var(--text-md);
}

.auth-form__footer {
  text-align: center;
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
  margin-top: var(--space-2xl);
}

.auth-form__footer a {
  color: var(--color-primary);
  font-weight: var(--font-medium);
}

@media (max-width: 768px) {
  .auth-brand {
    display: none;
  }

  .auth-form-area {
    width: 100%;
  }
}
</style>
