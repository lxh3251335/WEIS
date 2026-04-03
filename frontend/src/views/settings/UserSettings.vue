<template>
  <div class="user-settings">
    <PageHeader title="个人设置" subtitle="管理你的账户信息和安全设置" />

    <div class="settings-grid">
      <!-- 个人信息卡片 -->
      <div class="settings-card">
        <div class="card-header">
          <span class="card-title">个人信息</span>
          <span class="card-desc">更新你的基本资料</span>
        </div>

        <div class="profile-banner">
          <UserAvatar
            :name="userStore.user?.real_name || userStore.user?.username || ''"
            size="large"
            :show-name="false"
          />
          <div class="profile-banner__info">
            <span class="profile-banner__name">{{ userStore.user?.real_name || userStore.user?.username || '未设置' }}</span>
            <span class="profile-banner__meta">{{ userStore.user?.department_name || '' }}{{ userStore.user?.team_name ? ' · ' + userStore.user.team_name : '' }}</span>
          </div>
        </div>

        <div class="form-section">
          <div class="form-group">
            <label class="form-label">用户名</label>
            <div class="form-input form-input--disabled">{{ userStore.user?.username }}</div>
          </div>
          <div class="form-group">
            <label class="form-label">姓名</label>
            <input
              v-model="form.real_name"
              class="form-input"
              placeholder="请输入真实姓名"
            />
          </div>
          <div class="form-group">
            <label class="form-label">邮箱</label>
            <input
              v-model="form.email"
              class="form-input"
              type="email"
              placeholder="请输入工作邮箱"
            />
          </div>
          <div class="form-group">
            <label class="form-label">部门</label>
            <div class="form-input form-input--disabled">{{ userStore.user?.department_name || '-' }}</div>
          </div>
          <div class="form-group">
            <label class="form-label">团队</label>
            <div class="form-input form-input--disabled">{{ userStore.user?.team_name || '-' }}</div>
          </div>
        </div>

        <div class="card-footer">
          <button class="btn btn--primary" :disabled="saving" @click="saveProfile">
            <span v-if="saving" class="btn-loading"></span>
            {{ saving ? '保存中...' : '保存修改' }}
          </button>
        </div>
      </div>

      <!-- 右侧区域 -->
      <div class="settings-right">
        <!-- 修改密码卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <span class="card-title">修改密码</span>
            <span class="card-desc">定期更换密码以保障账户安全</span>
          </div>

          <div class="form-section">
            <div class="form-group">
              <label class="form-label">当前密码</label>
              <input
                v-model="pwdForm.old_password"
                class="form-input"
                type="password"
                placeholder="请输入当前密码"
              />
            </div>
            <div class="form-group">
              <label class="form-label">新密码</label>
              <input
                v-model="pwdForm.new_password"
                class="form-input"
                type="password"
                placeholder="至少 6 位字符"
              />
            </div>
            <div class="form-group">
              <label class="form-label">确认新密码</label>
              <input
                v-model="pwdForm.confirm_password"
                class="form-input"
                type="password"
                placeholder="再次输入新密码"
              />
            </div>
          </div>

          <div class="card-footer">
            <button class="btn btn--primary" :disabled="changingPwd" @click="changePassword">
              <span v-if="changingPwd" class="btn-loading"></span>
              {{ changingPwd ? '修改中...' : '修改密码' }}
            </button>
          </div>
        </div>

        <!-- 钉钉绑定卡片 -->
        <div class="settings-card">
          <div class="card-header">
            <span class="card-title">钉钉绑定</span>
            <span class="card-desc">绑定后可接收提醒通知</span>
          </div>

          <div class="form-section">
            <div v-if="userStore.user?.dingtalk_user_id" class="dingtalk-status dingtalk-status--bound">
              <svg class="dingtalk-icon" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd"/></svg>
              <div class="dingtalk-status__text">
                <span class="dingtalk-status__label">已绑定</span>
                <span class="dingtalk-status__id">ID: {{ userStore.user.dingtalk_user_id }}</span>
              </div>
            </div>
            <template v-else>
              <div class="dingtalk-status dingtalk-status--unbound">
                <svg class="dingtalk-icon dingtalk-icon--info" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clip-rule="evenodd"/></svg>
                <span class="dingtalk-status__label">尚未绑定钉钉账号</span>
              </div>
              <div class="form-group" style="margin-top: var(--space-lg)">
                <label class="form-label">钉钉用户 ID</label>
                <input
                  v-model="dingtalkId"
                  class="form-input"
                  placeholder="请输入钉钉用户 ID"
                />
              </div>
            </template>
          </div>

          <div v-if="!userStore.user?.dingtalk_user_id" class="card-footer">
            <button class="btn btn--primary" :disabled="bindingDt" @click="bindDingtalk">
              <span v-if="bindingDt" class="btn-loading"></span>
              {{ bindingDt ? '绑定中...' : '绑定' }}
            </button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useUserStore } from '@/stores/user'
import { authApi } from '@/api'
import { ElMessage } from 'element-plus'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'

