<template>
  <div class="account-shell">
    <header class="account-topbar">
      <div class="topbar-brand">
        <RouterLink class="brand-mark" to="/home" aria-label="LifeLog 首页">L</RouterLink>
        <div class="breadcrumb"><RouterLink to="/home">LifeLog</RouterLink><el-icon><ArrowRight /></el-icon><strong>账户管理</strong></div>
      </div>
      <nav class="topbar-actions" aria-label="账户操作">
        <RouterLink to="/home" class="topbar-link"><el-icon><HomeFilled /></el-icon><span>返回总览</span></RouterLink>
        <el-button text class="logout-button" @click="logout"><el-icon><SwitchButton /></el-icon><span>退出登录</span></el-button>
      </nav>
    </header>

    <main class="account-main">
      <header class="page-header">
        <div>
          <span class="section-eyebrow">ACCOUNT</span>
          <h1>账户管理</h1>
          <p>维护当前 LifeLog 空间的登录资料与密码。</p>
        </div>
        <div class="page-actions">
          <el-button v-if="isAdmin" plain @click="router.push('/account/monitor')"><el-icon><DataLine /></el-icon>系统监控</el-button>
          <el-avatar :size="48" class="user-avatar">{{ initials }}</el-avatar>
        </div>
      </header>

      <section class="profile-panel">
        <div class="profile-card">
          <span class="profile-mark">{{ initials }}</span>
          <div class="profile-copy">
            <small>当前账号</small>
            <strong>{{ profile.account || '加载中' }}</strong>
            <span>{{ profile.userName || '尚未设置昵称' }}</span>
          </div>
        </div>
        <div class="profile-meta">
          <div><small>角色</small><strong>{{ roleLabel }}</strong></div>
          <div><small>登录状态</small><strong>已登录</strong></div>
        </div>
      </section>

      <section class="settings-grid">
        <article class="settings-panel" v-loading="loading">
          <header><h2>个人资料</h2><p>昵称会显示在系统首页与侧边栏。</p></header>
          <el-form label-position="top">
            <el-form-item label="账号">
              <el-input v-model="profile.account" disabled />
            </el-form-item>
            <el-form-item label="昵称">
              <el-input v-model.trim="profileForm.userName" maxlength="50" show-word-limit placeholder="输入展示昵称" :disabled="isVisitor" />
            </el-form-item>
            <el-button v-if="!isVisitor" type="primary" :loading="savingProfile" @click="saveProfile">保存资料</el-button>
          </el-form>
        </article>

        <article v-if="!isVisitor" class="settings-panel">
          <header><h2>修改密码</h2><p>当前设备保持登录，其他设备需要重新登录。</p></header>
          <el-form label-position="top">
            <el-form-item label="当前密码">
              <el-input v-model="passwordForm.currentPassword" type="password" show-password autocomplete="current-password" />
            </el-form-item>
            <el-form-item label="新密码">
              <el-input v-model="passwordForm.newPassword" type="password" show-password autocomplete="new-password" />
            </el-form-item>
            <el-form-item label="确认新密码">
              <el-input v-model="passwordForm.confirmPassword" type="password" show-password autocomplete="new-password" />
            </el-form-item>
            <el-button type="primary" :loading="savingPassword" @click="savePassword">更新密码</el-button>
          </el-form>
        </article>
      </section>

      <section v-if="isAdmin" class="members-panel">
        <header class="members-heading">
          <div><h2>家庭成员</h2><p>家庭成员共同使用旅行、日记和账单记录。</p></div>
          <el-button type="primary" @click="memberDialog = true">添加成员</el-button>
        </header>
        <el-table :data="members" v-loading="membersLoading" row-key="userId" size="small">
          <el-table-column prop="userName" label="成员" min-width="130">
            <template #default="{ row }">{{ row.userName || row.account }}</template>
          </el-table-column>
          <el-table-column prop="account" label="登录账号" min-width="150" />
          <el-table-column label="角色" width="140">
            <template #default="{ row }">
              <el-select v-if="row.userId !== profile.userId" :model-value="row.role" size="small" @change="changeMemberRole(row, $event)">
                <el-option label="管理员" value="ADMIN" />
                <el-option label="成员" value="MEMBER" />
                <el-option label="游客" value="VISITOR" />
              </el-select>
              <span v-else>{{ roleName(row.role) }}</span>
            </template>
          </el-table-column>
          <el-table-column label="状态" width="100">
            <template #default="{ row }"><el-tag :type="row.enabled ? 'success' : 'info'" effect="plain">{{ row.enabled ? '启用' : '已停用' }}</el-tag></template>
          </el-table-column>
          <el-table-column label="操作" width="110" align="right">
            <template #default="{ row }">
              <el-button v-if="row.userId !== profile.userId" link :type="row.enabled ? 'danger' : 'primary'" @click="toggleMember(row)">{{ row.enabled ? '停用' : '启用' }}</el-button>
              <span v-else class="current-user-label">当前账号</span>
            </template>
          </el-table-column>
          <template #empty><el-empty description="还没有其他家庭成员" :image-size="54" /></template>
        </el-table>
      </section>

    </main>

    <el-dialog v-model="memberDialog" title="添加家庭成员" width="440px" destroy-on-close>
      <p class="dialog-hint">创建后可访问家庭共享空间，请把账号和初始密码交给对方。</p>
      <el-form ref="memberFormRef" :model="memberForm" :rules="memberRules" label-position="top">
        <el-form-item label="登录账号" prop="account"><el-input v-model.trim="memberForm.account" maxlength="50" autocomplete="off" /></el-form-item>
        <el-form-item label="显示名称" prop="userName"><el-input v-model.trim="memberForm.userName" maxlength="50" placeholder="可留空，默认使用登录账号" /></el-form-item>
        <el-form-item label="初始密码" prop="password"><el-input v-model="memberForm.password" type="password" show-password autocomplete="new-password" /></el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="memberForm.role" class="role-select">
            <el-option label="管理员" value="ADMIN" />
            <el-option label="成员" value="MEMBER" />
            <el-option label="游客" value="VISITOR" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="memberDialog = false">取消</el-button>
        <el-button type="primary" :loading="creatingMember" @click="createMember">创建成员</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowRight, DataLine, HomeFilled, SwitchButton } from '@element-plus/icons-vue'
