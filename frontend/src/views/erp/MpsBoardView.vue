<template>
  <div class="mps-board-container">
    <!-- 1. 顶部控制栏与版本选择 -->
    <el-card
      shadow="never"
      class="control-card"
    >
      <div class="header-action-row">
        <div class="left-tools">
          <div class="title-with-icon">
            <el-icon class="title-icon">
              <Calendar />
            </el-icon>
            <span class="page-title">主生产计划看板 (MPS)</span>
          </div>

          <div class="version-selector">
            <span class="select-label">当前排产版本：</span>
            <el-select
              v-model="selectedVersionId"
              placeholder="请选择 MPS 计划版本"
              class="version-select"
              @change="handleVersionChange"
            >
              <el-option
                v-for="ver in versionsList"
                :key="ver.id"
                :label="`${ver.version_no} (${getStatusLabel(ver.status)})`"
                :value="ver.id"
              >
                <div class="ver-option-item">
                  <span class="ver-no">{{ ver.version_no }} - {{ ver.title }}</span>
                  <el-tag
                    size="small"
                    :type="getStatusTagType(ver.status)"
                  >
                    {{ getStatusLabel(ver.status) }}
                  </el-tag>
                </div>
              </el-option>
            </el-select>
          </div>

          <el-button
            type="primary"
            plain
            @click="openCreateVersionDialog"
          >
            <el-icon><Plus /></el-icon> 新建版本
          </el-button>
        </div>

        <div class="right-tools">
          <el-button
            :disabled="!currentVersion || currentVersion.status === 'RELEASED' || currentVersion.status === 'FROZEN'"
            type="warning"
            plain
            @click="openCalculateDialog"
          >
            <el-icon><RefreshRight /></el-icon> 订单排产试算
          </el-button>

          <el-button
            :disabled="!currentVersion || currentVersion.status === 'RELEASED' || currentVersion.status === 'FROZEN' || modifiedLines.length === 0"
            type="success"
            plain
            :loading="savingLines"
            @click="handleSaveModifiedLines"
          >
            <el-icon><Check /></el-icon> 保存调整 ({{ modifiedLines.length }})
          </el-button>

          <el-button
            :disabled="!currentVersion || currentVersion.status !== 'SIMULATED'"
            type="primary"
            @click="handlePublishVersion"
          >
            <el-icon><Promotion /></el-icon> 发布并锁定版本 (生成PIR)
          </el-button>

          <el-button
            type="info"
            plain
            @click="openDiffDialog"
          >
            <el-icon><Operation /></el-icon> 版本比对
          </el-button>

          <el-button
            circle
            title="刷新"
            @click="refreshCurrentBoard"
          >
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 版本关键指标横幅 -->
      <div
        v-if="currentVersion"
        class="version-summary-banner"
      >
        <div class="summary-chip">
          <span class="chip-label">版本编号：</span>
          <span class="chip-value">{{ currentVersion.version_no }}</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">排产周期：</span>
          <span class="chip-value">{{ currentVersion.start_date }} ~ {{ currentVersion.end_date }} ({{ currentVersion.horizon_weeks }}周)</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">计划产出总计：</span>
          <span class="chip-value highlight">{{ boardData.total_produce_qty || currentVersion.total_produce_qty }} 台/套</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">当前状态：</span>
          <el-tag
            effect="dark"
            :type="getStatusTagType(currentVersion.status)"
          >
            {{ getStatusLabel(currentVersion.status) }}
          </el-tag>
        </div>
        <div
          v-if="currentVersion.published_at"
          class="summary-chip"
        >
          <span class="chip-label">发布生效时间：</span>
          <span class="chip-value">{{ formatTime(currentVersion.published_at) }} ({{ currentVersion.publisher_name || '计划调度员' }})</span>
        </div>
      </div>
    </el-card>

    <!-- 2. 粗产能负荷（RCCP）看板 -->
    <el-card
      v-if="currentVersion && boardData.weeks && boardData.weeks.length > 0"
      shadow="never"
      class="rccp-card"
    >
      <template #header>
        <div class="card-header-bar">
          <div class="header-title">
            <el-icon><TrendCharts /></el-icon>
            <span>粗能力计划 (RCCP) 瓶颈负荷核算</span>
            <el-tag
              size="small"
              type="danger"
              class="warn-tag"
            >
              阈值: 85% 告警
            </el-tag>
          </div>
          <span class="header-sub">关联 CAPP 工艺路线定额：总装基准 80h/周，超高压试压基准 40h/周</span>
        </div>
      </template>

      <div class="rccp-grid">
        <div
          v-for="wk in boardData.weeks"
          :key="wk.bucket_date"
          class="rccp-week-col"
        >
          <div class="week-header-pill">
            <span class="wk-label">{{ wk.week_label }}</span>
            <span class="wk-date">{{ wk.bucket_date.slice(5) }}</span>
          </div>

          <div class="work-center-box">
            <!-- 总装工段 -->
            <div class="center-row">
              <div class="center-info">
                <span class="center-name">总装工段</span>
                <span class="center-hours">{{ getLoadHours(wk, 'WC-ASSY') }}h</span>
              </div>
              <el-progress
                :percentage="getLoadPercent(wk, 'WC-ASSY')"
                :status="getLoadPercent(wk, 'WC-ASSY') > 85 ? 'exception' : 'success'"
                :stroke-width="10"
                :show-text="false"
              />
              <span
                class="percent-text"
                :class="{ 'overload-text': getLoadPercent(wk, 'WC-ASSY') > 85 }"
              >
                {{ getLoadPercent(wk, 'WC-ASSY') }}%
              </span>
            </div>

            <!-- 超高压打压工段 -->
            <div class="center-row">
              <div class="center-info">
                <span class="center-name">超高压试压</span>
                <span class="center-hours">{{ getLoadHours(wk, 'WC-TEST') }}h</span>
              </div>
              <el-progress
                :percentage="getLoadPercent(wk, 'WC-TEST')"
                :status="getLoadPercent(wk, 'WC-TEST') > 85 ? 'exception' : 'warning'"
                :stroke-width="10"
                :show-text="false"
              />
              <span
                class="percent-text"
                :class="{ 'overload-text': getLoadPercent(wk, 'WC-TEST') > 85 }"
              >
                {{ getLoadPercent(wk, 'WC-TEST') }}%
              </span>
            </div>
          </div>
        </div>
      </div>
    </el-card>

    <!-- 3. 8 周横向周桶矩阵甘特看板 -->
    <el-card
      v-loading="loadingBoard"
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="card-header-bar">
          <div class="header-title">
            <el-icon><Grid /></el-icon>
            <span>非标成台装备周桶排产矩阵</span>
            <span class="badge-count">共 {{ boardData.rows?.length || 0 }} 项排产条目</span>
          </div>
          <div class="header-tip">
            <span
              v-if="currentVersion?.status === 'DRAFT' || currentVersion?.status === 'SIMULATED'"
              style="color: #409eff;"
            >
              💡 提示：双击或直接修改周桶单元格数值，点击上方「保存调整」可完成周桶再分配
            </span>
            <span
              v-else
              style="color: #67c23a;"
            >
              🔒 当前版本已锁定发布，周桶数据受控防篡改
            </span>
          </div>
        </div>
      </template>

      <el-table
        :data="boardData.rows || []"
        stripe
        border
        style="width: 100%;"
        class="mps-matrix-table"
        empty-text="当前版本暂无排产条目，请点击上方「订单排产试算」汇聚待产订单"
      >
        <!-- 固定列：非标作业号 -->
        <el-table-column
          label="非标作业号"
          width="130"
          fixed="left"
          align="center"
        >
          <template #default="{ row }">
            <span class="job-no-cell">{{ row.job_no || '通用成台' }}</span>
          </template>
        </el-table-column>

        <!-- 固定列：成品物料名称与编码 -->
        <el-table-column
          label="成台/总成物料"
          min-width="180"
          fixed="left"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div class="material-cell">
              <span class="mat-name">{{ row.material_name }}</span>
              <span class="mat-code">{{ row.material_code }}</span>
            </div>
          </template>
        </el-table-column>

        <!-- 固定列：销售订单交期 -->
        <el-table-column
          label="交期承诺"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <span class="date-text">{{ row.delivery_date || '-' }}</span>
          </template>
        </el-table-column>

        <!-- 固定列：承诺交期需求量 -->
        <el-table-column
          label="需求量"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <span class="demand-qty">{{ row.demand_qty }}</span>
          </template>
        </el-table-column>

        <!-- 固定列：排产合计 -->
        <el-table-column
          label="排产汇总"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <span
              class="total-plan-qty"
              :class="{ 'mismatch': row.total_plan_qty < row.demand_qty }"
            >
              {{ row.total_plan_qty }}
            </span>
          </template>
        </el-table-column>

        <!-- 动态列：连续 8 周自然周桶 -->
        <el-table-column
          v-for="wk in boardData.weeks || []"
          :key="wk.bucket_date"
          :label="`${wk.week_label} (${wk.bucket_date.slice(5)})`"
          width="125"
          align="center"
        >
          <template #default="{ row }">
            <div class="bucket-cell">
              <!-- 草案或已试算状态下支持可编辑输入框 -->
              <el-input-number
                v-if="currentVersion && (currentVersion.status === 'DRAFT' || currentVersion.status === 'SIMULATED')"
                :model-value="getLineProduceQty(row, wk.bucket_date)"
                :min="0"
                :step="1"
                size="small"
                controls-position="right"
                class="bucket-input"
                @update:model-value="(val: number | undefined) => updateBucketQty(row, wk.bucket_date, val || 0)"
              />
              <span
                v-else
                class="bucket-static-val"
                :class="{ 'has-qty': getLineProduceQty(row, wk.bucket_date) > 0 }"
              >
                {{ getLineProduceQty(row, wk.bucket_date) > 0 ? getLineProduceQty(row, wk.bucket_date) : '-' }}
              </span>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 4. 新建版本对话框 -->
    <el-dialog
      v-model="createDialogVisible"
      title="新建 MPS 主生产计划版本"
      width="520px"
      destroy-on-close
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        label-width="110px"
      >
        <el-form-item
          label="建议版本号"
          prop="version_no"
        >
          <el-input
            v-model="createForm.version_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="版本主题"
          required
        >
          <el-input
            v-model="createForm.title"
            placeholder="如：2026年第38周全厂非标主生产计划"
          />
        </el-form-item>
        <el-form-item
          label="计划跨度"
          required
        >
          <el-select
            v-model="createForm.horizon_weeks"
            style="width: 100%;"
          >
            <el-option
              :value="8"
              label="8 周滚动周桶计划"
            />
            <el-option
              :value="12"
              label="12 周季度滚动计划"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="计划起排日"
          required
        >
          <el-date-picker
            v-model="createForm.start_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="默认当前周周一"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="计划备注">
          <el-input
            v-model="createForm.notes"
            type="textarea"
            :rows="2"
            placeholder="说明本期重点交付项目或特殊产能考量"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="creatingVersion"
          @click="submitCreateVersion"
        >
          确认创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 5. 排产试算对话框 -->
    <el-dialog
      v-model="calcDialogVisible"
      title="发起 MPS 排产与周桶需求试算"
      width="480px"
      destroy-on-close
    >
      <div class="calc-tip-box">
        <el-icon><InfoFilled /></el-icon>
        <span>排产试算将扫描销售交付计划行中尚未排产的订单，按承诺交期自动映射至最近的周桶并计算工艺负荷。</span>
      </div>
      <el-form label-width="110px">
        <el-form-item label="试算范围">
          <el-radio-group v-model="calcScope">
            <el-radio value="ALL">
              全网待产订单 (扫描全厂)
            </el-radio>
            <el-radio value="JOB">
              指定作业号
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          v-if="calcScope === 'JOB'"
          label="非标作业号"
        >
          <el-input
            v-model="calcJobNo"
            placeholder="如：T26012 或 P26012"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="calcDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="calculating"
          @click="submitCalculate"
        >
          开始试算
        </el-button>
      </template>
    </el-dialog>

    <!-- 6. 版本比对抽屉 -->
    <el-drawer
      v-model="diffDrawerVisible"
      title="MPS 版本变动比对 (Version Diff)"
      size="65%"
      destroy-on-close
    >
      <div class="diff-container">
        <div class="diff-bar">
          <span>比对基准 (旧版本)：</span>
          <el-select
            v-model="diffOldVerId"
            placeholder="选择前序版本"
            style="width: 220px;"
          >
            <el-option
              v-for="v in versionsList"
              :key="v.id"
              :label="v.version_no"
              :value="v.id"
            />
          </el-select>
          <span style="margin-left: 15px;">当前比对 (新版本)：</span>
          <el-select
            v-model="diffNewVerId"
            placeholder="选择当前版本"
            style="width: 220px;"
          >
            <el-option
              v-for="v in versionsList"
              :key="v.id"
              :label="v.version_no"
              :value="v.id"
            />
          </el-select>
          <el-button
            type="primary"
            plain
            style="margin-left: 15px;"
            @click="fetchVersionDiff"
          >
            比对变动
          </el-button>
        </div>

        <el-table
          :data="diffResult.diffs || []"
          stripe
          border
          style="width: 100%; margin-top: 15px;"
        >
          <el-table-column
            prop="job_no"
            label="作业号"
            width="120"
            align="center"
          />
          <el-table-column
            prop="material_name"
            label="物料名称"
            min-width="150"
          />
          <el-table-column
            prop="change_type"
            label="变动类型"
            width="120"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="getChangeTagType(row.change_type)"
              >
                {{ getChangeLabel(row.change_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="old_bucket"
            label="原排产周"
            width="110"
            align="center"
          />
          <el-table-column
            prop="new_bucket"
            label="新排产周"
            width="110"
            align="center"
          />
          <el-table-column
            prop="old_qty"
            label="原产出数"
            width="90"
            align="center"
          />
          <el-table-column
            prop="new_qty"
            label="新产出数"
            width="90"
            align="center"
          />
        </el-table>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Calendar,
  Plus,
  RefreshRight,
  Check,
  Promotion,
  Operation,
  Refresh,
  TrendCharts,
  Grid,
  InfoFilled
} from '@element-plus/icons-vue'
import api from '@/api'

// 版本相关状态
const versionsList = ref<any[]>([])
const selectedVersionId = ref<number | null>(null)
const currentVersion = ref<any>(null)
const boardData = ref<any>({ weeks: [], rows: [] })
const loadingBoard = ref(false)

// 变更记录管理
const modifiedLines = ref<{ line_id: number; produce_qty: number; bucket_date: string }[]>([])
const savingLines = ref(false)

// 新建版本表单
const createDialogVisible = ref(false)
const creatingVersion = ref(false)
const createForm = reactive({
  version_no: '',
  title: '',
  horizon_weeks: 8,
  start_date: '',
  notes: ''
})

// 排产试算表单
const calcDialogVisible = ref(false)
const calculating = ref(false)
const calcScope = ref('ALL')
const calcJobNo = ref('')

// 版本比对
const diffDrawerVisible = ref(false)
const diffOldVerId = ref<number | null>(null)
const diffNewVerId = ref<number | null>(null)
const diffResult = ref<any>({ diffs: [] })

// 辅助方法：状态标签
const getStatusLabel = (status?: string) => {
  switch (status) {
    case 'DRAFT': return '草案'
    case 'SIMULATED': return '已试算'
    case 'RELEASED': return '已发布 (PIR锁定)'
    case 'FROZEN': return '已冻结归档'
    default: return status || '未知'
  }
}

const getStatusTagType = (status?: string) => {
  switch (status) {
    case 'DRAFT': return 'info'
    case 'SIMULATED': return 'warning'
    case 'RELEASED': return 'success'
    case 'FROZEN': return 'danger'
    default: return 'info'
  }
}

const getChangeLabel = (t: string) => {
  switch (t) {
    case 'ADDED': return '新增排产'
    case 'REMOVED': return '移除排产'
    case 'QTY_CHANGED': return '产出量调整'
    case 'WEEK_SHIFTED': return '交期挪移'
    default: return t
  }
}

const getChangeTagType = (t: string) => {
  switch (t) {
    case 'ADDED': return 'success'
    case 'REMOVED': return 'danger'
    case 'QTY_CHANGED': return 'warning'
    case 'WEEK_SHIFTED': return 'primary'
    default: return 'info'
  }
}

const formatTime = (isoStr?: string) => {
  if (!isoStr) return '-'
  return isoStr.replace('T', ' ').slice(0, 19)
}

// 负荷数据计算
const getLoadHours = (wk: any, centerCode: string) => {
  if (!wk.loads) return 0
  const l = wk.loads.find((x: any) => x.work_center === centerCode)
  return l ? l.load_hours : 0
}

const getLoadPercent = (wk: any, centerCode: string) => {
  if (!wk.loads) return 0
  const l = wk.loads.find((x: any) => x.work_center === centerCode)
  return l ? Math.round(l.load_percent) : 0
}

// 单元格数据获取与更新
const getLineProduceQty = (row: any, bucketDate: string) => {
  // 优先看本地修改
  const mod = modifiedLines.value.find(m => m.bucket_date === bucketDate && row.cells?.[bucketDate]?.line_id === m.line_id)
  if (mod) return mod.produce_qty
  if (!row.cells || !row.cells[bucketDate]) return 0
  return row.cells[bucketDate].produce_qty || 0
}

const updateBucketQty = (row: any, bucketDate: string, newQty: number) => {
  const cell = row.cells?.[bucketDate]
  if (!cell || !cell.line_id) return

  const idx = modifiedLines.value.findIndex(m => m.line_id === cell.line_id)
  if (idx >= 0) {
    modifiedLines.value[idx].produce_qty = newQty
  } else {
    modifiedLines.value.push({
      line_id: cell.line_id,
      produce_qty: newQty,
      bucket_date: bucketDate
    })
  }

  // 联动更新本地显示
  cell.produce_qty = newQty
  row.total_plan_qty = Object.values(row.cells).reduce((acc: number, c: any) => acc + (c.produce_qty || 0), 0)
}

// 1. 获取版本列表
const fetchVersions = async () => {
  try {
    const res: any = await api.get('/mps/versions')
    versionsList.value = res.items || []
    if (versionsList.value.length > 0 && !selectedVersionId.value) {
      // 优先选最新 RELEASED 或 SIMULATED
      const active = versionsList.value.find(v => v.status === 'RELEASED') || versionsList.value[0]
      selectedVersionId.value = active.id
      currentVersion.value = active
      await fetchBoardData(active.id)
    }
  } catch (err: any) {
    ElMessage.error(err.message || '获取版本列表失败')
  }
}

// 2. 加载看板数据
const fetchBoardData = async (versionId: number) => {
  loadingBoard.value = true
  modifiedLines.value = []
  try {
    const res: any = await api.get(`/mps/versions/${versionId}/board`)
    boardData.value = res
  } catch (err: any) {
    ElMessage.error(err.message || '获取周桶看板数据失败')
  } finally {
    loadingBoard.value = false
  }
}

const handleVersionChange = async (verId: number) => {
  const v = versionsList.value.find(x => x.id === verId)
  if (v) {
    currentVersion.value = v
    await fetchBoardData(verId)
  }
}

const refreshCurrentBoard = () => {
  if (selectedVersionId.value) {
    fetchBoardData(selectedVersionId.value)
  }
}

// 3. 新建版本流程
const openCreateVersionDialog = async () => {
  try {
    const res: any = await api.get('/mps/versions/next-no')
    createForm.version_no = res.next_version_no
    createForm.title = `${res.next_version_no} 排产计划`
    createForm.start_date = new Date().toISOString().slice(0, 10)
    createDialogVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取建议版本号失败')
  }
}

const submitCreateVersion = async () => {
  if (!createForm.title) {
    ElMessage.warning('请输入版本主题')
    return
  }
  creatingVersion.value = true
  try {
    const res: any = await api.post('/mps/versions', {
      title: createForm.title,
      horizon_weeks: createForm.horizon_weeks,
      start_date: createForm.start_date,
      notes: createForm.notes
    })
    ElMessage.success('MPS 版本创建成功')
    createDialogVisible.value = false
    await fetchVersions()
    selectedVersionId.value = res.id
    currentVersion.value = res
    await fetchBoardData(res.id)
  } catch (err: any) {
    ElMessage.error(err.message || '创建版本失败')
  } finally {
    creatingVersion.value = false
  }
}

// 4. 排产试算
const openCalculateDialog = () => {
  calcScope.value = 'ALL'
  calcJobNo.value = ''
  calcDialogVisible.value = true
}

const submitCalculate = async () => {
  if (!selectedVersionId.value) return
  calculating.value = true
  try {
    await api.post(`/mps/versions/${selectedVersionId.value}/calculate`, {
      scope: calcScope.value,
      job_no: calcScope.value === 'JOB' ? calcJobNo.value : undefined
    })
    ElMessage.success('排产需求试算完成！已生成各周排产建议')
    calcDialogVisible.value = false
    await fetchVersions()
    await fetchBoardData(selectedVersionId.value)
  } catch (err: any) {
    ElMessage.error(err.message || '排产试算失败')
  } finally {
    calculating.value = false
  }
}

// 5. 保存微调
const handleSaveModifiedLines = async () => {
  if (!selectedVersionId.value || modifiedLines.value.length === 0) return
  savingLines.value = true
  try {
    await api.put(`/mps/versions/${selectedVersionId.value}/lines`, {
      items: modifiedLines.value.map(m => ({
        line_id: m.line_id,
        produce_qty: m.produce_qty
      }))
    })
    ElMessage.success('计划调整已保存')
    modifiedLines.value = []
    await fetchBoardData(selectedVersionId.value)
  } catch (err: any) {
    ElMessage.error(err.message || '保存调整失败')
  } finally {
    savingLines.value = false
  }
}

// 6. 发布锁定
const handlePublishVersion = () => {
  if (!selectedVersionId.value) return
  ElMessageBox.confirm(
    '发布后该版本将作为全厂唯一生效的主生产计划，并固化生成计划独立需求(PIR)供下游MRP运算。前序生效版本将自动冻结。是否确认发布？',
    '发布确认',
    {
      confirmButtonText: '确认发布锁定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.post(`/mps/versions/${selectedVersionId.value}/publish`)
      ElMessage.success('版本发布成功！已生成 PIR 独立需求锁定')
      await fetchVersions()
      await fetchBoardData(selectedVersionId.value)
    } catch (err: any) {
      ElMessage.error(err.message || '版本发布失败')
    }
  })
}

// 7. 版本比对
const openDiffDialog = () => {
  if (versionsList.value.length >= 2) {
    diffOldVerId.value = versionsList.value[1].id
    diffNewVerId.value = versionsList.value[0].id
    fetchVersionDiff()
  }
  diffDrawerVisible.value = true
}

const fetchVersionDiff = async () => {
  if (!diffOldVerId.value || !diffNewVerId.value) return
  try {
    const res: any = await api.get('/mps/versions/diff', {
      params: {
        old_version_id: diffOldVerId.value,
        new_version_id: diffNewVerId.value
      }
    })
    diffResult.value = res
  } catch (err: any) {
    ElMessage.error(err.message || '版本比对失败')
  }
}

onMounted(() => {
  fetchVersions()
})
</script>

<style scoped>
.mps-board-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
  background-color: #f1f5f9;
  min-height: calc(100vh - 100px);
}

