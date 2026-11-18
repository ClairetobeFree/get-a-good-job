import { ElMessage } from 'element-plus'

// 后端地址：Electron preload 注入（window.appEnv.apiBase），开发期回落到 8765
const BASE = (window.appEnv && window.appEnv.apiBase) || 'http://127.0.0.1:8765'

async function request(path, { method = 'GET', body, form, silent } = {}) {
  const init = { method, headers: {} }
  if (form) init.body = form
  else if (body !== undefined) {
    init.headers['Content-Type'] = 'application/json'
    init.body = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(BASE + path, init)
  } catch {
    if (!silent) ElMessage.error('无法连接本地服务，请重启应用')
    throw new Error('network')
  }
  if (!res.ok) {
    let msg = `请求失败 (${res.status})`
    try {
      const d = await res.json()
      msg = typeof d.detail === 'string' ? d.detail : (d.detail || []).map((e) => e.msg).join('；') || msg
    } catch {}
    if (!silent) ElMessage.error(msg)
    throw new Error(msg)
  }
  return res.json()
}

export const api = {
  getProfile: () => request('/api/profile'),
  saveProfile: (p) => request('/api/profile', { method: 'PUT', body: p }),
  uploadResume: (file) => {
    const f = new FormData()
    f.append('file', file)
    return request('/api/profile/resume', { method: 'POST', form: f })
  },
  getJobs: (refresh = false, keyword = '', city = '') => {
    const q = new URLSearchParams({ refresh: refresh ? '1' : '0' })
    if (keyword) q.set('keyword', keyword)
    if (city) q.set('city', city)
    return request(`/api/jobs?${q}`)
  },
  favoriteJob: (job) => request(`/api/jobs/${encodeURIComponent(job.job_id)}/favorite`, { method: 'POST', body: job }),
  unfavoriteJob: (jobId) => request(`/api/jobs/${encodeURIComponent(jobId)}/favorite`, { method: 'DELETE' }),
  getJobCities: () => request('/api/jobs/cities', { silent: true }),
  getLinks: (keyword, city) =>
    request(`/api/jobs/links?keyword=${encodeURIComponent(keyword || '')}&city=${encodeURIComponent(city || '')}`),
  analyze: (jobId, force = false) => request(`/api/analysis/${jobId}?force=${force}`, { method: 'POST' }),
  analyzeBatch: (ids, force = false) => request('/api/analysis/batch', { method: 'POST', body: { job_ids: ids, force } }),
  cachedAnalyses: () => request('/api/analysis/cached', { silent: true }),
  listModels: () => request('/api/models'),
  createModel: (m) => request('/api/models', { method: 'POST', body: m }),
  updateModel: (id, m) => request(`/api/models/${id}`, { method: 'PUT', body: m }),
  deleteModel: (id) => request(`/api/models/${id}`, { method: 'DELETE' }),
  activateModel: (id) => request(`/api/models/${id}/activate`, { method: 'POST' }),
  testModel: (id) => request(`/api/models/${id}/test`, { method: 'POST' }),
  getSettings: () => request('/api/settings'),
  saveSettings: (s) => request('/api/settings', { method: 'PUT', body: s }),
  location: () => request('/api/location', { silent: true }),
  geocode: (address, city) => request(`/api/geocode?address=${encodeURIComponent(address)}&city=${encodeURIComponent(city || '')}`),
  weather: (lat, lon) => request(`/api/weather?lat=${lat}&lon=${lon}`),
  places: (lat, lon, { type, keyword } = {}) => {
    const q = new URLSearchParams({ lat, lon })
    if (type) q.set('type', type)
    if (keyword) q.set('keyword', keyword)
    return request(`/api/places?${q}`)
  },
}
