<template>
  <div class="monitor-shell">
    <header class="monitor-topbar">
      <RouterLink class="brand-mark" to="/home" aria-label="LifeLog 首页">L</RouterLink>
      <div class="breadcrumb"><RouterLink to="/account">账户管理</RouterLink><el-icon><ArrowRight /></el-icon><strong>系统监控</strong></div>
      <div class="top-actions">
        <span class="updated-at">{{ checkedAt ? `更新于 ${checkedAt.toLocaleTimeString()}` : '正在连接服务' }}</span>
        <el-button circle aria-label="立即刷新" title="立即刷新" :loading="loading" @click="refresh"><el-icon><Refresh /></el-icon></el-button>
      </div>
    </header>

    <main class="monitor-main">
      <header class="page-heading">
        <div><span class="eyebrow">LIFELOG SYSTEM</span><h1>系统监控</h1><p>服务进程资源、请求速率与家庭数据占用</p></div>
        <el-tag effect="plain" type="success"><span class="live-dot" />5 秒自动更新</el-tag>
      </header>

      <section class="summary-line" aria-label="当前概况">
        <span><strong>{{ runningCount }}</strong> / {{ services.length }} 个服务运行</span>
        <span><strong>{{ totalRps.toFixed(1) }}</strong> 请求 / 秒</span>
        <span><strong>{{ formatBytes(totalStorage) }}</strong> 用户数据占用</span>
      </section>

      <section class="service-grid" v-loading="loading && !services.length">
        <article v-for="service in services" :key="service.id" class="service-card">
          <header class="service-heading">
            <div class="service-identity">
              <span class="service-icon" :class="`tone-${service.id}`"><el-icon><component :is="serviceIcons[service.id] || Monitor" /></el-icon></span>
              <div><h2>{{ service.name }}</h2><span class="service-kind">{{ serviceLabels[service.id] || '业务服务' }}</span></div>
            </div>
            <el-tag :type="statusType(service.status)" effect="plain" size="small">{{ statusLabel(service.status) }}</el-tag>
          </header>

          <div class="metric-row">
            <div><span>CPU</span><strong>{{ metric(service.cpuPercent, '%') }}</strong></div>
            <div><span>{{ service.memoryKind === 'JVM_HEAP' ? 'JVM 堆内存' : '进程内存' }}</span><strong>{{ formatBytes(service.memoryBytes) }}</strong></div>
            <div><span>请求速率</span><strong>{{ metric(service.requestsPerSecond, ' /秒') }}</strong></div>
            <div><span>响应时间</span><strong>{{ service.id === 'auth' ? '本机' : metric(service.responseTimeMs, ' ms') }}</strong></div>
          </div>

          <div v-if="service.status === 'UP'" class="chart-wrap">
            <MonitorSparkline :points="history[service.id] || []" />
          </div>
          <div v-else class="chart-empty">{{ service.status === 'DISABLED' ? '此服务已在配置中关闭' : '等待服务启动后显示资源曲线' }}</div>
        </article>
        <el-empty v-if="!loading && !services.length" description="暂时无法读取服务状态" :image-size="60" />
      </section>

      <section class="storage-section">
        <header class="section-heading"><div><h2>用户数据存储</h2><p>PostgreSQL 数据库与 SeaweedFS 媒体对象</p></div></header>
        <div class="storage-rows">
          <section v-for="group in storageGroups" :key="group.key" class="storage-row">
            <h3>{{ group.title }}</h3>
            <div class="storage-grid">
              <article v-for="item in group.items" :key="item.key" class="storage-card" :class="{ 'storage-total': item.total, 'storage-total-database': item.total && item.kind === 'database', 'storage-total-media': item.total && item.kind === 'media' }">
                <div class="storage-icon" :class="item.kind"><el-icon><component :is="item.icon" /></el-icon></div>
                <div class="storage-copy"><span>{{ item.name }}</span><strong>{{ formatBytes(item.sizeBytes) }}</strong><small>{{ item.statusLabel }}</small><small v-if="item.sizeBytes != null && !item.total" class="storage-share">占本行 {{ rowPercent(item.sizeBytes, group.totalBytes).toFixed(1) }}%</small></div>
                <div v-if="!item.total" class="storage-meter"><i :style="{ width: `${rowPercent(item.sizeBytes, group.totalBytes)}%`, background: item.color }" /></div>
              </article>
            </div>
          </section>
        </div>
      </section>
    </main>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ArrowRight, Coin, DataLine, Files, Monitor, Refresh, TakeawayBox } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { getCurrentUser, getSystemMonitor } from '@/apis/auth.js'
