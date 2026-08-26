<template>
  <div class="project-page">
    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><Tickets /></el-icon>
            <span>非标压力设备 项目制生产追踪 (ERP)</span>
          </div>
          <el-button type="primary" @click="openCreateDialog">
            <el-icon><Plus /></el-icon> 创建新项目订单
          </el-button>
        </div>
      </template>

      <el-table :data="projects" v-loading="loading" stripe border style="width: 100%;">
        <el-table-column prop="project_no" label="项目编号" width="160" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.project_no }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="项目名称 (定制试验设备)" min-width="200" />
        <el-table-column prop="customer" label="客户名称" min-width="180" />
        <el-table-column prop="delivery_date" label="交付日期" width="120" align="center" />
        <el-table-column prop="total_amount" label="合同金额 (¥)" width="150" align="right">
          <template #default="{ row }">
            <span style="font-weight: bold; color: #f56c6c;">¥ {{ Number(row.total_amount || 0).toLocaleString() }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="manager_name" label="负责人" width="120" align="center" />
        <el-table-column prop="status" label="项目状态" width="120" align="center">
          <template #default>
            <el-tag type="primary" effect="light">生产制造中</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 创建项目弹窗 -->
    <el-dialog v-model="dialogVisible" title="创建新设备生产项目" width="520px" destroy-on-close>
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="120px">
        <el-form-item label="项目编号" prop="project_no">
          <el-input v-model="formData.project_no" placeholder="如 PRJ-20260826-01" />
        </el-form-item>
        <el-form-item label="项目名称" prop="name">
          <el-input v-model="formData.name" placeholder="如 100MPa 阀门水压试验机" />
        </el-form-item>
        <el-form-item label="客户名称" prop="customer">
          <el-input v-model="formData.customer" placeholder="如 中石化某工程公司" />
        </el-form-item>
        <el-form-item label="合同总金额" prop="total_amount">
          <el-input-number v-model="formData.total_amount" :min="1000" :step="10000" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="项目负责人" prop="manager_name">
          <el-input v-model="formData.manager_name" placeholder="如 张工" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitCreate">确认创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const projects = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const formRef = ref()

const formData = ref({
  project_no: '',
  name: '',
  customer: '',
  total_amount: 150000,
  manager_name: '张工'
})

const formRules = {
  project_no: [{ required: true, message: '请输入项目编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }],
  customer: [{ required: true, message: '请输入客户名称', trigger: 'blur' }]
}

const fetchProjects = async () => {
  loading.value = true
  try {
    const res = await api.get('/projects/')
    projects.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const openCreateDialog = () => {
  formData.value = {
    project_no: 'PRJ-' + new Date().toISOString().slice(0, 10).replace(/-/g, '') + '-01',
    name: '',
    customer: '',
    total_amount: 150000,
    manager_name: '张工'
  }
  dialogVisible.value = true
}

const submitCreate = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        await api.post('/projects/', formData.value)
        ElMessage.success('项目创建成功')
        dialogVisible.value = false
        fetchProjects()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '创建失败')
      } finally {
        saving.value = false
      }
    }
  })
}

onMounted(fetchProjects)
</script>

<style scoped>
.project-page {
  display: flex;
  flex-direction: column;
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