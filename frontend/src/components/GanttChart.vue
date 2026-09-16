<template>
  <div class="gantt-chart-container">
    <!-- 头部概览与指标卡片 -->
    <div
      v-if="summary"
      class="gantt-summary-header"
    >
      <div class="summary-left">
        <div class="job-badge">
          <span class="job-tag">{{ summary.job_no || 'T26012' }}</span>
          <h3 class="project-title">
            {{ summary.project_name || '非标装备定制项目' }}
          </h3>
          <el-tag
            size="small"
            type="info"
            effect="plain"
          >
            {{ summary.customer_name || '重点客户' }}
          </el-tag>
        </div>
        <div class="meta-row">
          <span>计划总工期: <strong>{{ summary.total_planned_days || 45 }}</strong> 工作日</span>
          <span class="divider">|</span>
          <span>计划交付日: <strong>{{ summary.planned_delivery_date || '-' }}</strong></span>
          <span class="divider">|</span>
          <span>合同承诺期: <strong style="color: #409eff;">{{ summary.contract_delivery_date || '-' }}</strong></span>
        </div>
      </div>

      <div class="summary-right">
        <div class="progress-block">
          <div class="progress-label">
            <span>全生命周期完成度</span>
            <span class="progress-num">{{ summary.overall_progress || 0 }}%</span>
          </div>
          <el-progress
            :percentage="summary.overall_progress || 0"
            :status="summary.overall_progress === 100 ? 'success' : undefined"
            :stroke-width="10"
            style="width: 180px;"
          />
        </div>
        <div class="status-badge">
          <el-tag
            :type="summary.overall_status === 'COMPLETED' ? 'success' : (summary.overall_status === 'DELAYED' ? 'danger' : 'primary')"
            size="large"
            effect="dark"
          >
            {{ summary.overall_status === 'COMPLETED' ? '已全线交付' : (summary.overall_status === 'DELAYED' ? '存在延期预警' : '按计划受控推进中') }}
          </el-tag>
        </div>
      </div>
    </div>

    <!-- 工具栏与图例 -->
    <div class="gantt-toolbar">
      <div class="toolbar-left">
        <el-radio-group
          v-model="viewMode"
          size="small"
        >
          <el-radio-button value="day">
            按天日历
          </el-radio-button>
          <el-radio-button value="week">
            按周汇总
          </el-radio-button>
        </el-radio-group>

        <el-checkbox
          v-model="onlyCritical"
          label="仅看关键路径 (Critical Path)"
          border
          size="small"
          style="margin-left: 12px;"
        />
      </div>

      <!-- 图例说明 -->
      <div class="toolbar-legend">
        <div class="legend-item">
          <span class="legend-box plan-box" />计划基准 (Planned)
        </div>
        <div class="legend-item">
          <span class="legend-box actual-done" />实际完成 (100%)
        </div>
        <div class="legend-item">
          <span class="legend-box actual-progress" />实际进行中
        </div>
        <div class="legend-item">
          <span class="legend-box actual-delayed" />工期延误
        </div>
        <div class="legend-item">
          <span class="legend-diamond">◆</span>关键里程碑
        </div>
        <div class="legend-item">
          <span class="legend-line today-line" />今日红线
        </div>
      </div>
    </div>

    <!-- 甘特图双分栏主容器 (左侧WBS列表 + 右侧时间横道图) -->
    <div class="gantt-main-board">
      <!-- 左侧 WBS 任务列表 -->
      <div class="gantt-wbs-column">
        <div class="wbs-header">
          <div class="col-stage">
            阶段
          </div>
          <div class="col-name">
            工步与关键任务
          </div>
          <div class="col-owner">
            责任人
          </div>
          <div class="col-doc">
            核心单据
          </div>
          <div class="col-status">
            状态
          </div>
        </div>
        <div class="wbs-body">
          <div
            v-for="task in filteredTasks"
            :key="task.task_id"
            class="wbs-row"
            :class="{ 'is-critical-row': task.is_critical, 'is-active-row': hoveredTaskId === task.task_id }"
            @mouseenter="hoveredTaskId = task.task_id"
            @mouseleave="hoveredTaskId = null"
            @click="handleTaskClick(task)"
          >
            <div class="col-stage">
              <span class="stage-num">P{{ task.stage_no }}</span>
            </div>
            <div
              class="col-name"
              :title="task.name"
            >
              <span
                v-if="task.is_critical"
                class="crit-tag"
              >CRIT</span>
              <span class="task-title-text">{{ task.name }}</span>
            </div>
            <div
              class="col-owner"
              :title="task.assignee"
            >
              {{ task.assignee }}
            </div>
            <div class="col-doc">
              <el-tag
                v-if="task.doc_no"
                size="small"
                type="info"
                effect="plain"
                class="doc-tag"
              >
                {{ task.doc_no }}
              </el-tag>
              <span
                v-else
                class="empty-cell"
              >-</span>
            </div>
            <div class="col-status">
              <el-tag
                size="small"
                :type="getStatusType(task.status)"
              >
                {{ getStatusName(task.status) }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧 时间轴与双轨横道图 -->
      <div
        ref="timelineScrollRef"
        class="gantt-timeline-column"
      >
        <div
          class="timeline-wrapper"
          :style="{ width: `${totalTimelineWidth}px` }"
        >
          <!-- 顶部时间刻度表头 -->
          <div class="timeline-header">
            <div
              v-for="(slot, idx) in timeSlots"
              :key="idx"
              class="time-slot"
              :class="{ 'is-weekend': slot.isWeekend, 'is-today-slot': slot.isToday }"
              :style="{ width: `${slotWidth}px` }"
            >
              <div class="slot-month">
                {{ slot.monthLabel }}
              </div>
              <div class="slot-date">
                {{ slot.dateLabel }}
              </div>
            </div>
          </div>

          <!-- 今日垂直红线 -->
          <div
            v-if="todayOffsetPx !== null"
            class="today-marker-line"
            :style="{ left: `${todayOffsetPx}px` }"
          >
            <span class="today-marker-badge">今日</span>
          </div>

          <!-- 任务条形区域 -->
          <div class="timeline-body">
            <div
              v-for="task in filteredTasks"
              :key="task.task_id"
              class="timeline-row"
              :class="{ 'is-active-row': hoveredTaskId === task.task_id }"
              @mouseenter="hoveredTaskId = task.task_id"
              @mouseleave="hoveredTaskId = null"
              @click="handleTaskClick(task)"
            >
              <!-- 辅助网格竖线 -->
              <div
                v-for="(slot, sIdx) in timeSlots"
                :key="sIdx"
                class="row-grid-cell"
                :class="{ 'is-weekend': slot.isWeekend }"
                :style="{ width: `${slotWidth}px` }"
              />

              <!-- 上轨：计划基准条 (Planned Baseline) -->
              <div
                class="bar-plan"
                :style="getPlanBarStyle(task)"
                :title="`计划工期: ${task.planned_start} 至 ${task.planned_end} (${task.planned_days}天)`"
              >
                <span class="bar-label-plan">{{ task.planned_days }}d</span>
              </div>

              <!-- 下轨：实际进度条 (Actual Bar) -->
              <div
                v-if="task.actual_start"
                class="bar-actual"
                :class="getActualBarClass(task)"
                :style="getActualBarStyle(task)"
              >
                <!-- 进度填充层 -->
                <div
                  class="bar-progress-fill"
                  :style="{ width: `${task.progress}%` }"
                />
                <span class="bar-label-actual">
                  {{ task.progress }}%
                  <span
                    v-if="task.delay_days > 0"
                    class="delay-warn"
                  >+{{ task.delay_days }}d</span>
                </span>
              </div>

              <!-- 里程碑菱形节点 (Milestone) -->
              <div
                v-if="task.is_milestone"
                class="milestone-diamond"
                :style="getMilestoneStyle(task)"
                :title="`里程碑: ${task.name}`"
              >
                ◆
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import dayjs from 'dayjs'

interface TaskItem {
  stage_no: number
  task_id: string
  name: string
  assignee: string
  planned_start: string
  planned_end: string
  planned_days: number
  actual_start: string | null
  actual_end: string | null
  progress: number
  status: string
  is_critical: boolean
  is_milestone: boolean
  deliverable: string
  doc_no: string | null
  delay_days: number
}

interface SummaryInfo {
  job_no?: string
  project_name?: string
  customer_name?: string
  start_date?: string
  planned_delivery_date?: string
  contract_delivery_date?: string
  total_planned_days?: number
  completed_stages?: number
  total_stages?: number
  overall_progress?: number
  overall_status?: string
}

const props = withDefaults(
  defineProps<{
    tasks?: TaskItem[]
    summary?: SummaryInfo | null
  }>(),
  {
    tasks: () => [],
    summary: null
  }
)

const emit = defineEmits<{
  (e: 'task-click', task: TaskItem): void
}>()

const viewMode = ref<'day' | 'week'>('day')
const onlyCritical = ref(false)
const hoveredTaskId = ref<string | null>(null)
const timelineScrollRef = ref<HTMLElement | null>(null)

// 过滤任务
const filteredTasks = computed(() => {
  if (onlyCritical.value) {
    return (props.tasks || []).filter(t => t.is_critical)
  }
  return props.tasks || []
})

// 计算时间轴范围
const dateRange = computed(() => {
  const allDates: string[] = []
  props.tasks.forEach(t => {
    if (t.planned_start) allDates.push(t.planned_start)
    if (t.planned_end) allDates.push(t.planned_end)
    if (t.actual_start) allDates.push(t.actual_start)
    if (t.actual_end) allDates.push(t.actual_end)
  })

  // 加入今天
  allDates.push(dayjs().format('YYYY-MM-DD'))

  if (allDates.length === 0) {
    const today = dayjs()
    return {
      startDate: today.subtract(2, 'day'),
      endDate: today.add(45, 'day'),
      totalDays: 48
    }
  }

  allDates.sort()
  const minDate = dayjs(allDates[0]).subtract(2, 'day')
  const maxDate = dayjs(allDates[allDates.length - 1]).add(5, 'day')
  const totalDays = maxDate.diff(minDate, 'day') + 1

  return {
    startDate: minDate,
    endDate: maxDate,
    totalDays: Math.max(totalDays, 45)
  }
})

// 每个刻度槽的像素宽度
const slotWidth = computed(() => (viewMode.value === 'day' ? 36 : 84))

// 生成时间刻度列表
const timeSlots = computed(() => {
  const { startDate, totalDays } = dateRange.value
  const slots: Array<{
    dateStr: string
    monthLabel: string
    dateLabel: string
    isWeekend: boolean
    isToday: boolean
  }> = []

  const todayStr = dayjs().format('YYYY-MM-DD')

  if (viewMode.value === 'day') {
    for (let i = 0; i < totalDays; i++) {
      const d = startDate.add(i, 'day')
      const dStr = d.format('YYYY-MM-DD')
      const dayOfWeek = d.day()
      slots.push({
        dateStr: dStr,
        monthLabel: d.format('MM月'),
        dateLabel: d.format('DD'),
        isWeekend: dayOfWeek === 0 || dayOfWeek === 6,
        isToday: dStr === todayStr
      })
    }
  } else {
    // 按周
    const totalWeeks = Math.ceil(totalDays / 7)
    for (let w = 0; w < totalWeeks; w++) {
      const d = startDate.add(w * 7, 'day')
      const endD = d.add(6, 'day')
      slots.push({
        dateStr: d.format('YYYY-MM-DD'),
        monthLabel: `${d.format('MM/DD')}~${endD.format('MM/DD')}`,
        dateLabel: `第 ${w + 1} 周`,
        isWeekend: false,
        isToday: dayjs().isAfter(d.subtract(1, 'day')) && dayjs().isBefore(endD.add(1, 'day'))
      })
    }
  }
  return slots
})

const totalTimelineWidth = computed(() => timeSlots.value.length * slotWidth.value)

// 计算“今日”像素偏移
const todayOffsetPx = computed(() => {
  const { startDate } = dateRange.value
  const today = dayjs()
  const daysDiff = today.diff(startDate, 'day', true)
  if (daysDiff < 0) return null

  if (viewMode.value === 'day') {
    return Math.round(daysDiff * slotWidth.value)
  } else {
    return Math.round((daysDiff / 7) * slotWidth.value)
  }
})

// 计算计划条位置
const getPlanBarStyle = (task: TaskItem) => {
  const { startDate } = dateRange.value
  const pStart = dayjs(task.planned_start)
  const pEnd = dayjs(task.planned_end)
  const startDiff = pStart.diff(startDate, 'day')
  const duration = Math.max(pEnd.diff(pStart, 'day'), 1)

  let left = 0
  let width = 0
  if (viewMode.value === 'day') {
    left = startDiff * slotWidth.value
    width = duration * slotWidth.value
  } else {
    left = (startDiff / 7) * slotWidth.value
    width = (duration / 7) * slotWidth.value
  }

  return {
    left: `${Math.max(0, left)}px`,
    width: `${Math.max(width, 24)}px`
  }
}

// 计算实际条位置
const getActualBarStyle = (task: TaskItem) => {
  const { startDate } = dateRange.value
  if (!task.actual_start) return { display: 'none' }

  const aStart = dayjs(task.actual_start)
  const aEnd = task.actual_end ? dayjs(task.actual_end) : dayjs()
  const startDiff = aStart.diff(startDate, 'day')
  const duration = Math.max(aEnd.diff(aStart, 'day'), 1)

  let left = 0
  let width = 0
  if (viewMode.value === 'day') {
    left = startDiff * slotWidth.value
    width = duration * slotWidth.value
  } else {
    left = (startDiff / 7) * slotWidth.value
    width = (duration / 7) * slotWidth.value
  }

  return {
    left: `${Math.max(0, left)}px`,
    width: `${Math.max(width, 28)}px`
  }
}

const getActualBarClass = (task: TaskItem) => {
  if (task.status === 'COMPLETED') return 'is-done'
  if (task.status === 'DELAYED' || task.delay_days > 0) return 'is-delayed'
  return 'is-in-progress'
}

// 计算里程碑菱形位置
const getMilestoneStyle = (task: TaskItem) => {
  const { startDate } = dateRange.value
  const targetDate = task.actual_end ? dayjs(task.actual_end) : dayjs(task.planned_end)
  const diff = targetDate.diff(startDate, 'day')

  let left = 0
  if (viewMode.value === 'day') {
    left = diff * slotWidth.value + slotWidth.value / 2
  } else {
    left = (diff / 7) * slotWidth.value + slotWidth.value / 2
  }

  return {
    left: `${left}px`
  }
}

const getStatusType = (status: string) => {
  const map: Record<string, string> = {
    COMPLETED: 'success',
    IN_PROGRESS: 'primary',
    DELAYED: 'danger',
    PENDING: 'info'
  }
  return map[status] || 'info'
}

const getStatusName = (status: string) => {
  const map: Record<string, string> = {
    COMPLETED: '已完工',
    IN_PROGRESS: '进行中',
    DELAYED: '延期待审',
    PENDING: '未开始'
  }
  return map[status] || status
}

const handleTaskClick = (task: TaskItem) => {
  emit('task-click', task)
}
</script>

<style scoped>
.gantt-chart-container {
  background-color: #ffffff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.04);
  padding: 16px;
  overflow: hidden;
}

/* 头部汇总卡片 */
.gantt-summary-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: linear-gradient(135deg, #f0f7ff 0%, #fdfdfd 100%);
  border: 1px solid #d9ecff;
  border-radius: 6px;
  padding: 14px 20px;
  margin-bottom: 14px;
}

.summary-left .job-badge {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 6px;
}

.job-tag {
  background: #409eff;
  color: #fff;
  font-weight: 700;
  font-size: 13px;
  padding: 2px 8px;
  border-radius: 4px;
  letter-spacing: 0.5px;
}

.project-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: #303133;
}