const userStore = useUserStore()
const saving = ref(false)
const changingPwd = ref(false)
const bindingDt = ref(false)
const dingtalkId = ref('')

const form = ref({
  real_name: '',
  email: '',
})

const pwdForm = ref({
  old_password: '',
  new_password: '',
  confirm_password: '',
})

onMounted(() => {
  if (userStore.user) {
    form.value.real_name = userStore.user.real_name || ''
    form.value.email = userStore.user.email || ''
  }
})

async function saveProfile() {
  saving.value = true
  try {
    await authApi.updateMe(form.value)
    await userStore.fetchUser()
    ElMessage.success('保存成功')
  } finally {
    saving.value = false
  }
}

async function changePassword() {
  if (pwdForm.value.new_password !== pwdForm.value.confirm_password) {
    ElMessage.warning('两次密码不一致')
    return
  }
  if (pwdForm.value.new_password.length < 6) {
    ElMessage.warning('密码至少6位')
    return
  }
  changingPwd.value = true
  try {
    await authApi.changePassword({
      old_password: pwdForm.value.old_password,
      new_password: pwdForm.value.new_password,
    })
    ElMessage.success('密码修改成功')
    pwdForm.value = { old_password: '', new_password: '', confirm_password: '' }
  } finally {
    changingPwd.value = false
  }
}

async function bindDingtalk() {
  if (!dingtalkId.value.trim()) {
    ElMessage.warning('请输入钉钉用户ID')
    return
  }
  bindingDt.value = true
  try {
    await authApi.updateMe({ dingtalk_user_id: dingtalkId.value.trim() })
    await userStore.fetchUser()
    ElMessage.success('绑定成功')
  } finally {
    bindingDt.value = false
  }
}
</script>

<style scoped>
.user-settings {
  max-width: 960px;
  margin: 0 auto;
}

.settings-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-2xl);
  align-items: start;
}

.settings-right {
  display: flex;
  flex-direction: column;
  gap: var(--space-2xl);
}

/* 卡片 */
.settings-card {
  background: var(--color-surface);
  border-radius: var(--radius-xl);
  border: 1px solid var(--color-border-light);
  box-shadow: var(--shadow-xs);
  overflow: hidden;
}

.card-header {
  padding: var(--space-2xl) var(--space-2xl) 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-xs);
}

.card-title {
  font-size: var(--text-lg);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
}

.card-desc {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

.card-footer {
  padding: var(--space-lg) var(--space-2xl) var(--space-2xl);
  display: flex;
  justify-content: flex-end;
}

/* 头像横幅 */
.profile-banner {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  padding: var(--space-xl) var(--space-2xl);
  margin: var(--space-lg) var(--space-2xl) 0;
  background: var(--color-primary-bg);
  border-radius: var(--radius-lg);
}

.profile-banner__info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.profile-banner__name {
  font-size: var(--text-lg);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.profile-banner__meta {
  font-size: var(--text-sm);
  color: var(--color-text-secondary);
}

/* 表单 */
.form-section {
  padding: var(--space-xl) var(--space-2xl);
}

.form-group {
  margin-bottom: var(--space-lg);
}

.form-group:last-child {
  margin-bottom: 0;
}

.form-label {
  display: block;
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-secondary);
  margin-bottom: var(--space-sm);
}

.form-input {
  display: block;
  width: 100%;
  padding: var(--space-sm) var(--space-md);
  font-size: var(--text-base);
  color: var(--color-text-primary);
  background: var(--color-bg);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-md);
  outline: none;
  transition: border-color 0.15s, box-shadow 0.15s;
  box-sizing: border-box;
  line-height: 22px;
}

.form-input::placeholder {
  color: var(--color-text-placeholder);
}

.form-input:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px var(--color-primary-bg);
}

.form-input--disabled {
  color: var(--color-text-secondary);
  cursor: not-allowed;
  user-select: none;
}

/* 按钮 */
.btn {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-sm) var(--space-xl);
  font-size: var(--text-base);
  font-weight: var(--font-medium);
  border: none;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color 0.15s, opacity 0.15s;
  line-height: 22px;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn--primary {
  background: var(--color-primary);
  color: #fff;
}

.btn--primary:hover:not(:disabled) {
  opacity: 0.9;
}

.btn-loading {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: #fff;
  border-radius: 50%;
  animation: spin 0.6s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

/* 钉钉状态 */
.dingtalk-status {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  padding: var(--space-md) var(--space-lg);
  border-radius: var(--radius-md);
}

.dingtalk-status--bound {
  background: #F0FDF4;
  color: #16A34A;
}

.dingtalk-status--unbound {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.dingtalk-icon {
  width: 18px;
  height: 18px;
  flex-shrink: 0;
}

.dingtalk-status__text {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.dingtalk-status__label {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
}

.dingtalk-status__id {
  font-size: var(--text-xs);
  opacity: 0.7;
}

/* 响应式 */
@media (max-width: 768px) {
  .settings-grid {
    grid-template-columns: 1fr;
  }
}
</style>
