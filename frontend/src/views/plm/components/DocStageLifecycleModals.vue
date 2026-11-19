<template>
  <div>
    <!-- 阶段二期深化: 临时图纸再次来单【唤醒再启用】弹窗 -->
    <el-dialog
      v-model="reactivateDialogVisible"
      :title="`非标图纸再次来单【唤醒再启用】 — [${currentReactivateDoc?.doc_code}]`"
      width="520px"
      destroy-on-close
    >
      <el-alert
        title="唤醒说明：该非标图纸将从【封存休眠】恢复为【执行生效中】，重新开放用于车间生产与投料流转。"
        type="success"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="110px">
        <el-form-item label="新非标作业号">
          <el-input
            v-model="reactivateForm.project_no"
            placeholder="如: T26012(整机) 或 P26012(配件)"
            clearable
            @input="reactivateForm.project_no = (reactivateForm.project_no || '').toUpperCase()"
          >
            <template #append>
              <el-dropdown @command="handleQuickGenReactivateProjectNo">
                <el-button type="primary">
                  生成 <el-icon><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="MACHINE">
                      特殊整机 (T26...)
                    </el-dropdown-item>
                    <el-dropdown-item command="PART">
                      特殊配件 (P26...)
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </template>
          </el-input>
          <div style="font-size: 11px; color: #909399; margin-top: 2px;">
            规则：(T|P) + 年份 + 三位流水（如 T26012、P26012）
          </div>
        </el-form-item>
        <el-form-item label="订货客户名称">
          <el-input
            v-model="reactivateForm.customer_name"
            placeholder="如: 中石化管道分公司"
          />
        </el-form-item>
        <el-form-item label="再启用说明">
          <el-input
            v-model="reactivateForm.notes"
            type="textarea"
            :rows="2"
            placeholder="填写本次同类非标来单复用说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reactivateDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitReactivate"
        >
          确认唤醒再启用
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 以图改图派生新临时图弹窗 -->
    <el-dialog
      v-model="cloneDialogVisible"
      :title="`以图改图【派生新非标临时图】 — 基准: [${currentCloneDoc?.doc_code}]`"
      width="580px"
      destroy-on-close
    >
      <el-alert
        title="以图改图机制：基于既有非标图直接派生新非标作业专用的独立主档与首版草稿 (Rev A)，继承原 CAD 与 3D 几何特征以加速改型设计。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="115px">
        <el-form-item
          label="新图文档编码"
          required
        >
          <el-input
            v-model="cloneForm.new_doc_code"
            placeholder="如: JT75.1-NB02"
          />
        </el-form-item>
        <el-form-item label="新图纸名称">
          <el-input
            v-model="cloneForm.new_doc_name"
            placeholder="如: 机身75非标耐蚀接头"
          />
        </el-form-item>
        <el-form-item
          label="目标非标作业号"
          required
        >
          <el-input
            v-model="cloneForm.target_project_no"
            placeholder="如: T26012(整机) 或 P26012(配件)"
            clearable
            @input="cloneForm.target_project_no = (cloneForm.target_project_no || '').toUpperCase()"
          >
            <template #append>
              <el-dropdown @command="handleQuickGenCloneProjectNo">
                <el-button type="primary">
                  生成 <el-icon><ArrowDown /></el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="MACHINE">
                      特殊整机 (T26...)
                    </el-dropdown-item>
                    <el-dropdown-item command="PART">
                      特殊配件 (P26...)
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </template>
          </el-input>
          <div style="font-size: 11px; color: #909399; margin-top: 2px;">
            规则：(T|P) + 年份 + 三位流水（如 T26012、P26012）
          </div>
        </el-form-item>
        <el-form-item label="目标客户全称">
          <el-input
            v-model="cloneForm.target_customer_name"
            placeholder="如: 中国航发商发"
          />
        </el-form-item>
        <el-form-item label="改图设计说明">
          <el-input
            v-model="cloneForm.notes"
            type="textarea"
            :rows="2"
            placeholder="简述本次非标改动内容与工程要求"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cloneDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitClone"
        >
          确认派生新临时图
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 试制图纸转定型弹窗 -->
    <el-dialog
      v-model="promoteDialogVisible"
      :title="`试制图纸验证合格【申请转定型量产】 — [${currentPromoteDoc?.doc_code}]`"
      width="540px"
      destroy-on-close
    >
      <el-alert
        title="试制转定型：样机通过水压/气密试验验证合格后，将试制图晋升为定型图 (STANDARD)，并自动关联同编码物料主档。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="110px">
        <el-form-item label="定型图纸编码">
          <el-input
            v-model="promoteForm.new_doc_code"
            placeholder="若沿用原试制编码则无需修改"
          />
        </el-form-item>
        <el-form-item
          label="试验验收说明"
          required
        >
          <el-input
            v-model="promoteForm.notes"
            type="textarea"
            :rows="3"
            placeholder="如: 经70MPa保压30min水压试验合格，尺寸公差合格，正式转定型量产"
          />
        </el-form-item>
        <el-form-item label="自动关联物料">
          <el-switch
            v-model="promoteForm.auto_link_material"
            active-text="若存在同编码物料自动挂载受控图档"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="promoteDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          @click="submitPromote"
        >
          确认转为定型图
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 非标临时图纸进主物料成本建档弹窗 -->
    <el-dialog
      v-model="createMaterialDialogVisible"
      :title="`非标作业图纸【进主物料档案库 (成本核算建档)】 — [${currentMatDoc?.doc_code}]`"
      width="600px"
      destroy-on-close
    >
      <el-alert
        title="成本核算规范：非标图纸对应物料建档至主物料库 (mm_plm_item)，用于生产领料与车间成本归集。零部件自动组装 {作业号}-{零件码}[M]，成台自动组装 {作业号}-{成品码}[-{台号}]。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="125px">
        <el-form-item label="当前非标作业号">
          <el-tag
            size="large"
            type="warning"
            effect="dark"
            style="font-family: monospace; font-weight: 700;"
          >
            {{ currentMatDoc?.project_no || '未绑定作业号' }}
          </el-tag>
          <span
            v-if="currentMatDoc?.customer_name"
            style="margin-left: 10px; color: #606266; font-size: 13px;"
          >
            客户: {{ currentMatDoc.customer_name }}
          </span>
        </el-form-item>
        <el-form-item label="图纸/原始代号">
          <span style="font-weight: 600; color: #303133;">{{ currentMatDoc?.doc_code }}</span>
          <span style="margin-left: 8px; color: #909399;">({{ currentMatDoc?.doc_name }})</span>
        </el-form-item>
        <el-form-item
          label="物料形态类型"
          required
        >
          <el-radio-group
            v-model="createMatForm.material_kind"
            @change="updateMatPreviewCode"
          >
            <el-radio-button label="PART">
              零件 / 零部件 (LS/LJ)
            </el-radio-button>
            <el-radio-button label="PRODUCT">
              成台整机 / 成品 (CP)
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          v-if="createMatForm.material_kind === 'PART'"
          label="毛坯/坯料 [M]"
        >
          <el-checkbox
            v-model="createMatForm.is_blank"
            @change="updateMatPreviewCode"
          >
            这是毛坯/坯料（物料编码末尾追加 M，如 {{ currentMatDoc?.project_no || 'T26012' }}-{{ currentMatDoc?.doc_code }}M）
          </el-checkbox>
        </el-form-item>

        <el-form-item
          v-if="createMatForm.material_kind === 'PRODUCT'"
          label="成台台号序号"
        >
          <el-input
            v-model="createMatForm.unit_no"
            placeholder="如: 02 (标识第2台产品，可选)"
            style="width: 220px;"
            clearable
            @input="updateMatPreviewCode"
          />
          <div style="font-size: 11px; color: #909399; margin-top: 2px;">
            留空则为主成台；若填 02 则编码组装为 {{ currentMatDoc?.project_no || 'T26012' }}-{{ currentMatDoc?.doc_code }}-02
          </div>
        </el-form-item>

        <el-form-item label="合成主物料编码">
          <el-input
            v-model="createMatForm.preview_code"
            placeholder="生成物料编码"
            style="font-family: monospace; font-weight: bold; color: #409eff;"
          />
          <div style="font-size: 12px; color: #67c23a; margin-top: 4px;">
            ✔ 符合企业非标主数据编码规范，确认后将在物料主库中建档并与本图纸受控关联
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createMaterialDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="createMatSubmitting"
          @click="submitCreateMaterial"
        >
          确认进主物料建档
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowDown } from '@element-plus/icons-vue'
import api from '@/api'

