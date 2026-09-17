<template>
  <div class="mrp-run-container">
    <!-- 1. 顶部控制栏与当前计算批次概览 -->
    <el-card
      shadow="never"
      class="control-card"
    >
      <div class="header-action-row">
        <div class="left-tools">
          <div class="title-with-icon">
            <el-icon class="title-icon">
              <Cpu />
            </el-icon>
            <span class="page-title">物料需求计划工作台 (MRP)</span>
          </div>

          <div class="run-selector">
            <span class="select-label">当前运算批次：</span>
            <el-select
              v-model="selectedRunId"
              placeholder="选择 MRP 批次"
              class="run-select"
              @change="handleRunChange"
            >
              <el-option
                v-for="r in runsList"
                :key="r.id"
                :label="`${r.run_no} (${r.status})`"
                :value="r.id"
              >
                <div class="run-option-item">
                  <span>{{ r.run_no }} - {{ r.scope === 'ALL' ? '全厂计算' : r.job_no }}</span>
                  <el-tag
                    size="small"
                    :type="r.status === 'SUCCESS' ? 'success' : 'danger'"
                  >
                    {{ r.status }}
                  </el-tag>
                </div>
              </el-option>
            </el-select>
          </div>

          <el-button
            type="primary"
            @click="openRunDialog"
          >
            <el-icon><VideoPlay /></el-icon> 发起 MRP 计算
          </el-button>
        </div>

        <div class="right-tools">
          <el-button
            type="success"
            :disabled="selectedSuggestions.length === 0"
            @click="handleBatchConvert"
          >
            <el-icon><Tickets /></el-icon> 批量转业务单据 ({{ selectedSuggestions.length }})
          </el-button>

          <el-button
            type="info"
            plain
            @click="historyDrawerVisible = true"
          >
            <el-icon><Clock /></el-icon> 批次运算历史
          </el-button>

          <el-button
            circle
            title="刷新数据"
            @click="refreshCurrentRun"
          >
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 批次运行指标看板 -->
      <div
        v-if="currentRun"
        class="run-summary-banner"
      >
        <div class="summary-chip">
          <span class="chip-label">批次流水号：</span>
          <span class="chip-value">{{ currentRun.run_no }}</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">运算范围：</span>
          <el-tag size="small">
            {{ currentRun.scope === 'ALL' ? '全网订单展开' : `专用作业号: ${currentRun.job_no}` }}
          </el-tag>
        </div>
        <div class="summary-chip">
          <span class="chip-label">输入源 (MPS/订单)：</span>
          <span class="chip-value">{{ currentRun.mps_version_no || '销售交付计划行直驱' }}</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">产生建议总量：</span>
          <span class="chip-value highlight">{{ currentRun.total_suggestions }} 条</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">计算耗时：</span>
          <span class="chip-value">{{ currentRun.duration_ms }} ms</span>
        </div>
        <div class="summary-chip">
          <span class="chip-label">运算操作人：</span>
          <span class="chip-value">{{ currentRun.created_by_name || '计划算法引擎' }} ({{ formatTime(currentRun.created_at) }})</span>
        </div>
      </div>
    </el-card>

    <!-- 2. 计划建议明细与分类 Tab -->
    <el-card
      v-loading="loadingSuggestions"
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="card-header-bar">
          <el-tabs
            v-model="activeTab"
            class="suggestion-tabs"
            @tab-change="handleTabChange"
          >
            <el-tab-pane
              name="ALL"
              label="全部建议"
            />
            <el-tab-pane
              name="PRD"
              label="🛠 自制工单建议 (PRD)"
            />
            <el-tab-pane
              name="PUR"
              label="🛒 外购采购建议 (PUR)"
            />
            <el-tab-pane
              name="SUB"
              label="⚙️ 外协机加建议 (SUB)"
            />
          </el-tabs>

          <div class="filter-box">
            <el-input
              v-model="keywordSearch"
              placeholder="搜索物料/作业号/图号..."
              clearable
              prefix-icon="Search"
              style="width: 220px;"
            />
          </div>
        </div>
      </template>

      <!-- 计划建议列表表格 -->
      <el-table
        ref="tableRef"
        :data="filteredSuggestions"
        stripe
        border
        style="width: 100%;"
        @selection-change="handleSelectionChange"
      >
        <el-table-column
          type="selection"
          width="48"
          align="center"
          :selectable="canSelectSuggestion"
        />

        <el-table-column
          prop="suggestion_type"
          label="建议类型"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="getSuggestionTagType(row.suggestion_type)"
            >
              {{ getSuggestionTypeLabel(row.suggestion_type) }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="job_no"
          label="非标作业号"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <span
              v-if="row.job_no"
              class="job-no-cell"
            >{{ row.job_no }}</span>
            <span
              v-else
              style="color: #94a3b8; font-size: 12px;"
            >通用公共件</span>
          </template>
        </el-table-column>

        <el-table-column
          label="建议物料"
          min-width="190"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div class="material-cell">
              <span class="mat-name">{{ row.material_name }}</span>
              <span class="mat-code">{{ row.material_code }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="低层码(LLC)"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
              effect="plain"
            >
              Level {{ row.bom_level }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="suggested_start_date"
          label="建议开工/下单日"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <span class="date-text">{{ row.suggested_start_date }}</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="suggested_due_date"
          label="建议完工/到货日"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <span class="date-text highlight-due">{{ row.suggested_due_date }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="净需求量"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <span class="net-qty">{{ row.net_qty }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="建议批量"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <span class="sug-qty">{{ row.suggested_qty }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="建议状态"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              :type="row.status === 'CONVERTED' ? 'success' : 'info'"
            >
              {{ row.status === 'CONVERTED' ? '已转单' : '待确认' }}
            </el-tag>
            <div
              v-if="row.converted_doc_no"
              class="converted-doc-link"
            >
              {{ row.converted_to }}: {{ row.converted_doc_no }}
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="锁定与冲突"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <div class="lock-col">
              <el-tooltip
                :content="row.is_firmed ? '已人工锁定：重排计算将保护不被系统覆盖' : '未锁定：允许重新计算覆盖'"
                placement="top"
              >
                <el-switch
                  :model-value="row.is_firmed"
                  size="small"
                  active-color="#13ce66"
                  @change="(val: boolean) => toggleFirmSuggestion(row, val)"
                />
              </el-tooltip>
              <el-tag
                v-if="row.conflict_flag"
                size="small"
                type="danger"
                effect="dark"
                class="conflict-badge"
              >
                重排冲突
              </el-tag>
            </div>
          </template>
        </el-table-column>

        <!-- 操作列：Pegging 溯源 -->
        <el-table-column
          label="溯源追溯"
          width="110"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openPeggingDrawer(row)"
            >
              <el-icon><Share /></el-icon> Pegging 树
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 3. 发起 MRP 计算对话框 -->
    <el-dialog
      v-model="runDialogVisible"
      title="发起 MRP 物料需求计划运算"
      width="520px"
      destroy-on-close
    >
      <div class="calc-tip-box">
        <el-icon><InfoFilled /></el-icon>
        <span>MRP 计算将自顶向下遍历受控 MBOM 家族谱系，扣减可用库存与在途量，考虑成品提前期及损耗率倒排生产/采购交期。</span>
      </div>

      <el-form
        ref="runFormRef"
        :model="runForm"
        label-width="120px"
      >
        <el-form-item label="建议批次号">
          <el-input
            v-model="runForm.run_no"
            disabled
          />
        </el-form-item>

        <el-form-item
          label="运算模式"
          required
        >
          <el-radio-group v-model="runForm.scope">
            <el-radio value="ALL">
              全网全量计算 (依据有效MPS)
            </el-radio>
            <el-radio value="JOB">
              单作业号独立排查
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          v-if="runForm.scope === 'ALL'"
          label="基准 MPS 版本"
        >
          <el-select
            v-model="runForm.mps_version_id"
            placeholder="选择主生产计划版本（可选）"
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="v in mpsVersionOptions"
              :key="v.id"
              :label="`${v.version_no} (${v.status})`"
              :value="v.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          v-if="runForm.scope === 'JOB'"
          label="非标作业号"
          required
        >
          <el-input
            v-model="runForm.job_no"
            placeholder="如：T26012 或 P26012"
          />
        </el-form-item>

        <el-form-item label="计算说明">
          <el-input
            v-model="runForm.notes"
            type="textarea"
            :rows="2"
            placeholder="说明本次 MRP 运算原因或急件处理说明"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="runDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="runningMrp"
          @click="submitRunMrp"
        >
          开始运算
        </el-button>
      </template>
    </el-dialog>

    <!-- 4. Pegging 需用溯源抽屉 -->
    <el-drawer
      v-model="peggingDrawerVisible"
      title="物料需求向上追溯 (Pegging Tree)"
      size="55%"
      destroy-on-close
    >
      <div
        v-if="currentPeggingSuggestion"
        class="pegging-container"
      >
        <div class="pegging-header-card">
          <div class="item-title">
            <span class="tag-title">当前追溯零件：</span>
            <span class="tag-name">{{ currentPeggingSuggestion.material_name }}</span>
            <span class="tag-code">({{ currentPeggingSuggestion.material_code }})</span>
          </div>
          <div class="item-meta-row">
            <span>作业号：<strong>{{ currentPeggingSuggestion.job_no || '公共' }}</strong></span>
            <span>建议量：<strong>{{ currentPeggingSuggestion.suggested_qty }}</strong></span>
            <span>需用日：<strong>{{ currentPeggingSuggestion.suggested_due_date }}</strong></span>
          </div>
        </div>

        <div class="pegging-tree-wrapper">
          <div class="tree-title">
            <el-icon><Share /></el-icon> 需用链源头（直溯顶层销售合同装备）
          </div>

          <el-timeline style="margin-top: 16px;">
            <el-timeline-item
              v-for="(node, index) in peggingTreeNodes"
              :key="index"
              type="primary"
              size="large"
            >
              <div class="pegging-node-box">
                <div class="node-title">
                  <span class="node-level">层级 {{ node.level }}: {{ node.material_name }}</span>
                  <el-tag size="small">
                    {{ node.material_code }}
                  </el-tag>
                </div>
                <div class="node-desc">
                  <span>服务上级作业号: <strong>{{ node.job_no || '-' }}</strong></span>
                  <span style="margin-left: 15px;">承诺交期: <strong>{{ node.need_date || '-' }}</strong></span>
                </div>
                <div
                  v-if="node.customer_name"
                  class="node-contract"
                >
                  <span>客户单位: {{ node.customer_name }}</span>
                </div>
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </div>
    </el-drawer>

    <!-- 5. 批次历史列表抽屉 -->
    <el-drawer
      v-model="historyDrawerVisible"
      title="MRP 批次计算历史台账"
      size="60%"
      destroy-on-close
    >
      <el-table
        :data="runsList"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="run_no"
          label="批次号"
          width="160"
        />
        <el-table-column
          prop="scope"
          label="范围"
          width="90"
          align="center"
        />
        <el-table-column
          prop="job_no"
          label="作业号"
          width="110"
          align="center"
        />
        <el-table-column
          prop="total_suggestions"
          label="生成建议数"
          width="110"
          align="center"
        />
        <el-table-column
          prop="duration_ms"
          label="运算耗时"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            {{ row.duration_ms }} ms
          </template>
        </el-table-column>
        <el-table-column
          prop="created_at"
          label="计算时间"
          min-width="160"
        >
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="switchRun(row)"
            >
              载入查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Cpu,
  VideoPlay,
  Tickets,
  Clock,
  Refresh,
  Share,
  InfoFilled
} from '@element-plus/icons-vue'
import api from '@/api'

// 批次数据状态
const runsList = ref<any[]>([])
const selectedRunId = ref<number | null>(null)
const currentRun = ref<any>(null)
const suggestions = ref<any[]>([])
const loadingSuggestions = ref(false)

// Tab 与搜索过滤
const activeTab = ref('ALL')
const keywordSearch = ref('')
const selectedSuggestions = ref<any[]>([])

// 发起计算表单
const runDialogVisible = ref(false)
const runningMrp = ref(false)
const mpsVersionOptions = ref<any[]>([])
const runForm = reactive({
  run_no: '',
  scope: 'ALL',
  mps_version_id: null as number | null,
  job_no: '',
  notes: ''
})

// Pegging 抽屉
const peggingDrawerVisible = ref(false)
const currentPeggingSuggestion = ref<any>(null)
const peggingTreeNodes = ref<any[]>([])

// 历史抽屉
const historyDrawerVisible = ref(false)

// 标签与类型转换
const getSuggestionTypeLabel = (t: string) => {
  switch (t) {
    case 'PRD': return '自制工单'
    case 'PUR': return '外购采购'
    case 'SUB': return '外协委外'
    default: return t
  }
}

const getSuggestionTagType = (t: string) => {
  switch (t) {
    case 'PRD': return 'primary'
    case 'PUR': return 'success'
    case 'SUB': return 'warning'
    default: return 'info'
  }
}

const formatTime = (isoStr?: string) => {
  if (!isoStr) return '-'
  return isoStr.replace('T', ' ').slice(0, 19)
}

// 建议过滤筛选
const filteredSuggestions = computed(() => {
  let list = suggestions.value
  if (activeTab.value !== 'ALL') {
    list = list.filter(item => item.suggestion_type === activeTab.value)
  }
  if (keywordSearch.value.trim()) {
    const kw = keywordSearch.value.trim().toLowerCase()
    list = list.filter(
      item =>
        (item.material_name && item.material_name.toLowerCase().includes(kw)) ||
        (item.material_code && item.material_code.toLowerCase().includes(kw)) ||
        (item.job_no && item.job_no.toLowerCase().includes(kw))
    )
  }
  return list
})

const canSelectSuggestion = (row: any) => {
  return row.status !== 'CONVERTED'
}

const handleSelectionChange = (val: any[]) => {
  selectedSuggestions.value = val
}

const handleTabChange = () => {
  selectedSuggestions.value = []
}

// 1. 获取批次历史
const fetchRuns = async () => {
  try {
    const res: any = await api.get('/mrp/runs')
    runsList.value = res.items || []
    if (runsList.value.length > 0 && !selectedRunId.value) {
      selectedRunId.value = runsList.value[0].id
      currentRun.value = runsList.value[0]
      await fetchSuggestions(runsList.value[0].id)
    }
  } catch (err: any) {
    ElMessage.error(err.message || '获取 MRP 批次列表失败')
  }
}

// 2. 加载某批次的计划建议
const fetchSuggestions = async (runId: number) => {
  loadingSuggestions.value = true
  selectedSuggestions.value = []
  try {
    const res: any = await api.get(`/mrp/runs/${runId}/suggestions`)
    suggestions.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取计划建议列表失败')
  } finally {
    loadingSuggestions.value = false
  }
}

const handleRunChange = (runId: number) => {
  const r = runsList.value.find(x => x.id === runId)
  if (r) {
    currentRun.value = r
    fetchSuggestions(runId)
  }
}

const switchRun = (run: any) => {
  selectedRunId.value = run.id
  currentRun.value = run
  historyDrawerVisible.value = false
  fetchSuggestions(run.id)
}

const refreshCurrentRun = () => {
  if (selectedRunId.value) {
    fetchSuggestions(selectedRunId.value)
  }
}

// 3. 发起运算对话框
const openRunDialog = async () => {
  try {
    const res: any = await api.get('/mrp/runs/next-no')
    runForm.run_no = res.next_run_no
    runForm.scope = 'ALL'
    runForm.job_no = ''
    runForm.notes = ''

    // 加载 MPS 版本供基准勾选
    const mpsRes: any = await api.get('/mps/versions')
    mpsVersionOptions.value = mpsRes.items || []
    if (mpsVersionOptions.value.length > 0) {
      const active = mpsVersionOptions.value.find(x => x.status === 'RELEASED') || mpsVersionOptions.value[0]
      runForm.mps_version_id = active.id
    }

    runDialogVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取初始化参数失败')
  }
}

const submitRunMrp = async () => {
  if (runForm.scope === 'JOB' && !runForm.job_no) {
    ElMessage.warning('请输入指定非标作业号')
    return
  }
  runningMrp.value = true
  try {
    const res: any = await api.post('/mrp/runs', {
      scope: runForm.scope,
      mps_version_id: runForm.scope === 'ALL' ? runForm.mps_version_id : undefined,
      job_no: runForm.scope === 'JOB' ? runForm.job_no : undefined,
      notes: runForm.notes
    })
    ElMessage.success(`MRP 运算成功！共生成 ${res.total_suggestions} 条计划建议，耗时 ${res.duration_ms}ms`)
    runDialogVisible.value = false
    await fetchRuns()
    selectedRunId.value = res.id
    currentRun.value = res
    await fetchSuggestions(res.id)
  } catch (err: any) {
    ElMessage.error(err.message || 'MRP 运算失败')
  } finally {
    runningMrp.value = false
  }
}

// 4. 锁定与解锁建议
const toggleFirmSuggestion = async (row: any, val: boolean) => {
  try {
    await api.put(`/mrp/suggestions/${row.id}/firm`, null, {
      params: { is_firmed: val }
    })
    row.is_firmed = val
    ElMessage.success(val ? '建议已成功锁定保护' : '建议已解锁')
  } catch (err: any) {
    ElMessage.error(err.message || '调整锁定状态失败')
  }
}

// 5. 批量转化单据
const handleBatchConvert = () => {
  if (selectedSuggestions.value.length === 0) return

  // 按类型分别提示
  const prdCount = selectedSuggestions.value.filter(x => x.suggestion_type === 'PRD').length
  const purCount = selectedSuggestions.value.filter(x => x.suggestion_type === 'PUR').length
  const subCount = selectedSuggestions.value.filter(x => x.suggestion_type === 'SUB').length

  ElMessageBox.confirm(
    `当前选中 ${selectedSuggestions.value.length} 条计划建议：\n` +
    `• ${prdCount} 条将批量生成车间制造工单草案 (WorkOrder)\n` +
    `• ${purCount} 条将批量生成采购请购单 (PR)\n` +
    `• ${subCount} 条将生成外协委外单\n是否确认一键批量转单？`,
    '批量转业务单据确认',
    {
      confirmButtonText: '立即转单',
      cancelButtonText: '取消',
      type: 'info'
    }
  ).then(async () => {
    try {
      const ids = selectedSuggestions.value.map(x => x.id)
      const res: any = await api.post('/mrp/suggestions/convert', {
        suggestion_ids: ids
      })
      ElMessage.success(`转单完成：成功生成 ${res.converted_count} 笔下游业务单据！`)
      refreshCurrentRun()
    } catch (err: any) {
      ElMessage.error(err.message || '批量转单失败')
    }
  })
}

// 6. Pegging 溯源抽屉
const openPeggingDrawer = async (row: any) => {
  currentPeggingSuggestion.value = row
  peggingTreeNodes.value = []
  peggingDrawerVisible.value = true

  try {
    const res: any = await api.get(`/mrp/suggestions/${row.id}/pegging`)
    peggingTreeNodes.value = res.pegging_tree || [
      {
        level: 0,
        material_name: row.material_name,
        material_code: row.material_code,
        job_no: row.job_no,
        need_date: row.suggested_due_date,
        customer_name: '销售直投非标装备'
      }
    ]
  } catch (err: any) {
    // 降级构建根节点展示
    peggingTreeNodes.value = [
      {
        level: 0,
        material_name: row.material_name,
        material_code: row.material_code,
        job_no: row.job_no,
        need_date: row.suggested_due_date,
        customer_name: '直属非标成台装备项目'
      }
    ]
  }
}

onMounted(() => {
  fetchRuns()
})
</script>

<style scoped>
.mrp-run-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  padding: 16px;
  background-color: #f1f5f9;
  min-height: calc(100vh - 100px);
}

.control-card {
  border-radius: 8px;
}

.header-action-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.left-tools {
  display: flex;
  align-items: center;
  gap: 16px;
}

.title-with-icon {
  display: flex;
  align-items: center;
  gap: 8px;
}

.title-icon {
  font-size: 20px;
  color: #0284c7;
}

.page-title {
  font-size: 17px;
  font-weight: 700;
  color: #1e293b;
}

.run-selector {
  display: flex;
  align-items: center;
  gap: 6px;
}

.select-label {
  font-size: 13px;
  color: #64748b;
}

.run-select {
  width: 250px;
}

.run-option-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.right-tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.run-summary-banner {
  margin-top: 14px;
  padding: 10px 14px;
  background-color: #f8fafc;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
  align-items: center;
}

.summary-chip {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.chip-label {
  color: #64748b;
}

.chip-value {
  color: #0f172a;
  font-weight: 600;
}

.chip-value.highlight {
  color: #0284c7;
  font-size: 14px;
}

.table-card {
  border-radius: 8px;
}

.card-header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.suggestion-tabs {
  margin-bottom: -10px;
}

.job-no-cell {
  font-weight: 700;
  color: #d97706;
}

.material-cell {
  display: flex;
  flex-direction: column;
}

.mat-name {
  font-weight: 600;
  color: #0f172a;
}

.mat-code {
  font-size: 11px;
  color: #64748b;
}

.date-text {
  font-size: 12px;
  color: #475569;
}

.date-text.highlight-due {
  color: #dc2626;
  font-weight: 600;
}

.net-qty {
  font-weight: 600;
  color: #475569;
}

.sug-qty {
  font-weight: 700;
  color: #0284c7;
}

.converted-doc-link {
  font-size: 11px;
  color: #10b981;
  margin-top: 2px;
}

.lock-col {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
}

.conflict-badge {
  font-size: 10px;
}

.calc-tip-box {
  background-color: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 13px;
  color: #1e40af;
  margin-bottom: 16px;
  display: flex;
  gap: 8px;
  align-items: flex-start;
}

.pegging-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.pegging-header-card {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px 16px;
}

.item-title {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 8px;
}

.tag-title {
  color: #64748b;
  font-size: 13px;
  font-weight: normal;
}

.tag-code {
  font-size: 13px;
  color: #64748b;
  margin-left: 6px;
}

.item-meta-row {
  display: flex;
  gap: 20px;
  font-size: 13px;
  color: #475569;
}

.pegging-tree-wrapper {
  margin-top: 8px;
}

.tree-title {
  font-weight: 700;
  font-size: 14px;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 6px;
}

.pegging-node-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 14px;
}

.node-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  color: #0f172a;
  margin-bottom: 6px;
}

.node-desc {
  font-size: 12px;
  color: #64748b;
}

.node-contract {
  font-size: 12px;
  color: #2563eb;
  margin-top: 4px;
}
</style>
