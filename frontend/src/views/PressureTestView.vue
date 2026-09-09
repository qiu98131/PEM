<template>
  <div class="pressure-test-page">
    <!-- 测试控制台与参数区 -->
    <el-card
      shadow="never"
      class="control-card"
    >
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><Compass /></el-icon>
            <span>70MPa 气动液体超高压打压试验台 · 自动化测试控制中心</span>
          </div>
          <div class="actions">
            <el-tag
              :type="testState.status === 'RUNNING' ? 'danger' : 'success'"
              size="large"
              effect="dark"
            >
              {{ testState.status === 'RUNNING' ? '● 正在加压保压测试中...' : '○ 待机就绪' }}
            </el-tag>
          </div>
        </div>
      </template>

      <el-form
        :inline="true"
        :model="testForm"
        class="test-form"
      >
        <el-form-item label="测试工件序列号">
          <el-input
            v-model="testForm.sn"
            placeholder="如: SN-2026-70M-008"
            style="width: 200px;"
          />
        </el-form-item>
        <el-form-item label="目标试验压力 (MPa)">
          <el-input-number
            v-model="testForm.targetPressure"
            :min="10"
            :max="120"
            :step="5"
          />
        </el-form-item>
        <el-form-item label="保压时长 (秒)">
          <el-input-number
            v-model="testForm.holdTime"
            :min="10"
            :max="3600"
            :step="10"
          />
        </el-form-item>
        <el-form-item label="允许最大压降 (MPa)">
          <el-input-number
            v-model="testForm.maxDrop"
            :min="0.1"
            :max="5.0"
            :step="0.1"
            :precision="1"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            :disabled="testState.status === 'RUNNING'"
            @click="startTest"
          >
            <el-icon><VideoPlay /></el-icon> 启动打压试验
          </el-button>
          <el-button
            type="danger"
            :disabled="testState.status !== 'RUNNING'"
            @click="stopTest"
          >
            <el-icon><VideoPause /></el-icon> 紧急泄压停止
          </el-button>
          <el-button
            v-if="testResult"
            type="success"
            @click="openCertDialog"
          >
            <el-icon><DocumentChecked /></el-icon> 导出合格证报告
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 实时曲线与参数监控 -->
    <el-row :gutter="16">
      <el-col
        :xs="24"
        :lg="17"
      >
        <el-card
          shadow="never"
          class="chart-card"
        >
          <template #header>
            <div class="card-header">
              <span style="font-weight: 600;">PLC 毫秒级时序压力曲线 (实时归档 PostgreSQL JSONB)</span>
              <span style="font-size: 12px; color: #909399;">当前瞬时压力: <b style="color: #f56c6c; font-size: 16px;">{{ currentPressure.toFixed(1) }}</b> MPa</span>
            </div>
          </template>
          <div
            ref="chartRef"
            style="height: 380px; width: 100%;"
          />
        </el-card>
      </el-col>

      <el-col
        :xs="24"
        :lg="7"
      >
        <el-card
          shadow="never"
          class="status-card"
        >
          <template #header>
            <span style="font-weight: 600;">测试状态与判定</span>
          </template>

          <div class="diag-list">
            <div class="diag-item">
              <span class="diag-label">加压泵站:</span>
              <el-tag
                :type="testState.status === 'RUNNING' ? 'success' : 'info'"
                size="small"
              >
                {{ testState.status === 'RUNNING' ? '高压泵运转' : '停止' }}
              </el-tag>
            </div>
            <div class="diag-item">
              <span class="diag-label">当前阶段:</span>
              <span style="font-weight: 600; color: #409eff;">{{ testState.stage }}</span>
            </div>
            <div class="diag-item">
              <span class="diag-label">已保压时长:</span>
              <span>{{ testState.elapsedHold }} 秒 / {{ testForm.holdTime }} 秒</span>
            </div>
            <div class="diag-item">
              <span class="diag-label">初始保压压力:</span>
              <span>{{ testState.initialHoldP ? testState.initialHoldP.toFixed(1) + ' MPa' : '-' }}</span>
            </div>
            <div class="diag-item">
              <span class="diag-label">累计压降 (Drop):</span>
              <span :style="{ color: testState.pressureDrop > testForm.maxDrop ? '#f56c6c' : '#67c23a', fontWeight: 'bold' }">
                {{ testState.pressureDrop.toFixed(2) }} MPa
              </span>
            </div>
          </div>

          <div
            v-if="testResult"
            class="result-banner"
            :class="testResult.passed ? 'pass' : 'fail'"
          >
            <div class="res-title">
              {{ testResult.passed ? '✅ 检验合格 (PASS)' : '❌ 检验不合格 (FAIL)' }}
            </div>
            <div class="res-desc">
              {{ testResult.reason }}
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 合格证书对话框 -->
    <el-dialog
      v-model="certDialogVisible"
      title="压力检测合格证书预览"
      width="580px"
    >
      <div class="cert-box">
        <div class="cert-title">
          压力容器/阀门出厂打压检验合格证明
        </div>
        <el-divider />
        <el-descriptions
          :column="2"
          border
        >
          <el-descriptions-item label="工件编号">
            {{ testForm.sn }}
          </el-descriptions-item>
          <el-descriptions-item label="试验介质">
            清水 / 液压油
          </el-descriptions-item>
          <el-descriptions-item label="试验压力">
            {{ testForm.targetPressure }} MPa
          </el-descriptions-item>
          <el-descriptions-item label="保压时间">
            {{ testForm.holdTime }} 秒
          </el-descriptions-item>
          <el-descriptions-item label="实测压降">
            {{ testState.pressureDrop.toFixed(2) }} MPa
          </el-descriptions-item>
          <el-descriptions-item label="判定结论">
            <el-tag
              type="success"
              effect="dark"
            >
              合格 (PASS)
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="质检工程师">
            {{ authStore.user?.name || '质检员' }}
          </el-descriptions-item>
          <el-descriptions-item label="检测日期">
            {{ new Date().toLocaleDateString() }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      <template #footer>
        <el-button @click="certDialogVisible = false">
          关闭
        </el-button>
        <el-button
          type="primary"
          @click="handlePrint"
        >
          <el-icon><Printer /></el-icon> 打印合格证书
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const authStore = useAuthStore()

const testForm = ref({
  sn: `SN-${new Date().getFullYear()}-70M-00${Math.floor(Math.random()*90+10)}`,
  targetPressure: 70,
  holdTime: 60,
  maxDrop: 0.5
})

const testState = ref({
  status: 'IDLE',
  stage: '待机',
  elapsedHold: 0,
  initialHoldP: null as number | null,
  pressureDrop: 0
})

const currentPressure = ref(0)
const testResult = ref<any>(null)
const certDialogVisible = ref(false)
const chartRef = ref<HTMLElement | null>(null)
let chart: echarts.ECharts | null = null
let timer: any = null

const curveData = ref<{ t: number; p: number }[]>([])

const initChart = () => {
  if (chartRef.value) {
    chart = echarts.init(chartRef.value)
    chart.setOption({
      tooltip: { trigger: 'axis', formatter: '{b}s: {c} MPa' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: { type: 'value', name: '秒 (s)' },
      yAxis: { type: 'value', name: '压力 (MPa)', max: 80 },
      series: [
        {
          name: '实时压力',
          type: 'line',
          smooth: true,
          data: [],
          lineStyle: { color: '#409eff', width: 3 },
          areaStyle: {
            color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
              { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
              { offset: 1, color: 'rgba(64, 158, 255, 0.01)' }
            ])
          },
          markLine: {
            data: [{ yAxis: 70, name: '目标压力' }],
            lineStyle: { color: '#67c23a', type: 'dashed' }
          }
        }
      ]
    })
  }
}

const startTest = () => {
  testState.value.status = 'RUNNING'
  testState.value.stage = '快速升压中...'
  testState.value.elapsedHold = 0
  testState.value.initialHoldP = null
  testState.value.pressureDrop = 0
  testResult.value = null
  currentPressure.value = 0
  curveData.value = [{ t: 0, p: 0 }]

  let t = 0
  clearInterval(timer)

  timer = setInterval(async () => {
    t += 1
    let p = 0

    // 升压阶段
    if (t <= 15) {
      p = (testForm.value.targetPressure / 15) * t + (Math.random() * 0.4 - 0.2)
      testState.value.stage = '增压升压阶段'
    } else if (t <= 15 + testForm.value.holdTime) {
      // 保压阶段
      testState.value.stage = '高压保压计时中'
      testState.value.elapsedHold = t - 15
      if (!testState.value.initialHoldP) {
        testState.value.initialHoldP = testForm.value.targetPressure
      }
      const dropRate = 0.003 * (t - 15)
      p = testState.value.initialHoldP - dropRate + (Math.random() * 0.1 - 0.05)
      testState.value.pressureDrop = Math.max(0, testState.value.initialHoldP - p)
    } else if (t <= 15 + testForm.value.holdTime + 5) {
      // 泄压阶段
      testState.value.stage = '安全泄压中...'
      p = Math.max(0, testForm.value.targetPressure * (1 - (t - 15 - testForm.value.holdTime) / 5))
    } else {
      // 结束
      clearInterval(timer)
      testState.value.status = 'COMPLETED'
      testState.value.stage = '试验完成'
      currentPressure.value = 0

      const passed = testState.value.pressureDrop <= testForm.value.maxDrop
      testResult.value = {
        passed,
        reason: passed
          ? `保压 ${testForm.value.holdTime} 秒，压降 ${testState.value.pressureDrop.toFixed(2)} MPa ≤ 允许值 ${testForm.value.maxDrop} MPa`
          : `压降超标: ${testState.value.pressureDrop.toFixed(2)} MPa > ${testForm.value.maxDrop} MPa`
      }

      // 保存至 PostgreSQL
      try {
        await api.post('/pressure-tests', {
          serial_no: testForm.value.sn,
          target_pressure: testForm.value.targetPressure,
          hold_time: testForm.value.holdTime,
          actual_drop: testState.value.pressureDrop,
          result: passed ? 'PASS' : 'FAIL',
          curve_data: curveData.value
        })
        ElMessage.success('打压记录与时序采样已写入 PostgreSQL 数据库！')
      } catch (e) {
        console.warn(e)
      }
      return
    }

    currentPressure.value = Math.max(0, p)
    curveData.value.push({ t, p: Number(currentPressure.value.toFixed(2)) })

    chart?.setOption({
      series: [{ data: curveData.value.map(item => [item.t, item.p]) }]
    })
  }, 500)
}

const stopTest = () => {
  clearInterval(timer)
  testState.value.status = 'STOPPED'
  testState.value.stage = '已紧急泄压'
  currentPressure.value = 0
  ElMessage.warning('试验已中止泄压')
}

const openCertDialog = () => {
  certDialogVisible.value = true
}

const handlePrint = () => {
  window.print()
}

onMounted(() => {
  nextTick(() => {
    initChart()
  })
})

onUnmounted(() => {
  clearInterval(timer)
  chart?.dispose()
})
</script>

<style scoped>
.pressure-test-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.control-card, .chart-card, .status-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #303133;
}

.test-form {
  margin-bottom: -18px;
}

.diag-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 10px 0;
}

.diag-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
}

.diag-label {
  color: #606266;
}

.result-banner {
  margin-top: 20px;
  padding: 14px;
  border-radius: 8px;
  text-align: center;
}

.result-banner.pass {
  background: #f0f9eb;
  border: 1px solid #b3e19d;
  color: #67c23a;
}

.result-banner.fail {
  background: #fef0f0;
  border: 1px solid #fde2e2;
  color: #f56c6c;
}

.res-title {
  font-size: 16px;
  font-weight: 700;
}

.res-desc {
  font-size: 12px;
  margin-top: 4px;
}

.cert-box {
  padding: 10px;
}

.cert-title {
  text-align: center;
  font-size: 16px;
  font-weight: 700;
  color: #303133;
  margin-bottom: 12px;
}
</style>