import MonitorSparkline from './MonitorSparkline.vue'

const router = useRouter()
const loading = ref(false)
const services = ref([])
const databases = ref([])
const media = ref(null)
const checkedAt = ref(null)
const history = reactive({})
let timer
let inFlight = false

const serviceLabels = { auth: '身份与会话', bill: '账单业务', travel: '旅行业务', diary: '日记业务', mapserver: '地图服务', spyderserver: '12306 与高德接口' }
const serviceIcons = { auth: Monitor, bill: Coin, travel: DataLine, diary: Files, mapserver: DataLine, spyderserver: TakeawayBox }
const colors = ['#299a92', '#5789ca', '#db8a50', '#bd7080', '#6d9b74']
const storageGroups = computed(() => {
  const dbItems = databases.value.map((item, index) => ({ key: item.name, name: item.name, kind: 'database', icon: Coin, color: colors[index % colors.length], sizeBytes: item.sizeBytes, statusLabel: item.status === 'UNAVAILABLE' ? '暂不可用' : 'PostgreSQL' }))
  const dbTotal = dbItems.reduce((sum, item) => sum + (Number(item.sizeBytes) || 0), 0)
  const mediaItems = (media.value?.modules || []).map((item, index) => ({ key: item.id, name: item.name, kind: 'media', icon: Files, color: colors[(index + 2) % colors.length], sizeBytes: item.sizeBytes, statusLabel: media.value?.status === 'UP' ? 'SeaweedFS' : '暂不可用' }))
  const mediaTotal = Number(media.value?.sizeBytes) || 0
  return [
    { key: 'databases', title: '用户数据表', totalBytes: dbTotal, items: [{ key: 'database-total', name: '总占用', kind: 'database', icon: Coin, color: '#4788bd', sizeBytes: dbTotal, statusLabel: 'PostgreSQL', total: true }, ...dbItems] },
    { key: 'media', title: '媒体数据表', totalBytes: mediaTotal, items: [{ key: 'media-total', name: '总占用', kind: 'media', icon: Files, color: '#d47d54', sizeBytes: mediaTotal, statusLabel: media.value?.status === 'UP' ? 'SeaweedFS 对象存储' : media.value?.status === 'PENDING' ? '统计中' : media.value?.status === 'NOT_CONFIGURED' ? '未配置' : '暂不可用', total: true }, ...mediaItems] },
  ]
})
const runningCount = computed(() => services.value.filter(service => service.status === 'UP').length)
const totalRps = computed(() => services.value.reduce((sum, service) => sum + (Number(service.requestsPerSecond) || 0), 0))
const totalStorage = computed(() => storageGroups.value.reduce((sum, group) => sum + group.totalBytes, 0))

