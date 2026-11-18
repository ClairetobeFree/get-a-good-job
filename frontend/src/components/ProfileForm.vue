<script setup>
import { reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useAppStore } from '../stores/app'

const props = defineProps({ submitLabel: { type: String, default: '保存' } })
const emit = defineEmits(['saved'])
const store = useAppStore()

const ROLE_PRESETS = ['UI设计师', 'B端产品设计师', '交互设计师', '用户体验设计师', '视觉设计师', '设计系统设计师', '前端开发工程师']
const CITY_PRESETS = ['北京', '上海', '广州', '深圳', '杭州', '成都', '南京', '武汉', '西安', '苏州', '重庆', '天津', '长沙', '厦门']

const formRef = ref()
const saving = ref(false)
const uploading = ref(false)
const form = reactive({
  target_roles: [],
  cities: [],
  home_address: '',
  home_location: null,
  commute: { drive_enabled: false, drive_max_min: 30, transit_enabled: false, transit_max_min: 45 },
  salary_min: null,
  salary_max: null,
})
let originalAddress = ''

function load() {
  const p = store.profile || {}
  form.target_roles = [...(p.target_roles || [])]
  form.cities = [...(p.cities || [])]
  form.home_address = p.home_address || ''
  form.home_location = p.home_location || null
  form.commute = {
    drive_enabled: !!p.commute?.drive_enabled,
    drive_max_min: p.commute?.drive_max_min ?? 30,
    transit_enabled: !!p.commute?.transit_enabled,
    transit_max_min: p.commute?.transit_max_min ?? 45,
  }
  form.salary_min = p.salary_min ?? null
  form.salary_max = p.salary_max ?? null
  originalAddress = form.home_address
}
load()
watch(() => store.profile, load)

const rules = {
  target_roles: [{ type: 'array', required: true, min: 1, message: '请至少选择一个目标岗位', trigger: 'change' }],
  cities: [{ type: 'array', required: true, min: 1, message: '请至少选择一个所在城市', trigger: 'change' }],
}

async function uploadResume({ file }) {
  uploading.value = true
  try {
    const r = await api.uploadResume(file)
    ElMessage.success(`简历已解析（${r.chars} 字）`)
    await store.refreshProfile()
  } finally {
    uploading.value = false
  }
}

async function submit() {
  await formRef.value.validate()
  if (form.salary_min && form.salary_max && form.salary_min > form.salary_max) {
    return ElMessage.error('期望薪资下限不能大于上限')
  }
  saving.value = true
  try {
    // 地址变化时尝试地理编码（失败不阻塞保存，只是无法算通勤）
    if (form.home_address && form.home_address !== originalAddress) {
      try {
        const g = await api.geocode(form.home_address, form.cities[0])
        form.home_location = { lng: g.lng, lat: g.lat }
      } catch {
        form.home_location = null
        ElMessage.warning('地址未能解析（请检查高德 Key 或地址），暂无法计算通勤时间')
      }
    }
    if (!form.home_address) form.home_location = null
    const payload = {
      ...form,
      commute: {
        drive_enabled: form.commute.drive_enabled,
        drive_max_min: form.commute.drive_enabled ? form.commute.drive_max_min : null,
        transit_enabled: form.commute.transit_enabled,
        transit_max_min: form.commute.transit_enabled ? form.commute.transit_max_min : null,
      },
    }
    await api.saveProfile(payload)
    await store.refreshProfile()
    originalAddress = form.home_address
    ElMessage.success('已保存')
    emit('saved')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-form ref="formRef" :model="form" :rules="rules" label-width="110px" label-position="right">
    <el-form-item label="目标岗位" prop="target_roles" required>
      <el-select v-model="form.target_roles" multiple filterable allow-create default-first-option placeholder="可多选，也可输入自定义岗位后回车" style="width: 100%">
        <el-option v-for="r in ROLE_PRESETS" :key="r" :label="r" :value="r" />
      </el-select>
    </el-form-item>
    <el-form-item label="所在城市" prop="cities" required>
      <el-select v-model="form.cities" multiple filterable allow-create default-first-option placeholder="可多选，职位将按这些城市抓取" style="width: 100%">
        <el-option v-for="c in CITY_PRESETS" :key="c" :label="c" :value="c" />
      </el-select>
    </el-form-item>
    <el-form-item label="居住地址">
      <el-input v-model="form.home_address" placeholder="用于计算通勤时间，选填" />
    </el-form-item>
    <el-form-item label="通勤期望">
      <div class="commute">
        <div>
          <el-checkbox v-model="form.commute.drive_enabled">驾车</el-checkbox>
          <template v-if="form.commute.drive_enabled">
            <el-input-number v-model="form.commute.drive_max_min" :min="1" :max="300" size="small" controls-position="right" />
            <span class="unit">分钟以内</span>
          </template>
        </div>
        <div>
          <el-checkbox v-model="form.commute.transit_enabled">公共交通</el-checkbox>
          <template v-if="form.commute.transit_enabled">
            <el-input-number v-model="form.commute.transit_max_min" :min="1" :max="300" size="small" controls-position="right" />
            <span class="unit">分钟以内</span>
          </template>
        </div>
      </div>
    </el-form-item>
    <el-form-item label="期望薪资">
      <el-input-number v-model="form.salary_min" :min="0" :step="1" placeholder="下限" controls-position="right" />
      <span class="unit">~</span>
      <el-input-number v-model="form.salary_max" :min="0" :step="1" placeholder="上限" controls-position="right" />
      <span class="unit">K / 月</span>
    </el-form-item>
    <el-form-item label="简历">
      <el-upload :show-file-list="false" accept=".pdf,.docx,.txt,.md" :http-request="uploadResume" :disabled="uploading">
        <el-button :loading="uploading">{{ store.hasResume ? '重新上传' : '上传简历' }}</el-button>
      </el-upload>
      <span v-if="store.hasResume" class="resume-ok">已上传：{{ store.resumeName }}</span>
      <span v-else class="hint">支持 PDF / DOCX / TXT；AI 分析需要简历</span>
    </el-form-item>
    <el-form-item>
      <el-button type="primary" :loading="saving" @click="submit">{{ props.submitLabel }}</el-button>
    </el-form-item>
  </el-form>
</template>

<style scoped>
.commute { display: flex; flex-direction: column; gap: 8px; }
.unit { margin: 0 8px; color: #6b7280; }
.hint { margin-left: 12px; color: #9ca3af; font-size: 12px; }
.resume-ok { margin-left: 12px; color: #16a34a; font-size: 13px; }
</style>