import { createFamilyMember, getCurrentUser, getFamilyMembers, logoutCurrentSession, setFamilyMemberEnabled, setFamilyMemberRole, updateCurrentUser, updatePassword } from '@/apis/auth.js'

const router = useRouter()
const loading = ref(false)
const savingProfile = ref(false)
const savingPassword = ref(false)
const membersLoading = ref(false)
const creatingMember = ref(false)
const memberDialog = ref(false)
const memberFormRef = ref()
const members = ref([])
const memberForm = reactive({ account: '', userName: '', password: '', role: 'MEMBER' })
const profile = reactive({ userId: null, account: '', userName: '', role: '' })
const profileForm = reactive({ userName: '' })
const passwordForm = reactive({ currentPassword: '', newPassword: '', confirmPassword: '' })
const displayName = computed(() => profile.userName || profile.account || localStorage.getItem('username') || 'L')
const initials = computed(() => [...displayName.value][0] || 'L')
const isAdmin = computed(() => profile.role === 'ADMIN')
const isVisitor = computed(() => profile.role === 'VISITOR')
const roleLabel = computed(() => roleName(profile.role))
const memberRules = {
  account: [{ required: true, message: '请输入登录账号', trigger: 'blur' }],
  password: [{ required: true, min: 8, message: '初始密码至少需要 8 位', trigger: 'blur' }],
}

function roleName(role) {
  return ({ ADMIN: '管理员', MEMBER: '成员', VISITOR: '游客' })[role] || '成员'
}

function clearSession() {
  localStorage.removeItem('token')
  localStorage.removeItem('username')
}

async function loadProfile() {
  loading.value = true
  try {
    const result = await getCurrentUser()
    Object.assign(profile, result.data || {})
    profileForm.userName = profile.userName || ''
    localStorage.setItem('username', profile.userName || profile.account || '个人用户')
    if (isAdmin.value) await loadMembers()
  } catch { /* interceptor has already reported auth issues */ }
  finally { loading.value = false }
}

async function saveProfile() {
  savingProfile.value = true
  try {
    const result = await updateCurrentUser({ userName: profileForm.userName })
    Object.assign(profile, result.data || {})
    localStorage.setItem('username', profile.userName || profile.account || '个人用户')
    ElMessage.success('账户资料已保存')
  } catch (error) {
    ElMessage.error(error?.response?.data?.msg || '账户资料保存失败')
  } finally { savingProfile.value = false }
}

