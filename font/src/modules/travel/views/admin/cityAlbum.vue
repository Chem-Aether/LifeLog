<template>
  <div v-loading="loading" class="city-album-page">
    <header class="page-header">
      <div>
        <h1>城市图册</h1>
        <p>按城市回看旅行足迹中的照片与地点。</p>
      </div>
      <div class="album-summary">
        <span><strong>{{ cityCount }}</strong> 个城市</span>
        <span><strong>{{ placeCount }}</strong> 个地点</span>
        <span><strong>{{ photoCount }}</strong> 张照片</span>
      </div>
    </header>

    <div class="album-toolbar">
      <el-input v-model="searchText" clearable placeholder="搜索城市或地点" class="album-search">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="selectedYear" aria-label="按年份筛选" class="year-select">
        <el-option label="全部年份" value="all" />
        <el-option v-for="year in years" :key="year" :label="year" :value="year" />
      </el-select>
    </div>

    <div v-if="!loading && !cities.length" class="empty-state">
      <el-icon><Picture /></el-icon>
      <strong>没有带照片的城市</strong>
      <span>调整筛选条件，或先为旅行足迹添加照片。</span>
    </div>

    <div v-else-if="activeCity" class="album-layout">
      <aside class="city-navigation" aria-label="城市列表" @wheel="scrollCityNavigation">
        <div class="city-navigation-heading">城市分组 <span>{{ cities.length }}</span></div>
        <button
          v-for="city in cities"
          :key="city.key"
          class="city-option"
          :class="{ active: city.key === activeCity.key }"
          :aria-pressed="city.key === activeCity.key"
          @click="activeCityKey = city.key"
        >
          <span class="city-option-icon"><el-icon><Location /></el-icon></span>
          <span class="city-option-copy"><strong>{{ city.name }}</strong><small>{{ city.photos.length }} 张 · {{ city.places.size }} 个地点</small></span>
          <el-icon class="city-option-arrow"><ArrowRight /></el-icon>
        </button>
      </aside>

      <section class="gallery-content">
        <header class="gallery-heading">
          <div>
            <span class="eyebrow">TRAVEL ALBUM</span>
            <h2>{{ activeCity.name }}</h2>
            <p>{{ activeCity.provinceName || '旅行足迹' }}<span v-if="activeCity.latestDate"> · 最近到访 {{ activeCity.latestDate }}</span></p>
          </div>
          <div class="gallery-count"><strong>{{ activeCity.places.size }}</strong><span>个地点 · {{ activeCity.photos.length }} 张照片</span></div>
        </header>

        <div v-if="activeCity.places.size" class="photo-grid">
          <button
            v-for="place in activeCity.places.values()"
            :key="place.key"
            class="photo-tile place-tile"
            :class="{ 'is-loaded': loadedPhotoKeys.has(place.cover.key) }"
            :aria-label="`${place.name}，${place.photos.length} 张照片`"
            @click="openPlace(place)"
          >
            <el-image
              :src="place.cover.url"
              :alt="`${place.name}旅行照片`"
              fit="cover"
              loading="lazy"
              @load="markPhotoLoaded(place.cover.key)"
            >
              <template #error><div class="photo-error"><el-icon><Picture /></el-icon></div></template>
            </el-image>
            <div class="photo-caption">
              <strong>{{ place.name }}</strong>
              <span>{{ place.cover.visitDate || place.cover.regionName || '旅行记录' }}</span>
            </div>
            <span v-if="place.photos.length > 1" class="photo-count">{{ place.photos.length }} 张</span>
          </button>
        </div>
        <div v-else class="gallery-empty">
          <el-icon><Picture /></el-icon>
          <span>这个城市暂时还没有旅行照片</span>
        </div>
      </section>
    </div>

    <PlacePhotoViewer v-model="placeDialogVisible" :place="selectedPlace" />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { ArrowRight, Location, Picture, Search } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import PlacePhotoViewer from '@/modules/travel/components/PlacePhotoViewer.vue'