.control-card {
  border-radius: 8px;
}

.header-action-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.left-tools {
  display: flex;
  align-items: center;
  gap: 16px;
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-icon {
  font-size: 20px;
  color: #2563eb;
}

.page-title {
  font-size: 17px;
  font-weight: 700;
  color: #1e293b;
}

.version-selector {
  display: flex;
  align-items: center;
  gap: 6px;
}

.select-label {
  font-size: 13px;
  color: #64748b;
}

.version-select {
  width: 250px;
}

.ver-option-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.right-tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.version-summary-banner {
  margin-top: 14px;
  padding: 10px 14px;
  background-color: #f8fafc;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  align-items: center;
}

.summary-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.chip-label {
  color: #64748b;
}

.chip-value {
  color: #0f172a;
  font-weight: 600;
}

.chip-value.highlight {
  color: #2563eb;
  font-size: 14px;
}

/* 粗能力负荷 */
.rccp-card {
  border-radius: 8px;
}

.card-header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  color: #1e293b;
  font-size: 15px;
}

.warn-tag {
  margin-left: 8px;
}

.header-sub {
  font-size: 12px;
  color: #64748b;
}

.rccp-grid {
  display: grid;
  grid-template-columns: repeat(8, 1fr);
  gap: 12px;
  overflow-x: auto;
}

