<script setup>
import ProfileForm from '../components/ProfileForm.vue'
</script>

<template>
  <el-card shadow="never">
    <template #header>我的档案</template>
    <div style="max-width: 720px">
      <ProfileForm submit-label="保存修改" />
    </div>
  </el-card>
</template>