async function savePassword() {
  if (!passwordForm.currentPassword || !passwordForm.newPassword) return ElMessage.warning('请填写当前密码和新密码')
  if (passwordForm.newPassword.length < 8) return ElMessage.warning('新密码至少需要 8 位')
  if (passwordForm.newPassword !== passwordForm.confirmPassword) return ElMessage.warning('两次输入的新密码不一致')
  savingPassword.value = true
  try {
    await updatePassword({ currentPassword: passwordForm.currentPassword, newPassword: passwordForm.newPassword })
    ElMessage.success('密码已更新')
    passwordForm.currentPassword = ''
    passwordForm.newPassword = ''
    passwordForm.confirmPassword = ''
  } catch (error) {
    ElMessage.error(error?.response?.data?.msg || '密码更新失败')
  } finally { savingPassword.value = false }
}

async function logout() {
  try {
    await ElMessageBox.confirm('确定退出当前账户吗？', '退出登录', { type: 'warning', confirmButtonText: '退出', cancelButtonText: '取消' })
    try { await logoutCurrentSession() } catch { /* clear local credentials if the server is unavailable */ }
    clearSession()
    router.push('/login')
  } catch { /* cancelled */ }
}

async function loadMembers() {
  membersLoading.value = true
  try { members.value = (await getFamilyMembers()).data || [] }
  catch (error) { ElMessage.error(error?.response?.data?.msg || '家庭成员加载失败') }
  finally { membersLoading.value = false }
}

async function createMember() {
  try { await memberFormRef.value.validate() } catch { return }
  creatingMember.value = true
  try {
    await createFamilyMember(memberForm)
    ElMessage.success('家庭成员已创建')
    memberDialog.value = false
    Object.assign(memberForm, { account: '', userName: '', password: '', role: 'MEMBER' })
    await loadMembers()
  } catch (error) { ElMessage.error(error?.response?.data?.msg || '成员创建失败') }
  finally { creatingMember.value = false }
}

async function toggleMember(member) {
  const nextEnabled = !member.enabled
  try {
    await ElMessageBox.confirm(
      nextEnabled ? `确定重新启用 ${member.userName || member.account} 吗？` : `停用后该成员将无法登录，确定停用 ${member.userName || member.account} 吗？`,
      nextEnabled ? '启用成员' : '停用成员',
      { type: nextEnabled ? 'info' : 'warning', confirmButtonText: nextEnabled ? '启用' : '停用', cancelButtonText: '取消' },
    )
    await setFamilyMemberEnabled(member.userId, nextEnabled)
    member.enabled = nextEnabled
    ElMessage.success(nextEnabled ? '成员已启用' : '成员已停用')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error?.response?.data?.msg || '成员状态更新失败')
  }
}

async function changeMemberRole(member, role) {
  try {
    await ElMessageBox.confirm(`将 ${member.userName || member.account} 的角色改为“${roleName(role)}”吗？`, '修改成员角色', {
      type: 'warning', confirmButtonText: '确认修改', cancelButtonText: '取消',
    })
    await setFamilyMemberRole(member.userId, role)
    member.role = role
    ElMessage.success('成员角色已更新')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error?.response?.data?.msg || '成员角色更新失败')
  }
}

onMounted(loadProfile)
</script>

