<template>
  <div class="login-wrapper">
    <div class="login-bg-shapes">
      <div class="shape shape-1" />
      <div class="shape shape-2" />
    </div>

    <div class="login-container">
      <!-- 左侧品牌展示区 -->
      <div class="brand-panel">
        <div class="brand-header">
          <div class="logo-box">
            <el-icon :size="28">
              <Operation />
            </el-icon>
          </div>
          <div>
            <h1 class="brand-title">
              制造一体化管理平台
            </h1>
            <p class="brand-subtitle">
              PLM + ERP + MES 数字化工厂底座
            </p>
          </div>
        </div>

        <div class="feature-list">
          <div class="feature-item">
            <el-icon
              class="feature-icon"
              color="#67c23a"
            >
              <CircleCheckFilled />
            </el-icon>
            <div>
              <div class="feature-title">
                厚平台 · 薄业务架构
              </div>
              <div class="feature-desc">
                参照 JNPF 经典底座设计，前后端模块松耦合
              </div>
            </div>
          </div>
          <div class="feature-item">
            <el-icon
              class="feature-icon"
              color="#409eff"
            >
              <Connection />
            </el-icon>
            <div>
              <div class="feature-title">
                钉钉通讯录专属免登
              </div>
              <div class="feature-desc">
                支持客户端内原生静默免登与外部官方扫码安全认证
              </div>
            </div>
          </div>
          <div class="feature-item">
            <el-icon
              class="feature-icon"
              color="#e6a23c"
            >
              <Cpu />
            </el-icon>
            <div>
              <div class="feature-title">
                PLC 打压时序曲线采集
              </div>
              <div class="feature-desc">
                PostgreSQL JSONB 归档存储，保压跌落毫秒级分析
              </div>
            </div>
          </div>
        </div>

        <div class="brand-footer">
          <span>制造管理平台 V1.1 ｜ 企业内网生产专网</span>
        </div>
      </div>

      <!-- 右侧登录操作卡片 -->
      <div class="auth-card">
        <div class="auth-header">
          <h2>系统安全登录</h2>
          <p>支持钉钉官方扫码免登与员工账号密码安全登录</p>
        </div>

        <el-tabs
          v-model="activeTab"
          class="login-tabs"
          stretch
        >
          <!-- Tab 1: 钉钉扫码 / 本人免登 -->
          <el-tab-pane
            label="📱 钉钉扫码免登"
            name="dingtalk"
          >
            <div class="qr-login-box">
              <div
                v-if="authStore.isDingTalk"
                class="dt-client-tip"
              >
                <el-icon
                  :size="48"
                  color="#409eff"
                >
                  <Iphone />
                </el-icon>
                <div class="dt-tip-title">
                  检测到钉钉客户端环境
                </div>
                <div class="dt-tip-sub">
                  正在为您进行本人专属免登认证...
                </div>
                
                <div
                  v-if="authStore.lastAuthError"
                  class="dt-error-msg"
                >
                  <el-alert
                    :title="authStore.lastAuthError"
                    type="warning"
                    show-icon
                    :closable="false"
                  />
                </div>

                <el-button
                  type="primary"
                  :loading="dtLoggingIn"
                  style="margin-top: 18px; width: 180px;"
                  @click="handleDingTalkClientLogin"
                >
                  <el-icon><Refresh /></el-icon> 重新免登
                </el-button>
              </div>

              <template v-else>
                <div class="qr-frame-box">
                  <div
                    id="dd_login_container"
                    v-loading="qrLoading"
                    class="qr-inner-container"
                  >
                    <iframe
                      v-if="qrIframeUrl"
                      :src="qrIframeUrl"
                      frameborder="0"
                      scrolling="no"
                      class="dd-qr-iframe"
                    />
                  </div>
                </div>

                <div
                  v-if="qrError"
                  class="qr-error-box"
                >
                  <el-alert
                    :title="qrError"
                    type="warning"
                    show-icon
                    :closable="false"
                  />
                  <el-button
                    type="primary"
                    size="small"
                    style="margin-top: 10px;"
                    @click="refreshQR"
                  >
                    <el-icon><Refresh /></el-icon> 刷新二维码
                  </el-button>
                </div>

                <div
                  v-else
                  class="qr-tips"
                >
                  <span>请使用 <b style="color: #409eff;">手机钉钉</b> 扫描上方二维码或点击头像登录</span>
                  <span style="font-size: 11px; color: #909399; margin-top: 4px;">扫码后手机点击「确认授权」，仅限本人专属登录</span>
                </div>
              </template>
            </div>
          </el-tab-pane>

          <!-- Tab 2: 账号密码安全登录 -->
          <el-tab-pane
            label="🔑 账号密码登录"
            name="password"
          >
            <div class="pwd-login-box">
              <el-form
                :model="loginForm"
                label-position="top"
                @submit.prevent="handlePasswordLogin"
              >
                <el-form-item label="工号 / 登录名 / 手机号">
                  <el-input
                    v-model="loginForm.username"
                    placeholder="请输入工号 (如 admin, E001) 或手机号"
                    prefix-icon="User"
                    size="large"
                    clearable
                    @keyup.enter="handlePasswordLogin"
                  />
                </el-form-item>

                <el-form-item label="登录密码">
                  <el-input
                    v-model="loginForm.password"
                    type="password"
                    placeholder="请输入登录密码"
                    prefix-icon="Lock"
                    size="large"
                    show-password
                    clearable
                    @keyup.enter="handlePasswordLogin"
                  />
                </el-form-item>

                <div class="pwd-tips">
                  <span>💡 初始默认密码为 <b>123456</b>，登录后可在个人中心或管理员处修改。</span>
                </div>

                <el-button
                  type="primary"
                  size="large"
                  class="login-btn"
                  :loading="submitting"
                  @click="handlePasswordLogin"
                >
                  安全登录
                </el-button>
              </el-form>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

