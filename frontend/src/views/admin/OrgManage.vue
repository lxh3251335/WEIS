<template>
  <div class="org-manage">
    <PageHeader title="组织架构" subtitle="管理公司部门与团队结构" />

    <div class="org-layout">
      <!-- 左侧：部门列表 -->
      <div class="card org-sidebar">
        <div class="card__header">
          <h3 class="card__title">部门</h3>
          <button class="add-btn" @click="openDeptDialog()">
            <el-icon :size="16"><Plus /></el-icon>
          </button>
        </div>
        <div class="card__body" v-loading="loadingDept">
          <template v-if="departments.length">
            <div
              v-for="dept in departments"
              :key="dept.id"
              class="dept-item"
              :class="{ active: selectedDeptId === dept.id }"
              @click="selectDept(dept.id)"
            >
              <div class="dept-item__info">
                <span class="dept-item__name">{{ dept.name }}</span>
                <span v-if="dept.description" class="dept-item__desc">{{ dept.description }}</span>
              </div>
              <div class="dept-item__actions" @click.stop>
                <button class="icon-btn" @click="openDeptDialog(dept)">
                  <el-icon :size="14"><Edit /></el-icon>
                </button>
                <el-popconfirm title="确定删除该部门？" @confirm="deleteDept(dept.id)">
                  <template #reference>
                    <button class="icon-btn icon-btn--danger">
                      <el-icon :size="14"><Delete /></el-icon>
                    </button>
                  </template>
                </el-popconfirm>
              </div>
            </div>
          </template>
          <EmptyState v-else text="暂无部门" />
        </div>
      </div>

      <!-- 右侧：团队列表 -->
      <div class="card org-main">
        <div class="card__header">
          <h3 class="card__title">
            {{ selectedDeptName ? selectedDeptName + ' - 团队' : '团队列表' }}
          </h3>
          <button class="add-btn" @click="openTeamDialog()">
            <el-icon :size="16"><Plus /></el-icon>
            <span>新增团队</span>
          </button>
        </div>
        <div class="card__body" v-loading="loadingTeam">
          <template v-if="filteredTeams.length">
            <div class="team-grid">
              <div v-for="team in filteredTeams" :key="team.id" class="team-card">
                <div class="team-card__top">
                  <div class="team-card__icon">
                    <el-icon :size="20"><UserFilled /></el-icon>
                  </div>
                  <div class="team-card__actions">
                    <button class="icon-btn" @click="openTeamDialog(team)">
                      <el-icon :size="14"><Edit /></el-icon>
                    </button>
                    <el-popconfirm title="确定删除该团队？" @confirm="deleteTeam(team.id)">
                      <template #reference>
                        <button class="icon-btn icon-btn--danger">
                          <el-icon :size="14"><Delete /></el-icon>
                        </button>
                      </template>
                    </el-popconfirm>
                  </div>
                </div>
                <div class="team-card__name">{{ team.name }}</div>
                <TagBadge :label="team.department_name || '未分配'" variant="info" />
              </div>
            </div>
          </template>
          <EmptyState v-else :text="selectedDeptId ? '该部门下暂无团队' : '请选择一个部门查看团队'">
            <template v-if="selectedDeptId" #action>
              <el-button type="primary" size="small" @click="openTeamDialog()">新增团队</el-button>
            </template>
          </EmptyState>
        </div>
      </div>
    </div>

    <!-- 部门弹窗 -->
    <el-dialog
      v-model="deptDialogVisible"
      :title="deptForm.id ? '编辑部门' : '新增部门'"
      width="440px"
      :close-on-click-modal="false"
    >
      <div class="dialog-form">
        <div class="form-group">
          <label class="form-label">部门名称</label>
          <el-input v-model="deptForm.name" placeholder="请输入部门名称" />
        </div>
        <div class="form-group">
          <label class="form-label">描述</label>
          <el-input v-model="deptForm.description" type="textarea" :rows="3" placeholder="可选描述信息" />
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="deptDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveDept" :loading="saving">保存</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 团队弹窗 -->
    <el-dialog
      v-model="teamDialogVisible"
      :title="teamForm.id ? '编辑团队' : '新增团队'"
      width="440px"
      :close-on-click-modal="false"
    >
      <div class="dialog-form">
        <div class="form-group">
          <label class="form-label">团队名称</label>
          <el-input v-model="teamForm.name" placeholder="请输入团队名称" />
        </div>
        <div class="form-group">
          <label class="form-label">所属部门</label>
          <el-select v-model="teamForm.department_id" placeholder="选择部门" style="width: 100%">
            <el-option v-for="d in departments" :key="d.id" :label="d.name" :value="d.id" />
          </el-select>
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="teamDialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveTeam" :loading="saving">保存</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { orgApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Plus, Edit, Delete, UserFilled } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import EmptyState from '@/components/EmptyState.vue'
import TagBadge from '@/components/TagBadge.vue'

const loadingDept = ref(false)
const loadingTeam = ref(false)
const saving = ref(false)
const departments = ref([])
const teams = ref([])
const selectedDeptId = ref(null)

