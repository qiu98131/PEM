<template>
  <div class="document-page">
    <el-card shadow="never" class="search-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="图文档编码/名称">
          <el-input v-model="searchForm.keyword" placeholder="搜索文档编码、图号、图纸名称" clearable @keyup.enter="fetchDocuments" />
        </el-form-item>
        <el-form-item label="文档类型">
          <el-select v-model="searchForm.doc_type" placeholder="全部类型" clearable style="width: 160px;">
            <el-option label="二维工程图 (2D_CAD)" value="2D_CAD" />
            <el-option label="三维数模 (3D_MODEL)" value="3D_MODEL" />
            <el-option label="技术规范书 (TECH_SPEC)" value="TECH_SPEC" />
            <el-option label="压力试验报告 (TEST_REPORT)" value="TEST_REPORT" />
            <el-option label="工艺规程卡 (PROCESS_CARD)" value="PROCESS_CARD" />
          </el-select>
        </el-form-item>
        <el-form-item label="密级受控">
          <el-select v-model="searchForm.security_level" placeholder="全部密级" clearable style="width: 140px;">
            <el-option label="内部公开 (PUBLIC)" value="PUBLIC" />
            <el-option label="内部受控 (INTERNAL)" value="INTERNAL" />
            <el-option label="核心商密 (CONFIDENTIAL)" value="CONFIDENTIAL" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="fetchDocuments">
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button type="success" @click="openAddDialog">
            <el-icon><Plus /></el-icon> 新建图文档主档
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card shadow="never" class="table-card">
      <template #header>
        <div class="table-header-box">
          <div class="title">
            <el-icon><Files /></el-icon>
            <span>图文档一等公民对象管理 (Teamcenter Document Master & Revision)</span>
          </div>
          <el-tag type="primary" effect="plain">
            独立对象主档 · 版本防篡改锁定 · 密级安全管控 · 物料解耦绑定
          </el-tag>
        </div>
      </template>

      <el-table :data="documents" v-loading="loading" stripe border style="width: 100%;">
        <el-table-column prop="doc_code" label="图文档编码" min-width="170" sortable>
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.doc_code }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="doc_name" label="文档 / 图纸名称" min-width="200" show-overflow-tooltip />
        <el-table-column prop="revision" label="工程版本" width="100" align="center">
          <template #default="{ row }">
            <el-tag effect="dark" type="primary" style="font-weight: bold;">
              Rev {{ row.revision || 'A' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="lifecycle_state" label="生命周期状态" width="130" align="center">
          <template #default="{ row }">
            <el-tag :type="getStateTag(row.lifecycle_state)" effect="light">
              {{ getStateName(row.lifecycle_state) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="doc_type" label="文档类型" width="140" align="center">
          <template #default="{ row }">
            <el-tag :type="getTypeTag(row.doc_type)" effect="plain">
              {{ getTypeName(row.doc_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="security_level" label="密级受控" width="120" align="center">
          <template #default="{ row }">
            <el-tag :type="getSecurityTag(row.security_level)" effect="dark">
              {{ getSecurityName(row.security_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="file_name" label="挂载附件图纸" min-width="180" show-overflow-tooltip>
          <template #default="{ row }">
            <div v-if="row.file_path" class="file-link-box">
              <el-icon color="#409eff"><Paperclip /></el-icon>
              <a :href="row.file_path" target="_blank" class="file-link" download>
                {{ row.file_name || '图纸附件文件' }}
              </a>
              <span v-if="row.file_size" style="font-size: 11px; color: #909399; margin-left: 4px;">
                ({{ formatFileSize(row.file_size) }})
              </span>
            </div>
            <span v-else style="color: #c0c4cc;">未挂载物理文件</span>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建/生效时间" width="160" align="center">
          <template #default="{ row }">
            {{ formatTime(row.effective_date || row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" align="center" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="openRevisionsDrawer(row)">
              <el-icon><Clock /></el-icon> 版本链
            </el-button>
            <el-button link type="warning" size="small" @click="openReviseDialog(row)">
              <el-icon><DocumentCopy /></el-icon> 改版 (Revise)
            </el-button>
            <el-button v-if="row.lifecycle_state === 'DRAFT'" link type="success" size="small" @click="handleQuickRelease(row)">
              <el-icon><CircleCheck /></el-icon> 发布
            </el-button>
            <el-button link type="primary" size="small" @click="openEditDialog(row)">
              编辑
            </el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">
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
          @current-change="fetchDocuments"
          @size-change="fetchDocuments"
        />
      </div>
    </el-card>

    <!-- 新建/编辑图文档弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? `编辑图文档主档 [${formData.doc_code}]` : '新建图文档对象主档 (Teamcenter Document)'"
      width="640px"
      destroy-on-close
    >
      <el-alert
        v-if="isEdit && formData.lifecycle_state === 'RELEASED'"
        title="当前图文档版本已发布生效并锁定：物理文件与工程属性禁止原地修改。若需升级图纸文件，请使用【改版 (Revise)】派生新版本！"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <el-form ref="formRef" :model="formData" :rules="formRules" label-width="110px">
        <el-divider content-position="left">图文档对象主档 (Document 身份层)</el-divider>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="文档编码" prop="doc_code">
              <el-input v-model="formData.doc_code" placeholder="如: DOC-DWG-2026-088" :disabled="isEdit" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="文档名称" prop="doc_name">
              <el-input v-model="formData.doc_name" placeholder="如: 70MPa阀块总装二维图" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="文档类型" prop="doc_type">
              <el-select v-model="formData.doc_type" placeholder="请选择" style="width: 100%;">
                <el-option label="二维工程图 (2D_CAD)" value="2D_CAD" />
                <el-option label="三维数模 (3D_MODEL)" value="3D_MODEL" />
                <el-option label="技术规范书 (TECH_SPEC)" value="TECH_SPEC" />
                <el-option label="压力试验报告 (TEST_REPORT)" value="TEST_REPORT" />
                <el-option label="工艺规程卡 (PROCESS_CARD)" value="PROCESS_CARD" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="密级受控" prop="security_level">
              <el-select v-model="formData.security_level" placeholder="请选择" style="width: 100%;">
                <el-option label="内部公开 (PUBLIC)" value="PUBLIC" />
                <el-option label="内部受控 (INTERNAL)" value="INTERNAL" />
                <el-option label="核心商密 (CONFIDENTIAL)" value="CONFIDENTIAL" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">
          {{ isEdit ? `版本与挂载文件 (Rev ${formData.revision || 'A'})` : '首发版本图纸上传 (自动创建 Rev A)' }}
        </el-divider>

        <el-form-item label="上传图纸/文件">
          <el-upload
            class="doc-uploader"
            drag
            action="/api/v1/documents/upload"
            :headers="uploadHeaders"
            :show-file-list="false"
            :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
            :on-success="handleUploadSuccess"
            :on-error="handleUploadError"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              将 CAD 图纸/三维模型拖拽到此处，或 <em>点击上传</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                支持 DWG, DXF, STEP, PDF, DOCX, PNG 等工程格式文件（最大 50MB）
              </div>
            </template>
          </el-upload>
          <div v-if="formData.file_name" class="uploaded-badge">
            <el-tag type="success" size="large" effect="plain">
              已挂载文件: {{ formData.file_name }} ({{ formatFileSize(formData.file_size) }})
            </el-tag>
          </div>
        </el-form-item>

        <el-form-item label="改版/技术说明" prop="notes">
          <el-input v-model="formData.notes" type="textarea" placeholder="记录图文档技术说明与版本编制要求" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submitForm">保存</el-button>
      </template>
    </el-dialog>

    <!-- 图文档改版派生 (Revise) 弹窗 -->
    <el-dialog
      v-model="reviseDialogVisible"
      :title="`图文档改版派生 (Revise) — [${currentReviseDoc?.doc_code}]`"
      width="580px"
      destroy-on-close
    >
      <el-alert
        title="基于 Teamcenter 规范：改版派生新图纸版本，原已发布版本不受影响保持可追溯。上传新图纸后可发起签审并发布生效。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form ref="reviseFormRef" :model="reviseForm" :rules="reviseRules" label-width="110px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="新版本号" prop="new_revision">
              <el-input v-model="reviseForm.new_revision" placeholder="如: B, C, V2.0" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="关联ECO单号" prop="change_order_no">
              <el-input v-model="reviseForm.change_order_no" placeholder="如: ECO-2026-009" />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="改版说明" prop="notes">
          <el-input v-model="reviseForm.notes" type="textarea" placeholder="请详细记录本次图纸改版的原因与设计修正要点" />
        </el-form-item>
        <el-form-item label="上传新版文件">
          <el-upload
            class="doc-uploader"
            drag
            action="/api/v1/documents/upload"
            :headers="uploadHeaders"
            :show-file-list="false"
            :on-success="handleReviseUploadSuccess"
          >
            <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
            <div class="el-upload__text">
              点击或拖拽上传新版本图纸文件
            </div>
          </el-upload>
          <div v-if="reviseForm.file_name" class="uploaded-badge">
            <el-tag type="warning" size="large" effect="plain">
              新版文件: {{ reviseForm.file_name }} ({{ formatFileSize(reviseForm.file_size) }})
            </el-tag>
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviseDialogVisible = false">取消</el-button>
        <el-button type="warning" :loading="revising" @click="submitRevise">确认派生新版本</el-button>
      </template>
    </el-dialog>

    <!-- 图文档全生命周期版本链抽屉 -->
    <el-drawer
      v-model="revisionsDrawerVisible"
      :title="`图文档全生命周期版本链 — [${activeHistoryDoc?.doc_code}] ${activeHistoryDoc?.doc_name}`"
      size="620px"
      destroy-on-close
    >
      <div v-loading="revisionsLoading" class="revisions-drawer-content">
        <el-timeline style="padding-top: 10px;">
          <el-timeline-item
            v-for="rev in historyRevisions"
            :key="rev.id"
            :type="rev.is_current ? 'primary' : 'info'"
            :hollow="!rev.is_current"
            :timestamp="rev.effective_date ? `生效时间: ${formatTime(rev.effective_date)}` : `创建时间: ${formatTime(rev.created_at)}`"
            placement="top"
          >
            <el-card shadow="hover" class="rev-card">
              <div class="rev-card-header">
                <div class="rev-title">
                  <el-tag size="large" :type="rev.is_current ? 'primary' : 'info'" effect="dark">
                    Rev {{ rev.revision }}
                  </el-tag>
                  <el-tag :type="getStateTag(rev.lifecycle_state)" style="margin-left: 8px;">
                    {{ getStateName(rev.lifecycle_state) }}
                  </el-tag>
                  <el-tag v-if="rev.is_current" type="success" effect="plain" style="margin-left: 8px;">
                    当前生效
                  </el-tag>
                </div>
                <div v-if="rev.lifecycle_state === 'DRAFT'">
                  <el-button type="success" size="small" @click="handleReleaseFromDrawer(rev)">
                    发布生效
                  </el-button>
                </div>
              </div>

              <div class="rev-meta-grid">
                <div class="meta-item">
                  <span class="label">挂载文件:</span>
                  <a v-if="rev.file_path" :href="rev.file_path" target="_blank" class="file-link" download>
                    {{ rev.file_name }} ({{ formatFileSize(rev.file_size) }})
                  </a>
                  <span v-else>-</span>
                </div>
                <div class="meta-item"><span class="label">ECO变更单:</span> {{ rev.change_order_no || '-' }}</div>
                <div class="meta-item"><span class="label">创建人员:</span> {{ rev.created_by || '张工' }}</div>
              </div>

              <div v-if="rev.notes" class="rev-notes">
                <span class="label">改版说明:</span> {{ rev.notes }}
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Files,
  Clock,
  DocumentCopy,
  CircleCheck,
  Paperclip,
  UploadFilled
} from '@element-plus/icons-vue'
import api from '@/api'

const documents = ref<any[]>([])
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
  doc_type: '',
  security_level: ''
})

const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return token ? { Authorization: 'Bearer ' + token } : {}
})

const formData = ref<any>({
  id: null,
  doc_code: '',
  doc_name: '',
  doc_type: '2D_CAD',
  security_level: 'INTERNAL',
  notes: '',
  file_name: '',
  file_path: '',
  file_size: 0,
  file_ext: '',
  revision: 'A',
  lifecycle_state: 'DRAFT'
})

const formRules = {
  doc_code: [{ required: true, message: '请输入图文档编码', trigger: 'blur' }],
  doc_name: [{ required: true, message: '请输入文档名称', trigger: 'blur' }],
  doc_type: [{ required: true, message: '请选择文档类型', trigger: 'change' }]
}

// 改版相关
const reviseDialogVisible = ref(false)
const revising = ref(false)
const currentReviseDoc = ref<any>(null)
const reviseFormRef = ref()
const reviseForm = ref({
  new_revision: 'B',
  change_order_no: '',
  notes: '',
  file_name: '',
  file_path: '',
  file_size: 0,
  file_ext: ''
})

const reviseRules = {
  new_revision: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// 版本链历史抽屉
const revisionsDrawerVisible = ref(false)
const revisionsLoading = ref(false)
const activeHistoryDoc = ref<any>(null)
const historyRevisions = ref<any[]>([])

const fetchDocuments = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/documents', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        doc_type: searchForm.value.doc_type || undefined,
        security_level: searchForm.value.security_level || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    documents.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e: any) {
    ElMessage.error('加载图文档列表失败')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.doc_type = ''
  searchForm.value.security_level = ''
  pagination.value.page = 1
  fetchDocuments()
}

const getStateTag = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: 'success',
    DRAFT: 'warning',
    IN_REVIEW: 'primary',
    OBSOLETE: 'info'
  }
  return map[state] || 'info'
}

const getStateName = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: '已发布生效',
    DRAFT: '设计草稿',
    IN_REVIEW: '签审中',
    OBSOLETE: '已废弃'
  }
  return map[state] || state || '草稿'
}

const getTypeTag = (type: string) => {
  const map: Record<string, string> = {
    '2D_CAD': 'primary',
    '3D_MODEL': 'success',
    'TECH_SPEC': 'warning',
    'TEST_REPORT': 'danger',
    'PROCESS_CARD': 'info'
  }
  return map[type] || 'info'
}

const getTypeName = (type: string) => {
  const map: Record<string, string> = {
    '2D_CAD': '二维工程图',
    '3D_MODEL': '三维数模',
    'TECH_SPEC': '技术规范书',
    'TEST_REPORT': '压力试验报告',
    'PROCESS_CARD': '工艺规程卡'
  }
  return map[type] || type
}

const getSecurityTag = (sec: string) => {
  const map: Record<string, string> = {
    PUBLIC: 'success',
    INTERNAL: 'primary',
    CONFIDENTIAL: 'danger'
  }
  return map[sec] || 'info'
}

const getSecurityName = (sec: string) => {
  const map: Record<string, string> = {
    PUBLIC: '内部公开',
    INTERNAL: '内部受控',
    CONFIDENTIAL: '核心商密'
  }
  return map[sec] || sec
}

const formatFileSize = (bytes: number) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i]
}

const formatTime = (timeStr: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
}

const handleUploadSuccess = (res: any) => {
  const fileData = res?.data || res
  formData.value.file_name = fileData.file_name
  formData.value.file_path = fileData.file_path
  formData.value.file_size = fileData.file_size
  formData.value.file_ext = fileData.file_ext
  ElMessage.success('图纸文件上传就绪')
}

const handleUploadError = () => {
  ElMessage.error('文件上传失败')
}

const handleReviseUploadSuccess = (res: any) => {
  const fileData = res?.data || res
  reviseForm.value.file_name = fileData.file_name
  reviseForm.value.file_path = fileData.file_path
  reviseForm.value.file_size = fileData.file_size
  reviseForm.value.file_ext = fileData.file_ext
  ElMessage.success('新版图纸文件上传就绪')
}

const openAddDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    doc_code: '',
    doc_name: '',
    doc_type: '2D_CAD',
    security_level: 'INTERNAL',
    notes: '',
    file_name: '',
    file_path: '',
    file_size: 0,
    file_ext: '',
    revision: 'A',
    lifecycle_state: 'DRAFT'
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
          await api.put(`/documents/${formData.value.id}`, formData.value)
          ElMessage.success('图文档主档更新成功')
        } else {
          await api.post('/documents', formData.value)
          ElMessage.success('新建图文档主档及初始版本 Rev A 成功')
        }
        dialogVisible.value = false
        fetchDocuments()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        saving.value = false
      }
    }
  })
}

