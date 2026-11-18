<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import AMapLoader from '@amap/amap-jsapi-loader'
import { ElMessage } from 'element-plus'
import { api } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const CATS = [
  { type: '', label: '全部' },
  { type: 'library', label: '图书馆' },
  { type: 'park', label: '公园' },
  { type: 'parking', label: '停车场' },
  { type: 'mall', label: '商场' },
  { type: 'cafe', label: '咖啡馆' },
]

const loc = ref(null) // {lng, lat, label}
const locError = ref('')
const weather = ref(null)
const weatherError = ref('')
const places = ref([])
const placesLoading = ref(false)
const cat = ref('')
const keyword = ref('')
const mapReady = ref(false)
const mapError = ref('')
const mapEl = ref()
let AMap, map, markers = []
let placesPending = false

async function locate() {
  locError.value = ''
  try {
    const r = await api.location()
    loc.value = { lng: r.lng, lat: r.lat, label: `${r.city || ''}（IP 定位，约为城市级精度）` }
  } catch {
    const h = store.profile.home_location
    if (h) loc.value = { lng: h.lng, lat: h.lat, label: store.profile.home_address || '居住地址' }
    else locError.value = '无法自动定位：请在「设置」配置高德 Web Key，或在档案里填写居住地址'
  }
}

function useHome() {
  const h = store.profile.home_location
  if (!h) return ElMessage.warning('档案中的居住地址尚未解析成功')
  loc.value = { lng: h.lng, lat: h.lat, label: store.profile.home_address }
  refreshAll()
}

async function loadWeather() {
  weatherError.value = ''
  weather.value = null
  if (!loc.value) return
  try {
    weather.value = await api.weather(loc.value.lat, loc.value.lon ?? loc.value.lng)
  } catch (e) {
    weatherError.value = e.message
  }
}

async function loadPlaces() {
  if (!loc.value) return
  // 请求进行中只记住最后一次操作，避免快速点分类时并发打出多组 Web API 请求。
  if (placesLoading.value) {
    placesPending = true
    return
  }
  placesLoading.value = true
  try {
    const r = await api.places(loc.value.lat, loc.value.lng, { type: cat.value, keyword: keyword.value.trim() })
    places.value = r.places
    drawMarkers()
  } finally {
    placesLoading.value = false
    if (placesPending) {
      placesPending = false
      void loadPlaces()
    }
  }
}

async function initMap() {
  const s = await api.getSettings()
  if (!s.amap_js_key) {
    mapError.value = '未配置高德 JS API Key，请到「设置」填写后刷新'
    return
  }
  window._AMapSecurityConfig = { securityJsCode: s.amap_js_secret }
  try {
    AMap = await AMapLoader.load({ key: s.amap_js_key, version: '2.0' })
  } catch {
    mapError.value = '高德地图加载失败，请检查 Key / 安全密钥 / 网络'
    return
  }
  await nextTick()
  map = new AMap.Map(mapEl.value, { zoom: 14, center: loc.value ? [loc.value.lng, loc.value.lat] : undefined })
  mapReady.value = true
  drawMarkers()
}

function drawMarkers() {
  if (!map) return
  map.remove(markers)
  markers = []
  if (loc.value) {
    markers.push(new AMap.Marker({ position: [loc.value.lng, loc.value.lat], title: '当前位置', label: { content: '我', direction: 'top' } }))
    map.setCenter([loc.value.lng, loc.value.lat])
  }
  places.value.forEach((p) => {
    const m = new AMap.Marker({ position: [p.lng, p.lat], title: p.name })
    const info = new AMap.InfoWindow({ content: `<b>${p.name}</b><br/>${p.address || ''}`, offset: new AMap.Pixel(0, -30) })
    m.on('click', () => info.open(map, m.getPosition()))
    p._marker = m
    p._info = info
    markers.push(m)
  })
  map.add(markers)
}

function focusPlace(p) {
  if (!map || !p._marker) return
  map.setZoomAndCenter(16, [p.lng, p.lat])
  p._info.open(map, p._marker.getPosition())
}

function pick(t) {
  cat.value = t
  keyword.value = ''
  loadPlaces()
}

async function refreshAll() {
  await Promise.all([loadWeather(), loadPlaces()])
}

onMounted(async () => {
  await locate()
  await initMap()
  await refreshAll()
})
onBeforeUnmount(() => map && map.destroy())