const emit = defineEmits<{
  (e: 'refresh'): void
}>()

const reactivateDialogVisible = ref(false)
const currentReactivateDoc = ref<any>(null)
const reactivateForm = ref({
  project_no: '',
  customer_name: '',
  notes: '同类非标订货再次启用'
})

const cloneDialogVisible = ref(false)
const currentCloneDoc = ref<any>(null)
const cloneForm = ref({
  target_project_no: '',
  target_customer_name: '',
  new_doc_code: '',
  new_doc_name: '',
  notes: ''
})

const promoteDialogVisible = ref(false)
const currentPromoteDoc = ref<any>(null)
const promoteForm = ref({
  new_doc_code: '',
  notes: '样机试验验收合格，正式转定型量产图纸',
  auto_link_material: true
})

const createMaterialDialogVisible = ref(false)
const createMatSubmitting = ref(false)
const currentMatDoc = ref<any>(null)
const createMatForm = ref({
  material_kind: 'PART',
  is_blank: false,
  unit_no: '',
  preview_code: ''
})

const fetchNextTaskNo = async (isPart: boolean) => {
  try {
    const res: any = await api.get('/documents/next-task-no', { params: { is_part: isPart } })
    return res?.task_no || ''
  } catch {
    ElMessage.error('获取非标作业号失败')
    return ''
  }
}

