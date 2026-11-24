<template>
  <div class="asm-dashboard-page">
    <!-- 1. 顶部 KPI 概览 -->
    <el-row
      :gutter="14"
      class="kpi-row"
    >
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card"
        >
          <div class="kpi-label">
            在役设备档案
          </div>
          <div class="kpi-val text-primary">
            {{ summary.total_assets || 0 }} <small>台</small>
          </div>
          <div class="kpi-sub">
            已开通远程 {{ summary.remote_enabled_count || 0 }} 台
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card"
        >
          <div class="kpi-label">
            在线受控设备
          </div>
          <div class="kpi-val text-success">
            {{ summary.online_devices || 0 }} <small>台</small>
          </div>
          <div class="kpi-sub">
            Windows 单机心跳在线
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card"
        >
          <div class="kpi-label">
            待闭环售后工单
          </div>
          <div class="kpi-val text-warning">
            {{ summary.open_tickets || 0 }} <small>单</small>
          </div>
          <div class="kpi-sub">
            SR-YYMM-NNN 处置中
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card"
        >
          <div class="kpi-label">
            待终验收 SAT
          </div>
          <div class="kpi-val text-info">
            {{ summary.pending_sat || 0 }} <small>台</small>
          </div>
          <div class="kpi-sub">
            验收后锁算双限质保
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card"
        >
          <div class="kpi-label">
            未转单高危告警
          </div>
          <div class="kpi-val text-danger">
            {{ summary.unlinked_high_alarms || 0 }} <small>条</small>
          </div>
          <div class="kpi-sub">
            建议一键转 SR 工单
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="8"
        :md="4"
      >
        <el-card
          shadow="hover"
          class="kpi-card quick-card"
        >
          <div class="kpi-label">
            快捷工作入口
          </div>
          <div class="quick-actions">
            <el-button
              type="primary"
              size="small"
              @click="router.push('/asm/tickets')"
            >
              售后工单
            </el-button>
            <el-button
              type="success"
              size="small"
              plain
              @click="router.push('/asm/remote')"
            >
              远程运维
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 2. 图表分析区 -->
    <el-row
      :gutter="14"
      style="margin-top: 14px;"
    >
      <el-col
        :xs="24"
        :md="12"
      >
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>出厂设备双限质保分布 (SAT+12月 / 发货+18月)</span>
              <el-button
                link
                type="primary"
                @click="router.push('/asm/installations')"
              >
                前往安调验收 →
              </el-button>
            </div>
          </template>
          <div
            ref="warrantyChartRef"
            class="chart-box"
          />
        </el-card>
      </el-col>

      <el-col
        :xs="24"
        :md="12"
      >
        <el-card shadow="never">
          <template #header>
            <div class="card-header">
              <span>水压设备故障域分布统计</span>
              <el-button
                link
                type="primary"
                @click="router.push('/asm/tickets')"
              >
                查看工单台账 →
              </el-button>
            </div>
          </template>
          <div
            ref="faultChartRef"
            class="chart-box"
          />
        </el-card>
      </el-col>
    </el-row>

    <!-- 3. 近期远程报警与离线诊断包 -->
    <el-card
      shadow="never"
      style="margin-top: 14px;"
    >
      <template #header>
        <div class="card-header">
          <span>近期设备遥测报警与离线诊断包动态</span>
          <el-button
            size="small"
            @click="loadDashboard"
          >
            刷新
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="summary.recent_events || []"
        border
        stripe
        size="small"
      >
        <el-table-column
          prop="serial_no"
          label="设备出厂编号 (SN)"
          width="180"
        />
        <el-table-column
          prop="ingest_channel"
          label="接入通道"
          width="140"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.ingest_channel === 'ONLINE_AGENT' ? 'success' : 'warning'"
            >
              {{ row.ingest_channel === 'ONLINE_AGENT' ? '在线 Agent' : '离线诊断包' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="severity"
          label="级别"
          width="100"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.severity === 'CRITICAL' || row.severity === 'HIGH' ? 'danger' : 'info'"
            >
              {{ row.severity }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="alarm_code"
          label="告警代码"
          width="130"
        />
        <el-table-column
          prop="alarm_message"
          label="事件与异常摘要"
          min-width="240"
          show-overflow-tooltip
        />
        <el-table-column
          prop="occurred_at"
          label="发生时间"
          width="170"
        />
        <el-table-column
          label="工单协同"
          width="150"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.linked_ticket_id"
              type="primary"
              link
              size="small"
              @click="router.push(`/asm/tickets?ticket_id=${row.linked_ticket_id}`)"
            >
              查看工单 #{{ row.linked_ticket_id }}
            </el-button>
            <el-button
              v-else
              type="danger"
              link
              size="small"
              @click="handleConvertEvent(row.id)"
            >
              一键转报修工单
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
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
const summary = ref<any>({})

const warrantyChartRef = ref<HTMLElement | null>(null)
const faultChartRef = ref<HTMLElement | null>(null)
let warrantyChart: echarts.ECharts | null = null
let faultChart: echarts.ECharts | null = null

const WARRANTY_LABEL_MAP: Record<string, string> = {
  PRE_ACTIVATED: '待验收暂估(18M)',
  IN_WARRANTY: '保内正常运行',
  EXPIRING_SOON: '60天内即将过保',
  OUT_OF_WARRANTY: '已过保(转P号收费)'
}

const FAULT_LABEL_MAP: Record<string, string> = {
  HYDRAULIC_END: '液力端(密封/阀组)',
  POWER_END: '动力端(曲轴/油温)',
  PIPING_FITTING: '高压管路与接头',
  PLC_CONTROL: '电气PLC与测控',
  SITE_CONDITION: '现场工况与操作'
}

const renderCharts = () => {
  if (warrantyChartRef.value) {
    if (!warrantyChart) warrantyChart = echarts.init(warrantyChartRef.value)
    const wDist = summary.value.warranty_distribution || {}
    const pieData = Object.keys(wDist).map((k) => ({
      name: WARRANTY_LABEL_MAP[k] || k,
      value: wDist[k]
    }))
    warrantyChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: 0 },
      series: [
        {
          type: 'pie',
          radius: ['42%', '70%'],
          data: pieData.length ? pieData : [{ name: '暂无设备', value: 0 }]
        }
      ]
    })
  }

  if (faultChartRef.value) {
    if (!faultChart) faultChart = echarts.init(faultChartRef.value)
    const fDist = summary.value.fault_distribution || []
    faultChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: 45, right: 20, top: 20, bottom: 35 },
      xAxis: {
        type: 'category',
        data: fDist.map((i: any) => FAULT_LABEL_MAP[i.category] || i.category)
      },
      yAxis: { type: 'value', minInterval: 1 },
      series: [
        {
          type: 'bar',
          barWidth: 32,
          data: fDist.map((i: any) => i.count),
          itemStyle: { color: '#409eff', borderRadius: [4, 4, 0, 0] }
        }
      ]
    })
  }
}

