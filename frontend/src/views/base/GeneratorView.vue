<template>
  <div class="codegen-container">
    <!-- 顶部步骤条 -->
    <div class="steps-card">
      <el-steps
        :active="activeStep"
        finish-status="success"
        align-center
      >
        <el-step
          title="选择物理表"
          description="选择要生成代码的数据库表"
          icon="Coin"
        />
        <el-step
          title="基础业务配置"
          description="设置子系统、模块、类名与路由"
          icon="Setting"
        />
        <el-step
          title="字段与控件配置"
          description="配置列表列、查询条件与表单组件"
          icon="Edit"
        />
        <el-step
          title="代码预览与生成"
          description="多文件高亮预览与一键工程注入"
          icon="DocumentChecked"
        />
      </el-steps>
    </div>

    <!-- Step 1: 选择数据表 -->
    <div
      v-show="activeStep === 0"
      class="step-content-card"
    >
      <div class="step-header">
        <div class="header-left">
          <el-input
            v-model="tableSearchKey"
            placeholder="搜索数据库表名或中文注释..."
            prefix-icon="Search"
            clearable
            style="width: 320px"
          />
          <el-button
            type="primary"
            icon="Refresh"
            @click="fetchTables"
          >
            刷新表清单
          </el-button>
        </div>
        <div class="header-right">
          <span
            v-if="selectedTable"
            class="selected-tip"
          >
            已选表：<strong>{{ selectedTable.table_name }}</strong> ({{ selectedTable.table_comment }})
          </span>
          <el-button
            type="primary"
            :disabled="!selectedTable"
            @click="goToStep(1)"
          >
            下一步：基础配置 <el-icon class="el-icon--right">
              <ArrowRight />
            </el-icon>
          </el-button>
        </div>
      </div>

      <el-table
        v-loading="tablesLoading"
        :data="filteredTables"
        highlight-current-row
        border
        stripe
        style="width: 100%"
        @current-change="handleSelectTable"
      >
        <el-table-column
          width="60"
          align="center"
        >
          <template #default="{ row }">
            <el-radio
              :model-value="selectedTable?.table_name"
              :label="row.table_name"
            >
