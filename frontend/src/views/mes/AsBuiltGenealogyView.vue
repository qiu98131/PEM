<template>
  <div class="genealogy-view-container">
    <!-- 顶部检索与追溯工具栏 -->
    <div class="query-card">
      <div class="query-header">
        <div class="header-title">
          <el-icon class="title-icon">
            <Share />
          </el-icon>
          <span>MES 装配谱系追溯与质量履历 (As-Built & Quality Gates)</span>
        </div>
        <div class="header-tags">
          <el-tag
            effect="dark"
            type="success"
          >
            西门子 eBR 电子批记录标准
          </el-tag>
          <el-tag
            effect="plain"
            type="info"
          >
            一机一码正反向全息溯源
          </el-tag>
        </div>
      </div>

      <div class="search-bar">
        <el-input
          v-model="searchQueryCode"
          placeholder="请输入或扫码枪扫入：成台整机序列号 (如 T26088-...) / 流转卡号 (TRV-...) / 工单号 / 关键件序列号或批次号"
          size="large"
          clearable
          class="search-input"
          @keyup.enter="handleSearch"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
          <template #append>
            <el-button
              type="primary"
              size="large"
              :loading="loadingTrace"
              @click="handleSearch"
            >
              全息正反向追溯
            </el-button>
          </template>
        </el-input>

        <el-button
          size="large"
          type="primary"
          plain
          @click="openAssembleDialog"
        >
          <el-icon><Plus /></el-icon> 扫码装配上件
        </el-button>

        <el-button
          size="large"
          type="warning"
          plain
          @click="openInspectDialog"
        >
          <el-icon><DocumentChecked /></el-icon> 质量门禁签署
        </el-button>
      </div>
    </div>

    <!-- 追溯主体内容区 -->
    <div
      v-loading="loadingTrace"
      class="trace-content-section"
    >
      <!-- 尚无查询提示 -->
      <div
        v-if="!traceData"
        class="empty-placeholder"
      >
        <el-empty description="请输入成台整机序列号、流转卡号或零部件唯一条码，启动全息质量履历正反向追溯">
          <template #extra>
            <div class="sample-tags">
              <span>快捷查询示例:</span>
              <el-tag
                v-for="sample in sampleCodes"
                :key="sample"
                class="sample-tag"
                @click="searchQueryCode = sample; handleSearch()"
              >
                {{ sample }}
              </el-tag>
            </div>
          </template>
        </el-empty>
      </div>

      <!-- 查询结果全景卡片 -->
      <div
        v-else
        class="trace-result-layout"
      >
        <!-- 1. 数字产品履历主卡片 (Digital Product Passport) -->
        <div class="product-passport-card">
          <div class="passport-header">
            <div class="ph-left">
              <span class="sn-badge">成台出厂序列号: {{ traceData.serial_no }}</span>
              <span class="job-badge">作业号: {{ traceData.job_no }}</span>
            </div>
            <div class="ph-right">
              <el-tag
                size="large"
                :type="getStatusTag(traceData.traveler_status)"
              >
                流转状态: {{ traceData.traveler_status }}
              </el-tag>
            </div>
          </div>

          <div class="passport-details-grid">
            <div class="grid-item">
              <span class="item-label">产品编码:</span>
              <span class="item-val mono">{{ traceData.material_code }}</span>
            </div>
            <div class="grid-item">
              <span class="item-label">产品名称:</span>
              <span class="item-val font-bold">{{ traceData.material_name }}</span>
            </div>
            <div class="grid-item">
              <span class="item-label">规格型号:</span>
              <span class="item-val">{{ traceData.material_spec || '公司非标定制规范' }}</span>
            </div>
            <div class="grid-item">
              <span class="item-label">电子流转卡号:</span>
              <span class="item-val mono">{{ traceData.traveler_no }}</span>
            </div>
            <div class="grid-item">
              <span class="item-label">关联工单号:</span>
              <span class="item-val mono">{{ traceData.work_order_no }}</span>
            </div>
            <div class="grid-item">
              <span class="item-label">关键受压件装配数:</span>
              <span class="item-val highlight">{{ traceData.assembled_components.length }} 件已录入</span>
            </div>
          </div>
        </div>

        <!-- 2. 三大核心质量与谱系 Tab 切换 -->
        <div class="trace-tabs-card">
          <el-tabs
            v-model="activeTab"
            type="border-card"
          >
            <!-- TAB 1: 关键件实际装配谱系 (As-Built BOM) -->
            <el-tab-pane name="asbuilt">
              <template #label>
                <div class="tab-label-custom">
                  <el-icon><Connection /></el-icon>
                  <span>实际装配关键件谱系 (As-Built BOM)</span>
                  <el-badge
                    :value="traceData.assembled_components.length"
                    type="primary"
                  />
                </div>
              </template>

              <div class="tab-action-bar">
                <span class="tab-tip">记录装配现场投入的关键受压零部件（如电机、泵头、柱塞阀体、密封件）的唯一序列号与进厂批次，严格防混料防重装。</span>
                <el-button
                  type="primary"
                  size="small"
                  @click="openAssembleDialog"
                >
                  <el-icon><Plus /></el-icon> 扫码补充装配
                </el-button>
              </div>

              <el-table
                :data="traceData.assembled_components"
                border
                stripe
                style="width: 100%"
                empty-text="暂无关键件装配记录，可点击上方按钮进行扫码装配"
              >
                <el-table-column
                  type="index"
                  label="序号"
                  width="60"
                  align="center"
                />
                <el-table-column
                  prop="component_code"
                  label="零部件编码"
                  width="160"
                >
                  <template #default="{ row }">
                    <span class="mono-code">{{ row.component_code }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="component_name"
                  label="零部件名称"
                  min-width="150"
                />
                <el-table-column
                  prop="component_spec"
                  label="规格型号"
                  width="140"
                >
                  <template #default="{ row }">
                    {{ row.component_spec || '-' }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="lot_no"
                  label="投入原材料/外购批次号"
                  width="180"
                >
                  <template #default="{ row }">
                    <el-tag
                      v-if="row.lot_no"
                      type="info"
                      effect="plain"
                    >
                      {{ row.lot_no }}
                    </el-tag>
                    <span
                      v-else
                      class="text-muted"
                    >-</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="component_serial_no"
                  label="关键件唯一序列号 (SN)"
                  width="190"
                >
                  <template #default="{ row }">
                    <el-tag
                      v-if="row.component_serial_no"
                      type="success"
                      effect="dark"
                    >
                      {{ row.component_serial_no }}
                    </el-tag>
                    <span
                      v-else
                      class="text-muted"
                    >按批次装配</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="assembled_qty"
                  label="装配数量"
                  width="100"
                  align="center"
                >
                  <template #default="{ row }">
                    <strong>{{ row.assembled_qty }}</strong>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="operator_name"
                  label="装配工人"
                  width="110"
                  align="center"
                />
                <el-table-column
                  prop="assembly_time"
                  label="装配上件时间"
                  width="170"
                  align="center"
                >
                  <template #default="{ row }">
                    {{ formatDateTime(row.assembly_time) }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="notes"
                  label="装配说明/受压特性"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>
            </el-tab-pane>

            <!-- TAB 2: 工序质量门禁与实测公差检验台账 (Quality Gates) -->
            <el-tab-pane name="quality">
              <template #label>
                <div class="tab-label-custom">
                  <el-icon><DocumentChecked /></el-icon>
                  <span>工序质量门禁与实测公差 (Quality Gates)</span>
                  <el-badge
                    :value="traceData.quality_inspections.length"
                    type="warning"
                  />
                </div>
              </template>

              <div class="tab-action-bar">
                <span class="tab-tip">受控图纸公差检验单据，首检、巡检与门禁终检实测数值。门禁工序必须经检验合格方可放行。</span>
                <el-button
                  type="warning"
                  size="small"
                  @click="openInspectDialog"
                >
                  <el-icon><DocumentChecked /></el-icon> 录入质检单
                </el-button>
              </div>

              <el-table
                :data="traceData.quality_inspections"
                border
                stripe
                style="width: 100%"
                empty-text="暂无质量门禁检验记录"
              >
                <el-table-column
                  prop="inspection_no"
                  label="检验单号"
                  width="160"
                  align="center"
                >
                  <template #default="{ row }">
                    <span class="mono-code">{{ row.inspection_no }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="受检工序"
                  width="180"
                >
                  <template #default="{ row }">
                    <div class="op-cell">
                      <span class="op-no">{{ row.operation_no || '工序' }}</span>
                      <span class="op-name">{{ row.operation_name }}</span>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="inspection_type"
                  label="检验阶段"
                  width="110"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag :type="getInspectionTypeTag(row.inspection_type)">
                      {{ formatInspectionType(row.inspection_type) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="check_result"
                  label="检验结论"
                  width="105"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      :type="getCheckResultTag(row.check_result)"
                      effect="dark"
                    >
                      {{ formatCheckResult(row.check_result) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  label="关键受压尺寸实测公差数据 (JSONB)"
                  min-width="260"
                >
                  <template #default="{ row }">
                    <div
                      v-if="row.measured_data && Object.keys(row.measured_data).length > 0"
                      class="measured-grid"
                    >
                      <el-tag
                        v-for="(val, key) in row.measured_data"
                        :key="key"
                        size="small"
                        class="measured-tag"
                      >
                        {{ key }}: {{ val }}
                      </el-tag>
                    </div>
                    <span
                      v-else
                      class="text-muted"
                    >外观与通用抽检</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="inspector_name"
                  label="质检工程师"
                  width="120"
                  align="center"
                />
                <el-table-column
                  prop="inspection_time"
                  label="检验时间"
                  width="170"
                  align="center"
                >
                  <template #default="{ row }">
                    {{ formatDateTime(row.inspection_time) }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="notes"
                  label="评语说明"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>
            </el-tab-pane>

            <!-- TAB 3: PLC 高频压力测试与采样保压曲线 (Pressure Tests) -->
            <el-tab-pane name="pressure">
              <template #label>
                <div class="tab-label-custom">
                  <el-icon><Compass /></el-icon>
                  <span>PLC 高频打压测试与保压曲线</span>
                  <el-badge
                    :value="traceData.pressure_tests.length"
                    type="danger"
                  />
                </div>
              </template>

              <div class="tab-action-bar">
                <span class="tab-tip">试验工位 PLC 压力传感器高频时序采样点结构化归档，包含水压耐压、气密性与极限保压曲线。</span>
              </div>

              <div
                v-if="traceData.pressure_tests.length === 0"
                class="empty-pressure"
              >
                <el-empty description="当前整机/单件暂无 PLC 打压测试记录，可在工位完成总装后送检高压试验站" />
              </div>

              <div
                v-else
                class="pressure-list"
              >
                <div
                  v-for="pt in traceData.pressure_tests"
                  :key="pt.id"
                  class="pressure-card"
                >
                  <div class="pc-header">
                    <div class="pc-title">
                      <span class="test-type">{{ pt.test_type }}</span>
                      <span
                        v-if="pt.cert_no"
                        class="cert-no"
                      >合格证编号: {{ pt.cert_no }}</span>
                    </div>
                    <div class="pc-result">
                      <el-tag
                        size="large"
                        :type="pt.result === 'PASS' ? 'success' : 'danger'"
                        effect="dark"
                      >
                        {{ pt.result === 'PASS' ? '打压合格' : '压降超标不合格' }}
                      </el-tag>
                    </div>
                  </div>

                  <div class="pc-metrics-grid">
                    <div class="metric-box">
                      <span class="m-label">目标保压压力:</span>
                      <span class="m-val">{{ pt.target_pressure_mpa }} MPa</span>
                    </div>
                    <div class="metric-box">
                      <span class="m-label">实际最高峰值:</span>
                      <span class="m-val highlight">{{ pt.actual_max_pressure }} MPa</span>
                    </div>
                    <div class="metric-box">
                      <span class="m-label">保压时长:</span>
                      <span class="m-val">{{ pt.hold_time_seconds }} 秒</span>
                    </div>
                    <div class="metric-box">
                      <span class="m-label">允许最大压降:</span>
                      <span class="m-val">≤ {{ pt.allow_drop_mpa }} MPa</span>
                    </div>
                    <div class="metric-box">
                      <span class="m-label">实际降压值 (ΔP):</span>
                      <span
                        class="m-val"
                        :class="{ 'drop-ok': pt.actual_drop_mpa <= pt.allow_drop_mpa, 'drop-bad': pt.actual_drop_mpa > pt.allow_drop_mpa }"
                      >
                        {{ pt.actual_drop_mpa }} MPa
                      </span>
                    </div>
                    <div class="metric-box">
                      <span class="m-label">试验操作人:</span>
                      <span class="m-val">{{ pt.operator_name }}</span>
                    </div>
                  </div>

                  <!-- 时序采样曲线图可视化预览 -->
                  <div class="curve-preview-box">
                    <div class="curve-title">
                      <el-icon><TrendCharts /></el-icon>
                      <span>高频保压曲线时序图 (JSONB 结构化归档采样)</span>
                    </div>
                    <div
                      v-if="pt.curve_data && pt.curve_data.length > 0"
                      class="curve-svg-wrapper"
                    >
                      <!-- 轻量级矢量曲线图渲染 -->
                      <svg
                        class="curve-svg"
                        viewBox="0 0 600 120"
                        preserveAspectRatio="none"
                      >
                        <path
                          :d="buildSvgPath(pt.curve_data)"
                          fill="none"
                          stroke="#409eff"
                          stroke-width="2.5"
                        />
                        <!-- 目标压力虚线 -->
                        <line
                          x1="0"
                          y1="20"
                          x2="600"
                          y2="20"
                          stroke="#f56c6c"
                          stroke-dasharray="4"
                          stroke-width="1.5"
                        />
                      </svg>
                      <div class="curve-axis-labels">
                        <span>0s (打压充液)</span>
                        <span>保压阶段 (最高 {{ pt.actual_max_pressure }} MPa)</span>
                        <span>{{ pt.hold_time_seconds }}s (卸荷完毕)</span>
                      </div>
                    </div>
                    <div
                      v-else
                      class="empty-curve-hint"
                    >
                      <span>暂未抓取到传感器点位数据</span>
                    </div>
                  </div>
                </div>
              </div>
            </el-tab-pane>
          </el-tabs>
        </div>
      </div>
    </div>

    <!-- ==================== 扫码装配上件弹窗 ==================== -->
    <el-dialog
      v-model="assembleDialogVisible"
      title="整机装配扫码上件 (关键受压件谱系绑定)"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="assembleFormRef"
        :model="assembleForm"
        :rules="assembleRules"
        label-position="top"
      >
        <el-form-item
          label="当前装配流转卡ID:"
          prop="traveler_id"
        >
          <el-input-number
            v-model="assembleForm.traveler_id"
            :min="1"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item
          label="零部件物料编码:"
          prop="component_code"
        >
          <el-input
            v-model="assembleForm.component_code"
            placeholder="扫描或输入零部件编码，如 MTR-55KW-01 或 T26088-JT75.1-1"
          />
        </el-form-item>
        <el-form-item
          label="投入原材料/外购批次号 (Lot No):"
          prop="lot_no"
        >
          <el-input
            v-model="assembleForm.lot_no"
            placeholder="如 LOT-202609-MTR"
          />
        </el-form-item>
        <el-form-item
          label="关键件唯一序列号 (SN，必防重装):"
          prop="component_serial_no"
        >
          <el-input
            v-model="assembleForm.component_serial_no"
            placeholder="扫描高压电机或阀体机身刻印的唯一出厂条码"
          />
        </el-form-item>
        <el-form-item
          label="装配数量:"
          prop="assembled_qty"
        >
          <el-input-number
            v-model="assembleForm.assembled_qty"
            :min="1"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item
          label="装配记录备忘:"
          prop="notes"
        >
          <el-input
            v-model="assembleForm.notes"
            type="textarea"
            :rows="2"
            placeholder="如预紧力矩、接触面打胶批号等"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="assembleDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submittingAssemble"
          @click="submitAssemble"
        >
          确认装配上件
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 质量门禁签署弹窗 ==================== -->
    <el-dialog
      v-model="inspectDialogVisible"
      title="工序质量门禁检验签署与放行判定"
      width="580px"
      destroy-on-close
    >
      <el-form
        ref="inspectFormRef"
        :model="inspectForm"
        :rules="inspectRules"
        label-position="top"
      >
        <el-form-item
          label="当前流转卡ID:"
          prop="traveler_id"
        >
          <el-input-number
            v-model="inspectForm.traveler_id"
            :min="1"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item
          label="受检工步执行ID:"
          prop="operation_execution_id"
        >
          <el-input-number
            v-model="inspectForm.operation_execution_id"
            :min="1"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item
          label="检验阶段类别:"
          prop="inspection_type"
        >
          <el-radio-group v-model="inspectForm.inspection_type">
            <el-radio-button label="FIRST_PIECE">
              首件开工检验
            </el-radio-button>
            <el-radio-button label="IN_PROCESS">
              过程巡检
            </el-radio-button>
            <el-radio-button label="FINAL">
              完工门禁终检
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          label="检验放行结论:"
          prop="check_result"
        >
          <el-radio-group v-model="inspectForm.check_result">
            <el-radio-button label="PASS">
              合格放行
            </el-radio-button>
            <el-radio-button label="FAIL">
              不合格拦截
            </el-radio-button>
            <el-radio-button label="CONCESSION">
              特采让步放行
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="关键受压尺寸实测公差记录 (格式如 外径:45.012, 粗糙度:Ra0.4):">
          <el-input
            v-model="inspectFormMeasuredRaw"
            type="textarea"
            :rows="3"
            placeholder="请输入实测数据，如：bore_diameter: 45.012, roughness: Ra0.4"
          />
        </el-form-item>
        <el-form-item
          label="检验评语与签署说明:"
          prop="notes"
        >
          <el-input
            v-model="inspectForm.notes"
            type="textarea"
            :rows="2"
            placeholder="如公差合格，符合图纸DWG要求，同意完工放行"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="inspectDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="submittingInspect"
          @click="submitInspect"
        >
          确认签署放行
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  Share, Search, Plus, DocumentChecked, Connection,
  Compass, TrendCharts
} from '@element-plus/icons-vue'
import api from '@/api/http'

const route = useRoute()

// 追溯查询字段
const searchQueryCode = ref('')
const loadingTrace = ref(false)
const traceData = ref<any>(null)
const activeTab = ref('asbuilt')

const sampleCodes = ['T26088-MAIN-PUMP-01', 'T26012', 'TRV-']

// ==================== 追溯检索 ====================
const handleSearch = async () => {
  if (!searchQueryCode.value.trim()) {
    ElMessage.warning('请输入要追溯的单号或序列号')
    return
  }
  loadingTrace.value = true
  try {
    const res = await api.get('/mes/genealogy/trace/query', {
      params: { query_code: searchQueryCode.value.trim() }
    })
    traceData.value = res
    ElMessage.success('全息产品履历追溯成功！')
  } catch (err: any) {
    ElMessage.error(err.message || '未查询到相关产品履历')
    traceData.value = null
  } finally {
    loadingTrace.value = false
  }
}

// ==================== 扫码装配上件 ====================
const assembleDialogVisible = ref(false)
const submittingAssemble = ref(false)
const assembleFormRef = ref<any>(null)
const assembleForm = reactive({
  traveler_id: 1,
  component_code: '',
  lot_no: '',
  component_serial_no: '',
  assembled_qty: 1.0,
  notes: '',
})

const assembleRules = {
  traveler_id: [{ required: true, message: '请输入流转卡ID', trigger: 'blur' }],
  component_code: [{ required: true, message: '请输入零部件物料编码', trigger: 'blur' }],
}

const openAssembleDialog = () => {
  if (traceData.value) {
    // 若当前已查出流转卡则自动填充
    assembleForm.traveler_id = traceData.value.traveler_id || 1
  }
  assembleDialogVisible.value = true
}

const submitAssemble = async () => {
  if (!assembleFormRef.value) return
  await assembleFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submittingAssemble.value = true
    try {
      await api.post('/mes/genealogy/assemble', assembleForm)
      ElMessage.success('零部件装配绑定成功！')
      assembleDialogVisible.value = false
      if (searchQueryCode.value) handleSearch()
    } catch (err: any) {
      ElMessage.error(err.message || '装配录入失败')
    } finally {
      submittingAssemble.value = false
    }
  })
}

// ==================== 质量门禁签署 ====================
const inspectDialogVisible = ref(false)
const submittingInspect = ref(false)
const inspectFormRef = ref<any>(null)
const inspectFormMeasuredRaw = ref('outer_diameter: 45.012, roughness: Ra0.4')
const inspectForm = reactive({
  traveler_id: 1,
  operation_execution_id: 1,
  inspection_type: 'FINAL',
  check_result: 'PASS',
  notes: '',
})

const inspectRules = {
  traveler_id: [{ required: true, message: '请输入流转卡ID', trigger: 'blur' }],
  operation_execution_id: [{ required: true, message: '请输入工序执行ID', trigger: 'blur' }],
}

const openInspectDialog = () => {
  inspectDialogVisible.value = true
}

const submitInspect = async () => {
  if (!inspectFormRef.value) return
  await inspectFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    submittingInspect.value = true
    try {
      // 解析简单的 key: value 实测数据
      const measuredData: Record<string, any> = {}
      if (inspectFormMeasuredRaw.value) {
        inspectFormMeasuredRaw.value.split(',').forEach(part => {
          const [k, v] = part.split(':')
          if (k && v) measuredData[k.trim()] = v.trim()
        })
      }

      await api.post('/mes/quality/inspect', {
        ...inspectForm,
        measured_data: measuredData,
      })
      ElMessage.success('质量门禁检验签署完成！')
      inspectDialogVisible.value = false
      if (searchQueryCode.value) handleSearch()
    } catch (err: any) {
      ElMessage.error(err.message || '质量检验单签署失败')
    } finally {
      submittingInspect.value = false
    }
  })
}

// ==================== 辅助与格式化 ====================
const formatDateTime = (val: string) => {
  if (!val) return '-'
  return val.replace('T', ' ').substring(0, 19)
}

const getStatusTag = (st: string) => {
  const map: Record<string, string> = {
    CREATED: 'info',
    RELEASED: 'primary',
    IN_PROGRESS: 'warning',
    COMPLETED: 'success',
  }
  return map[st] || 'info'
}

const formatInspectionType = (type: string) => {
  const map: Record<string, string> = {
    FIRST_PIECE: '首件检验',
    IN_PROCESS: '过程巡检',
    FINAL: '门禁终检',
  }
  return map[type] || type
}

const getInspectionTypeTag = (type: string) => {
  const map: Record<string, string> = {
    FIRST_PIECE: 'info',
    IN_PROCESS: 'warning',
    FINAL: 'primary',
  }
  return map[type] || ''
}

const formatCheckResult = (res: string) => {
  const map: Record<string, string> = {
    PASS: '合格放行',
    FAIL: '不合格拦截',
    CONCESSION: '特采让步',
  }
  return map[res] || res
}

const getCheckResultTag = (res: string) => {
  const map: Record<string, string> = {
    PASS: 'success',
    FAIL: 'danger',
    CONCESSION: 'warning',
  }
  return map[res] || 'info'
}

// 构建轻量矢量折线
const buildSvgPath = (curveData: any[]) => {
  if (!curveData || curveData.length === 0) return 'M0,100 L600,100'
  const maxVal = 450
  const points = curveData.map((pt, idx) => {
    const x = (idx / Math.max(1, curveData.length - 1)) * 600
    const val = typeof pt === 'number' ? pt : (pt.pressure || pt.p || 0)
    const y = 110 - (val / maxVal) * 90
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })
  return `M${points.join(' L')}`
}

onMounted(() => {
  const q = route.query.sn as string
  if (q) {
    searchQueryCode.value = q
    handleSearch()
  }
})
</script>

<style scoped>
.genealogy-view-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  background-color: #f0f2f5;
  min-height: calc(100vh - 84px);
  padding: 16px;
  box-sizing: border-box;
}

/* 顶部检索卡片 */
.query-card {
  background: #fff;
  padding: 18px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.query-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 18px;
  font-weight: 700;
  color: #1f2225;
}

.title-icon {
  font-size: 22px;
  color: #409eff;
}

.header-tags {
  display: flex;
  gap: 8px;
}

.search-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.search-input {
  flex: 1;
}

/* 占位提示 */
.empty-placeholder {
  background: #fff;
  padding: 60px 20px;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.sample-tags {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-size: 13px;
  color: #909399;
  margin-top: 10px;
}

.sample-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.sample-tag:hover {
  transform: scale(1.05);
}

/* 数字产品履历主卡片 */
.product-passport-card {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  padding: 20px;
  margin-bottom: 16px;
  border-left: 5px solid #409eff;
}

.passport-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
  border-bottom: 1px solid #ebeef5;
  padding-bottom: 12px;
}

.ph-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.sn-badge {
  font-size: 16px;
  font-weight: 700;
  font-family: monospace;
  color: #303133;
}

.job-badge {
  background: #ecf5ff;
  color: #409eff;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
  font-size: 13px;
}

.passport-details-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px;
  font-size: 14px;
}

.grid-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.item-label {
  color: #909399;
  min-width: 100px;
}

.item-val {
  color: #303133;
}

.item-val.mono {
  font-family: monospace;
}

.item-val.font-bold {
  font-weight: 600;
}

.item-val.highlight {
  color: #67c23a;
  font-weight: 700;
}

/* Tabs 卡片 */
.trace-tabs-card {
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}

.tab-label-custom {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
}

.tab-action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  padding: 8px 12px;
  background: #fafafa;
  border-radius: 4px;
}

.tab-tip {
  font-size: 13px;
  color: #606266;
}

.mono-code {
  font-family: monospace;
  font-weight: 600;
  color: #409eff;
}

.op-cell {
  display: flex;
  flex-direction: column;
}

.op-no {
  font-family: monospace;
  font-weight: 600;
  color: #303133;
}

.op-name {
  font-size: 12px;
  color: #909399;
}

.measured-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.measured-tag {
  font-family: monospace;
}

.text-muted {
  color: #c0c4cc;
}

/* 打压卡片 */
.pressure-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.pressure-card {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 16px;
  background: #fafafa;
}

.pc-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.pc-title {
  display: flex;
  align-items: center;
  gap: 12px;
}

.test-type {
  font-size: 16px;
  font-weight: 700;
  color: #1f2225;
}

.cert-no {
  font-family: monospace;
  font-size: 13px;
  color: #67c23a;
  background: #f0f9eb;
  padding: 2px 6px;
  border-radius: 4px;
}

.pc-metrics-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  background: #fff;
  padding: 12px 16px;
  border-radius: 6px;
  margin-bottom: 14px;
}

.metric-box {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.m-label {
  font-size: 12px;
  color: #909399;
}

.m-val {
  font-size: 15px;
  font-weight: 700;
  font-family: monospace;
}

.m-val.highlight {
  color: #f56c6c;
}

.drop-ok {
  color: #67c23a;
}

.drop-bad {
  color: #f56c6c;
}

.curve-preview-box {
  background: #fff;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 12px 16px;
}

.curve-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 8px;
}

.curve-svg-wrapper {
  display: flex;
  flex-direction: column;
}

.curve-svg {
  width: 100%;
  height: 100px;
  background: #fdfdfd;
}

.curve-axis-labels {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}

.empty-curve-hint {
  padding: 20px;
  text-align: center;
  color: #c0c4cc;
  font-size: 12px;
}
</style>
