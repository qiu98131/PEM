<template>
  <div class="project-page">
    <el-card
      shadow="never"
      class="search-card"
    >
      <el-form
        :inline="true"
        :model="searchForm"
        class="search-form"
      >
        <el-form-item label="项目编号/名称">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索单号、项目名称、客户"
            clearable
            @keyup.enter="fetchProjects"
          />
        </el-form-item>
        <el-form-item label="按客户筛选">
          <el-select
            v-model="searchForm.customer_id"
            placeholder="全部客户"
            clearable
            filterable
            style="width: 200px;"
          >
            <el-option
              v-for="c in customerOptions"
              :key="c.id"
              :label="`[${c.code}] ${c.name}`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            @click="fetchProjects"
          >
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button
            type="success"
            @click="openCreateDialog"
          >
            <el-icon><Plus /></el-icon> 创建新项目订单
          </el-button>
          <el-button
            type="warning"
            @click="openGlobalGantt"
          >
            <el-icon><Calendar /></el-icon> 全厂项目排产甘特看板
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="card-header">
          <div class="title">
            <el-icon><Tickets /></el-icon>
            <span>非标高压试验装备 项目制立项与销售订单 (ERP)</span>
          </div>
          <el-tag
            type="info"
            effect="plain"
          >
            客户主档结构化关联 · 单台非标ETO追踪 · 按客户产值台账
          </el-tag>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="projects"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="project_no"
          label="项目编号"
          width="160"
          sortable
        >
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.project_no }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="name"
          label="项目名称 (定制试验设备)"
          min-width="220"
          show-overflow-tooltip
        />
        <el-table-column
          prop="customer"
          label="关联客户主档"
          min-width="180"
        >
          <template #default="{ row }">
            <div
              v-if="row.customer_rel"
              style="display: flex; align-items: center; gap: 6px;"
            >
              <el-tag
                size="small"
                type="primary"
                effect="plain"
              >
                {{ row.customer_rel.short_name || row.customer_rel.customer_name }}
              </el-tag>
              <el-tooltip
                :content="`联系人: ${row.customer_rel.contact_person || '-'} | 电话: ${row.customer_rel.contact_phone || '-'}`"
                placement="top"
              >
                <el-icon style="color: #909399; cursor: pointer;">
                  <InfoFilled />
                </el-icon>
              </el-tooltip>
            </div>
            <span v-else>{{ row.customer }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="delivery_date"
          label="交付交期"
          width="120"
          align="center"
        />
        <el-table-column
          prop="total_amount"
          label="合同金额 (¥)"
          width="150"
          align="right"
        >
          <template #default="{ row }">
            <span style="font-weight: bold; color: #f56c6c;">¥ {{ Number(row.total_amount || 0).toLocaleString() }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="manager_name"
          label="负责人"
          width="110"
          align="center"
        />
        <el-table-column
          prop="status"
          label="项目状态"
          width="120"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="getStatusTag(row.status)">
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="230"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="warning"
              size="small"
              @click="viewProjectGantt(row)"
            >
              甘特排程
            </el-button>
            <el-button
              link
              type="primary"
              size="small"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              link
              type="danger"
              size="small"
              @click="handleDelete(row)"
            >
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
          layout="total, prev, pager, next"
          @current-change="fetchProjects"
        />
      </div>
    </el-card>

    <!-- 创建/编辑项目弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? '编辑项目订单' : '创建新设备生产项目订单'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="110px"
      >
        <el-form-item
          label="项目编号"
          prop="project_no"
        >
          <el-input
            v-model="formData.project_no"
            placeholder="如 PRJ-20260826-01"
            :disabled="isEdit"
          />
        </el-form-item>
        <el-form-item
          label="项目名称"
          prop="name"
        >
          <el-input
            v-model="formData.name"
            placeholder="如 100MPa 阀门水压试验机"
          />
        </el-form-item>
        <el-form-item
          label="关联客户"
          prop="customer_id"
        >
          <el-select
            v-model="formData.customer_id"
            placeholder="选择客户主档 (自动关联)"
            clearable
            filterable
            style="width: 100%;"
            @change="handleCustomerSelectChange"
          >
            <el-option
              v-for="c in customerOptions"
              :key="c.id"
              :label="`[${c.code}] ${c.name}`"
              :value="c.id"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="合同总金额"
              prop="total_amount"
            >
              <el-input-number
                v-model="formData.total_amount"
                :min="1000"
                :step="10000"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="项目负责人"
              prop="manager_name"
            >
              <el-input
                v-model="formData.manager_name"
                placeholder="如 张工"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="交付交期">
              <el-date-picker
                v-model="formData.delivery_date"
                type="date"
                placeholder="选择交付日期"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态">
              <el-select
                v-model="formData.status"
                style="width: 100%;"
              >
                <el-option
                  label="立项规划中"
                  value="PLANNING"
                />
                <el-option
                  label="生产制造中"
                  value="IN_PRODUCTION"
                />
                <el-option
                  label="组态联调中"
                  value="COMMISSIONING"
                />
                <el-option
                  label="保压测试中"
                  value="TESTING"
                />
                <el-option
                  label="已验收交付"
                  value="DELIVERED"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="项目备注">
          <el-input
            v-model="formData.notes"
            type="textarea"
            placeholder="技术要求与质检交付要求"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="submitSave"
        >
          确认保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 全厂项目排产甘特看板 抽屉 -->
    <el-drawer
      v-model="ganttDrawerVisible"
      title="全厂非标装备项目排产与交付进度甘特看板 (ERP-GANTT)"
      size="86%"
      destroy-on-close
    >
      <div
        v-loading="ganttLoading"
        style="display: flex; flex-direction: column; gap: 20px;"
      >
        <div style="display: flex; justify-content: space-between; align-items: center; background: #f8fafc; padding: 12px 18px; border-radius: 6px; border: 1px solid #e2e8f0;">
          <div>
            <span style="font-weight: 700; color: #1e293b; font-size: 15px;">全厂在制非标装备交付矩阵</span>
            <span style="font-size: 12px; color: #64748b; margin-left: 10px;">
              共监控 {{ projectsGanttList.length }} 个机台项目排产 (45天标准基准)
            </span>
          </div>
          <el-button
            size="small"
            type="primary"
            plain
            @click="fetchProjectsGantt"
          >
            <el-icon><Refresh /></el-icon> 刷新排产数据
          </el-button>
        </div>

        <div
          v-for="prj in projectsGanttList"
          :key="prj.project_id"
          style="margin-bottom: 16px;"
        >
          <GanttChart
            :tasks="prj.tasks"
            :summary="prj.summary"
            @task-click="handleGlobalTaskClick(prj, $event)"
          />
        </div>

        <el-empty
          v-if="!ganttLoading && projectsGanttList.length === 0"
          description="暂无在制项目排产数据"
        />
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Refresh, Plus, Tickets, InfoFilled, Calendar } from '@element-plus/icons-vue'
import GanttChart from '@/components/GanttChart.vue'
import { useRouter } from 'vue-router'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()
const router = useRouter()
const ganttDrawerVisible = ref(false)
const ganttLoading = ref(false)
const projectsGanttList = ref<any[]>([])

const fetchProjectsGantt = async () => {
  ganttLoading.value = true
  try {
    const res: any = await api.get('/erp/projects/gantt')
    projectsGanttList.value = res || []
  } catch (e: any) {
    ElMessage.error('获取全厂项目排产甘特数据失败')
  } finally {
    ganttLoading.value = false
  }
}

const openGlobalGantt = () => {
  ganttDrawerVisible.value = true
  fetchProjectsGantt()
}

const viewProjectGantt = (row: any) => {
  router.push({
    path: '/erp/job-chain',
    query: { job_no: row.job_no }
  })
}

const handleGlobalTaskClick = (prj: any, task: any) => {
  ElMessage.info(`项目 [${prj.job_no}] 阶段 P${task.stage_no}: ${task.name}`)
}
const projects = ref<any[]>([])
const customerOptions = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref()

const pagination = ref({ page: 1, size: 20, total: 0 })
const searchForm = ref({ keyword: '', customer_id: null })

const formData = ref<any>({
  id: null,
  project_no: '',
  name: '',
  customer_id: null,
  customer: '',
  total_amount: 150000,
  manager_name: authStore.user?.name || '邱富彬',
  delivery_date: '',
  status: 'IN_PRODUCTION',
  notes: ''
})

const formRules = {
  project_no: [{ required: true, message: '请输入项目编号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入项目名称', trigger: 'blur' }]
}

const fetchCustomerOptions = async () => {
  try {
    const res: any = await api.get('/partners/customers/options')
    customerOptions.value = res || []
  } catch (e) {
    console.error('加载客户选项失败', e)
  }
}

const fetchProjects = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/projects', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        customer_id: searchForm.value.customer_id || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    projects.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载项目列表失败')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.customer_id = null
  pagination.value.page = 1
  fetchProjects()
}