const deptDialogVisible = ref(false)
const teamDialogVisible = ref(false)
const deptForm = ref({ name: '', description: '' })
const teamForm = ref({ name: '', department_id: null })

const selectedDeptName = computed(() => {
  const dept = departments.value.find(d => d.id === selectedDeptId.value)
  return dept?.name || ''
})

const filteredTeams = computed(() => {
  if (!selectedDeptId.value) return []
  return teams.value.filter(t => t.department_id === selectedDeptId.value)
})

function selectDept(id) {
  selectedDeptId.value = selectedDeptId.value === id ? null : id
}

function openDeptDialog(dept = null) {
  deptForm.value = dept ? { ...dept } : { name: '', description: '' }
  deptDialogVisible.value = true
}

function openTeamDialog(team = null) {
  teamForm.value = team
    ? { ...team }
    : { name: '', department_id: selectedDeptId.value }
  teamDialogVisible.value = true
}

async function saveDept() {
  if (!deptForm.value.name.trim()) {
    ElMessage.warning('请输入部门名称')
    return
  }
  saving.value = true
  try {
    if (deptForm.value.id) {
      await orgApi.updateDepartment(deptForm.value.id, deptForm.value)
    } else {
      await orgApi.createDepartment(deptForm.value)
    }
    ElMessage.success('保存成功')
    deptDialogVisible.value = false
    loadDepartments()
  } finally {
    saving.value = false
  }
}

async function saveTeam() {
  if (!teamForm.value.name.trim()) {
    ElMessage.warning('请输入团队名称')
    return
  }
  saving.value = true
  try {
    if (teamForm.value.id) {
      await orgApi.updateTeam(teamForm.value.id, teamForm.value)
    } else {
      await orgApi.createTeam(teamForm.value)
    }
    ElMessage.success('保存成功')
    teamDialogVisible.value = false
    loadTeams()
  } finally {
    saving.value = false
  }
}

async function deleteDept(id) {
  await orgApi.deleteDepartment(id)
  ElMessage.success('删除成功')
  if (selectedDeptId.value === id) selectedDeptId.value = null
  loadDepartments()
}

async function deleteTeam(id) {
  await orgApi.deleteTeam(id)
  ElMessage.success('删除成功')
  loadTeams()
}

async function loadDepartments() {
  loadingDept.value = true
  try {
    departments.value = await orgApi.listDepartments()
  } finally {
    loadingDept.value = false
  }
}

async function loadTeams() {
  loadingTeam.value = true
  try {
    teams.value = await orgApi.listTeams()
  } finally {
    loadingTeam.value = false
  }
}

onMounted(() => {
  loadDepartments()
  loadTeams()
})
</script>

<style scoped>
.org-manage {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

.org-layout {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: var(--space-lg);
  align-items: start;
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
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin: 0;
}

.card__body {
  padding: var(--space-sm) var(--space-lg);
}

/* 新增按钮 */
.add-btn {
  display: inline-flex;
  align-items: center;
  gap: var(--space-xs);
  padding: var(--space-sm) var(--space-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border: none;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.add-btn:hover {
  background: var(--color-primary);
  color: white;
}

/* 图标按钮 */
.icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: var(--radius-sm);
  border: none;
  background: transparent;
  color: var(--color-text-placeholder);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.icon-btn:hover {
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.icon-btn--danger:hover {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

/* 部门列表项 */
.dept-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-md);
  padding: var(--space-md) var(--space-lg);
  margin: var(--space-xs) 0;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: all var(--transition-fast);
}

.dept-item:hover {
  background: var(--color-bg);
}

.dept-item.active {
  background: var(--color-primary-bg);
}

.dept-item.active .dept-item__name {
  color: var(--color-primary);
  font-weight: var(--font-semibold);
}

.dept-item__info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
  flex: 1;
}

.dept-item__name {
  font-size: var(--text-base);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.dept-item__desc {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.dept-item__actions {
  display: flex;
  gap: 2px;
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.dept-item:hover .dept-item__actions {
  opacity: 1;
}

/* 团队网格 */
.team-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: var(--space-md);
  padding: var(--space-sm) 0;
}

.team-card {
  padding: var(--space-lg);
  background: var(--color-bg);
  border-radius: var(--radius-lg);
  transition: all var(--transition-fast);
}

.team-card:hover {
  box-shadow: var(--shadow-sm);
}

.team-card__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-md);
}

.team-card__icon {
  width: 36px;
  height: 36px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  background: var(--color-primary-bg);
  color: var(--color-primary);
}

.team-card__actions {
  display: flex;
  gap: 2px;
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.team-card:hover .team-card__actions {
  opacity: 1;
}

.team-card__name {
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin-bottom: var(--space-sm);
}

/* 弹窗表单 */
.dialog-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-xl);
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

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: var(--space-md);
}

@media (max-width: 768px) {
  .org-layout {
    grid-template-columns: 1fr;
  }
}
</style>
