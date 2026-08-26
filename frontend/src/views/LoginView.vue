<template>
  <div class="login-wrapper">
    <div class="login-bg-shapes">
      <div class="shape shape-1"></div>
      <div class="shape shape-2"></div>
    </div>

    <div class="login-container">
      <!-- 左侧品牌展示区 -->
      <div class="brand-panel">
        <div class="brand-header">
          <div class="logo-box">
            <el-icon :size="26"><Operation /></el-icon>
          </div>
          <div>
            <h1 class="brand-title">制造一体化管理平台</h1>
            <p class="brand-subtitle">PLM + ERP + MES 数字化工厂底座</p>
          </div>
        </div>

        <div class="feature-list">
          <div class="feature-item">
            <el-icon class="feature-icon" color="#67c23a"><CircleCheckFilled /></el-icon>
            <div>
              <div class="feature-title">厚平台 · 薄业务架构</div>
              <div class="feature-desc">参照 JNPF 经典底座设计，前后端模块松耦合</div>
            </div>
          </div>
          <div class="feature-item">
            <el-icon class="feature-icon" color="#409eff"><Connection /></el-icon>
            <div>
              <div class="feature-title">钉钉通讯录深度集成</div>
              <div class="feature-desc">支持端内 JSAPI 免登与外部网页官方扫码安全认证</div>
            </div>
          </div>
          <div class="feature-item">
            <el-icon class="feature-icon" color="#e6a23c"><Cpu /></el-icon>
            <div>
              <div class="feature-title">PLC 打压时序曲线采集</div>
              <div class="feature-desc">PostgreSQL JSONB 归档存储，保压跌落毫秒级分析</div>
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
          <p>请选择钉钉扫码登录或工程师快捷工号登录</p>
        </div>

        <el-tabs v-model="activeTab" class="login-tabs" stretch>
          <!-- Tab 1: 钉钉扫码登录 -->
          <el-tab-pane label="📱 钉钉扫码登录" name="dingtalk">
            <div class="qr-login-box">
              <div class="qr-frame-box">
                <div v-loading="qrLoading" id="dd_login_container" style="width: 280px; height: 280px; display: flex; align-items: center; justify-content: center;"></div>
              </div>

              <div v-if="qrError" class="qr-error-box">
                <el-alert :title="qrError" type="warning" show-icon :closable="false" />
                <el-button type="primary" size="small" style="margin-top: 10px;" @click="refreshQR">
                  <el-icon><Refresh /></el-icon> 刷新二维码
                </el-button>
              </div>

              <div v-else class="qr-tips">
                <span>请使用 <b style="color: #409eff;">手机钉钉</b> 扫描上方二维码登录</span>
                <span style="font-size: 11px; color: #909399; margin-top: 4px;">扫码后手机点击「确认授权」即可秒级进入</span>
              </div>
            </div>
          </el-tab-pane>

          <!-- Tab 2: 快捷工号登录 -->
          <el-tab-pane label="👤 快捷工号登录" name="quick">
            <div class="quick-login-box">
              <el-alert
                title="研发/调试免密模式：点击下方工位角色一键直接登录"
                type="info"
                show-icon
                :closable="false"
                style="margin-bottom: 16px;"
              />

              <div class="role-grid">
                <div
                  v-for="u in authStore.mockUsers"
                  :key="u.username"
                  class="role-card"
                  :class="{ 'active': selectedUser?.username === u.username }"
                  @click="selectUser(u)"
                >
                  <div class="role-name">{{ u.name }}</div>
                  <el-tag size="small" type="primary" effect="plain" class="role-badge">{{ u.department }}</el-tag>
                </div>
              </div>

              <el-button
                type="primary"
                size="large"
                class="login-btn"
                :loading="submitting"
                @click="handleQuickLogin"
              >
                进入制造管理系统
              </el-button>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const activeTab = ref('dingtalk')
const qrLoading = ref(true)
const qrError = ref<string | null>(null)
const submitting = ref(false)
const selectedUser = ref<any>(null)
const dtConfig = ref<{ app_key: string; corp_id: string }>({ app_key: '', corp_id: '' })

// 1. 初始化钉钉扫码组件
const initDingTalkQR = async () => {
  qrLoading.value = true
  qrError.value = null

  try {
    const statusRes = await api.get('/dingtalk/status')
    dtConfig.value = statusRes

    if (!statusRes.app_key || statusRes.app_key === 'ding_app_key_placeholder') {
      qrError.value = '系统尚未配置钉钉 AppKey'
      qrLoading.value = false
      return
    }

    await nextTick()

    const redirectUri = window.location.origin + '/login'

    // 检查是否有 DTFrameLogin SDK
    if (typeof (window as any).DTFrameLogin === 'function') {
      (window as any).DTFrameLogin(
        {
          id: 'dd_login_container',
          width: 280,
          height: 280
        },
        {
          redirect_uri: encodeURIComponent(redirectUri),
          client_id: statusRes.app_key,
          scope: 'openid',
          response_type: 'code',
          prompt: 'consent'
        },
        async (loginResult: any) => {
          console.log('扫码授权结果:', loginResult)
          if (loginResult && loginResult.authCode) {
            await handleAuthCode(loginResult.authCode)
          }
        },
        (errorMsg: string) => {
          console.warn('DTFrameLogin 提示:', errorMsg)
          qrError.value = errorMsg ? `钉钉提示: ${errorMsg}` : '扫码组件加载异常'
        }
      )
      qrLoading.value = false
    } else {
      qrError.value = '钉钉扫码 SDK 未能加载，请刷新页面。'
      qrLoading.value = false
    }
  } catch (err: any) {
    console.error('初始化扫码组件异常:', err)
    qrError.value = '网络请求异常，请切换至快捷工号登录'
    qrLoading.value = false
  }
}