&nbsp;
            </el-radio>
          </template>
        </el-table-column>
        <el-table-column
          prop="table_name"
          label="物理表名 (Table Name)"
          min-width="220"
        >
          <template #default="{ row }">
            <code class="table-name-code">{{ row.table_name }}</code>
          </template>
        </el-table-column>
        <el-table-column
          prop="table_comment"
          label="表描述 / 业务名称"
          min-width="200"
        />
        <el-table-column
          prop="column_count"
          label="物理字段数"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag type="info">
              {{ row.column_count }} 列
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              @click="selectAndNext(row)"
            >
              选择并配置
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Step 2: 基础业务配置 -->
    <div
      v-show="activeStep === 1"
      class="step-content-card"
    >
      <div class="form-wrapper">
        <h3 class="section-title">
          业务模块与架构参数
        </h3>
        <el-form
          ref="baseFormRef"
          :model="configForm"
          :rules="baseFormRules"
          label-width="140px"
          class="base-config-form"
        >
          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item label="当前物理表">
                <el-input
                  :model-value="configForm.table_name"
                  disabled
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                label="所属子系统"
                prop="subsystem"
              >
                <el-select
                  v-model="configForm.subsystem"
                  style="width: 100%"
                  @change="handleSubsystemChange"
                >
                  <el-option
                    label="PLM 研发工程 (plm)"
                    value="plm"
                  />
                  <el-option
                    label="ERP 计划采购 (erp)"
                    value="erp"
                  />
                  <el-option
                    label="MES 车间质检 (mes)"
                    value="mes"
                  />
                  <el-option
                    label="基础平台底座 (base)"
                    value="base"
                  />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item
                label="业务中文名称"
                prop="business_name"
              >
                <el-input
                  v-model="configForm.business_name"
                  placeholder="如：物料分类、供应商档案"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                label="模块名 (Snake)"
                prop="module_name"
              >
                <el-input
                  v-model="configForm.module_name"
                  placeholder="如：material_category"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item
                label="实体类名 (Pascal)"
                prop="class_name"
              >
                <el-input
                  v-model="configForm.class_name"
                  placeholder="如：MaterialCategory"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                label="开发作者"
                prop="author"
              >
                <el-input
                  v-model="configForm.author"
                  placeholder="作者签名"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="24">
            <el-col :span="12">
              <el-form-item
                label="前端/API 路由路径"
                prop="route_path"
              >
                <el-input
                  v-model="configForm.route_path"
                  placeholder="如：/material-categories"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                label="RBAC 权限前缀"
                prop="permission_prefix"
              >
                <el-input
                  v-model="configForm.permission_prefix"
                  placeholder="如：plm:material_category"
                />
              </el-form-item>
            </el-col>
          </el-row>
        </el-form>

        <div class="step-footer">
          <el-button @click="goToStep(0)">
            <el-icon class="el-icon--left">
              <ArrowLeft />
            </el-icon> 上一步
          </el-button>
          <el-button
            type="primary"
            @click="goToStep(2)"
          >
            下一步：配置字段属性 <el-icon class="el-icon--right">
              <ArrowRight />
            </el-icon>
          </el-button>
        </div>
      </div>
    </div>

    <!-- Step 3: 字段与控件配置 -->
    <div
      v-show="activeStep === 2"
      class="step-content-card"
    >
      <div class="step-header">
        <div class="header-left">
          <span class="info-badge">已识别 {{ configForm.columns.length }} 个物理字段（已自动规避软删除等系统审计字段）</span>
        </div>
        <div class="header-right">
          <el-button @click="goToStep(1)">
            <el-icon class="el-icon--left">
              <ArrowLeft />
            </el-icon> 上一步
          </el-button>
          <el-button
            type="primary"
            :loading="previewLoading"
            @click="generateAndPreview"
          >
            下一步：预览与生成代码 <el-icon class="el-icon--right">
              <ArrowRight />
            </el-icon>
          </el-button>
        </div>
      </div>

      <el-table
        :data="configForm.columns"
        border
        stripe
        style="width: 100%"
        max-height="540"
      >
        <el-table-column
          prop="column_name"
          label="字段名称"
          width="150"
          fixed="left"
        >
          <template #default="{ row }">
            <strong class="col-name">{{ row.column_name }}</strong>
            <div class="col-type-tag">
              {{ row.column_type }}
            </div>
          </template>
        </el-table-column>
        <el-table-column
          prop="comment"
          label="字段显示名称 / 标题"
          min-width="160"
        >
          <template #default="{ row }">
            <el-input
              v-model="row.comment"
              placeholder="字段中文名"
              size="small"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="表单录入控件"
          width="170"
        >
          <template #default="{ row }">
            <el-select
              v-model="row.widget_type"
              size="small"
              style="width: 100%"
            >
              <el-option
                label="单行文本框 (input)"
                value="input"
              />
              <el-option
                label="下拉选择框 (select)"
                value="select"
              />
              <el-option
                label="数字输入框 (number)"
                value="input_number"
              />
              <el-option
                label="开关切换 (switch)"
                value="switch"
              />
              <el-option
                label="日期时间选择 (date)"
                value="date_picker"
              />
              <el-option
                label="多行文本域 (textarea)"
                value="textarea"
              />
            </el-select>
          </template>
        </el-table-column>
        <el-table-column
          label="关联数据字典"
          width="160"
        >
          <template #default="{ row }">
            <el-select
              v-if="row.widget_type === 'select'"
              v-model="row.dict_code"
              placeholder="选择绑定字典"
              clearable
              size="small"
              style="width: 100%"
            >
              <el-option
                v-for="d in dictList"
                :key="d.code"
                :label="`${d.name} (${d.code})`"
                :value="d.code"
              />
            </el-select>
            <span
              v-else
              class="text-muted"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          label="列表展示"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-checkbox v-model="row.is_list_display" />
          </template>
        </el-table-column>
        <el-table-column
          label="表单录入"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-checkbox v-model="row.is_form_field" />
          </template>
        </el-table-column>
        <el-table-column
          label="表单必填"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-checkbox
              v-model="row.is_form_required"
              :disabled="!row.is_form_field"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="查询条件"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-checkbox v-model="row.is_query_field" />
          </template>
        </el-table-column>
        <el-table-column
          label="匹配方式"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-select
              v-if="row.is_query_field"
              v-model="row.query_mode"
              size="small"
            >
              <el-option
                label="精确(=)"
                value="eq"
              />
              <el-option
                label="模糊(Like)"
                value="like"
              />
            </el-select>
            <span
              v-else
              class="text-muted"
            >-</span>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Step 4: 代码预览与生成 -->
    <div
      v-show="activeStep === 3"
      class="step-content-card"
    >
      <div class="step-header">
        <div class="header-left">
          <el-radio-group
            v-model="currentPreviewFile"
            size="default"
          >
            <el-radio-button
              v-for="(code, fname) in previewFiles"
              :key="fname"
              :label="fname"
            >
              {{ getFileShortName(fname) }}
            </el-radio-button>
          </el-radio-group>
        </div>
        <div class="header-right">
          <el-button @click="goToStep(2)">
            <el-icon class="el-icon--left">
              <ArrowLeft />
            </el-icon> 上一步
          </el-button>
          <el-button
            type="success"
            icon="Download"
            :loading="downloading"
            @click="handleDownloadZip"
          >
            下载 ZIP 源码包
          </el-button>
          <el-button
            type="primary"
            icon="FolderChecked"
            :loading="applying"
            @click="handleApplyToProject"
          >
            直接写入工程源码
          </el-button>
        </div>
      </div>

      <!-- 代码高亮展示区 -->
      <div class="code-preview-wrapper">
        <div class="code-header">
          <div class="code-path">
            <el-icon><Document /></el-icon>
            <span>目标工程相对路径: <strong>{{ currentPreviewFile }}</strong></span>
          </div>
          <el-button
            type="primary"
            link
            icon="CopyDocument"
            @click="copyCurrentCode"
          >
            复制完整代码
          </el-button>
        </div>
        <pre class="code-block"><code>{{ previewFiles[currentPreviewFile] }}</code></pre>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