const handleQuickGenReactivateProjectNo = async (command: string) => {
  const code = await fetchNextTaskNo(command === 'PART')
  if (code) {
    reactivateForm.value.project_no = code
    ElMessage.success(`已生成新非标作业号: ${code}`)
  }
}

const handleQuickGenCloneProjectNo = async (command: string) => {
  const code = await fetchNextTaskNo(command === 'PART')
  if (code) {
    cloneForm.value.target_project_no = code
    ElMessage.success(`已生成目标非标作业号: ${code}`)
  }
}

const handleShelve = (row: any) => {
  ElMessageBox.prompt('请输入项目交付结项封存休眠原因：', `非标图纸封存休眠 [${row.doc_code}]`, {
    confirmButtonText: '确定封存',
    cancelButtonText: '取消',
    inputValue: '项目产品已按单验收交付，图纸封存休眠备用',
    inputPattern: /\S+/,
    inputErrorMessage: '原因不能为空'
  }).then(async ({ value }) => {
    try {
      await api.post(`/documents/${row.id}/shelve`, { reason: value })
      ElMessage.success(`图纸 [${row.doc_code}] 已成功封存休眠，已暂停车间生产投料调用！`)
      emit('refresh')
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '封存操作失败')
    }
  }).catch(() => {})
}

const openReactivateDialog = (row: any) => {
  currentReactivateDoc.value = row
  reactivateForm.value = {
    project_no: '',
    customer_name: row.customer_name || '',
    notes: '同类非标订货再次启用'
  }
  reactivateDialogVisible.value = true
}

const submitReactivate = async () => {
  if (!currentReactivateDoc.value) return
  try {
    await api.post(`/documents/${currentReactivateDoc.value.id}/reactivate`, {
      project_no: reactivateForm.value.project_no || undefined,
      customer_name: reactivateForm.value.customer_name || undefined,
      notes: reactivateForm.value.notes
    })
    ElMessage.success(`非标图纸 [${currentReactivateDoc.value.doc_code}] 已成功唤醒并重新启用！`)
    reactivateDialogVisible.value = false
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '再启用失败')
  }
}

const openCloneDialog = (row: any) => {
  currentCloneDoc.value = row
  cloneForm.value = {
    target_project_no: '',
    target_customer_name: '',
    new_doc_code: `${row.doc_code}-01`,
    new_doc_name: `${row.doc_name} (非标改制)`,
    notes: `以图纸 [${row.doc_code}] 为基线改制派生`
  }
  cloneDialogVisible.value = true
}

