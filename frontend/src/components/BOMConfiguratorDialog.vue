<template>
  <el-dialog
    v-model="visible"
    title="⚡ 超级 BOM 参数化智能选配派生 (Super BOM Configurator)"
    width="1050px"
    destroy-on-close
    :close-on-click-modal="false"
  >
    <div class="configurator-container">
      <el-alert
        title="母版超级 BOM (150% 结构) 智能裁减派生引擎"
        type="info"
        description="系统采用安全 AST 规则推理引擎。根据所选择的工况物理参数及选配选项，实时计算子项挂载的布尔表达式并判定互斥组，精准裁减派生出 100% 专机实物制造装配 MBOM。"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <el-row :gutter="16">
        <!-- 左侧：选配特征参数决策区 -->
        <el-col :span="11">
          <el-card
            shadow="never"
            class="section-card"
          >
            <template #header>
              <div class="card-header">
                <span class="title">🎯 选配特征与工况参数设定</span>
                <el-button
                  type="primary"
                  link
                  size="small"
                  :loading="loadingFeatures"
                  @click="loadFeatures"
                >
                  刷新特征
                </el-button>
              </div>
            </template>

            <el-form
              label-position="top"
              size="default"
            >
              <div
                v-if="features.length === 0 && !loadingFeatures"
                class="empty-tip"
              >
                暂无选配特征，系统正在自动自举初始化...
              </div>

              <el-form-item
                v-for="feat in features"
                :key="feat.id"
                :label="`${feat.feature_name} (${feat.feature_code})${feat.is_required ? ' *' : ''}`"
              >
                <el-select
                  v-model="selectedFeatures[feat.feature_code]"
                  :placeholder="`请选择 ${feat.feature_name}`"
                  style="width: 100%;"
                  clearable
                  @change="handleFeatureChange"
                >
                  <el-option
                    v-for="opt in feat.options"
                    :key="opt.id"
                    :label="`${opt.option_name} [${opt.option_code}]`"
                    :value="opt.option_code"
                  >
                    <div style="display: flex; justify-content: space-between; align-items: center;">
                      <span>{{ opt.option_name }}</span>
                      <el-tag
                        size="small"
                        type="info"
                      >
                        {{ opt.option_code }}
                      </el-tag>
                    </div>
                  </el-option>
                </el-select>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 派生目标物料设置 -->
          <el-card
            shadow="never"
            class="section-card"
            style="margin-top: 14px;"
          >
            <template #header>
              <div class="card-header">
                <span class="title">🏷️ 目标派生专机设置</span>
              </div>
            </template>
            <el-form
              :model="targetForm"
              label-width="110px"
              size="small"
            >
              <el-form-item label="目标BOM类型">
                <el-radio-group v-model="targetForm.target_bom_type">
                  <el-radio-button value="MBOM">
                    制造 MBOM (推荐)
                  </el-radio-button>
                  <el-radio-button value="EBOM">
                    设计 EBOM
                  </el-radio-button>
                </el-radio-group>
              </el-form-item>
              <el-form-item label="派生版本号">
                <el-input
                  v-model="targetForm.target_version"
                  placeholder="默认 V1.0"
                  style="width: 140px;"
                />
              </el-form-item>
              <el-form-item label="定制整机编码">
                <el-input
                  v-model="targetForm.target_material_code"
                  placeholder="留空则由系统自动生成唯一专机编号"
                  clearable
                />
              </el-form-item>
              <el-form-item label="定制整机名称">
                <el-input
                  v-model="targetForm.target_material_name"
                  placeholder="如：70MPa柴油机撬装专用试压机"
                  clearable
                />
              </el-form-item>
              <el-form-item label="派生说明备注">
                <el-input
                  v-model="targetForm.notes"
                  type="textarea"
                  :rows="2"
                  placeholder="选配派生背景与用途说明"
                />
              </el-form-item>
            </el-form>
          </el-card>
        </el-col>

        <!-- 右侧：实时裁减比对视界 -->
        <el-col :span="13">
          <el-card
            shadow="never"
            class="section-card"
          >
            <template #header>
              <div class="card-header">
                <span class="title">📋 结构裁减试算预览</span>
                <el-button
                  type="primary"
                  size="small"
                  :loading="calculating"
                  @click="runPreviewCalculation"
                >
                  ⚡ 试算预览 (AST 求解)
                </el-button>
              </div>
            </template>

            <!-- 统计指标条 -->
            <div
              v-if="previewResult"
              class="stat-summary-bar"
            >
              <div class="stat-item">
                <span class="label">母版总项数:</span>
                <span class="val">{{ previewResult.total_source_items }}</span>
              </div>
              <div class="stat-item matched">
                <span class="label">命中保留:</span>
                <span class="val">{{ previewResult.matched_count }}</span>
              </div>
              <div class="stat-item excluded">
                <span class="label">裁减剔除:</span>
                <span class="val">{{ previewResult.excluded_count }}</span>
              </div>
            </div>

            <!-- 清单列表 -->
            <el-table
              v-loading="calculating"
              :data="previewResult ? previewResult.items : []"
              border
              size="small"
              height="430px"
              style="width: 100%; margin-top: 10px;"
              :row-class-name="tableRowClassName"
            >
              <el-table-column
                type="index"
                label="#"
                width="45"
                align="center"
              />
              <el-table-column
                prop="child_code"
                label="子件编码"
                width="130"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  <span :style="{ textDecoration: !row.is_matched ? 'line-through' : 'none', color: !row.is_matched ? '#909399' : '#303133', fontWeight: 600 }">
                    {{ row.child_code }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column
                prop="child_name"
                label="子件名称"
                min-width="120"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  <span :style="{ textDecoration: !row.is_matched ? 'line-through' : 'none', color: !row.is_matched ? '#909399' : '#303133' }">
                    {{ row.child_name }}
                  </span>
                </template>
              </el-table-column>
              <el-table-column
                prop="quantity"
                label="用量"
                width="60"
                align="center"
              >
                <template #default="{ row }">
                  {{ row.quantity }} {{ row.unit }}
                </template>
              </el-table-column>
              <el-table-column
                label="选配判定"
                width="105"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.is_matched"
                    type="success"
                    size="small"
                  >
                    ✔ 保留
                  </el-tag>
                  <el-tag
                    v-else
                    type="danger"
                    size="small"
                    effect="plain"
                  >
                    ✘ 裁减
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="reason"
                label="规则与裁减解释"
                min-width="160"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  <span :style="{ color: row.is_matched ? '#67c23a' : '#f56c6c', fontSize: '12px' }">
                    {{ row.reason }}
                  </span>
                </template>
              </el-table-column>
            </el-table>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <template #footer>
      <div style="display: flex; justify-content: space-between; align-items: center;">
        <span style="font-size: 13px; color: #909399;">
          母版 BOM: <b>{{ sourceBom?.bom_code }}</b> ({{ sourceBom?.material?.name }})
        </span>
        <div>
          <el-button @click="visible = false">
            关闭
          </el-button>
          <el-button
            type="primary"
            :loading="submitting"
            :disabled="!previewResult || previewResult.matched_count === 0"
            @click="handleConfirmDerive"
          >
            🚀 一键派生实物生产 MBOM
          </el-button>
        </div>
      </div>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

interface VariantOption {
  id: number
  option_code: string
  option_name: string
  spec_value?: string
  cost_factor?: number
}

interface VariantFeature {
  id: number
  feature_code: string
  feature_name: string
  is_required: boolean
  options: VariantOption[]
}

interface PreviewItem {
  bom_item_id: number
  child_material_id: number
  child_code: string
  child_name: string
  spec?: string
  quantity: number
  unit: string
  is_matched: boolean
  rule_type?: string
  rule_expression?: string
  mutex_group?: string
  reason?: string
}

interface PreviewResult {
  is_preview: boolean
  source_bom_id: number
  source_bom_code: string
  total_source_items: number
  matched_count: number
  excluded_count: number
  items: PreviewItem[]
  derived_bom_id?: number
  derived_bom_code?: string
}

const emit = defineEmits(['derived'])

const visible = ref(false)
const sourceBom = ref<any>(null)
const features = ref<VariantFeature[]>([])
const loadingFeatures = ref(false)
const calculating = ref(false)
const submitting = ref(false)

const selectedFeatures = reactive<Record<string, any>>({})
const targetForm = reactive({
  target_bom_type: 'MBOM',
  target_version: 'V1.0',
  target_material_code: '',
  target_material_name: '',
  notes: ''
})

const previewResult = ref<PreviewResult | null>(null)

const open = async (bom: any) => {
  sourceBom.value = bom
  visible.value = true
  previewResult.value = null
  targetForm.target_material_code = ''
  targetForm.target_material_name = bom?.material?.name ? `${bom.material.name} (选配型)` : ''
  targetForm.notes = `基于超级母版 [${bom?.bom_code}] 选配派生`

  await loadFeatures()
  // 默认触发一次试算预览
  await runPreviewCalculation()
}

const loadFeatures = async () => {
  loadingFeatures.value = true
  try {
    const res = await api.get('/boms/features')
    features.value = res || []
    // 默认给必选项挑选第一个 option
    features.value.forEach((f) => {
      if (f.is_required && f.options && f.options.length > 0 && !selectedFeatures[f.feature_code]) {
        selectedFeatures[f.feature_code] = f.options[0].option_code
      }
    })
  } catch (err: any) {
    ElMessage.error(err.message || '加载选配特征池失败')
  } finally {
    loadingFeatures.value = false
  }
}

const handleFeatureChange = () => {
  runPreviewCalculation()
}

const runPreviewCalculation = async () => {
  if (!sourceBom.value?.id) return
  calculating.value = true
  try {
    const payload = {
      selected_features: { ...selectedFeatures },
      target_bom_type: targetForm.target_bom_type,
      target_version: targetForm.target_version,
      preview_only: true
    }
    const res = await api.post(`/boms/${sourceBom.value.id}/configure`, payload)
    previewResult.value = res
  } catch (err: any) {
    ElMessage.error(err.message || '选配规则求解试算失败')
  } finally {
    calculating.value = false
  }
}

const handleConfirmDerive = async () => {
  if (!sourceBom.value?.id) return

  try {
    await ElMessageBox.confirm(
      `确定根据当前设定的工况特征参数，派生生成 100% 专机实物生产 MBOM 吗？系统将自动创建专机物料并复制保留的 ${previewResult.value?.matched_count || 0} 项子件。`,
      '确认选配派生',
      { confirmButtonText: '立即派生', cancelButtonText: '取消', type: 'warning' }
    )
  } catch {
    return
  }

  submitting.value = true
  try {
    const payload = {
      selected_features: { ...selectedFeatures },
      target_bom_type: targetForm.target_bom_type,
      target_version: targetForm.target_version,
      target_material_code: targetForm.target_material_code ? targetForm.target_material_code.trim() : null,
      target_material_name: targetForm.target_material_name ? targetForm.target_material_name.trim() : null,
      notes: targetForm.notes,
      preview_only: false
    }
    const res = await api.post(`/boms/${sourceBom.value.id}/configure`, payload)
    ElMessage.success(`成功派生制造 BOM [${res.derived_bom_code}]！`)
    visible.value = false
    emit('derived', res)
  } catch (err: any) {
    ElMessage.error(err.message || '选配派生产出失败')
  } finally {
    submitting.value = false
  }
}

const tableRowClassName = ({ row }: { row: PreviewItem }) => {
  if (!row.is_matched) {
    return 'excluded-row'
  }
  return ''
}

defineExpose({ open })
</script>

<style scoped>
.configurator-container {
  min-height: 480px;
}
.section-card {
  border-radius: 6px;
}
.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.card-header .title {
  font-weight: 600;
  font-size: 14px;
}
.empty-tip {
  color: #909399;
  font-size: 13px;
  text-align: center;
  padding: 20px;
}
.stat-summary-bar {
  display: flex;
  gap: 16px;
  padding: 8px 12px;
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
.stat-item.excluded .val {
  color: #f56c6c;
}
:deep(.excluded-row) {
  background-color: #fafafa !important;
}
</style>