const activeStep = ref(0)
const tablesLoading = ref(false)
const previewLoading = ref(false)
const downloading = ref(false)
const applying = ref(false)

const tableSearchKey = ref('')
const rawTables = ref<any[]>([])
const selectedTable = ref<any>(null)
const dictList = ref<any[]>([])

const baseFormRef = ref<FormInstance>()
const configForm = reactive<any>({
  table_name: '',
  subsystem: 'plm',
  module_name: '',
  business_name: '',
  class_name: '',
  author: 'Antigravity',
  route_path: '',
  permission_prefix: '',
  columns: []
})

const baseFormRules: FormRules = {
  subsystem: [{ required: true, message: '请选择所属子系统', trigger: 'change' }],
  business_name: [{ required: true, message: '请输入业务中文名', trigger: 'blur' }],
  module_name: [{ required: true, message: '请输入模块名称', trigger: 'blur' }],
  class_name: [{ required: true, message: '请输入类名', trigger: 'blur' }],
  route_path: [{ required: true, message: '请输入路由路径', trigger: 'blur' }]
}

const previewFiles = ref<Record<string, string>>({})
const currentPreviewFile = ref('')

const filteredTables = computed(() => {
  if (!tableSearchKey.value) return rawTables.value
  const kw = tableSearchKey.value.toLowerCase()
  return rawTables.value.filter(
    (t) => t.table_name.toLowerCase().includes(kw) || (t.table_comment && t.table_comment.toLowerCase().includes(kw))
  )
})

const fetchTables = async () => {
  tablesLoading.value = true
  try {
    const res = await api.get('/codegen/tables')
    rawTables.value = res || []
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取数据表列表失败')
  } finally {
    tablesLoading.value = false
  }
}

const fetchDictList = async () => {
  try {
    const res = await api.get('/dictionaries/types/tree')
    const list: any[] = []
    const traverse = (nodes: any[]) => {
      for (const n of nodes) {
        if (!n.children || n.children.length === 0) list.push(n)
        else traverse(n.children)
      }
    }
    traverse(res || [])
    dictList.value = list
  } catch (e) {}
}

const handleSelectTable = (row: any) => {
  if (row) {
    selectedTable.value = row
  }
}

const selectAndNext = (row: any) => {
  selectedTable.value = row
  goToStep(1)
}

const handleSubsystemChange = (val: string) => {
  configForm.permission_prefix = `${val}:${configForm.module_name}`
}

