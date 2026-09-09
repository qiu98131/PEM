<template>
  <div class="form-manager-container">
    <!-- 1. 顶部统计指标看板 -->
    <div class="stats-banner">
      <div class="stat-card">
        <div class="stat-icon icon-blue">
          <el-icon><Tickets /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">
            {{ totalCount }}
          </div>
          <div class="stat-label">
            表单设计总数
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon icon-green">
          <el-icon><Check /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">
            {{ publishedCount }}
          </div>
          <div class="stat-label">
            已发布动态表单
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon icon-purple">
          <el-icon><Box /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">
            {{ plmCount }}
          </div>
          <div class="stat-label">
            PLM 研发工程表单
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon icon-orange">
          <el-icon><Compass /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-value">
            {{ mesCount }}
          </div>
          <div class="stat-label">
            MES 质检打压表单
          </div>
        </div>
      </div>
    </div>

    <!-- 2. 主列表卡片与工具栏 -->
    <el-card
      shadow="never"
      class="main-card"
    >
      <div class="card-toolbar">
        <div class="filter-left">
          <el-input
            v-model="keyword"
            placeholder="搜索表单名称 / 唯一编码 / 描述..."
            prefix-icon="Search"
            clearable
            style="width: 280px"
            @keyup.enter="fetchFormList"
            @clear="fetchFormList"
          />
          <el-select
            v-model="categoryFilter"
            placeholder="所属子系统"
            clearable
            style="width: 150px"
            @change="fetchFormList"
          >
            <el-option
              label="全部子系统"
              value=""
            />
            <el-option
              label="PLM 研发工程"
              value="PLM"
            />
            <el-option
              label="ERP 计划采购"
              value="ERP"
            />
            <el-option
              label="MES 车间质检"
              value="MES"
            />
            <el-option
              label="BASE 平台底座"
              value="BASE"
            />
          </el-select>
          <el-select
            v-model="statusFilter"
            placeholder="表单状态"
            clearable
            style="width: 120px"
            @change="fetchFormList"
          >
            <el-option
              label="全部状态"
              value=""
            />
            <el-option
              label="已发布"
              value="PUBLISHED"
            />
            <el-option
              label="草稿"
              value="DRAFT"
            />
          </el-select>
          <el-button
            type="primary"
            icon="Search"
            @click="fetchFormList"
          >
            查询
          </el-button>
          <el-button
            icon="Refresh"
            @click="handleResetFilter"
          >
            重置
          </el-button>
        </div>

        <div class="filter-right">
          <!-- 快速载入预置模板下拉 -->
          <el-dropdown @command="handleQuickCreatePreset">
            <el-button
              type="info"
              plain
              icon="FolderOpened"
            >
              载入预置制造模板 <el-icon class="el-icon--right">
                <ArrowDown />
              </el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item
                  v-for="tpl in presetTemplates"
                  :key="tpl.key"
                  :command="tpl"
                >
                  <el-icon><Document /></el-icon>
                  <span>{{ tpl.form_name }}</span>
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>

          <el-button
            type="primary"
            icon="Plus"
            @click="handleCreateNew"
          >
            新建表单设计
          </el-button>
        </div>
      </div>

      <!-- 表单列表表格 -->
      <el-table
        v-loading="loading"
        :data="formList"
        border
        stripe
        class="form-table"
      >
        <el-table-column
          label="表单名称"
          min-width="240"
        >
          <template #default="{ row }">
            <div class="form-name-cell">
              <el-icon class="form-icon">
                <component :is="row.icon || 'Document'" />
              </el-icon>
              <div>
                <div class="name-text">
                  {{ row.form_name }}
                </div>
                <div class="desc-text">
                  {{ row.description || '暂无说明' }}
                </div>
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="form_code"
          label="表单唯一编码"
          width="220"
        >
          <template #default="{ row }">
            <code class="code-badge">{{ row.form_code }}</code>
          </template>
        </el-table-column>

        <el-table-column
          prop="category"
          label="所属系统"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getCategoryTag(row.category)"
              effect="light"
            >
              {{ row.category }}
            </el-tag>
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
              type="info"
              size="small"
            >
              {{ row.version || 'V1.0' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="status"
          label="发布状态"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'PUBLISHED' ? 'success' : 'warning'"
              effect="dark"
              size="small"
            >
              {{ row.status === 'PUBLISHED' ? '已发布' : '草稿' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          prop="created_by"
          label="设计人"
          width="110"
          align="center"
        />
        <el-table-column
          prop="updated_at"
          label="更新时间"
          width="170"
          align="center"
        />

        <el-table-column
          label="操作"
          width="310"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              icon="EditPen"
              @click="handleEditForm(row)"
            >
              设计
            </el-button>
            <el-button
              type="success"
              link
              icon="Position"
              @click="handleOpenFillModal(row)"
            >
              填报测试
            </el-button>
            <el-button
              type="info"
              link
              icon="Tickets"
              @click="handleOpenDataDrawer(row)"
            >
              收集数据
            </el-button>
            
            <el-dropdown
              trigger="click"
              style="margin-left: 6px;"
              @command="(cmd) => handleMoreCommand(cmd, row)"
            >
              <el-button
                link
                type="primary"
              >
                更多 <el-icon><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item
                    command="copy"
                    icon="CopyDocument"
                  >
                    复制副本
                  </el-dropdown-item>
                  <el-dropdown-item
                    :command="row.status === 'PUBLISHED' ? 'unpublish' : 'publish'"
                    :icon="row.status === 'PUBLISHED' ? 'Hide' : 'View'"
                  >
                    {{ row.status === 'PUBLISHED' ? '下线撤回' : '发布上线' }}
                  </el-dropdown-item>
                  <el-dropdown-item
                    command="delete"
                    icon="Delete"
                    divided
                    style="color: #f56c6c;"
                  >
                    删除表单
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页栏 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="size"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          :total="total"
          @size-change="fetchFormList"
          @current-change="fetchFormList"
        />
      </div>
    </el-card>

    <!-- 3. 在线数据填报与提交测试弹窗 -->
    <el-dialog
      v-model="fillModalVisible"
      :title="'动态表单数据填报测试 — ' + (currentFillForm?.form_name || '')"
      width="880px"
      top="6vh"
      destroy-on-close
      append-to-body
    >
      <div
        v-if="currentFillForm"
        class="fill-dialog-content"
      >
        <DynamicForm
          ref="fillFormRef"
          v-model="fillFormData"
          :schema="currentFillForm.form_schema"
        />
      </div>
      <template #footer>
        <el-button @click="fillModalVisible = false">
          取消
        </el-button>
        <el-button
          type="info"
          @click="fillFormRef?.resetFields()"
        >
          重置
        </el-button>
        <el-button
          type="primary"
          :loading="submittingData"
          @click="handleSubmitFillData"
        >
          提交入库
        </el-button>
      </template>
    </el-dialog>

    <!-- 4. 已收集历史数据列表抽屉 -->
    <el-drawer
      v-model="dataDrawerVisible"
      :title="'收集数据列表 — ' + (currentDataForm?.form_name || '')"
      size="70%"
      destroy-on-close
    >
      <div class="drawer-data-content">
        <div class="drawer-stats">
          <span>表单编码：<code>{{ currentDataForm?.form_code }}</code></span>
          <span style="margin-left: 20px;">历史填报数：<b>{{ collectedRecordsTotal }}</b> 条</span>
        </div>

        <el-table
          v-loading="dataLoading"
          :data="collectedRecords"
          border
          stripe
          style="width: 100%; margin-top: 12px;"
        >
          <el-table-column
            type="index"
            label="序号"
            width="55"
            align="center"
          />
          <el-table-column
            prop="submitter_name"
            label="填报人"
            width="120"
            align="center"
          />
          <el-table-column
            prop="submitter_dept"
            label="部门"
            width="140"
          />
          <el-table-column
            prop="status"
            label="状态"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                type="success"
                size="small"
              >
                {{ row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="created_at"
            label="提交时间"
            width="170"
            align="center"
          />
          <el-table-column
            label="填报数据明细 (JSON 实体)"
            min-width="260"
          >
            <template #default="{ row }">
              <el-button
                type="primary"
                link
                size="small"
                @click="viewDataJson(row)"
              >
                查看 JSON 详情
              </el-button>
              <span class="json-summary-text">{{ JSON.stringify(row.form_data).slice(0, 50) }}...</span>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 查看单条数据 JSON 详情弹窗 -->
    <el-dialog
      v-model="jsonViewerVisible"
      title="填报实体数据 JSON"
      width="600px"
      append-to-body
    >
      <pre class="json-viewer-box"><code>{{ JSON.stringify(selectedJsonData, null, 2) }}</code></pre>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import DynamicForm from '@/components/DynamicForm.vue'
import { PRESET_FORM_TEMPLATES } from './presetTemplates'

const router = useRouter()

const loading = ref(false)
const formList = ref<any[]>([])
const total = ref(0)
const page = ref(1)
const size = ref(20)
const keyword = ref('')
const categoryFilter = ref('')
const statusFilter = ref('')

const presetTemplates = ref(PRESET_FORM_TEMPLATES)

// 统计计算
const totalCount = computed(() => total.value)
const publishedCount = computed(() => formList.value.filter(f => f.status === 'PUBLISHED').length)
const plmCount = computed(() => formList.value.filter(f => f.category === 'PLM').length)
const mesCount = computed(() => formList.value.filter(f => f.category === 'MES').length)

const getCategoryTag = (cat: string) => {
  switch (cat) {
    case 'PLM': return 'primary'
    case 'MES': return 'warning'
    case 'ERP': return 'success'
    case 'BASE': return 'info'
    default: return 'info'
  }
}

// 获取表单列表
const fetchFormList = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.append('page', String(page.value))
    params.append('size', String(size.value))
    if (keyword.value) params.append('keyword', keyword.value.trim())
    if (categoryFilter.value) params.append('category', categoryFilter.value)
    if (statusFilter.value) params.append('status', statusFilter.value)

    const res: any = await api.get(`/forms?${params.toString()}`)
    formList.value = res?.items || []
    total.value = res?.total || 0
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '获取表单列表失败')
  } finally {
    loading.value = false
  }
}

const handleResetFilter = () => {
  keyword.value = ''
  categoryFilter.value = ''
  statusFilter.value = ''
  page.value = 1
  fetchFormList()
}

// 新建表单 -> 跳转设计器
const handleCreateNew = () => {
  router.push('/form-designer/edit')
}

// 编辑表单 -> 跳转设计器
const handleEditForm = (row: any) => {
  router.push(`/form-designer/edit?id=${row.id}`)
}

// 快速根据预置模板创建
const handleQuickCreatePreset = async (tpl: any) => {
  try {
    const timestamp = Date.now().toString().slice(-4)
    const payload = {
      form_code: `${tpl.form_code}_${timestamp}`,
      form_name: `${tpl.form_name} (定制版)`,
      category: tpl.category,
      description: tpl.description,
      form_schema: tpl.form_schema,
      form_type: 'DYNAMIC',
      version: 'V1.0',
      status: 'PUBLISHED',
      icon: tpl.icon || 'Document'
    }
    const res: any = await api.post('/forms', payload)
    ElMessage.success(`已基于《${tpl.form_name}》快速创建新表单！`)
    fetchFormList()
    router.push(`/form-designer/edit?id=${res.id}`)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '创建预置表单失败')
  }
}

// 更多操作命令
const handleMoreCommand = async (cmd: string, row: any) => {
  if (cmd === 'copy') {
    try {
      await api.post(`/forms/${row.id}/copy`)
      ElMessage.success('表单副本已生成')
      fetchFormList()
    } catch (err: any) {
      ElMessage.error(err.message || '复制失败')
    }
  } else if (cmd === 'publish') {
    try {
      await api.post(`/forms/${row.id}/publish?publish=true`)
      ElMessage.success('表单已发布上线')
      fetchFormList()
    } catch (err: any) {
      ElMessage.error(err.message || '发布失败')
    }
  } else if (cmd === 'unpublish') {
    try {
      await api.post(`/forms/${row.id}/publish?publish=false`)
      ElMessage.info('表单已撤回到草稿')
      fetchFormList()
    } catch (err: any) {
      ElMessage.error(err.message || '撤回失败')
    }
  } else if (cmd === 'delete') {
    ElMessageBox.confirm(`确定要删除表单【${row.form_name}】吗？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消'
    }).then(async () => {
      await api.delete(`/forms/${row.id}`)
      ElMessage.success('表单已删除')
      fetchFormList()
    }).catch(() => {})
  }
}

// ================= 3. 数据填报测试弹窗 =================
const fillModalVisible = ref(false)
const currentFillForm = ref<any>(null)
const fillFormData = ref<Record<string, any>>({})
const fillFormRef = ref()
const submittingData = ref(false)

const handleOpenFillModal = (row: any) => {
  currentFillForm.value = row
  fillFormData.value = {}
  fillModalVisible.value = true
}

const handleSubmitFillData = async () => {
  try {
    await fillFormRef.value?.validate()
    submittingData.value = true
    const postData = fillFormRef.value?.getFormData()
    await api.post(`/forms/${currentFillForm.value.id}/data`, {
      form_data: postData,
      submitter_name: '张工 (研发部)',
      submitter_dept: '技术研发中心'
    })
    ElMessage.success('表单数据提交成功！已持久化归档至 mm_base_form_data')
    fillModalVisible.value = false
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '表单校验未通过')
  } finally {
    submittingData.value = false
  }
}

// ================= 4. 收集数据抽屉 =================
const dataDrawerVisible = ref(false)
const currentDataForm = ref<any>(null)
const collectedRecords = ref<any[]>([])
const collectedRecordsTotal = ref(0)
const dataLoading = ref(false)

const handleOpenDataDrawer = async (row: any) => {
  currentDataForm.value = row
  dataDrawerVisible.value = true
  dataLoading.value = true
  try {
    const res: any = await api.get(`/forms/${row.id}/data`)
    collectedRecords.value = res?.items || []
    collectedRecordsTotal.value = res?.total || 0
  } catch (err) {
    console.error('获取收集数据失败:', err)
  } finally {
    dataLoading.value = false
  }
}

// JSON 查看器
const jsonViewerVisible = ref(false)
const selectedJsonData = ref<any>({})

const viewDataJson = (row: any) => {
  selectedJsonData.value = row.form_data
  jsonViewerVisible.value = true
}

onMounted(() => {
  fetchFormList()
})
</script>

<style scoped>
.form-manager-container {
  padding: 16px;
  background: #f0f2f5;
  min-height: calc(100vh - 52px);
}

/* 统计卡片条 */
.stats-banner {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 16px;
}

.stat-card {
  background: #ffffff;
  border-radius: 6px;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  border: 1px solid #e4e7ed;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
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
.icon-purple { background: #f4f0ff; color: #8a2be2; }
.icon-orange { background: #fdf6ec; color: #e6a23c; }

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
}

.stat-label {
  font-size: 13px;
  color: #909399;
  margin-top: 2px;
}

.main-card {
  background: #ffffff;
}

.card-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.filter-left, .filter-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.form-name-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.form-icon {
  font-size: 24px;
  color: #409eff;
}

.name-text {
  font-weight: 600;
  color: #303133;
}

.desc-text {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

.code-badge {
  background: #f4f4f5;
  color: #409eff;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
  font-family: monospace;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.drawer-stats {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  padding: 10px 14px;
  border-radius: 4px;
  font-size: 13px;
  color: #475669;
}

.json-summary-text {
  margin-left: 8px;
  font-size: 12px;
  color: #909399;
  font-family: monospace;
}

.json-viewer-box {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 4px;
  max-height: 400px;
  overflow: auto;
  font-size: 12px;
}
</style>