// 2. 授权码换取 Token 并登录
const handleAuthCode = async (authCode: string) => {
  try {
    ElMessage.info('钉钉身份校验中...')
    const user = await authStore.loginWithAuthCode(authCode)
    ElMessage.success(`欢迎回来，${user.name}！`)
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } catch (err: any) {
    ElMessage.error('钉钉登录失败: ' + (err.response?.data?.detail || err.message))
  }
}

const refreshQR = () => {
  const container = document.getElementById('dd_login_container')
  if (container) container.innerHTML = ''
  initDingTalkQR()
}

const selectUser = (u: any) => {
  selectedUser.value = u
}

const handleQuickLogin = async () => {
  if (!selectedUser.value && authStore.mockUsers.length > 0) {
    selectedUser.value = authStore.mockUsers[0]
  }
  if (!selectedUser.value) return

  submitting.value = true
  try {
    authStore.loginAsMock(selectedUser.value)
    ElMessage.success(`已登录为: ${selectedUser.value.name}`)
    const redirect = (route.query.redirect as string) || '/'
    router.push(redirect)
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  await authStore.initAuth()

  if (authStore.isDingTalk && authStore.user) {
    router.push('/')
    return
  }

  if (authStore.mockUsers.length > 0) {
    selectedUser.value = authStore.mockUsers[0]
  }

  const authCode = (route.query.authCode || route.query.code) as string
  if (authCode) {
    await handleAuthCode(authCode)
    return
  }

  initDingTalkQR()
})
</script>

<style scoped>
.login-wrapper {
  position: relative;
  min-height: 100vh;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #0a192f 0%, #172a45 50%, #0a192f 100%);
  overflow: hidden;
  padding: 20px;
}

.login-bg-shapes {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 0;
}

.shape {
  position: absolute;
  border-radius: 50%;
  filter: blur(90px);
  opacity: 0.3;
}

.shape-1 {
  width: 500px;
  height: 500px;
  background: #1890ff;
  top: -100px;
  right: -100px;
}

.shape-2 {
  width: 450px;
  height: 450px;
  background: #52c41a;
  bottom: -120px;
  left: -120px;
}

.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  max-width: 920px;
  width: 100%;
  background: #fff;
  border-radius: 12px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.45);
  overflow: hidden;
}

.brand-panel {
  flex: 1.1;
  background: linear-gradient(145deg, #0d2137, #1b3a4b, #0d2137);
  color: #fff;
  padding: 40px 32px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.brand-header {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 24px;
}

.logo-box {
  width: 44px;
  height: 44px;
  background: #409eff;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 4px 12px rgba(64, 158, 255, 0.4);
}

.brand-title {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: #fff;
}

.brand-subtitle {
  margin: 4px 0 0 0;
  font-size: 12px;
  color: #a0cfff;
}

.feature-list {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.feature-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.feature-icon {
  font-size: 20px;
  margin-top: 2px;
}

.feature-title {
  font-size: 14px;
  font-weight: 600;
  color: #e4e7ed;
}

.feature-desc {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.brand-footer {
  font-size: 12px;
  color: #909399;
  border-top: 1px solid rgba(255, 255, 255, 0.1);
  padding-top: 14px;
  margin-top: 20px;
}

.auth-card {
  flex: 1;
  padding: 36px 32px;
  display: flex;
  flex-direction: column;
  background: #fff;
}

.auth-header {
  text-align: center;
  margin-bottom: 20px;
}

.auth-header h2 {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
  margin: 0;
}

.auth-header p {
  font-size: 13px;
  color: #909399;
  margin: 4px 0 0 0;
}

.qr-login-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 6px 0;
}

.qr-frame-box {
  width: 280px;
  height: 280px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.qr-tips {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  align-items: center;
  font-size: 13px;
  color: #606266;
}

.quick-login-box {
  padding: 6px 0;
}

.role-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 16px;
}

.role-card {
  border: 1.5px solid #dcdfe6;
  border-radius: 8px;
  padding: 10px 8px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s ease;
}

.role-card:hover {
  border-color: #a0cfff;
  background: #ecf5ff;
}

.role-card.active {
  border-color: #409eff;
  background: #ecf5ff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.2);
}

.role-name {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.login-btn {
  width: 100%;
  font-size: 15px;
  font-weight: 600;
  height: 42px;
}

@media (max-width: 768px) {
  .login-container {
    flex-direction: column;
  }
  .brand-panel {
    display: none;
  }
  .auth-card {
    padding: 24px 16px;
  }
}
</style>