<template>
  <div class="bom-page">
    <el-card shadow="never" class="bom-header-card">
      <div class="header-content">
        <div class="product-selector">
          <span class="label">当前设计母件 / 产品：</span>
          <el-select v-model="selectedMaterialId" placeholder="选择母件查看 BOM" style="width: 320px;" @change="handleMaterialChange">
            <el-option
              v-for="m in productOptions"
              :key="m.id"
              :label="`[${m.code}] ${m.name} (${m.pressure_rating || '标准'})`"
              :value="m.id"
            />
          </el-select>
        </div>

        <div class="header-actions">
          <el-tag type="success" size="large" effect="dark">BOM 版本: V1.0 (已锁定)</el-tag>
          <el-button type="primary" @click="openAddItemDialog">
            <el-icon><Plus /></el-icon> 添加子项零部件
          </el-button>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="bom-table-card">
      <template #header>
        <div class="table-header">
          <div class="title">
            <el-icon><Share /></el-icon>
            <span>多级 BOM 树形装配结构明细表</span>
          </div>
          <span style="font-size: 12px; color: #909399;">PostgreSQL 递归支撑 · 支持自制件/外购件/外协件层级展开</span>
        </div>
      </template>

      <el-table
        :data="bomTreeData"
        row-key="id"
        border
        default-expand-all
        :tree-props="{ children: 'children', hasChildren: 'hasChildren' }"
        v-loading="loading"
        style="width: 100%;"
      >
        <el-table-column prop="level" label="层级" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" :type="row.level === 0 ? 'danger' : 'primary'" effect="plain">
              L{{ row.level }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="code" label="物料编码" min-width="180">
          <template #default="{ row }">
            <span style="font-weight: 600;">{{ row.code }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="零部件名称" min-width="200" />
        <el-table-column prop="material_type" label="物料属性" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.material_type)" effect="light">
              {{ getTypeName(row.material_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="quantity" label="单台用量定额" width="130" align="center">
          <template #default="{ row }">
            <span style="font-weight: bold; color: #409eff;">{{ row.quantity }} {{ row.unit || 'PCS' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="position_no" label="装配位号" width="120" align="center">
          <template #default="{ row }">
            {{ row.position_no || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="pressure_rating" label="耐压指标" width="120" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.pressure_rating" type="danger" effect="plain" size="small">{{ row.pressure_rating }}</el-tag>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120" align="center" fixed="right">
          <template #default="{ row }">
            <el-button v-if="row.level > 0" link type="danger" size="small" @click="handleDelete(row)">移除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 添加子项弹窗 -->
    <el-dialog v-model="dialogVisible" title="添加 BOM 子项零部件" width="520px" destroy-on-close>
      <el-form ref="formRef" :model="itemForm" :rules="itemRules" label-width="110px">
        <el-form-item label="选择子物料" prop="child_material_id">
          <el-select v-model="itemForm.child_material_id" placeholder="选择零部件物料" filterable style="width: 100%;">
            <el-option
              v-for="m in allMaterials"
              :key="m.id"
              :label="`[${m.code}] ${m.name} (${m.material_type})`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="单台定额用量" prop="quantity">
          <el-input-number v-model="itemForm.quantity" :min="1" :step="1" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="装配位号" prop="position_no">
          <el-input v-model="itemForm.position_no" placeholder="如: V101 / P01 / PLC-01" />
        </el-form-item>
        <el-form-item label="备注说明" prop="remark">
          <el-input v-model="itemForm.remark" type="textarea" placeholder="填写工艺装配注意事项" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitAddItem">确定添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const allMaterials = ref<any[]>([])
const productOptions = ref<any[]>([])
const selectedMaterialId = ref<number | null>(null)
const bomTreeData = ref<any[]>([])
const formRef = ref()

const itemForm = ref({
  child_material_id: null,
  quantity: 1,
  position_no: '',
  remark: ''
})

const itemRules = {
  child_material_id: [{ required: true, message: '请选择子物料', trigger: 'change' }]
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

const fetchMaterials = async () => {
  try {
    const res = await api.get('/materials')
    allMaterials.value = res || []
    productOptions.value = (res || []).filter((m: any) => m.material_type === 'PRD' || m.material_type === 'MFG')
    if (productOptions.value.length > 0 && !selectedMaterialId.value) {
      selectedMaterialId.value = productOptions.value[0].id
      fetchBOMTree(selectedMaterialId.value)
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchBOMTree = async (materialId: number) => {
  loading.value = true
  try {
    const res = await api.get(`/bom/tree/${materialId}`)
    bomTreeData.value = res ? [res] : []
  } catch (e: any) {
    ElMessage.error('加载 BOM 结构失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

const handleMaterialChange = (val: number) => {
  fetchBOMTree(val)
}

const openAddItemDialog = () => {
  itemForm.value = {
    child_material_id: null,
    quantity: 1,
    position_no: '',
    remark: ''
  }
  dialogVisible.value = true
}

const submitAddItem = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid && selectedMaterialId.value) {
      saving.value = true
      try {
        await api.post(`/bom/${selectedMaterialId.value}/items`, itemForm.value)
        ElMessage.success('添加子项成功')
        dialogVisible.value = false
        fetchBOMTree(selectedMaterialId.value)
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '添加失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定从当前 BOM 中移除 "${row.name}" 吗？`, '提示', {
    type: 'warning'
  }).then(async () => {
    try {
      if (selectedMaterialId.value) {
        await api.delete(`/bom/items/${row.id}`)
        ElMessage.success('已移除')
        fetchBOMTree(selectedMaterialId.value)
      }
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
.bom-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.bom-header-card {
  border-radius: 8px;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.product-selector {
  display: flex;
  align-items: center;
  gap: 10px;
}

.label {
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.bom-table-card {
  border-radius: 8px;
}

.table-header {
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