function statusType(status) { return status === 'UP' ? 'success' : status === 'DISABLED' ? 'info' : 'danger' }
function statusLabel(status) { return status === 'UP' ? '运行中' : status === 'DISABLED' ? '已关闭' : '未运行' }
function metric(value, suffix = '') { return value == null || !Number.isFinite(Number(value)) ? '—' : `${Number(value).toFixed(suffix === '%' ? 1 : 2)}${suffix}` }
function formatBytes(bytes) {
  if (bytes == null || !Number.isFinite(Number(bytes))) return '—'
  const value = Number(bytes)
  if (value < 1024) return `${value} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let size = value / 1024
  let index = 0
  while (size >= 1024 && index < units.length - 1) { size /= 1024; index += 1 }
  return `${size.toFixed(1)} ${units[index]}`
}
function rowPercent(bytes, total) {
  return bytes == null || total <= 0 ? 0 : Number(bytes) / total * 100
}

async function refresh() {
  if (inFlight) return
  inFlight = true
  loading.value = services.value.length === 0
  try {
    const response = await getSystemMonitor()
    const data = response.data || {}
    services.value = data.services || []
    databases.value = data.databases || []
    media.value = data.media || null
    checkedAt.value = data.checkedAt ? new Date(data.checkedAt) : new Date()
    const time = checkedAt.value.toLocaleTimeString([], { minute: '2-digit', second: '2-digit' })
    for (const service of services.value) {
      const points = history[service.id] || (history[service.id] = [])
      points.push({
        time,
        cpu: service.status === 'UP' ? Number(service.cpuPercent) || 0 : null,
        memory: service.status === 'UP' && Number.isFinite(Number(service.memoryBytes)) ? Number(service.memoryBytes) / 1048576 : null,
        rps: service.status === 'UP' ? Number(service.requestsPerSecond) || 0 : null,
      })
      if (points.length > 12) points.splice(0, points.length - 12)
    }
  } catch (error) {
    if (!services.value.length) ElMessage.warning(error?.response?.data?.msg || '暂时无法读取监控数据')
  } finally {
    loading.value = false
    inFlight = false
  }
}

onMounted(async () => {
  try {
    const user = (await getCurrentUser()).data
    if (user?.role !== 'ADMIN') { ElMessage.error('仅家庭管理员可查看系统监控'); router.replace('/account'); return }
    await refresh()
    timer = window.setInterval(refresh, 5000)
  } catch { router.replace('/account') }
})
onBeforeUnmount(() => window.clearInterval(timer))
</script>

<style scoped>
.monitor-shell { min-height:100vh; background:#f4f7f8; color:#263a42; }
.monitor-topbar { height:60px; display:flex; align-items:center; gap:14px; padding:0 max(22px,calc((100vw - 1320px)/2)); border-bottom:1px solid #e3eaec; background:#fff; }
.brand-mark { display:grid; width:36px; height:36px; flex:0 0 auto; place-items:center; border-radius:8px; background:#198b88; color:#fff; font-family:Georgia,serif; font-size:22px; font-weight:700; text-decoration:none; }
.breadcrumb { display:flex; align-items:center; gap:9px; color:#8a9ba1; font-size:13px; }
.breadcrumb a { color:inherit; text-decoration:none; }
.breadcrumb a:hover { color:#176d6b; }
.breadcrumb strong { color:#435960; font-weight:600; }
.top-actions { display:flex; align-items:center; gap:12px; margin-left:auto; }
.updated-at { color:#87969b; font-size:12px; }
.monitor-main { width:min(1320px,100%); margin:0 auto; padding:34px 28px 54px; }
.page-heading { display:flex; align-items:flex-end; justify-content:space-between; gap:20px; }
.eyebrow { color:#198b88; font-size:11px; font-weight:700; }
.page-heading h1 { margin:7px 0 5px; color:#263e45; font-size:26px; font-weight:680; }
.page-heading p,.section-heading p { margin:0; color:#859399; font-size:13px; }
.page-heading :deep(.el-tag) { border-radius:4px; }
.live-dot { display:inline-block; width:7px; height:7px; margin-right:6px; border-radius:50%; background:#35a878; box-shadow:0 0 0 3px rgba(53,168,120,.12); vertical-align:1px; animation:pulse 1.6s ease-in-out infinite; }
.summary-line { display:flex; flex-wrap:wrap; gap:25px; margin:24px 0 17px; padding:13px 0; border-top:1px solid #e3eaec; border-bottom:1px solid #e3eaec; color:#7b8d93; font-size:12px; }
.summary-line strong { color:#2c555a; font-size:15px; font-weight:650; }
.service-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; min-height:120px; }
.service-card { min-width:0; overflow:hidden; padding:17px 18px 12px; border:1px solid #e1e8ea; border-radius:7px; background:#fff; box-shadow:0 2px 9px rgba(31,61,69,.025); }
.service-heading { display:flex; align-items:center; justify-content:space-between; gap:12px; }
.service-identity { display:flex; align-items:center; gap:11px; min-width:0; }
.service-icon,.storage-icon { display:grid; width:36px; height:36px; flex:0 0 auto; place-items:center; border-radius:7px; font-size:17px; }
.service-icon.tone-auth { background:#e2f2ef; color:#238f88; }
.service-icon.tone-bill { background:#fff0dc; color:#c98735; }
.service-icon.tone-travel { background:#e4eef8; color:#4d83bd; }
.service-icon.tone-diary { background:#fae9e5; color:#c8755e; }
.service-icon.tone-mapserver { background:#e6f1e8; color:#5c966a; }
.service-icon.tone-spyderserver { background:#f2eafa; color:#8a6bb1; }
.service-identity h2 { overflow:hidden; margin:0; color:#30474e; font-size:15px; font-weight:650; text-overflow:ellipsis; white-space:nowrap; }
.service-kind { display:block; margin-top:3px; color:#92a0a5; font-size:11px; }
.metric-row { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:8px; margin-top:17px; padding:12px 0 9px; border-top:1px solid #edf1f2; }
.metric-row div { min-width:0; }
.metric-row span { display:block; overflow:hidden; color:#93a0a4; font-size:10px; text-overflow:ellipsis; white-space:nowrap; }
.metric-row strong { display:block; overflow:hidden; margin-top:4px; color:#395159; font-size:13px; font-weight:650; text-overflow:ellipsis; white-space:nowrap; }
.chart-wrap { margin:0 -8px; }
.chart-empty { display:grid; height:142px; place-items:center; color:#a3afb2; font-size:12px; }
.storage-section { margin-top:29px; }
.section-heading { margin-bottom:13px; }
.section-heading h2 { margin:0 0 5px; color:#30474e; font-size:17px; font-weight:650; }
.storage-rows { display:grid; gap:17px; }
.storage-row h3 { margin:0 0 9px; color:#71858a; font-size:12px; font-weight:600; }
.storage-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:10px; }
.storage-card { display:grid; grid-template-columns:38px minmax(0,1fr); align-items:start; gap:12px; padding:15px; border:1px solid #e1e8ea; border-radius:7px; background:#fff; }
.storage-card.storage-total { border-color:transparent; }
.storage-card.storage-total-database { background:#236f75; }
.storage-card.storage-total-media { background:#96583e; }
.storage-total .storage-icon.database,.storage-total .storage-icon.media { color:#fff; background:rgba(255,255,255,.14); }
.storage-total .storage-copy span,.storage-total .storage-copy small { color:rgba(255,255,255,.76); }
.storage-total .storage-copy strong { color:#fff; }
.storage-icon.database { background:#e5eef7; color:#5a85b5; }
.storage-icon.media { background:#faece4; color:#cf805a; }
.storage-copy { min-width:0; overflow-wrap:anywhere; }
.storage-copy span,.storage-copy small { display:block; color:#87969b; font-size:11px; line-height:1.5; }
.storage-copy span { overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }
.storage-copy strong { display:block; margin:3px 0; color:#354d54; font-size:16px; font-weight:650; }
.storage-copy .storage-share { color:#667e82; }
.storage-meter { grid-column:1/-1; height:4px; overflow:hidden; border-radius:3px; background:#edf1f2; }
.storage-meter i { display:block; height:100%; min-width:4px; border-radius:3px; transition:width .7s cubic-bezier(.2,.7,.3,1); }
@keyframes pulse { 50% { opacity:.45; } }
@media(max-width:760px) {
  .monitor-topbar { height:54px; padding:0 16px; }
  .monitor-main { padding:25px 15px 38px; }
  .page-heading { align-items:flex-start; }
  .page-heading :deep(.el-tag) { margin-top:15px; white-space:nowrap; }
  .page-heading h1 { font-size:23px; }
  .summary-line { gap:10px 18px; }
  .service-grid { grid-template-columns:1fr; }
  .storage-grid { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .service-card { padding:15px 13px 10px; }
  .metric-row { gap:5px; }
  .metric-row strong { font-size:12px; }
  .updated-at { display:none; }
}
@media(max-width:480px) { .storage-grid { grid-template-columns:1fr; } }
</style>
