<template>
  <div class="asm-tickets-page">
    <el-card shadow="never">
      <template #header>
        <div class="toolbar">
          <div class="left-filters">
            <el-input
              v-model="keyword"
              placeholder="搜索 SR工单号 / SN / 作业号 / 客户..."
              clearable
              style="width: 260px;"
              @keyup.enter="loadTickets"
            />
            <el-select
              v-model="statusFilter"
              placeholder="工单状态"
              clearable
              style="width: 140px;"
              @change="loadTickets"
            >
              <el-option
                label="待受理"
                value="NEW"
              />
              <el-option
                label="已派工"
                value="DISPATCHED"
              />
              <el-option
                label="现场处理中"
                value="IN_SERVICE"
              />
              <el-option
                label="待核验"
                value="PENDING_VERIFY"
              />
              <el-option
                label="已关闭"
                value="CLOSED"
              />
            </el-select>
            <el-button
              type="primary"
              @click="loadTickets"
            >
              查询
            </el-button>
          </div>
          <el-button
            type="primary"
            @click="openCreateDialog"
          >
            + 受理内部售后报修 (SR)
          </el-button>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="tickets"
        border
        stripe
      >
        <el-table-column
          prop="ticket_no"
          label="售后工单号"
          width="140"
        />
        <el-table-column
          prop="serial_no"
          label="设备出厂编号"
          width="175"
        />
        <el-table-column
          prop="customer_name"
          label="客户名称"
          min-width="150"
          show-overflow-tooltip
        />
        <el-table-column
          prop="fault_category"
          label="故障域"
          width="140"
        >
          <template #default="{ row }">
            {{ faultLabel(row.fault_category) }}
          </template>
        </el-table-column>
        <el-table-column
          prop="fault_desc"
          label="故障描述"
          min-width="200"
          show-overflow-tooltip
        />
        <el-table-column
          prop="warranty_judgement"
          label="质保判定"
          width="105"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.warranty_judgement === 'IN_WARRANTY' ? 'success' : 'danger'"
            >
              {{ row.warranty_judgement === 'IN_WARRANTY' ? '保内' : '过保' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="assignee_name"
          label="售后负责人"
          width="110"
        />
        <el-table-column
          prop="vehicle_apply_no"
          label="联动派车"
          width="125"
        />
        <el-table-column
          prop="status"
          label="状态"
          width="105"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="statusTag(row.status)"
            >
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="140"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              @click="openWorkspace(row.id)"
            >
              穿透处理工作台
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新建工单弹窗 -->
    <el-dialog
      v-model="createVisible"
      title="内部受理售后报修工单 (SR-YYMM-NNN)"
      width="600px"
    >
      <el-form
        :model="createForm"
        label-width="125px"
      >
        <el-form-item
          label="报修设备"
          required
        >
          <el-select
            v-model="createForm.asset_id"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="a in assets"
              :key="a.id"
              :label="`${a.serial_no} | ${a.asset_name} (${a.customer_name || '-'})`"
              :value="a.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="报修联系人"
          required
        >
          <el-input
            v-model="createForm.reporter_name"
            placeholder="客户现场联系人或内部提报销售姓名"
          />
        </el-form-item>
        <el-form-item label="联系电话">
          <el-input v-model="createForm.reporter_phone" />
        </el-form-item>
        <el-form-item label="故障域分类">
          <el-select
            v-model="createForm.fault_category"
            style="width: 100%;"
          >
            <el-option
              label="液力端 (密封渗漏/压降)"
              value="HYDRAULIC_END"
            />
            <el-option
              label="动力端 (温升/异响)"
              value="POWER_END"
            />
            <el-option
              label="高压管路与接头"
              value="PIPING_FITTING"
            />
            <el-option
              label="电气PLC与测控"
              value="PLC_CONTROL"
            />
            <el-option
              label="现场工况与操作"
              value="SITE_CONDITION"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="紧急程度">
          <el-select
            v-model="createForm.urgency_level"
            style="width: 100%;"
          >
            <el-option
              label="一般"
              value="NORMAL"
            />
            <el-option
              label="紧急"
              value="URGENT"
            />
            <el-option
              label="停机特急"
              value="CRITICAL_STOP"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="指派售后服务人">
          <el-select
            v-model="createForm.assignee_id"
            filterable
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="u in staffList"
              :key="u.id"
              :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''}`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="故障现象描述"
          required
        >
          <el-input
            v-model="createForm.fault_desc"
            type="textarea"
            :rows="3"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitCreateTicket"
        >
          提交建单
        </el-button>
      </template>
    </el-dialog>

    <!-- 双栏穿透处理抽屉 -->
    <el-drawer
      v-model="drawerVisible"
      :title="`售后工单工作台 · ${currentTicket?.ticket_no || ''}`"
      size="90%"
    >
      <el-row
        v-if="currentTicket"
        :gutter="16"
      >
        <!-- 左栏：派工、外勤轨迹、现场复测、派车、定责与关单 -->
        <el-col
          :xs="24"
          :lg="12"
        >
          <el-card
            shadow="never"
            class="sub-card"
          >
            <template #header>
              <div class="card-head">
                <span>工单协同与处理动作</span>
                <el-tag :type="statusTag(currentTicket.status)">
                  {{ statusText(currentTicket.status) }}
                </el-tag>
              </div>
            </template>

            <el-descriptions
              :column="2"
              border
              size="small"
            >
              <el-descriptions-item label="设备编号">
                {{ currentTicket.serial_no }}
              </el-descriptions-item>
              <el-descriptions-item label="作业号">
                {{ currentTicket.job_no || '-' }}
              </el-descriptions-item>
              <el-descriptions-item label="质保状态">
                {{ currentTicket.warranty_judgement }}
              </el-descriptions-item>
              <el-descriptions-item label="定责口径">
                {{ currentTicket.liability_type }} ({{ currentTicket.paid_job_no || '无P号' }})
              </el-descriptions-item>
              <el-descriptions-item label="当前售后人">
                {{ currentTicket.assignee_name || '未指派' }}
              </el-descriptions-item>
              <el-descriptions-item label="关联派车单">
                {{ currentTicket.vehicle_apply_no || '未发起' }}
              </el-descriptions-item>
            </el-descriptions>

            <div
              v-if="currentTicket.status !== 'CLOSED'"
              class="action-bar"
            >
              <el-select
                v-model="dispatchAssigneeId"
                placeholder="指定售后服务人"
                filterable
                size="small"
                style="width: 170px;"
              >
                <el-option
                  v-for="u in staffList"
                  :key="u.id"
                  :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''}`"
                  :value="u.id"
                />
              </el-select>
              <el-button
                type="primary"
                size="small"
                @click="handleDispatch"
              >
                钉钉派工
              </el-button>
              <el-button
                type="warning"
                size="small"
                @click="vehicleVisible = true"
              >
                联动维修派车
              </el-button>
              <el-button
                type="success"
                size="small"
                @click="retestVisible = true"
              >
                录入现场复测
              </el-button>
              <el-button
                size="small"
                @click="liabilityVisible = true"
              >
                定责/转P号
              </el-button>
              <el-button
                type="danger"
                size="small"
                @click="closeVisible = true"
              >
                结案关单
              </el-button>
            </div>

            <!-- 追加排查轨迹 -->
            <div
              v-if="currentTicket.status !== 'CLOSED'"
              class="log-form"
            >
              <el-input
                v-model="logContent"
                placeholder="填写排查日志、外勤打卡或远程指导结论..."
                size="small"
              />
              <el-button
                type="primary"
                plain
                size="small"
                @click="handleAddLog"
              >
                记录轨迹
              </el-button>
            </div>

            <el-timeline style="margin-top: 14px;">
              <el-timeline-item
                v-for="log in currentTicket.logs || []"
                :key="log.id"
                :timestamp="`${log.created_at} · ${log.operator_name}`"
                placement="top"
              >
                <strong>[{{ log.action_type }}]</strong> {{ log.content }}
              </el-timeline-item>
            </el-timeline>
          </el-card>
        </el-col>

        <!-- 右栏：出厂数字出生证明穿透 -->
        <el-col
          :xs="24"
          :lg="12"
        >
          <el-card
            shadow="never"
            class="sub-card"
          >
            <template #header>
              <span>出厂数字出生证明 (双限质保 / MBOM / 谱系 / 曲线)</span>
            </template>

            <el-tabs v-model="contextTab">
              <el-tab-pane
                label="质保与协议"
                name="warranty"
              >
                <el-descriptions
                  v-if="ticketContext?.asset"
                  :column="2"
                  border
                  size="small"
                >
                  <el-descriptions-item label="发货日">
                    {{ ticketContext.asset.ship_date || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="验收投运日">
                    {{ ticketContext.asset.commissioning_date || '未完成SAT' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="质保起止">
                    {{ ticketContext.asset.warranty_start_date || '-' }} ~ {{ ticketContext.asset.warranty_end_date || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="当前累计工时">
                    {{ ticketContext.asset.running_hours }} 小时
                  </el-descriptions-item>
                  <el-descriptions-item label="技术协议编号">
                    {{ ticketContext.technical_agreement?.agreement_no || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="原机电设计师">
                    {{ ticketContext.design_owners?.mech_designer_name || '-' }} / {{ ticketContext.design_owners?.auto_designer_name || '-' }}
                  </el-descriptions-item>
                </el-descriptions>
              </el-tab-pane>

              <el-tab-pane
                label="出厂/复测曲线"
                name="curves"
              >
                <div
                  ref="curveChartRef"
                  style="height: 250px; width: 100%;"
                />
              </el-tab-pane>

              <el-tab-pane
                label="易损件与MBOM"
                name="bom"
              >
                <el-table
                  :data="ticketContext?.bom_parts || []"
                  border
                  size="small"
                  max-height="280"
                >
                  <el-table-column
                    prop="code"
                    label="物料编码"
                    width="150"
                  />
                  <el-table-column
                    prop="name"
                    label="名称"
                  />
                  <el-table-column
                    prop="quantity"
                    label="定额"
                    width="70"
                  />
                  <el-table-column
                    label="易损"
                    width="70"
                  >
                    <template #default="{ row }">
                      <el-tag
                        v-if="row.is_wear_part"
                        size="small"
                        type="warning"
                      >
                        是
                      </el-tag>
                    </template>
                  </el-table-column>
                </el-table>
              </el-tab-pane>

              <el-tab-pane
                label="装配谱系"
                name="genealogy"
              >
                <el-table
                  :data="ticketContext?.genealogy || []"
                  border
                  size="small"
                  max-height="280"
                >
                  <el-table-column
                    prop="component_code"
                    label="关键件编码"
                    width="140"
                  />
                  <el-table-column
                    prop="component_name"
                    label="零件名称"
                  />
                  <el-table-column
                    prop="lot_no"
                    label="批次号"
                    width="110"
                  />
                  <el-table-column
                    prop="component_serial_no"
                    label="序列号SN"
                    width="120"
                  />
                </el-table>
              </el-tab-pane>
            </el-tabs>
          </el-card>
        </el-col>
      </el-row>
    </el-drawer>

    <!-- 联动派车弹窗 -->
    <el-dialog
      v-model="vehicleVisible"
      title="联动发起“维修调试”派车申请"
      width="480px"
    >
      <el-form
        :model="vehicleForm"
        label-width="115px"
      >
        <el-form-item label="车型">
          <el-select
            v-model="vehicleForm.requested_car_type"
            style="width: 100%;"
          >
            <el-option
              label="小车"
              value="小车"
            />
            <el-option
              label="微货"
              value="微货"
            />
            <el-option
              label="货车(5吨)"
              value="货车(5吨)"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="出发时间">
          <el-date-picker
            v-model="vehicleForm.planned_start_time"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="预计返回">
          <el-date-picker
            v-model="vehicleForm.planned_return_time"
            type="datetime"
            value-format="YYYY-MM-DDTHH:mm:ss"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item
          label="客户现场地址"
          required
        >
          <el-input v-model="vehicleForm.detailed_address" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="vehicleVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitVehicleApply"
        >
          生成派车单
        </el-button>
      </template>
    </el-dialog>

    <!-- 现场复测录入弹窗 -->
    <el-dialog
      v-model="retestVisible"
      title="录入维修后现场保压复测数据"
      width="460px"
    >
      <el-form
        :model="retestForm"
        label-width="120px"
      >
        <el-form-item label="目标压力 (MPa)">
          <el-input-number
            v-model="retestForm.target_pressure_mpa"
            :min="1"
          />
        </el-form-item>
        <el-form-item label="实测峰值 (MPa)">
          <el-input-number
            v-model="retestForm.actual_max_pressure"
            :min="0"
          />
        </el-form-item>
        <el-form-item label="实测压降 (MPa)">
          <el-input-number
            v-model="retestForm.actual_drop_mpa"
            :min="0"
            :step="0.1"
          />
        </el-form-item>
        <el-form-item label="复测结论">
          <el-select v-model="retestForm.result">
            <el-option
              label="合格 (PASS)"
              value="PASS"
            />
            <el-option
              label="不合格 (FAIL)"
              value="FAIL"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="retestVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitRetest"
        >
          保存复测
        </el-button>
      </template>
    </el-dialog>

    <!-- 定责弹窗 -->
    <el-dialog
      v-model="liabilityVisible"
      title="售后定责与保外 P 号关联"
      width="480px"
    >
      <el-form
        :model="liabilityForm"
        label-width="130px"
      >
        <el-form-item label="定责口径">
          <el-select
            v-model="liabilityForm.liability_type"
            style="width: 100%;"
          >
            <el-option
              label="厂方质保"
              value="MANUFACTURER_WARRANTY"
            />
            <el-option
              label="易损件正常损耗"
              value="WEAR_PART_NORMAL"
            />
            <el-option
              label="客户工况/误操作"
              value="CUSTOMER_MISUSE"
            />
            <el-option
              label="过保收费"
              value="OUT_OF_WARRANTY"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="指定售后审批人">
          <el-select
            v-model="liabilityForm.liability_approver_id"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="u in staffList"
              :key="u.id"
              :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''}`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="关联 PYYNNN 作业号">
          <el-input
            v-model="liabilityForm.paid_job_no"
            placeholder="如 P26015"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="liabilityVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitLiability"
        >
          确认定责
        </el-button>
      </template>
    </el-dialog>

    <!-- 结单弹窗 -->
    <el-dialog
      v-model="closeVisible"
      title="售后工单结案关闭"
      width="480px"
    >
      <el-form
        :model="closeForm"
        label-width="110px"
      >
        <el-form-item
          label="故障根因"
          required
        >
          <el-input
            v-model="closeForm.root_cause"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
        <el-form-item
          label="解决方案"
          required
        >
          <el-input
            v-model="closeForm.solution_summary"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
        <el-form-item label="满意度评分">
          <el-rate v-model="closeForm.satisfaction_score" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="closeVisible = false">
          取消
        </el-button>
        <el-button
          type="danger"
          @click="submitClose"
        >
          确认关单
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRoute } from 'vue-router'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import { asmApi } from '@/api/asm'

const route = useRoute()
const loading = ref(false)
const keyword = ref('')
const statusFilter = ref('')
const tickets = ref<any[]>([])
const assets = ref<any[]>([])
const staffList = ref<any[]>([])

const createVisible = ref(false)
const drawerVisible = ref(false)
const vehicleVisible = ref(false)
const retestVisible = ref(false)
const liabilityVisible = ref(false)
const closeVisible = ref(false)

const currentTicket = ref<any>(null)
const ticketContext = ref<any>(null)
const contextTab = ref('warranty')
const dispatchAssigneeId = ref<number | undefined>(undefined)
const logContent = ref('')

const curveChartRef = ref<HTMLElement | null>(null)
let curveChart: echarts.ECharts | null = null

const createForm = ref({
  asset_id: undefined as number | undefined,
  reporter_name: '',
  reporter_phone: '',
  fault_category: 'HYDRAULIC_END',
  urgency_level: 'NORMAL',
  assignee_id: undefined as number | undefined,
  fault_desc: ''
})

const vehicleForm = ref({
  requested_car_type: '小车',
  planned_start_time: new Date().toISOString().slice(0, 19),
  planned_return_time: new Date(Date.now() + 8 * 3600 * 1000).toISOString().slice(0, 19),
  detailed_address: '客户设备现场'
})

const retestForm = ref({
  target_pressure_mpa: 70,
  actual_max_pressure: 70,
  actual_drop_mpa: 0.2,
  result: 'PASS'
})

const liabilityForm = ref({
  liability_type: 'MANUFACTURER_WARRANTY',
  liability_approver_id: undefined as number | undefined,
  paid_job_no: ''
})

const closeForm = ref({
  root_cause: '',
  solution_summary: '',
  satisfaction_score: 5
})

const faultLabel = (cat: string) => {
  const m: Record<string, string> = {
    HYDRAULIC_END: '液力端',
    POWER_END: '动力端',
    PIPING_FITTING: '高压管路',
    PLC_CONTROL: '电气PLC',
    SITE_CONDITION: '工况操作'
  }
  return m[cat] || cat
}

const statusTag = (s: string) => {
  if (s === 'CLOSED') return 'success'
  if (s === 'DISPATCHED' || s === 'IN_SERVICE') return 'warning'
  if (s === 'PENDING_VERIFY') return 'primary'
  return 'info'
}

const statusText = (s: string) => {
  const m: Record<string, string> = {
    NEW: '待受理',
    TRIAGING: '分诊中',
    DISPATCHED: '已派工',
    IN_SERVICE: '处理中',
    PENDING_PARTS: '待备件',
    PENDING_VERIFY: '待核验',
    CLOSED: '已关闭'
  }
  return m[s] || s
}

const loadTickets = async () => {
  loading.value = true
  try {
    const res = await asmApi.listTickets({
      keyword: keyword.value || undefined,
      status: statusFilter.value || undefined,
      page: 1,
      size: 50
    })
    tickets.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '加载工单失败')
  } finally {
    loading.value = false
  }
}

const loadBaseOptions = async () => {
  try {
    const [a, s] = await Promise.all([asmApi.listEquipments(), asmApi.listServiceStaff()])
    assets.value = a || []
    staffList.value = s || []
  } catch (e) {}
}

const renderCurveChart = () => {
  if (!curveChartRef.value) return
  if (!curveChart) curveChart = echarts.init(curveChartRef.value)
  const factoryTests = ticketContext.value?.factory_pressure_tests || []
  const factoryCurve = (factoryTests[0]?.curve_data || []).map((pt: any) => [pt.t ?? pt.time ?? 0, pt.p ?? pt.pressure ?? 0])
  const siteCurve = (currentTicket.value?.site_retest_pressure_data?.curve_data || []).map((pt: any) => [pt.t ?? pt.time ?? 0, pt.p ?? pt.pressure ?? 0])

  curveChart.setOption({
    tooltip: { trigger: 'axis' },
    legend: { data: ['出厂基线曲线', '现场复测曲线'] },
    xAxis: { type: 'value', name: '时间(s)' },
    yAxis: { type: 'value', name: '压力(MPa)' },
    series: [
      { name: '出厂基线曲线', type: 'line', smooth: true, data: factoryCurve },
      { name: '现场复测曲线', type: 'line', smooth: true, data: siteCurve }
    ]
  })
}

watch(contextTab, async (val) => {
  if (val === 'curves') {
    await nextTick()
    renderCurveChart()
  }
})

const openWorkspace = async (ticketId: number) => {
  try {
    const [t, ctx] = await Promise.all([
      asmApi.getTicket(ticketId),
      asmApi.getTicketContext(ticketId)
    ])
    currentTicket.value = t
    ticketContext.value = ctx
    dispatchAssigneeId.value = t.assignee_id || staffList.value[0]?.id
    liabilityForm.value.liability_type = t.liability_type
    liabilityForm.value.liability_approver_id = t.liability_approver_id
    liabilityForm.value.paid_job_no = t.paid_job_no || ''
    vehicleForm.value.detailed_address = ctx?.asset?.install_address || '客户现场'
    drawerVisible.value = true
    await nextTick()
    if (contextTab.value === 'curves') renderCurveChart()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '打开工单详情失败')
  }
}

const openCreateDialog = async () => {
  await loadBaseOptions()
  createVisible.value = true
}

const submitCreateTicket = async () => {
  if (!createForm.value.asset_id || !createForm.value.reporter_name || !createForm.value.fault_desc) {
    ElMessage.warning('请完善报修设备、联系人与故障描述')
    return
  }
  try {
    await asmApi.createTicket(createForm.value as any)
    ElMessage.success('售后工单已创建')
    createVisible.value = false
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '创建失败')
  }
}

const handleDispatch = async () => {
  if (!currentTicket.value || !dispatchAssigneeId.value) return
  try {
    currentTicket.value = await asmApi.dispatchTicket(currentTicket.value.id, {
      assignee_id: dispatchAssigneeId.value
    })
    ElMessage.success('已派工并推送钉钉官方待办')
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '派工失败')
  }
}

const handleAddLog = async () => {
  if (!currentTicket.value || !logContent.value.trim()) return
  try {
    currentTicket.value = await asmApi.addTicketLog(currentTicket.value.id, {
      action_type: 'WORK_LOG',
      content: logContent.value.trim()
    })
    logContent.value = ''
    ElMessage.success('处理轨迹已记录')
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '记录失败')
  }
}

const submitVehicleApply = async () => {
  if (!currentTicket.value) return
  try {
    const res = await asmApi.createLinkedVehicleApply(currentTicket.value.id, vehicleForm.value)
    currentTicket.value = res.ticket
    ElMessage.success(`已联动生成派车单 ${res.apply_no}`)
    vehicleVisible.value = false
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '派车单发起失败')
  }
}

const submitRetest = async () => {
  if (!currentTicket.value) return
  try {
    currentTicket.value = await asmApi.uploadSiteRetest(currentTicket.value.id, retestForm.value)
    ElMessage.success('已保存现场复测打压记录')
    retestVisible.value = false
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '复测录入失败')
  }
}

const submitLiability = async () => {
  if (!currentTicket.value) return
  try {
    currentTicket.value = await asmApi.updateTicketLiability(currentTicket.value.id, liabilityForm.value)
    ElMessage.success('已更新售后定责')
    liabilityVisible.value = false
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '定责失败')
  }
}

const submitClose = async () => {
  if (!currentTicket.value || !closeForm.value.root_cause || !closeForm.value.solution_summary) {
    ElMessage.warning('请填写故障根因与解决方案')
    return
  }
  try {
    currentTicket.value = await asmApi.closeTicket(currentTicket.value.id, closeForm.value)
    ElMessage.success('工单已结案关闭')
    closeVisible.value = false
    loadTickets()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '关闭失败')
  }
}

onMounted(async () => {
  await Promise.all([loadTickets(), loadBaseOptions()])
  const qid = Number(route.query.ticket_id)
  if (qid) {
    openWorkspace(qid)
  }
})

onUnmounted(() => {
  curveChart?.dispose()
})
</script>

<style scoped>
.asm-tickets-page {
  padding: 4px;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.left-filters {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.action-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}
.log-form {
  display: flex;
  gap: 8px;
  margin-top: 12px;
}
</style>