.rccp-week-col {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 8px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.week-header-pill {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  font-weight: 700;
  color: #334155;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 4px;
}

.wk-date {
  font-size: 11px;
  color: #94a3b8;
}

.work-center-box {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.center-row {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.center-info {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
}

.center-name {
  color: #475569;
}

.center-hours {
  color: #0f172a;
  font-weight: 600;
}

.percent-text {
  font-size: 11px;
  text-align: right;
  color: #64748b;
}

.percent-text.overload-text {
  color: #ef4444;
  font-weight: 700;
}

/* 矩阵表格 */
.table-card {
  border-radius: 8px;
}

.badge-count {
  font-size: 12px;
  font-weight: normal;
  color: #64748b;
  margin-left: 8px;
}

.header-tip {
  font-size: 12px;
}

.job-no-cell {
  font-weight: 700;
  color: #d97706;
}

.material-cell {
  display: flex;
  flex-direction: column;
}

.mat-name {
  font-weight: 600;
  color: #0f172a;
}

.mat-code {
  font-size: 11px;
  color: #64748b;
}

.date-text {
  font-size: 12px;
  color: #475569;
}

.demand-qty {
  font-weight: 600;
}

.total-plan-qty {
  font-weight: 700;
  color: #10b981;
}

.total-plan-qty.mismatch {
  color: #ef4444;
}

.bucket-cell {
  display: flex;
  justify-content: center;
  align-items: center;
}

.bucket-input {
  width: 90px;
}

.bucket-static-val {
  font-size: 13px;
  color: #94a3b8;
}

.bucket-static-val.has-qty {
  color: #0f172a;
  font-weight: 700;
}

.calc-tip-box {
  background-color: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 13px;
  color: #1e40af;
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.diff-container {
  display: flex;
  flex-direction: column;
}

.diff-bar {
  display: flex;
  align-items: center;
  background-color: #f8fafc;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
}
</style>