// 手机上默认用账号密码登录：扫码登录在手机上没法扫自己的屏幕，且钉钉尚未配置
const isSmallScreen = () => typeof window !== 'undefined' && window.matchMedia('(max-width: 768px)').matches
const activeTab = ref(isSmallScreen() ? 'password' : 'dingtalk')
const qrLoading = ref(true)
const qrError = ref<string | null>(null)
const submitting = ref(false)
const dtLoggingIn = ref(false)
const dtConfig = ref<{ app_key: string; corp_id: string }>({ app_key: '', corp_id: '' })
const qrIframeUrl = ref('')

// 账号密码表单
const loginForm = reactive({
  username: '',
  password: ''
})

// 监听 postMessage 接收钉钉扫码登录回调
const onMessageListener = async (event: MessageEvent) => {
  const { origin, data } = event
  if (origin === 'https://login.dingtalk.com' || origin === 'https://oapi.dingtalk.com') {
    if (data && data.authCode) {
      await handleAuthCode(data.authCode)
    }
  }
}

// 1. 初始化钉钉扫码组件（外部浏览器专用）
const initDingTalkQR = async () => {
  if (authStore.isDingTalk) {
    qrLoading.value = false
    return
  }

  qrLoading.value = true
  qrError.value = null

  try {
    const statusRes = await api.get('/dingtalk/status')
    dtConfig.value = statusRes

    if (!statusRes.app_key || statusRes.app_key === 'ding_app_key_placeholder') {
      qrError.value = '系统尚未配置钉钉 AppKey，请使用账号密码登录'
      qrLoading.value = false
      return
    }

    await nextTick()
    const redirectUri = window.location.origin + '/login'

    // 生成钉钉官方标准 iframe 二维码链接（完整大尺寸适配）
    qrIframeUrl.value = `https://login.dingtalk.com/oauth2/auth?client_id=${statusRes.app_key}&response_type=code&scope=openid&prompt=consent&redirect_uri=${encodeURIComponent(redirectUri)}`
    qrLoading.value = false
  } catch (err: any) {
    console.error('初始化扫码组件异常:', err)
    qrError.value = '网络请求异常，请切换至账号密码登录'
    qrLoading.value = false
  }
}

