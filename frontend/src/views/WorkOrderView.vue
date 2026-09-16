<template>
  <div class="work-order-page">
    <el-card
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><List /></el-icon>
            <span>MES 车间生产排产工单与工艺工序台账</span>
          </div>
          <div class="header-actions">
            <el-button
              type="primary"
              @click="openCreateDialog"
            >
              <el-icon><Plus /></el-icon> 创建新工单
            </el-button>
          </div>
        </div>
      </template>

      <!-- 检索区 -->
      <div class="search-bar">
        <el-form
          :inline="true"
          :model="searchForm"
        >
          <el-form-item label="工单编号/负责人">
            <el-input
              v-model="searchForm.keyword"
              placeholder="搜索单号、工序或负责人"
              clearable
              @keyup.enter="fetchOrders"
            />
          </el-form-item>
          <el-form-item label="当前工序">
            <el-select
              v-model="searchForm.operation_id"
              placeholder="全部工序"
              clearable
              style="width: 180px;"
            >
              <el-option
                v-for="op in operationOptions"
                :key="op.id"
                :label="`[${op.op_code}] ${op.op_name}`"
                :value="op.id"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="工单状态">
            <el-select
              v-model="searchForm.status"
              placeholder="全部状态"
              clearable
              style="width: 140px;"
            >
              <el-option
                label="生产进行中"
                value="IN_PROGRESS"
              />
              <el-option
                label="排产规划中"
                value="PENDING"
              />
              <el-option
                label="已完工验收"
                value="COMPLETED"
              />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              @click="fetchOrders"
            >
              <el-icon><Search /></el-icon> 查询
            </el-button>
            <el-button @click="handleReset">
              <el-icon><Refresh /></el-icon> 重置
            </el-button>
          </el-form-item>
        </el-form>
      </div>

      <el-table
        v-loading="loading"
        :data="orders"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="order_no"
          label="工单编号"
          min-width="160"
          sortable
        >
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.order_no }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="material"
          label="目标产品/零件"
          min-width="200"
        >
          <template #default="{ row }">
            <div style="font-weight: 500;">
              {{ row.material?.name || '70MPa 试验台' }}
            </div>
            <span style="font-size: 11px; color: #909399;">{{ row.material?.code || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="plan_qty"
          label="计划产量"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <span style="font-weight: bold;">{{ row.plan_qty }} 台</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="completed_qty"
          label="已完工"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <span style="color: #67c23a; font-weight: bold;">{{ row.completed_qty || 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="current_step"
          label="当前标准工序"
          min-width="150"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'COMPLETED' ? 'success' : 'primary'"
              effect="plain"
            >
              {{ row.operation?.op_name || row.current_step || '下料工步' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="manager_name"
          label="车间负责人"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <div style="display: flex; align-items: center; justify-content: center; gap: 4px;">
              <el-icon style="color: #409eff;">
                <User />
              </el-icon>
              <span>{{ row.manager_name || '-' }}</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column
          prop="status"
          label="工单状态"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)">
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="due_time"
          label="计划交期"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <span>{{ row.due_time ? row.due_time.slice(0, 10) : '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          label="工单操作"
          width="280"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="handleSendNotice(row)"
            >
              钉钉派发
            </el-button>
            <el-button
              link
              type="success"
              size="small"
              @click="openQuickReport(row)"
            >
              工序报工
            </el-button>
            <el-button
              link
              type="info"
              size="small"
              @click="viewHistory(row)"
            >
              报工履历
            </el-button>
            <el-button
              link
              type="warning"
              size="small"
              @click="viewJobChain(row)"
            >
              全链追溯
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-box">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          layout="total, prev, pager, next"
          @current-change="fetchOrders"
        />
      </div>
    </el-card>

    <!-- 创建工单弹窗 -->
    <el-dialog
      v-model="createDialogVisible"
      title="创建新生产工单"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="form"
        :rules="formRules"
        label-width="110px"
      >
        <el-form-item
          label="工单编号"
          prop="order_no"
        >
          <el-input
            v-model="form.order_no"
            placeholder="如: WO-202608-003"
          />
        </el-form-item>
        <el-form-item
          label="生产产品"
          prop="material_id"
        >
          <el-select
            v-model="form.material_id"
            placeholder="选择生产产品"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="m in materials"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="起始标准工序"
          prop="operation_id"
        >
          <el-select
            v-model="form.operation_id"
            placeholder="选择初始工步 (规范字典)"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="op in operationOptions"
              :key="op.id"
              :label="`[${op.op_code}] ${op.op_name} (${op.work_center || '工段'})`"
              :value="op.id"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="计划产量"
              prop="plan_qty"
            >
              <el-input-number
                v-model="form.plan_qty"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="优先级">
              <el-select
                v-model="form.priority"
                style="width: 100%;"
              >
                <el-option
                  label="普通"
                  value="NORMAL"
                />
                <el-option
                  label="紧急"
                  value="HIGH"
                />
                <el-option
                  label="特急 (ETO保交付)"
                  value="URGENT"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="计划交期">
          <el-date-picker
            v-model="form.due_time"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width: 100%;"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="submitCreate"
        >
          确认创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 快速报工弹窗 -->
    <el-dialog
      v-model="reportDialogVisible"
      title="车间工位工序报工"
      width="520px"
      destroy-on-close
    >
      <el-form
        ref="reportFormRef"
        :model="reportForm"
        label-width="110px"
      >
        <el-form-item label="当前工单">
          <el-input
            :value="activeOrder?.order_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="报工工序"
          required
        >
          <el-select
            v-model="reportForm.operation_id"
            placeholder="选择标准工步"
            style="width: 100%;"
          >
            <el-option
              v-for="op in operationOptions"
              :key="op.id"
              :label="`[${op.op_code}] ${op.op_name}`"
              :value="op.id"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="合格数 (PCS)"
              required
            >
              <el-input-number
                v-model="reportForm.report_qty"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="报废数 (PCS)">
              <el-input-number
                v-model="reportForm.scrap_qty"
                :min="0"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="实做工时 (h)">
          <el-input-number
            v-model="reportForm.hours_spent"
            :min="0.5"
            :step="0.5"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="工艺备注">
          <el-input
            v-model="reportForm.notes"
            type="textarea"
            placeholder="填写公差检验与工艺记录"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reportDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="saving"
          @click="submitReport"
        >
          确认提交报工
        </el-button>
      </template>
    </el-dialog>

    <!-- 报工履历抽屉 -->
    <el-drawer
      v-model="historyDrawerVisible"
      title="工单工艺流转与报工履历 (双存审计)"
      size="600px"
    >
      <div v-if="activeOrder">
        <el-descriptions
          :column="2"
          border
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="工单编号">
            {{ activeOrder.order_no }}
          </el-descriptions-item>
          <el-descriptions-item label="当前工序">
            {{ activeOrder.current_step }}
          </el-descriptions-item>
          <el-descriptions-item label="负责人">
            {{ activeOrder.manager_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="状态">
            {{ getStatusName(activeOrder.status) }}
          </el-descriptions-item>
        </el-descriptions>

        <el-timeline style="padding-left: 10px;">
          <el-timeline-item
            v-for="rep in activeOrder.reports"
            :key="rep.id"
            :timestamp="rep.created_at"
            type="primary"
          >
            <h4>{{ rep.step_name }} (合格: {{ rep.report_qty }} 台 | 工时: {{ rep.hours_spent }}h)</h4>
            <p style="color: #606266; font-size: 13px;">
              报工人: <strong>{{ rep.worker_name }}</strong> (User ID: {{ rep.user_id || '-' }} / 钉钉: {{ rep.dingtalk_userid || '-' }})
            </p>
            <p
              v-if="rep.notes"
              style="color: #909399; font-size: 12px;"
            >
              备注: {{ rep.notes }}
            </p>
          </el-timeline-item>
          <el-timeline-item v-if="!activeOrder.reports || activeOrder.reports.length === 0">
            <span style="color: #909399;">暂无扫码报工流转记录</span>
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { List, Plus, Search, Refresh, User } from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()

const orders = ref<any[]>([])
const materials = ref<any[]>([])
const operationOptions = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const createDialogVisible = ref(false)
const reportDialogVisible = ref(false)
const historyDrawerVisible = ref(false)
const activeOrder = ref<any>(null)
const formRef = ref()

const pagination = ref({ page: 1, size: 20, total: 0 })
const searchForm = ref({ keyword: '', operation_id: null, status: '' })

const form = ref<any>({
  order_no: '',
  material_id: null,
  operation_id: null,
  plan_qty: 1,
  priority: 'NORMAL',
  due_time: ''
})

const reportForm = ref({
  operation_id: null as number | null,
  report_qty: 1,
  scrap_qty: 0,
  hours_spent: 1.5,
  notes: ''
})

const formRules = {
  order_no: [{ required: true, message: '请输入工单编号', trigger: 'blur' }],
  material_id: [{ required: true, message: '请选择生产产品', trigger: 'change' }]
}

const getStatusTag = (st: string) => {
  const map: Record<string, string> = {
    PENDING: 'info',
    IN_PROGRESS: 'primary',
    COMPLETED: 'success',
    CANCELLED: 'danger'
  }
  return map[st] || 'info'
}

const getStatusName = (st: string) => {
  const map: Record<string, string> = {
    PENDING: '排产规划中',
    IN_PROGRESS: '生产制造中',
    COMPLETED: '已完工验收',
    CANCELLED: '已撤销'
  }
  return map[st] || st
}

const fetchOperationOptions = async () => {
  try {
    const res: any = await api.get('/work-orders/operations/options')
    operationOptions.value = res || []
  } catch (e) {
    console.error('加载工序选项失败', e)
  }
}

const fetchOrders = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/work-orders', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        operation_id: searchForm.value.operation_id || undefined,
        status: searchForm.value.status || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    orders.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('获取工单列表失败')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.value = { keyword: '', operation_id: null, status: '' }
  pagination.value.page = 1
  fetchOrders()
}

const fetchMaterials = async () => {
  try {
    const res: any = await api.get('/materials')
    materials.value = res?.items || res || []
  } catch (e) {
    console.error('加载物料列表失败', e)
  }
}

const openCreateDialog = () => {
  form.value = {
    order_no: `WO-${new Date().getFullYear()}${String(new Date().getMonth() + 1).padStart(2, '0')}-00${Math.floor(Math.random()*90+10)}`,
    material_id: materials.value[0]?.id || null,
    operation_id: operationOptions.value[0]?.id || null,
    plan_qty: 1,
    priority: 'NORMAL',
    due_time: ''
  }
  createDialogVisible.value = true
}

const submitCreate = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        await api.post('/work-orders', form.value)
        ElMessage.success('工单创建成功')
        createDialogVisible.value = false
        fetchOrders()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '创建失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const openQuickReport = (row: any) => {
  activeOrder.value = row
  reportForm.value = {
    operation_id: row.operation_id || (operationOptions.value[0]?.id || null),
    report_qty: 1,
    scrap_qty: 0,
    hours_spent: 1.5,
    notes: ''
  }
  reportDialogVisible.value = true
}

const submitReport = async () => {
  if (!activeOrder.value) return
  saving.value = true
  try {
    await api.post(`/work-orders/${activeOrder.value.id}/report`, reportForm.value)
    ElMessage.success('报工成功，工序已自动流转！')
    reportDialogVisible.value = false
    fetchOrders()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报工失败')
  } finally {
    saving.value = false
  }
}

const viewHistory = (row: any) => {
  activeOrder.value = row
  historyDrawerVisible.value = true
}

const handleSendNotice = async (row: any) => {
  try {
    await api.post('/dingtalk/work-notice', {
      to_all_user: true,
      title: `工单派发: ${row.order_no}`,
      text: `产品: ${row.material?.name || '70MPa打压台'}, 当前工序: ${row.current_step}, 计划产量: ${row.plan_qty}台。`
    })
    ElMessage.success('钉钉工作通知派发成功！')
  } catch (e: any) {
    ElMessage.error('推送失败: ' + (e.response?.data?.detail || e.message))
  }
}

const viewJobChain = (row: any) => {
  let jobNo = ''
  const str = `${row.order_no || ''} ${row.material?.code || ''} ${row.material?.name || ''}`
  const match = str.match(/([TP]\d{5})/i)
  if (match) {
    jobNo = match[1].toUpperCase()
  } else {
    jobNo = 'T26012'
  }
  router.push({
    path: '/erp/job-chains',
    query: { job_no: jobNo }
  })
}

onMounted(() => {
  fetchOrders()
  fetchMaterials()
  fetchOperationOptions()
})
</script>

<style scoped>
.work-order-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.table-card {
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

.search-bar {
  margin-bottom: 12px;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>