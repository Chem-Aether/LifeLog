<template>
  <div class="workspace">
    <main class="main-area">
      <header class="topbar">
        <div class="topbar-brand">
          <RouterLink class="brand-mark" to="/home" aria-label="LifeLog 首页">L</RouterLink>
          <div class="breadcrumb"><span>LifeLog</span><el-icon><ArrowRight /></el-icon><strong>总览</strong></div>
        </div>
        <div class="topbar-actions">
          <time class="today-label" :datetime="todayIso">
            <el-icon><Calendar /></el-icon>
            <span class="today-full">{{ todayLabel }}</span>
            <span class="today-compact">{{ todayCompactLabel }}</span>
          </time>
          <el-button text circle aria-label="账户管理" title="账户管理" @click="router.push('/account')">
            <el-icon><User /></el-icon>
          </el-button>
          <el-button text circle aria-label="退出登录" title="退出登录" @click="logout">
            <el-icon><SwitchButton /></el-icon>
          </el-button>
        </div>
      </header>

      <div class="page-content">
        <section class="welcome-row">
          <div>
            <span class="section-eyebrow">你的生活档案</span>
            <h1>{{ greeting }}，{{ username }}</h1>
            <p>把去过的地方、日常收支，整理成自己的生活记录。</p>
          </div>
          <div class="welcome-mark" aria-hidden="true"><span>L</span><i></i></div>
        </section>

        <section class="module-section" aria-labelledby="module-heading">
          <div class="section-heading">
            <div><h2 id="module-heading">记录空间</h2><p>选择一个模块继续</p></div>
            <span class="module-count">04 个模块</span>
          </div>

          <div class="module-grid">
            <RouterLink class="module-card travel-card" to="/travel">
              <div class="module-card-top">
                <span class="module-icon"><el-icon><MapLocation /></el-icon></span>
                <span class="module-arrow" aria-hidden="true"><el-icon><TopRight /></el-icon></span>
              </div>
              <div class="module-copy">
                <span class="module-overline">TRAVEL</span>
                <h3>旅行记录</h3>
                <p>归档旅行足迹、铁路与航班行程。</p>
              </div>
              <div class="module-tags"><span>足迹</span><span>铁路</span><span>航班</span></div>
            </RouterLink>

            <RouterLink class="module-card bill-card" to="/bill/home">
              <div class="module-card-top">
                <span class="module-icon"><el-icon><Coin /></el-icon></span>
                <span class="module-arrow" aria-hidden="true"><el-icon><TopRight /></el-icon></span>
              </div>
              <div class="module-copy">
                <span class="module-overline">FINANCE</span>
                <h3>账单管理</h3>
                <p>记录资金流动，查看账户与收支统计。</p>
              </div>
              <div class="module-tags"><span>账单</span><span>账户</span><span>统计</span></div>
            </RouterLink>

            <RouterLink class="module-card diary-card" to="/diary">
              <div class="module-card-top">
                <span class="module-icon"><el-icon><Notebook /></el-icon></span>
                <span class="module-arrow" aria-hidden="true"><el-icon><TopRight /></el-icon></span>
              </div>
              <div class="module-copy">
                <span class="module-overline">JOURNAL</span>
                <h3>日记</h3>
                <p>用文字、照片和心情记录生活片段。</p>
              </div>
              <div class="module-tags"><span>图文</span><span>心情</span><span>地点</span></div>
            </RouterLink>

            <RouterLink class="module-card library-card" to="/elibrary">
              <div class="module-card-top"><span class="module-icon"><el-icon><Collection /></el-icon></span><span class="module-arrow"><el-icon><TopRight /></el-icon></span></div>
              <div class="module-copy"><span class="module-overline">LIBRARY</span><h3>图书管理</h3><p>整理科学书籍、学习资料和阅读进度。</p></div>
              <div class="module-tags"><span>书架</span><span>学科</span><span>阅读</span></div>
            </RouterLink>
          </div>
        </section>


        <footer class="page-footer"><span>LifeLog</span><span>记录生活，留住时间</span></footer>
      </div>
    </main>
  </div>
