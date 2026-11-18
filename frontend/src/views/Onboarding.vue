<script setup>
import { useRouter } from 'vue-router'
import ProfileForm from '../components/ProfileForm.vue'

const router = useRouter()
</script>

<template>
  <div class="wrap">
    <el-card class="card" shadow="never">
      <h2>欢迎使用求职小助手</h2>
      <p class="sub">先告诉我你的求职意向。带 * 的为必填，其余信息之后都可以在「我的档案」里修改。</p>
      <ProfileForm submit-label="完成并开始" @saved="router.replace('/jobs')" />
    </el-card>
  </div>
</template>

<style scoped>
.wrap { min-height: 100vh; display: flex; justify-content: center; align-items: flex-start; padding: 48px 16px; box-sizing: border-box; }
.card { width: 720px; max-width: 100%; }
h2 { margin: 0 0 4px; }
.sub { color: #6b7280; margin: 0 0 24px; }
</style>