.meta-row {
  font-size: 13px;
  color: #606266;
  display: flex;
  gap: 8px;
}

.meta-row .divider {
  color: #dcdfe6;
}

.summary-right {
  display: flex;
  align-items: center;
  gap: 24px;
}

.progress-block {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.progress-label {
  font-size: 12px;
  color: #909399;
  display: flex;
  gap: 6px;
}

.progress-num {
  font-weight: 700;
  color: #409eff;
}

/* 工具栏 */
.gantt-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 0 14px 0;
  border-bottom: 1px solid #f2f6fc;
  margin-bottom: 12px;
}

.toolbar-left {
  display: flex;
  align-items: center;
}

.toolbar-legend {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 12px;
  color: #606266;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend-box {
  display: inline-block;
  width: 14px;
  height: 8px;
  border-radius: 2px;
}

.plan-box {
  background-color: #d9ecff;
  border: 1px dashed #409eff;
}

.actual-done {
  background-color: #67c23a;
}

.actual-progress {
  background-color: #409eff;
}

.actual-delayed {
  background-color: #f56c6c;
}

.legend-diamond {
  color: #e6a23c;
  font-size: 14px;
  line-height: 1;
}

.today-line {
  display: inline-block;
  width: 2px;
  height: 12px;
  background-color: #f56c6c;
}