// 2. 授权码换取 Token 并登录（仅限扫码的本人）
const handledAuthCodes = new Set<string>()

const handleAuthCode = async (authCode: string) => {
  if (!authCode || !authCode.trim() || handledAuthCodes.has(authCode)) return
  handledAuthCodes.add(authCode)

  // 立即清除浏览器 URL 上的 ?code= 或 ?authCode= 参数，防止页面刷新或组件重载时重复消费已失效的 code
  if (window.history && window.history.replaceState) {
    const cleanUrl = window.location.origin + window.location.pathname
    window.history.replaceState({}, document.title, cleanUrl)
  }

  try {
    ElMessage.info('钉钉身份校验中...')
    const user = await authStore.loginWithAuthCode(authCode)
    ElMessage.success(`欢迎回来，${user.name}！`)
    const redirect = (route.query.redirect as string) || '/'
    // 使用顶层跳转破除 iframe 限制
    if (window.top && window.self !== window.top) {
      window.top.location.href = window.location.origin + redirect
    } else {
      router.push(redirect)
    }
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '钉钉授权失败')
  }
}

// 3. 钉钉客户端内静默免登
const handleDingTalkClientLogin = async () => {
  dtLoggingIn.value = true
  try {
    await authStore.loginWithDingTalk()
    if (authStore.user) {
      ElMessage.success(`钉钉免登成功，欢迎 ${authStore.user.name}！`)
      const redirect = (route.query.redirect as string) || '/'
      router.push(redirect)
    }
  } catch (e: any) {
    ElMessage.error('免登失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    dtLoggingIn.value = false
  }
}

const refreshQR = () => {
  qrIframeUrl.value = ''
  initDingTalkQR()
}

// 4. 账号密码登录
const handlePasswordLogin = async () => {
  if (!loginForm.username.trim()) {
    ElMessage.warning('请输入工号、登录名或手机号')
    return
  }
  if (!loginForm.password.trim()) {
    ElMessage.warning('请输入登录密码')
    return
  }

  submitting.value = true
  try {
    const user = await authStore.loginWithPassword(loginForm.username, loginForm.password)
    ElMessage.success(`登录成功，欢迎 ${user.name}！`)
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '工号或密码错误，请核对后重试')
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  window.addEventListener('message', onMessageListener)
  try {
    await authStore.initAuth()
  } catch (e) {
    // 免登异常由 authStore.lastAuthError 统一展示
  }

  // 如果已经在钉钉客户端环境
  if (authStore.isDingTalk) {
    const redirect = (route.query.redirect as string) || '/'
    if (authStore.user && authStore.token) {
      router.push(redirect)
    }
    return
  }

  // 外部浏览器：检查是否有 authCode 回调
  const authCode = (route.query.authCode || route.query.code) as string
  if (authCode) {
    await handleAuthCode(authCode)
    return
  }

  initDingTalkQR()
})

onUnmounted(() => {
  window.removeEventListener('message', onMessageListener)
})
</script>

<style scoped>
.login-wrapper {
  position: relative;
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: #0d1a2d;
  background-image: 
    radial-gradient(at 0% 0%, rgba(24, 144, 255, 0.2) 0px, transparent 50%),
    radial-gradient(at 100% 100%, rgba(82, 196, 26, 0.15) 0px, transparent 50%),
    radial-gradient(at 50% 50%, rgba(13, 26, 45, 0.9) 0px, transparent 100%);
  overflow: hidden;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
}

.login-bg-shapes .shape {
  position: absolute;
  filter: blur(80px);
  z-index: 0;
  border-radius: 50%;
  pointer-events: none;
}

.shape-1 {
  width: 500px;
  height: 500px;
  background: rgba(24, 144, 255, 0.12);
  top: -100px;
  left: -100px;
}

.shape-2 {
  width: 400px;
  height: 400px;
  background: rgba(82, 196, 26, 0.1);
  bottom: -100px;
  right: -100px;
}

