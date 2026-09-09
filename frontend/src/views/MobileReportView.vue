<template>
  <div class="mobile-report-page">
    <el-card
      shadow="never"
      class="report-card"
    >
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><Cellphone /></el-icon>
            <span>MES 车间工位移动扫码报工 (DingTalk免登)</span>
          </div>
          <el-tag
            type="success"
            effect="dark"
          >
            {{ authStore.user?.name || '操作员' }} (工号: {{ authStore.user?.username || 'admin' }})
          </el-tag>
        </div>
      </template>

      <el-form
        :model="form"
        label-position="top"
        class="mobile-form"
      >
        <el-alert
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 16px;"
        >
          <template #title>
            <span>身份审计已绑定：<strong>{{ authStore.user?.name || '系统管理员' }}</strong>（钉钉UserID: <code>{{ authStore.user?.dingtalk_userid || 'ding_001' }}</code>）</span>
          </template>
        </el-alert>

        <el-form-item label="生产工单选择 (扫码/下拉)">
          <el-select
            v-model="form.work_order_id"
            placeholder="选择或扫码工单"
            filterable
            style="width: 100%;"
            @change="handleOrderChange"
          >
            <el-option
              v-for="wo in orders"
              :key="wo.id"
              :label="`[${wo.order_no}] ${wo.material?.name || '试验设备'} (当前: ${wo.current_step})`"
              :value="wo.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="作业标准工序 (工艺规范)">
          <el-select
            v-model="form.operation_id"
            placeholder="选择标准工艺工序"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="op in operations"
              :key="op.id"
              :label="`[${op.op_code}] ${op.op_name} (${op.work_center || '工段'}) - 标时: ${op.standard_hours}h`"
              :value="op.id"
            />
          </el-select>
        </el-form-item>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="合格完工数量 (PCS)">
              <el-input-number
                v-model="form.report_qty"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="不良报废数量 (PCS)">
              <el-input-number
                v-model="form.scrap_qty"
                :min="0"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="实做工时 (小时)">
          <el-input-number
            v-model="form.hours_spent"
            :min="0.5"
            :step="0.5"
            :precision="1"
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item label="加工工艺异常备注">
          <el-input
            v-model="form.notes"
            type="textarea"
            placeholder="填写公差、刀具、材质硬度等现场记录"
          />
        </el-form-item>

        <el-button
          type="primary"
          size="large"
          class="submit-btn"
          :loading="submitting"
          @click="submitReport"
        >
          <el-icon><Check /></el-icon> 确认提交工位报工
        </el-button>
      </el-form>
    </el-card>

    <!-- 历史报工记录 -->
    <el-card
      shadow="never"
      class="history-card"
    >
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">车间工序流转最新报工台账</span>
          <el-tag
            type="info"
            size="small"
          >
            双存审计追溯
          </el-tag>
        </div>
      </template>

      <el-table
        :data="recentReports"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="work_order_no"
          label="工单号"
          min-width="140"
        >
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.work_order_no }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="step_name"
          label="报工工序"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              effect="plain"
              type="primary"
            >
              {{ row.step_name }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="report_qty"
          label="合格数"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <span style="color: #67c23a; font-weight: bold;">+{{ row.report_qty }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="hours_spent"
          label="工时(h)"
          width="85"
          align="center"
        />
        <el-table-column
          prop="worker_name"
          label="报工人员"
          width="150"
        >
          <template #default="{ row }">
            <div>{{ row.worker_name }}</div>
            <span style="font-size: 11px; color: #909399;">钉钉: {{ row.dingtalk_userid || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="created_at"
          label="报工时间"
          min-width="160"
        />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Cellphone, Check } from '@element-plus/icons-vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const authStore = useAuthStore()

const orders = ref<any[]>([])
const operations = ref<any[]>([])
const recentReports = ref<any[]>([])
const submitting = ref(false)

const form = ref({
  work_order_id: null as number | null,
  operation_id: null as number | null,
  report_qty: 1,
  scrap_qty: 0,
  hours_spent: 1.5,
  notes: ''
})

const fetchOperations = async () => {
  try {
    const res: any = await api.get('/work-orders/operations/options')
    operations.value = res || []
    if (operations.value.length > 0 && !form.value.operation_id) {
      form.value.operation_id = operations.value[0].id
    }
  } catch (e) {
    console.error('加载工序选项失败', e)
  }
}

const fetchOrders = async () => {
  try {
    const res: any = await api.get('/work-orders', { params: { size: 50 } })
    orders.value = res?.items || res || []
    if (orders.value.length > 0 && !form.value.work_order_id) {
      form.value.work_order_id = orders.value[0].id
      if (orders.value[0].operation_id) {
        form.value.operation_id = orders.value[0].operation_id
      }
    }
    extractRecentReports()
  } catch (e) {
    console.error(e)
  }
}

const extractRecentReports = () => {
  const list: any[] = []
  orders.value.forEach((wo: any) => {
    if (wo.reports && wo.reports.length > 0) {
      wo.reports.forEach((rep: any) => {
        list.push({
          ...rep,
          work_order_no: wo.order_no
        })
      })
    }
  })
  // 按创建时间倒序
  list.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
  recentReports.value = list.slice(0, 10)
}

const handleOrderChange = (woId: number) => {
  const selectedWo = orders.value.find((item: any) => item.id === woId)
  if (selectedWo && selectedWo.operation_id) {
    form.value.operation_id = selectedWo.operation_id
  }
}

const submitReport = async () => {
  if (!form.value.work_order_id) {
    ElMessage.warning('请选择生产工单')
    return
  }

  submitting.value = true
  try {
    await api.post(`/work-orders/${form.value.work_order_id}/report`, {
      operation_id: form.value.operation_id,
      report_qty: form.value.report_qty,
      scrap_qty: form.value.scrap_qty,
      hours_spent: form.value.hours_spent,
      notes: form.value.notes
    })
    ElMessage.success('扫码报工提交成功，工序已自动流转！')
    form.value.report_qty = 1
    form.value.scrap_qty = 0
    form.value.notes = ''
    fetchOrders()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报工失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchOperations()
  fetchOrders()
})
</script>

<style scoped>
.mobile-report-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.report-card, .history-card {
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

.mobile-form {
  max-width: 650px;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  margin-top: 10px;
}
</style>