const goToStep = async (step: number) => {
  if (step === 1) {
    if (!selectedTable.value) {
      ElMessage.warning('请先在列表中选定一张数据表')
      return
    }
    // 读取表元数据
    try {
      const meta = await api.get(`/codegen/table/${selectedTable.value.table_name}`)
      configForm.table_name = meta.table_name
      configForm.subsystem = meta.subsystem
      configForm.module_name = meta.module_name
      configForm.business_name = meta.business_name
      configForm.class_name = meta.class_name
      configForm.author = meta.author || 'Antigravity'
      configForm.route_path = meta.route_path
      configForm.permission_prefix = meta.permission_prefix
      configForm.columns = meta.columns || []
    } catch (e: any) {
      ElMessage.error('解析表结构失败')
      return
    }
  }

  if (step === 2) {
    baseFormRef.value?.validate((valid) => {
      if (valid) {
        activeStep.value = step
      }
    })
    return
  }

  activeStep.value = step
}

const generateAndPreview = async () => {
  previewLoading.value = true
  try {
    const res = await api.post('/codegen/preview', configForm)
    previewFiles.value = res || {}
    const fileKeys = Object.keys(previewFiles.value)
    if (fileKeys.length > 0) {
      currentPreviewFile.value = fileKeys[0]
    }
    activeStep.value = 3
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '代码生成预览失败')
  } finally {
    previewLoading.value = false
  }
}

const getFileShortName = (fname: string) => {
  const parts = fname.split('/')
  return parts[parts.length - 1]
}

const copyCurrentCode = () => {
  const code = previewFiles.value[currentPreviewFile.value]
  if (code) {
    navigator.clipboard.writeText(code)
    ElMessage.success(`[${getFileShortName(currentPreviewFile.value)}] 代码已复制到剪贴板！`)
  }
}

const handleDownloadZip = async () => {
  downloading.value = true
  try {
    const response = await api.post('/codegen/download', configForm, {
      responseType: 'blob'
    })
    const blob = new Blob([response], { type: 'application/zip' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = `${configForm.module_name}_codegen.zip`
    link.click()
    URL.revokeObjectURL(link.href)
    ElMessage.success('源码 ZIP 压缩包下载就绪！')
  } catch (e: any) {
    ElMessage.error('下载源码压缩包失败')
  } finally {
    downloading.value = false
  }
}

const handleApplyToProject = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要直接将代码安全写入本地工程目录吗？系统将自动注入 backend/ 与 frontend/，并保留已有的 CUSTOM 人工扩展代码。`,
      '工程代码写入确认',
      { type: 'warning', confirmButtonText: '确定写入', cancelButtonText: '取消' }
    )
    applying.value = true
    const res = await api.post('/codegen/apply', configForm)
    ElMessage.success(res.msg || '代码已成功写入本地工程！')
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e.response?.data?.detail || '写入本地工程失败')
    }
  } finally {
    applying.value = false
  }
}

onMounted(() => {
  fetchTables()
  fetchDictList()
})
</script>

<style scoped>
.codegen-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
}

.steps-card {
  background: #fff;
  padding: 20px 24px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.step-content-card {
  background: #fff;
  padding: 20px;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.step-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #f0f0f0;
  padding-bottom: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.selected-tip {
  font-size: 14px;
  color: #595959;
}

.selected-tip strong {
  color: #1890ff;
}

.table-name-code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  color: #096dd9;
  font-size: 13px;
}

.form-wrapper {
  max-width: 900px;
  margin: 0 auto;
  width: 100%;
  padding-top: 10px;
}

.section-title {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 20px;
  color: #262626;
  border-left: 4px solid #1890ff;
  padding-left: 10px;
}

.step-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
  border-top: 1px solid #f0f0f0;
  padding-top: 20px;
}

.col-name {
  color: #262626;
}

.col-type-tag {
  font-size: 11px;
  color: #8c8c8c;
  font-family: monospace;
}

.text-muted {
  color: #bfbfbf;
}

.info-badge {
  font-size: 13px;
  color: #52c41a;
  background: #f6ffed;
  border: 1px solid #b7eb8f;
  padding: 4px 10px;
  border-radius: 4px;
}

/* 代码预览区 */
.code-preview-wrapper {
  background: #1e1e1e;
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 520px;
}

.code-header {
  background: #2d2d2d;
  padding: 10px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #3e3e3e;
}

.code-path {
  color: #d4d4d4;
  font-size: 13px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.code-path strong {
  color: #4ec9b0;
  font-family: monospace;
}

.code-block {
  margin: 0;
  padding: 16px;
  overflow-y: auto;
  color: #d4d4d4;
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 13px;
  line-height: 1.5;
  flex: 1;
}
</style>
