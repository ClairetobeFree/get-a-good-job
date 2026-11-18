<script setup>
import { reactive, watch } from 'vue'
import { ElMessage } from 'element-plus'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  model: { type: Object, default: null },
  saving: { type: Boolean, default: false },
})
const emit = defineEmits(['update:modelValue', 'save'])

const presets = [
  { label: 'DeepSeek', provider: 'openai', base_url: 'https://api.deepseek.com/v1', model: 'deepseek-chat' },
  { label: '通义千问', provider: 'openai', base_url: 'https://dashscope.aliyuncs.com/compatible-mode/v1', model: 'qwen-plus' },
  { label: '智谱 GLM', provider: 'openai', base_url: 'https://open.bigmodel.cn/api/paas/v4', model: 'glm-4-flash' },
  { label: 'Moonshot', provider: 'openai', base_url: 'https://api.moonshot.cn/v1', model: 'moonshot-v1-8k' },
  { label: 'OpenAI', provider: 'openai', base_url: 'https://api.openai.com/v1', model: 'gpt-4o-mini' },
  { label: 'Anthropic', provider: 'anthropic', base_url: 'https://api.anthropic.com', model: '' },
]
const form = reactive({ name: '', provider: 'openai', base_url: '', model: '', api_key: '' })
const editing = () => props.model?.id != null

function resetForm() {
  Object.assign(form, props.model
    ? { name: props.model.name || '', provider: props.model.provider || 'openai', base_url: props.model.base_url || '', model: props.model.model || '', api_key: '' }
    : { name: '', provider: 'openai', base_url: '', model: '', api_key: '' })
}

watch(() => [props.modelValue, props.model], ([visible]) => {
  if (visible) resetForm()
}, { immediate: true })

function applyPreset(preset) {
  Object.assign(form, { provider: preset.provider, base_url: preset.base_url, model: preset.model })
  if (!form.name) form.name = preset.label
}

function submit() {
  if (!form.name || !form.base_url || !form.model) return ElMessage.error('名称、Base URL、模型名均为必填')
  if (!editing() && !form.api_key) return ElMessage.error('请填写 API Key')
  emit('save', { id: props.model?.id ?? null, model: { ...form } })
}
</script>

<template>
  <el-dialog :model-value="modelValue" :title="editing() ? '编辑模型' : '添加模型'" width="520px" @update:model-value="emit('update:modelValue', $event)">
    <div v-if="!editing()" class="presets">
      <span class="hint">快速填充：</span>
      <el-button v-for="preset in presets" :key="preset.label" size="small" @click="applyPreset(preset)">{{ preset.label }}</el-button>
    </div>
    <el-form label-width="90px">
      <el-form-item label="名称"><el-input v-model="form.name" placeholder="如：DeepSeek 个人" /></el-form-item>
      <el-form-item label="协议">
        <el-radio-group v-model="form.provider">
          <el-radio value="openai">OpenAI 兼容</el-radio>
          <el-radio value="anthropic">Anthropic</el-radio>
        </el-radio-group>
      </el-form-item>
      <el-form-item label="Base URL"><el-input v-model="form.base_url" /></el-form-item>
      <el-form-item label="模型名"><el-input v-model="form.model" placeholder="如 deepseek-chat" /></el-form-item>
      <el-form-item label="API Key"><el-input v-model="form.api_key" show-password :placeholder="editing() ? '留空表示不修改' : 'sk-...'" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="emit('update:modelValue', false)">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.presets { margin-bottom: 12px; display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.hint { color: var(--color-text-disabled); font-size: var(--font-size-caption); }
</style>