import { getFootprints } from '@/modules/travel/apis/travel.js'
import { enrichFootprintRegions } from '@/modules/travel/apis/sysResource.js'
import { mediaThumbnailUrl, mediaUrl } from '@/modules/travel/apis/media.js'
import { getFootprintRegion } from '@/modules/travel/utils/footprintRegion.js'

const records = ref([])
const loading = ref(false)
const loadedPhotoKeys = ref(new Set())
const searchText = ref('')
const selectedYear = ref('all')
const activeCityKey = ref('')
const selectedPlace = ref(null)
const placeDialogVisible = ref(false)

const years = computed(() => [...new Set(records.value.map(item => String(item.visitDate || '').slice(0, 4))
  .filter(year => /^\d{4}$/.test(year)))].sort((a, b) => b.localeCompare(a)))

const cities = computed(() => {
  const query = searchText.value.trim().toLocaleLowerCase()
  const groups = new Map()
  const matchingRecords = records.value.filter(item => {
    const region = getFootprintRegion(item)
    if (selectedYear.value !== 'all' && !String(item.visitDate || '').startsWith(selectedYear.value)) return false
    if (!query) return true
    return `${region.cityName} ${region.provinceName} ${item.placeName || ''} ${region.regionName}`.toLocaleLowerCase().includes(query)
  })

  for (const item of matchingRecords) {
    const media = (Array.isArray(item.mediaUrls) ? item.mediaUrls : [])
      .map(url => ({ url, originalUrl: mediaUrl(url) }))
      .filter(entry => entry.originalUrl)
    if (!media.length) continue

    const region = getFootprintRegion(item)
    const provinceName = String(region.provinceName || '').trim()
    const cityName = String(region.cityName || '').trim()
    const name = cityName || '未标注城市'
    const key = cityName ? `${provinceName}:${cityName}` : 'unknown-city'
    if (!groups.has(key)) {
      groups.set(key, { key, name, provinceName, unassigned: !cityName, places: new Map(), photos: [], latestDate: '' })
    }
    const city = groups.get(key)
    if (item.visitDate && item.visitDate > city.latestDate) city.latestDate = item.visitDate
    const placeName = String(item.placeName || '').trim() || '未命名地点'
    const normalizedName = placeName.toLocaleLowerCase()
    const placeKey = normalizedName === '未命名地点'
      ? `unnamed:${item.footprintId ?? `${item.longitude},${item.latitude}`}`
      : normalizedName
    if (!city.places.has(placeKey)) {
      city.places.set(placeKey, { key: `${key}:${placeKey}`, name: placeName, photos: [], latestDate: '' })
    }
    const place = city.places.get(placeKey)
    if (item.visitDate && item.visitDate > place.latestDate) place.latestDate = item.visitDate
    for (const entry of media) {
      const photo = {
        key: `${item.footprintId}-${entry.url}`,
        url: mediaThumbnailUrl(entry.url),
        originalUrl: entry.originalUrl,
        placeName,
        regionName: region.regionName,
        visitDate: item.visitDate || '',
      }
      city.photos.push(photo)
      place.photos.push(photo)
    }
  }

  return [...groups.values()]
    .map(city => {
      city.photos.sort((a, b) => b.visitDate.localeCompare(a.visitDate))
      city.photos.forEach((photo, index) => { photo.index = index })
      for (const place of city.places.values()) {
        place.photos.sort((a, b) => b.visitDate.localeCompare(a.visitDate))
        place.photos.forEach((photo, index) => { photo.index = index })
        place.cover = place.photos[0]
      }
      return city
    })
    .filter(city => city.photos.length > 0)
    .sort((a, b) => b.latestDate.localeCompare(a.latestDate) || a.name.localeCompare(b.name, 'zh-CN'))
})

const activeCity = computed(() => cities.value.find(city => city.key === activeCityKey.value) || cities.value[0] || null)
const cityCount = computed(() => cities.value.filter(city => !city.unassigned).length)
const placeCount = computed(() => cities.value.reduce((sum, city) => sum + [...city.places.values()].filter(place => place.photos.length).length, 0))
const photoCount = computed(() => cities.value.reduce((sum, city) => sum + city.photos.length, 0))