.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  width: 1080px;
  min-height: 690px;
  background: rgba(255, 255, 255, 0.98);
  border-radius: 16px;
  box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
  overflow: hidden;
}

/* 左侧品牌面板 */
.brand-panel {
  width: 460px;
  background: linear-gradient(145deg, #001529 0%, #0a2744 100%);
  color: #fff;
  padding: 48px 42px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.brand-header {
  display: flex;
  align-items: center;
  gap: 16px;
}

.logo-box {
  width: 52px;
  height: 52px;
  background: linear-gradient(135deg, #1890ff, #096dd9);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 4px 12px rgba(24, 144, 255, 0.4);
}

.brand-title {
  font-size: 21px;
  font-weight: 700;
  margin: 0;
  letter-spacing: 0.5px;
}

.brand-subtitle {
  font-size: 12px;
  color: #8c8c8c;
  margin: 4px 0 0 0;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 26px;
  margin: 40px 0;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.feature-icon {
  font-size: 22px;
  margin-top: 2px;
}

.feature-title {
  font-size: 15px;
  font-weight: 600;
  color: #e6f7ff;
}

.feature-desc {
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 4px;
  line-height: 1.5;
}

.brand-footer {
  font-size: 11px;
  color: #595959;
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding-top: 16px;
}

/* 右侧认证卡片 */
.auth-card {
  flex: 1;
  padding: 24px 40px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.auth-header {
  margin-bottom: 12px;
}

.auth-header h2 {
  font-size: 22px;
  font-weight: 700;
  color: #1f1f1f;
  margin: 0;
}

.auth-header p {
  font-size: 13px;
  color: #8c8c8c;
  margin: 4px 0 0 0;
}

.login-tabs {
  margin-top: 2px;
}

/* 扫码登录区域 */
.qr-login-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 2px 0;
}

.qr-frame-box {
  background: #fff;
  padding: 4px;
  border: 1px solid #ebeef5;
  border-radius: 12px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
  display: flex;
  align-items: center;
  justify-content: center;
  width: 400px;
  height: 480px;
}

.qr-inner-container {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.dd-qr-iframe {
  width: 390px;
  height: 470px;
  border: none;
}

.qr-tips {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-top: 10px;
  font-size: 13px;
  color: #595959;
}

.qr-error-box {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.dt-client-tip {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 40px 0;
}

.dt-tip-title {
  font-size: 16px;
  font-weight: 600;
  color: #262626;
  margin-top: 14px;
}

.dt-tip-sub {
  font-size: 13px;
  color: #8c8c8c;
  margin-top: 6px;
}

.dt-error-msg {
  margin-top: 12px;
  width: 100%;
}

/* 账号密码登录区域 */
.pwd-login-box {
  padding: 10px 4px 0;
}

.pwd-tips {
  font-size: 12px;
  color: #8c8c8c;
  margin-bottom: 20px;
  background: #fafafa;
  padding: 8px 12px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}

.login-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  border-radius: 8px;
}

/* ============ 手机端适配（原页面为 1080px 固定宽，无任何 @media，手机上只能看到左侧品牌区、登录表单被挤出屏外） ============ */
@media (max-width: 768px) {
  .login-wrapper {
    padding: 0;
    align-items: stretch;
  }

  .login-container {
    width: 100%;
    min-height: 100vh;
    min-height: 100dvh;
    border-radius: 0;
    box-shadow: none;
    flex-direction: column;
  }

  /* 手机上隐藏左侧品牌展示区，只留登录卡片 */
  .brand-panel {
    display: none;
  }

  .auth-card {
    padding: 28px 20px 32px;
    justify-content: flex-start;
  }

  .auth-header h2 {
    font-size: 20px;
  }

  /* 扫码框改为流式宽度，不再固定 400px */
  .qr-frame-box {
    width: 100%;
    max-width: 340px;
    height: 430px;
  }

  .dd-qr-iframe {
    width: 100%;
    max-width: 330px;
    height: 420px;
  }
}
</style>