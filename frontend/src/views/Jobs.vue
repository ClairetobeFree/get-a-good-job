<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useAppStore } from '../stores/app'
import JobAnalysisResult from '../components/JobAnalysisResult.vue'

const store = useAppStore()
const jobs = ref([])
const mock = ref(false)
const loading = ref(false)
const analyses = reactive({}) // job_id -> result | {error}
const running = reactive({}) // job_id -> bool
const favoriteRunning = reactive({}) // job_id -> bool
const selected = ref([])
const batchRunning = ref(false)
const links = ref({ keyword: '', city: '', links: [] })
const keyword = ref('')
const city = ref('')
const cityOptions = ref([])
const analysisDialogVisible = ref(false)
const activeJob = ref(null)

const verdictType = { 强烈推荐: 'success', 推荐: 'success', 谨慎: 'warning', 不推荐: 'danger' }
function showAnalysis(job) {
  activeJob.value = job
  analysisDialogVisible.value = true
}
const targets = computed(() => (selected.value.length ? selected.value : jobs.value))

function labelText(label) {
  return typeof label === 'string' ? label : (label?.labelTranslateName || label?.name || label?.label || '')
}

function dateOnly(value) {
  return value ? String(value).split(/[T ]/)[0] : '—'
}

async function toggleFavorite(job) {
  favoriteRunning[job.job_id] = true
  try {
    if (job.star) {
      await api.unfavoriteJob(job.job_id)
      job.star = false
      ElMessage.success('已取消收藏')
    } else {
      await api.favoriteJob(job)
      job.star = true
      ElMessage.success('已收藏，职位已保存到本地')
    }
  } finally {
    favoriteRunning[job.job_id] = false
  }
}

async function load(refresh = false) {
  loading.value = true
  try {
    const r = await api.getJobs(refresh, keyword.value.trim(), city.value)
    jobs.value = r.jobs
    if (refresh) mock.value = r.mock
    if (refresh && r.mock) ElMessage.info('当前为示例数据：正在使用本地职位示例')
  } finally {
    loading.value = false
  }
}

async function analyzeOne(job, force = false) {
  running[job.job_id] = true
  try {
    analyses[job.job_id] = await api.analyze(job.job_id, force)
  } catch (e) {
    analyses[job.job_id] = { error: e.message }
  } finally {
    running[job.job_id] = false
  }
}

async function analyzeAll() {
  if (!targets.value.length) return ElMessage.warning('没有可分析的职位')
  batchRunning.value = true
  targets.value.forEach((j) => (running[j.job_id] = true))
  try {
    const res = await api.analyzeBatch(targets.value.map((j) => j.job_id))
    Object.assign(analyses, res)
  } finally {
    targets.value.forEach((j) => (running[j.job_id] = false))
    batchRunning.value = false
  }
}

async function loadLinks() {
  links.value = await api.getLinks(keyword.value.trim(), city.value)
}

async function searchJobs() {
  await Promise.allSettled([load(true), loadLinks()])
}

async function loadCityOptions() {
  try {
    const result = await api.getJobCities()
    cityOptions.value = result.cities || []
  } catch {
    // Keep the Jobs page and its platform links usable with a backend that has not
    // yet loaded the city-list route.
    cityOptions.value = store.profile.cities || []
  }
}

const sortedJobs = computed(() =>
  [...jobs.value].sort((a, b) => (analyses[b.job_id]?.match_score ?? -1) - (analyses[a.job_id]?.match_score ?? -1)),
)

onMounted(async () => {
  keyword.value = store.profile.target_roles?.[0] || ''
  city.value = store.profile.cities?.[0] || ''
  await loadLinks()
  await loadCityOptions()
  await load(false)
  if (!jobs.value.length) await load(true)
  Object.assign(analyses, await api.cachedAnalyses().catch(() => ({})))
})
</script>