function openPlace(place) {
  selectedPlace.value = place
  placeDialogVisible.value = true
}

function markPhotoLoaded(key) {
  if (loadedPhotoKeys.value.has(key)) return
  loadedPhotoKeys.value = new Set(loadedPhotoKeys.value).add(key)
}

function scrollCityNavigation(event) {
  const element = event.currentTarget
  if (Math.abs(event.deltaY) <= Math.abs(event.deltaX)) return
  const maxScroll = element.scrollWidth - element.clientWidth
  const nextScroll = Math.max(0, Math.min(maxScroll, element.scrollLeft + event.deltaY))
  if (nextScroll !== element.scrollLeft) {
    event.preventDefault()
    element.scrollLeft = nextScroll
  }
}

watch(activeCity, city => { if (city) activeCityKey.value = city.key }, { immediate: true })

onMounted(async () => {
  loading.value = true
  try {
    const response = await getFootprints()
    records.value = await enrichFootprintRegions(response.data?.records || [])
  } catch (error) {
    ElMessage.error(error?.response?.data?.message || '旅行足迹加载失败')
  } finally {
    loading.value = false
  }
})
</script>

<style scoped>
.city-album-page { --ink:#293b49; --muted:#7c8b95; --line:#e3e9ec; --accent:#258b88; --accent-soft:#e9f4f2; min-height:calc(100vh - 52px); color:var(--ink); }
.page-header { display:flex; align-items:flex-end; justify-content:space-between; gap:18px; margin-bottom:18px; }
.page-header h1 { margin:0 0 6px; padding:0; border:0; color:var(--ink); font-size:24px; font-weight:720; line-height:1.25; }
.page-header h1::before { display:none; }
.page-header p { margin:0; color:var(--muted); font-size:13px; }
.album-summary { display:flex; flex-wrap:wrap; gap:17px; color:#74838a; font-size:12px; }
.album-summary strong { margin-right:4px; color:#315b5a; font-size:17px; font-weight:700; }
.album-toolbar { display:flex; align-items:center; gap:9px; margin-bottom:17px; padding:11px 12px; border:1px solid var(--line); border-radius:7px; background:#fff; }
.album-search { width:min(300px, 100%); }.year-select { width:140px; }
.album-layout { display:grid; grid-template-columns:250px minmax(0,1fr); gap:22px; align-items:start; }
.city-navigation { position:sticky; top:20px; max-height:calc(100vh - 40px); overflow:auto; padding:12px 9px; border:1px solid var(--line); border-radius:7px; background:#fff; scrollbar-width:thin; scrollbar-color:rgba(37,139,136,.38) transparent; }
.city-navigation::-webkit-scrollbar { width:6px; height:6px; }
.city-navigation::-webkit-scrollbar-track { background:transparent; }
.city-navigation::-webkit-scrollbar-thumb { border:1px solid #fff; border-radius:6px; background:rgba(37,139,136,.38); }
.city-navigation::-webkit-scrollbar-thumb:hover { background:rgba(37,139,136,.68); }
.city-navigation-heading { display:flex; align-items:center; justify-content:space-between; margin:2px 7px 9px; color:#86959b; font-size:11px; font-weight:650; }
.city-navigation-heading span { color:#9aabad; font-weight:500; }
.city-option { display:flex; width:100%; min-height:55px; align-items:center; gap:10px; padding:7px 8px; border:0; border-radius:5px; background:transparent; color:var(--ink); text-align:left; cursor:pointer; }
.city-option:hover { background:#f5f8f8; }.city-option.active { background:var(--accent-soft); color:#176e6c; }
.city-option-icon { display:grid; width:30px; height:30px; flex:0 0 auto; place-items:center; border:1px solid #dce9e8; border-radius:5px; background:#fff; color:var(--accent); }
.city-option-copy { display:block; min-width:0; flex:1; }.city-option-copy strong,.city-option-copy small { display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }.city-option-copy strong { font-size:12px; font-weight:650; }.city-option-copy small { margin-top:4px; color:#91a0a4; font-size:10px; }.city-option-arrow { color:#9aa9ad; font-size:13px; }
.gallery-content { min-width:0; }
.gallery-heading { display:flex; align-items:flex-end; justify-content:space-between; gap:14px; margin-bottom:14px; padding-bottom:12px; border-bottom:1px solid var(--line); }
.eyebrow { color:var(--accent); font-size:9px; font-weight:700; letter-spacing:1px; }.gallery-heading h2 { margin:4px 0 3px; color:#293b49; font-size:22px; font-weight:700; }.gallery-heading p { margin:0; color:#87969b; font-size:11px; }
.gallery-count { display:flex; flex-direction:column; align-items:flex-end; color:#8a999e; font-size:10px; }.gallery-count strong { color:#315b5a; font-size:18px; }
.photo-grid { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:9px; }
.photo-tile { position:relative; min-width:0; overflow:hidden; aspect-ratio:1; border:1px solid #e2e9e9; border-radius:5px; background:#e8efee; }
.place-tile { display:block; width:100%; padding:0; color:inherit; font:inherit; text-align:left; cursor:pointer; }
.photo-tile :deep(.el-image) { display:block; width:100%; height:100%; cursor:zoom-in; }.photo-tile :deep(.el-image__inner) { opacity:0; transition:opacity .32s ease,transform .24s ease; }.photo-tile.is-loaded :deep(.el-image__inner) { opacity:1; }.photo-tile:hover :deep(.el-image__inner) { transform:scale(1.035); }
.photo-caption { position:absolute; inset:auto 0 0; display:flex; flex-direction:column; gap:3px; padding:25px 9px 8px; background:linear-gradient(transparent,rgba(9,23,25,.76)); color:#fff; pointer-events:none; }.photo-caption strong,.photo-caption span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }.photo-caption strong { font-size:11px; font-weight:650; }.photo-caption span { color:rgba(255,255,255,.78); font-size:9px; }
.photo-count { position:absolute; top:7px; right:7px; padding:4px 7px; border:1px solid rgba(255,255,255,.5); border-radius:4px; background:rgba(16,34,39,.72); color:#fff; font-size:10px; }
.photo-error,.gallery-empty,.empty-state { display:flex; align-items:center; justify-content:center; flex-direction:column; color:#829397; }.photo-error { width:100%; height:100%; color:#91a6a6; }.gallery-empty { min-height:250px; gap:9px; border:1px dashed #cedbdb; border-radius:6px; background:#fbfcfc; font-size:12px; }.gallery-empty .el-icon,.empty-state .el-icon { color:#68a6a2; font-size:26px; }
.empty-state { min-height:330px; gap:9px; border:1px solid var(--line); border-radius:7px; background:#fff; text-align:center; }.empty-state strong { color:#40565b; font-size:14px; }.empty-state span { color:#87969b; font-size:11px; }
@media(max-width:1050px) { .photo-grid { grid-template-columns:repeat(3,minmax(0,1fr)); } }
@media(max-width:760px) {
  .city-album-page { min-height:calc(100vh - 90px); }
  .page-header { align-items:flex-start; flex-direction:column; gap:10px; }.album-summary { gap:13px; }
  .album-toolbar { align-items:stretch; }.album-search { min-width:0; flex:1; }.year-select { flex:0 0 124px; }
  .album-layout { grid-template-columns:minmax(0,1fr); gap:14px; }
  .city-navigation { position:static; display:flex; max-height:none; gap:5px; overflow-x:auto; padding:8px; overscroll-behavior-x:contain; scrollbar-width:thin; }.city-navigation::-webkit-scrollbar { height:4px; }.city-navigation-heading { display:none; }
  .city-option { width:auto; min-width:145px; flex:0 0 auto; }.city-option-arrow { display:none; }
  .gallery-heading { margin-bottom:10px; }.photo-grid { grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; }
}
@media(max-width:430px) { .photo-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }.album-summary { width:100%; justify-content:space-between; }.album-toolbar { flex-wrap:wrap; }.album-search { flex-basis:100%; }.year-select { width:100%; flex-basis:100%; } }
@media(prefers-reduced-motion:reduce) { .photo-tile :deep(.el-image__inner) { transition:none; } }
</style>
