<template>
  <div class="work-order-page">
    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><List /></el-icon>
            <span>ERP 生产工单排产与执行台账</span>
          </div>
          <el-button type="primary" @click="openCreateDialog">
            <el-icon><Plus /></el-icon> 创建新工单
          </el-button>
        </div>
      </template>

      <el-table :data="orders" v-loading="loading" stripe border style="width: 100%;">
        <el-table-column prop="order_no" label="工单编号" min-width="160" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.order_no }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="material_name" label="目标产品" min-width="180">
          <template #default="{ row }">
            <div>{{ row.material_name || '70MPa 试验台' }}</div>
            <span style="font-size: 11px; color: #909399;">{{ row.material_code }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="plan_qty" label="计划产量" width="100" align="center">
          <template #default="{ row }">
            <span style="font-weight: bold;">{{ row.plan_qty }} 台</span>
          </template>
        </el-table-column>
        <el-table-column prop="completed_qty" label="已完工" width="90" align="center">
          <template #default="{ row }">
            <span style="color: #67c23a; font-weight: bold;">{{ row.completed_qty || 0 }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="current_process" label="当前工序" width="130" align="center">
          <template #default="{ row }">
            <el-tag type="info" effect="plain">{{ row.current_process || '总装配' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="工单状态" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)">{{ getStatusName(row.status) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="plan_end_date" label="交期" width="120" align="center" />
        <el-table-column label="工单操作" width="180" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleSendNotice(row)">钉钉派发</el-button>
            <el-button link type="success" size="small" @click="openReportDialog(row)">车间报工</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建工单弹窗 -->
    <el-dialog v-model="createDialogVisible" title="创建新生产工单" width="520px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="100px">
        <el-form-item label="工单编号" prop="order_no">
          <el-input v-model="form.order_no" placeholder="如: WO-202608-003" />
        </el-form-item>
        <el-form-item label="生产产品" prop="material_id">
          <el-select v-model="form.material_id" placeholder="选择产品" style="width: 100%;">
            <el-option
              v-for="m in materials"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="计划数量" prop="plan_qty">
          <el-input-number v-model="form.plan_qty" :min="1" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="计划交期" prop="plan_end_date">
          <el-date-picker v-model="form.plan_end_date" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const orders = ref<any[]>([])
const materials = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const createDialogVisible = ref(false)
const formRef = ref()

const form = ref({
  order_no: `WO-${new Date().getFullYear()}${String(new Date().getMonth() + 1).padStart(2, '0')}-00${Math.floor(Math.random()*90+10)}`,
  material_id: null,
  plan_qty: 1,
  plan_end_date: ''
})

const formRules = {
  order_no: [{ required: true, message: '请输入工单编号', trigger: 'blur' }],
  material_id: [{ required: true, message: '请选择生产产品', trigger: 'change' }]
}

const getStatusTag = (st: string) => {
  const map: Record<string, string> = {
    PLANNED: 'info',
    IN_PROGRESS: 'primary',
    COMPLETED: 'success'
  }
  return map[st] || 'info'
}

const getStatusName = (st: string) => {
  const map: Record<string, string> = {
    PLANNED: '已排产',
    IN_PROGRESS: '生产中',
    COMPLETED: '已完工'
  }
  return map[st] || st
}

const fetchOrders = async () => {
  loading.value = true
  try {
    const res = await api.get('/work-orders')
    orders.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const fetchMaterials = async () => {
  try {
    const res = await api.get('/materials')
    materials.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const openCreateDialog = () => {
  form.value = {
    order_no: `WO-${new Date().getFullYear()}${String(new Date().getMonth() + 1).padStart(2, '0')}-00${Math.floor(Math.random()*90+10)}`,
    material_id: materials.value[0]?.id || null,
    plan_qty: 1,
    plan_end_date: ''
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

const handleSendNotice = async (row: any) => {
  try {
    await api.post('/dingtalk/work-notice', {
      to_all_user: true,
      title: `工单派发: ${row.order_no}`,
      text: `产品: ${row.material_name || '70MPa打压台'}, 计划数量: ${row.plan_qty}台, 请班组就绪。`
    })
    ElMessage.success('钉钉工作通知派发成功！')
  } catch (e: any) {
    ElMessage.error('推送失败: ' + (e.response?.data?.detail || e.message))
  }
}

const openReportDialog = (row: any) => {
  ElMessage.info(`请在左侧菜单进入「工位移动扫码报工」进行报工: ${row.order_no}`)
}

onMounted(() => {
  fetchOrders()
  fetchMaterials()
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
</style>