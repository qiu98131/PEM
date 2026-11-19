<template>
  <div class="dashboard-page">
    <!-- 手机端快捷金刚区工作台（对标钉钉氚云移动端入口） -->
    <el-card
      v-if="isMobile"
      shadow="never"
      class="mobile-quick-card"
    >
      <div class="mq-title">
        快捷移动工作台
      </div>
      <div class="mq-grid">
        <div
          v-for="item in mobileQuickEntries"
          :key="item.label"
          class="mq-item"
          @click="router.push(item.path)"
        >
          <div
            class="mq-icon"
            :style="{ background: item.bg }"
          >
            <el-icon :size="22">
              <component :is="item.icon" />
            </el-icon>
          </div>
          <span class="mq-label">{{ item.label }}</span>
        </div>
      </div>
    </el-card>

    <!-- 顶部核心制造指标统计 -->
    <el-row
      :gutter="12"
      class="metric-row"
    >
      <el-col
        :xs="12"
        :sm="12"
        :md="6"
      >
        <el-card
          shadow="hover"
          class="metric-card card-blue"
        >
          <div class="metric-content">
            <div class="metric-info">
              <span class="metric-label">PLM 主物料总数</span>
              <div class="metric-val">
                {{ stats.materials_count }} <span class="unit">个</span>
              </div>
            </div>
            <div class="metric-icon">
              <el-icon><Box /></el-icon>
            </div>
          </div>
          <div class="metric-footer">
            <span>自制件: {{ stats.mfg_count }} ｜ 外购件: {{ stats.buy_count }}</span>
          </div>
        </el-card>
      </el-col>

      <el-col
        :xs="12"
        :sm="12"
        :md="6"
      >
        <el-card
          shadow="hover"
          class="metric-card card-green"
        >
          <div class="metric-content">
            <div class="metric-info">
              <span class="metric-label">进行中生产工单</span>
              <div class="metric-val">
                {{ stats.active_orders }} <span class="unit">单</span>
              </div>
            </div>
            <div class="metric-icon">
              <el-icon><Tickets /></el-icon>
            </div>
          </div>
          <div class="metric-footer">
            <span>车间工位在制品排产流转中</span>
          </div>
        </el-card>
      </el-col>

      <el-col
        :xs="12"
        :sm="12"
        :md="6"
      >
        <el-card
          shadow="hover"
          class="metric-card card-cyan"
        >
          <div class="metric-content">
            <div class="metric-info">
              <span class="metric-label">打压测试合格率</span>
              <div class="metric-val">
                {{ stats.pass_rate }}%
              </div>
            </div>
            <div class="metric-icon">
              <el-icon><CircleCheckFilled /></el-icon>
            </div>
          </div>
          <div class="metric-footer">
            <span>今日已完成 {{ stats.today_tests }} 台打压出厂检验</span>
          </div>
        </el-card>
      </el-col>

      <el-col
        :xs="12"
        :sm="12"
        :md="6"
      >
        <el-card
          shadow="hover"
          class="metric-card card-purple"
        >
          <div class="metric-content">
            <div class="metric-info">
              <span class="metric-label">钉钉通讯录同步</span>
              <div class="metric-val">
                {{ stats.users_count }} <span class="unit">人</span>
              </div>
            </div>
            <div class="metric-icon">
              <el-icon><User /></el-icon>
            </div>
          </div>
          <div class="metric-footer">
            <span>PostgreSQL 实时关联实名组织</span>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表分析区 -->
    <el-row
      :gutter="16"
      class="chart-row"
    >
      <el-col
        :xs="24"
        :lg="16"
      >
        <el-card
          shadow="hover"
          class="chart-card"
        >
          <template #header>
            <div class="card-header">
              <div class="header-title">
                <el-icon><TrendCharts /></el-icon>
                <span>70MPa 超高压试验台 · 实时压力监测曲线 (PLC 采样)</span>
              </div>
              <el-tag
                type="success"
                size="small"
              >
                在线采集
              </el-tag>
            </div>
          </template>
          <div
            ref="pressureChartRef"
            style="height: 320px; width: 100%;"
          />
        </el-card>
      </el-col>

      <el-col
        :xs="24"
        :lg="8"
      >
        <el-card
          shadow="hover"
          class="chart-card"
        >
          <template #header>
            <div class="card-header">
              <div class="header-title">
                <el-icon><PieChart /></el-icon>
                <span>BOM 零部件类型构成比例</span>
              </div>
            </div>
          </template>
          <div
            ref="pieChartRef"
            style="height: 320px; width: 100%;"
          />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import api from '@/api'
import { useMobile } from '@/composables/useMobile'

const router = useRouter()
const { isMobile } = useMobile()

const mobileQuickEntries = [
  { label: '发起用车', path: '/erp/vehicles?action=create', icon: 'Van', bg: 'linear-gradient(135deg, #409eff, #2563eb)' },
  { label: '门卫核签', path: '/erp/vehicles?tab=guard', icon: 'Checked', bg: 'linear-gradient(135deg, #10b981, #059669)' },
  { label: '待办审批', path: '/workflow/tasks', icon: 'List', bg: 'linear-gradient(135deg, #f59e0b, #d97706)' },
  { label: '用车台账', path: '/erp/vehicles', icon: 'Tickets', bg: 'linear-gradient(135deg, #6366f1, #4f46e5)' },
  { label: '扫码报工', path: '/mobile-report', icon: 'Cellphone', bg: 'linear-gradient(135deg, #06b6d4, #0891b2)' },
  { label: '现场安灯', path: '/mes/andon', icon: 'Warning', bg: 'linear-gradient(135deg, #ef4444, #dc2626)' }
]

