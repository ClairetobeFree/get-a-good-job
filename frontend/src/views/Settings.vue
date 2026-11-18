<script setup>
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api } from '../api'
import { useAppStore } from '../stores/app'
import ModelEditorDialog from '../components/ModelEditorDialog.vue'

const store = useAppStore()

// ---- AI 模型 ----
const dlg = ref(false)
const editingModel = ref(null)
const modelSaving = ref(false)
const testing = reactive({})

function openDlg(m) {
  editingModel.value = m || null
  dlg.value = true
}
async function saveModel({ id, model }) {
  modelSaving.value = true
  try {
    if (id) await api.updateModel(id, model)
    else await api.createModel(model)
    dlg.value = false
    await store.refreshModels()
  } finally {
    modelSaving.value = false
  }
}
async function removeModel(m) {
  await ElMessageBox.confirm(`删除模型「${m.name}」？`, '确认', { type: 'warning' })
  await api.deleteModel(m.id)
  await store.refreshModels()
}
async function testModel(m) {
  testing[m.id] = true
  try {
    const r = await api.testModel(m.id)
    r.ok ? ElMessage.success('连接成功') : ElMessage.error(r.error)
  } finally {
    testing[m.id] = false
  }
}

// ---- 第三方服务 ----
const svc = reactive({ amap_web_key: '', amap_js_key: '', amap_js_secret: '', qweather_key: '', qweather_host: '' })
async function saveSvc() {
  await api.saveSettings({ ...svc })
  ElMessage.success('已保存')
}
onMounted(async () => Object.assign(svc, await api.getSettings()))
</script>

<template>
  <div class="stack">
    <el-card shadow="never">
      <template #header>
        <div class="head"><span>AI 模型（可添加多个，顶栏全局切换）</span><el-button type="primary" @click="openDlg()">添加模型</el-button></div>
      </template>
      <el-table :data="store.models" empty-text="尚未添加模型">
        <el-table-column label="当前" width="70">
          <template #default="{ row }"><el-tag v-if="row.is_active" type="success">使用中</el-tag></template>
        </el-table-column>
        <el-table-column prop="name" label="名称" width="140" />
        <el-table-column prop="model" label="模型" width="180" />
        <el-table-column prop="base_url" label="Base URL" min-width="240" show-overflow-tooltip />
        <el-table-column prop="api_key_masked" label="API Key" width="140" />
        <el-table-column label="操作" width="260">
          <template #default="{ row }">
            <el-button link type="primary" :disabled="row.is_active" @click="store.switchModel(row.id)">设为当前</el-button>
            <el-button link :loading="testing[row.id]" @click="testModel(row)">测试</el-button>
            <el-button link @click="openDlg(row)">编辑</el-button>
            <el-button link type="danger" @click="removeModel(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
      <p class="hint">提示：使用 AI 分析时，你的简历与职位信息会发送给你所选的模型厂商。API Key 仅加密保存在本机。</p>
    </el-card>

    <el-card shadow="never">
      <template #header>地图服务</template>
      <el-form label-width="150px" style="max-width: 720px">
        <el-form-item label="高德 Web 服务 Key"><el-input v-model="svc.amap_web_key" show-password placeholder="用于定位、POI 搜索、地理编码、通勤路线" /></el-form-item>
        <el-form-item label="高德 JS API Key"><el-input v-model="svc.amap_js_key" show-password placeholder="用于页面中展示地图" /></el-form-item>
        <el-form-item label="高德 JS 安全密钥"><el-input v-model="svc.amap_js_secret" show-password /></el-form-item>
        <el-form-item label="和风天气 API Host"><el-input v-model="svc.qweather_host" placeholder="控制台「设置」中你专属的 API Host，如 xxxx.qweatherapi.com" /></el-form-item>
        <el-form-item label="和风天气 API Key"><el-input v-model="svc.qweather_key" show-password /></el-form-item>
        <el-form-item><el-button type="primary" @click="saveSvc">保存</el-button></el-form-item>
      </el-form>
    </el-card>

    <ModelEditorDialog v-model="dlg" :model="editingModel" :saving="modelSaving" @save="saveModel" />
  </div>
</template>

<style scoped>
.stack { display: flex; flex-direction: column; gap: 16px; }
.head { display: flex; justify-content: space-between; align-items: center; }
.hint { color: #9ca3af; font-size: 12px; margin: 8px 0 0; }
.presets { margin-bottom: 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
</style>
