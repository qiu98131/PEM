<template>
  <div class="log-view-container">
    <!-- 顶部审计统计看板 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon bg-blue">
          <el-icon><Operation /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            今日操作总量
          </div>
          <div class="stat-value">
            {{ stats.today_oper_count }} <span class="stat-unit">次</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-green">
          <el-icon><CircleCheck /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            操作执行成功率
          </div>
          <div class="stat-value">
            {{ stats.today_oper_success_rate }} <span class="stat-unit">%</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-red">
          <el-icon><Warning /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            今日异常拦截/失败
          </div>
          <div class="stat-value text-danger">
            {{ stats.today_error_count }} <span class="stat-unit">次</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-purple">
          <el-icon><Timer /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            接口平均响应耗时
          </div>
          <div class="stat-value">
            {{ stats.avg_cost_time_ms }} <span class="stat-unit">ms</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-orange">
          <el-icon><User /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            今日登录与免登
          </div>
          <div class="stat-value">
            {{ stats.today_login_count }} <span class="stat-unit">人次</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 主体双 Tab 区域 -->
    <div class="main-log-card">
      <el-tabs
        v-model="activeTab"
        class="log-tabs"
        @tab-change="handleTabChange"
      >
        <!-- ==================== Tab 1: 业务操作日志 ==================== -->
        <el-tab-pane
          label="业务操作审计日志"
          name="operations"
        >
          <!-- 组合查询栏 -->
          <div class="filter-bar">
            <el-input
              v-model="operQuery.keyword"
              placeholder="搜索操作标题 / URL / 操作人 / IP..."
              prefix-icon="Search"
              clearable
              style="width: 280px"
              @keyup.enter="fetchOperations"
            />
            <el-select
              v-model="operQuery.module"
              placeholder="业务模块"
              clearable
              style="width: 140px"
              @change="fetchOperations"
            >
              <el-option
                label="全部模块"
                :value="undefined"
              />
              <el-option
                label="基础平台"
                value="基础平台"
              />
              <el-option
                label="PLM研发"
                value="PLM研发"
              />
              <el-option
                label="ERP计划"
                value="ERP计划"
              />
              <el-option
                label="MES车间"
                value="MES车间"
              />
              <el-option
                label="数据中心"
                value="数据中心"
              />
            </el-select>
            <el-select
              v-model="operQuery.business_type"
              placeholder="操作类型"
              clearable
              style="width: 130px"
              @change="fetchOperations"
            >
              <el-option
                label="全部类型"
                :value="undefined"
              />
              <el-option
                label="新增 (INSERT)"
                value="INSERT"
              />
              <el-option
                label="修改 (UPDATE)"
                value="UPDATE"
              />
              <el-option
                label="删除 (DELETE)"
                value="DELETE"
              />
              <el-option
                label="同步 (SYNC)"
                value="SYNC"
              />
              <el-option
                label="其他 (OTHER)"
                value="OTHER"
              />
            </el-select>
            <el-select
              v-model="operQuery.status"
              placeholder="状态"
              clearable
              style="width: 110px"
              @change="fetchOperations"
            >
              <el-option
                label="全部"
                :value="undefined"
              />
              <el-option
                label="成功"
                :value="1"
              />
              <el-option
                label="失败"
                :value="0"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="fetchOperations"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="resetOperQuery"
            >
              重置
            </el-button>
            <div class="spacer" />
            <el-button
              type="danger"
              plain
              icon="Delete"
              :disabled="selectedOperIds.length === 0"
              @click="handleBatchDeleteOper"
            >
              批量删除 ({{ selectedOperIds.length }})
            </el-button>
            <el-button
              type="danger"
              icon="DocumentDelete"
              @click="handleClearOper"
            >
              清空全部操作日志
            </el-button>
          </div>

          <!-- 操作日志表格 -->
          <el-table
            v-loading="operLoading"
            :data="operTableData"
            row-key="id"
            stripe
            border
            style="width: 100%"
            @selection-change="handleOperSelectionChange"
          >
            <el-table-column
              type="selection"
              width="50"
              align="center"
            />
            <el-table-column
              prop="id"
              label="ID"
              width="80"
              align="center"
            />
            <el-table-column
              prop="module"
              label="所属模块"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="getModuleTagType(row.module)">
                  {{ row.module }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="business_type"
              label="操作类型"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getBusinessTypeTag(row.business_type)"
                  effect="plain"
                >
                  {{ row.business_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="title"
              label="操作描述 / 动作"
              min-width="220"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <span class="action-title">{{ row.title }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="method"
              label="请求方式"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <span :class="['method-badge', row.method]">{{ row.method }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="request_url"
              label="请求 URL"
              min-width="180"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <code class="url-code">{{ row.request_url }}</code>
              </template>
            </el-table-column>
            <el-table-column
              prop="operator_name"
              label="操作人"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <span class="operator-badge">{{ row.operator_name || '系统' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="oper_ip"
              label="操作 IP"
              width="130"
              align="center"
            />
            <el-table-column
              prop="status"
              label="状态"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 1 ? 'success' : 'danger'"
                  effect="dark"
                >
                  {{ row.status === 1 ? '成功' : '失败' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="cost_time"
              label="耗时"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <span :class="['cost-time', row.cost_time > 1000 ? 'slow' : 'normal']">
                  {{ row.cost_time }} ms
                </span>
              </template>
            </el-table-column>
            <el-table-column
              prop="oper_time"
              label="操作时间"
              width="170"
              align="center"
            >
              <template #default="{ row }">
                {{ formatDateTime(row.oper_time || row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column
              label="详情"
              width="90"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  icon="View"
                  @click="handleViewOperDetail(row)"
                >
                  查看
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页 -->
          <div class="pagination-footer">
            <el-pagination
              v-model:current-page="operPagination.page"
              v-model:page-size="operPagination.size"
              :total="operPagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchOperations"
              @current-change="fetchOperations"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 2: 登录与安全日志 ==================== -->
        <el-tab-pane
          label="用户登录与免登日志"
          name="logins"
        >
          <!-- 登录日志查询栏 -->
          <div class="filter-bar">
            <el-input
              v-model="loginQuery.username"
              placeholder="搜索账号工号 / 姓名 / IP..."
              prefix-icon="Search"
              clearable
              style="width: 280px"
              @keyup.enter="fetchLogins"
            />
            <el-select
              v-model="loginQuery.login_type"
              placeholder="登录方式"
              clearable
              style="width: 160px"
              @change="fetchLogins"
            >
              <el-option
                label="全部方式"
                :value="undefined"
              />
              <el-option
                label="账号密码 (PASSWORD)"
                value="PASSWORD"
              />
              <el-option
                label="钉钉端内免登 (JSAPI)"
                value="DINGTALK_JSAPI"
              />
              <el-option
                label="钉钉扫码安全登录 (QR)"
                value="DINGTALK_QR"
              />
            </el-select>
            <el-select
              v-model="loginQuery.status"
              placeholder="登录状态"
              clearable
              style="width: 110px"
              @change="fetchLogins"
            >
              <el-option
                label="全部"
                :value="undefined"
              />
              <el-option
                label="成功"
                :value="1"
              />
              <el-option
                label="失败"
                :value="0"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="fetchLogins"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="resetLoginQuery"
            >
              重置
            </el-button>
            <div class="spacer" />
            <el-button
              type="danger"
              plain
              icon="Delete"
              :disabled="selectedLoginIds.length === 0"
              @click="handleBatchDeleteLogin"
            >
              批量删除 ({{ selectedLoginIds.length }})
            </el-button>
            <el-button
              type="danger"
              icon="DocumentDelete"
              @click="handleClearLogin"
            >
              清空全部登录日志
            </el-button>
          </div>

          <!-- 登录日志表格 -->
          <el-table
            v-loading="loginLoading"
            :data="loginTableData"
            row-key="id"
            stripe
            border
            style="width: 100%"
            @selection-change="handleLoginSelectionChange"
          >
            <el-table-column
              type="selection"
              width="50"
              align="center"
            />
            <el-table-column
              prop="id"
              label="ID"
              width="80"
              align="center"
            />
            <el-table-column
              prop="username"
              label="登录账号 / 工号"
              min-width="160"
            >
              <template #default="{ row }">
                <code>{{ row.username }}</code>
              </template>
            </el-table-column>
            <el-table-column
              prop="user_name"
              label="用户姓名"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <strong>{{ row.user_name || '-' }}</strong>
              </template>
            </el-table-column>
            <el-table-column
              prop="login_type"
              label="登录认证方式"
              width="180"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="getLoginTypeTag(row.login_type)">
                  {{ getLoginTypeName(row.login_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="ip_address"
              label="登录 IP 地址"
              width="140"
              align="center"
            />
            <el-table-column
              prop="browser"
              label="浏览器 / 终端"
              width="150"
              align="center"
              show-overflow-tooltip
            />
            <el-table-column
              prop="status"
              label="状态"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 1 ? 'success' : 'danger'"
                  effect="dark"
                >
                  {{ row.status === 1 ? '登录成功' : '验证失败' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="msg"
              label="反馈说明"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="login_time"
              label="登录时间"
              width="170"
              align="center"
            >
              <template #default="{ row }">
                {{ formatDateTime(row.login_time || row.created_at) }}
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页 -->
          <div class="pagination-footer">
            <el-pagination
              v-model:current-page="loginPagination.page"
              v-model:page-size="loginPagination.size"
              :total="loginPagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchLogins"
              @current-change="fetchLogins"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- ==================== 操作日志详情抽屉 ==================== -->
    <el-drawer
      v-model="detailDrawerVisible"
      title="业务操作审计日志详情"
      size="620px"
      destroy-on-close
    >
      <div
        v-if="currentOperLog"
        class="log-detail-content"
      >
        <el-descriptions
          :column="2"
          border
        >
          <el-descriptions-item label="日志 ID">
            {{ currentOperLog.id }}
          </el-descriptions-item>
          <el-descriptions-item label="所属模块">
            {{ currentOperLog.module }}
          </el-descriptions-item>
          <el-descriptions-item label="操作类型">
            {{ currentOperLog.business_type }}
          </el-descriptions-item>
          <el-descriptions-item label="执行耗时">
            <el-tag :type="currentOperLog.cost_time > 1000 ? 'danger' : 'success'">
              {{ currentOperLog.cost_time }} ms
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            label="操作人员"
            :span="2"
          >
            <strong>{{ currentOperLog.operator_name || '系统' }}</strong> (ID: {{ currentOperLog.operator_id || '-' }})
          </el-descriptions-item>
          <el-descriptions-item label="请求方式">
            {{ currentOperLog.method }}
          </el-descriptions-item>
          <el-descriptions-item label="操作 IP">
            {{ currentOperLog.oper_ip }}
          </el-descriptions-item>
          <el-descriptions-item
            label="请求 URL"
            :span="2"
          >
            <code>{{ currentOperLog.request_url }}</code>
          </el-descriptions-item>
          <el-descriptions-item
            label="操作时间"
            :span="2"
          >
            {{ formatDateTime(currentOperLog.oper_time || currentOperLog.created_at) }}
          </el-descriptions-item>
          <el-descriptions-item
            label="执行状态"
            :span="2"
          >
            <el-tag :type="currentOperLog.status === 1 ? 'success' : 'danger'">
              {{ currentOperLog.status === 1 ? '成功 (Success)' : '异常失败 (Error)' }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div
          v-if="currentOperLog.oper_param"
          class="json-section"
        >
          <div class="section-label">
            脱敏请求入参 (Request Param):
          </div>
          <pre class="json-code"><code>{{ formatJson(currentOperLog.oper_param) }}</code></pre>
        </div>

        <div
          v-if="currentOperLog.error_msg"
          class="json-section"
        >
          <div class="section-label text-danger">
            异常错误信息 (Error Message):
          </div>
          <div class="error-box">
            {{ currentOperLog.error_msg }}
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const activeTab = ref('operations')
const operLoading = ref(false)
const loginLoading = ref(false)

const stats = reactive({
  today_oper_count: 0,
  today_oper_success_rate: 100,
  today_error_count: 0,
  avg_cost_time_ms: 0,
  today_login_count: 0
})

// ==================== 操作日志 ====================
const operTableData = ref<any[]>([])
const selectedOperIds = ref<number[]>([])
const operQuery = reactive<any>({
  keyword: '',
  module: undefined,
  business_type: undefined,
  status: undefined
})
const operPagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

const detailDrawerVisible = ref(false)
const currentOperLog = ref<any>(null)

// ==================== 登录日志 ====================
const loginTableData = ref<any[]>([])
const selectedLoginIds = ref<number[]>([])
const loginQuery = reactive<any>({
  username: '',
  login_type: undefined,
  status: undefined
})
const loginPagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// ==================== 数据请求 ====================
const fetchStats = async () => {
  try {
    const res = await api.get('/logs/stats')
    if (res) Object.assign(stats, res)
  } catch (e) {}
}

const fetchOperations = async () => {
  operLoading.value = true
  try {
    const params = {
      page: operPagination.page,
      size: operPagination.size,
      ...operQuery
    }
    const res = await api.get('/logs/operations', { params })
    operTableData.value = res.items || []
    operPagination.total = res.total || 0
  } catch (e: any) {
    ElMessage.error('获取操作日志失败')
  } finally {
    operLoading.value = false
  }
}

const fetchLogins = async () => {
  loginLoading.value = true
  try {
    const params = {
      page: loginPagination.page,
      size: loginPagination.size,
      ...loginQuery
    }
    const res = await api.get('/logs/logins', { params })
    loginTableData.value = res.items || []
    loginPagination.total = res.total || 0
  } catch (e: any) {
    ElMessage.error('获取登录日志失败')
  } finally {
    loginLoading.value = false
  }
}

const handleTabChange = (tabName: string) => {
  if (tabName === 'operations') {
    fetchOperations()
  } else if (tabName === 'logins') {
    fetchLogins()
  }
  fetchStats()
}

const resetOperQuery = () => {
  operQuery.keyword = ''
  operQuery.module = undefined
  operQuery.business_type = undefined
  operQuery.status = undefined
  operPagination.page = 1
  fetchOperations()
}

const resetLoginQuery = () => {
  loginQuery.username = ''
  loginQuery.login_type = undefined
  loginQuery.status = undefined
  loginPagination.page = 1
  fetchLogins()
}

const handleOperSelectionChange = (selection: any[]) => {
  selectedOperIds.value = selection.map(item => item.id)
}

const handleLoginSelectionChange = (selection: any[]) => {
  selectedLoginIds.value = selection.map(item => item.id)
}

const handleViewOperDetail = (row: any) => {
  currentOperLog.value = row
  detailDrawerVisible.value = true
}

// 批量删除与清空
const handleBatchDeleteOper = async () => {
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedOperIds.value.length} 条操作日志吗？`, '提示', { type: 'warning' })
    await api.post('/logs/operations/batch-delete', { ids: selectedOperIds.value })
    ElMessage.success('操作日志批量删除成功')
    fetchOperations()
    fetchStats()
  } catch (e) {}
}

const handleClearOper = async () => {
  try {
    await ElMessageBox.confirm('确定要清空全部历史操作审计日志吗？此操作不可逆！', '高危操作警告', { type: 'error' })
    await api.delete('/logs/operations/clear')
    ElMessage.success('历史操作日志已全部清空')
    fetchOperations()
    fetchStats()
  } catch (e) {}
}

const handleBatchDeleteLogin = async () => {
  try {
    await ElMessageBox.confirm(`确定要删除选中的 ${selectedLoginIds.value.length} 条登录日志吗？`, '提示', { type: 'warning' })
    await api.post('/logs/logins/batch-delete', { ids: selectedLoginIds.value })
    ElMessage.success('登录日志批量删除成功')
    fetchLogins()
    fetchStats()
  } catch (e) {}
}

const handleClearLogin = async () => {
  try {
    await ElMessageBox.confirm('确定要清空全部历史登录日志吗？此操作不可逆！', '高危操作警告', { type: 'error' })
    await api.delete('/logs/logins/clear')
    ElMessage.success('历史登录日志已全部清空')
    fetchLogins()
    fetchStats()
  } catch (e) {}
}

// 格式化与样式辅助
const formatDateTime = (val: string) => {
  if (!val) return '-'
  return val.replace('T', ' ').substring(0, 19)
}

const formatJson = (val: string) => {
  try {
    const obj = JSON.parse(val)
    return JSON.stringify(obj, null, 2)
  } catch (e) {
    return val
  }
}

const getModuleTagType = (mod: string) => {
  if (mod === 'PLM研发') return 'primary'
  if (mod === 'ERP计划') return 'warning'
  if (mod === 'MES车间') return 'success'
  if (mod === '数据中心') return 'info'
  return 'default'
}

const getBusinessTypeTag = (type: string) => {
  if (type === 'INSERT') return 'success'
  if (type === 'UPDATE') return 'primary'
  if (type === 'DELETE') return 'danger'
  if (type === 'SYNC') return 'warning'
  return 'info'
}

const getLoginTypeTag = (type: string) => {
  if (type === 'DINGTALK_JSAPI') return 'success'
  if (type === 'DINGTALK_QR') return 'primary'
  return 'info'
}

const getLoginTypeName = (type: string) => {
  if (type === 'DINGTALK_JSAPI') return '钉钉端内免登'
  if (type === 'DINGTALK_QR') return '钉钉扫码登录'
  return '账号密码登录'
}

onMounted(() => {
  fetchStats()
  fetchOperations()
  fetchLogins()
})
</script>

<style scoped>
.log-view-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
}

/* 顶部指标卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 14px;
}

.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  border: 1px solid #ebeef5;
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: #fff;
}

.bg-blue { background: linear-gradient(135deg, #1890ff, #36cfc9); }
.bg-green { background: linear-gradient(135deg, #52c41a, #95de64); }
.bg-red { background: linear-gradient(135deg, #ff4d4f, #ff7875); }
.bg-purple { background: linear-gradient(135deg, #722ed1, #b37feb); }
.bg-orange { background: linear-gradient(135deg, #fa8c16, #ffd666); }

.stat-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.stat-title {
  font-size: 12px;
  color: #8c8c8c;
}

.stat-value {
  font-size: 20px;
  font-weight: 700;
  color: #262626;
}

.stat-unit {
  font-size: 12px;
  font-weight: normal;
  color: #8c8c8c;
  margin-left: 2px;
}

.text-danger {
  color: #ff4d4f !important;
}

/* 主体 Tab 卡片 */
.main-log-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px 20px;
  flex: 1;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.spacer {
  flex: 1;
}

.action-title {
  font-weight: 500;
  color: #262626;
}

.method-badge {
  font-weight: 700;
  font-size: 11px;
  padding: 2px 6px;
  border-radius: 4px;
}
.method-badge.POST { background: #e6f7ff; color: #1890ff; }
.method-badge.PUT { background: #f6ffed; color: #52c41a; }
.method-badge.DELETE { background: #fff1f0; color: #f5222d; }
.method-badge.GET { background: #f5f5f5; color: #595959; }

.url-code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 12px;
  color: #595959;
}

.operator-badge {
  font-weight: 500;
  color: #1890ff;
}

.cost-time.normal {
  color: #52c41a;
  font-weight: 500;
}
.cost-time.slow {
  color: #fa8c16;
  font-weight: 700;
}

.pagination-footer {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

/* 详情展示 */
.log-detail-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.json-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.section-label {
  font-size: 13px;
  font-weight: 600;
  color: #595959;
}

.json-code {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 14px;
  border-radius: 6px;
  font-family: Consolas, monospace;
  font-size: 12px;
  max-height: 240px;
  overflow-y: auto;
  margin: 0;
}

.error-box {
  background: #fff2f0;
  border: 1px solid #ffccc7;
  padding: 12px;
  border-radius: 6px;
  color: #cf1322;
  font-size: 13px;
  line-height: 1.4;
}
</style>