<template>
  <section class="jobs-panel">
    <div class="jobs-toolbar">
      <div class="filters">
        <label class="filter-field">
          <span>职位名称：</span>
          <el-input v-model="keyword" placeholder="输入职位名称" @keyup.enter="searchJobs" />
        </label>
        <label class="filter-field">
          <span>所在城市：</span>
          <el-select v-model="city" filterable placeholder="搜索或选择城市">
            <el-option v-for="cityName in cityOptions" :key="cityName" :label="cityName" :value="cityName" />
          </el-select>
        </label>
        <el-button class="search-button" :loading="loading" @click="searchJobs">查询</el-button>
      </div>
      <div class="toolbar-right">
        <div class="other-platforms">
          <span>其他平台：</span>
          <el-link v-for="link in links.links" :key="link.name" :href="link.url" target="_blank" type="primary">{{ link.name }}</el-link>
        </div>
        <el-button class="analyze-all" :loading="batchRunning" :disabled="!jobs.length" @click="analyzeAll">
          职位分析{{ selected.length ? `（${selected.length}）` : '' }}
        </el-button>
      </div>
    </div>

    <el-alert v-if="mock" type="warning" show-icon :closable="false" style="margin-bottom: 12px"
      title="当前显示的是示例数据，51job 抓取服务尚未接入" />

    <div class="source-label">数据来源：51job</div>

    <div class="table-wrap">
    <el-table class="jobs-table" height="100%" v-loading="loading" :data="sortedJobs" row-key="job_id" @selection-change="(v) => (selected = v)" empty-text="暂无职位，点击「查询」">
      <el-table-column type="selection" width="48" />

      <el-table-column label="职位" min-width="280">
        <template #default="{ row }">
          <el-link class="job-title" :href="row.job_url" target="_blank">{{ row.title }}</el-link>
          <div class="company-name">{{ row.company }}</div>
        </template>
      </el-table-column>
      <el-table-column label="地区" min-width="130">
        <template #default="{ row }">{{ row.address || '—' }}</template>
      </el-table-column>
      <el-table-column label="薪资水平" min-width="140">
        <template #default="{ row }">
          <span class="salary">{{ row.salary || '面议' }}</span>
          <el-tag v-if="row.salary_ok === false" size="small" type="info">不在期望内</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="发布日期" min-width="150">
        <template #default="{ row }">{{ dateOnly(row.publish_date || row.published_at) }}</template>
      </el-table-column>
      <el-table-column label="活跃标签" min-width="150">
        <template #default="{ row }">
          <el-tag v-for="tag in (row.active_label || []).slice(0, 2)" :key="labelText(tag)" size="small" class="job-meta-tag">
            {{ labelText(tag) }}
          </el-tag>
          <span v-if="!row.active_label?.length" class="meta">—</span>
        </template>
      </el-table-column>
      <el-table-column prop="work_year_require" label="年限要求" min-width="120">
        <template #default="{ row }">{{ row.work_year_require || row.experience || '—' }}</template>
      </el-table-column>
      <el-table-column prop="term" label="类型" min-width="100">
        <template #default="{ row }">{{ row.term || '—' }}</template>
      </el-table-column>
      <el-table-column prop="degree" label="学历要求" min-width="110">
        <template #default="{ row }">{{ row.degree || '—' }}</template>
      </el-table-column>
      <el-table-column label="AI 匹配分析" min-width="160">
        <template #default="{ row }">
          <el-tag v-if="analyses[row.job_id]?.verdict" class="analysis-tag" :type="verdictType[analyses[row.job_id].verdict] || 'info'" @click="showAnalysis(row)">
            {{ analyses[row.job_id].match_score }} · {{ analyses[row.job_id].verdict }}
          </el-tag>
          <span v-else-if="analyses[row.job_id]?.error" class="err">分析失败</span>
          <span v-else class="meta">未分析</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="180" align="center" fixed="right">
        <template #default="{ row }">
          <el-button link :type="row.star ? 'warning' : 'default'" :loading="favoriteRunning[row.job_id]" @click="toggleFavorite(row)">
            {{ row.star ? '已收藏' : '收藏' }}
          </el-button>
          <el-button link type="primary" :loading="running[row.job_id]" @click="analyzeOne(row, !!analyses[row.job_id]?.verdict)">
            {{ analyses[row.job_id]?.verdict ? '重新分析' : '分析' }}
          </el-button>
        </template>
      </el-table-column>
    </el-table>
    </div>

    <el-dialog v-model="analysisDialogVisible" :title="activeJob ? `${activeJob.company} · ${activeJob.title} · AI 匹配分析` : 'AI 匹配分析'" width="min(680px, 90vw)" destroy-on-close>
      <JobAnalysisResult v-if="activeJob && analyses[activeJob.job_id]?.verdict" :analysis="analyses[activeJob.job_id]" />
    </el-dialog>
  </section>