const submitClone = async () => {
  if (!currentCloneDoc.value) return
  if (!cloneForm.value.target_project_no) {
    ElMessage.warning('请输入目标非标作业号')
    return
  }
  if (!cloneForm.value.new_doc_code) {
    ElMessage.warning('请输入新图纸编码')
    return
  }
  try {
    await api.post(`/documents/${currentCloneDoc.value.id}/clone-project`, {
      target_project_no: cloneForm.value.target_project_no,
      target_customer_name: cloneForm.value.target_customer_name,
      new_doc_code: cloneForm.value.new_doc_code,
      new_doc_name: cloneForm.value.new_doc_name,
      notes: cloneForm.value.notes
    })
    ElMessage.success(`成功从 [${currentCloneDoc.value.doc_code}] 派生新非标临时图 [${cloneForm.value.new_doc_code}]！`)
    cloneDialogVisible.value = false
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '派生失败')
  }
}

const updateMatPreviewCode = () => {
  if (!currentMatDoc.value) return
  const taskNo = (currentMatDoc.value.project_no || 'T26012').trim().toUpperCase()
  const docCode = (currentMatDoc.value.doc_code || '').trim().toUpperCase()

  if (createMatForm.value.material_kind === 'PRODUCT') {
    if (createMatForm.value.unit_no && createMatForm.value.unit_no.trim()) {
      const unit = createMatForm.value.unit_no.trim().padStart(2, '0')
      createMatForm.value.preview_code = `${taskNo}-${docCode}-${unit}`
    } else {
      createMatForm.value.preview_code = `${taskNo}-${docCode}`
    }
  } else {
    const blankSuffix = createMatForm.value.is_blank ? 'M' : ''
    createMatForm.value.preview_code = `${taskNo}-${docCode}${blankSuffix}`
  }
}

const openCreateMaterialDialog = (row: any) => {
  currentMatDoc.value = row
  const isProd = row.cad_drawing_type === 'ASSEMBLY_DRAWING' || row.doc_type === '3D_MODEL'
  createMatForm.value = {
    material_kind: isProd ? 'PRODUCT' : 'PART',
    is_blank: false,
    unit_no: '',
    preview_code: ''
  }
  updateMatPreviewCode()
  createMaterialDialogVisible.value = true
}

const submitCreateMaterial = async () => {
  if (!currentMatDoc.value) return
  createMatSubmitting.value = true
  try {
    const res: any = await api.post(`/documents/${currentMatDoc.value.id}/create-material`, {
      is_product: createMatForm.value.material_kind === 'PRODUCT',
      is_blank: createMatForm.value.is_blank,
      unit_no: createMatForm.value.unit_no || undefined,
      custom_code: createMatForm.value.preview_code || undefined
    })
    ElMessage.success(res?.msg || '非标主物料建档成功！已成功建立成本归集通道')
    createMaterialDialogVisible.value = false
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '进主物料建档失败')
  } finally {
    createMatSubmitting.value = false
  }
}

const openPromoteDialog = (row: any) => {
  currentPromoteDoc.value = row
  promoteForm.value = {
    new_doc_code: row.doc_code,
    notes: '样机试验验收合格，正式转定型量产图纸',
    auto_link_material: true
  }
  promoteDialogVisible.value = true
}

const submitPromote = async () => {
  if (!currentPromoteDoc.value) return
  try {
    await api.post(`/documents/${currentPromoteDoc.value.id}/promote`, {
      new_doc_code: promoteForm.value.new_doc_code,
      notes: promoteForm.value.notes,
      auto_link_material: promoteForm.value.auto_link_material
    })
    ElMessage.success(`试制图纸 [${currentPromoteDoc.value.doc_code}] 已成功转为定型量产图纸！`)
    promoteDialogVisible.value = false
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '转定型失败')
  }
}

defineExpose({
  handleShelve,
  openReactivateDialog,
  openCloneDialog,
  openPromoteDialog,
  openCreateMaterialDialog
})
</script>
