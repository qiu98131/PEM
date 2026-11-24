<template>
  <div class="asm-remote-page">
    <!-- 高压设备五大安全红线提示 -->
    <el-alert
      type="error"
      show-icon
      :closable="false"
      style="margin-bottom: 12px;"
    >
      <template #title>
        超高压水压设备远程运维五大安全红线：默认只读观测 · 严禁远程启泵/升压/泄压/调阀 · 更新包只暂存待停机卸压后人工应用 · 一机一密防重放 · 涉密断网设备请导出离线诊断包上传解析
      </template>
    </el-alert>

    <!-- 1. 设备远程监控态势矩阵 -->
    <el-card shadow="never">
      <template #header>
        <div class="toolbar">
          <div class="left-filters">
            <el-input
              v-model="keyword"
              placeholder="搜索序列号 / 设备名 / 客户 / device_key..."
              clearable
              style="width: 280px;"
              @keyup.enter="loadAll"
            />
            <el-select
              v-model="onlineFilter"
              placeholder="在线状态"
              clearable
              style="width: 130px;"
              @change="loadAll"
            >
              <el-option
                label="在线"
                value="ONLINE"
              />
              <el-option
                label="离线"
                value="OFFLINE"
              />
              <el-option
                label="已吊销"
                value="DISABLED"
              />
            </el-select>
            <el-button
              type="primary"
              @click="loadAll"
            >
              刷新态势
            </el-button>
          </div>

          <div class="right-actions">
            <el-button
              type="warning"
              plain
              @click="cmdCheckVisible = true"
            >
              安全红线指令校验
            </el-button>
            <el-button
              type="success"
              @click="offlineDialogVisible = true"
            >
              导入涉密离线诊断包 (.zip)
            </el-button>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="devices"
        border
        stripe
      >
        <el-table-column
          prop="serial_no"
          label="设备出厂编号 (SN)"
          width="175"
        />
        <el-table-column
          prop="asset_name"
          label="设备名称"
          min-width="160"
          show-overflow-tooltip
        />
        <el-table-column
          prop="customer_name"
          label="客户名称"
          min-width="140"
          show-overflow-tooltip
        />
        <el-table-column
          label="单机环境 (OS/DB)"
          width="155"
        >
          <template #default="{ row }">
            <el-tag size="small">
              {{ row.control_os || 'WINDOWS' }}
            </el-tag>
            <el-tag
              size="small"
              type="info"
              style="margin-left: 4px;"
            >
              {{ row.local_db_type || 'MYSQL' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="running_hours"
          label="累计工时(h)"
          width="105"
        />
        <el-table-column
          prop="online_status"
          label="在线状态"
          width="100"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.online_status === 'ONLINE' ? 'success' : row.online_status === 'DISABLED' ? 'danger' : 'info'"
            >
              {{ row.online_status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="last_heartbeat_at"
          label="最近心跳"
          width="165"
        />
        <el-table-column
          label="密钥管理"
          width="175"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click="openSecretDialog(row)"
            >
              签发/轮换密钥
            </el-button>
            <el-button
              v-if="row.remote_enabled"
              type="danger"
              link
              size="small"
              @click="handleRevoke(row.id)"
            >
              吊销
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 2. 遥测报警与离线诊断包列表 -->
    <el-card
      shadow="never"
      style="margin-top: 14px;"
    >
      <template #header>
        <span style="font-weight: 600;">遥测报警、保压曲线与离线诊断包归档</span>
      </template>

      <el-table
        :data="events"
        border
        stripe
        size="small"
      >
        <el-table-column
          prop="serial_no"
          label="设备 SN"
          width="175"
        />
        <el-table-column
          prop="ingest_channel"
          label="来源通道"
          width="130"
        />
        <el-table-column
          prop="event_type"
          label="事件类型"
          width="150"
        />
        <el-table-column
          prop="severity"
          label="级别"
          width="95"
        />
        <el-table-column
          prop="alarm_message"
          label="告警/诊断摘要"
          min-width="220"
          show-overflow-tooltip
        />
        <el-table-column
          prop="running_hours_snapshot"
          label="工时快照"
          width="95"
        />
        <el-table-column
          prop="occurred_at"
          label="时间"
          width="165"
        />
        <el-table-column
          label="操作"
          width="180"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click="openEventCurve(row)"
            >
              查看曲线/日志
            </el-button>
            <el-button
              v-if="!row.linked_ticket_id"
              type="danger"
              link
              size="small"
              @click="handleCreateTicket(row.id)"
            >
              转工单
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 一机一密签发弹窗 -->
    <el-dialog
      v-model="secretDialogVisible"
      title="签发 / 轮换设备一机一密接入凭证"
      width="560px"
    >
      <el-form
        :model="secretForm"
        label-width="120px"
      >
        <el-form-item label="控制端形态">
          <el-select
            v-model="secretForm.control_mode"
            style="width: 100%;"
          >
            <el-option
              label="Python 桌面端"
              value="PYTHON_DESKTOP"
            />
            <el-option
              label="单机 Web 控制端"
              value="WEB_APP"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="操作系统">
          <el-select
            v-model="secretForm.control_os"
            style="width: 100%;"
          >
            <el-option
              label="Windows"
              value="WINDOWS"
            />
            <el-option
              label="Ubuntu"
              value="UBUNTU"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="本地数据库">
          <el-select
            v-model="secretForm.local_db_type"
            style="width: 100%;"
          >
            <el-option
              label="MySQL (当前)"
              value="MYSQL"
            />
            <el-option
              label="PostgreSQL (后期切换)"
              value="POSTGRESQL"
            />
          </el-select>
        </el-form-item>
      </el-form>

      <div
        v-if="issuedCredential"
        class="issued-box"
      >
        <el-alert
          type="warning"
          :closable="false"
          title="密钥仅展示一次，请立即复制到设备端 backend/scripts/device_agent/config.ini"
        />
        <el-input
          :model-value="issuedCredential.config_ini_snippet"
          type="textarea"
          :rows="9"
          readonly
          style="margin-top: 8px; font-family: monospace;"
        />
      </div>

      <template #footer>
        <el-button @click="secretDialogVisible = false">
          关闭
        </el-button>
        <el-button
          type="primary"
          @click="confirmIssueSecret"
        >
          生成并签发密钥
        </el-button>
      </template>
    </el-dialog>

    <!-- 离线诊断包上传弹窗 -->
    <el-dialog
      v-model="offlineDialogVisible"
      title="上传涉密 / 断网设备离线诊断包 (.zip)"
      width="480px"
    >
      <el-form label-width="115px">
        <el-form-item label="目标设备(选填)">
          <el-select
            v-model="offlineAssetId"
            clearable
            filterable
            placeholder="留空则按 manifest.json 自动匹配 SN"
            style="width: 100%;"
          >
            <el-option
              v-for="d in devices"
              :key="d.id"
              :label="`${d.serial_no} | ${d.asset_name}`"
              :value="d.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="选择 .zip 诊断包">
          <input
            type="file"
            accept=".zip"
            @change="onFileSelected"
          >
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="offlineDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitOfflineImport"
        >
          校验SHA-256并导入
        </el-button>
      </template>
    </el-dialog>

    <!-- 安全红线自检弹窗 -->
    <el-dialog
      v-model="cmdCheckVisible"
      title="高压设备远程指令安全红线白名单验证"
      width="460px"
    >
      <el-form label-width="110px">
        <el-form-item label="选择设备">
          <el-select
            v-model="cmdDeviceId"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="d in devices"
              :key="d.id"
              :label="d.serial_no"
              :value="d.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="测试指令码">
          <el-input
            v-model="cmdCode"
            placeholder="如 FETCH_SENSOR_STATUS 或 START_PUMP"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cmdCheckVisible = false">
          关闭
        </el-button>
        <el-button
          type="primary"
          @click="runCmdValidate"
        >
          执行校验
        </el-button>
      </template>
    </el-dialog>

    <!-- 曲线与日志弹窗 -->
    <el-dialog
      v-model="curveDialogVisible"
      :title="`设备遥测详情 - ${currentEvent?.serial_no || ''}`"
      width="700px"
    >
      <div
        ref="eventCurveRef"
        style="height: 280px; width: 100%;"
      />
      <h4 style="margin: 12px 0 6px;">
        设备端日志摘要
      </h4>
      <pre class="log-pre">{{ (currentEvent?.payload_json?.recent_error_logs || ['暂无日志']).join('\n') }}</pre>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { asmApi } from '@/api/asm'

const router = useRouter()
const loading = ref(false)
const keyword = ref('')
const onlineFilter = ref('')
const devices = ref<any[]>([])
const events = ref<any[]>([])

const secretDialogVisible = ref(false)
const secretAssetId = ref<number | undefined>(undefined)
const secretForm = ref({
  control_mode: 'PYTHON_DESKTOP',
  control_os: 'WINDOWS',
  local_db_type: 'MYSQL'
})
const issuedCredential = ref<any>(null)

const offlineDialogVisible = ref(false)
const offlineAssetId = ref<number | undefined>(undefined)
const offlineFile = ref<File | null>(null)

const cmdCheckVisible = ref(false)
const cmdDeviceId = ref<number | undefined>(undefined)
const cmdCode = ref('FETCH_SENSOR_STATUS')

const curveDialogVisible = ref(false)
const currentEvent = ref<any>(null)
const eventCurveRef = ref<HTMLElement | null>(null)
let eventChart: echarts.ECharts | null = null

const loadAll = async () => {
  loading.value = true
  try {
    const [devList, evPage] = await Promise.all([
      asmApi.listRemoteDevices({
        keyword: keyword.value || undefined,
        online_status: onlineFilter.value || undefined
      }),
      asmApi.listRemoteEvents({ page: 1, size: 30 })
    ])
    devices.value = devList || []
    events.value = evPage.items || []
    if (!cmdDeviceId.value && devices.value.length > 0) {
      cmdDeviceId.value = devices.value[0].id
    }
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '加载远程运维数据失败')
  } finally {
    loading.value = false
  }
}

const openSecretDialog = (row: any) => {
  secretAssetId.value = row.id
  secretForm.value = {
    control_mode: row.control_mode || 'PYTHON_DESKTOP',
    control_os: row.control_os || 'WINDOWS',
    local_db_type: row.local_db_type || 'MYSQL'
  }
  issuedCredential.value = null
  secretDialogVisible.value = true
}

const confirmIssueSecret = async () => {
  if (!secretAssetId.value) return
  try {
    issuedCredential.value = await asmApi.issueDeviceSecret(secretAssetId.value, secretForm.value)
    ElMessage.success('设备一机一密凭证已签发')
    loadAll()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '签发失败')
  }
}

const handleRevoke = async (assetId: number) => {
  try {
    await asmApi.revokeDeviceSecret(assetId)
    ElMessage.success('已吊销该设备远程接入凭证')
    loadAll()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '吊销失败')
  }
}

const onFileSelected = (e: Event) => {
  const input = e.target as HTMLInputElement
  offlineFile.value = input.files && input.files[0] ? input.files[0] : null
}

const submitOfflineImport = async () => {
  if (!offlineFile.value) {
    ElMessage.warning('请选择 .zip 离线诊断包文件')
    return
  }
  try {
    await asmApi.importOfflinePackage(offlineFile.value, {
      asset_id: offlineAssetId.value
    })
    ElMessage.success('离线诊断包 SHA-256 校验通过并已导入')
    offlineDialogVisible.value = false
    offlineFile.value = null
    loadAll()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '离线包导入失败')
  }
}

