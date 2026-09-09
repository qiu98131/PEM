<template>
  <div class="message-view-container">
    <div class="main-card">
      <el-tabs
        v-model="activeTab"
        class="message-tabs"
        @tab-change="handleTabChange"
      >
        <!-- ==================== Tab 1: 我的个人收件箱 ==================== -->
        <el-tab-pane
          label="我的收件箱"
          name="inbox"
        >
          <!-- 筛选与操作栏 -->
          <div class="filter-bar">
            <el-input
              v-model="inboxQuery.keyword"
              placeholder="搜索消息标题 / 内容 / 发送人..."
              prefix-icon="Search"
              clearable
              style="width: 280px"
              @keyup.enter="fetchInbox"
            />
            <el-select
              v-model="inboxQuery.msg_type"
              placeholder="消息分类"
              clearable
              style="width: 140px"
              @change="fetchInbox"
            >
              <el-option
                label="全部分类"
                :value="undefined"
              />
              <el-option
                label="系统通知"
                value="SYSTEM"
              />
              <el-option
                label="车间工单"
                value="WORK_ORDER"
              />
              <el-option
                label="质检预警"
                value="QUALITY_ALERT"
              />
              <el-option
                label="流程审批"
                value="APPROVAL"
              />
              <el-option
                label="其他"
                value="OTHER"
              />
            </el-select>
            <el-select
              v-model="inboxQuery.is_read"
              placeholder="阅读状态"
              clearable
              style="width: 120px"
              @change="fetchInbox"
            >
              <el-option
                label="全部"
                :value="undefined"
              />
              <el-option
                label="仅未读"
                :value="false"
              />
              <el-option
                label="仅已读"
                :value="true"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="fetchInbox"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="resetInboxQuery"
            >
              重置
            </el-button>
            <div class="spacer" />
            <el-button
              type="success"
              plain
              icon="Check"
              @click="handleMarkAllRead"
            >
              全部标为已读
            </el-button>
          </div>

          <!-- 收件箱列表 -->
          <el-table
            v-loading="inboxLoading"
            :data="inboxData"
            row-key="user_message_id"
            stripe
            border
            style="width: 100%"
          >
            <el-table-column
              width="60"
              align="center"
            >
              <template #default="{ row }">
                <span
                  :class="['read-dot', row.is_read ? 'is-read' : 'is-unread']"
                  :title="row.is_read ? '已读' : '未读'"
                />
              </template>
            </el-table-column>
            <el-table-column
              prop="priority"
              label="紧急度"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getPriorityTag(row.priority)"
                  effect="dark"
                  size="small"
                >
                  {{ getPriorityLabel(row.priority) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="type"
              label="消息分类"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="getTypeTag(row.type)">
                  {{ getTypeLabel(row.type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="title"
              label="消息标题"
              min-width="240"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <span
                  :class="['message-title', { unread: !row.is_read }]"
                  @click="handleViewDetail(row)"
                >
                  {{ row.title }}
                </span>
              </template>
            </el-table-column>
            <el-table-column
              prop="sender_name"
              label="发送人"
              width="120"
              align="center"
            />
            <el-table-column
              prop="send_time"
              label="接收时间"
              width="170"
              align="center"
            >
              <template #default="{ row }">
                {{ formatDateTime(row.send_time) }}
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="160"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  icon="View"
                  @click="handleViewDetail(row)"
                >
                  查看
                </el-button>
                <el-button
                  v-if="!row.is_read"
                  type="success"
                  link
                  icon="Check"
                  @click="handleMarkRead(row)"
                >
                  已读
                </el-button>
                <el-button
                  type="danger"
                  link
                  icon="Delete"
                  @click="handleDeleteMyMsg(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页 -->
          <div class="pagination-footer">
            <el-pagination
              v-model:current-page="inboxPagination.page"
              v-model:page-size="inboxPagination.size"
              :total="inboxPagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchInbox"
              @current-change="fetchInbox"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 2: 消息发布与监控 (管理员) ==================== -->
        <el-tab-pane
          label="消息发布与触达管理"
          name="admin"
        >
          <div class="filter-bar">
            <el-input
              v-model="adminQuery.keyword"
              placeholder="搜索发布标题 / 内容..."
              prefix-icon="Search"
              clearable
              style="width: 280px"
              @keyup.enter="fetchAdminMessages"
            />
            <el-select
              v-model="adminQuery.msg_type"
              placeholder="消息分类"
              clearable
              style="width: 140px"
              @change="fetchAdminMessages"
            >
              <el-option
                label="全部分类"
                :value="undefined"
              />
              <el-option
                label="系统通知"
                value="SYSTEM"
              />
              <el-option
                label="车间工单"
                value="WORK_ORDER"
              />
              <el-option
                label="质检预警"
                value="QUALITY_ALERT"
              />
              <el-option
                label="流程审批"
                value="APPROVAL"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="fetchAdminMessages"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="resetAdminQuery"
            >
              重置
            </el-button>
            <div class="spacer" />
            <el-button
              type="primary"
              icon="Plus"
              @click="openPublishDialog"
            >
              发布新消息 / 全员公告
            </el-button>
          </div>

          <!-- 发送记录表格 -->
          <el-table
            v-loading="adminLoading"
            :data="adminData"
            row-key="id"
            stripe
            border
            style="width: 100%"
          >
            <el-table-column
              prop="id"
              label="ID"
              width="70"
              align="center"
            />
            <el-table-column
              prop="priority"
              label="紧急度"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getPriorityTag(row.priority)"
                  effect="dark"
                  size="small"
                >
                  {{ getPriorityLabel(row.priority) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="type"
              label="分类"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="getTypeTag(row.type)">
                  {{ getTypeLabel(row.type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="title"
              label="消息标题"
              min-width="220"
              show-overflow-tooltip
            />
            <el-table-column
              prop="send_type"
              label="触达范围"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.send_type === 'ALL' ? 'danger' : 'info'"
                  effect="plain"
                >
                  {{ row.send_type === 'ALL' ? '全员广播' : (row.send_type === 'DEPT' ? '指定部门' : '指定人员') }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="is_dingtalk_push"
              label="钉钉工作通知"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="row.is_dingtalk_push ? 'success' : 'info'">
                  {{ row.is_dingtalk_push ? '已同步推送' : '站内信' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="已读进度 / 触达率"
              width="180"
              align="center"
            >
              <template #default="{ row }">
                <div class="read-progress">
                  <el-progress
                    :percentage="row.total_target_count > 0 ? Math.round((row.read_count / row.total_target_count) * 100) : 100"
                    :status="row.read_count === row.total_target_count ? 'success' : ''"
                  />
                  <div class="progress-text">
                    {{ row.read_count }} / {{ row.total_target_count }} 已读
                  </div>
                </div>
              </template>
            </el-table-column>
            <el-table-column
              prop="send_time"
              label="发布时间"
              width="170"
              align="center"
            >
              <template #default="{ row }">
                {{ formatDateTime(row.send_time) }}
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="120"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  type="danger"
                  link
                  icon="Delete"
                  @click="handleDeleteAdminMsg(row)"
                >
                  撤回/删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页 -->
          <div class="pagination-footer">
            <el-pagination
              v-model:current-page="adminPagination.page"
              v-model:page-size="adminPagination.size"
              :total="adminPagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchAdminMessages"
              @current-change="fetchAdminMessages"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <!-- ==================== 消息详情抽屉 ==================== -->
    <el-drawer
      v-model="detailDrawerVisible"
      title="消息详情"
      size="540px"
      destroy-on-close
    >
      <div
        v-if="currentMsg"
        class="msg-detail-wrapper"
      >
        <div class="detail-header">
          <div class="header-tags">
            <el-tag
              :type="getPriorityTag(currentMsg.priority)"
              effect="dark"
              size="small"
            >
              {{ getPriorityLabel(currentMsg.priority) }}
            </el-tag>
            <el-tag :type="getTypeTag(currentMsg.type)">
              {{ getTypeLabel(currentMsg.type) }}
            </el-tag>
          </div>
          <h3 class="detail-title">
            {{ currentMsg.title }}
          </h3>
          <div class="detail-meta">
            <span>发送人：<strong>{{ currentMsg.sender_name }}</strong></span>
            <span>发送时间：{{ formatDateTime(currentMsg.send_time) }}</span>
          </div>
        </div>

        <el-divider />

        <div class="detail-content">
          <p class="content-text">
            {{ currentMsg.content }}
          </p>
        </div>

        <div
          v-if="currentMsg.link_url"
          class="detail-action"
        >
          <el-button
            type="primary"
            icon="Right"
            @click="handleNavigate(currentMsg.link_url)"
          >
            点击直接前往关联业务页面
          </el-button>
        </div>
      </div>
    </el-drawer>

    <!-- ==================== 发布新消息弹窗 ==================== -->
    <el-dialog
      v-model="publishDialogVisible"
      title="发布新系统通知 / 工作消息"
      width="640px"
      destroy-on-close
    >
      <el-form
        ref="publishFormRef"
        :model="publishForm"
        :rules="publishRules"
        label-width="110px"
      >
        <el-form-item
          label="消息标题"
          prop="title"
        >
          <el-input
            v-model="publishForm.title"
            placeholder="请输入通知标题"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="消息分类"
              prop="type"
            >
              <el-select
                v-model="publishForm.type"
                style="width: 100%"
              >
                <el-option
                  label="系统通知 (SYSTEM)"
                  value="SYSTEM"
                />
                <el-option
                  label="车间工单 (WORK_ORDER)"
                  value="WORK_ORDER"
                />
                <el-option
                  label="质检预警 (QUALITY_ALERT)"
                  value="QUALITY_ALERT"
                />
                <el-option
                  label="流程审批 (APPROVAL)"
                  value="APPROVAL"
                />
                <el-option
                  label="其他 (OTHER)"
                  value="OTHER"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="紧急程度"
              prop="priority"
            >
              <el-select
                v-model="publishForm.priority"
                style="width: 100%"
              >
                <el-option
                  label="普通 (NORMAL)"
                  value="NORMAL"
                />
                <el-option
                  label="紧急 (HIGH)"
                  value="HIGH"
                />
                <el-option
                  label="次要 (LOW)"
                  value="LOW"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="触达范围"
          prop="send_type"
        >
          <el-radio-group v-model="publishForm.send_type">
            <el-radio label="ALL">
              全员广播 (203人)
            </el-radio>
            <el-radio label="DEPT">
              指定部门
            </el-radio>
            <el-radio label="USER">
              指定员工
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          v-if="publishForm.send_type === 'DEPT'"
          label="选择部门"
          prop="target_ids"
        >
          <el-select
            v-model="publishForm.target_ids"
            multiple
            placeholder="请选择接收部门"
            style="width: 100%"
          >
            <el-option
              v-for="d in departmentList"
              :key="d.id"
              :label="d.name"
              :value="d.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          v-if="publishForm.send_type === 'USER'"
          label="选择员工"
          prop="target_ids"
        >
          <el-select
            v-model="publishForm.target_ids"
            multiple
            filterable
            collapse-tags
            collapse-tags-tooltip
            placeholder="请选择接收员工 (支持搜索工号/姓名)"
            style="width: 100%"
          >
            <el-option
              v-for="u in userList"
              :key="u.id"
              :label="`${u.name || u.username} (${u.username})`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="关联跳转链接">
          <el-input
            v-model="publishForm.link_url"
            placeholder="如：/work-orders 或 /pressure-test"
          />
        </el-form-item>

        <el-form-item label="钉钉工作通知">
          <el-checkbox v-model="publishForm.is_dingtalk_push">
            同步推送钉钉 action_card 工作通知（携带跳转链接与深层卡片）
          </el-checkbox>
        </el-form-item>

        <el-form-item
          label="消息正文"
          prop="content"
        >
          <el-input
            v-model="publishForm.content"
            type="textarea"
            :rows="5"
            placeholder="请输入详细正文内容..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="publishDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="publishing"
          @click="submitPublish"
        >
          确认发布并派发
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

const router = useRouter()
const activeTab = ref('inbox')
const inboxLoading = ref(false)
const adminLoading = ref(false)
const publishing = ref(false)

// ==================== 收件箱 ====================
const inboxData = ref<any[]>([])
const inboxQuery = reactive<any>({
  keyword: '',
  msg_type: undefined,
  is_read: undefined
})
const inboxPagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

const detailDrawerVisible = ref(false)
const currentMsg = ref<any>(null)

// ==================== 管理员发布 ====================
const adminData = ref<any[]>([])
const adminQuery = reactive<any>({
  keyword: '',
  msg_type: undefined
})
const adminPagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

const publishDialogVisible = ref(false)
const publishFormRef = ref<FormInstance>()
const publishForm = reactive<any>({
  title: '',
  content: '',
  type: 'SYSTEM',
  priority: 'NORMAL',
  send_type: 'ALL',
  target_ids: [],
  is_dingtalk_push: true,
  link_url: ''
})

const publishRules: FormRules = {
  title: [{ required: true, message: '请输入消息标题', trigger: 'blur' }],
  content: [{ required: true, message: '请输入正文内容', trigger: 'blur' }]
}

const departmentList = ref<any[]>([])
const userList = ref<any[]>([])

// ==================== 数据请求 ====================
const fetchInbox = async () => {
  inboxLoading.value = true
  try {
    const params = {
      page: inboxPagination.page,
      size: inboxPagination.size,
      ...inboxQuery
    }
    const res = await api.get('/messages/my', { params })
    inboxData.value = res.items || []
    inboxPagination.total = res.total || 0
  } catch (e: any) {
    ElMessage.error('获取收件箱消息失败')
  } finally {
    inboxLoading.value = false
  }
}

const fetchAdminMessages = async () => {
  adminLoading.value = true
  try {
    const params = {
      page: adminPagination.page,
      size: adminPagination.size,
      ...adminQuery
    }
    const res = await api.get('/messages/admin/page', { params })
    adminData.value = res.items || []
    adminPagination.total = res.total || 0
  } catch (e: any) {
    ElMessage.error('获取发布历史失败')
  } finally {
    adminLoading.value = false
  }
}

const fetchDepartmentsAndUsers = async () => {
  try {
    const dRes = await api.get('/organizes/list')
    departmentList.value = dRes || []
    const uRes = await api.get('/users/all')
    userList.value = uRes || []
  } catch (e: any) {
    console.error('获取部门/员工失败:', e)
  }
}

const handleTabChange = (tabName: string) => {
  if (tabName === 'inbox') fetchInbox()
  else if (tabName === 'admin') {
    fetchAdminMessages()
    fetchDepartmentsAndUsers()
  }
}

const resetInboxQuery = () => {
  inboxQuery.keyword = ''
  inboxQuery.msg_type = undefined
  inboxQuery.is_read = undefined
  inboxPagination.page = 1
  fetchInbox()
}

const resetAdminQuery = () => {
  adminQuery.keyword = ''
  adminQuery.msg_type = undefined
  adminPagination.page = 1
  fetchAdminMessages()
}

// 详情与标为已读
const handleViewDetail = async (row: any) => {
  currentMsg.value = row
  detailDrawerVisible.value = true
  if (!row.is_read) {
    await handleMarkRead(row)
  }
}

const handleMarkRead = async (row: any) => {
  try {
    await api.put(`/messages/my/${row.user_message_id}/read`)
    row.is_read = true
  } catch (e) {}
}

const handleMarkAllRead = async () => {
  try {
    await api.put('/messages/my/read-all')
    ElMessage.success('已将全部未读消息标为已读')
    fetchInbox()
  } catch (e) {}
}

const handleDeleteMyMsg = async (row: any) => {
  try {
    await api.delete(`/messages/my/${row.user_message_id}`)
    ElMessage.success('消息已移除')
    fetchInbox()
  } catch (e) {}
}

const handleNavigate = (url: string) => {
  detailDrawerVisible.value = false
  router.push(url)
}

// 发布消息
const openPublishDialog = () => {
  fetchDepartmentsAndUsers()
  publishForm.title = ''
  publishForm.content = ''
  publishForm.type = 'SYSTEM'
  publishForm.priority = 'NORMAL'
  publishForm.send_type = 'ALL'
  publishForm.target_ids = []
  publishForm.is_dingtalk_push = true
  publishForm.link_url = ''
  publishDialogVisible.value = true
}

const submitPublish = async () => {
  publishFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    publishing.value = true
    try {
      await api.post('/messages/publish', publishForm)
      ElMessage.success('消息发布并派发成功！')
      publishDialogVisible.value = false
      fetchAdminMessages()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    } finally {
      publishing.value = false
    }
  })
}

const handleDeleteAdminMsg = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要撤回/删除这条发布的消息吗？', '提示', { type: 'warning' })
    await api.delete(`/messages/admin/${row.id}`)
    ElMessage.success('消息已撤回')
    fetchAdminMessages()
  } catch (e) {}
}

// 格式与标签
const formatDateTime = (val: string) => {
  if (!val) return '-'
  return val.replace('T', ' ').substring(0, 19)
}

const getPriorityTag = (p: string) => {
  if (p === 'HIGH') return 'danger'
  if (p === 'LOW') return 'info'
  return 'primary'
}

const getPriorityLabel = (p: string) => {
  if (p === 'HIGH') return '紧急'
  if (p === 'LOW') return '次要'
  return '普通'
}

const getTypeTag = (t: string) => {
  if (t === 'WORK_ORDER') return 'warning'
  if (t === 'QUALITY_ALERT') return 'danger'
  if (t === 'APPROVAL') return 'success'
  return 'info'
}

const getTypeLabel = (t: string) => {
  if (t === 'WORK_ORDER') return '车间工单'
  if (t === 'QUALITY_ALERT') return '质检预警'
  if (t === 'APPROVAL') return '流程审批'
  if (t === 'SYSTEM') return '系统通知'
  return '其他'
}

onMounted(() => {
  fetchInbox()
  fetchDepartmentsAndUsers()
})
</script>

<style scoped>
.message-view-container {
  display: flex;
  flex-direction: column;
  height: 100%;
}

.main-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px 20px;
  flex: 1;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  flex-wrap: wrap;
}

.spacer {
  flex: 1;
}

.read-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.read-dot.is-unread {
  background-color: #f5222d;
  box-shadow: 0 0 6px rgba(245, 34, 45, 0.6);
}
.read-dot.is-read {
  background-color: #d9d9d9;
}

.message-title {
  cursor: pointer;
  color: #595959;
  transition: color 0.2s;
}
.message-title:hover {
  color: #1890ff;
}
.message-title.unread {
  font-weight: 600;
  color: #262626;
}

.read-progress {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.progress-text {
  font-size: 11px;
  color: #8c8c8c;
}

.pagination-footer {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

/* 详情抽屉 */
.msg-detail-wrapper {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.header-tags {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}
.detail-title {
  font-size: 18px;
  font-weight: 600;
  color: #262626;
  margin: 0 0 10px 0;
}
.detail-meta {
  display: flex;
  gap: 20px;
  font-size: 12px;
  color: #8c8c8c;
}
.detail-meta strong {
  color: #1890ff;
}
.content-text {
  font-size: 14px;
  line-height: 1.8;
  color: #333;
  white-space: pre-wrap;
  background: #f9f9f9;
  padding: 16px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}
.detail-action {
  margin-top: 16px;
  display: flex;
  justify-content: center;
}
</style>
