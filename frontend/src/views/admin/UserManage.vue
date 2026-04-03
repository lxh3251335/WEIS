<template>
  <div class="user-manage">
    <PageHeader title="用户管理" subtitle="管理系统用户角色与权限">
      <div class="header-actions">
        <el-input
          v-model="search"
          placeholder="搜索姓名 / 邮箱"
          clearable
          :prefix-icon="SearchIcon"
          class="search-input"
        />
        <el-button type="primary" @click="openCreate">
          <el-icon><Plus /></el-icon>
          添加用户
        </el-button>
      </div>
    </PageHeader>

    <!-- 表格 -->
    <div class="card">
      <el-table :data="filteredUsers" v-loading="loading" class="modern-table" row-key="id">
        <el-table-column label="用户" min-width="180">
          <template #default="{ row }">
            <UserAvatar :name="row.name" :desc="row.email" show-name />
          </template>
        </el-table-column>
        <el-table-column prop="email" label="邮箱" min-width="200">
          <template #default="{ row }">
            <span class="text-secondary">{{ row.email || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="角色" width="120">
          <template #default="{ row }">
            <TagBadge :label="roleLabel(row.role)" :variant="roleVariant(row.role)" />
          </template>
        </el-table-column>
        <el-table-column label="团队" width="140">
          <template #default="{ row }">
            <span class="text-secondary">{{ row.team_name || '--' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="90" align="center">
          <template #default="{ row }">
            <TagBadge
              :label="row.is_active ? '启用' : '禁用'"
              :variant="row.is_active ? 'success' : 'danger'"
              dot
            />
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" align="center">
          <template #default="{ row }">
            <button class="action-btn" @click="openEdit(row)">
              <el-icon :size="16"><Edit /></el-icon>
            </button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 创建/编辑抽屉 -->
    <el-drawer
      v-model="drawerVisible"
      :title="isCreateMode ? '添加用户' : '编辑用户'"
      :size="420"
      :close-on-click-modal="true"
    >
      <div class="drawer-body">
        <div class="form-group">
          <label class="form-label">姓名 <span class="required">*</span></label>
          <el-input v-model="editForm.name" :disabled="!isCreateMode" placeholder="输入用户姓名" />
        </div>
        <div class="form-group">
          <label class="form-label">邮箱 <span class="required">*</span></label>
          <el-input v-model="editForm.email" :disabled="!isCreateMode" placeholder="输入登录邮箱" />
        </div>
        <div v-if="isCreateMode" class="form-group">
          <label class="form-label">初始密码 <span class="required">*</span></label>
          <el-input v-model="editForm.password" type="password" show-password placeholder="设置初始密码" />
        </div>
        <div class="form-group">
          <label class="form-label">手机号</label>
          <el-input v-model="editForm.phone" placeholder="输入手机号（选填）" />
        </div>
        <div class="form-group">
          <label class="form-label">角色</label>
          <el-select v-model="editForm.role" style="width: 100%">
            <el-option label="普通员工" value="employee" />
            <el-option label="组长" value="leader" />
            <el-option label="经理" value="manager" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </div>
        <div class="form-group">
          <label class="form-label">团队</label>
          <el-select v-model="editForm.team_id" clearable placeholder="选择团队" style="width: 100%">
            <el-option v-for="t in teams" :key="t.id" :label="t.name" :value="t.id" />
          </el-select>
        </div>
        <div v-if="!isCreateMode" class="form-group">
          <label class="form-label">状态</label>
          <el-switch
            v-model="editForm.is_active"
            active-text="启用"
            inactive-text="禁用"
            inline-prompt
          />
        </div>
      </div>
      <template #footer>
        <div class="drawer-footer">
          <el-button @click="drawerVisible = false">取消</el-button>
          <el-button type="primary" @click="handleSave" :loading="saving">
            {{ isCreateMode ? '创建' : '保存' }}
          </el-button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { adminApi, orgApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Search as SearchIcon, Edit, Plus } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import UserAvatar from '@/components/UserAvatar.vue'
import TagBadge from '@/components/TagBadge.vue'

const loading = ref(false)
const saving = ref(false)
const search = ref('')
const users = ref([])
const teams = ref([])
const drawerVisible = ref(false)
const isCreateMode = ref(false)
const editForm = ref({})

const roleLabels = { employee: '普通员工', leader: '组长', manager: '经理', admin: '管理员' }
const roleLabel = (r) => roleLabels[r] || r
const roleVariant = (r) => ({ admin: 'danger', manager: 'warning', leader: 'success' }[r] || 'info')

const filteredUsers = computed(() => {
  if (!search.value) return users.value
  const s = search.value.toLowerCase()
  return users.value.filter(u =>
    u.email?.toLowerCase().includes(s) || u.name?.toLowerCase().includes(s)
  )
})

function openCreate() {
  isCreateMode.value = true
  editForm.value = {
    name: '',
    email: '',
    password: '',
    phone: '',
    role: 'employee',
    team_id: null,
  }
  drawerVisible.value = true
}

function openEdit(row) {
  isCreateMode.value = false
  editForm.value = { ...row }
  drawerVisible.value = true
}

async function handleSave() {
  if (!editForm.value.name?.trim()) {
    ElMessage.warning('请输入用户姓名')
    return
  }
  if (!editForm.value.email?.trim()) {
    ElMessage.warning('请输入邮箱')
    return
  }
  if (isCreateMode.value && !editForm.value.password?.trim()) {
    ElMessage.warning('请设置初始密码')
    return
  }

  saving.value = true
  try {
    if (isCreateMode.value) {
      await adminApi.createUser({
        name: editForm.value.name,
        email: editForm.value.email,
        password: editForm.value.password,
        phone: editForm.value.phone || null,
        role: editForm.value.role,
        team_id: editForm.value.team_id,
      })
      ElMessage.success('用户创建成功')
    } else {
      await adminApi.updateUser(editForm.value.id, {
        role: editForm.value.role,
        team_id: editForm.value.team_id,
        is_active: editForm.value.is_active,
      })
      ElMessage.success('保存成功')
    }
    drawerVisible.value = false
    loadUsers()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '操作失败')
  } finally {
    saving.value = false
  }
}

async function loadUsers() {
  loading.value = true
  try {
    users.value = await adminApi.listUsers()
  } catch (err) {
    ElMessage.error(err.response?.data?.detail || '加载用户列表失败')
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  loadUsers()
  try { 
    teams.value = await orgApi.listTeams() 
  } catch { 
    /* teams might not exist yet */ 
  }
})
</script>

<style scoped>
.user-manage {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: var(--space-md);
}

.search-input {
  width: 260px;
}

/* 卡片 */
.card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  overflow: hidden;
}

/* 表格 */
.modern-table {
  --el-table-border-color: var(--color-divider);
  --el-table-header-bg-color: var(--color-bg);
  --el-table-header-text-color: var(--color-text-secondary);
  --el-table-text-color: var(--color-text-primary);
  --el-table-row-hover-bg-color: var(--color-bg);
  font-size: var(--text-sm);
  width: 100%;
}

:deep(.modern-table th.el-table__cell) {
  font-weight: var(--font-medium);
  font-size: var(--text-xs);
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.text-secondary {
  color: var(--color-text-secondary);
  font-size: var(--text-sm);
}

/* 操作按钮 */
.action-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border-radius: var(--radius-md);
  border: none;
  background: transparent;
  color: var(--color-text-secondary);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.action-btn:hover {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

/* 抽屉表单 */
.drawer-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
  padding: var(--space-lg) 0;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-sm);
}

.form-label {
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
}

.required {
  color: var(--color-danger);
}

.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-md);
}
</style>
