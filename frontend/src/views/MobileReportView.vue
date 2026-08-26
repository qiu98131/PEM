<template>
  <div class="mobile-report-page">
    <el-card shadow="never" class="report-card">
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><Cellphone /></el-icon>
            <span>MES 车间工位移动扫码报工</span>
          </div>
          <el-tag type="success" effect="dark">操作工端</el-tag>
        </div>
      </template>

      <el-form :model="form" label-position="top" class="mobile-form">
        <el-form-item label="当前报工人员">
          <el-input :value="authStore.user?.name || 'CNC 组长 (李工)'" disabled>
            <template #prefix>
              <el-icon><User /></el-icon>
            </template>
          </el-input>
        </el-form-item>

        <el-form-item label="生产工单选择">
          <el-select v-model="form.work_order_id" placeholder="选择或扫码工单" style="width: 100%;">
            <el-option
              v-for="wo in orders"
              :key="wo.id"
              :label="`[${wo.order_no}] ${wo.material_name} (计划:${wo.plan_qty})`"
              :value="wo.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="作业工序">
          <el-radio-group v-model="form.process_name" size="large">
            <el-radio-button label="CNC粗车/精车" />
            <el-radio-button label="打压密封测试" />
            <el-radio-button label="电气PLC组装" />
            <el-radio-button label="总装出厂包装" />
          </el-radio-group>
        </el-form-item>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="合格完工数量 (PCS)">
              <el-input-number v-model="form.qualified_qty" :min="1" style="width: 100%;" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="不良报废数量 (PCS)">
              <el-input-number v-model="form.scrap_qty" :min="0" style="width: 100%;" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="实工工时 (小时)">
          <el-input-number v-model="form.work_hours" :min="0.5" :step="0.5" :precision="1" style="width: 100%;" />
        </el-form-item>

        <el-form-item label="加工工艺异常备注">
          <el-input v-model="form.remark" type="textarea" placeholder="填写刀具磨损、材质偏硬等异常记录" />
        </el-form-item>

        <el-button type="primary" size="large" class="submit-btn" :loading="submitting" @click="submitReport">
          <el-icon><Check /></el-icon> 确认提交工位报工
        </el-button>
      </el-form>
    </el-card>

    <!-- 历史报工记录 -->
    <el-card shadow="never" class="history-card">
      <template #header>
        <span style="font-weight: 600;">今日工位已报工台账</span>
      </template>

      <el-table :data="reports" stripe border style="width: 100%;">
        <el-table-column prop="work_order_no" label="工单号" min-width="140" />
        <el-table-column prop="process_name" label="工序" width="130" />
        <el-table-column prop="qualified_qty" label="合格数" width="90" align="center">
          <template #default="{ row }">
            <span style="color: #67c23a; font-weight: bold;">+{{ row.qualified_qty }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="work_hours" label="工时" width="80" align="center" />
        <el-table-column prop="operator_name" label="报工人" width="110" />
        <el-table-column prop="created_at" label="报工时间" min-width="160" />
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import api from '@/api'

const authStore = useAuthStore()

const orders = ref<any[]>([])
const reports = ref<any[]>([])
const submitting = ref(false)

const form = ref({
  work_order_id: null as number | null,
  process_name: 'CNC粗车/精车',
  qualified_qty: 1,
  scrap_qty: 0,
  work_hours: 1.5,
  remark: ''
})

const fetchOrders = async () => {
  try {
    const res = await api.get('/work-orders')
    orders.value = res || []
    if (orders.value.length > 0 && !form.value.work_order_id) {
      form.value.work_order_id = orders.value[0].id
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchReports = async () => {
  try {
    const res = await api.get('/work-reports')
    reports.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const submitReport = async () => {
  if (!form.value.work_order_id) {
    ElMessage.warning('请选择生产工单')
    return
  }

  submitting.value = true
  try {
    await api.post('/work-reports', {
      ...form.value,
      operator_id: authStore.user?.id || 1,
      operator_name: authStore.user?.name || '李工'
    })
    ElMessage.success('扫码报工提交成功！')
    form.value.qualified_qty = 1
    form.value.scrap_qty = 0
    form.value.remark = ''
    fetchReports()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '报工失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchOrders()
  fetchReports()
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
  max-width: 600px;
}

.submit-btn {
  width: 100%;
  height: 44px;
  font-size: 15px;
  font-weight: 600;
  margin-top: 10px;
}
</style>