<template>
  <el-dialog
    v-model="visible"
    title="📥 CAD / Excel 装配清单逆向智能导入 (Assembly Reverse Import)"
    width="980px"
    destroy-on-close
    :close-on-click-modal="false"
  >
    <div class="reverse-import-container">
      <el-alert
        title="CAD 装配树 / Excel 导出清单一键逆向建账"
        type="info"
        description="支持从 SolidWorks、AutoCAD、Excel 复制的多级装配清单快速粘贴解析。系统将自动比对物料主数据档案：已建物料自动关联，未建物料自动创建草稿占位档案，一键构建完整产品 BOM 结构。"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <!-- 步骤条 -->
      <el-steps
        :active="activeStep"
        finish-status="success"
        simple
        style="margin-bottom: 16px;"
      >
        <el-step title="1. 输入装配清单与顶层整机" />
        <el-step title="2. 智能解析与物料比对" />
      </el-steps>

      <!-- 步骤 1：录入与粘贴 -->
      <div v-show="activeStep === 0">
        <el-card
          shadow="never"
          class="box-card"
        >
          <template #header>
            <div class="card-header">
              <span>🏷️ 顶层整机总成设置</span>
            </div>
          </template>
          <el-form
            :model="headerForm"
            label-width="120px"
            size="small"
          >
            <el-row :gutter="16">
              <el-col :span="12">
                <el-form-item label="挂载母件模式">
                  <el-radio-group v-model="headerForm.mode">
                    <el-radio-button
                      value="CURRENT"
                      :disabled="!currentMaterial"
                    >
                      使用当前母件
                    </el-radio-button>
                    <el-radio-button value="NEW">
                      新建装配整机
                    </el-radio-button>
                  </el-radio-group>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="BOM 类型">
                  <el-select
                    v-model="headerForm.bom_type"
                    style="width: 100%;"
                  >
                    <el-option
                      label="EBOM (工程设计)"
                      value="EBOM"
                    />
                    <el-option
                      label="MBOM (制造装配)"
                      value="MBOM"
                    />
                  </el-select>
                </el-form-item>
              </el-col>
              <el-col :span="6">
                <el-form-item label="版本号">
                  <el-input
                    v-model="headerForm.version"
                    placeholder="V1.0"
                  />
                </el-form-item>
              </el-col>
            </el-row>

            <el-row
              v-if="headerForm.mode === 'NEW'"
              :gutter="16"
            >
              <el-col :span="12">
                <el-form-item
                  label="整机物料编码"
                  required
                >
                  <el-input
                    v-model="headerForm.top_assembly_code"
                    placeholder="如：ASSY-70M-SKID-01"
                    clearable
                  />
                </el-form-item>
              </el-col>
              <el-col :span="12">
                <el-form-item
                  label="整机物料名称"
                  required
                >
                  <el-input
                    v-model="headerForm.top_assembly_name"
                    placeholder="如：70MPa高压管汇集成总成"
                    clearable
                  />
                </el-form-item>
              </el-col>
            </el-row>
            <el-row
              v-else
              :gutter="16"
            >
              <el-col :span="24">
                <el-form-item label="当前选定整机">
                  <el-tag
                    size="large"
                    type="primary"
                  >
                    {{ currentMaterial?.code }} - {{ currentMaterial?.name }}
                  </el-tag>
                </el-form-item>
              </el-col>
            </el-row>
          </el-form>
        </el-card>

        <el-card
          shadow="never"
          class="box-card"
          style="margin-top: 14px;"
        >
          <template #header>
            <div class="card-header">
              <span>📋 装配清单明细粘贴 (TSV / CSV 格式)</span>
              <div>
                <el-button
                  type="warning"
                  link
                  size="small"
                  @click="loadSolidWorksPreset"
                >
                  💡 加载 SolidWorks 典型试压装配样例
                </el-button>
                <el-button
                  type="info"
                  link
                  size="small"
                  @click="rawText = ''"
                >
                  清空
                </el-button>
              </div>
            </div>
          </template>

          <div style="font-size: 12px; color: #909399; margin-bottom: 8px;">
            支持直接从 Excel 或 SolidWorks 装配体统计明细表中全选复制。列格式（制表符 Tab 或逗号分隔）：<br>
            <code>层级(可选) [Tab] 子件编码 [Tab] 子件名称 [Tab] 规格型号(可选) [Tab] 数量 [Tab] 单位(可选) [Tab] 位号(可选)</code>
          </div>

          <el-input
            v-model="rawText"
            type="textarea"
            :rows="11"
            placeholder="粘贴 Excel 或 CAD 清单内容..."
          />
        </el-card>
      </div>

      <!-- 步骤 2：比对预览与确认 -->
      <div v-show="activeStep === 1">
        <!-- 统计摘要 -->
        <div
          v-if="previewResult"
          class="stat-summary-bar"
        >
          <div class="stat-item">
            <span class="label">解析总项数:</span>
            <span class="val">{{ previewResult.total_items }}</span>
          </div>
          <div class="stat-item matched">
            <span class="label">已匹配物料主档:</span>
            <span class="val">{{ previewResult.existing_count }} 项</span>
          </div>
          <div class="stat-item placeholder">
            <span class="label">待新建占位零部件:</span>
            <span class="val">{{ previewResult.new_placeholder_count }} 项</span>
          </div>
        </div>

        <el-table
          :data="previewResult ? previewResult.rows : []"
          border
          size="small"
          height="450px"
          style="width: 100%; margin-top: 10px;"
        >
          <el-table-column
            type="index"
            label="#"
            width="45"
            align="center"
          />
          <el-table-column
            prop="level"
            label="层级"
            width="60"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                effect="plain"
              >
                {{ row.level || 1 }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="item_code"
            label="子件编码"
            width="160"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <b>{{ row.item_code }}</b>
            </template>
          </el-table-column>
          <el-table-column
            prop="item_name"
            label="子件名称"
            min-width="150"
            show-overflow-tooltip
          />
          <el-table-column
            prop="spec"
            label="规格型号"
            min-width="130"
            show-overflow-tooltip
          />
          <el-table-column
            prop="quantity"
            label="用量"
            width="80"
            align="center"
          >
            <template #default="{ row }">
              {{ row.quantity }} {{ row.unit }}
            </template>
          </el-table-column>
          <el-table-column
            prop="position_no"
            label="位号"
            width="80"
            align="center"
          />
          <el-table-column
            label="物料状态"
            width="140"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                v-if="row.is_existing"
                type="success"
                size="small"
              >
                ✔ 已存在物料
              </el-tag>
              <el-tag
                v-else
                type="warning"
                size="small"
                effect="plain"
              >
                ➕ 自动建占位物料
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </div>

    <template #footer>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <div>
          <el-button
            v-if="activeStep === 1"
            @click="activeStep = 0"
          >
            ⬅ 返回修改
          </el-button>
        </div>
        <div>
          <el-button @click="visible = false">
            取消
          </el-button>
          <el-button
            v-if="activeStep === 0"
            type="primary"
            :loading="parsing"
            :disabled="!rawText.trim()"
            @click="handleParseAndPreview"
          >
            下一步：解析比对 ➔
          </el-button>
          <el-button
            v-if="activeStep === 1"
            type="success"
            :loading="submitting"
            @click="handleConfirmImport"
          >
            🚀 确认建账并构建 BOM
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

interface ParsedItem {
  level: number
  parent_code?: string
  item_code: string
  item_name: string
  spec?: string
  quantity: number
  unit: string
  position_no?: string
}

interface PreviewRow {
  level: number
  parent_code?: string
  item_code: string
  item_name: string
  spec?: string
  quantity: number
  unit: string
  item_category: string
  position_no?: string
  is_existing: boolean
  status: string
  message?: string
}

interface PreviewResult {
  total_items: number
  existing_count: number
  new_placeholder_count: number
  rows: PreviewRow[]
}

const emit = defineEmits(['imported'])

const visible = ref(false)
const currentMaterial = ref<any>(null)
const activeStep = ref(0)
const parsing = ref(false)
const submitting = ref(false)

const headerForm = reactive({
  mode: 'NEW',
  bom_type: 'EBOM',
  version: 'V1.0',
  top_assembly_code: '',
  top_assembly_name: ''
})

const rawText = ref('')
const parsedItems = ref<ParsedItem[]>([])
const previewResult = ref<PreviewResult | null>(null)

const open = (mat?: any) => {
  currentMaterial.value = mat || null
  headerForm.mode = mat ? 'CURRENT' : 'NEW'
  headerForm.top_assembly_code = ''
  headerForm.top_assembly_name = ''
  headerForm.bom_type = 'EBOM'
  headerForm.version = 'V1.0'
  rawText.value = ''
  parsedItems.value = []
  previewResult.value = null
  activeStep.value = 0
  visible.value = true
}

const loadSolidWorksPreset = () => {
  const sample = [
    '1	JT-PUMP-70M	70MPa超高压柱塞泵机组	Q=15L/min, P=70MPa	1	台	P-01',
    '1	JT-VALVE-CV70	70MPa超高压单向截止阀	DN10 PN700	2	件	V-01,V-02',
    '1	JT-PIPE-SS316	高压不锈钢无缝导压钢管	φ14×3 SS316L	6	米	L-01',
    '1	JT-GAUGE-100M	耐震精密压力表	0-100MPa 0.4级	1	块	G-01',
    '1	STD-BOLT-M16	高强度六角螺栓	M16×65 8.8级	16	件	B-01',
    '1	JT-MANIFOLD-01	特种高压试压测试管汇块	42CrMo锻钢四通	1	件	M-01'
  ].join('\n')
  rawText.value = sample
  if (headerForm.mode === 'NEW') {
    headerForm.top_assembly_code = 'ASSY-70M-SW-' + Math.floor(Math.random() * 9000 + 1000)
    headerForm.top_assembly_name = 'SolidWorks导入 70MPa试压管汇总成'
  }
}

const parseRawTextToItems = (text: string): ParsedItem[] => {
  const lines = text.split('\n').map((l) => l.trim()).filter((l) => l.length > 0)
  const items: ParsedItem[] = []

  for (const line of lines) {
    // 按制表符或逗号拆分
    const sep = line.includes('\t') ? '\t' : ','
    const parts = line.split(sep).map((p) => p.trim())
    if (parts.length === 0 || !parts[0]) continue

    let level = 1
    let item_code = ''
    let item_name = ''
    let spec = ''
    let quantity = 1.0
    let unit = '件'
    let position_no = ''

    // 如果第一列是纯数字，作为层级；否则第一列作为编码
    if (/^\d+$/.test(parts[0]) && parts.length >= 3) {
      level = parseInt(parts[0], 10)
      item_code = parts[1]
      item_name = parts[2]
      if (parts.length >= 4) spec = parts[3]
      if (parts.length >= 5) quantity = parseFloat(parts[4]) || 1.0
      if (parts.length >= 6) unit = parts[5] || '件'
      if (parts.length >= 7) position_no = parts[6]
    } else {
      item_code = parts[0]
      item_name = parts.length >= 2 ? parts[1] : item_code
      if (parts.length >= 3) spec = parts[2]
      if (parts.length >= 4) quantity = parseFloat(parts[3]) || 1.0
      if (parts.length >= 5) unit = parts[4] || '件'
      if (parts.length >= 6) position_no = parts[5]
    }

    if (item_code) {
      items.push({
        level,
        item_code,
        item_name,
        spec: spec || undefined,
        quantity,
        unit: unit || '件',
        position_no: position_no || undefined
      })
    }
  }

  return items
}

const handleParseAndPreview = async () => {
  const items = parseRawTextToItems(rawText.value)
  if (items.length === 0) {
    ElMessage.warning('未能识别到有效的装配子项，请检查格式')
    return
  }

  if (headerForm.mode === 'NEW' && !headerForm.top_assembly_code.trim()) {
    ElMessage.warning('新建模式下请输入整机物料编码')
    return
  }

  parsedItems.value = items
  parsing.value = true
  try {
    const payload = {
      parent_material_id: headerForm.mode === 'CURRENT' ? currentMaterial.value?.id : null,
      top_assembly_code: headerForm.mode === 'NEW' ? headerForm.top_assembly_code.trim() : null,
      top_assembly_name: headerForm.mode === 'NEW' ? headerForm.top_assembly_name.trim() : null,
      bom_type: headerForm.bom_type,
      version: headerForm.version,
      items: items
    }
    const res = await api.post('/boms/reverse-import/parse', payload)
    previewResult.value = res
    activeStep.value = 1
  } catch (err: any) {
    ElMessage.error(err.message || '逆向清单试算解析失败')
  } finally {
    parsing.value = false
  }
}

const handleConfirmImport = async () => {
  if (!parsedItems.value.length) return
  submitting.value = true
  try {
    const payload = {
      parent_material_id: headerForm.mode === 'CURRENT' ? currentMaterial.value?.id : null,
      top_assembly_code: headerForm.mode === 'NEW' ? headerForm.top_assembly_code.trim() : null,
      top_assembly_name: headerForm.mode === 'NEW' ? headerForm.top_assembly_name.trim() : null,
      bom_type: headerForm.bom_type,
      version: headerForm.version,
      items: parsedItems.value
    }
    const res = await api.post('/boms/reverse-import/confirm', payload)
    ElMessage.success(`成功导入装配 BOM [${res.bom_code}]，包含 ${res.items_count} 个子件！`)
    visible.value = false
    emit('imported', res)
  } catch (err: any) {
    ElMessage.error(err.message || '确认导入建账失败')
  } finally {
    submitting.value = false
  }
}

defineExpose({ open })
</script>

<style scoped>
.reverse-import-container {
  min-height: 480px;
}
.box-card {
  border-radius: 6px;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
}
.stat-summary-bar {
  display: flex;
  gap: 20px;
  padding: 8px 14px;
  background: #f8f9fa;
  border-radius: 4px;
  font-size: 13px;
}
.stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
}
.stat-item .val {
  font-weight: 700;
}
.stat-item.matched .val {
  color: #67c23a;
}
.stat-item.placeholder .val {
  color: #e6a23c;
}
</style>
