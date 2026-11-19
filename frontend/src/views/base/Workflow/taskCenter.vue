<template>
  <div class="workflow-task-center-page">
    <!-- 顶部 4 大工作台看板 -->
    <el-row
      :gutter="12"
      class="stats-row"
    >
      <el-col
        :xs="12"
        :sm="6"
      >
        <el-card
          shadow="hover"
          class="stat-card"
          :class="{ 'active-tab-card': activeTab === 'todo' }"
          @click="activeTab = 'todo'"
        >
          <div class="stat-item">
            <div class="stat-icon icon-red">
              <el-badge
                :value="todoCount"
                :hidden="todoCount === 0"
                class="badge-item"
              >
                <el-icon><Bell /></el-icon>
              </el-badge>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                待办审批 (待我处理)
              </div>
              <div class="stat-value text-red">
                {{ todoCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="6"
      >
        <el-card
          shadow="hover"
          class="stat-card"
          :class="{ 'active-tab-card': activeTab === 'done' }"
          @click="activeTab = 'done'"
        >
          <div class="stat-item">
            <div class="stat-icon icon-green">
              <el-icon><Check /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                已办任务 (我已处理)
              </div>
              <div class="stat-value">
                {{ doneCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="6"
      >
        <el-card
          shadow="hover"
          class="stat-card"
          :class="{ 'active-tab-card': activeTab === 'my' }"
          @click="activeTab = 'my'"
        >
          <div class="stat-item">
            <div class="stat-icon icon-blue">
              <el-icon><Promotion /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                我发起的申请
              </div>
              <div class="stat-value">
                {{ myCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col
        :xs="12"
        :sm="6"
      >
        <el-card
          shadow="hover"
          class="stat-card"
          :class="{ 'active-tab-card': activeTab === 'cc' }"
          @click="activeTab = 'cc'"
        >
          <div class="stat-item">
            <div class="stat-icon icon-purple">
              <el-icon><Message /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-label">
                抄送待阅
              </div>
              <div class="stat-value">
                {{ ccCount }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 主工作区选项卡卡片 -->
    <el-card
      shadow="never"
      class="main-card"
    >
      <el-tabs
        v-model="activeTab"
        @tab-change="handleTabChange"
      >
        <!-- 1. 待办审批 Tab -->
        <el-tab-pane
          label="📝 待办审批"
          name="todo"
        >
          <div class="tab-toolbar">
            <el-input
              v-model="queryParams.keyword"
              placeholder="搜索审批标题 / 流程名称 / 发起人"
              prefix-icon="Search"
              clearable
              :style="isMobile ? 'width: 100%;' : 'width: 300px;'"
              @keyup.enter="loadData"
              @clear="loadData"
            />
            <el-button
              type="primary"
              icon="Search"
              @click="loadData"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="handleReset"
            >
              刷新
            </el-button>
          </div>

          <el-table
            v-if="!isMobile"
            v-loading="loading"
            :data="tableList"
            border
            stripe
            style="width: 100%; margin-top: 14px;"
          >
            <el-table-column
              prop="instance_title"
              label="审批单标题"
              min-width="260"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <span style="font-weight: 600; color: #303133;">{{ row.instance_title }}</span>
                <div style="font-size: 12px; color: #909399;">
                  流水号：{{ row.instance_code }}
                </div>
              </template>
            </el-table-column>

            <el-table-column
              prop="process_name"
              label="所属流程"
              min-width="180"
              show-overflow-tooltip
            />

            <el-table-column
              prop="node_name"
              label="当前待办环节"
              width="160"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="warning"
                  size="small"
                >
                  {{ row.node_name }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="initiator_name"
              label="发起人"
              width="110"
              align="center"
            />

            <el-table-column
              prop="created_at"
              label="到达时间"
              width="165"
              align="center"
            />

            <el-table-column
              label="操作"
              width="130"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  size="small"
                  icon="EditPen"
                  @click="openApproveModal(row)"
                >
                  办理审批
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div
            v-else
            v-loading="loading"
            class="mobile-task-list"
          >
            <el-empty
              v-if="tableList.length === 0"
              description="暂无待办审批任务"
            />
            <div
              v-for="row in tableList"
              :key="'mt-' + row.id"
              class="mobile-task-card"
              @click="openApproveModal(row)"
            >
              <div class="mtc-top">
                <span class="mtc-title">{{ row.instance_title }}</span>
                <el-tag
                  type="warning"
                  size="small"
                >
                  {{ row.node_name }}
                </el-tag>
              </div>
              <div class="mtc-meta">
                <span>流程：{{ row.process_name }}</span>
                <span>发起人：{{ row.initiator_name }} · {{ row.created_at }}</span>
              </div>
              <div
                class="mtc-actions"
                @click.stop
              >
                <el-button
                  type="primary"
                  size="small"
                  icon="EditPen"
                  @click="openApproveModal(row)"
                >
                  办理审批
                </el-button>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- 2. 已办任务 Tab -->
        <el-tab-pane
          label="✅ 已办任务"
          name="done"
        >
          <div class="tab-toolbar">
            <el-input
              v-model="queryParams.keyword"
              placeholder="搜索审批标题 / 流程名称 / 发起人"
              prefix-icon="Search"
              clearable
              :style="isMobile ? 'width: 100%;' : 'width: 300px;'"
              @keyup.enter="loadData"
              @clear="loadData"
            />
            <el-button
              type="primary"
              icon="Search"
              @click="loadData"
            >
              查询
            </el-button>
          </div>

          <el-table
            v-if="!isMobile"
            v-loading="loading"
            :data="tableList"
            border
            stripe
            style="width: 100%; margin-top: 14px;"
          >
            <el-table-column
              prop="instance_title"
              label="审批单标题"
              min-width="260"
              show-overflow-tooltip
            />
            <el-table-column
              prop="process_name"
              label="所属流程"
              min-width="180"
            />
            <el-table-column
              prop="node_name"
              label="经办环节"
              width="160"
              align="center"
            />
            <el-table-column
              prop="action"
              label="处理结果"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getActionTag(row.action)"
                  size="small"
                >
                  {{ getActionLabel(row.action) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="comment"
              label="我的审批意见"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="finish_time"
              label="处理时间"
              width="165"
              align="center"
            />
            <el-table-column
              label="操作"
              width="110"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="info"
                  link
                  size="small"
                  icon="View"
                  @click="openTimelineModal(row)"
                >
                  查看记录
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div
            v-else
            v-loading="loading"
            class="mobile-task-list"
          >
            <el-empty
              v-if="tableList.length === 0"
              description="暂无已办任务"
            />
            <div
              v-for="row in tableList"
              :key="'md-' + row.id"
              class="mobile-task-card"
              @click="openTimelineModal(row)"
            >
              <div class="mtc-top">
                <span class="mtc-title">{{ row.instance_title }}</span>
                <el-tag
                  :type="getActionTag(row.action)"
                  size="small"
                >
                  {{ getActionLabel(row.action) }}
                </el-tag>
              </div>
              <div class="mtc-meta">
                <span>{{ row.process_name }} · {{ row.node_name }}</span>
                <span v-if="row.comment">意见：{{ row.comment }}</span>
                <span>{{ row.finish_time }}</span>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- 3. 我发起的 Tab -->
        <el-tab-pane
          label="🚀 我发起的"
          name="my"
        >
          <div class="tab-toolbar">
            <el-input
              v-model="queryParams.keyword"
              placeholder="搜索标题 / 流水号 / 流程名"
              prefix-icon="Search"
              clearable
              :style="isMobile ? 'width: 100%;' : 'width: 300px;'"
              @keyup.enter="loadData"
              @clear="loadData"
            />
            <el-select
              v-model="queryParams.status"
              placeholder="流转状态"
              clearable
              style="width: 140px;"
              @change="loadData"
            >
              <el-option
                label="流转中"
                value="RUNNING"
              />
              <el-option
                label="审批通过"
                value="PASSED"
              />
              <el-option
                label="已被驳回"
                value="REJECTED"
              />
              <el-option
                label="已撤销"
                value="CANCELLED"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="loadData"
            >
              查询
            </el-button>
          </div>

          <el-table
            v-if="!isMobile"
            v-loading="loading"
            :data="tableList"
            border
            stripe
            style="width: 100%; margin-top: 14px;"
          >
            <el-table-column
              prop="title"
              label="申请单标题"
              min-width="260"
              show-overflow-tooltip
            />
            <el-table-column
              prop="process_name"
              label="流程名称"
              min-width="180"
            />
            <el-table-column
              prop="current_node_name"
              label="当前停留环节"
              width="160"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  type="info"
                >
                  {{ row.current_node_name || '流转中' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="流程状态"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getStatusTag(row.status)"
                  size="small"
                >
                  {{ getStatusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="start_time"
              label="发起时间"
              width="165"
              align="center"
            />
            <el-table-column
              label="操作"
              width="180"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  icon="View"
                  @click="openTimelineModal(row)"
                >
                  流转进度
                </el-button>
                <el-button
                  v-if="row.status === 'RUNNING'"
                  type="danger"
                  link
                  size="small"
                  icon="CloseBold"
                  @click="handleCancelInstance(row)"
                >
                  撤回申请
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div
            v-else
            v-loading="loading"
            class="mobile-task-list"
          >
            <el-empty
              v-if="tableList.length === 0"
              description="暂无我发起的申请"
            />
            <div
              v-for="row in tableList"
              :key="'mm-' + row.id"
              class="mobile-task-card"
              @click="openTimelineModal(row)"
            >
              <div class="mtc-top">
                <span class="mtc-title">{{ row.title }}</span>
                <el-tag
                  :type="getStatusTag(row.status)"
                  size="small"
                >
                  {{ getStatusLabel(row.status) }}
                </el-tag>
              </div>
              <div class="mtc-meta">
                <span>{{ row.process_name }} · 当前：{{ row.current_node_name || '流转中' }}</span>
                <span>发起时间：{{ row.start_time }}</span>
              </div>
              <div
                class="mtc-actions"
                @click.stop
              >
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="openTimelineModal(row)"
                >
                  流转进度
                </el-button>
                <el-button
                  v-if="row.status === 'RUNNING'"
                  type="danger"
                  link
                  size="small"
                  @click="handleCancelInstance(row)"
                >
                  撤回申请
                </el-button>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- 4. 抄送待阅 Tab -->
        <el-tab-pane
          label="📬 抄送待阅"
          name="cc"
        >
          <div class="tab-toolbar">
            <el-input
              v-model="queryParams.keyword"
              placeholder="搜索审批标题 / 流程名称"
              prefix-icon="Search"
              clearable
              :style="isMobile ? 'width: 100%;' : 'width: 300px;'"
              @keyup.enter="loadData"
              @clear="loadData"
            />
            <el-button
              type="primary"
              icon="Search"
              @click="loadData"
            >
              查询
            </el-button>
          </div>

          <el-table
            v-if="!isMobile"
            v-loading="loading"
            :data="tableList"
            border
            stripe
            style="width: 100%; margin-top: 14px;"
          >
            <el-table-column
              prop="instance_title"
              label="审批单标题"
              min-width="260"
              show-overflow-tooltip
            />
            <el-table-column
              prop="process_name"
              label="所属流程"
              min-width="180"
            />
            <el-table-column
              prop="initiator_name"
              label="发起人"
              width="110"
              align="center"
            />
            <el-table-column
              prop="created_at"
              label="抄送时间"
              width="165"
              align="center"
            />
            <el-table-column
              label="操作"
              width="110"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  icon="View"
                  @click="openTimelineModal(row)"
                >
                  查看详情
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div
            v-else
            v-loading="loading"
            class="mobile-task-list"
          >
            <el-empty
              v-if="tableList.length === 0"
              description="暂无抄送待阅"
            />
            <div
              v-for="row in tableList"
              :key="'mc-' + row.id"
              class="mobile-task-card"
              @click="openTimelineModal(row)"
            >
              <div class="mtc-top">
                <span class="mtc-title">{{ row.instance_title }}</span>
                <el-tag
                  type="info"
                  size="small"
                >
                  抄送
                </el-tag>
              </div>
              <div class="mtc-meta">
                <span>{{ row.process_name }}</span>
                <span>发起人：{{ row.initiator_name }} · {{ row.created_at }}</span>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>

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

    <!-- 全功能审批与时间轴详情弹窗 -->
    <el-dialog
      v-model="approveModalVisible"
      :title="modalTitle"
      :width="isMobile ? '95%' : '920px'"
      :top="isMobile ? '3vh' : '5vh'"
      append-to-body
      destroy-on-close
    >
      <div
        v-if="activeTimelineData"
        class="approve-modal-container"
      >
        <!-- 头部概览条 -->
        <div class="modal-summary-banner">
          <div class="summary-col">
            <span class="label">单据标题：</span>
            <span class="val font-bold">{{ activeTimelineData.instance.title }}</span>
          </div>
          <div class="summary-col">
            <span class="label">发起人：</span>
            <span class="val">{{ activeTimelineData.instance.initiator_name }} ({{ activeTimelineData.instance.initiator_dept || '技术中心' }})</span>
          </div>
          <div class="summary-col">
            <span class="label">发起时间：</span>
            <span class="val">{{ activeTimelineData.instance.start_time }}</span>
          </div>
          <div class="summary-col">
            <span class="label">单据状态：</span>
            <el-tag
              :type="getStatusTag(activeTimelineData.instance.status)"
              size="small"
            >
              {{ getStatusLabel(activeTimelineData.instance.status) }}
            </el-tag>
          </div>
        </div>

        <el-row
          :gutter="20"
          style="margin-top: 16px;"
        >
          <!-- 左侧：表单实体数据渲染 (DynamicForm) -->
          <el-col
            :xs="24"
            :md="14"
          >
            <div class="form-preview-card">
              <div class="card-title">
                <el-icon><Document /></el-icon> 业务填报详情
              </div>
              <div class="form-body-scroll">
                <DynamicForm
                  v-if="modalFormSchema"
                  :schema="modalFormSchema"
                  :model-value="activeTimelineData.instance.form_data"
                  @update:model-value="handleFormDataUpdate"
                />
                <div
                  v-else
                  class="raw-data-box"
                >
                  <pre>{{ JSON.stringify(activeTimelineData.instance.form_data, null, 2) }}</pre>
                </div>
              </div>
            </div>
          </el-col>

          <!-- 右侧：流转时间线 Timeline -->
          <el-col
            :xs="24"
            :md="10"
          >
            <div class="timeline-card">
              <div class="card-title">
                <el-icon><Timer /></el-icon> 流转历程时间轴
              </div>
              <div class="timeline-body-scroll">
                <el-timeline>
                  <el-timeline-item
                    v-for="t in activeTimelineData.tasks"
                    :key="t.id"
                    :type="getTimelineItemType(t.status, t.action)"
                    :color="getTimelineItemColor(t.status, t.action)"
                    :timestamp="t.finish_time || t.claim_time || t.created_at"
                  >
                    <div class="timeline-node-content">
                      <div class="node-name-row">
                        <span class="node-name">{{ t.node_name }}</span>
                        <el-tag
                          size="small"
                          :type="getActionTag(t.action || t.status)"
                        >
                          {{ getActionLabel(t.action || t.status) }}
                        </el-tag>
                      </div>
                      <div class="handler-name">
                        处理人：{{ t.assignee_name }}
                      </div>
                      <div
                        v-if="t.comment"
                        class="comment-box"
                      >
                        意见：{{ t.comment }}
                      </div>
                    </div>
                  </el-timeline-item>
                </el-timeline>
              </div>
            </div>
          </el-col>
        </el-row>

        <!-- 底部审批操作区 (仅当当前处于待办且存在待审批任务时呈现) -->
        <div
          v-if="isProcessingTodo && activeTimelineData.current_task"
          class="approve-action-section"
        >
          <div class="quick-comments-bar">
            <span class="quick-label">快捷常用意见：</span>
            <el-tag
              v-for="phrase in quickPhrases"
              :key="phrase"
              size="small"
              class="phrase-tag"
              @click="approveComment = phrase"
            >
              {{ phrase }}
            </el-tag>
          </div>

          <el-input
            v-model="approveComment"
            type="textarea"
            :rows="3"
            placeholder="请在此输入您的审批意见或批注..."
            style="margin-top: 10px;"
          />

          <!-- 转办选人 -->
          <div
            v-if="selectedAction === 'TRANSFER'"
            class="transfer-row"
          >
            <span style="font-size: 13px; color: #606266;">转办目标员工：</span>
            <el-button
              size="small"
              type="primary"
              plain
              @click="userSelectVisible = true"
            >
              {{ transferUser ? transferUser.name : '点击选择转办员工' }}
            </el-button>
          </div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer-actions">
          <el-button @click="approveModalVisible = false">
            关闭
          </el-button>
          <template v-if="isProcessingTodo && activeTimelineData?.current_task">
            <el-button
              type="danger"
              :loading="actionLoading"
              icon="Close"
              @click="handleDoApprove('REJECT')"
            >
              驳回流程
            </el-button>
            <el-button
              type="warning"
              :loading="actionLoading"
              icon="Right"
              @click="handleDoApprove('TRANSFER')"
            >
              转交他人
            </el-button>
            <el-button
              type="success"
              :loading="actionLoading"
              icon="Check"
              @click="handleDoApprove('PASS')"
            >
              同意并通过
            </el-button>
          </template>
        </div>
      </template>
    </el-dialog>

    <!-- 转办人员选择弹窗 -->
    <UserSelectDialog
      v-model="userSelectVisible"
      :multiple="false"
      title="选择转办接收员工"
      @confirm="handleTransferUserConfirm"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import DynamicForm from '@/components/DynamicForm.vue'
import UserSelectDialog from '@/components/UserSelectDialog.vue'
import { useMobile } from '@/composables/useMobile'

const { isMobile } = useMobile()

const activeTab = ref('todo')
const loading = ref(false)
const actionLoading = ref(false)

const todoCount = ref(0)
const doneCount = ref(0)
const myCount = ref(0)
const ccCount = ref(0)

const tableList = ref<any[]>([])
const totalCount = ref(0)

const queryParams = reactive({
  page: 1,
  size: 20,
  keyword: '',
  status: ''
})

// 审批与时间线弹窗状态
const approveModalVisible = ref(false)
const isProcessingTodo = ref(false)
const modalTitle = ref('审批详情')
const activeTimelineData = ref<any>(null)
const modalFormSchema = ref<any>(null)
const updatedFormData = ref<any>({})

const approveComment = ref('同意，按方案执行')
const selectedAction = ref('PASS')
const transferUser = ref<any>(null)
const userSelectVisible = ref(false)

// 常用审批快捷词
const quickPhrases = [
  '同意，方案完备可行',
  '试验数据齐全，予以批准',
  '经审核符合设计标准',
  '试验压力超标，请复验核准',
  '资料存在缺失，驳回补充'
]

// 状态与动作标签转换
const getActionTag = (action: string) => {
  if (action === 'PASS' || action === 'AGREED') return 'success'
  if (action === 'REJECT' || action === 'REJECTED') return 'danger'
  if (action === 'TRANSFER' || action === 'TRANSFERRED') return 'warning'
  if (action === 'SUBMIT') return 'primary'
  if (action === 'PENDING') return 'warning'
  return 'info'
}

const getActionLabel = (action: string) => {
  const map: Record<string, string> = {
    PASS: '同意通过',
    AGREED: '同意通过',
    REJECT: '已驳回',
    REJECTED: '已驳回',
    TRANSFER: '已转办',
    TRANSFERRED: '已转办',
    SUBMIT: '提交申请',
    PENDING: '待处理',
    CC_READ: '已抄送',
    CANCEL: '已撤回'
  }
  return map[action] || action || '处理中'
}

const getStatusTag = (status: string) => {
  if (status === 'PASSED') return 'success'
  if (status === 'RUNNING') return 'primary'
  if (status === 'REJECTED') return 'danger'
  if (status === 'CANCELLED') return 'info'
  return 'info'
}

const getStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    RUNNING: '审批流转中',
    PASSED: '全部通过(办结)',
    REJECTED: '已被驳回',
    CANCELLED: '已撤销'
  }
  return map[status] || status
}

const getTimelineItemType = (status: string, action: string) => {
  if (action === 'PASS' || status === 'AGREED') return 'success'
  if (action === 'REJECT' || status === 'REJECTED') return 'danger'
  if (status === 'PENDING') return 'warning'
  return 'primary'
}

const getTimelineItemColor = (status: string, action: string) => {
  if (action === 'PASS' || status === 'AGREED') return '#67c23a'
  if (action === 'REJECT' || status === 'REJECTED') return '#f56c6c'
  if (status === 'PENDING') return '#e6a23c'
  return '#409eff'
}

// 刷新统计指标
const loadCounts = async () => {
  try {
    const [t, d, m, c]: any = await Promise.all([
      api.get('/workflow/tasks/todo?size=1'),
      api.get('/workflow/tasks/done?size=1'),
      api.get('/workflow/tasks/my-instances?size=1'),
      api.get('/workflow/tasks/cc?size=1')
    ])
    todoCount.value = t?.total || 0
    doneCount.value = d?.total || 0
    myCount.value = m?.total || 0
    ccCount.value = c?.total || 0
  } catch (err) {
    console.error('统计加载失败:', err)
  }
}

// 分页拉取表格数据
const loadData = async () => {
  loading.value = true
  try {
    let url = '/workflow/tasks/todo'
    if (activeTab.value === 'done') url = '/workflow/tasks/done'
    if (activeTab.value === 'my') url = '/workflow/tasks/my-instances'
    if (activeTab.value === 'cc') url = '/workflow/tasks/cc'

    const params: any = {
      page: queryParams.page,
      size: queryParams.size
    }
    if (queryParams.keyword) params.keyword = queryParams.keyword
    if (queryParams.status && activeTab.value === 'my') params.status = queryParams.status

    const res: any = await api.get(url, { params })
    if (res) {
      tableList.value = res.items || []
      totalCount.value = res.total || 0
    }
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '加载任务失败')
  } finally {
    loading.value = false
  }
}

const handleTabChange = () => {
  queryParams.page = 1
  queryParams.keyword = ''
  queryParams.status = ''
  loadData()
  loadCounts()
}

const handleReset = () => {
  queryParams.keyword = ''
  queryParams.page = 1
  loadData()
  loadCounts()
}

// 打开“办理审批”弹窗
const openApproveModal = async (row: any) => {
  isProcessingTodo.value = true
  modalTitle.value = `办理审批 - ${row.instance_title}`
  approveComment.value = '同意，按方案执行'
  selectedAction.value = 'PASS'
  transferUser.value = null
  await loadInstanceTimelineData(row.instance_id)
  approveModalVisible.value = true
}

// 打开“查看流转进度”弹窗
const openTimelineModal = async (row: any) => {
  isProcessingTodo.value = false
  const instId = row.instance_id || row.id
  modalTitle.value = `流转历程 - ${row.instance_title || row.title}`
  await loadInstanceTimelineData(instId)
  approveModalVisible.value = true
}

// 拉取实例时间轴与关联表单 Schema
const loadInstanceTimelineData = async (instanceId: number) => {
  try {
    const res: any = await api.get(`/workflow/instance/${instanceId}/timeline`)
    if (res) {
      activeTimelineData.value = res
      updatedFormData.value = { ...(res.instance.form_data || {}) }

      // 尝试拉取表单 Schema
      if (res.process.form_code) {
        try {
          const formsRes: any = await api.get('/forms?size=100')
          const target = (formsRes.items || []).find((f: any) => f.form_code === res.process.form_code)
          if (target && target.form_schema) {
            modalFormSchema.value = target.form_schema
          }
        } catch {
          modalFormSchema.value = null
        }
      } else {
        modalFormSchema.value = null
      }
    }
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '加载流转详情失败')
  }
}

const handleFormDataUpdate = (val: any) => {
  updatedFormData.value = val
}

// 转办人员选定
const handleTransferUserConfirm = (users: any[]) => {
  if (users && users.length > 0) {
    transferUser.value = users[0]
    ElMessage.success(`已选定转办目标员工：${users[0].name}`)
  }
}

// 执行审批流转 (PASS / REJECT / TRANSFER)
const handleDoApprove = async (action: string) => {
  if (!activeTimelineData.value?.current_task) return

  if (action === 'TRANSFER' && !transferUser.value) {
    selectedAction.value = 'TRANSFER'
    userSelectVisible.value = true
    ElMessage.info('请先选择转办接收员工')
    return
  }

  const actionText = action === 'PASS' ? '同意' : (action === 'REJECT' ? '驳回' : '转办')
  ElMessageBox.confirm(`确认执行【${actionText}】操作吗？`, '审批确认', {
    confirmButtonText: '确定执行',
    cancelButtonText: '取消',
    type: action === 'REJECT' ? 'warning' : 'info'
  }).then(async () => {
    actionLoading.value = true
    try {
      await api.post(`/workflow/tasks/${activeTimelineData.value.current_task.id}/approve`, {
        action,
        comment: approveComment.value,
        transfer_user_id: transferUser.value?.id || undefined,
        updated_form_data: updatedFormData.value
      })
      ElMessage.success(`审批【${actionText}】处理成功！`)
      approveModalVisible.value = false
      loadData()
      loadCounts()
    } catch (err: any) {
      ElMessage.error(err.response?.data?.detail || err.message || '审批处理失败')
    } finally {
      actionLoading.value = false
    }
  })
}

// 发起人撤销流程实例
const handleCancelInstance = (row: any) => {
  ElMessageBox.prompt('请输入撤销原因说明：', '撤回申请确认', {
    confirmButtonText: '确定撤回',
    cancelButtonText: '取消',
    inputPlaceholder: '如：数据有误需重新提交'
  }).then(async ({ value }) => {
    try {
      await api.post(`/workflow/instance/${row.id}/cancel?comment=${encodeURIComponent(value || '发起人主动撤回')}`)
      ElMessage.success('流程实例已撤回')
      loadData()
      loadCounts()
    } catch (err: any) {
      ElMessage.error(err.response?.data?.detail || err.message || '撤回失败')
    }
  })
}

onMounted(() => {
  loadData()
  loadCounts()
})
</script>

<style scoped>
.workflow-task-center-page {
  padding: 16px;
  background: #f0f2f5;
  min-height: calc(100vh - 52px);
}

.stats-row {
  margin-bottom: 16px;
}

.stat-card {
  border-radius: 8px;
  border: 1px solid transparent;
  cursor: pointer;
  transition: all 0.2s;
}

.stat-card:hover {
  transform: translateY(-2px);
}

.active-tab-card {
  border-color: #409eff;
  box-shadow: 0 0 10px rgba(64, 158, 255, 0.25);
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

.icon-red { background: #fef0f0; color: #f56c6c; }
.icon-green { background: #f0f9eb; color: #67c23a; }
.icon-blue { background: #ecf5ff; color: #409eff; }
.icon-purple { background: #f4f4f5; color: #909399; }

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

.text-red {
  color: #f56c6c;
}

.main-card {
  border-radius: 8px;
}

.tab-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

/* 审批弹窗样式 */
.approve-modal-container {
  max-height: 68vh;
  overflow-y: auto;
  padding: 4px 8px;
}

.modal-summary-banner {
  background: #f8fafc;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px 16px;
  display: flex;
  flex-wrap: wrap;
  gap: 20px;
}

.summary-col {
  font-size: 13px;
}

.summary-col .label {
  color: #909399;
}

.summary-col .val {
  color: #303133;
}

.font-bold {
  font-weight: 600;
}

.form-preview-card, .timeline-card {
  background: #ffffff;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 14px;
  height: 380px;
  display: flex;
  flex-direction: column;
}

.card-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.form-body-scroll, .timeline-body-scroll {
  flex: 1;
  overflow-y: auto;
  padding-right: 6px;
}

.timeline-node-content {
  font-size: 12px;
}

.node-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.node-name {
  font-weight: 600;
  color: #303133;
}

.handler-name {
  color: #606266;
}

.comment-box {
  margin-top: 4px;
  background: #f8fafc;
  border-left: 3px solid #409eff;
  padding: 4px 8px;
  color: #606266;
  border-radius: 2px;
}

.approve-action-section {
  margin-top: 16px;
  background: #fdfdfd;
  border: 1px dashed #dcdfe6;
  border-radius: 6px;
  padding: 14px;
}

.quick-comments-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.quick-label {
  font-size: 12px;
  color: #909399;
}

.phrase-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.phrase-tag:hover {
  background: #ecf5ff;
  color: #409eff;
}

.transfer-row {
  margin-top: 10px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.dialog-footer-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  flex-wrap: wrap;
}

.mobile-task-list {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.mobile-task-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 12px;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
}

.mtc-top {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 8px;
  margin-bottom: 6px;
}

.mtc-title {
  font-size: 14px;
  font-weight: 600;
  color: #1e293b;
  flex: 1;
}

.mtc-meta {
  display: flex;
  flex-direction: column;
  gap: 3px;
  font-size: 12px;
  color: #64748b;
}

.mtc-actions {
  margin-top: 8px;
  padding-top: 8px;
  border-top: 1px dashed #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

@media (max-width: 767px) {
  .stat-card {
    margin-bottom: 10px;
  }
  .form-preview-card,
  .timeline-card {
    height: auto;
    max-height: none;
    margin-bottom: 12px;
  }
  .pagination-container {
    justify-content: center;
  }
}
</style>
