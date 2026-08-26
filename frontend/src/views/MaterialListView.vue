<template>
  <div class="material-page">
    <el-card shadow="never" class="search-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="物料编码/名称">
          <el-input v-model="searchForm.keyword" placeholder="搜索编码或物料名称" clearable @keyup.enter="handleSearch" />
        </el-form-item>
        <el-form-item label="物料属性">
          <el-select v-model="searchForm.type" placeholder="全部类型" clearable style="width: 150px;">
            <el-option label="自制件 (MFG)" value="MFG" />
            <el-option label="外购件 (BUY)" value="BUY" />
            <el-option label="外协件 (OUT)" value="OUT" />
            <el-option label="成品整机 (PRD)" value="PRD" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button type="success" @click="openAddDialog">
            <el-icon><Plus /></el-icon> 新增主物料
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="table-card">
      <el-table :data="filteredMaterials" v-loading="loading" stripe border style="width: 100%;">
        <el-table-column prop="code" label="物料编码" min-width="160" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.code }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="物料名称" min-width="180" />
        <el-table-column prop="material_type" label="属性分类" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.material_type)" effect="light">
              {{ getTypeName(row.material_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="drawing_no" label="设计图号" width="140">
          <template #default="{ row }">
            {{ row.drawing_no || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="pressure_rating" label="耐压等级" width="120" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.pressure_rating" type="danger" effect="plain">
              {{ row.pressure_rating }}
            </el-tag>
            <span v-else style="color: #909399;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="unit" label="计量单位" width="100" align="center" />
        <el-table-column prop="standard_cost" label="标准成本 (¥)" width="130" align="right">
          <template #default="{ row }">
            ¥{{ Number(row.standard_cost || 0).toFixed(2) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openEditDialog(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 新增/编辑物料弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑物料' : '新增主物料 (PLM字典)'"
      width="580px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="100px">
        <el-form-item label="物料编码" prop="code">
          <el-input v-model="formData.code" placeholder="如: MFG-VB-002 或 BUY-VALVE-01" :disabled="isEdit" />
        </el-form-item>
        <el-form-item label="物料名称" prop="name">
          <el-input v-model="formData.name" placeholder="如: 超高压针阀阀芯" />
        </el-form-item>
        <el-form-item label="物料属性" prop="material_type">
          <el-select v-model="formData.material_type" placeholder="请选择" style="width: 100%;">
            <el-option label="自制件 (MFG)" value="MFG" />
            <el-option label="外购件 (BUY)" value="BUY" />
            <el-option label="外协件 (OUT)" value="OUT" />
            <el-option label="成品整机 (PRD)" value="PRD" />
          </el-select>
        </el-form-item>
        <el-form-item label="图纸编号" prop="drawing_no">
          <el-input v-model="formData.drawing_no" placeholder="如: DWG-2026-70M-002" />
        </el-form-item>
        <el-form-item label="耐压等级" prop="pressure_rating">
          <el-input v-model="formData.pressure_rating" placeholder="如: 70MPa / 100MPa" />
        </el-form-item>
        <el-form-item label="计量单位" prop="unit">
          <el-input v-model="formData.unit" placeholder="PCS / 台 / 套 / 根" />
        </el-form-item>
        <el-form-item label="标准成本" prop="standard_cost">
          <el-input-number v-model="formData.standard_cost" :precision="2" :step="10" :min="0" style="width: 100%;" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const materials = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref()

const searchForm = ref({
  keyword: '',
  type: ''
})

const formData = ref<any>({
  id: null,
  code: '',
  name: '',
  material_type: 'MFG',
  drawing_no: '',
  pressure_rating: '',
  unit: 'PCS',
  standard_cost: 0
})

const formRules = {
  code: [{ required: true, message: '请输入物料编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入物料名称', trigger: 'blur' }],
  material_type: [{ required: true, message: '请选择物料属性', trigger: 'change' }]
}

const fetchMaterials = async () => {
  loading.value = true
  try {
    const res = await api.get('/materials')
    materials.value = res || []
  } catch (e: any) {
    ElMessage.error('加载物料数据失败')
  } finally {
    loading.value = false
  }
}

const filteredMaterials = computed(() => {
  return materials.value.filter(item => {
    const matchKw = !searchForm.value.keyword ||
      item.code.toLowerCase().includes(searchForm.value.keyword.toLowerCase()) ||
      item.name.toLowerCase().includes(searchForm.value.keyword.toLowerCase())
    const matchType = !searchForm.value.type || item.material_type === searchForm.value.type
    return matchKw && matchType
  })
})

const handleSearch = () => {}
const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.type = ''
}

const getTypeTag = (type: string) => {
  const map: Record<string, string> = {
    MFG: 'primary',
    BUY: 'warning',
    OUT: 'info',
    PRD: 'success'
  }
  return map[type] || 'info'
}

const getTypeName = (type: string) => {
  const map: Record<string, string> = {
    MFG: '自制件',
    BUY: '外购件',
    OUT: '外协件',
    PRD: '成品'
  }
  return map[type] || type
}

const openAddDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    code: '',
    name: '',
    material_type: 'MFG',
    drawing_no: '',
    pressure_rating: '70MPa',
    unit: 'PCS',
    standard_cost: 0
  }
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  formData.value = { ...row }
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        if (isEdit.value) {
          await api.put(`/materials/${formData.value.id}`, formData.value)
          ElMessage.success('物料更新成功')
        } else {
          await api.post('/materials', formData.value)
          ElMessage.success('新增物料成功')
        }
        dialogVisible.value = false
        fetchMaterials()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要删除物料 "${row.name} (${row.code})" 吗？`, '提示', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/materials/${row.id}`)
      ElMessage.success('删除成功')
      fetchMaterials()
    } catch (e: any) {
      ElMessage.error('删除失败: ' + (e.response?.data?.detail || e.message))
    }
  })
}

onMounted(() => {
  fetchMaterials()
})
</script>

<style scoped>
.material-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.search-card {
  border-radius: 8px;
}

.search-form {
  margin-bottom: -18px;
}

.table-card {
  border-radius: 8px;
}
</style>