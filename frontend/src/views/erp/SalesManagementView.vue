<template>
  <div class="sales-management-page">
    <!-- 1. 销售驾驶舱 KPI 核心统计看板 -->
    <div class="kpi-board-row">
      <el-row :gutter="16">
        <el-col
          :xs="24"
          :sm="12"
          :md="6"
        >
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-content">
              <div class="kpi-info">
                <span class="kpi-title">本年/月合同总额</span>
                <span class="kpi-val highlight-money">¥ {{ kpiData.totalAmount.toLocaleString() }}</span>
                <span class="kpi-sub">已签订非标定制合同</span>
              </div>
              <div class="kpi-icon money-icon">
                <el-icon><Money /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>

        <el-col
          :xs="24"
          :sm="12"
          :md="6"
        >
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-content">
              <div class="kpi-info">
                <span class="kpi-title">在制非标作业号</span>
                <span class="kpi-val highlight-blue">{{ kpiData.activeJobsCount }} <small style="font-size: 13px;">台/套</small></span>
                <span class="kpi-sub">含 T 特殊整机与 P 配件</span>
              </div>
              <div class="kpi-icon job-icon">
                <el-icon><Tickets /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>

        <el-col
          :xs="24"
          :sm="12"
          :md="6"
        >
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-content">
              <div class="kpi-info">
                <span class="kpi-title">准时交付履约率</span>
                <span class="kpi-val highlight-green">{{ kpiData.onTimeRate }}%</span>
                <span class="kpi-sub">45天基准工期履约率</span>
              </div>
              <div class="kpi-icon rate-icon">
                <el-icon><CircleCheck /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>

        <el-col
          :xs="24"
          :sm="12"
          :md="6"
        >
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-content">
              <div class="kpi-info">
                <span class="kpi-title">合作核心客户群</span>
                <span class="kpi-val highlight-purple">{{ kpiData.customersCount }} <small style="font-size: 13px;">家</small></span>
                <span class="kpi-sub">航天/核电/石油高校战略客户</span>
              </div>
              <div class="kpi-icon cust-icon">
                <el-icon><OfficeBuilding /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 2. 销售综合管理主卡片 (含四合一内部Tabs) -->
    <el-card
      shadow="never"
      class="main-tabs-card"
    >
      <template #header>
        <div class="card-header-flex">
          <div class="header-left">
            <el-icon
              color="#409EFF"
              :size="20"
            >
              <TrendCharts />
            </el-icon>
            <span class="header-title">销售管理集成工作台 (Sales Hub)</span>
            <el-tag
              type="info"
              size="small"
              effect="plain"
              style="margin-left: 8px;"
            >
              订单合同 · ETO立项 · 全链甘特 · 客户档案
            </el-tag>
          </div>

          <div class="header-right">
            <!-- 快捷作业号穿透搜索 -->
            <el-input
              v-model="quickJobNo"
              placeholder="输入作业号如 T26012 秒级穿透"
              clearable
              size="small"
              style="width: 230px;"
              @keyup.enter="handleQuickSearch"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
            <el-button
              type="primary"
              size="small"
              @click="handleQuickSearch"
            >
              全链穿透
            </el-button>
            <el-button
              type="warning"
              size="small"
              @click="openGlobalGantt"
            >
              <el-icon><Calendar /></el-icon> 全厂甘特看板
            </el-button>
          </div>
        </div>
      </template>

      <!-- 内部子模块 Tabs 导航 -->
      <el-tabs
        v-model="activeTab"
        type="border-card"
        class="sales-tabs"
        @tab-change="handleTabChange"
      >
        <!-- Tab 1: 非标销售订单 -->
        <el-tab-pane name="orders">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Document /></el-icon>
              <span>非标销售订单 ({{ ordersList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-form
                :inline="true"
                :model="orderSearch"
                size="small"
              >
                <el-form-item label="订单/客户/作业号">
                  <el-input
                    v-model="orderSearch.keyword"
                    placeholder="搜索单号、客户或作业号"
                    clearable
                    @keyup.enter="fetchOrders"
                  />
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="fetchOrders"
                  >
                    <el-icon><Search /></el-icon> 查询
                  </el-button>
                  <el-button @click="router.push('/erp/order')">
                    <el-icon><Promotion /></el-icon> 进入完整订单管理 ➔
                  </el-button>
                </el-form-item>
              </el-form>
            </div>

            <el-table
              v-loading="ordersLoading"
              :data="ordersList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="order_no"
                label="订单编号"
                min-width="150"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #409eff;">{{ row.order_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="customer_name"
                label="客户名称"
                min-width="180"
                show-overflow-tooltip
              />
              <el-table-column
                prop="job_no"
                label="非标作业号"
                width="130"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.job_no"
                    type="warning"
                    effect="dark"
                    size="small"
                    style="cursor: pointer;"
                    @click="goToJobChain(row.job_no)"
                  >
                    {{ row.job_no }}
                  </el-tag>
                  <span
                    v-else
                    class="empty-text"
                  >待签发</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="order_type"
                label="类型"
                width="90"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="row.order_type === 'T' ? 'danger' : 'info'"
                  >
                    {{ row.order_type === 'T' ? '整机(T)' : (row.order_type === 'P' ? '配件(P)' : '常规(STD)') }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="total_amount"
                label="合同金额"
                width="130"
                align="right"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #f56c6c;">¥ {{ Number(row.total_amount || 0).toLocaleString() }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="status"
                label="状态"
                width="100"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="getOrderStatusTag(row.status)"
                  >
                    {{ getOrderStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="promise_date"
                label="承诺交期"
                width="110"
                align="center"
              />
              <el-table-column
                label="操作"
                width="180"
                align="center"
                fixed="right"
              >
                <template #default="{ row }">
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="goToJobChain(row.job_no)"
                  >
                    全链追踪
                  </el-button>
                  <el-button
                    link
                    type="success"
                    size="small"
                    @click="router.push('/erp/order')"
                  >
                    审查详情
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 2: 项目立项台账 -->
        <el-tab-pane name="projects">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Folder /></el-icon>
              <span>项目立项台账 ({{ projectsList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-button
                type="primary"
                size="small"
                @click="fetchProjects"
              >
                <el-icon><Refresh /></el-icon> 刷新项目数据
              </el-button>
              <el-button
                size="small"
                @click="router.push('/projects')"
              >
                <el-icon><Promotion /></el-icon> 进入完整立项台账 ➔
              </el-button>
            </div>

            <el-table
              v-loading="projectsLoading"
              :data="projectsList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="project_no"
                label="项目编号"
                width="160"
              />
              <el-table-column
                prop="job_no"
                label="作业号"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #e6a23c;">{{ row.job_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="name"
                label="定制试验装备名称"
                min-width="220"
                show-overflow-tooltip
              />
              <el-table-column
                prop="customer"
                label="订货客户"
                min-width="180"
                show-overflow-tooltip
              />
              <el-table-column
                prop="total_amount"
                label="合同总金额"
                width="140"
                align="right"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #f56c6c;">¥ {{ Number(row.total_amount || 0).toLocaleString() }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="status"
                label="项目状态"
                width="110"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    type="primary"
                  >
                    {{ row.status }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="delivery_date"
                label="交付交期"
                width="110"
                align="center"
              />
              <el-table-column
                label="操作"
                width="180"
                align="center"
                fixed="right"
              >
                <template #default="{ row }">
                  <el-button
                    link
                    type="warning"
                    size="small"
                    @click="loadJobGanttDirectly(row.job_no)"
                  >
                    甘特排程
                  </el-button>
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="goToJobChain(row.job_no)"
                  >
                    全链穿透
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 3: 作业号全生命周期甘特看板 -->
        <el-tab-pane name="gantt">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Calendar /></el-icon>
              <span>作业号全生命周期甘特图</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div style="margin-bottom: 14px; display: flex; align-items: center; justify-content: space-between;">
              <div style="display: flex; align-items: center; gap: 10px;">
                <span style="font-size: 13px; font-weight: 600; color: #606266;">当前机台作业号:</span>
                <el-input
                  v-model="ganttTargetJobNo"
                  placeholder="如 T26012"
                  size="small"
                  style="width: 160px;"
                />
                <el-button
                  type="primary"
                  size="small"
                  :loading="ganttLoading"
                  @click="fetchTargetJobGantt"
                >
                  加载该机台进度
                </el-button>
              </div>

              <div style="display: flex; gap: 8px;">
                <el-button
                  size="small"
                  type="success"
                  plain
                  @click="goToJobChain(ganttTargetJobNo)"
                >
                  <el-icon><Promotion /></el-icon> 直达该作业号全景视图
                </el-button>
              </div>
            </div>

            <!-- 嵌入甘特图组件 -->
            <div v-loading="ganttLoading">
              <GanttChart
                v-if="currentGanttData"
                :tasks="currentGanttData.tasks"
                :summary="currentGanttData.summary"
                @task-click="handleGanttTaskClick"
              />
              <el-empty
                v-else
                description="暂无该作业号的甘特图排期数据"
              />
            </div>
          </div>
        </el-tab-pane>

        <!-- Tab 4: 客户与业务伙伴 -->
        <el-tab-pane name="partners">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><OfficeBuilding /></el-icon>
              <span>客户主档 ({{ partnersList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-button
                type="primary"
                size="small"
                @click="fetchPartners"
              >
                <el-icon><Refresh /></el-icon> 刷新客户列表
              </el-button>
              <el-button
                size="small"
                @click="router.push('/partners')"
              >
                <el-icon><Promotion /></el-icon> 进入完整伙伴主档 ➔
              </el-button>
            </div>

            <el-table
              v-loading="partnersLoading"
              :data="partnersList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="code"
                label="客户编码"
                width="130"
              />
              <el-table-column
                prop="name"
                label="客户全称"
                min-width="220"
                show-overflow-tooltip
              />
              <el-table-column
                prop="short_name"
                label="简称"
                width="130"
              />
              <el-table-column
                prop="contact_person"
                label="联系人"
                width="120"
                align="center"
              />
              <el-table-column
                prop="contact_phone"
                label="联系电话"
                width="130"
                align="center"
              />
              <el-table-column
                prop="credit_level"
                label="信用等级"
                width="100"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    type="success"
                  >
                    {{ row.credit_level || 'AAA' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="address"
                label="注册/收货地址"
                min-width="200"
                show-overflow-tooltip
              />
            </el-table>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 全厂甘特看板抽屉 -->
    <el-drawer
      v-model="globalGanttVisible"
      title="全厂非标项目排产与交付进度甘特看板 (ERP-GANTT)"
      size="86%"
      destroy-on-close
    >
      <div
        v-loading="globalGanttLoading"
        style="display: flex; flex-direction: column; gap: 20px;"
      >
        <div style="display: flex; justify-content: space-between; align-items: center; background: #f8fafc; padding: 12px 18px; border-radius: 6px; border: 1px solid #e2e8f0;">
          <div>
            <span style="font-weight: 700; color: #1e293b; font-size: 15px;">全厂在制非标装备交付矩阵</span>
            <span style="font-size: 12px; color: #64748b; margin-left: 10px;">
              共监控 {{ globalProjectsGantt.length }} 个机台项目排产 (45天标准基准)
            </span>
          </div>
          <el-button
            size="small"
            type="primary"
            plain
            @click="fetchGlobalGantt"
          >
            <el-icon><Refresh /></el-icon> 刷新排产数据
          </el-button>
        </div>

        <div
          v-for="prj in globalProjectsGantt"
          :key="prj.project_id"
          style="margin-bottom: 16px;"
        >
          <GanttChart
            :tasks="prj.tasks"
            :summary="prj.summary"
          />
        </div>

        <el-empty
          v-if="!globalGanttLoading && globalProjectsGantt.length === 0"
          description="暂无排产数据"
        />
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  TrendCharts,
  Money,
  Tickets,
  CircleCheck,
  OfficeBuilding,
  Search,
  Calendar,
  Document,
  Folder,
  Refresh,
  Promotion
} from '@element-plus/icons-vue'
import api from '@/api'
import GanttChart from '@/components/GanttChart.vue'

const router = useRouter()
const activeTab = ref('orders')
const quickJobNo = ref('')

// KPI 数据
const kpiData = reactive({
  totalAmount: 12800000,
  activeJobsCount: 14,
  onTimeRate: 98.5,
  customersCount: 26
})

// 订单列表
const ordersLoading = ref(false)
const ordersList = ref<any[]>([])
const orderSearch = reactive({ keyword: '' })

// 项目列表
const projectsLoading = ref(false)
const projectsList = ref<any[]>([])

// 伙伴列表
const partnersLoading = ref(false)
const partnersList = ref<any[]>([])

// 甘特图模块状态
const ganttTargetJobNo = ref('T26012')
const ganttLoading = ref(false)
const currentGanttData = ref<any>(null)

// 全厂甘特抽屉状态
const globalGanttVisible = ref(false)
const globalGanttLoading = ref(false)
const globalProjectsGantt = ref<any[]>([])

const getOrderStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    SUBMITTED: 'warning',
    CONFIRMED: 'success',
    REJECTED: 'danger',
    DELIVERED: 'primary'
  }
  return map[status] || 'info'
}

const getOrderStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿待审',
    SUBMITTED: '六部门审批中',
    CONFIRMED: '已确认生产',
    REJECTED: '已驳回',
    DELIVERED: '已全部交付'
  }
  return map[status] || status
}

const fetchOrders = async () => {
  ordersLoading.value = true
  try {
    const res: any = await api.get('/erp/orders', {
      params: {
        keyword: orderSearch.keyword || undefined,
        page: 1,
        size: 50
      }
    })
    ordersList.value = res?.items || []
    // 汇总合同金额
    if (ordersList.value.length > 0) {
      let sum = 0
      ordersList.value.forEach((o: any) => {
        sum += Number(o.total_amount || 0)
      })
      if (sum > 0) kpiData.totalAmount = sum
    }
  } catch (e) {
    console.error('获取销售订单列表失败', e)
  } finally {
    ordersLoading.value = false
  }
}

const fetchProjects = async () => {
  projectsLoading.value = true
  try {
    const res: any = await api.get('/erp/projects', {
      params: { page: 1, size: 50 }
    })
    projectsList.value = res?.items || []
    if (projectsList.value.length > 0) {
      kpiData.activeJobsCount = projectsList.value.length
    }
  } catch (e) {
    console.error('获取项目列表失败', e)
  } finally {
    projectsLoading.value = false
  }
}

const fetchPartners = async () => {
  partnersLoading.value = true
  try {
    const res: any = await api.get('/erp/partners', {
      params: { type: 'CUSTOMER', page: 1, size: 50 }
    })
    partnersList.value = res?.items || []
    if (partnersList.value.length > 0) {
      kpiData.customersCount = partnersList.value.length
    }
  } catch (e) {
    console.error('获取客户列表失败', e)
  } finally {
    partnersLoading.value = false
  }
}

const fetchTargetJobGantt = async () => {
  if (!ganttTargetJobNo.value.trim()) return
  ganttLoading.value = true
  try {
    const res: any = await api.get(`/erp/jobs/${ganttTargetJobNo.value.trim()}/gantt`)
    currentGanttData.value = res || null
  } catch (e) {
    console.error('获取单机甘特图失败', e)
    currentGanttData.value = null
  } finally {
    ganttLoading.value = false
  }
}

const loadJobGanttDirectly = (jobNo: string) => {
  ganttTargetJobNo.value = jobNo || 'T26012'
  activeTab.value = 'gantt'
  fetchTargetJobGantt()
}

const handleQuickSearch = () => {
  if (!quickJobNo.value.trim()) {
    ElMessage.warning('请输入作业号')
    return
  }
  goToJobChain(quickJobNo.value.trim())
}

const goToJobChain = (jobNo?: string) => {
  router.push({
    path: '/erp/job-chain',
    query: { job_no: jobNo || 'T26012' }
  })
}

const fetchGlobalGantt = async () => {
  globalGanttLoading.value = true
  try {
    const res: any = await api.get('/erp/projects/gantt')
    globalProjectsGantt.value = res || []
  } catch (e) {
    ElMessage.error('获取全厂项目排产甘特失败')
  } finally {
    globalGanttLoading.value = false
  }
}

const openGlobalGantt = () => {
  globalGanttVisible.value = true
  fetchGlobalGantt()
}

const handleGanttTaskClick = (task: any) => {
  ElMessage.info(`选中阶段 P${task.stage_no}: ${task.name} (${task.status})`)
}

const handleTabChange = (tabName: any) => {
  if (tabName === 'orders' && ordersList.value.length === 0) fetchOrders()
  else if (tabName === 'projects' && projectsList.value.length === 0) fetchProjects()
  else if (tabName === 'gantt' && !currentGanttData.value) fetchTargetJobGantt()
  else if (tabName === 'partners' && partnersList.value.length === 0) fetchPartners()
}

onMounted(() => {
  fetchOrders()
  fetchProjects()
  fetchPartners()
  fetchTargetJobGantt()
})
</script>

<style scoped>
.sales-management-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* KPI 卡片 */
.kpi-board-row .kpi-card {
  border-radius: 8px;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.kpi-board-row .kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
}

.kpi-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.kpi-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.kpi-title {
  font-size: 13px;
  color: #909399;
  font-weight: 500;
}

.kpi-val {
  font-size: 22px;
  font-weight: 700;
}

.highlight-money {
  color: #f56c6c;
}

.highlight-blue {
  color: #409eff;
}

.highlight-green {
  color: #67c23a;
}

.highlight-purple {
  color: #722ed1;
}

.kpi-sub {
  font-size: 11px;
  color: #c0c4cc;
}

.kpi-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}

.money-icon {
  background: #fef0f0;
  color: #f56c6c;
}

.job-icon {
  background: #ecf5ff;
  color: #409eff;
}

.rate-icon {
  background: #f0f9eb;
  color: #67c23a;
}

.cust-icon {
  background: #f9f0ff;
  color: #722ed1;
}

/* 主面板 */
.main-tabs-card {
  border-radius: 8px;
}

.card-header-flex {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-title {
  font-size: 16px;
  font-weight: 700;
  color: #303133;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sales-tabs {
  border-radius: 6px;
  border: 1px solid #ebeef5;
}

.tab-label-custom {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
}

.tab-content-box {
  padding: 12px 4px;
}

.table-actions-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.empty-text {
  color: #c0c4cc;
  font-size: 12px;
}
</style>