/* 主面板双栏布局 */
.gantt-main-board {
  display: flex;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  overflow: hidden;
  position: relative;
}

/* 左侧 WBS 列表 */
.gantt-wbs-column {
  width: 440px;
  flex-shrink: 0;
  border-right: 2px solid #dcdfe6;
  background: #fafafa;
  z-index: 2;
}

.wbs-header {
  height: 48px;
  display: flex;
  align-items: center;
  font-size: 12px;
  font-weight: 700;
  color: #606266;
  background: #f5f7fa;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 8px;
}

.wbs-body .wbs-row {
  height: 46px;
  display: flex;
  align-items: center;
  font-size: 12px;
  color: #303133;
  border-bottom: 1px solid #ebeef5;
  padding: 0 8px;
  cursor: pointer;
  transition: background 0.15s ease;
}

.wbs-row:hover,
.wbs-row.is-active-row {
  background: #ecf5ff;
}

.wbs-row.is-critical-row {
  background: #fffbf0;
}

.col-stage {
  width: 44px;
  text-align: center;
}

.stage-num {
  font-size: 11px;
  font-weight: 700;
  color: #909399;
}

.col-name {
  width: 160px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  display: flex;
  align-items: center;
  gap: 4px;
}

.crit-tag {
  background: #f56c6c;
  color: #fff;
  font-size: 9px;
  padding: 1px 4px;
  border-radius: 2px;
  font-weight: 700;
}

