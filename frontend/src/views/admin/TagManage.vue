<template>
  <div class="tag-manage">
    <PageHeader title="标签管理" subtitle="创建和管理工作标签分类">
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon>
        <span>新增标签</span>
      </el-button>
    </PageHeader>

    <!-- 搜索 + 分类筛选 -->
    <div class="filter-bar">
      <el-input
        v-model="search"
        placeholder="搜索标签名称"
        clearable
        :prefix-icon="SearchIcon"
        class="filter-bar__search"
      />
      <div class="filter-bar__categories">
        <button
          class="category-btn"
          :class="{ active: !selectedCategory }"
          @click="selectedCategory = null"
        >全部</button>
        <button
          v-for="cat in categories"
          :key="cat.id"
          class="category-btn"
          :class="{ active: selectedCategory === cat.id }"
          @click="selectedCategory = cat.id"
        >{{ cat.name }}</button>
      </div>
    </div>

    <!-- 标签卡片网格 -->
    <div v-loading="loading">
      <div v-if="filteredTags.length" class="tag-grid">
        <div v-for="tag in filteredTags" :key="tag.id" class="tag-card">
          <div class="tag-card__header">
            <div
              class="tag-card__color"
              :style="{ background: tag.color || 'var(--color-primary)' }"
            />
            <div class="tag-card__actions">
              <button class="icon-btn" @click="openDialog(tag)">
                <el-icon :size="14"><Edit /></el-icon>
              </button>
              <button class="icon-btn" @click="openMerge(tag)">
                <el-icon :size="14"><Connection /></el-icon>
              </button>
              <el-popconfirm title="确定删除该标签？" @confirm="handleDelete(tag.id)">
                <template #reference>
                  <button class="icon-btn icon-btn--danger">
                    <el-icon :size="14"><Delete /></el-icon>
                  </button>
                </template>
              </el-popconfirm>
            </div>
          </div>
          <div class="tag-card__name">{{ tag.name }}</div>
          <div class="tag-card__meta">
            <TagBadge
              v-if="tag.category_name"
              :label="tag.category_name"
              variant="primary"
            />
            <span v-else class="tag-card__no-cat">未分类</span>
            <span class="tag-card__count">{{ tag.usage_count || 0 }} 次使用</span>
          </div>
        </div>
      </div>
      <EmptyState v-else text="暂无标签数据">
        <template #action>
          <el-button type="primary" size="small" @click="openDialog()">新增标签</el-button>
        </template>
      </EmptyState>
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="form.id ? '编辑标签' : '新增标签'"
      width="440px"
      :close-on-click-modal="false"
    >
      <div class="dialog-form">
        <div class="form-group">
          <label class="form-label">标签名称</label>
          <el-input v-model="form.name" placeholder="请输入标签名称" />
        </div>
        <div class="form-group">
          <label class="form-label">分类</label>
          <el-select v-model="form.category_id" clearable placeholder="选择分类（可选）" style="width: 100%">
            <el-option v-for="c in categories" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </div>
        <div class="form-group">
          <label class="form-label">颜色</label>
          <el-color-picker v-model="form.color" />
        </div>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="dialogVisible = false">取消</el-button>
          <el-button type="primary" @click="saveTag" :loading="saving">保存</el-button>
        </div>
      </template>
    </el-dialog>

    <!-- 合并弹窗 -->
    <el-dialog
      v-model="mergeVisible"
      title="合并标签"
      width="440px"
      :close-on-click-modal="false"
    >
      <div class="dialog-form">
        <div class="merge-tip">
          将 <TagBadge :label="mergeSource?.name || ''" variant="warning" /> 合并到：
        </div>
        <div class="form-group">
          <label class="form-label">目标标签</label>
          <el-select v-model="mergeTargetId" placeholder="选择目标标签" style="width: 100%">
            <el-option
              v-for="t in tags.filter(t => t.id !== mergeSource?.id)"
              :key="t.id"
              :label="t.name"
              :value="t.id"
            />
          </el-select>
        </div>
        <p class="merge-desc">合并后，所有使用该标签的工作项将自动更新为目标标签</p>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="mergeVisible = false">取消</el-button>
          <el-button type="warning" @click="handleMerge" :loading="merging">确认合并</el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { tagApi } from '@/api'
import { ElMessage } from 'element-plus'
import { Plus, Edit, Delete, Connection, Search as SearchIcon } from '@element-plus/icons-vue'
import PageHeader from '@/components/PageHeader.vue'
import TagBadge from '@/components/TagBadge.vue'
import EmptyState from '@/components/EmptyState.vue'

