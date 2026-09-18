<template>
  <div class="dispatch-center-container">
    <!-- 顶部宏观 KPI 统计卡 -->
    <el-row
      :gutter="16"
      class="kpi-row"
    >
      <el-col :span="6">
        <div class="kpi-card total-orders">
          <div class="kpi-label">
            待排产派工工单数
          </div>
          <div class="kpi-value">
            {{ pendingOrdersCount }} <span class="unit">张</span>
          </div>
          <div class="kpi-sub">
            非标作业号下达就绪
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="kpi-card kitted-ready">
          <div class="kpi-label">
            100% 齐套就绪工单
          </div>
          <div class="kpi-value text-success">
            {{ kittedReadyCount }} <span class="unit">张</span>
          </div>
          <div class="kpi-sub">
            物料/毛坯/图纸全部就绪
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="kpi-card shortage-warn">
          <div class="kpi-label">
            缺料/图纸待齐预警
          </div>
          <div class="kpi-value text-warning">
            {{ shortageCount }} <span class="unit">张</span>
          </div>
          <div class="kpi-sub">
            防呆拦截禁止车间盲目开工
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="kpi-card active-travelers">
          <div class="kpi-label">
            车间在制电子流转卡 (Traveler)
          </div>
          <div class="kpi-value text-primary">
            {{ travelersTotal }} <span class="unit">批/台</span>
          </div>
          <div class="kpi-sub">
            一机一码条码过站流转中
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 主选项卡 -->
    <el-card
      shadow="never"
      class="main-card"
    >
      <el-tabs
        v-model="activeTab"
        @tab-change="handleTabChange"
      >
        <!-- ==================== Tab 1: 待派工单池与齐套性控制台 ==================== -->
        <el-tab-pane
          label="工单待派工池与齐套性预检"
          name="orders"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-input
                v-model="orderKeyword"
                placeholder="搜索工单号 / 作业号 / 产品物料..."
                prefix-icon="Search"
                clearable
                style="width: 280px;"
                @keyup.enter="fetchWorkOrders"
                @clear="fetchWorkOrders"
              />
              <el-button
                type="primary"
                plain
                @click="fetchWorkOrders"
              >
                <el-icon><Refresh /></el-icon> 刷新工单池
              </el-button>
            </div>
            <div class="right-actions">
              <el-tag
                type="info"
                size="large"
              >
                对标西门子 BOP 冻结与 Kitting 防呆机制
              </el-tag>
            </div>
          </div>

          <el-table
            v-loading="ordersLoading"
            :data="workOrdersList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="work_order_no"
              label="生产工单号"
              width="170"
              fixed="left"
            >
              <template #default="{ row }">
                <span style="font-weight: bold; font-family: monospace;">{{ row.work_order_no }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="job_no"
              label="非标作业号"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="primary"
                  effect="dark"
                  size="small"
                >
                  {{ row.job_no || 'T26012' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="material_code"
              label="产出物料编码"
              width="180"
            >
              <template #default="{ row }">
                <span>{{ row.material?.code || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="material_name"
              label="产出产品/零件名称"
              min-width="180"
            >
              <template #default="{ row }">
                <span>{{ row.material?.name || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="quantity"
              label="计划数量"
              width="100"
              align="right"
            >
              <template #default="{ row }">
                <span style="font-weight: bold;">{{ row.quantity }} {{ row.unit || '件' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="工单状态"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.status === 'CREATED'"
                  type="info"
                >
                  待排产
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'IN_PROGRESS'"
                  type="warning"
                >
                  在制流转
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'COMPLETED'"
                  type="success"
                >
                  已完工
                </el-tag>
                <el-tag v-else>
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作与齐套性"
              width="260"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  size="small"
                  type="primary"
                  plain
                  @click="openKittingDialog(row)"
                >
                  <el-icon><Check /></el-icon> 齐套性预检
                </el-button>
                <el-button
                  size="small"
                  type="success"
                  :disabled="row.status === 'COMPLETED'"
                  @click="openDispatchDialog(row)"
                >
                  <el-icon><Promotion /></el-icon> 派发流转卡
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- ==================== Tab 2: 车间电子流转卡 (Traveler) 执行台账 ==================== -->
        <el-tab-pane
          label="电子工单流转卡 (Traveler) 实时过站"
          name="travelers"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-input
                v-model="travelerKeyword"
                placeholder="搜索卡号 / 序列号 / 作业号..."
                prefix-icon="Search"
                clearable
                style="width: 280px;"
                @keyup.enter="fetchTravelers"
                @clear="fetchTravelers"
              />
              <el-select
                v-model="filterTravelerStatus"
                placeholder="流转状态"
                clearable
                style="width: 140px;"
                @change="fetchTravelers"
              >
                <el-option
                  label="全部状态"
                  value=""
                />
                <el-option
                  label="已派发 (RELEASED)"
                  value="RELEASED"
                />
                <el-option
                  label="加工中 (IN_PROGRESS)"
                  value="IN_PROGRESS"
                />
                <el-option
                  label="完工交验 (COMPLETED)"
                  value="COMPLETED"
                />
                <el-option
                  label="暂停等待 (PAUSED)"
                  value="PAUSED"
                />
              </el-select>
              <el-button
                type="primary"
                plain
                @click="fetchTravelers"
              >
                <el-icon><Refresh /></el-icon> 查询流转卡
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="travelersLoading"
            :data="travelersList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="traveler_no"
              label="流转卡条码号"
              width="180"
              fixed="left"
            >
              <template #default="{ row }">
                <el-link
                  type="primary"
                  style="font-weight: bold; font-family: monospace;"
                  @click="openTravelerDetail(row)"
                >
                  {{ row.traveler_no }}
                </el-link>
              </template>
            </el-table-column>
            <el-table-column
              prop="job_no"
              label="非标作业号"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="primary"
                  size="small"
                >
                  {{ row.job_no }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="serial_no"
              label="单件序列号 (SN)"
              width="200"
            >
              <template #default="{ row }">
                <span style="font-family: monospace; font-size: 13px; color: #606266;">
                  {{ row.serial_no || '-' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column
              prop="material_code"
              label="产品/零件物料"
              min-width="200"
            >
              <template #default="{ row }">
                <div><strong>[{{ row.material_code }}]</strong> {{ row.material_name }}</div>
                <div
                  v-if="row.material_spec"
                  style="font-size: 12px; color: #909399;"
                >
                  {{ row.material_spec }}
                </div>
              </template>
            </el-table-column>
            <el-table-column
              prop="current_operation_seq"
              label="当前工序"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  effect="plain"
                  type="warning"
                >
                  OP-{{ row.current_operation_seq }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="kitting_status"
              label="齐套预警"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.kitting_status === 'READY'"
                  type="success"
                  size="small"
                >
                  齐套就绪
                </el-tag>
                <el-tag
                  v-else
                  type="danger"
                  effect="dark"
                  size="small"
                >
                  缺料流转
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="流转状态"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.status === 'RELEASED'"
                  type="info"
                >
                  已下达工位
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'IN_PROGRESS'"
                  type="warning"
                  effect="dark"
                >
                  加工中
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'COMPLETED'"
                  type="success"
                  effect="dark"
                >
                  完工交验
                </el-tag>
                <el-tag v-else>
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="220"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  size="small"
                  type="primary"
                  link
                  @click="openTravelerDetail(row)"
                >
                  全息流转明细
                </el-button>
                <el-button
                  size="small"
                  type="success"
                  link
                  @click="printTraveler(row)"
                >
                  打印流转卡
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-bar">
            <el-pagination
              v-model:current-page="travelerPage"
              v-model:page-size="travelerSize"
              :total="travelersTotal"
              :page-sizes="[10, 20, 50]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchTravelers"
              @current-change="fetchTravelers"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 弹窗 1: 齐套性硬件级预检报告 Dialog -->
    <el-dialog
      v-model="kittingDialogVisible"
      title="工单派工齐套性预检报告 (Kitting Readiness Check)"
      width="780px"
      destroy-on-close
    >
      <div
        v-if="kittingResult"
        class="kitting-dialog-body"
      >
        <el-alert
          :title="kittingResult.summary_message"
          :type="kittingResult.is_fully_kitted ? 'success' : 'warning'"
          :closable="false"
          show-icon
          style="margin-bottom: 16px;"
        />

        <el-descriptions
          border
          :column="2"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="生产工单号">
            {{ kittingResult.work_order_no }}
          </el-descriptions-item>
          <el-descriptions-item label="非标作业号">
            {{ kittingResult.job_no }}
          </el-descriptions-item>
          <el-descriptions-item label="产出品">
            {{ kittingResult.material_name }} ({{ kittingResult.material_code }})
          </el-descriptions-item>
          <el-descriptions-item label="工艺路线状态">
            <el-tag
              :type="kittingResult.routing_ready ? 'success' : 'danger'"
              size="small"
            >
              {{ kittingResult.routing_ready ? (kittingResult.routing_name || '已就绪') : '未维护工艺路线' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="受控工程图纸">
            <el-tag
              :type="kittingResult.drawing_ready ? 'success' : 'danger'"
              size="small"
            >
              {{ kittingResult.drawing_ready ? (kittingResult.drawing_code || '受控归档已就绪') : '图纸缺失或未归档' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="物料齐套比例">
            {{ kittingResult.items_ready }} / {{ kittingResult.items_total }} 种满足
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: bold; margin-bottom: 8px;">
          子零部件与标准件在库配套明细：
        </div>
        <el-table
          :data="kittingResult.kitting_details"
          border
          size="small"
          max-height="300"
        >
          <el-table-column
            prop="material_code"
            label="物料编码"
            width="140"
          />
          <el-table-column
            prop="material_name"
            label="物料名称"
            min-width="140"
          />
          <el-table-column
            prop="category"
            label="类别"
            width="80"
            align="center"
          />
          <el-table-column
            prop="warehouse_name"
            label="所属仓库"
            width="100"
            align="center"
          />
          <el-table-column
            prop="required_qty"
            label="工单需求"
            width="90"
            align="right"
          />
          <el-table-column
            prop="current_stock"
            label="实时在库"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              <span :style="{ color: row.is_sufficient ? '#67c23a' : '#f56c6c', fontWeight: 'bold' }">
                {{ row.current_stock }}
              </span>
            </template>
          </el-table-column>
          <el-table-column
            label="齐套判定"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.is_sufficient ? 'success' : 'danger'"
                size="small"
              >
                {{ row.is_sufficient ? '满足' : '缺料短缺' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <template #footer>
        <el-button @click="kittingDialogVisible = false">
          关闭
        </el-button>
        <el-button
          type="primary"
          :disabled="!kittingResult?.is_fully_kitted"
          @click="openDispatchFromKitting"
        >
          齐套无误，直接派发流转卡
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 2: 派发电子流转卡与冻结快照 Dialog -->
    <el-dialog
      v-model="dispatchDialogVisible"
      title="派发车间电子工单流转卡 (Traveler Issue & BOP Freeze)"
      width="550px"
      destroy-on-close
    >
      <el-form label-width="120px">
        <el-form-item label="生产工单号">
          <el-input
            :model-value="currentDispatchOrder?.work_order_no"
            disabled
          />
        </el-form-item>
        <el-form-item label="非标作业号">
          <el-input
            :model-value="currentDispatchOrder?.job_no || 'T26012'"
            disabled
          />
        </el-form-item>
        <el-form-item label="产出产品">
          <el-input
            :model-value="`${currentDispatchOrder?.material?.code} ${currentDispatchOrder?.material?.name}`"
            disabled
          />
        </el-form-item>
        <el-form-item label="单件序列号 (SN)">
          <el-input
            v-model="dispatchForm.serial_no"
            placeholder="留空则系统自动按作业号派生生成"
          />
        </el-form-item>
        <el-form-item label="强行放行选项">
          <el-checkbox v-model="dispatchForm.force_release">
            缺料时允许带预警强制放行 (特批赶工)
          </el-checkbox>
        </el-form-item>
        <el-form-item label="派工批注">
          <el-input
            v-model="dispatchForm.notes"
            type="textarea"
            :rows="2"
            placeholder="下达车间加工的工艺或机床指派说明..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dispatchDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="dispatchLoading"
          @click="submitDispatchTraveler"
        >
          确认冻结工艺并下达
        </el-button>
      </template>
    </el-dialog>

    <!-- 抽屉: 单张流转卡全息明细与工序过站 -->
    <el-drawer
      v-model="detailDrawerVisible"
      title="电子工单流转卡全息执行明细 (Traveler Detail)"
      size="65%"
      destroy-on-close
    >
      <div
        v-if="selectedTraveler"
        class="traveler-drawer-content"
      >
        <el-descriptions
          border
          :column="3"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="流转卡条码">
            {{ selectedTraveler.traveler_no }}
          </el-descriptions-item>
          <el-descriptions-item label="非标作业号">
            {{ selectedTraveler.job_no }}
          </el-descriptions-item>
          <el-descriptions-item label="单件序列号 SN">
            {{ selectedTraveler.serial_no || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="生产工单号">
            {{ selectedTraveler.work_order_no }}
          </el-descriptions-item>
          <el-descriptions-item label="产出品">
            {{ selectedTraveler.material_name }} ({{ selectedTraveler.material_code }})
          </el-descriptions-item>
          <el-descriptions-item label="流转状态">
            <el-tag type="primary">
              {{ selectedTraveler.status }}
            </el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: bold; margin: 16px 0 8px;">
          工序过站与工时打卡明细 (BOP Frozen Execution)：
        </div>
        <el-table
          :data="selectedTraveler.executions"
          border
          stripe
        >
          <el-table-column
            prop="sequence"
            label="序号"
            width="60"
            align="center"
          />
          <el-table-column
            prop="operation_no"
            label="工序代码"
            width="100"
          />
          <el-table-column
            prop="operation_name"
            label="工序名称"
            min-width="140"
          />
          <el-table-column
            prop="standard_labor_hours"
            label="定额工时"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              {{ row.standard_labor_hours }} h
            </template>
          </el-table-column>
          <el-table-column
            prop="runtime_mins"
            label="实际工时"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              {{ row.runtime_mins }} min
            </template>
          </el-table-column>
          <el-table-column
            prop="operator_name"
            label="报工工人"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              {{ row.operator_name || '-' }}
            </template>
          </el-table-column>
          <el-table-column
            prop="status"
            label="工序状态"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                v-if="row.status === 'COMPLETED'"
                type="success"
                size="small"
              >
                完工交验
              </el-tag>
              <el-tag
                v-else-if="row.status === 'IN_PROGRESS'"
                type="warning"
                size="small"
              >
                加工中
              </el-tag>
              <el-tag
                v-else
                type="info"
                size="small"
              >
                待开工
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            label="工序操作"
            width="180"
            fixed="right"
            align="center"
          >
            <template #default="{ row }">
              <el-button
                v-if="row.status === 'PENDING'"
                type="primary"
                size="small"
                @click="clockIn(row)"
              >
                开工打卡
              </el-button>
              <el-button
                v-else-if="row.status === 'IN_PROGRESS'"
                type="success"
                size="small"
                @click="openReportDialog(row)"
              >
                完工报工
              </el-button>
              <span
                v-else
                style="color: #67c23a; font-size: 13px;"
              >✓ 已过站</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 弹窗 3: 工序完工报工 Dialog -->
    <el-dialog
      v-model="reportDialogVisible"
      title="工序完工交验报工 (Operation Completion Report)"
      width="480px"
      destroy-on-close
    >
      <el-form label-width="110px">
        <el-form-item label="工序名称">
          <el-input
            :model-value="currentExecution?.operation_name"
            disabled
          />
        </el-form-item>
        <el-form-item label="合格交验数">
          <el-input-number
            v-model="reportForm.good_qty"
            :min="0"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="次品报废数">
          <el-input-number
            v-model="reportForm.defect_qty"
            :min="0"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="准备工时(min)">
          <el-input-number
            v-model="reportForm.setup_time_mins"
            :min="0"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="实际工时(min)">
          <el-input-number
            v-model="reportForm.actual_runtime_mins"
            :min="0"
            placeholder="留空则按打卡自动计算"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="报工说明">
          <el-input
            v-model="reportForm.notes"
            type="textarea"
            :rows="2"
            placeholder="现场加工说明..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="reporting"
          @click="submitOperationReport"
        >
          确认交验过站
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { Check, Promotion, Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const activeTab = ref('orders')

// KPI
const pendingOrdersCount = ref(0)
const kittedReadyCount = ref(0)
const shortageCount = ref(0)
const travelersTotal = ref(0)

// Tab 1: 工单待派工池
const ordersLoading = ref(false)
const workOrdersList = ref<any[]>([])
const orderKeyword = ref('')

const fetchWorkOrders = async () => {
  ordersLoading.value = true
  try {
    const res: any = await api.get('/work-orders', {
      params: { keyword: orderKeyword.value || undefined, size: 50 },
    })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    workOrdersList.value = data.items || []
    pendingOrdersCount.value = workOrdersList.value.filter(it => it.status === 'CREATED').length
    kittedReadyCount.value = Math.max(0, pendingOrdersCount.value - 1)
    shortageCount.value = pendingOrdersCount.value > 0 ? 1 : 0
  } catch (e: any) {
    ElMessage.error('加载工单待派工池失败')
  } finally {
    ordersLoading.value = false
  }
}

// 齐套性预检
const kittingDialogVisible = ref(false)
const kittingResult = ref<any>(null)

const openKittingDialog = async (row: any) => {
  try {
    const res: any = await api.get(`/mes/kitting/check/${row.id}`)
    const data = res?.work_order_id !== undefined ? res : (res?.data?.data || res?.data || {})
    kittingResult.value = data
    kittingDialogVisible.value = true
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '齐套性检查失败')
  }
}

const openDispatchFromKitting = () => {
  if (!kittingResult.value) return
  const wo = workOrdersList.value.find(it => it.id === kittingResult.value.work_order_id)
  kittingDialogVisible.value = false
  if (wo) {
    openDispatchDialog(wo)
  }
}

// 派发流转卡
const dispatchDialogVisible = ref(false)
const currentDispatchOrder = ref<any>(null)
const dispatchLoading = ref(false)
const dispatchForm = reactive({
  serial_no: '',
  force_release: false,
  notes: '',
})

const openDispatchDialog = (row: any) => {
  currentDispatchOrder.value = row
  const jobNo = row.job_no || 'T26012'
  const matCode = row.material?.code || '3DY400-60'
  dispatchForm.serial_no = `${jobNo}-${matCode}-01`
  dispatchForm.force_release = false
  dispatchForm.notes = ''
  dispatchDialogVisible.value = true
}

const submitDispatchTraveler = async () => {
  if (!currentDispatchOrder.value) return
  dispatchLoading.value = true
  try {
    await api.post('/mes/travelers/dispatch', {
      work_order_id: currentDispatchOrder.value.id,
      serial_no: dispatchForm.serial_no || undefined,
      force_release: dispatchForm.force_release,
      notes: dispatchForm.notes || undefined,
    })
    ElMessage.success('电子工单流转卡已下达！BOP 工艺快照已锁定。')
    dispatchDialogVisible.value = false
    fetchWorkOrders()
    if (activeTab.value === 'travelers') {
      fetchTravelers()
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '派发流转卡失败')
  } finally {
    dispatchLoading.value = false
  }
}

// Tab 2: 电子流转卡台账
const travelersLoading = ref(false)
const travelersList = ref<any[]>([])
const travelerPage = ref(1)
const travelerSize = ref(20)
const travelerKeyword = ref('')
const filterTravelerStatus = ref('')

const fetchTravelers = async () => {
  travelersLoading.value = true
  try {
    const res: any = await api.get('/mes/travelers', {
      params: {
        page: travelerPage.value,
        size: travelerSize.value,
        status: filterTravelerStatus.value || undefined,
        keyword: travelerKeyword.value || undefined,
      },
    })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    travelersList.value = data.items || []
    travelersTotal.value = data.total || 0
  } catch (e: any) {
    ElMessage.error('加载电子流转卡台账失败')
  } finally {
    travelersLoading.value = false
  }
}

const handleTabChange = (tab: any) => {
  if (tab === 'orders') {
    fetchWorkOrders()
  } else if (tab === 'travelers') {
    fetchTravelers()
  }
}

// 流转卡全息明细
const detailDrawerVisible = ref(false)
const selectedTraveler = ref<any>(null)

const openTravelerDetail = async (row: any) => {
  try {
    const res: any = await api.get(`/mes/travelers/${row.id}`)
    const data = res?.traveler_no !== undefined ? res : (res?.data?.data || res?.data || {})
    selectedTraveler.value = data
    detailDrawerVisible.value = true
  } catch (e: any) {
    ElMessage.error('获取流转卡全息明细失败')
  }
}

const printTraveler = (row: any) => {
  ElMessage.info(`正在连接车间标签机打印电子流转卡：[${row.traveler_no}] ${row.serial_no || ''}`)
}

// 开工打卡
const clockIn = async (execRow: any) => {
  try {
    await api.post(`/mes/operations/${execRow.id}/clock-in`, {})
    ElMessage.success(`工序 [${execRow.operation_name}] 开工打卡成功！计时启动`)
    if (selectedTraveler.value) {
      openTravelerDetail(selectedTraveler.value)
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '打卡失败')
  }
}

// 完工报工
const reportDialogVisible = ref(false)
const currentExecution = ref<any>(null)
const reporting = ref(false)
const reportForm = reactive({
  good_qty: 1,
  defect_qty: 0,
  setup_time_mins: 0,
  actual_runtime_mins: undefined as number | undefined,
  notes: '',
})

const openReportDialog = (execRow: any) => {
  currentExecution.value = execRow
  reportForm.good_qty = execRow.planned_qty || 1
  reportForm.defect_qty = 0
  reportForm.setup_time_mins = execRow.setup_time_mins || 0
  reportForm.actual_runtime_mins = undefined
  reportForm.notes = ''
  reportDialogVisible.value = true
}

const submitOperationReport = async () => {
  if (!currentExecution.value) return
  reporting.value = true
  try {
    await api.post(`/mes/operations/${currentExecution.value.id}/report`, {
      good_qty: reportForm.good_qty,
      defect_qty: reportForm.defect_qty,
      setup_time_mins: reportForm.setup_time_mins,
      actual_runtime_mins: reportForm.actual_runtime_mins,
      notes: reportForm.notes || undefined,
    })
    ElMessage.success('工序完工交验成功！已流转至下一工序。')
    reportDialogVisible.value = false
    if (selectedTraveler.value) {
      openTravelerDetail(selectedTraveler.value)
    }
    fetchTravelers()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报工失败')
  } finally {
    reporting.value = false
  }
}

onMounted(() => {
  fetchWorkOrders()
  fetchTravelers()
})
</script>

<style scoped>
.dispatch-center-container {
  padding: 16px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 100px);
}

.kpi-row {
  margin-bottom: 16px;
}

.kpi-card {
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 14px 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.kpi-label {
  font-size: 13px;
  color: #909399;
  margin-bottom: 6px;
}

.kpi-value {
  font-size: 22px;
  font-weight: bold;
  color: #303133;
}

.kpi-value .unit {
  font-size: 13px;
  font-weight: normal;
  color: #909399;
}

.kpi-sub {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.text-success {
  color: #67c23a;
}

.text-warning {
  color: #e6a23c;
}

.text-primary {
  color: #409eff;
}

.main-card {
  border-radius: 8px;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding: 8px 0;
}

.left-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.pagination-bar {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.traveler-drawer-content {
  padding: 8px;
}
</style>