const loadDashboard = async () => {
  loading.value = true
  try {
    summary.value = await asmApi.getDashboard()
    await nextTick()
    renderCharts()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '加载售后驾驶舱失败')
  } finally {
    loading.value = false
  }
}

const handleConvertEvent = async (eventId: number) => {
  try {
    const ticket = await asmApi.createTicketFromEvent(eventId)
    ElMessage.success(`已生成售后工单 ${ticket.ticket_no}`)
    router.push(`/asm/tickets?ticket_id=${ticket.id}`)
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '转工单失败')
  }
}

const handleResize = () => {
  warrantyChart?.resize()
  faultChart?.resize()
}

onMounted(() => {
  loadDashboard()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  warrantyChart?.dispose()
  faultChart?.dispose()
})
</script>

<style scoped>
.asm-dashboard-page {
  padding: 4px;
}
.kpi-card {
  min-height: 102px;
}
.kpi-label {
  font-size: 12px;
  color: #64748b;
}
.kpi-val {
  font-size: 26px;
  font-weight: 700;
  margin: 6px 0 4px;
}
.kpi-val small {
  font-size: 12px;
  font-weight: 400;
}
.kpi-sub {
  font-size: 12px;
  color: #94a3b8;
}
.text-primary { color: #2563eb; }
.text-success { color: #16a34a; }
.text-warning { color: #d97706; }
.text-danger { color: #dc2626; }
.text-info { color: #0284c7; }
.quick-actions {
  display: flex;
  gap: 8px;
  margin-top: 14px;
  flex-wrap: wrap;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
}
.chart-box {
  height: 270px;
  width: 100%;
}
</style>