const stats = ref({
  materials_count: 6,
  mfg_count: 3,
  buy_count: 2,
  active_orders: 2,
  pass_rate: 100,
  today_tests: 1,
  users_count: 5
})

const pressureChartRef = ref<HTMLElement | null>(null)
const pieChartRef = ref<HTMLElement | null>(null)

let pressureChart: echarts.ECharts | null = null
let pieChart: echarts.ECharts | null = null

const initCharts = () => {
  if (pressureChartRef.value) {
    pressureChart = echarts.init(pressureChartRef.value)
    const timeLabels = ['0s', '10s', '20s', '30s', '40s', '50s', '60s', '70s', '80s', '90s', '100s', '110s', '120s']
    const pressureValues = [0, 15.2, 32.5, 48.0, 62.4, 70.1, 70.0, 69.8, 69.7, 69.6, 69.5, 30.0, 0]

    pressureChart.setOption({
      tooltip: {
        trigger: 'axis',
        formatter: '{b}: {c} MPa'
      },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: {
        type: 'category',
        data: timeLabels,
        boundaryGap: false,
        name: '时间'
      },
      yAxis: {
        type: 'value',
        name: '压力 (MPa)',
        max: 80
      },
      series: [
        {
          name: '试验压力',
          type: 'line',
          smooth: true,
          data: pressureValues,
          lineStyle: { color: '#409eff', width: 3 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(64, 158, 255, 0.4)' },
              { offset: 1, color: 'rgba(64, 158, 255, 0.02)' }
            ])
          },
          markLine: {
            data: [{ yAxis: 70, name: '目标压力 70MPa' }],
            lineStyle: { color: '#67c23a', type: 'dashed' }
          }
        }
      ]
    })
  }

  if (pieChartRef.value) {
    pieChart = echarts.init(pieChartRef.value)
    pieChart.setOption({
      tooltip: { trigger: 'item' },
      legend: { bottom: '0', left: 'center' },
      series: [
        {
          name: '零部件构成',
          type: 'pie',
          radius: ['40%', '70%'],
          avoidLabelOverlap: false,
          itemStyle: {
            borderRadius: 6,
            borderColor: '#fff',
            borderWidth: 2
          },
          label: { show: false },
          data: [
            { value: 3, name: '自制高压阀体/机加件' },
            { value: 2, name: '外购增压泵/标准件' },
            { value: 1, name: '西门子 PLC 控制模块' },
            { value: 1, name: '外协热处理/表面件' }
          ]
        }
      ]
    })
  }
}

const handleResize = () => {
  pressureChart?.resize()
  pieChart?.resize()
}

onMounted(async () => {
  try {
    const res = await api.get('/materials')
    if (res && res.length) {
      stats.value.materials_count = res.length
    }
  } catch (e) {
    console.warn('获取仪表盘数据异常:', e)
  }

  await nextTick()
  initCharts()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  window.removeEventListener('resize', handleResize)
  pressureChart?.dispose()
  pieChart?.dispose()
})
</script>

<style scoped>
.dashboard-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.metric-row {
  margin-bottom: 0;
}

.metric-card {
  border-radius: 8px;
  color: #fff;
  border: none;
}

.metric-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.metric-label {
  font-size: 13px;
  opacity: 0.9;
}

.metric-val {
  font-size: 26px;
  font-weight: 700;
  margin-top: 4px;
}

.unit {
  font-size: 14px;
  font-weight: normal;
  opacity: 0.8;
}

.metric-icon {
  font-size: 38px;
  opacity: 0.35;
}

.metric-footer {
  margin-top: 12px;
  padding-top: 8px;
  border-top: 1px solid rgba(255, 255, 255, 0.2);
  font-size: 12px;
  opacity: 0.9;
}

.card-blue {
  background: linear-gradient(135deg, #1890ff, #096dd9);
}

.card-green {
  background: linear-gradient(135deg, #52c41a, #389e0d);
}

.card-cyan {
  background: linear-gradient(135deg, #13c2c2, #08979c);
}

.card-purple {
  background: linear-gradient(135deg, #722ed1, #531dab);
}

.chart-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #303133;
}

.mobile-quick-card {
  border-radius: 10px;
}

.mq-title {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 12px;
}

.mq-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px 8px;
}

.mq-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  cursor: pointer;
}

.mq-icon {
  width: 44px;
  height: 44px;
  border-radius: 12px;
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 10px rgba(15, 23, 42, 0.12);
}

.mq-label {
  font-size: 12px;
  color: #334155;
  font-weight: 500;
}

@media (max-width: 767px) {
  .metric-card {
    margin-bottom: 10px;
  }
  .metric-val {
    font-size: 20px;
  }
  .metric-icon {
    font-size: 28px;
  }
}
</style>