<style scoped>
.account-shell { min-height:100vh; background:#f5f7f8; color:#263a42; }
.account-topbar { height:60px; display:flex; align-items:center; justify-content:space-between; gap:20px; padding:0 38px; border-bottom:1px solid #e5ebed; background:rgba(255,255,255,.78); }
.topbar-brand,.breadcrumb,.topbar-actions,.topbar-link { display:flex; align-items:center; }
.topbar-brand { gap:12px; }
.brand-mark { display:grid; width:36px; height:36px; flex:0 0 auto; place-items:center; border-radius:8px; color:#fff; background:#198b88; font-family:Georgia,serif; font-size:22px; font-weight:700; text-decoration:none; }
.breadcrumb { gap:9px; color:#8a9ba1; font-size:12px; }
.breadcrumb a { color:inherit; text-decoration:none; }
.breadcrumb a:hover { color:#176d6b; }
.breadcrumb strong { color:#435960; font-weight:600; }
.topbar-actions { gap:8px; }
.topbar-link,.logout-button { gap:6px; color:#71858b; font-size:12px; text-decoration:none; }
.topbar-link:hover,.logout-button:hover { color:#176d6b; }
.account-main { min-width:0; width:min(980px,100%); margin:0 auto; padding:43px 38px 28px; }
.page-header { display:flex; align-items:center; justify-content:space-between; gap:20px; padding-bottom:28px; border-bottom:1px solid #e2e9eb; }
.section-eyebrow { color:#198b88; font-size:12px; font-weight:650; }
.page-header h1 { margin:9px 0 7px; color:#203a42; font-size:27px; font-weight:650; }
.page-header p { margin:0; color:#768990; font-size:13px; }
.page-actions { display:flex; align-items:center; gap:14px; }
.user-avatar,.profile-mark { color:#176d6b; background:#dcefed; font-weight:700; }
.profile-panel { display:flex; align-items:stretch; justify-content:space-between; gap:16px; margin-top:24px; }
.profile-card,.profile-meta,.settings-panel { border:1px solid #e0e8e9; border-radius:7px; background:#fff; }
.profile-card { display:flex; min-width:0; flex:1; align-items:center; gap:15px; padding:20px; }
.profile-mark { display:grid; width:54px; height:54px; flex:0 0 auto; place-items:center; border-radius:8px; font-size:22px; }
.profile-copy { min-width:0; }
.profile-copy small,.profile-copy span,.profile-meta small { display:block; color:#84949a; font-size:11px; }
.profile-copy strong { display:block; overflow:hidden; margin:4px 0; color:#293f46; font-size:20px; text-overflow:ellipsis; white-space:nowrap; }
.profile-meta { display:grid; grid-template-columns:repeat(2,minmax(110px,1fr)); gap:1px; overflow:hidden; }
.profile-meta div { padding:18px; background:#fbfcfc; }
.profile-meta strong { display:block; margin-top:7px; color:#334950; font-size:13px; }
.settings-grid { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:16px; margin-top:17px; }
.settings-panel { padding:20px; }
.settings-panel header { margin-bottom:17px; }
.settings-panel h2 { margin:0; color:#293f46; font-size:16px; font-weight:650; }
.settings-panel p { margin:5px 0 0; color:#87969b; font-size:12px; }
.settings-panel :deep(.el-form-item__label) { color:#53676e; font-size:12px; font-weight:600; }
.settings-panel :deep(.el-button--primary) { min-height:36px; padding:0 16px; border-color:#198b88; border-radius:5px; background:#198b88; }
.members-panel { margin-top:17px; padding:20px; border:1px solid #e0e8e9; border-radius:7px; background:#fff; }
.members-heading { display:flex; align-items:center; justify-content:space-between; gap:14px; margin-bottom:14px; }
.members-heading h2 { margin:0; color:#293f46; font-size:16px; font-weight:650; }
.members-heading p,.dialog-hint { margin:5px 0 0; color:#87969b; font-size:12px; line-height:1.6; }
.members-heading :deep(.el-button--primary) { min-height:34px; padding:0 14px; border-color:#198b88; border-radius:5px; background:#198b88; }
.current-user-label { color:#8b999e; font-size:12px; }
.dialog-hint { margin:0 0 15px; }
.role-select { width:100%; }
@media(max-width:760px) {
  .account-topbar { height:52px; padding:0 17px; }
  .topbar-brand { gap:8px; }
  .brand-mark { width:30px; height:30px; border-radius:7px; font-size:18px; }
  .breadcrumb { gap:6px; }
  .topbar-link span,.logout-button span { display:none; }
  .topbar-actions { gap:4px; }
  .topbar-link,.logout-button { justify-content:center; width:34px; height:34px; }
  .account-main { padding:27px 17px 22px; }
  .page-header h1 { font-size:23px; }
  .page-actions { gap:8px; }
  .profile-panel,.settings-grid { grid-template-columns:1fr; flex-direction:column; }
  .profile-meta { grid-template-columns:1fr 1fr; }
  .members-panel { padding:15px; }
  .members-heading { align-items:flex-start; }
}
</style>