</template>

<style scoped>
.jobs-panel { display: flex; width: 100%; height: 100%; min-height: 0; flex-direction: column; padding: 24px; overflow: hidden; border-radius: var(--radius-jobs-panel); background: var(--color-page-panel); box-shadow: var(--shadow-jobs-panel); }
.jobs-toolbar { display: flex; min-height: 40px; align-items: center; justify-content: space-between; gap: 20px; margin-bottom: 16px; }
.filters, .filter-field, .toolbar-right, .other-platforms { display: flex; align-items: center; }
.filters { gap: 46px; }
.filter-field { gap: 8px; white-space: nowrap; color: var(--color-text-primary); font-size: var(--font-size-body-large); font-weight: var(--font-weight-medium); }
.filter-field :deep(.el-select) { width: 143px; }
.filter-field :deep(.el-input) { width: 143px; }
.filter-field :deep(.el-select__wrapper), .filter-field :deep(.el-input__wrapper) { min-height: 36px; border-radius: var(--radius-field); box-shadow: var(--shadow-select); }
.search-button { width: 86px; height: 36px; color: var(--color-surface-white); border: 0; border-radius: var(--radius-field); background: var(--gradient-query-action); box-shadow: var(--shadow-action); }
.toolbar-right { gap: 24px; }
.other-platforms { gap: 16px; white-space: nowrap; color: var(--color-text-description); font-size: var(--font-size-body-small); }
.other-platforms :deep(.el-link) { color: var(--color-secondary-default); font-size: var(--font-size-body-large); font-weight: var(--font-weight-medium); text-decoration: underline; text-underline-offset: 2px; }
.analyze-all { width: 86px; height: 36px; padding: 0 4px; color: var(--color-surface-white); border: 0; border-radius: var(--radius-field); background: var(--gradient-job-analysis); box-shadow: var(--shadow-action); }
.source-label { margin: 4px 0 8px; color: var(--color-text-description); font-size: var(--font-size-caption); }
.table-wrap { min-height: 0; flex: 1 1 0; overflow: hidden; }
.jobs-table { width: 100%; height: 100%; background: var(--color-surface-white); }
.jobs-table :deep(.el-table__header th) { height: 40px; color: var(--color-text-description); font-size: var(--font-size-body-large); font-weight: var(--font-weight-semibold); background: var(--color-surface-white); }
.jobs-table :deep(.el-table__row td) { height: 72px; }
.jobs-table :deep(.el-table__body .cell) { font-family: var(--font-family-default); color: var(--color-text-secondary); font-size: var(--font-size-body-small); font-weight: var(--font-weight-regular); }
.job-title { color: var(--color-primary-default); font-size: var(--font-size-body-large); font-weight: var(--font-weight-semibold); text-decoration: underline; text-underline-offset: 2px; }
.company-name { margin-top: 5px; color: var(--color-text-description); font-size: var(--font-size-body-small); }
.meta { color: var(--color-text-description); font-size: var(--font-size-caption); }
.err { color: var(--color-red-default); font-size: var(--font-size-body-small); }
.detail { padding: 8px 24px 16px 48px; display: flex; flex-direction: column; gap: 12px; }
.analysis-tag { cursor: pointer; }
.job-meta-tag { margin: 2px 4px 2px 0; }
.jd p { margin: 4px 0 0; white-space: pre-wrap; line-height: 1.6; }
@media (max-width: 1200px) {
  .jobs-toolbar { align-items: flex-start; flex-direction: column; }
  .filters { flex-wrap: wrap; gap: 12px; }
  .toolbar-right { width: 100%; justify-content: space-between; }
  .other-platforms { flex-wrap: wrap; }
}
</style>
