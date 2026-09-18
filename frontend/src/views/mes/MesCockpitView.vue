<template>
  <div
    class="cockpit-container"
    :class="{ 'is-fullscreen': isFullscreen }"
  >
    <!-- 顶部驾驶舱控制条 Header -->
    <div class="cockpit-header">
      <div class="header-left">
        <div class="header-title">
          <el-icon class="title-icon">
            <DataAnalysis />
          </el-icon>
          <span>车间数字化运营驾驶舱 (MES Cockpit)</span>
        </div>
        <div class="header-sub">
          <span>西门子 Opcenter Discrete 制造协同 ｜ OEE 设备综合稼动率 ｜ 非标在制全息感知</span>
        </div>
      </div>

      <div class="header-center">
        <div class="realtime-clock">
          <el-icon><Timer /></el-icon>
          <span>{{ currentTime }}</span>
        </div>
        <el-tag
          type="success"
          effect="dark"
          class="live-status-tag"
        >
          <span class="live-dot" /> 现场实时同步
        </el-tag>
      </div>

      <div class="header-right">
        <el-select
          v-model="refreshIntervalSec"
          size="default"
          style="width: 120px"
          @change="handleIntervalChange"
        >
          <el-option
            label="手动刷新"
            :value="0"
          />
          <el-option
            label="15秒轮询"
            :value="15"
          />
          <el-option
            label="30秒轮询"
            :value="30"
          />
          <el-option
            label="60秒轮询"
            :value="60"
          />
        </el-select>

        <el-button
          type="primary"
          plain
          :icon="Refresh"
          :loading="loading"
          @click="fetchCockpitData"
        >
          刷新
        </el-button>

        <el-button
          type="info"
          plain
          :icon="FullScreen"
          @click="toggleFullscreen"
        >
          {{ isFullscreen ? '退出大屏' : '全屏看板' }}
        </el-button>
      </div>
    </div>

    <!-- 核心快速导航栏 -->
    <div class="quick-nav-bar">
      <div class="nav-title">
        <el-icon><Compass /></el-icon> 快捷调度直达：
      </div>
      <el-button-group>
        <el-button
          size="small"
          type="primary"
          plain
          @click="navigateTo('/mes/dispatch')"
        >
          <el-icon><SetUp /></el-icon> 派工齐套控制台
        </el-button>
        <el-button
          size="small"
          type="success"
          plain
          @click="navigateTo('/mes/station')"
        >
          <el-icon><Monitor /></el-icon> 工位触屏操作台
        </el-button>
        <el-button
          size="small"
          type="warning"
          plain
          @click="navigateTo('/mes/andon')"
        >
          <el-icon><Warning /></el-icon> 现场安灯看板
        </el-button>
        <el-button
          size="small"
          type="info"
          plain
          @click="navigateTo('/mes/genealogy')"
        >
          <el-icon><Share /></el-icon> 装配谱系追溯
        </el-button>
        <el-button
          size="small"
          type="primary"
          plain
          @click="navigateTo('/work-orders')"
        >
          <el-icon><Tickets /></el-icon> 生产工单管理
        </el-button>
      </el-button-group>
    </div>

    <!-- 1. 核心 KPI 状态卡片行 -->
    <div class="kpi-grid">
      <!-- OEE 卡片 -->
      <div class="kpi-card oee-card">
        <div class="kpi-header">
          <span class="kpi-title">车间综合设备稼动率 (OEE)</span>
          <el-tag
            size="small"
            :type="getOeeTagType(cockpitData.kpis.overall_oee)"
            effect="dark"
          >
            {{ cockpitData.kpis.overall_oee >= 75 ? '优良运行' : '效率待提升' }}
          </el-tag>
        </div>
        <div class="kpi-main-metric">
          <span class="metric-number">{{ cockpitData.kpis.overall_oee.toFixed(1) }}</span>
          <span class="metric-unit">%</span>
        </div>
        <div class="oee-factors">
          <div class="factor-item">
            <span class="factor-label">时间可用率 A</span>
            <span class="factor-val">{{ cockpitData.oee_summary.overall_availability.toFixed(1) }}%</span>
          </div>
          <div class="factor-item">
            <span class="factor-label">性能表现率 P</span>
            <span class="factor-val">{{ cockpitData.oee_summary.overall_performance.toFixed(1) }}%</span>
          </div>
          <div class="factor-item">
            <span class="factor-label">质量合格率 Q</span>
            <span class="factor-val">{{ cockpitData.oee_summary.overall_quality.toFixed(1) }}%</span>
          </div>
        </div>
      </div>

      <!-- 在制流转卡与工单卡片 -->
      <div class="kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">车间在制派工与流转卡</span>
          <el-icon class="kpi-icon blue-icon">
            <Tickets />
          </el-icon>
        </div>
        <div class="kpi-main-metric">
          <span class="metric-number text-blue">{{ cockpitData.kpis.active_travelers_count }}</span>
          <span class="metric-unit">批次 / 卡</span>
        </div>
        <div class="kpi-footer-text">
          在制生产工单: <strong>{{ cockpitData.kpis.active_work_orders_count }}</strong> 单
        </div>
      </div>

      <!-- 今日完工良品产出 -->
      <div class="kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">今日完工入库产出</span>
          <el-icon class="kpi-icon green-icon">
            <CircleCheck />
          </el-icon>
        </div>
        <div class="kpi-main-metric">
          <span class="metric-number text-green">{{ cockpitData.kpis.today_output_qty }}</span>
          <span class="metric-unit">件</span>
        </div>
        <div class="kpi-footer-text">
          实时统计今日 00:00 至今完工报工数
        </div>
      </div>

      <!-- 按期交付履约率 -->
      <div class="kpi-card">
        <div class="kpi-header">
          <span class="kpi-title">工单按期交付履约率 (OTD)</span>
          <el-icon class="kpi-icon purple-icon">
            <TrendCharts />
          </el-icon>
        </div>
        <div class="kpi-main-metric">
          <span class="metric-number text-purple">{{ cockpitData.kpis.on_time_delivery_rate.toFixed(1) }}</span>
          <span class="metric-unit">%</span>
        </div>
        <div class="kpi-footer-text">
          已交验完工批次交期履约率
        </div>
      </div>

      <!-- 现场安灯异常报警 -->
      <div
        class="kpi-card andon-kpi-card"
        :class="{ 'has-alarm': cockpitData.kpis.active_andon_count > 0 }"
      >
        <div class="kpi-header">
          <span class="kpi-title">现场未闭环安灯异常</span>
          <el-icon class="kpi-icon red-icon">
            <WarningFilled />
          </el-icon>
        </div>
        <div class="kpi-main-metric">
          <span class="metric-number text-red">{{ cockpitData.kpis.active_andon_count }}</span>
          <span class="metric-unit">起待处置</span>
        </div>
        <div class="kpi-footer-text">
          <span
            v-if="cockpitData.kpis.active_andon_count > 0"
            class="alarm-highlight"
          >
            <el-icon><Bell /></el-icon> 现场停线/异常声光响应中
          </span>
          <span
            v-else
            class="text-green"
          >
            <el-icon><CircleCheck /></el-icon> 全产线状态平稳
          </span>
        </div>
      </div>
    </div>

    <!-- 2. 两大核心图表区域 (帕累托停机 80/20 与 7日生产趋势) -->
    <div class="charts-row">
      <!-- 帕累托图 -->
      <div class="chart-card">
        <div class="chart-header">
          <div class="chart-title">
            <el-icon><Histogram /></el-icon>
            <span>机台停机根因帕累托 80/20 分析 (Downtime Pareto)</span>
          </div>
          <el-tooltip
            content="统计最近 30 天安灯停机分钟数，按停机时长降序排列并计算累计占比，辅助识别 80% 停线损失的关键根因"
            placement="top"
          >
            <el-icon class="info-icon">
              <QuestionFilled />
            </el-icon>
          </el-tooltip>
        </div>
        <div
          ref="paretoChartRef"
          class="chart-body"
        />
      </div>

      <!-- 7日产出趋势 -->
      <div class="chart-card">
        <div class="chart-header">
          <div class="chart-title">
            <el-icon><DataLine /></el-icon>
            <span>近 7 日生产产出与不良报废趋势 (Production Trend)</span>
          </div>

          <el-tag
            size="small"
            type="info"
          >
            过去7天日报
          </el-tag>
        </div>
        <div
          ref="trendChartRef"
          class="chart-body"
        />
      </div>
    </div>

    <!-- 3. 工作中心稼动率矩阵 -->
    <div class="matrix-card">
      <div class="matrix-header">
        <div class="matrix-title">
          <el-icon><OfficeBuilding /></el-icon>
          <span>工作中心与关键工位 OEE 稼动率全息矩阵 (Work Center OEE Matrix)</span>
        </div>
        <div class="matrix-legend">
          <span class="legend-item"><span class="status-dot running" /> 加工中 (RUNNING)</span>
          <span class="legend-item"><span class="status-dot idle" /> 空闲 (IDLE)</span>
          <span class="legend-item"><span class="status-dot fault" /> 故障报警 (FAULT)</span>
        </div>
      </div>

      <el-table
        :data="cockpitData.oee_summary.work_centers"
        border
        stripe
        style="width: 100%"
        size="default"
        class="custom-dark-table"
      >
        <el-table-column
          prop="work_center_code"
          label="工位编码"
          width="130"
          fixed
        />
        <el-table-column
          prop="work_center_name"
          label="工作中心名称"
          min-width="160"
        />
        <el-table-column
          prop="workshop"
          label="所属车间"
          width="110"
        />
        <el-table-column
          label="当前状态"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'RUNNING' ? 'success' : row.status === 'FAULT' ? 'danger' : 'info'"
              effect="dark"
            >
              {{ row.status === 'RUNNING' ? '加工中' : row.status === 'FAULT' ? '故障停机' : '空闲待机' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="可用率 (A)"
          width="100"
          align="right"
        >
          <template #default="{ row }">
            {{ row.availability }}%
          </template>
        </el-table-column>
        <el-table-column
          label="表现率 (P)"
          width="100"
          align="right"
        >
          <template #default="{ row }">
            {{ row.performance }}%
          </template>
        </el-table-column>
        <el-table-column
          label="合格率 (Q)"
          width="100"
          align="right"
        >
          <template #default="{ row }">
            {{ row.quality }}%
          </template>
        </el-table-column>
        <el-table-column
          label="综合 OEE"
          width="180"
        >
          <template #default="{ row }">
            <div class="oee-progress-wrap">
              <el-progress
                :percentage="Math.min(100, Math.round(row.oee))"
                :status="row.oee >= 80 ? 'success' : row.oee >= 60 ? 'warning' : 'exception'"
                :stroke-width="10"
              />
            </div>
          </template>
        </el-table-column>
        <el-table-column
          label="在制作业号"
          width="120"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.current_job_no"
              type="warning"
              effect="plain"
              size="small"
            >
              {{ row.current_job_no }}
            </el-tag>
            <span
              v-else
              class="text-muted"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="current_item_name"
          label="加工物料/产品"
          min-width="140"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            {{ row.current_item_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="current_operator_name"
          label="当班操作工"
          width="100"
        >
          <template #default="{ row }">
            {{ row.current_operator_name || '-' }}
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- 4. 底部两栏：非标作业号在制跟踪 + 班组工人工时榜 -->
    <div class="bottom-row">
      <!-- 左：非标定制作业号在制监控看板 -->
      <div class="bottom-card job-tracking-card">
        <div class="bottom-card-header">
          <div class="card-title">
            <el-icon><Compass /></el-icon>
            <span>非标定制作业号在制全息跟踪看板 (Job Order Tracking)</span>
          </div>
          <el-tag
            size="small"
            type="warning"
            effect="dark"
          >
            公司主数据 (T/P YY NNN)
          </el-tag>
        </div>

        <div class="job-list-wrap">
          <div
            v-for="job in cockpitData.job_trackings"
            :key="job.job_no + job.work_order_no"
            class="job-item-card"
          >
            <div class="job-item-top">
              <div class="job-badge-wrap">
                <span class="job-no-tag">{{ job.job_no }}</span>
                <span class="wo-no">{{ job.work_order_no }}</span>
              </div>
              <div class="job-item-status">
                <el-tag
                  v-if="job.is_delayed"
                  type="danger"
                  size="small"
                  effect="dark"
                >
                  延期预警
                </el-tag>
                <el-tag
                  v-else
                  type="success"
                  size="small"
                  effect="plain"
                >
                  交期正常
                </el-tag>
              </div>
            </div>

            <div class="job-item-name">
              {{ job.item_name }} ({{ job.item_code }})
            </div>

            <div class="job-item-progress">
              <div class="progress-info">
                <span>工序进度: {{ job.completed_ops }} / {{ job.total_ops }} 步</span>
                <span class="step-info">当前工步: <strong>{{ job.current_step }}</strong></span>
              </div>
              <el-progress
                :percentage="job.progress_percent"
                :stroke-width="8"
                :color="job.is_delayed ? '#f56c6c' : '#409eff'"
              />
            </div>

            <div class="job-item-bottom">
              <span>所在工位: {{ job.current_work_center }}</span>
              <span>要求交期: {{ job.due_time || '未指定' }}</span>
            </div>
          </div>
          <div
            v-if="cockpitData.job_trackings.length === 0"
            class="empty-hint"
          >
            暂无在制非标作业工单
          </div>
        </div>
      </div>

      <!-- 右：班组工人工时与绩效排行 -->
      <div class="bottom-card ranking-card">
        <div class="bottom-card-header">
          <div class="card-title">
            <el-icon><Trophy /></el-icon>
            <span>车间班组工时与质量排行榜 (Operator Leaderboard Top 5)</span>
          </div>
          <span class="ranking-sub">按完工报工工时降序</span>
        </div>

        <div class="rank-list-wrap">
          <div
            v-for="op in cockpitData.operator_rankings"
            :key="op.operator_name"
            class="rank-item"
          >
            <div
              class="rank-badge"
              :class="'rank-' + op.rank"
            >
              {{ op.rank }}
            </div>
            <div class="operator-info">
              <div class="op-name">
                {{ op.operator_name }}
              </div>
              <div class="op-stats">
                完工 <strong>{{ op.completed_ops_count }}</strong> 工步 ｜
                合格率 <strong>{{ op.qualified_rate }}%</strong>
              </div>
            </div>
            <div class="op-hours">
              <span class="hours-val">{{ (op.total_work_minutes / 60.0).toFixed(1) }}</span>
              <span class="hours-unit">小时</span>
            </div>
          </div>
          <div
            v-if="cockpitData.operator_rankings.length === 0"
            class="empty-hint"
          >
            暂无已完工工时排行数据
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import {
  DataAnalysis,
  Timer,
  Refresh,
  FullScreen,
  SetUp,
  Monitor,
  Warning,
  Share,
  Tickets,
  CircleCheck,
  TrendCharts,
  WarningFilled,
  Bell,
  Histogram,
  QuestionFilled,
  DataLine,
  OfficeBuilding,

  Compass,
  Trophy
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import * as echarts from 'echarts'
import api from '@/api'

const router = useRouter()

const isFullscreen = ref(false)
const loading = ref(false)
const currentTime = ref('')
const refreshIntervalSec = ref(30)
let clockTimer: any = null
let autoRefreshTimer: any = null

const paretoChartRef = ref<HTMLElement | null>(null)
const trendChartRef = ref<HTMLElement | null>(null)
let paretoChart: echarts.ECharts | null = null
let trendChart: echarts.ECharts | null = null

const cockpitData = ref({
  kpis: {
    active_work_orders_count: 0,
    active_travelers_count: 0,
    active_andon_count: 0,
    today_output_qty: 0,
    overall_oee: 0,
    on_time_delivery_rate: 100.0
  },
  oee_summary: {
    overall_oee: 0,
    overall_availability: 0,
    overall_performance: 0,
    overall_quality: 0,
    work_centers: [] as any[]
  },
  downtime_pareto: {
    total_downtime_minutes: 0,
    total_events_count: 0,
    items: [] as any[]
  },
  production_trend: {
    dates: [] as string[],
    qualified_series: [] as number[],
    scrap_series: [] as number[],
    planned_series: [] as number[]
  },
  operator_rankings: [] as any[],
  job_trackings: [] as any[]
})

// 时钟刷新
const updateClock = () => {
  const now = new Date()
  const pad = (n: number) => n.toString().padStart(2, '0')
  currentTime.value = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`
}

// 获取驾驶舱数据
const fetchCockpitData = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/mes/analytics/cockpit')
    if (res && res.data) {
      cockpitData.value = res.data
      await nextTick()
      renderParetoChart()
      renderTrendChart()
    }
  } catch (err: any) {
    ElMessage.error(err.msg || '获取车间驾驶舱数据失败')
  } finally {
    loading.value = false
  }
}

// 渲染帕累托 80/20 图表
const renderParetoChart = () => {
  if (!paretoChartRef.value) return
  if (!paretoChart) {
    paretoChart = echarts.init(paretoChartRef.value)
  }

  const items = cockpitData.value.downtime_pareto.items || []
  const categories = items.map((i: any) => i.reason_label)
  const downtimeMinutes = items.map((i: any) => i.downtime_minutes)
  const cumulativePct = items.map((i: any) => i.cumulative_percentage)

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' },
      formatter: (params: any) => {
        let text = `<strong>${params[0].name}</strong><br/>`
        params.forEach((p: any) => {
          if (p.seriesName === '停机时长') {
            text += `${p.marker} 停机时长: <strong>${p.value}</strong> 分钟<br/>`
          } else {
            text += `${p.marker} 累计占比: <strong>${p.value}%</strong><br/>`
          }
        })
        return text
      }
    },
    grid: { left: '4%', right: '5%', top: '15%', bottom: '10%', containLabel: true },
    legend: {
      data: ['停机时长', '累计占比'],
      textStyle: { color: '#8c9ba5' }
    },
    xAxis: {
      type: 'category',
      data: categories,
      axisLabel: { color: '#8c9ba5', interval: 0, rotate: categories.length > 4 ? 20 : 0 }
    },
    yAxis: [
      {
        type: 'value',
        name: '停机(分钟)',
        nameTextStyle: { color: '#8c9ba5' },
        axisLabel: { color: '#8c9ba5' },
        splitLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } }
      },
      {
        type: 'value',
        name: '累计占比',
        min: 0,
        max: 100,
        nameTextStyle: { color: '#8c9ba5' },
        axisLabel: { formatter: '{value}%', color: '#8c9ba5' },
        splitLine: { show: false }
      }
    ],
    series: [
      {
        name: '停机时长',
        type: 'bar',
        data: downtimeMinutes,
        barMaxWidth: 38,
        itemStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: '#f56c6c' },
            { offset: 1, color: '#e6a23c' }
          ]),
          borderRadius: [4, 4, 0, 0]
        }
      },
      {
        name: '累计占比',
        type: 'line',
        yAxisIndex: 1,
        data: cumulativePct,
        lineStyle: { color: '#409eff', width: 3 },
        symbol: 'circle',
        symbolSize: 6,
        itemStyle: { color: '#409eff' },
        markLine: {
          data: [{ yAxis: 80, name: '80% 警戒线' }],
          lineStyle: { color: '#e6a23c', type: 'dashed', width: 2 },
          label: { formatter: '80% 临界', color: '#e6a23c' }
        }
      }
    ]
  }

  paretoChart.setOption(option)
}

// 渲染近 7 日生产产出与不良趋势
const renderTrendChart = () => {
  if (!trendChartRef.value) return
  if (!trendChart) {
    trendChart = echarts.init(trendChartRef.value)
  }

  const trend = cockpitData.value.production_trend

  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' }
    },
    grid: { left: '4%', right: '5%', top: '15%', bottom: '10%', containLabel: true },
    legend: {
      data: ['计划投入', '合格产出', '不良报废'],
      textStyle: { color: '#8c9ba5' }
    },
    xAxis: {
      type: 'category',
      data: trend.dates,
      axisLabel: { color: '#8c9ba5' }
    },
    yAxis: [
      {
        type: 'value',
        name: '产量(件)',
        nameTextStyle: { color: '#8c9ba5' },
        axisLabel: { color: '#8c9ba5' },
        splitLine: { lineStyle: { color: 'rgba(255,255,255,0.08)' } }
      }
    ],
    series: [
      {
        name: '计划投入',
        type: 'bar',
        data: trend.planned_series,
        barMaxWidth: 20,
        itemStyle: { color: '#909399', borderRadius: [3, 3, 0, 0] }
      },
      {
        name: '合格产出',
        type: 'bar',
        data: trend.qualified_series,
        barMaxWidth: 20,
        itemStyle: { color: '#67c23a', borderRadius: [3, 3, 0, 0] }
      },
      {
        name: '不良报废',
        type: 'line',
        data: trend.scrap_series,
        lineStyle: { color: '#f56c6c', width: 2 },
        itemStyle: { color: '#f56c6c' }
      }
    ]
  }

  trendChart.setOption(option)
}

// 全屏切换
const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
    isFullscreen.value = true
  } else {
    if (document.exitFullscreen) {
      document.exitFullscreen()
      isFullscreen.value = false
    }
  }
}

// 快捷跳转
const navigateTo = (path: string) => {
  router.push(path)
}

// 轮询周期切换
const handleIntervalChange = () => {
  if (autoRefreshTimer) {
    clearInterval(autoRefreshTimer)
    autoRefreshTimer = null
  }
  if (refreshIntervalSec.value > 0) {
    autoRefreshTimer = setInterval(fetchCockpitData, refreshIntervalSec.value * 1000)
  }
}

// OEE 标签类型
const getOeeTagType = (val: number) => {
  if (val >= 80) return 'success'
  if (val >= 65) return 'warning'
  return 'danger'
}

// 窗口 resize 监听
const handleResize = () => {
  paretoChart?.resize()
  trendChart?.resize()
}

onMounted(() => {
  updateClock()
  clockTimer = setInterval(updateClock, 1000)
  fetchCockpitData()
  handleIntervalChange()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  if (clockTimer) clearInterval(clockTimer)
  if (autoRefreshTimer) clearInterval(autoRefreshTimer)
  window.removeEventListener('resize', handleResize)
  paretoChart?.dispose()
  trendChart?.dispose()
})
</script>

<style scoped>
.cockpit-container {
  min-height: calc(100vh - 84px);
  padding: 16px;
  background-color: #0b1320;
  color: #e5eaf3;
  box-sizing: border-box;
}

.cockpit-container.is-fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
  min-height: 100vh;
  padding: 24px;
  overflow-y: auto;
}

/* 顶部 Header */
.cockpit-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: linear-gradient(135deg, #132238 0%, #1a2f4c 100%);
  border: 1px solid rgba(64, 158, 255, 0.25);
  border-radius: 8px;
  padding: 14px 20px;
  margin-bottom: 12px;
}

.header-left .header-title {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 20px;
  font-weight: 700;
  color: #ffffff;
  letter-spacing: 0.5px;
}

.title-icon {
  font-size: 24px;
  color: #409eff;
}

.header-sub {
  margin-top: 4px;
  font-size: 12px;
  color: #8c9ba5;
}

.header-center {
  display: flex;
  align-items: center;
  gap: 16px;
}

.realtime-clock {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 16px;
  font-family: monospace;
  color: #409eff;
}

.live-status-tag {
  display: flex;
  align-items: center;
  gap: 6px;
}

.live-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #67c23a;
  box-shadow: 0 0 8px #67c23a;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0% { transform: scale(0.9); opacity: 0.8; }
  50% { transform: scale(1.3); opacity: 1; }
  100% { transform: scale(0.9); opacity: 0.8; }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* 快捷导航 */
.quick-nav-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #111d30;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  padding: 8px 16px;
  margin-bottom: 14px;
}

.nav-title {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  color: #a0cfff;
}

/* KPI 卡片 */
.kpi-grid {
  display: grid;
  grid-template-columns: 1.3fr repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}

.kpi-card {
  background: #132238;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.oee-card {
  border-left: 4px solid #409eff;
}

.andon-kpi-card.has-alarm {
  border-left: 4px solid #f56c6c;
  background: linear-gradient(135deg, #2a151b 0%, #132238 100%);
  animation: alarm-glow 2s infinite alternate;
}

@keyframes alarm-glow {
  from { box-shadow: 0 0 4px rgba(245, 108, 108, 0.2); }
  to { box-shadow: 0 0 16px rgba(245, 108, 108, 0.5); }
}

.kpi-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.kpi-title {
  font-size: 13px;
  color: #8c9ba5;
}

.kpi-icon {
  font-size: 20px;
}

.blue-icon { color: #409eff; }
.green-icon { color: #67c23a; }
.purple-icon { color: #9b59b6; }
.red-icon { color: #f56c6c; }

.kpi-main-metric {
  margin: 8px 0;
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.metric-number {
  font-size: 32px;
  font-weight: 700;
  color: #ffffff;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}

.metric-unit {
  font-size: 13px;
  color: #8c9ba5;
}

.text-blue { color: #409eff; }
.text-green { color: #67c23a; }
.text-purple { color: #b37feb; }
.text-red { color: #f56c6c; }

.oee-factors {
  display: flex;
  justify-content: space-between;
  background: rgba(0, 0, 0, 0.25);
  padding: 6px 8px;
  border-radius: 4px;
}

.factor-item {
  display: flex;
  flex-direction: column;
}

.factor-label {
  font-size: 11px;
  color: #8c9ba5;
}

.factor-val {
  font-size: 13px;
  font-weight: 600;
  color: #409eff;
}

.kpi-footer-text {
  font-size: 12px;
  color: #8c9ba5;
}

.alarm-highlight {
  color: #f56c6c;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 4px;
}

/* 图表行 */
.charts-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 14px;
}

.chart-card {
  background: #132238;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 14px 16px;
}

.chart-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.chart-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  font-weight: 600;
  color: #ffffff;
}

.info-icon {
  color: #8c9ba5;
  cursor: pointer;
}

.chart-body {
  height: 280px;
  width: 100%;
}

/* 矩阵表格卡片 */
.matrix-card {
  background: #132238;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 14px 16px;
  margin-bottom: 14px;
}

.matrix-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.matrix-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #ffffff;
}

.matrix-legend {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #8c9ba5;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-dot.running { background: #67c23a; box-shadow: 0 0 6px #67c23a; }
.status-dot.idle { background: #909399; }
.status-dot.fault { background: #f56c6c; box-shadow: 0 0 6px #f56c6c; }

.custom-dark-table {
  background-color: transparent !important;
}

.oee-progress-wrap {
  width: 100%;
}

/* 底部两栏 */
.bottom-row {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 12px;
}

.bottom-card {
  background: #132238;
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  padding: 14px 16px;
}

.bottom-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 15px;
  font-weight: 600;
  color: #ffffff;
}

.ranking-sub {
  font-size: 12px;
  color: #8c9ba5;
}

.job-list-wrap {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 380px;
  overflow-y: auto;
}

.job-item-card {
  background: #182a44;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  padding: 10px 12px;
}

.job-item-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.job-badge-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
}

.job-no-tag {
  background: #e6a23c;
  color: #000000;
  font-weight: 700;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 4px;
}

.wo-no {
  font-size: 13px;
  color: #a0cfff;
}

.job-item-name {
  margin: 6px 0;
  font-size: 13px;
  color: #e5eaf3;
  font-weight: 500;
}

.job-item-progress .progress-info {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #8c9ba5;
  margin-bottom: 4px;
}

.job-item-bottom {
  display: flex;
  justify-content: space-between;
  margin-top: 6px;
  font-size: 11px;
  color: #8c9ba5;
}

/* 排行榜 */
.rank-list-wrap {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.rank-item {
  display: flex;
  align-items: center;
  background: #182a44;
  border: 1px solid rgba(255, 255, 255, 0.08);
  border-radius: 6px;
  padding: 10px 14px;
}

.rank-badge {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #909399;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  margin-right: 14px;
}

.rank-badge.rank-1 { background: linear-gradient(135deg, #ffd700, #ffaa00); color: #503000; }
.rank-badge.rank-2 { background: linear-gradient(135deg, #e0e0e0, #a0a0a0); color: #303030; }
.rank-badge.rank-3 { background: linear-gradient(135deg, #cd7f32, #8b4513); color: #ffffff; }

.operator-info {
  flex: 1;
}

.op-name {
  font-size: 14px;
  font-weight: 600;
  color: #ffffff;
}

.op-stats {
  font-size: 12px;
  color: #8c9ba5;
  margin-top: 2px;
}

.op-hours {
  display: flex;
  align-items: baseline;
  gap: 2px;
}

.hours-val {
  font-size: 20px;
  font-weight: 700;
  color: #67c23a;
}

.hours-unit {
  font-size: 12px;
  color: #8c9ba5;
}

.empty-hint {
  text-align: center;
  padding: 24px;
  font-size: 13px;
  color: #8c9ba5;
}

.text-muted {
  color: #606266;
}
</style>