.task-title-text {
  font-weight: 500;
}

.col-owner {
  width: 90px;
  font-size: 11px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.col-doc {
  width: 80px;
}

.doc-tag {
  max-width: 75px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.empty-cell {
  color: #c0c4cc;
  font-size: 11px;
}

.col-status {
  width: 66px;
  text-align: center;
}

/* 右侧 时间轴 */
.gantt-timeline-column {
  flex: 1;
  overflow-x: auto;
  overflow-y: hidden;
  background: #ffffff;
  position: relative;
}

.timeline-wrapper {
  position: relative;
}

.timeline-header {
  height: 48px;
  display: flex;
  border-bottom: 1px solid #e4e7ed;
  background: #f5f7fa;
}

.time-slot {
  flex-shrink: 0;
  text-align: center;
  border-right: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  justify-content: center;
  font-size: 11px;
}

.time-slot.is-weekend {
  background-color: #fafafa;
}

.time-slot.is-today-slot {
  background-color: #fef0f0;
}

.slot-month {
  color: #909399;
  font-size: 10px;
}

.slot-date {
  font-weight: 700;
  color: #606266;
}

/* 今日垂线 */
.today-marker-line {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 2px;
  background-color: #f56c6c;
  z-index: 10;
  pointer-events: none;
}

.today-marker-badge {
  position: absolute;
  top: 0;
  left: -14px;
  background: #f56c6c;
  color: #fff;
  font-size: 10px;
  padding: 1px 4px;
  border-radius: 2px;
  font-weight: 700;
}

/* 任务横道行 */
.timeline-body .timeline-row {
  height: 46px;
  position: relative;
  border-bottom: 1px solid #ebeef5;
  display: flex;
  cursor: pointer;
  transition: background 0.15s ease;
}

.timeline-row:hover,
.timeline-row.is-active-row {
  background: #f5f9ff;
}

.row-grid-cell {
  flex-shrink: 0;
  border-right: 1px solid #f2f6fc;
  height: 100%;
}

.row-grid-cell.is-weekend {
  background-color: #fafafa;
}

/* 计划条 (上轨) */
.bar-plan {
  position: absolute;
  top: 6px;
  height: 12px;
  background-color: #ecf5ff;
  border: 1px dashed #409eff;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 4px;
  z-index: 3;
}

.bar-label-plan {
  font-size: 9px;
  color: #409eff;
  font-weight: 600;
}

/* 实际条 (下轨) */
.bar-actual {
  position: absolute;
  top: 22px;
  height: 18px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 6px;
  z-index: 4;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.12);
  overflow: hidden;
}

.bar-actual.is-done {
  background: #67c23a;
  color: #fff;
}

.bar-actual.is-in-progress {
  background: #409eff;
  color: #fff;
}

.bar-actual.is-delayed {
  background: #f56c6c;
  color: #fff;
}

.bar-progress-fill {
  position: absolute;
  top: 0;
  left: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.25);
  pointer-events: none;
}

.bar-label-actual {
  position: relative;
  z-index: 5;
  font-size: 10px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.delay-warn {
  margin-left: 4px;
  background: rgba(0, 0, 0, 0.25);
  padding: 1px 4px;
  border-radius: 2px;
}

/* 里程碑菱形 */
.milestone-diamond {
  position: absolute;
  top: 14px;
  transform: translateX(-50%);
  color: #e6a23c;
  font-size: 18px;
  line-height: 1;
  z-index: 6;
  text-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}
</style>