</template>

<script setup>
import { useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'
import { logoutCurrentSession } from '@/apis/auth.js'
import {
  ArrowRight,
  Calendar,
  Coin,
  Collection,
  MapLocation,
  Notebook,
  SwitchButton,
  TopRight,
  User,
} from '@element-plus/icons-vue'

const router = useRouter()
const username = localStorage.getItem('username') || '个人用户'
const now = new Date()
const todayIso = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
const todayLabel = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric', month: 'long', day: 'numeric', weekday: 'long',
}).format(now)
const todayCompactLabel = new Intl.DateTimeFormat('zh-CN', {
  year: 'numeric', month: 'numeric', day: 'numeric',
}).format(now)
const hour = now.getHours()
const greeting = hour < 11 ? '早上好' : hour < 18 ? '下午好' : '晚上好'

async function logout() {
  try {
    await ElMessageBox.confirm('确定退出当前账户吗？', '退出登录', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
    try { await logoutCurrentSession() } catch { /* clear the local session even if auth is restarting */ }
    localStorage.removeItem('token')
    localStorage.removeItem('username')
    router.push('/login')
  } catch { /* cancelled */ }
}
</script>

<style scoped>
.workspace { min-height: 100vh; color: #263a42; }
.main-area { min-width: 0; min-height: 100vh; display: flex; flex-direction: column; }
.topbar { height: 60px; display: flex; justify-content: space-between; align-items: center; padding: 0 38px; border-bottom: 1px solid #e5ebed; background: rgba(255, 255, 255, 0.72); }
.topbar-brand { display: flex; align-items: center; gap: 12px; }
.brand-mark { width: 36px; height: 36px; display: grid; flex: 0 0 auto; place-items: center; border-radius: 8px; color: #fff; background: #198b88; font-family: Georgia, serif; font-size: 22px; font-weight: 700; text-decoration: none; }
.breadcrumb { display: flex; align-items: center; gap: 9px; color: #8a9ba1; font-size: 12px; }
.breadcrumb .el-icon { font-size: 12px; }
.breadcrumb strong { color: #435960; font-weight: 600; }
.today-label { display: inline-flex; align-items: center; gap: 8px; color: #778a90; font-size: 12px; }
.today-label .el-icon { color: #198b88; font-size: 15px; }
.today-compact { display: none; }
.topbar-actions { display: flex; align-items: center; gap: 7px; }
.topbar-actions :deep(.el-button) { color: #778a90; }
.page-content { width: min(1080px, 100%); flex: 1; display: flex; flex-direction: column; margin: 0 auto; padding: 43px 38px 25px; }
.welcome-row { min-height: 130px; display: flex; align-items: center; justify-content: space-between; gap: 24px; padding-bottom: 31px; border-bottom: 1px solid #e2e9eb; }
.section-eyebrow { color: #198b88; font-size: 12px; font-weight: 650; }
.welcome-row h1 { margin: 9px 0 7px; color: #203a42; font-size: 27px; font-weight: 650; }
.welcome-row p { margin: 0; color: #768990; font-size: 13px; }
.welcome-mark { position: relative; width: 94px; height: 94px; flex: 0 0 auto; display: grid; place-items: center; overflow: hidden; border: 1px solid #d7e8e5; border-radius: 50%; color: #198b88; background: #e5f1ef; }
.welcome-mark span { z-index: 1; font-family: Georgia, serif; font-size: 48px; }
.welcome-mark i { position: absolute; width: 30px; height: 94px; right: 15px; border-left: 1px solid rgba(25, 139, 136, .25); transform: rotate(35deg); }
.module-section { padding-top: 31px; }
.section-heading { display: flex; align-items: end; justify-content: space-between; gap: 16px; margin-bottom: 17px; }
.section-heading h2 { margin: 0; color: #293f46; font-size: 16px; font-weight: 650; }
.section-heading p { margin: 5px 0 0; color: #87969b; font-size: 12px; }
.module-count { color: #8b999e; font-size: 11px; }
.module-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.module-card { min-height: 228px; display: flex; flex-direction: column; padding: 22px; border: 1px solid #e0e8e9; border-radius: 7px; color: inherit; background: #fff; text-decoration: none; transition: border-color .18s ease, box-shadow .18s ease, transform .18s ease; }
.module-card:hover { transform: translateY(-2px); border-color: #b9d8d4; box-shadow: 0 9px 24px rgba(35, 78, 82, .08); }
.module-card-top { display: flex; justify-content: space-between; align-items: center; }
.module-icon { width: 42px; height: 42px; display: grid; place-items: center; border-radius: 7px; font-size: 20px; }
.travel-card .module-icon { color: #187d79; background: #e3f2ef; }
.bill-card .module-icon { color: #b9792a; background: #fbefdc; }
.diary-card .module-icon { color: #bd7552; background: #f7eee7; }
.library-card .module-icon { color: #5479b6; background: #eaf0fa; }
.module-arrow { color: #8ba0a4; font-size: 17px; transition: color .18s ease, transform .18s ease; }
.module-card:hover .module-arrow { color: #198b88; transform: translate(2px, -2px); }
.module-copy { margin-top: auto; padding-top: 18px; }
.module-overline { color: #8a9a9e; font-size: 10px; font-weight: 700; }
.module-copy h3 { margin: 5px 0 6px; color: #2c4249; font-size: 18px; font-weight: 650; }
.module-copy p { margin: 0; color: #7c8d92; font-size: 12px; line-height: 1.65; }
.module-tags { display: flex; flex-wrap: wrap; gap: 7px; padding-top: 13px; }
.module-tags span { padding: 4px 8px; border: 1px solid #e7ecec; border-radius: 4px; color: #74868b; font-size: 10px; }
.page-footer { display: flex; justify-content: space-between; gap: 12px; margin-top: auto; padding-top: 20px; color: #9aa7ab; font-size: 10px; }

@media (max-width: 900px) {
  .main-area { min-height: 0; margin: 0; padding: 0; }
  .topbar { padding-inline: 24px; }
  .page-content { padding: 34px 24px 22px; }
  .module-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 640px) {
  .topbar { height: 46px; padding-inline: 17px; }
  .topbar-brand { gap: 8px; }
  .brand-mark { width: 30px; height: 30px; border-radius: 7px; font-size: 18px; }
  .breadcrumb { gap: 0; }
  .breadcrumb > span, .breadcrumb > .el-icon { display: none; }
  .today-label { gap: 5px; font-size: 11px; white-space: nowrap; }
  .today-full { display: none; }
  .today-compact { display: inline; }
  .topbar-actions { gap: 2px; }
  .topbar-actions :deep(.el-button) { width: 30px; height: 30px; }
  .page-content { padding: 27px 17px 20px; }
  .welcome-row { min-height: 112px; padding-bottom: 23px; }
  .welcome-row h1 { font-size: 23px; }
  .module-grid { grid-template-columns: 1fr; gap: 10px; }
  .module-card { min-height: 194px; padding: 18px; }
}

@media (max-width: 420px) {
  .welcome-row { gap: 12px; }
  .welcome-row h1 { overflow-wrap: anywhere; font-size: 20px; }
  .welcome-row p { max-width: 32ch; line-height: 1.6; }
  .welcome-mark { width: 52px; height: 52px; }
  .welcome-mark span { font-size: 28px; }
  .welcome-mark i { height: 52px; right: 8px; }
  .section-heading { align-items: start; }
  .module-count { white-space: nowrap; }
  .page-footer { flex-wrap: wrap; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { scroll-behavior: auto !important; transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
</style>
