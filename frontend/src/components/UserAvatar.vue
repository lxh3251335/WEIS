<template>
  <div class="user-avatar" :class="[`user-avatar--${size}`]">
    <el-avatar
      :size="avatarSize"
      :src="src"
      :style="{ background: bgColor, color: textColor }"
    >
      {{ initial }}
    </el-avatar>
    <div v-if="showName" class="user-avatar__info">
      <span class="user-avatar__name">{{ name }}</span>
      <span v-if="desc" class="user-avatar__desc">{{ desc }}</span>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  name: { type: String, default: '' },
  src: { type: String, default: '' },
  desc: { type: String, default: '' },
  size: { type: String, default: 'default', validator: v => ['small', 'default', 'large'].includes(v) },
  showName: { type: Boolean, default: false },
})

const sizeMap = { small: 28, default: 36, large: 44 }
const avatarSize = computed(() => sizeMap[props.size])
const initial = computed(() => props.name?.[0] || '?')

const colors = [
  { bg: '#EEF2FF', text: '#4F46E5' },
  { bg: '#F0FDF4', text: '#16A34A' },
  { bg: '#FEF3C7', text: '#D97706' },
  { bg: '#FEE2E2', text: '#DC2626' },
  { bg: '#E0F2FE', text: '#0284C7' },
  { bg: '#F3E8FF', text: '#9333EA' },
  { bg: '#FFE4E6', text: '#E11D48' },
  { bg: '#ECFDF5', text: '#059669' },
]

const colorIndex = computed(() => {
  if (!props.name) return 0
  let hash = 0
  for (let i = 0; i < props.name.length; i++) {
    hash = props.name.charCodeAt(i) + ((hash << 5) - hash)
  }
  return Math.abs(hash) % colors.length
})

const bgColor = computed(() => props.src ? undefined : colors[colorIndex.value].bg)
const textColor = computed(() => props.src ? undefined : colors[colorIndex.value].text)
</script>

<style scoped>
.user-avatar {
  display: inline-flex;
  align-items: center;
  gap: var(--space-sm);
}

.user-avatar__info {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.user-avatar__name {
  font-size: var(--text-base);
  font-weight: var(--font-medium);
  color: var(--color-text-primary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-avatar__desc {
  font-size: var(--text-xs);
  color: var(--color-text-secondary);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
</style>