// 快速发布
const handleQuickRelease = (row: any) => {
  ElMessageBox.confirm(
    `确认发布图文档 [${row.doc_code}] 的当前版本 [Rev ${row.revision || 'A'}] 吗？\n发布后该图纸文件与工程属性将物理锁定不可原地修改！`,
    '图文档发布确认 (Freeze on Release)',
    {
      confirmButtonText: '确定发布生效',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      const revId = row.current_revision_id || (row.current_revision && row.current_revision.id)
      if (!revId) {
        ElMessage.error('无法定位版本ID')
        return
      }
      await api.post(`/documents/${row.id}/revisions/${revId}/release`, {})
      ElMessage.success(`图文档版本 [Rev ${row.revision || 'A'}] 已成功发布生效并锁定！`)
      fetchDocuments()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    }
  })
}

// 改版 (Revise)
const openReviseDialog = (row: any) => {
  currentReviseDoc.value = row
  const currRev = row.revision || 'A'
  let nextRev = 'B'
  if (currRev.length === 1 && currRev >= 'A' && currRev < 'Z') {
    nextRev = String.fromCharCode(currRev.charCodeAt(0) + 1)
  } else {
    nextRev = `${currRev}.1`
  }

  reviseForm.value = {
    new_revision: nextRev,
    change_order_no: `ECO-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
    notes: `基于图纸版本 Rev ${currRev} 派生新版本`,
    file_name: '',
    file_path: '',
    file_size: 0,
    file_ext: ''
  }
  reviseDialogVisible.value = true
}

const submitRevise = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentReviseDoc.value) {
      revising.value = true
      try {
        await api.post(`/documents/${currentReviseDoc.value.id}/revise`, reviseForm.value)
        ElMessage.success(`成功派生新图纸版本 [Rev ${reviseForm.value.new_revision}]！`)
        reviseDialogVisible.value = false
        fetchDocuments()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '改版派生失败')
      } finally {
        revising.value = false
      }
    }
  })
}

// 版本链抽屉
const openRevisionsDrawer = async (row: any) => {
  activeHistoryDoc.value = row
  revisionsDrawerVisible.value = true
  revisionsLoading.value = true
  try {
    const res: any = await api.get(`/documents/${row.id}/revisions`)
    historyRevisions.value = res || []
  } catch (e: any) {
    ElMessage.error('加载版本链失败')
  } finally {
    revisionsLoading.value = false
  }
}

const handleReleaseFromDrawer = async (rev: any) => {
  try {
    await api.post(`/documents/${activeHistoryDoc.value.id}/revisions/${rev.id}/release`, {})
    ElMessage.success(`图文档版本 [Rev ${rev.revision}] 已成功发布生效！`)
    openRevisionsDrawer(activeHistoryDoc.value)
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '发布失败')
  }
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要软删除图文档 "${row.doc_name} (${row.doc_code})" 及其全部历史版本吗？`, '删除提示', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/documents/${row.id}`)
      ElMessage.success('删除成功')
      fetchDocuments()
    } catch (e: any) {
      ElMessage.error('删除失败: ' + (e.response?.data?.detail || e.message))
    }
  })
}

onMounted(() => {
  fetchDocuments()
})
</script>

<style scoped>
.document-page {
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

.file-link-box {
  display: flex;
  align-items: center;
  gap: 4px;
}

.file-link {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
}

.file-link:hover {
  text-decoration: underline;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.revisions-drawer-content {
  padding: 0 10px;
}

.rev-card {
  border-radius: 8px;
  margin-bottom: 8px;
}

.rev-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.rev-title {
  display: flex;
  align-items: center;
}

.rev-meta-grid {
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

.rev-notes {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed #ebeef5;
  font-size: 13px;
  color: #606266;
}

.rev-notes .label {
  color: #909399;
  font-weight: 500;
  margin-right: 4px;
}

.uploaded-badge {
  margin-top: 8px;
}
</style>
