<template>
  <div
    class="andon-board-container"
    :class="{ 'is-fullscreen': isFullscreen }"
  >
    <!-- 顶部工业监控面板 Header -->
    <div class="board-header">
      <div class="header-left">
        <div class="header-title">
          <el-icon class="title-icon">
            <Warning />
          </el-icon>
          <span>MES 现场安灯 (Andon) 监控大屏与超时升级中心</span>
        </div>
        <el-tag
          effect="dark"
          type="danger"
          class="live-tag"
        >
          <span class="pulse-dot" /> 实时监控中
        </el-tag>
      </div>

      <div class="header-center">
        <div class="realtime-clock">
          <el-icon><Timer /></el-icon>
          <span>{{ currentTime }}</span>
        </div>
      </div>

      <div class="header-right">
        <el-select
          v-model="autoRefreshInterval"
          placeholder="刷新频率"
          size="default"
          style="width: 120px"
          @change="resetTimer"
        >
          <el-option
            label="手动刷新"
            :value="0"
          />
          <el-option
            label="10秒轮询"
            :value="10"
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
          @click="fetchData"
        >
          <el-icon><Refresh /></el-icon> 刷新
        </el-button>

        <el-button
          type="warning"
          :loading="checkingEscalation"
          @click="handleCheckEscalation"
        >
          <el-icon><TopRight /></el-icon> 超时升级巡检
        </el-button>

        <el-button
          type="danger"
          @click="openTriggerDialog"
        >
          <el-icon><Plus /></el-icon> 发起安灯呼叫
        </el-button>

        <el-button @click="toggleFullscreen">
          <el-icon><FullScreen /></el-icon> {{ isFullscreen ? '退出全屏' : '大屏全屏' }}
        </el-button>
      </div>
    </div>

    <!-- 核心指标统计卡片区 -->
    <div class="stats-cards-row">
      <div class="stat-card total">
        <div class="card-icon">
          <Bell />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ stats.active_count }}
          </div>
          <div class="stat-label">
            未闭环异常总数
          </div>
        </div>
      </div>

      <div class="stat-card triggered">
        <div class="card-icon">
          <WarningFilled />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ stats.triggered_count }}
          </div>
          <div class="stat-label">
            待响应 (呼叫中)
          </div>
        </div>
      </div>

      <div class="stat-card responded">
        <div class="card-icon">
          <Tools />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ stats.responded_count }}
          </div>
          <div class="stat-label">
            现场处置中
          </div>
        </div>
      </div>

      <div class="stat-card escalated">
        <div class="card-icon">
          <TopRight />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ stats.escalated_count }}
          </div>
          <div class="stat-label">
            超时升级告警
          </div>
        </div>
      </div>

      <div class="stat-card resolved">
        <div class="card-icon">
          <CircleCheck />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ stats.resolved_count }}
          </div>
          <div class="stat-label">
            已消警待闭环
          </div>
        </div>
      </div>

      <div class="stat-card today">
        <div class="card-icon">
          <Calendar />
        </div>
        <div class="card-info">
          <div class="stat-value">
            {{ totalCount }}
          </div>
          <div class="stat-label">
            累计事件记录
          </div>
        </div>
      </div>
    </div>

    <!-- 车间工位矩阵运行热力图 (红/黄/绿状态) -->
    <div class="station-grid-card">
      <div class="section-header">
        <div class="section-title">
          <el-icon><Cpu /></el-icon>
          <span>车间工作中心与工位运行热力矩阵</span>
          <span class="section-subtitle">(点击工位可快速联动筛选下方事件)</span>
        </div>
        <div class="legend-group">
          <span class="legend-item"><i class="dot dot-running" /> 运行正常</span>
          <span class="legend-item"><i class="dot dot-alarm" /> 异常报警中</span>
          <span class="legend-item"><i class="dot dot-fault" /> 严重停线中</span>
        </div>
      </div>

      <div
        v-loading="loadingStations"
        class="station-grid"
      >
        <div
          v-for="st in stations"
          :key="st.id"
          class="station-box"
          :class="[getStationStatusClass(st), { 'is-selected': filterWorkCenterId === st.id }]"
          @click="toggleStationFilter(st.id)"
        >
          <div class="box-top">
            <span class="st-code">{{ st.center_code }}</span>
            <span class="st-badge">{{ getStationStatusLabel(st) }}</span>
          </div>
          <div class="box-name">
            {{ st.center_name }}
          </div>
          <div class="box-bottom">
            <span class="st-type">{{ formatCenterType(st.center_type) }}</span>
            <span
              v-if="st.active_andon_count > 0"
              class="st-alarms"
            >
              <el-icon><WarningFilled /></el-icon> {{ st.active_andon_count }} 异常
            </span>
            <span
              v-else
              class="st-ok"
            >
              <el-icon><CircleCheck /></el-icon> 正常
            </span>
          </div>
        </div>
      </div>
    </div>

    <!-- 下方安灯事件流水台账与操作管理 -->
    <div class="events-table-card">
      <!-- 过滤与搜索工具栏 -->
      <div class="table-toolbar">
        <div class="toolbar-left">
          <el-select
            v-model="filterWorkCenterId"
            placeholder="所属工位"
            clearable
            style="width: 180px"
            @change="handleFilterChange"
          >
            <el-option
              v-for="st in stations"
              :key="st.id"
              :label="`${st.center_code} ${st.center_name}`"
              :value="st.id"
            />
          </el-select>

          <el-select
            v-model="filterEventType"
            placeholder="异常类别"
            clearable
            style="width: 140px"
            @change="handleFilterChange"
          >
            <el-option
              label="缺料预警 (MATERIAL)"
              value="MATERIAL"
            />
            <el-option
              label="设备故障 (EQUIPMENT)"
              value="EQUIPMENT"
            />
            <el-option
              label="质量异常 (QUALITY)"
              value="QUALITY"
            />
            <el-option
              label="工艺图纸 (TECHNICAL)"
              value="TECHNICAL"
            />
            <el-option
              label="安全风险 (SAFETY)"
              value="SAFETY"
            />
          </el-select>

          <el-select
            v-model="filterSeverity"
            placeholder="严重程度"
            clearable
            style="width: 130px"
            @change="handleFilterChange"
          >
            <el-option
              label="普通 (NORMAL)"
              value="NORMAL"
            />
            <el-option
              label="紧急 (URGENT)"
              value="URGENT"
            />
            <el-option
              label="严重 (CRITICAL)"
              value="CRITICAL"
            />
          </el-select>

          <el-select
            v-model="filterStatus"
            placeholder="处置状态"
            clearable
            style="width: 140px"
            @change="handleFilterChange"
          >
            <el-option
              label="待响应 (TRIGGERED)"
              value="TRIGGERED"
            />
            <el-option
              label="处置中 (RESPONDED)"
              value="RESPONDED"
            />
            <el-option
              label="已排除 (RESOLVED)"
              value="RESOLVED"
            />
            <el-option
              label="已闭环 (CLOSED)"
              value="CLOSED"
            />
          </el-select>

          <el-input
            v-model="searchKeyword"
            placeholder="搜索单号/标题/上报人..."
            clearable
            style="width: 220px"
            @keyup.enter="handleFilterChange"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>

          <el-button
            type="primary"
            @click="handleFilterChange"
          >
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="resetFilters">
            重置
          </el-button>
        </div>

        <div class="toolbar-right">
          <span
            v-if="filterWorkCenterId"
            class="filter-tip"
          >
            已联动工位: <el-tag
              size="small"
              closable
              @close="filterWorkCenterId = null; handleFilterChange()"
            >ID {{ filterWorkCenterId }}</el-tag>
          </span>
        </div>
      </div>

      <!-- 数据表格 -->
      <el-table
        v-loading="loadingEvents"
        :data="eventList"
        border
        stripe
        style="width: 100%"
        class="andon-table"
        :row-class-name="tableRowClassName"
      >
        <el-table-column
          prop="event_no"
          label="安灯单号"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <span class="mono-code">{{ row.event_no }}</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="work_center_name"
          label="呼叫工位"
          width="150"
        >
          <template #default="{ row }">
            <div class="station-cell">
              <span class="sc-name">{{ row.work_center_name || '工位#' + row.work_center_id }}</span>
              <span class="sc-code">{{ row.work_center_code }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="在制单据/工序"
          width="160"
        >
          <template #default="{ row }">
            <div
              v-if="row.traveler_no"
              class="traveler-cell"
            >
              <span class="trv-tag">{{ row.traveler_no }}</span>
              <span
                v-if="row.operation_name"
                class="op-tag"
              >{{ row.operation_name }}</span>
            </div>
            <span
              v-else
              class="text-muted"
            >无单据绑定</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="event_type"
          label="类别"
          width="105"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getEventTypeTag(row.event_type)"
              effect="plain"
            >
              {{ formatEventType(row.event_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="severity"
          label="紧急度"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getSeverityTag(row.severity)"
              effect="dark"
            >
              {{ formatSeverity(row.severity) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="升级阶梯"
          width="125"
          align="center"
        >
          <template #default="{ row }">
            <div
              class="escalation-badge"
              :class="'level-' + row.escalation_level"
            >
              <span
                v-if="row.escalation_level > 1"
                class="esc-icon"
              >⚡</span>
              <span>{{ formatEscalationLevel(row.escalation_level) }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="title"
          label="异常标题与描述"
          min-width="200"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div class="title-cell">
              <span class="t-main">{{ row.title }}</span>
              <span
                v-if="row.description"
                class="t-desc"
              >{{ row.description }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="status"
          label="状态"
          width="105"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getStatusTag(row.status)"
              effect="light"
            >
              {{ formatStatus(row.status) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="呼叫人 / 时间"
          width="155"
        >
          <template #default="{ row }">
            <div class="time-cell">
              <span>{{ row.reporter_name }}</span>
              <span class="time-sub">{{ formatDateTime(row.created_at) }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="响应人 / 时间"
          width="155"
        >
          <template #default="{ row }">
            <div
              v-if="row.responder_name"
              class="time-cell"
            >
              <span>{{ row.responder_name }}</span>
              <span class="time-sub">{{ formatDateTime(row.response_time) }}</span>
            </div>
            <span
              v-else
              class="text-muted"
            >待响应</span>
          </template>
        </el-table-column>

        <el-table-column
          label="处置/停机"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <span
              v-if="row.downtime_minutes > 0"
              class="downtime-text"
            >
              {{ row.downtime_minutes }} min
            </span>
            <span
              v-else
              class="text-muted"
            >-</span>
          </template>
        </el-table-column>

        <el-table-column
          label="操作协同"
          width="220"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <!-- 待响应 -> 接单响应 -->
            <el-button
              v-if="row.status === 'TRIGGERED'"
              type="warning"
              size="small"
              @click="openRespondDialog(row)"
            >
              接单响应
            </el-button>

            <!-- 处置中 -> 排除消警 -->
            <el-button
              v-if="row.status === 'RESPONDED'"
              type="success"
              size="small"
              @click="openResolveDialog(row)"
            >
              排除消警
            </el-button>

            <!-- 已排除 -> 闭环归档 -->
            <el-button
              v-if="row.status === 'RESOLVED'"
              type="primary"
              size="small"
              @click="handleCloseEvent(row)"
            >
              闭环归档
            </el-button>

            <el-button
              size="small"
              link
              type="primary"
              @click="viewDetail(row)"
            >
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="table-pagination">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="totalCount"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchEvents"
          @current-change="fetchEvents"
        />
      </div>
    </div>

    <!-- ==================== 发起安灯呼叫弹窗 ==================== -->
    <el-dialog
      v-model="triggerDialogVisible"
      title="车间现场发起安灯 (Andon) 呼叫"
      width="580px"
      destroy-on-close
    >
      <el-form
        ref="triggerFormRef"
        :model="triggerForm"
        :rules="triggerRules"
        label-position="top"
      >
        <el-form-item
          label="发生工位 / 工作中心:"
          prop="work_center_id"
        >
          <el-select
            v-model="triggerForm.work_center_id"
            placeholder="请选择异常发生的工位"
            style="width: 100%"
            filterable
          >
            <el-option
              v-for="st in stations"
              :key="st.id"
              :label="`${st.center_code} - ${st.center_name}`"
              :value="st.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="异常类别:"
          prop="event_type"
        >
          <el-radio-group v-model="triggerForm.event_type">
            <el-radio-button label="MATERIAL">
              缺料预警
            </el-radio-button>
            <el-radio-button label="EQUIPMENT">
              设备故障
            </el-radio-button>
            <el-radio-button label="QUALITY">
              质量异常
            </el-radio-button>
            <el-radio-button label="TECHNICAL">
              工艺图纸
            </el-radio-button>
            <el-radio-button label="SAFETY">
              安全环保
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          label="紧急严重程度:"
          prop="severity"
        >
          <el-radio-group v-model="triggerForm.severity">
            <el-radio-button label="NORMAL">
              普通 (不影响开机)
            </el-radio-button>
            <el-radio-button label="URGENT">
              紧急 (急需支援)
            </el-radio-button>
            <el-radio-button label="CRITICAL">
              严重 (立即停线)
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          label="异常简要标题:"
          prop="title"
        >
          <el-input
            v-model="triggerForm.title"
            placeholder="例如：主轴变频器跳闸报警 / 缺少 M12 高压双头螺栓"
          />
        </el-form-item>

        <el-form-item
          label="详细情况描述:"
          prop="description"
        >
          <el-input
            v-model="triggerForm.description"
            type="textarea"
            :rows="3"
            placeholder="详细描述异常现象、故障代码或缺料型号，系统将通过钉钉待办推送至对应班组长"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="triggerDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="danger"
          :loading="submittingTrigger"
          @click="submitTrigger"
        >
          确认呼叫发出
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 接单响应弹窗 ==================== -->
    <el-dialog
      v-model="respondDialogVisible"
      title="安灯现场接单响应签到"
      width="480px"
      destroy-on-close
    >
      <div
        v-if="activeEvent"
        class="respond-hint"
      >
        <p><strong>异常单号:</strong> {{ activeEvent.event_no }}</p>
        <p><strong>工位:</strong> {{ activeEvent.work_center_name }}</p>
        <p><strong>标题:</strong> {{ activeEvent.title }}</p>
      </div>
      <el-form label-position="top">
        <el-form-item label="接单到场排查备注 (选填):">
          <el-input
            v-model="respondForm.notes"
            type="textarea"
            :rows="3"
            placeholder="例如：已到达现场，正在排查电气回路与伺服驱动器"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="respondDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="submittingRespond"
          @click="submitRespond"
        >
          确认接单到位
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 排除消警弹窗 ==================== -->
    <el-dialog
      v-model="resolveDialogVisible"
      title="安灯异常排除与消警对策录入"
      width="520px"
      destroy-on-close
    >
      <el-form
        ref="resolveFormRef"
        :model="resolveForm"
        :rules="resolveRules"
        label-position="top"
      >
        <el-form-item
          label="累计工位停机时长 (分钟):"
          prop="downtime_minutes"
        >
          <el-input-number
            v-model="resolveForm.downtime_minutes"
            :min="0"
            :step="5"
            style="width: 100%"
          />
        </el-form-item>

        <el-form-item
          label="根本原因与纠正处置措施:"
          prop="solution"
        >
          <el-input
            v-model="resolveForm.solution"
            type="textarea"
            :rows="4"
            placeholder="请详述故障根因与修复过程（如：紧固接触器端子、更换密封圈、现场微调工艺参数），以便沉淀质量防错知识库"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resolveDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="submittingResolve"
          @click="submitResolve"
        >
          确认排除并消警
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 详情抽屉 ==================== -->
    <el-drawer
      v-model="detailDrawerVisible"
      title="安灯事件全息明细与钉钉协同"
      size="520px"
    >
      <div
        v-if="detailEvent"
        class="detail-drawer-content"
      >
        <el-descriptions
          :column="1"
          border
        >
          <el-descriptions-item label="安灯事件单号">
            <span class="mono-code">{{ detailEvent.event_no }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="工位名称">
            {{ detailEvent.work_center_name }} ({{ detailEvent.work_center_code }})
          </el-descriptions-item>
          <el-descriptions-item label="异常类别">
            <el-tag :type="getEventTypeTag(detailEvent.event_type)">
              {{ formatEventType(detailEvent.event_type) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="紧急等级">
            <el-tag
              :type="getSeverityTag(detailEvent.severity)"
              effect="dark"
            >
              {{ formatSeverity(detailEvent.severity) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="升级阶梯">
            <div
              class="escalation-badge"
              :class="'level-' + detailEvent.escalation_level"
            >
              {{ formatEscalationLevel(detailEvent.escalation_level) }}
            </div>
          </el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag :type="getStatusTag(detailEvent.status)">
              {{ formatStatus(detailEvent.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="关联在制流转卡">
            {{ detailEvent.traveler_no || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="关联合同工序">
            {{ detailEvent.operation_name || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="异常标题">
            <strong>{{ detailEvent.title }}</strong>
          </el-descriptions-item>
          <el-descriptions-item label="详细说明">
            {{ detailEvent.description || '无补充描述' }}
          </el-descriptions-item>
          <el-descriptions-item label="呼叫上报人">
            {{ detailEvent.reporter_name }} ({{ formatDateTime(detailEvent.created_at) }})
          </el-descriptions-item>
          <el-descriptions-item label="到场响应人">
            {{ detailEvent.responder_name ? `${detailEvent.responder_name} (${formatDateTime(detailEvent.response_time)})` : '尚未响应' }}
          </el-descriptions-item>
          <el-descriptions-item label="排除消警人">
            {{ detailEvent.resolved_by_name ? `${detailEvent.resolved_by_name} (${formatDateTime(detailEvent.resolve_time)})` : '尚未排除' }}
          </el-descriptions-item>
          <el-descriptions-item label="处置对策">
            {{ detailEvent.solution || '暂无对策记录' }}
          </el-descriptions-item>
          <el-descriptions-item label="工位停机时长">
            {{ detailEvent.downtime_minutes }} 分钟
          </el-descriptions-item>
          <el-descriptions-item label="钉钉待办任务 ID">
            <span class="mono-code">{{ detailEvent.dingtalk_task_id || '已生成或自动调度' }}</span>
          </el-descriptions-item>
        </el-descriptions>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Warning, Timer, Refresh, TopRight, Plus, FullScreen,
  Bell, WarningFilled, Tools, CircleCheck, Calendar,
  Cpu, Search
} from '@element-plus/icons-vue'
import api from '@/api/http'

// ==================== 全屏与时间时钟 ====================
const isFullscreen = ref(false)
const currentTime = ref('')
let clockTimer: any = null

const updateClock = () => {
  const d = new Date()
  currentTime.value = d.toLocaleString('zh-CN', {
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false
  })
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen().then(() => {
      isFullscreen.value = true
    }).catch(err => {
      ElMessage.warning(`无法进入全屏: ${err.message}`)
    })
  } else {
    document.exitFullscreen().then(() => {
      isFullscreen.value = false
    })
  }
}

// ==================== 轮询定时器 ====================
const autoRefreshInterval = ref(30)
let pollTimer: any = null

const resetTimer = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (autoRefreshInterval.value > 0) {
    pollTimer = setInterval(() => {
      fetchData(false)
    }, autoRefreshInterval.value * 1000)
  }
}

// ==================== 数据状态 ====================
const loadingStations = ref(false)
const loadingEvents = ref(false)
const checkingEscalation = ref(false)

const stations = ref<any[]>([])
const eventList = ref<any[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)

// 筛选字段
const filterWorkCenterId = ref<number | null>(null)
const filterEventType = ref('')
const filterSeverity = ref('')
const filterStatus = ref('')
const searchKeyword = ref('')

// 统计对象
const stats = reactive({
  active_count: 0,
  triggered_count: 0,
  responded_count: 0,
  escalated_count: 0,
  resolved_count: 0,
})

// ==================== 工位状态与热力计算 ====================
const fetchStations = async () => {
  loadingStations.value = true
  try {
    const res = await api.get('/mes/work-centers', { params: { size: 100 } })
    const list = res.items || []

    // 并发获取各工位上下文推导运行状态
    stations.value = await Promise.all(
      list.map(async (st: any) => {
        try {
          const ctx = await api.get(`/mes/stations/${st.id}/context`)
          const andons = ctx.active_andons || []
          return {
            ...st,
            computed_status: ctx.status, // RUNNING, ALARM, FAULT
            active_andon_count: andons.length,
          }
        } catch {
          return {
            ...st,
            computed_status: 'RUNNING',
            active_andon_count: 0,
          }
        }
      })
    )
  } catch (err: any) {
    console.error('获取工位热力矩阵失败', err)
  } finally {
    loadingStations.value = false
  }
}

const getStationStatusClass = (st: any) => {
  if (st.computed_status === 'FAULT') return 'status-fault'
  if (st.computed_status === 'ALARM') return 'status-alarm'
  return 'status-running'
}

const getStationStatusLabel = (st: any) => {
  if (st.computed_status === 'FAULT') return '停线故障'
  if (st.computed_status === 'ALARM') return '安灯报警'
  return '正常运行'
}

const formatCenterType = (type: string) => {
  const map: Record<string, string> = {
    MACHINING: '机械加工',
    ASSEMBLY: '整机装配',
    WELDING: '结构焊接',
    TESTING: '检验与打压',
    PACKING: '包装入库',
  }
  return map[type] || type || '综合工作中心'
}

const toggleStationFilter = (stationId: number) => {
  if (filterWorkCenterId.value === stationId) {
    filterWorkCenterId.value = null
  } else {
    filterWorkCenterId.value = stationId
  }
  handleFilterChange()
}

// ==================== 安灯事件台账拉取 ====================
const fetchEvents = async (silent = false) => {
  if (!silent) loadingEvents.value = true
  try {
    const params: any = {
      page: currentPage.value,
      size: pageSize.value,
    }
    if (filterWorkCenterId.value) params.work_center_id = filterWorkCenterId.value
    if (filterEventType.value) params.event_type = filterEventType.value
    if (filterSeverity.value) params.severity = filterSeverity.value
    if (filterStatus.value) params.status = filterStatus.value
    if (searchKeyword.value) params.keyword = searchKeyword.value

    const res = await api.get('/mes/andon/events', { params })
    eventList.value = res.items || []
    totalCount.value = res.total || 0

    // 计算统计指标
    calculateStats(res.items || [])
  } catch (err: any) {
    if (!silent) ElMessage.error(err.message || '获取安灯事件列表失败')
  } finally {
    if (!silent) loadingEvents.value = false
  }
}

const calculateStats = (items: any[]) => {
  let active = 0
  let trig = 0
  let resp = 0
  let esc = 0
  let resl = 0

  items.forEach(ev => {
    if (ev.status === 'TRIGGERED') {
      active++
      trig++
    } else if (ev.status === 'RESPONDED') {
      active++
      resp++
    } else if (ev.status === 'RESOLVED') {
      resl++
    }
    if (ev.escalation_level > 1 && (ev.status === 'TRIGGERED' || ev.status === 'RESPONDED')) {
      esc++
    }
  })

  stats.active_count = active
  stats.triggered_count = trig
  stats.responded_count = resp
  stats.escalated_count = esc
  stats.resolved_count = resl
}

const handleFilterChange = () => {
  currentPage.value = 1
  fetchEvents()
}

const resetFilters = () => {
  filterWorkCenterId.value = null
  filterEventType.value = ''
  filterSeverity.value = ''
  filterStatus.value = ''
  searchKeyword.value = ''
  handleFilterChange()
}

const fetchData = (silent = false) => {
  fetchStations()
  fetchEvents(silent)
}

// ==================== 超时升级巡检 ====================
const handleCheckEscalation = async () => {
  checkingEscalation.value = true
  try {
    const res = await api.post('/mes/andon/check-escalation')
    ElMessage.success(res?.msg || '安灯升级阶梯巡检执行成功')
    fetchData()
  } catch (err: any) {
    ElMessage.error(err.message || '巡检执行失败')
  } finally {
    checkingEscalation.value = false
  }
}

// ==================== 发起呼叫 ====================
const triggerDialogVisible = ref(false)
const submittingTrigger = ref(false)
const triggerFormRef = ref<any>(null)
const triggerForm = reactive({
  work_center_id: null as number | null,
  event_type: 'EQUIPMENT',
  severity: 'URGENT',
  title: '',
  description: '',
})

const triggerRules = {
  work_center_id: [{ required: true, message: '请选择发生工位', trigger: 'change' }],
  event_type: [{ required: true, message: '请选择异常类别', trigger: 'change' }],
  severity: [{ required: true, message: '请选择紧急程度', trigger: 'change' }],
  title: [{ required: true, message: '请输入异常简要标题', trigger: 'blur' }],
}

const openTriggerDialog = () => {
  triggerForm.work_center_id = filterWorkCenterId.value || (stations.value[0]?.id || null)
  triggerForm.event_type = 'EQUIPMENT'
  triggerForm.severity = 'URGENT'
  triggerForm.title = ''
  triggerForm.description = ''
  triggerDialogVisible.value = true
}

const submitTrigger = async () => {
  if (!triggerFormRef.value) return
  await triggerFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submittingTrigger.value = true
    try {
      await api.post('/mes/andon/trigger', triggerForm)
      ElMessage.success('安灯异常呼叫已发出并触发声光报警！')
      triggerDialogVisible.value = false
      fetchData()
    } catch (err: any) {
      ElMessage.error(err.message || '发起呼叫失败')
    } finally {
      submittingTrigger.value = false
    }
  })
}

// ==================== 接单响应 ====================
const respondDialogVisible = ref(false)
const submittingRespond = ref(false)
const activeEvent = ref<any>(null)
const respondForm = reactive({
  notes: '',
})

const openRespondDialog = (row: any) => {
  activeEvent.value = row
  respondForm.notes = ''
  respondDialogVisible.value = true
}

const submitRespond = async () => {
  if (!activeEvent.value) return
  submittingRespond.value = true
  try {
    await api.post(`/mes/andon/${activeEvent.value.id}/respond`, respondForm)
    ElMessage.success('接单响应成功，已签到排查')
    respondDialogVisible.value = false
    fetchData()
  } catch (err: any) {
    ElMessage.error(err.message || '接单响应失败')
  } finally {
    submittingRespond.value = false
  }
}

// ==================== 排除消警 ====================
const resolveDialogVisible = ref(false)
const submittingResolve = ref(false)
const resolveFormRef = ref<any>(null)
const resolveForm = reactive({
  downtime_minutes: 0,
  solution: '',
})

const resolveRules = {
  solution: [{ required: true, message: '请详细填写根本原因与处置措施', trigger: 'blur' }],
}

const openResolveDialog = (row: any) => {
  activeEvent.value = row
  resolveForm.downtime_minutes = 15
  resolveForm.solution = ''
  resolveDialogVisible.value = true
}

const submitResolve = async () => {
  if (!resolveFormRef.value || !activeEvent.value) return
  await resolveFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submittingResolve.value = true
    try {
      await api.post(`/mes/andon/${activeEvent.value.id}/resolve`, resolveForm)
      ElMessage.success('安灯异常已排除，工位声光报警已解除！')
      resolveDialogVisible.value = false
      fetchData()
    } catch (err: any) {
      ElMessage.error(err.message || '排除消警失败')
    } finally {
      submittingResolve.value = false
    }
  })
}

// ==================== 闭环归档 ====================
const handleCloseEvent = (row: any) => {
  ElMessageBox.confirm(
    `确认将安灯单号 [${row.event_no}] 进行闭环终审归档吗？`,
    '安灯闭环确认',
    {
      confirmButtonText: '确认闭环',
      cancelButtonText: '取消',
      type: 'info',
    }
  ).then(async () => {
    try {
      await api.post(`/mes/andon/${row.id}/close`)
      ElMessage.success('安灯单据已闭环归档')
      fetchData()
    } catch (err: any) {
      ElMessage.error(err.message || '闭环失败')
    }
  }).catch(() => {})
}

// ==================== 详情查看 ====================
const detailDrawerVisible = ref(false)
const detailEvent = ref<any>(null)

const viewDetail = (row: any) => {
  detailEvent.value = row
  detailDrawerVisible.value = true
}

// ==================== 格式化与样式辅助 ====================
const formatEventType = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: '缺料预警',
    EQUIPMENT: '设备故障',
    QUALITY: '质量异常',
    TECHNICAL: '工艺图纸',
    SAFETY: '安全环保',
  }
  return map[type] || type
}

const getEventTypeTag = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: 'warning',
    EQUIPMENT: 'danger',
    QUALITY: 'danger',
    TECHNICAL: 'primary',
    SAFETY: 'info',
  }
  return map[type] || ''
}

const formatSeverity = (sev: string) => {
  const map: Record<string, string> = {
    NORMAL: '普通',
    URGENT: '紧急',
    CRITICAL: '致命停机',
  }
  return map[sev] || sev
}

const getSeverityTag = (sev: string) => {
  const map: Record<string, string> = {
    NORMAL: 'info',
    URGENT: 'warning',
    CRITICAL: 'danger',
  }
  return map[sev] || ''
}

const formatStatus = (st: string) => {
  const map: Record<string, string> = {
    TRIGGERED: '待响应',
    RESPONDED: '处置中',
    RESOLVED: '已消警',
    CLOSED: '已闭环',
  }
  return map[st] || st
}

const getStatusTag = (st: string) => {
  const map: Record<string, string> = {
    TRIGGERED: 'danger',
    RESPONDED: 'warning',
    RESOLVED: 'success',
    CLOSED: 'info',
  }
  return map[st] || ''
}

const formatEscalationLevel = (level: number) => {
  if (level === 3) return 'Lv3 生产副总'
  if (level === 2) return 'Lv2 主任/技术'
  return 'Lv1 现场班组长'
}

const formatDateTime = (val: string) => {
  if (!val) return '-'
  return val.replace('T', ' ').substring(0, 19)
}

const tableRowClassName = ({ row }: { row: any }) => {
  if (row.status === 'TRIGGERED') return 'row-triggered'
  if (row.status === 'RESPONDED') return 'row-responded'
  return ''
}

// ==================== 生命周期钩子 ====================
onMounted(() => {
  updateClock()
  clockTimer = setInterval(updateClock, 1000)
  fetchData()
  resetTimer()
})

onUnmounted(() => {
  if (clockTimer) clearInterval(clockTimer)
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.andon-board-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  background-color: #f0f2f5;
  min-height: calc(100vh - 84px);
  padding: 16px;
  box-sizing: border-box;
}

.andon-board-container.is-fullscreen {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 9999;
  height: 100vh;
  overflow-y: auto;
  background: #141414;
  color: #fff;
}

/* 顶部工业面板 Header */
.board-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #ffffff;
  padding: 16px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.is-fullscreen .board-header {
  background: #1f1f1f;
  color: #fff;
  border: 1px solid #303030;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 700;
  color: #1f2225;
}

.is-fullscreen .header-title {
  color: #e5eaf3;
}

.title-icon {
  font-size: 24px;
  color: #f56c6c;
}

.live-tag {
  display: flex;
  align-items: center;
  gap: 6px;
}

.pulse-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background-color: #fff;
  animation: pulse 1.5s infinite;
}

@keyframes pulse {
  0% { transform: scale(0.95); opacity: 0.8; }
  50% { transform: scale(1.4); opacity: 1; }
  100% { transform: scale(0.95); opacity: 0.8; }
}

.header-center .realtime-clock {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  font-family: monospace;
  color: #409eff;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

/* 统计卡片区 */
.stats-cards-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 14px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  border-radius: 8px;
  background: #fff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
  border-left: 5px solid #dcdfe6;
}

.is-fullscreen .stat-card {
  background: #1f1f1f;
  border: 1px solid #303030;
}

.stat-card.total { border-left-color: #409eff; }
.stat-card.triggered { border-left-color: #f56c6c; }
.stat-card.responded { border-left-color: #e6a23c; }
.stat-card.escalated { border-left-color: #909399; }
.stat-card.resolved { border-left-color: #67c23a; }
.stat-card.today { border-left-color: #8a2be2; }

.card-icon {
  font-size: 28px;
  opacity: 0.85;
}

.stat-card.total .card-icon { color: #409eff; }
.stat-card.triggered .card-icon { color: #f56c6c; }
.stat-card.responded .card-icon { color: #e6a23c; }
.stat-card.escalated .card-icon { color: #ff4d4f; }
.stat-card.resolved .card-icon { color: #67c23a; }
.stat-card.today .card-icon { color: #8a2be2; }

.stat-value {
  font-size: 24px;
  font-weight: 700;
  font-family: monospace;
  line-height: 1.1;
  color: #1a1a1a;
}

.is-fullscreen .stat-value {
  color: #fff;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 4px;
}

/* 工位热力网格卡片 */
.station-grid-card {
  background: #fff;
  padding: 18px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.is-fullscreen .station-grid-card {
  background: #1f1f1f;
  border: 1px solid #303030;
}

.section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.is-fullscreen .section-title {
  color: #e5eaf3;
}

.section-subtitle {
  font-size: 13px;
  color: #909399;
  font-weight: 400;
}

.legend-group {
  display: flex;
  align-items: center;
  gap: 16px;
  font-size: 13px;
  color: #606266;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.dot-running { background-color: #67c23a; }
.dot-alarm { background-color: #e6a23c; }
.dot-fault { background-color: #f56c6c; }

.station-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 14px;
}

.station-box {
  padding: 12px 14px;
  border-radius: 6px;
  background: #fbfbfb;
  border: 1px solid #e4e7ed;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.is-fullscreen .station-box {
  background: #2b2b2b;
  border-color: #3d3d3d;
}

.station-box:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.08);
}

.station-box.is-selected {
  outline: 2px solid #409eff;
}

.station-box.status-running {
  border-top: 4px solid #67c23a;
}

.station-box.status-alarm {
  border-top: 4px solid #e6a23c;
  background: #fdf6ec;
}

.is-fullscreen .station-box.status-alarm {
  background: #392b15;
}

.station-box.status-fault {
  border-top: 4px solid #f56c6c;
  background: #fef0f0;
  animation: border-flash 1.2s infinite;
}

.is-fullscreen .station-box.status-fault {
  background: #3c1919;
}

@keyframes border-flash {
  0% { box-shadow: 0 0 0 0 rgba(245, 108, 108, 0.4); }
  70% { box-shadow: 0 0 0 6px rgba(245, 108, 108, 0); }
  100% { box-shadow: 0 0 0 0 rgba(245, 108, 108, 0); }
}

.box-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.st-code {
  font-family: monospace;
  font-weight: 700;
  font-size: 13px;
  color: #606266;
}

.is-fullscreen .st-code {
  color: #bbb;
}

.st-badge {
  font-size: 11px;
  padding: 1px 6px;
  border-radius: 4px;
}

.status-running .st-badge { background: #e1f3d8; color: #67c23a; }
.status-alarm .st-badge { background: #faecd8; color: #e6a23c; }
.status-fault .st-badge { background: #fde2e2; color: #f56c6c; }

.box-name {
  font-size: 14px;
  font-weight: 600;
  color: #1f2225;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.is-fullscreen .box-name {
  color: #e5eaf3;
}

.box-bottom {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 12px;
  color: #909399;
}

.st-alarms {
  color: #f56c6c;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 3px;
}

.st-ok {
  color: #67c23a;
  display: flex;
  align-items: center;
  gap: 3px;
}

/* 事件台账表格卡片 */
.events-table-card {
  background: #fff;
  padding: 18px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}

.is-fullscreen .events-table-card {
  background: #1f1f1f;
  border: 1px solid #303030;
}

.table-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  flex-wrap: wrap;
  gap: 10px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.mono-code {
  font-family: monospace;
  font-weight: 600;
  color: #409eff;
}

.station-cell {
  display: flex;
  flex-direction: column;
}

.sc-name {
  font-weight: 600;
  color: #303133;
}

.sc-code {
  font-size: 11px;
  color: #909399;
  font-family: monospace;
}

.traveler-cell {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.trv-tag {
  font-family: monospace;
  font-size: 12px;
  color: #409eff;
}

.op-tag {
  font-size: 11px;
  color: #67c23a;
}

.title-cell {
  display: flex;
  flex-direction: column;
}

.t-main {
  font-weight: 600;
  color: #303133;
}

.t-desc {
  font-size: 12px;
  color: #909399;
}

.time-cell {
  display: flex;
  flex-direction: column;
  font-size: 12px;
}

.time-sub {
  color: #909399;
  font-size: 11px;
}

.escalation-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 12px;
  font-weight: 600;
}

.escalation-badge.level-1 {
  background-color: #ecf5ff;
  color: #409eff;
}

.escalation-badge.level-2 {
  background-color: #faecd8;
  color: #e6a23c;
}

.escalation-badge.level-3 {
  background-color: #fde2e2;
  color: #f56c6c;
  animation: pulse-danger 1s infinite alternate;
}

@keyframes pulse-danger {
  from { transform: scale(1); }
  to { transform: scale(1.05); }
}

.downtime-text {
  font-family: monospace;
  font-weight: 700;
  color: #f56c6c;
}

.text-muted {
  color: #c0c4cc;
}

.table-pagination {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.respond-hint {
  background: #fdf6ec;
  border-left: 4px solid #e6a23c;
  padding: 10px 14px;
  border-radius: 4px;
  margin-bottom: 14px;
  font-size: 13px;
  line-height: 1.6;
}

.detail-drawer-content {
  padding: 8px;
}
</style>