const loading = ref(false)
const saving = ref(false)
const merging = ref(false)
const search = ref('')
const selectedCategory = ref(null)
const tags = ref([])
const categories = ref([])
const dialogVisible = ref(false)
const mergeVisible = ref(false)
const mergeSource = ref(null)
const mergeTargetId = ref(null)
const form = ref({ name: '', category_id: null, color: '' })

const filteredTags = computed(() => {
  let result = tags.value
  if (selectedCategory.value) {
    result = result.filter(t => t.category_id === selectedCategory.value)
  }
  if (search.value) {
    const s = search.value.toLowerCase()
    result = result.filter(t => t.name?.toLowerCase().includes(s))
  }
  return result
})

function openDialog(tag = null) {
  form.value = tag ? { ...tag } : { name: '', category_id: null, color: '' }
  dialogVisible.value = true
}

function openMerge(tag) {
  mergeSource.value = tag
  mergeTargetId.value = null
  mergeVisible.value = true
}

async function saveTag() {
  if (!form.value.name.trim()) {
    ElMessage.warning('请输入标签名称')
    return
  }
  saving.value = true
  try {
    if (form.value.id) {
      await tagApi.update(form.value.id, form.value)
    } else {
      await tagApi.create(form.value)
    }
    ElMessage.success('保存成功')
    dialogVisible.value = false
    loadTags()
  } finally {
    saving.value = false
  }
}

async function handleDelete(id) {
  await tagApi.delete(id)
  ElMessage.success('删除成功')
  loadTags()
}

async function handleMerge() {
  if (!mergeTargetId.value) {
    ElMessage.warning('请选择目标标签')
    return
  }
  merging.value = true
  try {
    await tagApi.update(mergeSource.value.id, { merge_to: mergeTargetId.value })
    ElMessage.success('合并成功')
    mergeVisible.value = false
    loadTags()
  } finally {
    merging.value = false
  }
}

async function loadTags() {
  loading.value = true
  try {
    tags.value = await tagApi.list()
  } finally {
    loading.value = false
  }
}

onMounted(async () => {
  loadTags()
  try { categories.value = await tagApi.listCategories() } catch { /* ignore */ }
})
</script>

<style scoped>
.tag-manage {
  padding: var(--space-2xl);
  max-width: 1280px;
  margin: 0 auto;
}

/* 筛选栏 */
.filter-bar {
  display: flex;
  align-items: center;
  gap: var(--space-lg);
  margin-bottom: var(--space-2xl);
}

.filter-bar__search {
  width: 260px;
  flex-shrink: 0;
}

.filter-bar__categories {
  display: flex;
  gap: var(--space-xs);
  flex-wrap: wrap;
}

.category-btn {
  padding: var(--space-xs) var(--space-md);
  font-size: var(--text-sm);
  font-weight: var(--font-medium);
  color: var(--color-text-secondary);
  background: var(--color-bg);
  border: 1px solid transparent;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: all var(--transition-fast);
  white-space: nowrap;
}

.category-btn:hover {
  color: var(--color-primary);
  background: var(--color-primary-bg);
}

.category-btn.active {
  color: var(--color-primary);
  background: var(--color-primary-bg);
  border-color: var(--color-primary);
}

/* 标签网格 */
.tag-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: var(--space-lg);
}

.tag-card {
  background: var(--color-surface);
  border: 1px solid var(--color-border-light);
  border-radius: var(--radius-xl);
  padding: var(--space-xl);
  transition: all var(--transition-fast);
}

.tag-card:hover {
  box-shadow: var(--shadow-sm);
  border-color: var(--color-primary-bg);
}

.tag-card__header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: var(--space-md);
}

.tag-card__color {
  width: 12px;
  height: 12px;
  border-radius: var(--radius-full);
}

.tag-card__actions {
  display: flex;
  gap: 2px;
  opacity: 0;
  transition: opacity var(--transition-fast);
}

.tag-card:hover .tag-card__actions {
  opacity: 1;
}

.tag-card__name {
  font-size: var(--text-base);
  font-weight: var(--font-semibold);
  color: var(--color-text-primary);
  margin-bottom: var(--space-sm);
}

.tag-card__meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-sm);
}

.tag-card__no-cat {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
}

.tag-card__count {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  font-variant-numeric: tabular-nums;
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

.merge-tip {
  display: flex;
  align-items: center;
  gap: var(--space-sm);
  font-size: var(--text-base);
  color: var(--color-text-primary);
}

.merge-desc {
  font-size: var(--text-xs);
  color: var(--color-text-placeholder);
  margin: 0;
}
</style>