const icon = (d) => `https://cdn.qweather.com/img/plugin/190516/icon/c/${d.iconDay}.png`
</script>

<template>
  <div class="grid">
    <el-card shadow="never" class="weather">
      <template #header>
        <div class="head">
          <span>天气 · {{ loc?.label || '定位中…' }}</span>
          <div>
            <el-button size="small" @click="useHome">使用居住地址</el-button>
            <el-button size="small" @click="locate().then(refreshAll)">重新定位</el-button>
          </div>
        </div>
      </template>
      <el-alert v-if="locError" type="warning" :title="locError" :closable="false" />
      <el-alert v-else-if="weatherError" type="warning" :title="weatherError" :closable="false" />
      <template v-else-if="weather">
        <div class="now">
          <div class="temp">{{ weather.now.temp }}°C</div>
          <div>
            <div>{{ weather.now.text }}</div>
            <div class="meta">体感 {{ weather.now.feelsLike }}°C · 湿度 {{ weather.now.humidity }}% · {{ weather.now.windDir }}{{ weather.now.windScale }}级</div>
          </div>
        </div>
        <div class="days">
          <div v-for="(d, i) in weather.daily" :key="d.fxDate" class="day" :class="{ today: i === 0 }">
            <div class="meta">{{ i === 0 ? '今天' : d.fxDate.slice(5) }}</div>
            <img :src="icon(d)" width="32" height="32" :alt="d.textDay" />
            <div>{{ d.textDay }}</div>
            <div class="range">{{ d.tempMin }}° / {{ d.tempMax }}°</div>
          </div>
        </div>
      </template>
      <el-skeleton v-else :rows="3" animated />
    </el-card>

    <el-card shadow="never" class="mapcard">
      <template #header>
        <div class="head">
          <span>附近场所</span>
          <el-input v-model="keyword" placeholder="搜索地点，如：自习室 / 地铁站" clearable style="width: 280px" @keyup.enter="loadPlaces" @clear="loadPlaces">
            <template #append><el-button @click="loadPlaces">搜索</el-button></template>
          </el-input>
        </div>
      </template>
      <div class="cats">
        <el-check-tag v-for="c in CATS" :key="c.type" :checked="cat === c.type && !keyword" @change="pick(c.type)">{{ c.label }}</el-check-tag>
      </div>
      <div class="mapbox">
        <div class="map">
          <el-alert v-if="mapError" type="warning" :title="mapError" :closable="false" />
          <div ref="mapEl" class="amap" :style="{ visibility: mapReady ? 'visible' : 'hidden' }" />
        </div>
        <el-scrollbar v-loading="placesLoading" height="460px" class="list">
          <div v-if="!places.length" class="meta pad">暂无结果（需配置高德 Web 服务 Key）</div>
          <div v-for="p in places" :key="p.id + p.name" class="place" @click="focusPlace(p)">
            <div><b>{{ p.name }}</b> <el-tag size="small" type="info">{{ p.category }}</el-tag></div>
            <div class="meta">{{ p.address || '—' }} · {{ p.distance }} 米</div>
          </div>
        </el-scrollbar>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.grid { display: flex; flex-direction: column; gap: 16px; }
.head { display: flex; justify-content: space-between; align-items: center; }
.meta { color: #6b7280; font-size: 12px; }
.now { display: flex; align-items: center; gap: 16px; margin-bottom: 16px; }
.temp { font-size: 40px; font-weight: 600; }
.days { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; text-align: center; }
.day { padding: 8px 4px; border-radius: 8px; background: #f9fafb; display: flex; flex-direction: column; align-items: center; gap: 2px; }
.day.today { background: #eef4ff; }
.range { font-size: 12px; color: #374151; }
.cats { display: flex; gap: 8px; margin-bottom: 12px; }
.mapbox { display: grid; grid-template-columns: 1fr 300px; gap: 12px; }
.map { position: relative; min-height: 460px; }
.amap { width: 100%; height: 460px; border-radius: 8px; }
.list { border: 1px solid #e5e7eb; border-radius: 8px; }
.place { padding: 10px 12px; border-bottom: 1px solid #f3f4f6; cursor: pointer; }
.place:hover { background: #f9fafb; }
.pad { padding: 12px; }
</style>
