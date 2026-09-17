<template>
  <div class="receipt-view-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <div class="header-action-row">
        <div class="left-tools">
          <div class="title-with-icon">
            <el-icon class="title-icon">
              <Checked />
            </el-icon>
            <span class="page-title">到货签收与 IQC 质检入库工作台</span>
          </div>

          <el-button
            type="primary"
            @click="openCreateReceiptDrawer"
          >
            <el-icon><Plus /></el-icon> 登记到货通知单
          </el-button>

          <el-radio-group
            v-model="filterStatus"
            size="small"
            @change="fetchReceipts"
          >
            <el-radio-button value="">
              全部
            </el-radio-button>
            <el-radio-button value="PENDING_INSPECTION">
              待质检
            </el-radio-button>
            <el-radio-button value="POSTED">
              已质检过账 (入库)
            </el-radio-button>
          </el-radio-group>
        </div>

        <div class="right-tools">
          <el-button
            circle
            title="刷新"
            @click="fetchReceipts"
          >
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 核心红线提示横幅 -->
      <div class="rules-banner">
        <div class="rule-chip">
          <el-icon color="#dc2626">
            <CircleCloseFilled />
          </el-icon>
          <span><strong>0% 超收容差硬拦截 (Table 18)</strong>：严禁超出采购订单未收敞口，超量直接阻断</span>
        </div>
        <div class="rule-chip">
          <el-icon color="#10b981">
            <CircleCheckFilled />
          </el-icon>
          <span><strong>唯一凭证驱动入库 (ADR-001)</strong>：检验合格/让步品自动过账生成 StockMovement，继承作业号</span>
        </div>
      </div>

      <!-- 收货通知单表格 -->
      <el-table
        v-loading="loadingReceipts"
        :data="receiptList"
        stripe
        border
        style="width: 100%; margin-top: 14px;"
      >
        <el-table-column
          type="expand"
          width="45"
        >
          <template #default="{ row }">
            <div class="nested-receipt-lines">
              <div class="nested-title">
                到货物料与 IQC 质检检验明细：
              </div>
              <el-table
                :data="row.lines || []"
                border
                size="small"
                style="width: 100%;"
              >
                <el-table-column
                  label="作业号"
                  width="120"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <span
                      v-if="line.job_no"
                      class="job-badge"
                    >{{ line.job_no }}</span>
                    <span
                      v-else
                      style="color: #94a3b8;"
                    >通用件</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="物料编码/名称"
                  min-width="180"
                >
                  <template #default="{ row: line }">
                    <div><strong>{{ line.material_name }}</strong></div>
                    <div style="font-size: 11px; color: #64748b;">
                      {{ line.material_code }}
                    </div>
                  </template>
                </el-table-column>
                <el-table-column
                  label="到货签收数"
                  prop="arrival_qty"
                  width="100"
                  align="center"
                />
                <el-table-column
                  label="合格入库"
                  prop="accepted_qty"
                  width="95"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <span style="color: #10b981; font-weight: 700;">{{ line.accepted_qty }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="让步接收"
                  prop="concession_qty"
                  width="95"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <span style="color: #f59e0b; font-weight: 700;">{{ line.concession_qty }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="报废/退货"
                  width="110"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <span style="color: #ef4444;">{{ (line.scrap_qty || 0) + (line.returned_qty || 0) }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="IQC质检结果"
                  width="120"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <el-tag
                      size="small"
                      :type="getQcStatusTagType(line.qc_status)"
                    >
                      {{ getQcStatusLabel(line.qc_status) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  label="入库凭证号"
                  min-width="140"
                  align="center"
                >
                  <template #default="{ row: line }">
                    <span
                      v-if="line.stock_movement_id"
                      class="stock-mov-badge"
                    >凭证#{{ line.stock_movement_id }}</span>
                    <span
                      v-else
                      style="color: #94a3b8;"
                    >待过账</span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="receipt_no"
          label="收货通知单号"
          width="170"
        >
          <template #default="{ row }">
            <span class="mono-no">{{ row.receipt_no }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="关联采购订单"
          width="160"
        >
          <template #default="{ row }">
            <span style="font-weight: 600;">PO#{{ row.po_id }}</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="delivery_note_no"
          label="送货单号/运单"
          width="150"
        >
          <template #default="{ row }">
            {{ row.delivery_note_no || '-' }}
          </template>
        </el-table-column>

        <el-table-column
          prop="received_date"
          label="到货签收日期"
          width="120"
          align="center"
        />

        <el-table-column
          prop="receiver_name"
          label="签收仓管员"
          width="110"
          align="center"
        />

        <el-table-column
          prop="status"
          label="单据状态"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.status === 'POSTED' ? 'success' : 'warning'"
            >
              {{ row.status === 'POSTED' ? '已质检过账' : '待质检检验' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="notes"
          label="收货说明"
          min-width="160"
          show-overflow-tooltip
        />

        <el-table-column
          label="操作"
          width="150"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.status !== 'POSTED'"
              link
              type="primary"
              size="small"
              @click="openInspectDialog(row)"
            >
              IQC质检录入
            </el-button>
            <span
              v-else
              style="color: #67c23a; font-size: 12px;"
            >已生成入库流水</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 2. 登记到货通知单抽屉 (含 0% 超收前端强阻断) -->
    <el-drawer
      v-model="createDrawerVisible"
      title="登记外购件/外协件到货签收通知"
      size="60%"
      destroy-on-close
    >
      <el-form
        ref="createFormRef"
        :model="receiptForm"
        label-width="120px"
      >
        <el-form-item label="建议收货单号">
          <el-input
            v-model="receiptForm.receipt_no"
            disabled
          />
        </el-form-item>

        <el-form-item
          label="采购订单 (PO)"
          required
        >
          <el-select
            v-model="receiptForm.po_id"
            placeholder="请选择执行中的采购订单"
            style="width: 100%;"
            @change="handleSelectPo"
          >
            <el-option
              v-for="po in inTransitOrders"
              :key="po.id"
              :label="`${po.po_no} - ${po.supplier_name} (¥${po.total_amount})`"
              :value="po.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="送货单号/运单">
          <el-input
            v-model="receiptForm.delivery_note_no"
            placeholder="输入送货单号便于核实"
          />
        </el-form-item>

        <el-form-item label="签收日期">
          <el-date-picker
            v-model="receiptForm.received_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item label="到货批次明细">
          <div
            v-if="selectedPoLines.length === 0"
            style="color: #94a3b8; font-size: 13px;"
          >
            请先选择执行中的采购订单
          </div>
          <el-table
            v-else
            :data="selectedPoLines"
            border
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              label="物料"
              min-width="150"
            >
              <template #default="{ row }">
                <div>{{ row.material_name }}</div>
                <div style="font-size: 11px; color: #64748b;">
                  {{ row.material_code }}
                </div>
              </template>
            </el-table-column>
            <el-table-column
              label="未收敞口(open)"
              prop="open_qty"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <span style="font-weight: 700; color: #dc2626;">{{ row.open_qty }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="本次实际到货数"
              width="150"
              align="center"
            >
              <template #default="{ row }">
                <el-input-number
                  v-model="row.input_arrival_qty"
                  :min="0"
                  :max="row.open_qty"
                  :step="1"
                  size="small"
                  controls-position="right"
                />
                <div
                  v-if="row.input_arrival_qty > row.open_qty"
                  style="color: #dc2626; font-size: 11px; margin-top: 2px;"
                >
                  超收 0% 严禁提交！
                </div>
              </template>
            </el-table-column>
          </el-table>
        </el-form-item>

        <el-form-item label="收货备注">
          <el-input
            v-model="receiptForm.notes"
            type="textarea"
            :rows="2"
            placeholder="如：外包装完好，附带出厂材质合格证"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="createDrawerVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :disabled="isOverReceiptExceeded"
          :loading="creatingReceipt"
          @click="submitCreateReceipt"
        >
          确认签收到货 (进入IQC待质检)
        </el-button>
      </template>
    </el-drawer>

    <!-- 3. IQC 质检处置与凭证入库对话框 (ADR-001) -->
    <el-dialog
      v-model="inspectDialogVisible"
      title="IQC 质检处置与凭证驱动入库 (ADR-001)"
      width="680px"
      destroy-on-close
    >
      <div class="inspect-tip-box">
        <el-icon><InfoFilled /></el-icon>
        <span>
          质检数量遵循<strong>数量守恒定律</strong>：合格数 + 让步接收数 + 报废数 + 退货数 必须严格等于到货数量。
          合格品与让步品确认后将<strong>自动生成 StockMovement 凭证入库</strong>并扣减 PO 敞口。
        </span>
      </div>

      <div
        v-if="currentInspectingReceipt"
        class="inspect-content"
      >
        <div
          v-for="line in inspectingLines"
          :key="line.receipt_line_id"
          class="line-qc-card"
        >
          <div class="line-qc-header">
            <span><strong>{{ line.material_name }}</strong> ({{ line.material_code }})</span>
            <span style="color: #2563eb; font-weight: 700;">到货数: {{ line.arrival_qty }}</span>
          </div>

          <el-row
            :gutter="12"
            style="margin-top: 12px;"
          >
            <el-col :span="6">
              <el-form-item
                label="良品合格"
                label-position="top"
              >
                <el-input-number
                  v-model="line.accepted_qty"
                  :min="0"
                  :max="line.arrival_qty"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item
                label="让步接收"
                label-position="top"
              >
                <el-input-number
                  v-model="line.concession_qty"
                  :min="0"
                  :max="line.arrival_qty"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item
                label="报废"
                label-position="top"
              >
                <el-input-number
                  v-model="line.scrap_qty"
                  :min="0"
                  :max="line.arrival_qty"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="6">
              <el-form-item
                label="退货"
                label-position="top"
              >
                <el-input-number
                  v-model="line.returned_qty"
                  :min="0"
                  :max="line.arrival_qty"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <div class="line-balance-bar">
            <span>处置汇总: {{ (line.accepted_qty + line.concession_qty + line.scrap_qty + line.returned_qty) }} / {{ line.arrival_qty }}</span>
            <span
              v-if="(line.accepted_qty + line.concession_qty + line.scrap_qty + line.returned_qty) !== line.arrival_qty"
              style="color: #dc2626; font-weight: 700;"
            >
              ⚠️ 数量不守恒，请平衡！
            </span>
            <span
              v-else
              style="color: #10b981; font-weight: 700;"
            >
              ✓ 数量守恒 (入库数: {{ line.accepted_qty + line.concession_qty }})
            </span>
          </div>

          <el-input
            v-model="line.qc_notes"
            placeholder="录入检验说明与质量评价依据"
            size="small"
            style="margin-top: 8px;"
          />
        </div>
      </div>

      <template #footer>
        <el-button @click="inspectDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :disabled="!isQcBalanced"
          :loading="submittingQc"
          @click="submitQcAndPost"
        >
          确认处置并过账入库
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Checked,
  Plus,
  Refresh,
  CircleCloseFilled,
  CircleCheckFilled,
  InfoFilled
} from '@element-plus/icons-vue'
import api from '@/api'

const receiptList = ref<any[]>([])
const loadingReceipts = ref(false)
const filterStatus = ref('')

// 新增收货单状态
const createDrawerVisible = ref(false)
const creatingReceipt = ref(false)
const inTransitOrders = ref<any[]>([])
const selectedPoLines = ref<any[]>([])
const receiptForm = reactive({
  receipt_no: '',
  po_id: null as number | null,
  delivery_note_no: '',
  received_date: '',
  notes: ''
})

// IQC 质检状态
const inspectDialogVisible = ref(false)
const currentInspectingReceipt = ref<any>(null)
const inspectingLines = ref<any[]>([])
const submittingQc = ref(false)

// 标签映射
const getQcStatusLabel = (s: string) => {
  switch (s) {
    case 'PASS': return '合格'
    case 'CONCESSION': return '让步接收'
    case 'FAIL': return '不合格'
    default: return '待检'
  }
}

const getQcStatusTagType = (s: string) => {
  switch (s) {
    case 'PASS': return 'success'
    case 'CONCESSION': return 'warning'
    case 'FAIL': return 'danger'
    default: return 'info'
  }
}

// 0% 超收计算属性拦截
const isOverReceiptExceeded = computed(() => {
  if (selectedPoLines.value.length === 0) return true
  const hasValidArrival = selectedPoLines.value.some(l => (l.input_arrival_qty || 0) > 0)
  if (!hasValidArrival) return true
  return selectedPoLines.value.some(l => (l.input_arrival_qty || 0) > l.open_qty)
})

// 质检数量守恒计算属性
const isQcBalanced = computed(() => {
  if (inspectingLines.value.length === 0) return false
  return inspectingLines.value.every(line => {
    const total = (line.accepted_qty || 0) + (line.concession_qty || 0) + (line.scrap_qty || 0) + (line.returned_qty || 0)
    return Math.abs(total - line.arrival_qty) < 0.001
  })
})

// 1. 获取收货通知单
const fetchReceipts = async () => {
  loadingReceipts.value = true
  try {
    const res: any = await api.get('/purchase/receipts', {
      params: { status: filterStatus.value || undefined }
    })
    receiptList.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取收货通知列表失败')
  } finally {
    loadingReceipts.value = false
  }
}

// 2. 创建收货单抽屉
const openCreateReceiptDrawer = async () => {
  try {
    const nextRes: any = await api.get('/purchase/receipts/next-no')
    receiptForm.receipt_no = nextRes.next_receipt_no
    receiptForm.po_id = null
    receiptForm.delivery_note_no = ''
    receiptForm.received_date = new Date().toISOString().slice(0, 10)
    receiptForm.notes = ''
    selectedPoLines.value = []

    // 获取执行中的采购订单
    const poRes: any = await api.get('/purchase/orders')
    inTransitOrders.value = (poRes.items || []).filter((x: any) => x.status === 'IN_TRANSIT' || x.status === 'PARTIALLY_RECEIVED')

    createDrawerVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '初始化收货表单失败')
  }
}

const handleSelectPo = async (poId: number) => {
  try {
    const poDetail: any = await api.get(`/purchase/orders/${poId}`)
    selectedPoLines.value = (poDetail.lines || []).map((line: any) => ({
      ...line,
      input_arrival_qty: line.open_qty // 默认全量填入，但允许微调，并卡死不能超过 open_qty
    }))
  } catch (err: any) {
    ElMessage.error(err.message || '获取采购订单明细失败')
  }
}

const submitCreateReceipt = async () => {
  if (!receiptForm.po_id) return
  creatingReceipt.value = true

  const linesToSend = selectedPoLines.value
    .filter(l => (l.input_arrival_qty || 0) > 0)
    .map(l => ({
      po_line_id: l.id,
      arrival_qty: l.input_arrival_qty
    }))

  try {
    await api.post('/purchase/receipts', {
      po_id: receiptForm.po_id,
      delivery_note_no: receiptForm.delivery_note_no,
      received_date: receiptForm.received_date,
      notes: receiptForm.notes,
      lines: linesToSend
    })
    ElMessage.success('到货签收单创建成功，已进入待质检池！')
    createDrawerVisible.value = false
    fetchReceipts()
  } catch (err: any) {
    ElMessage.error(err.message || '登记到货单失败')
  } finally {
    creatingReceipt.value = false
  }
}

// 3. IQC 质检与凭证过账
const openInspectDialog = (receipt: any) => {
  currentInspectingReceipt.value = receipt
  inspectingLines.value = (receipt.lines || []).map((l: any) => ({
    receipt_line_id: l.id,
    material_name: l.material_name,
    material_code: l.material_code,
    arrival_qty: l.arrival_qty,
    accepted_qty: l.arrival_qty, // 默认全部合格
    concession_qty: 0,
    scrap_qty: 0,
    returned_qty: 0,
    qc_notes: ''
  }))
  inspectDialogVisible.value = true
}

const submitQcAndPost = async () => {
  if (!currentInspectingReceipt.value) return
  submittingQc.value = true
  try {
    await api.post(`/purchase/receipts/${currentInspectingReceipt.value.id}/inspect`, {
      items: inspectingLines.value.map(x => ({
        receipt_line_id: x.receipt_line_id,
        accepted_qty: x.accepted_qty,
        concession_qty: x.concession_qty,
        scrap_qty: x.scrap_qty,
        returned_qty: x.returned_qty,
        qc_notes: x.qc_notes
      }))
    })
    ElMessage.success('IQC 质检处置完成！已成功过账生成出入库凭证并扣减订单敞口！')
    inspectDialogVisible.value = false
    fetchReceipts()
  } catch (err: any) {
    ElMessage.error(err.message || '质检入库失败')
  } finally {
    submittingQc.value = false
  }
}

onMounted(() => {
  fetchReceipts()
})
</script>

<style scoped>
.receipt-view-container {
  padding: 16px;
  background-color: #f1f5f9;
  min-height: calc(100vh - 100px);
}

.main-card {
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
  color: #10b981;
}

.page-title {
  font-size: 17px;
  font-weight: 700;
  color: #1e293b;
}

.right-tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.rules-banner {
  margin-top: 14px;
  padding: 10px 14px;
  background-color: #f8fafc;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  display: flex;
  flex-wrap: wrap;
  gap: 24px;
}

.rule-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #334155;
}

.mono-no {
  font-family: monospace;
  font-weight: 700;
  color: #0f172a;
}

.job-badge {
  font-weight: 700;
  color: #d97706;
}

.stock-mov-badge {
  color: #2563eb;
  font-weight: 600;
  font-family: monospace;
}

.nested-receipt-lines {
  padding: 12px 16px;
  background-color: #f8fafc;
  border-radius: 6px;
}

.nested-title {
  font-size: 13px;
  font-weight: 700;
  color: #334155;
  margin-bottom: 8px;
}

.inspect-tip-box {
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 13px;
  color: #166534;
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.line-qc-card {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 12px;
}

.line-qc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 14px;
  border-bottom: 1px solid #e2e8f0;
  padding-bottom: 6px;
}

.line-balance-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  padding: 6px 10px;
  border-radius: 4px;
  margin-top: 6px;
}
</style>
