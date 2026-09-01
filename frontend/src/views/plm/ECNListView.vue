<template>
  <div class="ecn-page">
    <el-card shadow="never" class="search-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="变更单号/主题">
          <el-input v-model="searchForm.keyword" placeholder="搜索单号、主题、申请人" clearable @keyup.enter="fetchECNs" />
        </el-form-item>
        <el-form-item label="变更类型">
          <el-select v-model="searchForm.change_type" placeholder="全部类型" clearable style="width: 140px;">
            <el-option label="设计改版 (DESIGN)" value="DESIGN" />
            <el-option label="工艺变更 (PROCESS)" value="PROCESS" />
            <el-option label="质量纠错 (QUALITY)" value="QUALITY" />
            <el-option label="降本优化 (COST)" value="COST" />
            <el-option label="替代料变更 (SUBSTITUTE)" value="SUBSTITUTE" />
          </el-select>
        </el-form-item>
        <el-form-item label="紧急程度">
          <el-select v-model="searchForm.urgency_level" placeholder="全部" clearable style="width: 120px;">
            <el-option label="普通 (NORMAL)" value="NORMAL" />
            <el-option label="紧急 (URGENT)" value="URGENT" />
            <el-option label="特急 (CRITICAL)" value="CRITICAL" />
          </el-select>
        </el-form-item>
        <el-form-item label="流程状态">
          <el-select v-model="searchForm.status" placeholder="全部状态" clearable style="width: 140px;">
            <el-option label="1. 申请草稿" value="DRAFT" />
            <el-option label="2. 签审审批中" value="IN_REVIEW" />
            <el-option label="3. 改版执行中" value="EXECUTING" />
            <el-option label="4. 已生效闭环" value="EFFECTIVE" />
            <el-option label="已驳回" value="REJECTED" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchECNs">
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button type="success" @click="openAddDialog">
            <el-icon><Plus /></el-icon> 发起工程变更 (ECN)
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="table-header-box">
          <div class="title">
            <el-icon><Tickets /></el-icon>
            <span>工程变更管理 (Teamcenter CMII 4步闭环: 申请 → 审批 → 执行 → 生效)</span>
          </div>
          <el-tag type="warning" effect="plain">
            受控通道 · 影响对象关联 · 实体原子改版 · 终验批量发布
          </el-tag>
        </div>
      </template>

      <el-table :data="ecnList" v-loading="loading" stripe border style="width: 100%;">
        <el-table-column prop="ecn_no" label="工程变更单号" min-width="160" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.ecn_no }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="title" label="变更主题" min-width="220" show-overflow-tooltip />
        <el-table-column prop="status" label="流程阶段" width="130" align="center">
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)" effect="dark">
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="urgency_level" label="紧急度" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="getUrgencyTag(row.urgency_level)" effect="plain">
              {{ getUrgencyName(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="change_type" label="变更类型" width="120" align="center">
          <template #default="{ row }">
            <el-tag effect="light">
              {{ getTypeName(row.change_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="受影响对象" width="130" align="center">
          <template #default="{ row }">
            <el-badge :value="row.affected_items ? row.affected_items.length : 0" type="primary">
              <el-button link type="primary" size="small" @click="openWorkflowDrawer(row)">
                查看清单
              </el-button>
            </el-badge>
          </template>
        </el-table-column>
        <el-table-column prop="applicant_name" label="申请人" width="110" align="center" />
        <el-table-column prop="reviewer_name" label="审批人" width="110" align="center">
          <template #default="{ row }">
            {{ row.reviewer_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="申请时间" width="160" align="center">
          <template #default="{ row }">
            {{ formatTime(row.apply_time || row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openWorkflowDrawer(row)">
              <el-icon><Operation /></el-icon> 流程工作台
            </el-button>
            <el-button v-if="row.status === 'DRAFT' || row.status === 'REJECTED'" link type="success" size="small" @click="handleSubmitECN(row)">
              <el-icon><Promotion /></el-icon> 提交
            </el-button>
            <el-button v-if="row.status === 'IN_REVIEW'" link type="warning" size="small" @click="openReviewDialog(row)">
              <el-icon><Stamp /></el-icon> 审批
            </el-button>
            <el-button v-if="row.status === 'EXECUTING'" link type="success" size="small" @click="openWorkflowDrawer(row)">
              <el-icon><CircleCheck /></el-icon> 改版/生效
            </el-button>
            <el-button v-if="row.status === 'DRAFT' || row.status === 'REJECTED'" link type="primary" size="small" @click="openEditDialog(row)">
              编辑
            </el-button>
            <el-button v-if="row.status === 'DRAFT' || row.status === 'REJECTED'" link type="danger" size="small" @click="handleDelete(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-box">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="fetchECNs"
          @size-change="fetchECNs"
        />
      </div>
    </el-card>

    <!-- 发起/编辑工程变更单 (ECN) 弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? `编辑工程变更单 [${formData.ecn_no}]` : '第一步: 申请编制工程变更单 (ECN)'"
      width="820px"
      destroy-on-close
    >
      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item label="变更主题" prop="title">
              <el-input v-model="formData.title" placeholder="简述本次工程变更的核心目的" />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item label="变更单号" prop="ecn_no">
              <el-input v-model="formData.ecn_no" placeholder="留空则系统自动编号" :disabled="isEdit" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="变更类型" prop="change_type">
              <el-select v-model="formData.change_type" style="width: 100%;">
                <el-option label="设计改版 (DESIGN)" value="DESIGN" />
                <el-option label="工艺变更 (PROCESS)" value="PROCESS" />
                <el-option label="质量纠错 (QUALITY)" value="QUALITY" />
                <el-option label="降本优化 (COST)" value="COST" />
                <el-option label="替代料变更 (SUBSTITUTE)" value="SUBSTITUTE" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="紧急程度" prop="urgency_level">
              <el-select v-model="formData.urgency_level" style="width: 100%;">
                <el-option label="普通变更 (NORMAL)" value="NORMAL" />
                <el-option label="紧急变更 (URGENT)" value="URGENT" />
                <el-option label="特急/停线级 (CRITICAL)" value="CRITICAL" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="变更原因" prop="change_reason">
          <el-input
            v-model="formData.change_reason"
            type="textarea"
            :rows="3"
            placeholder="详细阐述变更背景、问题现象、技术原因与拟解决方案"
          />
        </el-form-item>

        <el-divider content-position="left">
          受影响对象清单 (Affected Objects: 关联需改版的物料 / BOM / 图文档)
        </el-divider>

        <div style="margin-bottom: 12px; display: flex; gap: 10px;">
          <el-button type="primary" size="small" plain @click="openCandidateSelector('MATERIAL')">
            <el-icon><Plus /></el-icon> 关联受影响物料 (Item)
          </el-button>
          <el-button type="success" size="small" plain @click="openCandidateSelector('DOCUMENT')">
            <el-icon><Plus /></el-icon> 关联受影响图文档 (Document)
          </el-button>
          <el-button type="warning" size="small" plain @click="openCandidateSelector('BOM')">
            <el-icon><Plus /></el-icon> 关联受影响装配 BOM
          </el-button>
        </div>

        <el-table :data="formData.affected_items" border stripe size="small" style="width: 100%;">
          <el-table-column prop="object_type" label="类型" width="90" align="center">
            <template #default="{ row }">
              <el-tag size="small" :type="getObjectTag(row.object_type)">
                {{ getObjectName(row.object_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="object_code" label="对象编码" min-width="130" />
          <el-table-column prop="object_name" label="对象名称" min-width="140" show-overflow-tooltip />
          <el-table-column prop="before_revision" label="当前基准" width="80" align="center">
            <template #default="{ row }">
              <el-tag size="small" type="info">{{ row.before_revision || '-' }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="after_revision" label="目标版本" width="100" align="center">
            <template #default="{ row }">
              <el-input v-model="row.after_revision" size="small" placeholder="Rev B" />
            </template>
          </el-table-column>
          <el-table-column prop="change_action" label="变更动作" width="110" align="center">
            <template #default="{ row }">
              <el-select v-model="row.change_action" size="small">
                <el-option label="改版升级" value="REVISE_UPGRADE" />
                <el-option label="替换" value="REPLACE" />
                <el-option label="废弃" value="OBSOLETE" />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column prop="change_desc" label="变更说明" min-width="140">
            <template #default="{ row }">
              <el-input v-model="row.change_desc" size="small" placeholder="改版要点" />
            </template>
          </el-table-column>
          <el-table-column label="操作" width="65" align="center">
            <template #default="{ $index }">
              <el-button link type="danger" size="small" @click="formData.affected_items.splice($index, 1)">
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-form-item label="实施备注" prop="notes" style="margin-top: 16px;">
          <el-input v-model="formData.notes" placeholder="对实施周期、生产切换时间的备注要求" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存草稿</el-button>
      </template>
    </el-dialog>

    <!-- 受影响源对象候选选择器弹窗 -->
    <el-dialog
      v-model="candidateDialogVisible"
      :title="`选择关联受影响的 [${getObjectName(currentSelectType)}]`"
      width="680px"
      destroy-on-close
    >
      <div style="margin-bottom: 12px; display: flex; gap: 10px;">
        <el-input
          v-model="candidateKeyword"
          placeholder="搜索编码、名称"
          clearable
          style="width: 300px;"
          @keyup.enter="fetchCandidateObjects"
        />
        <el-button type="primary" @click="fetchCandidateObjects">
          <el-icon><Search /></el-icon> 搜索
        </el-button>
      </div>

      <el-table
        :data="candidateList"
        v-loading="candidateLoading"
        border
        stripe
        height="320px"
        @selection-change="handleCandidateSelectionChange"
      >
        <el-table-column type="selection" width="45" align="center" />
        <el-table-column prop="object_code" label="对象编码" min-width="140" />
        <el-table-column prop="object_name" label="对象名称" min-width="160" show-overflow-tooltip />
        <el-table-column prop="current_revision" label="当前版本" width="90" align="center">
          <template #default="{ row }">
            <el-tag size="small" type="success">{{ row.current_revision || 'A' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lifecycle_state" label="当前状态" width="100" align="center">
          <template #default="{ row }">
            <el-tag size="small">{{ row.lifecycle_state }}</el-tag>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="candidateDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCandidateSelection">确认添加</el-button>
      </template>
    </el-dialog>

    <!-- 审批弹窗 -->
    <el-dialog
      v-model="reviewDialogVisible"
      :title="`第二步: 审核工程变更单 — [${currentReviewECN?.ecn_no}]`"
      width="540px"
      destroy-on-close
    >
      <el-alert
        title="技术审核：请总工程师或技术主管对变更原因、影响范围及改版方案进行签审评估。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="90px">
        <el-form-item label="审核决定">
          <el-radio-group v-model="reviewForm.approved">
            <el-radio :label="true">批准通过 (进入执行阶段)</el-radio>
            <el-radio :label="false">驳回修改</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审批意见" required>
          <el-input
            v-model="reviewForm.review_opinion"
            type="textarea"
            :rows="3"
            placeholder="请填写审核意见、技术注意事项及指令"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="reviewing" @click="submitReview">确认提交审核</el-button>
      </template>
    </el-dialog>

    <!-- ECN 四步流程工作台抽屉 -->
    <el-drawer
      v-model="workflowDrawerVisible"
      :title="`工程变更全生命周期工作台 — [${activeECN?.ecn_no}]`"
      size="700px"
      destroy-on-close
    >
      <div v-if="activeECN" class="workflow-drawer-content">
        <!-- 步骤条 -->
        <el-steps :active="getStepIndex(activeECN.status)" finish-status="success" align-center class="ecn-steps">
          <el-step title="1. 申请编制" description="填写变更/选定对象" />
          <el-step title="2. 技术签审" description="总工/主管审批" />
          <el-step title="3. 改版执行" description="新版实体派生与修改" />
          <el-step title="4. 终验生效" description="批量发布锁定" />
        </el-steps>

        <!-- 基本概况卡片 -->
        <el-card shadow="never" class="section-card">
          <template #header>
            <div class="card-title"><el-icon><Document /></el-icon> 变更基本信息</div>
          </template>
          <div class="meta-grid">
            <div class="meta-item"><span class="label">变更主题:</span> {{ activeECN.title }}</div>
            <div class="meta-item"><span class="label">变更类型:</span> {{ getTypeName(activeECN.change_type) }}</div>
            <div class="meta-item"><span class="label">紧急程度:</span> {{ getUrgencyName(activeECN.urgency_level) }}</div>
            <div class="meta-item"><span class="label">申请人员:</span> {{ activeECN.applicant_name }}</div>
            <div class="meta-item"><span class="label">申请时间:</span> {{ formatTime(activeECN.apply_time) }}</div>
            <div class="meta-item"><span class="label">审核人员:</span> {{ activeECN.reviewer_name || '待审核' }}</div>
          </div>
          <div class="reason-box">
            <span class="label">变更原因:</span> {{ activeECN.change_reason }}
          </div>
          <div v-if="activeECN.review_opinion" class="reason-box review-box">
            <span class="label">审批意见:</span> {{ activeECN.review_opinion }} ({{ formatTime(activeECN.review_time) }})
          </div>
        </el-card>

        <!-- 改版执行任务与受影响清单卡片 -->
        <el-card shadow="never" class="section-card">
          <template #header>
            <div class="card-header-flex">
              <div class="card-title"><el-icon><Finished /></el-icon> 受影响对象改版执行清单</div>
              <el-tag size="small" type="primary">{{ activeECN.affected_items ? activeECN.affected_items.length : 0 }} 项受控对象</el-tag>
            </div>
          </template>

          <el-table :data="activeECN.affected_items" border stripe size="small">
            <el-table-column prop="object_type" label="类型" width="85" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="getObjectTag(row.object_type)">
                  {{ getObjectName(row.object_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="object_code" label="对象编码" min-width="130" />
            <el-table-column prop="object_name" label="对象名称" min-width="130" show-overflow-tooltip />
            <el-table-column label="版本演进" width="130" align="center">
              <template #default="{ row }">
                <span style="font-weight: bold; color: #909399;">{{ row.before_revision || '-' }}</span>
                <span style="margin: 0 4px; color: #409eff;">➔</span>
                <span style="font-weight: bold; color: #67c23a;">{{ row.after_revision || 'B' }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="execution_status" label="执行状态" width="95" align="center">
              <template #default="{ row }">
                <el-tag size="small" :type="row.execution_status === 'COMPLETED' ? 'success' : 'warning'">
                  {{ row.execution_status === 'COMPLETED' ? '已改版' : '待改版' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column v-if="activeECN.status === 'EXECUTING'" label="操作" width="110" align="center">
              <template #default="{ row }">
                <el-button
                  v-if="row.execution_status !== 'COMPLETED'"
                  type="primary"
                  size="small"
                  @click="handleAutoRevise(row)"
                >
                  一键派生
                </el-button>
                <span v-else style="color: #67c23a; font-size: 12px;">已就绪</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 第四步: 终验生效触发模块 -->
        <el-card v-if="activeECN.status === 'EXECUTING'" shadow="never" class="section-card effective-action-card">
          <div class="effective-action-box">
            <div class="info">
              <div class="action-title">第四步: 终验通过并确认变更生效</div>
              <div class="action-desc">点击生效后，系统将自动批量将本变更单关联的所有新版本（物料、BOM、图文档）原子化发布并锁定（RELEASED）！</div>
            </div>
            <el-button type="success" size="large" :loading="makingEffective" @click="handleMakeEffective">
              <el-icon><CircleCheckFilled /></el-icon> 确认变更生效 (Release & Close)
            </el-button>
          </div>
        </el-card>

        <el-card v-if="activeECN.status === 'EFFECTIVE'" shadow="never" class="section-card success-closed-card">
          <el-result
            icon="success"
            title="工程变更已正式发布生效并闭环"
            :sub-title="`生效时间: ${formatTime(activeECN.effective_time)}。所有新版本实体已锁定并在全厂生产生效！`"
          />
        </el-card>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Tickets,
  Operation,
  Promotion,
  Stamp,
  CircleCheck,
  CircleCheckFilled,
  Document,
  Finished
} from '@element-plus/icons-vue'
import api from '@/api'

const ecnList = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref()

const pagination = ref({
  page: 1,
  size: 20,
  total: 0
})

const searchForm = ref({
  keyword: '',
  change_type: '',
  urgency_level: '',
  status: ''
})

const formData = ref<any>({
  id: null,
  ecn_no: '',
  title: '',
  change_type: 'DESIGN',
  change_reason: '',
  urgency_level: 'NORMAL',
  notes: '',
  affected_items: []
})

const formRules = {
  title: [{ required: true, message: '请输入变更主题', trigger: 'blur' }],
  change_reason: [{ required: true, message: '请输入变更原因', trigger: 'blur' }]
}

// 候选对象选择器
const candidateDialogVisible = ref(false)
const candidateLoading = ref(false)
const currentSelectType = ref('MATERIAL')
const candidateKeyword = ref('')
const candidateList = ref<any[]>([])
const selectedCandidates = ref<any[]>([])

// 审核弹窗
const reviewDialogVisible = ref(false)
const reviewing = ref(false)
const currentReviewECN = ref<any>(null)
const reviewForm = ref({
  approved: true,
  review_opinion: ''
})

// 流程工作台抽屉
const workflowDrawerVisible = ref(false)
const activeECN = ref<any>(null)
const makingEffective = ref(false)

const fetchECNs = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/ecn', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        change_type: searchForm.value.change_type || undefined,
        urgency_level: searchForm.value.urgency_level || undefined,
        status: searchForm.value.status || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    ecnList.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载工程变更列表失败')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.change_type = ''
  searchForm.value.urgency_level = ''
  searchForm.value.status = ''
  pagination.value.page = 1
  fetchECNs()
}

const getStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    IN_REVIEW: 'primary',
    EXECUTING: 'warning',
    EFFECTIVE: 'success',
    REJECTED: 'danger'
  }
  return map[status] || 'info'
}

const getStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '1. 申请编制',
    IN_REVIEW: '2. 签审审批中',
    EXECUTING: '3. 改版执行中',
    EFFECTIVE: '4. 已生效闭环',
    REJECTED: '审批驳回'
  }
  return map[status] || status
}

const getUrgencyTag = (u: string) => {
  const map: Record<string, string> = {
    NORMAL: 'info',
    URGENT: 'warning',
    CRITICAL: 'danger'
  }
  return map[u] || 'info'
}

const getUrgencyName = (u: string) => {
  const map: Record<string, string> = {
    NORMAL: '普通',
    URGENT: '紧急',
    CRITICAL: '特急'
  }
  return map[u] || u
}

const getTypeName = (t: string) => {
  const map: Record<string, string> = {
    DESIGN: '设计改版',
    PROCESS: '工艺变更',
    QUALITY: '质量纠错',
    COST: '降本优化',
    SUBSTITUTE: '替代料变更'
  }
  return map[t] || t
}

const getObjectTag = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: 'primary',
    DOCUMENT: 'success',
    BOM: 'warning'
  }
  return map[type] || 'info'
}

const getObjectName = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: '物料 Item',
    DOCUMENT: '图文档 Doc',
    BOM: '装配 BOM'
  }
  return map[type] || type
}

const getStepIndex = (status: string) => {
  switch (status) {
    case 'DRAFT': return 0
    case 'IN_REVIEW': return 1
    case 'EXECUTING': return 2
    case 'EFFECTIVE': return 4
    default: return 0
  }
}

const formatTime = (timeStr: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
}

const openAddDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    ecn_no: '',
    title: '',
    change_type: 'DESIGN',
    change_reason: '',
    urgency_level: 'NORMAL',
    notes: '',
    affected_items: []
  }
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  formData.value = JSON.parse(JSON.stringify(row))
  dialogVisible.value = true
}

const openCandidateSelector = (type: string) => {
  currentSelectType.value = type
  candidateKeyword.value = ''
  candidateDialogVisible.value = true
  fetchCandidateObjects()
}

const fetchCandidateObjects = async () => {
  candidateLoading.value = true
  try {
    const res: any = await api.get('/ecn/candidates', {
      params: {
        object_type: currentSelectType.value,
        keyword: candidateKeyword.value || undefined
      }
    })
    candidateList.value = res || []
  } catch (e) {
    ElMessage.error('加载候选对象失败')
  } finally {
    candidateLoading.value = false
  }
}

const handleCandidateSelectionChange = (selection: any[]) => {
  selectedCandidates.value = selection
}

const confirmCandidateSelection = () => {
  for (const cand of selectedCandidates.value) {
    const exists = formData.value.affected_items.some(
      (item: any) => item.object_type === cand.object_type && item.object_id === cand.object_id
    )
    if (!exists) {
      const currRev = cand.current_revision || 'A'
      let nextRev = 'B'
      if (currRev.length === 1 && currRev >= 'A' && currRev < 'Z') {
        nextRev = String.fromCharCode(currRev.charCodeAt(0) + 1)
      } else if (currRev.startsWith('V')) {
        const num = parseFloat(currRev.replace('V', ''))
        nextRev = `V${(num + 1).toFixed(1)}`
      } else {
        nextRev = `${currRev}.1`
      }

      formData.value.affected_items.push({
        object_type: cand.object_type,
        object_id: cand.object_id,
        object_code: cand.object_code,
        object_name: cand.object_name,
        before_revision: cand.current_revision,
        before_revision_id: cand.current_revision_id,
        after_revision: nextRev,
        change_action: 'REVISE_UPGRADE',
        change_desc: ''
      })
    }
  }
  candidateDialogVisible.value = false
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        if (isEdit.value) {
          await api.put(`/ecn/${formData.value.id}`, formData.value)
          ElMessage.success('工程变更单更新成功')
        } else {
          await api.post('/ecn', formData.value)
          ElMessage.success('工程变更单申请编制成功')
        }
        dialogVisible.value = false
        fetchECNs()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        saving.value = false
      }
    }
  })
}

// 提交审核
const handleSubmitECN = (row: any) => {
  ElMessageBox.confirm(`确认将变更单 [${row.ecn_no}] 提交进入技术签审阶段吗？`, '提交签审确认', {
    confirmButtonText: '确定提交',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.post(`/ecn/${row.id}/submit`, {})
      ElMessage.success('已成功提交审核！')
      fetchECNs()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '提交失败')
    }
  })
}

// 打开审批弹窗
const openReviewDialog = (row: any) => {
  currentReviewECN.value = row
  reviewForm.value = {
    approved: true,
    review_opinion: '经技术评估，变更原因合理，批准进入改版执行。'
  }
  reviewDialogVisible.value = true
}

const submitReview = async () => {
  if (!reviewForm.value.review_opinion) {
    ElMessage.warning('请填写审批意见')
    return
  }
  reviewing.value = true
  try {
    await api.post(`/ecn/${currentReviewECN.value.id}/review`, reviewForm.value)
    ElMessage.success('审核处理完成！')
    reviewDialogVisible.value = false
    fetchECNs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '审核失败')
  } finally {
    reviewing.value = false
  }
}

// 打开流程工作台抽屉
const openWorkflowDrawer = async (row: any) => {
  try {
    const res: any = await api.get(`/ecn/${row.id}`)
    activeECN.value = res || row
    workflowDrawerVisible.value = true
  } catch (e) {
    activeECN.value = row
    workflowDrawerVisible.value = true
  }
}

// 一键改版派生 (Auto Revise)
const handleAutoRevise = async (item: any) => {
  try {
    const res: any = await api.post(`/ecn/${activeECN.value.id}/affected-items/${item.id}/auto-revise`, {})
    ElMessage.success(`已为 [${item.object_name}] 成功派生新版本草稿！`)
    activeECN.value = res
    fetchECNs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '派生失败')
  }
}

// 终验生效
const handleMakeEffective = () => {
  ElMessageBox.confirm(
    `确认本工程变更单 [${activeECN.value.ecn_no}] 终验通过并发布生效吗？\n生效后，所有受影响新版物料、BOM 与图纸将自动批量发布锁定并在全厂执行！`,
    '变更生效确认 (Release & Make Effective)',
    {
      confirmButtonText: '确认正式生效',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    makingEffective.value = true
    try {
      const res: any = await api.post(`/ecn/${activeECN.value.id}/make-effective`, {})
      ElMessage.success('工程变更单已成功生效闭环！')
      activeECN.value = res
      fetchECNs()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '生效操作失败')
    } finally {
      makingEffective.value = false
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要软删除工程变更单 "${row.ecn_no}" 吗？`, '删除提示', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/ecn/${row.id}`)
      ElMessage.success('删除成功')
      fetchECNs()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

onMounted(() => {
  fetchECNs()
})
</script>

<style scoped>
.ecn-page {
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

.table-header-box {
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

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.workflow-drawer-content {
  padding: 0 10px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ecn-steps {
  margin-bottom: 8px;
}

.section-card {
  border-radius: 8px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: #303133;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  font-size: 13px;
  color: #606266;
}

.meta-item .label {
  color: #909399;
  font-weight: 500;
  margin-right: 4px;
}

.reason-box {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed #ebeef5;
  font-size: 13px;
  color: #606266;
  line-height: 1.6;
}

.reason-box .label {
  color: #909399;
  font-weight: 500;
  margin-right: 4px;
}

.review-box {
  background-color: #fdf6ec;
  padding: 8px 12px;
  border-radius: 4px;
  border: 1px solid #faecd8;
  color: #e6a23c;
}

.effective-action-card {
  background-color: #f0f9eb;
  border: 1px solid #e1f3d8;
}

.effective-action-box {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.action-title {
  font-weight: bold;
  color: #67c23a;
  font-size: 15px;
  margin-bottom: 4px;
}

.action-desc {
  font-size: 12px;
  color: #909399;
}

.success-closed-card {
  border: 1px solid #e1f3d8;
}
</style>
