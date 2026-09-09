<template>
  <div class="workflow-process-page">
    <!-- 顶部 4 大指标看板 -->
    <el-row
      :gutter="16"
      class="stats-row"
    >
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-item">
            <div class="stat-icon icon-blue">
              <el-icon><Operation /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                流程模型总数
              </div>
              <div class="stat-value">
                {{ totalCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-item">
            <div class="stat-icon icon-green">
              <el-icon><CircleCheck /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                已发布上线
              </div>
              <div class="stat-value">
                {{ publishedCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-item">
            <div class="stat-icon icon-purple">
              <el-icon><Cpu /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                PLM 研发工程流
              </div>
              <div class="stat-value">
                {{ plmCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-item">
            <div class="stat-icon icon-orange">
              <el-icon><Compass /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                MES 质检制造流
              </div>
              <div class="stat-value">
                {{ mesCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 主卡片：搜索过滤与表格 -->
    <el-card
      shadow="never"
      class="main-card"
    >
      <div class="filter-toolbar">
        <div class="filter-left">
          <el-input
            v-model="queryParams.keyword"
            placeholder="搜索流程名称 / 唯一编码 / 说明"
            prefix-icon="Search"
            clearable
            style="width: 280px;"
            @keyup.enter="handleSearch"
            @clear="handleSearch"
          />
          <el-select
            v-model="queryParams.category"
            placeholder="子系统业务分类"
            clearable
            style="width: 170px;"
            @change="handleSearch"
          >
            <el-option
              label="PLM 研发工程"
              value="PLM"
            />
            <el-option
              label="MES 车间制造与质检"
              value="MES"
            />
            <el-option
              label="ERP 计划与项目"
              value="ERP"
            />
            <el-option
              label="基础平台底座 (BASE)"
              value="BASE"
            />
          </el-select>
          <el-select
            v-model="queryParams.status"
            placeholder="发布状态"
            clearable
            style="width: 130px;"
            @change="handleSearch"
          >
            <el-option
              label="已发布上线"
              value="PUBLISHED"
            />
            <el-option
              label="草稿状态"
              value="DRAFT"
            />
          </el-select>
          <el-button
            type="primary"
            icon="Search"
            @click="handleSearch"
          >
            查询
          </el-button>
          <el-button
            icon="Refresh"
            @click="handleReset"
          >
            重置
          </el-button>
        </div>

        <div class="filter-right">
          <el-button
            type="warning"
            plain
            icon="List"
            @click="router.push('/workflow/tasks')"
          >
            审批工作台
          </el-button>
          <el-button
            type="success"
            icon="Plus"
            @click="handleCreateProcess"
          >
            新建流程
          </el-button>
        </div>
      </div>

      <!-- 流程表格 -->
      <el-table
        v-loading="loading"
        :data="processList"
        border
        stripe
        style="width: 100%; margin-top: 14px;"
      >
        <el-table-column
          label="流程名称"
          min-width="220"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div class="flow-name-cell">
              <el-icon class="flow-icon">
                <component :is="row.icon || 'Operation'" />
              </el-icon>
              <div>
                <span class="flow-name-title">{{ row.process_name }}</span>
                <div class="flow-code-sub">
                  {{ row.process_code }}
                </div>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="category"
          label="业务子系统"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getCategoryTag(row.category)"
              size="small"
            >
              {{ row.category }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="关联动态表单"
          min-width="180"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span
              v-if="row.form_name"
              style="color: #409eff;"
            >
              <el-icon><Document /></el-icon> {{ row.form_name }}
            </span>
            <span
              v-else
              style="color: #909399;"
            >未关联表单</span>
          </template>
        </el-table-column>

        <el-table-column
          prop="version"
          label="版本"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
            >
              {{ row.version || 'V1.0' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="status"
          label="发布状态"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-switch
              :model-value="row.status === 'PUBLISHED'"
              active-text="上线"
              inactive-text="草稿"
              inline-prompt
              @change="handleToggleStatus(row)"
            />
          </template>
        </el-table-column>

        <el-table-column
          prop="updated_at"
          label="最后更新时间"
          width="165"
          align="center"
        />

        <el-table-column
          label="操作"
          width="260"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              size="small"
              type="primary"
              link
              icon="Edit"
              @click="handleDesignProcess(row)"
            >
              设计流程
            </el-button>
            <el-button
              size="small"
              type="success"
              link
              icon="VideoPlay"
              :disabled="row.status !== 'PUBLISHED'"
              @click="handleStartProcessModal(row)"
            >
              发起申请
            </el-button>
            <el-button
              size="small"
              type="info"
              link
              icon="CopyDocument"
              @click="handleDuplicate(row)"
            >
              复制
            </el-button>
            <el-button
              size="small"
              type="danger"
              link
              icon="Delete"
              @click="handleDeleteProcess(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页栏 -->
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="queryParams.page"
          v-model:page-size="queryParams.size"
          :total="totalCount"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="loadData"
          @current-change="loadData"
        />
      </div>
    </el-card>

    <!-- 发起流程申请弹窗 -->
    <el-dialog
      v-model="startModalVisible"
      :title="'发起申请 - ' + (activeStartFlow?.process_name || '')"
      width="780px"
      top="6vh"
      append-to-body
    >
      <el-form
        label-position="top"
        size="default"
      >
        <el-form-item
          label="审批单标题"
          required
        >
          <el-input
            v-model="startFormTitle"
            placeholder="请输入自定义审批标题，留空则自动生成"
          />
        </el-form-item>

        <!-- 嵌入关联动态表单引擎 -->
        <div
          v-if="startFormSchema"
          class="dynamic-form-embed-card"
        >
          <DynamicForm
            ref="dynamicFormRef"
            v-model="startFormData"
            :schema="startFormSchema"
          />
        </div>
        <div
          v-else
          class="no-form-alert"
        >
          <el-alert
            title="该流程未关联动态表单，将直接发起无表单审批"
            type="info"
            :closable="false"
            show-icon
          />
        </div>
      </el-form>

      <template #footer>
        <el-button @click="startModalVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitting"
          icon="Promotion"
          @click="handleSubmitStart"
        >
          立即提交并流转
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import DynamicForm from '@/components/DynamicForm.vue'
import { PRESET_FLOW_TEMPLATES } from './presetFlows'

const router = useRouter()

const loading = ref(false)
const submitting = ref(false)
const processList = ref<any[]>([])
const totalCount = ref(0)
const publishedCount = ref(0)
const plmCount = ref(0)
const mesCount = ref(0)

const queryParams = reactive({
  page: 1,
  size: 20,
  keyword: '',
  category: '',
  status: ''
})

// 发起流程相关状态
const startModalVisible = ref(false)
const activeStartFlow = ref<any>(null)
const startFormTitle = ref('')
const startFormData = ref<any>({})
const startFormSchema = ref<any>(null)
const dynamicFormRef = ref<any>(null)

// 分类标签样式
const getCategoryTag = (cat: string) => {
  if (cat === 'PLM') return 'primary'
  if (cat === 'MES') return 'success'
  if (cat === 'ERP') return 'warning'
  return 'info'
}

// 加载流程列表
const loadData = async () => {
  loading.value = true
  try {
    const params: any = {
      page: queryParams.page,
      size: queryParams.size
    }
    if (queryParams.keyword) params.keyword = queryParams.keyword
    if (queryParams.category) params.category = queryParams.category
    if (queryParams.status) params.status = queryParams.status

    const res: any = await api.get('/workflow/process', { params })
    if (res) {
      processList.value = res.items || []
      totalCount.value = res.total || 0

      // 统计看板数据
      publishedCount.value = processList.value.filter(p => p.status === 'PUBLISHED').length
      plmCount.value = processList.value.filter(p => p.category === 'PLM').length
      mesCount.value = processList.value.filter(p => p.category === 'MES').length

      // 若系统无任何流程，自动初始化3套智能制造预置模板
      if (totalCount.value === 0 && !queryParams.keyword && !queryParams.category) {
        await initPresetFlows()
      }
    }
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '加载流程列表失败')
  } finally {
    loading.value = false
  }
}

// 初始化预置模板
const initPresetFlows = async () => {
  for (const tpl of PRESET_FLOW_TEMPLATES) {
    try {
      await api.post('/workflow/process', tpl)
    } catch {
      // 忽略已存在
    }
  }
  const res: any = await api.get('/workflow/process')
  if (res) {
    processList.value = res.items || []
    totalCount.value = res.total || 0
  }
}

const handleSearch = () => {
  queryParams.page = 1
  loadData()
}

const handleReset = () => {
  queryParams.keyword = ''
  queryParams.category = ''
  queryParams.status = ''
  queryParams.page = 1
  loadData()
}

// 新建流程
const handleCreateProcess = () => {
  router.push('/workflow/edit')
}

// 设计流程
const handleDesignProcess = (row: any) => {
  router.push(`/workflow/edit?id=${row.id}`)
}

// 切换发布/下线状态
const handleToggleStatus = async (row: any) => {
  const nextPublish = row.status !== 'PUBLISHED'
  try {
    await api.post(`/workflow/process/${row.id}/publish?publish=${nextPublish}`)
    row.status = nextPublish ? 'PUBLISHED' : 'DRAFT'
    ElMessage.success(nextPublish ? '流程已成功发布上线！' : '流程已下线设为草稿')
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '操作失败')
  }
}

// 复制流程
const handleDuplicate = async (row: any) => {
  try {
    await api.post(`/workflow/process/${row.id}/duplicate`)
    ElMessage.success('已成功复制流程副本')
    loadData()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '复制失败')
  }
}

// 删除流程
const handleDeleteProcess = (row: any) => {
  ElMessageBox.confirm(`确定要删除流程【${row.process_name}】吗？`, '删除确认', {
    confirmButtonText: '删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/workflow/process/${row.id}`)
      ElMessage.success('流程已删除')
      loadData()
    } catch (err: any) {
      ElMessage.error(err.response?.data?.detail || err.message || '删除失败')
    }
  })
}

// 打开“发起申请”弹窗
const handleStartProcessModal = async (row: any) => {
  activeStartFlow.value = row
  startFormTitle.value = ''
  startFormData.value = {}
  startFormSchema.value = null

  // 尝试拉取关联的表单设计 Schema
  if (row.form_code) {
    try {
      const formsRes: any = await api.get('/forms?size=100')
      const targetForm = (formsRes.items || []).find((f: any) => f.form_code === row.form_code)
      if (targetForm && targetForm.form_schema) {
        startFormSchema.value = targetForm.form_schema
      }
    } catch (err) {
      console.error('拉取表单 Schema 异常:', err)
    }
  }

  startModalVisible.value = true
}

// 提交发起流程
const handleSubmitStart = async () => {
  if (!activeStartFlow.value) return

  // 表单校验
  if (dynamicFormRef.value) {
    const valid = await dynamicFormRef.value.validate()
    if (!valid) return
  }

  submitting.value = true
  try {
    await api.post('/workflow/instance/start', {
      process_id: activeStartFlow.value.id,
      form_data: startFormData.value,
      title: startFormTitle.value || undefined
    })
    ElMessage.success('流程申请已成功发起，已同步推送到审批人待办！')
    startModalVisible.value = false
    // 提示用户是否跳转至审批工作台
    ElMessageBox.confirm('申请已提交流转，是否前往【审批工作台】查看流转进度？', '发起成功', {
      confirmButtonText: '前往工作台',
      cancelButtonText: '留在此页',
      type: 'success'
    }).then(() => {
      router.push('/workflow/tasks')
    })
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '发起申请失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.workflow-process-page {
  padding: 16px;
  background: #f0f2f5;
  min-height: calc(100vh - 52px);
}

.stats-row {
  margin-bottom: 16px;
}

.stat-card {
  border-radius: 8px;
  border: none;
}

.stat-item {
  display: flex;
  align-items: center;
  gap: 16px;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.icon-blue { background: #ecf5ff; color: #409eff; }
.icon-green { background: #f0f9eb; color: #67c23a; }
.icon-purple { background: #f4f4f5; color: #909399; }
.icon-orange { background: #fdf6ec; color: #e6a23c; }

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-label {
  font-size: 13px;
  color: #909399;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
  margin-top: 2px;
}

.main-card {
  border-radius: 8px;
}

.filter-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.filter-left, .filter-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.flow-name-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.flow-icon {
  font-size: 22px;
  color: #409eff;
  flex-shrink: 0;
}

.flow-name-title {
  font-weight: 600;
  color: #303133;
}

.flow-code-sub {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.dynamic-form-embed-card {
  background: #fafbfc;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 16px;
  max-height: 480px;
  overflow-y: auto;
}

.no-form-alert {
  padding: 20px 0;
}
</style>