const runCmdValidate = async () => {
  if (!cmdDeviceId.value || !cmdCode.value) return
  try {
    const res = await asmApi.validateRemoteCommand(cmdDeviceId.value, cmdCode.value)
    ElMessage.success(`白名单放行：${res.command_code}`)
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '命令被安全红线拦截')
  }
}

const openEventCurve = async (row: any) => {
  currentEvent.value = row
  curveDialogVisible.value = true
  await nextTick()
  if (eventCurveRef.value) {
    if (!eventChart) eventChart = echarts.init(eventCurveRef.value)
    const pts = (row.payload_json?.curve_data || []).map((pt: any) => [pt.t ?? 0, pt.p ?? 0])
    eventChart.setOption({
      tooltip: { trigger: 'axis' },
      xAxis: { type: 'value', name: '时间(s)' },
      yAxis: { type: 'value', name: '压力(MPa)' },
      series: [{ name: '打压曲线', type: 'line', smooth: true, data: pts }]
    })
  }
}

const handleCreateTicket = async (eventId: number) => {
  try {
    const ticket = await asmApi.createTicketFromEvent(eventId)
    ElMessage.success(`已派生售后工单 ${ticket.ticket_no}`)
    router.push(`/asm/tickets?ticket_id=${ticket.id}`)
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '转工单失败')
  }
}

onMounted(() => {
  loadAll()
})

onUnmounted(() => {
  eventChart?.dispose()
})
</script>

<style scoped>
.asm-remote-page {
  padding: 4px;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.left-filters,
.right-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.log-pre {
  background: #0f172a;
  color: #e2e8f0;
  padding: 10px;
  border-radius: 6px;
  max-height: 180px;
  overflow: auto;
  font-size: 12px;
}
</style>
