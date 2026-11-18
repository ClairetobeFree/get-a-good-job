<script setup>
import { useRouter } from 'vue-router'
import { useAppStore } from '../stores/app'
import robotIcon from '../assets/figma/ai-robot.svg'

const router = useRouter()
const store = useAppStore()

async function onSwitch(id) {
  await store.switchModel(id)
}
</script>

<template>
  <header class="app-header">
    <div class="greeting">
      <strong>你好，求职者！</strong>
      <span>{{ store.profile.target_roles?.[0] || '欢迎回来' }}</span>
    </div>
    <div class="model-area">
      <img class="robot-icon" :src="robotIcon" alt="AI 模型" />
      <el-select v-if="store.models.length" :model-value="store.activeModel?.id" class="model-select" placeholder="选择模型" @change="onSwitch">
        <el-option v-for="model in store.models" :key="model.id" :label="model.name" :value="model.id" />
      </el-select>
      <el-button v-else class="model-empty" @click="router.push('/settings')">配置 AI 模型</el-button>
    </div>
  </header>
</template>

<style scoped>
.app-header { position: relative; z-index: 2; display: flex; width: 100%; height: var(--layout-header-height); flex: 0 0 var(--layout-header-height); align-items: center; justify-content: space-between; color: var(--color-surface-white); }
.greeting { display: flex; flex-direction: column; gap: 2px; }
.greeting strong { font-size: var(--font-size-heading-medium); font-weight: var(--font-weight-semibold); }
.greeting span { color: var(--color-text-on-dark-muted); font-size: var(--font-size-body-small); font-weight: var(--font-weight-medium); }
.model-area { display: flex; align-items: center; }
.model-area { gap: 12px; }
.robot-icon { width: 32px; height: 32px; object-fit: contain; }
.model-select { width: 143px; }
.model-select :deep(.el-select__wrapper) { min-height: 36px; border-radius: var(--radius-model-select); background: var(--color-surface-white); box-shadow: var(--shadow-model-select); }
.model-empty { height: 36px; color: var(--color-text-primary); background: var(--color-surface-white); border: 0; border-radius: var(--radius-model-select); box-shadow: var(--shadow-model-select); }
</style>
