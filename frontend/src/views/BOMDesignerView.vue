<template>
  <div class="bom-page">
    <el-card shadow="never" class="bom-header-card">
      <div class="header-content">
        <div class="product-selector-group">
          <div class="selector-item">
            <span class="label">母件/产品：</span>
            <el-select
              v-model="selectedMaterialId"
              placeholder="选择母件产品"
              style="width: 260px;"
              @change="handleMaterialChange"
            >
              <el-option
                v-for="m in productOptions"
                :key="m.id"
                :label="`[${m.code}] ${m.name}`"
                :value="m.id"
              />
            </el-select>
          </div>

          <div v-if="bomVersions.length > 0" class="selector-item">
            <span class="label">BOM 谱系版本：</span>
            <el-select
              v-model="selectedBomId"
              placeholder="选择BOM版本"
              style="width: 220px;"
              @change="handleBomVersionChange"
            >
              <el-option
                v-for="b in bomVersions"
                :key="b.id"
                :label="`${b.version} (${b.status === 'RELEASED' ? (b.is_current_effective ? '已发布·当前生效' : '已发布') : '草稿中'})`"
                :value="b.id"
              />
            </el-select>
          </div>
        </div>

        <div class="header-actions">
          <template v-if="currentBom">
            <el-tag
              :type="currentBom.status === 'RELEASED' ? (currentBom.is_current_effective ? 'success' : 'info') : 'warning'"
              size="large"
              effect="dark"
            >
              BOM {{ currentBom.version }} [{{ currentBom.status === 'RELEASED' ? (currentBom.is_current_effective ? '已发布 · 当前生效' : '已发布历史') : '设计草稿 (DRAFT)' }}]
            </el-tag>

            <el-button
              v-if="currentBom.status === 'DRAFT'"
              type="success"
              @click="handleReleaseBOM"
            >
              <el-icon><CircleCheck /></el-icon> 发布生效
            </el-button>

            <el-button
              type="warning"
              @click="openReviseDialog"
            >
              <el-icon><DocumentCopy /></el-icon> 升版 (Revise)
            </el-button>

            <el-button
              type="info"
              @click="openDiffDialog"
            >
              <el-icon><DataAnalysis /></el-icon> 版本比对 (BOM Diff)
            </el-button>

            <el-button
              type="primary"
              :disabled="currentBom.status === 'RELEASED'"
              @click="openAddItemDialog"
            >
              <el-icon><Plus /></el-icon> 添加子项
            </el-button>
          </template>
        </div>
      </div>
    </el-card>

    <el-card shadow="never" class="bom-table-card">
      <template #header>
        <div class="table-header">
          <div class="title">
            <el-icon><Share /></el-icon>
            <span>多级 BOM 树形装配结构明细表</span>
            <el-tag v-if="currentBom?.bom_family_id" size="small" type="primary" effect="plain" style="margin-left: 10px;">
              家族谱系: {{ currentBom.bom_family_id }}
            </el-tag>
          </div>
          <div class="sub-info">
            <span v-if="currentBom?.status === 'RELEASED'" style="color: #67c23a; font-size: 13px; font-weight: 500;">
              🔒 已发布生效版本已锁定防篡改。如需调整物料构成，请点击上方【升版 (Revise)】。
            </span>
            <span v-else style="color: #e6a23c; font-size: 13px;">
              ✏️ 当前为设计草稿版本，可自由增删零部件。
            </span>
          </div>
        </div>
      </template>

      <el-table
        :data="bomTreeData"
        row-key="key"
        border
        default-expand-all
        :tree-props="{ children: 'children', hasChildren: 'hasChildren' }"
        v-loading="loading"
        style="width: 100%;"
      >
        <el-table-column prop="position_no" label="位号 / 行项目" width="120" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="plain" type="info">{{ row.position_no || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="code" label="物料编码" min-width="180">
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.code }}</span>
            <el-tag v-if="row.is_cycle" type="danger" size="small" effect="dark" style="margin-left: 6px;">
              环路截断
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="name" label="零部件名称" min-width="200" show-overflow-tooltip />
        <el-table-column prop="revision" label="工程版本" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" effect="dark" type="primary">Rev {{ row.revision || 'A' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="物料类别" width="110" align="center">
          <template #default="{ row }">
            <el-tag :type="getCategoryTag(row.category)" effect="light" size="small">
              {{ getCategoryName(row.category) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="spec" label="规格型号" min-width="150" show-overflow-tooltip />
        <el-table-column prop="quantity" label="单机用量定额" width="130" align="center">
          <template #default="{ row }">
            <span style="font-weight: bold; color: #303133;">{{ row.quantity }} {{ row.unit || '件' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="pressure_rating" label="耐压等级" width="110" align="center">
          <template #default="{ row }">
            <el-tag v-if="row.pressure_rating" type="danger" effect="plain" size="small">{{ row.pressure_rating }}</el-tag>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column prop="process_notes" label="工艺装配说明" min-width="180" show-overflow-tooltip />
        <el-table-column label="操作" width="100" align="center" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.position_no !== '0' && currentBom?.status === 'DRAFT'"
              link
              type="danger"
              size="small"
              @click="handleRemoveChildItem(row)"
            >
              移除
            </el-button>
            <span v-else-if="currentBom?.status === 'RELEASED'" style="color: #909399; font-size: 12px;">已锁定</span>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 添加 BOM 子项零部件弹窗 -->
    <el-dialog v-model="addItemDialogVisible" title="添加 BOM 子项零部件" width="540px" destroy-on-close>
      <el-form ref="itemFormRef" :model="itemForm" :rules="itemRules" label-width="110px">
        <el-form-item label="选择零部件" prop="child_material_id">
          <el-select v-model="itemForm.child_material_id" placeholder="选择零部件物料" filterable style="width: 100%;">
            <el-option
              v-for="m in allMaterials"
              :key="m.id"
              :label="`[${m.code}] ${m.name} (Rev ${m.revision || 'A'})${m.id === currentBom?.material_id ? ' [母件自身-禁止自选]' : ''}`"
              :value="m.id"
              :disabled="m.id === currentBom?.material_id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="单台定额用量" prop="quantity">
          <el-input-number v-model="itemForm.quantity" :min="1" :step="1" style="width: 100%;" />
        </el-form-item>
        <el-form-item label="单位" prop="unit">
          <el-input v-model="itemForm.unit" placeholder="件 / 套 / 支 / 台" />
        </el-form-item>
        <el-form-item label="装配位号/序号" prop="position_no">
          <el-input v-model="itemForm.position_no" placeholder="如: 0010 / 0020 / V-01 / P-01" />
        </el-form-item>
        <el-form-item label="工艺装配要求" prop="process_notes">
          <el-input v-model="itemForm.process_notes" type="textarea" placeholder="填写装配注意事项、密封工艺要求等" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addItemDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="savingItem" @click="submitAddItem">确定添加</el-button>
      </template>
    </el-dialog>

    <!-- BOM 升版 (Revise) 弹窗 -->
    <el-dialog v-model="reviseDialogVisible" :title="`BOM 升版派生 (Revise) — [${currentBom?.bom_code}]`" width="560px" destroy-on-close>
      <el-alert
        title="BOM 升版将继承当前家族谱系键，完整克隆当前所有子项明细并生成新版本（初始处于草稿状态）。新版本发布后将自动切换为唯一当前生效生产BOM。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form ref="reviseFormRef" :model="reviseForm" :rules="reviseRules" label-width="110px">
        <el-form-item label="新 BOM 版本号" prop="new_version">
          <el-input v-model="reviseForm.new_version" placeholder="如: V2.0, V1.1" />
        </el-form-item>
        <el-form-item label="关联ECO变更单" prop="change_order_no">
          <el-input v-model="reviseForm.change_order_no" placeholder="如: ECO-2026-008" />
        </el-form-item>
        <el-form-item label="版本变更说明" prop="notes">
          <el-input v-model="reviseForm.notes" type="textarea" placeholder="详细说明本次 BOM 变更的原因与零部件调整要点" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviseDialogVisible = false">取消</el-button>
        <el-button type="warning" :loading="revising" @click="submitReviseBOM">确认升版派生</el-button>
      </template>
    </el-dialog>

    <!-- BOM 版本差异比对 (BOM Diff) 弹窗 -->
    <el-dialog v-model="diffDialogVisible" title="BOM 版本差异对比看板 (BOM Diff)" width="820px" destroy-on-close>
      <div class="diff-header-bar">
        <div class="diff-select-group">
          <span>基准版本：</span>
          <el-select v-model="diffBaseBomId" style="width: 180px;" @change="fetchBOMDiff">
            <el-option v-for="b in bomVersions" :key="b.id" :label="`${b.version} (${b.bom_code})`" :value="b.id" />
          </el-select>
        </div>
        <span class="diff-vs-tag">VS</span>
        <div class="diff-select-group">
          <span>对比版本：</span>
          <el-select v-model="diffTargetBomId" style="width: 180px;" @change="fetchBOMDiff">
            <el-option v-for="b in bomVersions" :key="b.id" :label="`${b.version} (${b.bom_code})`" :value="b.id" />
          </el-select>
        </div>
        <el-button type="primary" size="small" @click="fetchBOMDiff">刷新对比</el-button>
      </div>

      <el-table :data="diffResultItems" v-loading="diffLoading" border stripe style="width: 100%; margin-top: 14px;">
        <el-table-column prop="diff_type" label="变更类型" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getDiffTagType(row.diff_type)" effect="dark">
              {{ getDiffTypeName(row.diff_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="child_code" label="物料编码" min-width="140">
          <template #default="{ row }">
            <span style="font-weight: 600;">{{ row.child_code }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="child_name" label="零部件名称" min-width="160" show-overflow-tooltip />
        <el-table-column label="基准版用量" width="110" align="center">
          <template #default="{ row }">
            <span v-if="row.old_quantity !== null">{{ row.old_quantity }} {{ row.unit }}</span>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="对比版用量" width="110" align="center">
          <template #default="{ row }">
            <span v-if="row.new_quantity !== null" :style="{ color: row.diff_type === 'MODIFIED' ? '#e6a23c' : (row.diff_type === 'ADDED' ? '#67c23a' : 'inherit'), fontWeight: 'bold' }">
              {{ row.new_quantity }} {{ row.unit }}
            </span>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
        <el-table-column label="装配位号变化" min-width="130" align="center">
          <template #default="{ row }">
            <span v-if="row.old_position || row.new_position">
              {{ row.old_position || '-' }} ➔ {{ row.new_position || '-' }}
            </span>
            <span v-else style="color: #c0c4cc;">-</span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Share,
  Plus,
  CircleCheck,
  DocumentCopy,
  DataAnalysis
} from '@element-plus/icons-vue'
import api from '@/api'

const loading = ref(false)
const allMaterials = ref<any[]>([])
const productOptions = ref<any[]>([])
const selectedMaterialId = ref<number | null>(null)
const selectedBomId = ref<number | null>(null)
const bomVersions = ref<any[]>([])
const currentBom = ref<any>(null)
const bomTreeData = ref<any[]>([])

// 添加子项
const addItemDialogVisible = ref(false)
const savingItem = ref(false)
const itemFormRef = ref()
const itemForm = ref({
  child_material_id: null,
  quantity: 1,
  unit: '件',
  position_no: '',
  process_notes: ''
})

const itemRules = {
  child_material_id: [{ required: true, message: '请选择子零部件', trigger: 'change' }]
}

// 升版 (Revise)
const reviseDialogVisible = ref(false)
const revising = ref(false)
const reviseFormRef = ref()
const reviseForm = ref({
  new_version: 'V2.0',
  change_order_no: '',
  notes: ''
})

const reviseRules = {
  new_version: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// BOM Diff
const diffDialogVisible = ref(false)
const diffLoading = ref(false)
const diffBaseBomId = ref<number | null>(null)
const diffTargetBomId = ref<number | null>(null)
const diffResultItems = ref<any[]>([])

const getCategoryTag = (cat: string) => {
  const map: Record<string, string> = {
    PRODUCT: 'danger',
    SELF_MADE: 'primary',
    PURCHASED: 'warning',
    OUTSOURCED: 'info'
  }
  return map[cat] || 'info'
}

const getCategoryName = (cat: string) => {
  const map: Record<string, string> = {
    PRODUCT: '成品整机',
    SELF_MADE: '自制件',
    PURCHASED: '外购件',
    OUTSOURCED: '外协件'
  }
  return map[cat] || cat
}

const getDiffTagType = (type: string) => {
  const map: Record<string, string> = {
    ADDED: 'success',
    REMOVED: 'danger',
    MODIFIED: 'warning',
    UNCHANGED: 'info'
  }
  return map[type] || 'info'
}

const getDiffTypeName = (type: string) => {
  const map: Record<string, string> = {
    ADDED: '新增物料',
    REMOVED: '删减物料',
    MODIFIED: '用量/位号变更',
    UNCHANGED: '无变化'
  }
  return map[type] || type
}

const fetchMaterials = async () => {
  try {
    const res: any = await api.get('/materials', { params: { size: 100 } })
    const items = res?.items || []
    allMaterials.value = items
    productOptions.value = items.filter((m: any) => m.category === 'PRODUCT' || m.category === 'SELF_MADE')

    if (productOptions.value.length > 0 && !selectedMaterialId.value) {
      selectedMaterialId.value = productOptions.value[0].id
      await fetchBOMList(selectedMaterialId.value!)
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchBOMList = async (materialId: number) => {
  try {
    const res: any = await api.get('/boms', { params: { material_id: materialId } })
    const list = res?.items || []
    bomVersions.value = list

    if (list.length > 0) {
      // 优先选中当前生效的发布版本，否则选第一个
      const effBom = list.find((b: any) => b.is_current_effective) || list[0]
      selectedBomId.value = effBom.id
      currentBom.value = effBom
      await fetchBOMTree(effBom.id)
    } else {
      selectedBomId.value = null
      currentBom.value = null
      bomTreeData.value = []
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchBOMTree = async (bomId: number) => {
  loading.value = true
  try {
    const res: any = await api.get(`/boms/${bomId}/tree`)
    bomTreeData.value = res?.tree ? [res.tree] : []
    const detail: any = await api.get(`/boms/${bomId}`)
    currentBom.value = detail
  } catch (e: any) {
    ElMessage.error('加载 BOM 结构失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

const handleMaterialChange = async (val: number) => {
  await fetchBOMList(val)
}

const handleBomVersionChange = async (bomId: number) => {
  await fetchBOMTree(bomId)
}

// 添加子项
const openAddItemDialog = () => {
  itemForm.value = {
    child_material_id: null,
    quantity: 1,
    unit: '件',
    position_no: `00${(bomTreeData.value[0]?.children?.length || 0) * 10 + 10}`,
    process_notes: ''
  }
  addItemDialogVisible.value = true
}

const submitAddItem = async () => {
  if (!itemFormRef.value) return
  await itemFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentBom.value) {
      savingItem.value = true
      try {
        // 更新草稿 BOM 的 items 列表
        const existingItems = (currentBom.value.items || []).map((it: any) => ({
          child_material_id: it.child_material_id,
          child_revision_id: it.child_revision_id,
          quantity: it.quantity,
          unit: it.unit,
          position_no: it.position_no,
          process_notes: it.process_notes
        }))

        existingItems.push({
          child_material_id: itemForm.value.child_material_id,
          quantity: itemForm.value.quantity,
          unit: itemForm.value.unit,
          position_no: itemForm.value.position_no,
          process_notes: itemForm.value.process_notes
        })

        await api.put(`/boms/${currentBom.value.id}`, { items: existingItems })
        ElMessage.success('子项零部件添加成功')
        addItemDialogVisible.value = false
        await fetchBOMTree(currentBom.value.id)
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '添加失败')
      } finally {
        savingItem.value = false
      }
    }
  })
}

// 移除子项
const handleRemoveChildItem = (row: any) => {
  ElMessageBox.confirm(`确定从当前草稿 BOM 中移除 "${row.name} (${row.code})" 吗？`, '移除确认', {
    type: 'warning'
  }).then(async () => {
    try {
      const remainingItems = (currentBom.value.items || [])
        .filter((it: any) => it.child_material_id !== row.material_id)
        .map((it: any) => ({
          child_material_id: it.child_material_id,
          child_revision_id: it.child_revision_id,
          quantity: it.quantity,
          unit: it.unit,
          position_no: it.position_no,
          process_notes: it.process_notes
        }))

      await api.put(`/boms/${currentBom.value.id}`, { items: remainingItems })
      ElMessage.success('已移除')
      await fetchBOMTree(currentBom.value.id)
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '移除失败')
    }
  })
}

// 发布 BOM
const handleReleaseBOM = () => {
  ElMessageBox.confirm(
    `确认发布 BOM [${currentBom.value.bom_code} (${currentBom.value.version})] 吗？\n发布后该版本将锁定为当前生效生产 BOM，禁止直接修改！`,
    'BOM 发布生效确认',
    {
      confirmButtonText: '确定发布生效',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.post(`/boms/${currentBom.value.id}/release`, {})
      ElMessage.success(`BOM 版本 [${currentBom.value.version}] 已成功发布生效！`)
      await fetchBOMList(selectedMaterialId.value!)
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    }
  })
}

// 升版 (Revise)
const openReviseDialog = () => {
  const currV = currentBom.value?.version || 'V1.0'
  let nextV = 'V2.0'
  if (currV.startsWith('V') && !isNaN(parseFloat(currV.substring(1)))) {
    const num = parseFloat(currV.substring(1))
    nextV = `V${(num + 1.0).toFixed(1)}`
  }
  reviseForm.value = {
    new_version: nextV,
    change_order_no: `ECO-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
    notes: `基于版本 ${currV} 升版派生`
  }
  reviseDialogVisible.value = true
}

const submitReviseBOM = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentBom.value) {
      revising.value = true
      try {
        const res: any = await api.post(`/boms/${currentBom.value.id}/revise`, reviseForm.value)
        ElMessage.success(`成功升版派生新版本 [${reviseForm.value.new_version}]！`)
        reviseDialogVisible.value = false
        await fetchBOMList(selectedMaterialId.value!)
        if (res?.id) {
          selectedBomId.value = res.id
          await fetchBOMTree(res.id)
        }
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '升版失败')
      } finally {
        revising.value = false
      }
    }
  })
}

// 打开 BOM Diff
const openDiffDialog = () => {
  if (bomVersions.value.length < 2) {
    ElMessage.info('当前母件仅有单个 BOM 版本，建议先进行【升版 (Revise)】派生新版本后再比对差异！')
  }
  diffBaseBomId.value = bomVersions.value[0]?.id || currentBom.value?.id
  diffTargetBomId.value = bomVersions.value.length > 1 ? bomVersions.value[1].id : currentBom.value?.id
  diffDialogVisible.value = true
  fetchBOMDiff()
}

const fetchBOMDiff = async () => {
  if (!diffBaseBomId.value || !diffTargetBomId.value) return
  diffLoading.value = true
  try {
    const res: any = await api.get('/boms/compare/diff', {
      params: {
        base_bom_id: diffBaseBomId.value,
        target_bom_id: diffTargetBomId.value
      }
    })
    diffResultItems.value = res?.diff_items || []
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'BOM比对失败')
  } finally {
    diffLoading.value = false
  }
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

.product-selector-group {
  display: flex;
  align-items: center;
  gap: 20px;
}

.selector-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.label {
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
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

.diff-header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f5f7fa;
  padding: 12px 16px;
  border-radius: 6px;
}

.diff-select-group {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.diff-vs-tag {
  font-weight: bold;
  color: #409eff;
  font-size: 16px;
}
</style>