const handleCustomerSelectChange = (custId: number) => {
  const c = customerOptions.value.find((item: any) => item.id === custId)
  if (c) {
    formData.value.customer = c.name
  }
}

const getStatusTag = (s: string) => {
  const map: Record<string, string> = {
    PLANNING: 'info',
    IN_PRODUCTION: 'primary',
    COMMISSIONING: 'warning',
    TESTING: 'danger',
    DELIVERED: 'success'
  }
  return map[s] || 'info'
}

const getStatusName = (s: string) => {
  const map: Record<string, string> = {
    PLANNING: '立项规划中',
    IN_PRODUCTION: '生产制造中',
    COMMISSIONING: '组态联调中',
    TESTING: '保压测试中',
    DELIVERED: '已交付验收'
  }
  return map[s] || s
}

const openCreateDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    project_no: 'PRJ-' + new Date().toISOString().slice(0, 10).replace(/-/g, '') + '-01',
    name: '',
    customer_id: null,
    customer: '',
    total_amount: 150000,
    manager_name: authStore.user?.name || '邱富彬',
    delivery_date: '',
    status: 'IN_PRODUCTION',
    notes: ''
  }
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  formData.value = { ...row }
  dialogVisible.value = true
}

const submitSave = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        if (isEdit.value) {
          await api.put(`/projects/${formData.value.id}`, formData.value)
          ElMessage.success('项目信息更新成功')
        } else {
          await api.post('/projects', formData.value)
          ElMessage.success('项目创建成功')
        }
        dialogVisible.value = false
        fetchProjects()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        saving.value = false
      }
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确认删除项目 [${row.name}] 吗？`, '删除确认', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/projects/${row.id}`)
      ElMessage.success('项目已删除')
      fetchProjects()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

onMounted(() => {
  fetchProjects()
  fetchCustomerOptions()
})
</script>

<style scoped>
.project-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.search-card, .table-card {
  border-radius: 8px;
}

.search-form {
  margin-bottom: -18px;
}

.card-header {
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
</style>