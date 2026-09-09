<template>
  <div class="settings-page">
    <el-tabs
      type="border-card"
      class="settings-tabs"
    >
      <!-- 1. 钉钉企业通讯录与免登配置 -->
      <el-tab-pane label="📱 钉钉企业应用对接">
        <el-alert
          title="配置钉钉自建微应用凭证，实现通讯录同步、工作通知推送与手机扫码免登。"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 20px;"
        />

        <el-form
          :model="config"
          label-width="140px"
          style="max-width: 680px;"
        >
          <el-form-item label="企业 CorpId">
            <el-input
              v-model="config.corp_id"
              placeholder="钉钉后台开发信息中的 CorpId"
            />
          </el-form-item>
          <el-form-item label="应用 AppKey (ClientId)">
            <el-input
              v-model="config.app_key"
              placeholder="钉钉后台凭证中的 AppKey"
            />
          </el-form-item>
          <el-form-item label="应用 AppSecret">
            <el-input
              v-model="config.app_secret"
              type="password"
              show-password
              placeholder="钉钉后台凭证中的 AppSecret"
            />
          </el-form-item>
          <el-form-item label="微应用 AgentId">
            <el-input
              v-model="config.agent_id"
              placeholder="工作通知必填的 AgentId"
            />
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              :loading="saving"
              @click="saveConfig"
            >
              <el-icon><Check /></el-icon> 保存配置
            </el-button>
            <el-button
              type="success"
              :loading="testing"
              @click="testConnection"
            >
              <el-icon><Connection /></el-icon> 测试连通性与 Token
            </el-button>
          </el-form-item>
        </el-form>

        <!-- 连通性测试结果 -->
        <div
          v-if="testResult"
          class="test-result-box"
        >
          <el-divider content-position="left">
            连通性诊断结果
          </el-divider>
          <el-alert
            :title="testResult.status === 'ok' ? '钉钉 API 连通成功！Access Token 正常获取' : '连通失败'"
            :type="testResult.status === 'ok' ? 'success' : 'error'"
            show-icon
            :closable="false"
          >
            <template #default>
              <div style="margin-top: 8px; font-family: monospace; font-size: 12px;">
                {{ testResult.msg }}
              </div>
            </template>
          </el-alert>
        </div>
      </el-tab-pane>

      <!-- 2. 企业组织与员工档案 -->
      <el-tab-pane label="👥 企业员工与权限 (PostgreSQL)">
        <el-table
          v-loading="loadingUsers"
          :data="users"
          stripe
          border
          style="width: 100%;"
        >
          <el-table-column
            prop="id"
            label="ID"
            width="70"
            align="center"
          />
          <el-table-column
            prop="name"
            label="姓名"
            width="160"
          >
            <template #default="{ row }">
              <span style="font-weight: 600;">{{ row.name }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="username"
            label="工号 / 登录名"
            width="160"
          />
          <el-table-column
            prop="department"
            label="所属部门 / 职位"
            min-width="180"
          />
          <el-table-column
            prop="role"
            label="系统角色"
            width="130"
            align="center"
          >
            <template #default="{ row }">
              <el-tag :type="getRoleTag(row.role)">
                {{ row.role }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="dingtalk_userid"
            label="钉钉 UserID"
            min-width="180"
          >
            <template #default="{ row }">
              <span style="color: #67c23a; font-family: monospace;">{{ row.dingtalk_userid || '-' }}</span>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const config = ref({
  corp_id: '',
  app_key: '',
  app_secret: '',
  agent_id: ''
})

const users = ref<any[]>([])
const saving = ref(false)
const testing = ref(false)
const loadingUsers = ref(false)
const testResult = ref<any>(null)

const getRoleTag = (role: string) => {
  const map: Record<string, string> = {
    ADMIN: 'danger',
    ENGINEER: 'primary',
    OPERATOR: 'success',
    QC: 'warning'
  }
  return map[role] || 'info'
}

const fetchConfig = async () => {
  try {
    const res = await api.get('/dingtalk/status')
    if (res) {
      config.value = {
        corp_id: res.corp_id || '',
        app_key: res.app_key || '',
        app_secret: res.app_secret || '',
        agent_id: res.agent_id || ''
      }
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchUsers = async () => {
  loadingUsers.value = true
  try {
    const res = await api.get('/users')
    users.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingUsers.value = false
  }
}

const saveConfig = async () => {
  saving.value = true
  try {
    await api.post('/dingtalk/config', config.value)
    ElMessage.success('钉钉配置已保存到系统！')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    saving.value = false
  }
}

const testConnection = async () => {
  testing.value = true
  testResult.value = null
  try {
    const res = await api.post('/dingtalk/test-token')
    testResult.value = { status: 'ok', msg: `获取 Token 成功: ${res.token_preview || 'Token 有效'}` }
    ElMessage.success('钉钉 API 连通性测试通过！')
  } catch (e: any) {
    testResult.value = { status: 'error', msg: e.response?.data?.detail || e.message }
    ElMessage.error('连通失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    testing.value = false
  }
}

onMounted(() => {
  fetchConfig()
  fetchUsers()
})
</script>

<style scoped>
.settings-page {
  display: flex;
  flex-direction: column;
}

.settings-tabs {
  border-radius: 8px;
}

.test-result-box {
  margin-top: 20px;
  max-width: 680px;
}
</style>