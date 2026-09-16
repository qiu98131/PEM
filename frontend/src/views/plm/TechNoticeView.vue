<template>
  <div class="tech-notice-page">
    <!-- 顶部统计概览卡片 -->
    <el-row
      :gutter="16"
      class="stat-row"
    >
      <el-col :span="6">
        <el-card
          shadow="never"
          class="stat-card"
        >
          <div class="stat-content">
            <div class="stat-meta">
              <span class="stat-title">技术通知单总数</span>
              <span class="stat-num primary">{{ statTotal }}</span>
            </div>
            <div class="stat-icon-wrap primary">
              <el-icon :size="24">
                <DocumentText />
              </el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="never"
          class="stat-card"
        >
          <div class="stat-content">
            <div class="stat-meta">
              <span class="stat-title">待主管审核</span>
              <span class="stat-num warning">{{ statInReview }}</span>
            </div>
            <div class="stat-icon-wrap warning">
              <el-icon :size="24">
                <Clock />
              </el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="never"
          class="stat-card"
        >
          <div class="stat-content">
            <div class="stat-meta">
              <span class="stat-title">已核准下发采购</span>
              <span class="stat-num success">{{ statApproved }}</span>
            </div>
            <div class="stat-icon-wrap success">
              <el-icon :size="24">
                <CircleCheck />
              </el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="never"
          class="stat-card"
        >
          <div class="stat-content">
            <div class="stat-meta">
              <span class="stat-title">急购件提报总项</span>
              <span class="stat-num danger">{{ statItemsCount }}</span>
            </div>
            <div class="stat-icon-wrap danger">
              <el-icon :size="24">
                <Box />
              </el-icon>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 检索过滤栏 -->
    <el-card
      shadow="never"
      class="search-card"
    >
      <el-form
        :inline="true"
        :model="searchForm"
        class="search-form"
      >
        <el-form-item label="作业号">
          <el-input
            v-model="searchForm.job_no"
            placeholder="如 T26012 / P26012"
            clearable
            style="width: 160px;"
            @keyup.enter="fetchList"
          />
        </el-form-item>
        <el-form-item label="出具部门">
          <el-select
            v-model="searchForm.dept_type"
            placeholder="全部部门"
            clearable
            style="width: 160px;"
            @change="fetchList"
          >
            <el-option
              label="技术部 (机械设计)"
              value="MECH"
            />
            <el-option
              label="技术中心 (自动化设计)"
              value="AUTO"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select
            v-model="searchForm.status"
            placeholder="全部状态"
            clearable
            style="width: 140px;"
            @change="fetchList"
          >
            <el-option
              label="草稿 (DRAFT)"
              value="DRAFT"
            />
            <el-option
              label="待审核 (IN_REVIEW)"
              value="IN_REVIEW"
            />
            <el-option
              label="已核准 (APPROVED)"
              value="APPROVED"
            />
            <el-option
              label="已驳回 (REJECTED)"
              value="REJECTED"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="关键字">
          <el-input
            v-model="searchForm.keyword"
            placeholder="通知单号/主题/编制人"
            clearable
            style="width: 200px;"
            @keyup.enter="fetchList"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            :icon="Search"
            @click="fetchList"
          >
            查询
          </el-button>
          <el-button
            :icon="Refresh"
            @click="resetSearch"
          >
            重置
          </el-button>
          <el-button
            type="success"
            :icon="Plus"
            @click="openCreateDrawer"
          >
            新建技术通知单
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- 主表格区域 -->
    <el-card
      shadow="never"
      class="table-card"
    >
      <el-table
        v-loading="loading"
        :data="tableData"
        border
        stripe
        style="width: 100%;"
      >
        <el-table-column
          label="通知单编号"
          prop="notice_no"
          width="160"
          fixed="left"
        >
          <template #default="{ row }">
            <span class="notice-no-badge">{{ row.notice_no }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="非标作业号"
          prop="job_no"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tooltip
              content="点击查看该作业号全价值链全景看板 (JobChainView)"
              placement="top"
            >
              <el-tag
                type="warning"
                effect="dark"
                class="job-tag-link"
                @click="goToJobChain(row.job_no)"
              >
                <el-icon><Share /></el-icon> {{ row.job_no }}
              </el-tag>
            </el-tooltip>
          </template>
        </el-table-column>

        <el-table-column
          label="通知单主题"
          prop="title"
          min-width="220"
          show-overflow-tooltip
        />

        <el-table-column
          label="出具部门"
          prop="dept_name"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.dept_type === 'MECH' ? 'primary' : 'success'"
              size="small"
            >
              {{ row.dept_name || (row.dept_type === 'MECH' ? '技术部(机械)' : '技术中心(自动化)') }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="编制人"
          prop="designer_name"
          width="110"
          align="center"
        />

        <el-table-column
          label="紧急程度"
          prop="urgency_level"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.urgency_level === 'TOP_URGENT'"
              type="danger"
              effect="dark"
              size="small"
            >
              特急/瓶颈件
            </el-tag>
            <el-tag
              v-else-if="row.urgency_level === 'URGENT'"
              type="danger"
              size="small"
            >
              紧迫
            </el-tag>
            <el-tag
              v-else
              type="info"
              size="small"
            >
              普通
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="长周期项"
          prop="item_count"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-badge
              :value="row.item_count"
              :type="row.item_count > 0 ? 'warning' : 'info'"
              class="item-badge"
            >
              <span style="font-weight: 600; font-family: monospace;">{{ row.item_count }} 项</span>
            </el-badge>
          </template>
        </el-table-column>

        <el-table-column
          label="单据状态"
          prop="status"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.status === 'DRAFT'"
              type="info"
            >
              草稿
            </el-tag>
            <el-tag
              v-else-if="row.status === 'IN_REVIEW'"
              type="warning"
            >
              待审核
            </el-tag>
            <el-tag
              v-else-if="row.status === 'APPROVED'"
              type="success"
            >
              已核准下达
            </el-tag>
            <el-tag
              v-else-if="row.status === 'REJECTED'"
              type="danger"
            >
              已驳回
            </el-tag>
            <span v-else>{{ row.status }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="钉钉待办协同"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <div class="dingtalk-sync-icons">
              <el-tooltip
                :content="row.dingtalk_todo_id ? '主管审批钉钉待办已派发/已闭环' : '未生成主管待办'"
                placement="top"
              >
                <span :class="['dt-icon', row.dingtalk_todo_id ? 'active' : '']">
                  👤 主管待办
                </span>
              </el-tooltip>
              <el-tooltip
                :content="row.purchase_dingtalk_todo_id ? '物保部唐波采购钉钉待办已派发闭环' : '未下达物保部待办'"
                placement="top"
              >
                <span :class="['dt-icon', row.purchase_dingtalk_todo_id ? 'active-purchase' : '']">
                  🛒 物保采购
                </span>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="编制时间"
          prop="created_at"
          width="160"
          align="center"
        >
          <template #default="{ row }">
            <span style="font-size: 12px; color: #64748b;">
              {{ row.created_at ? row.created_at.substring(0, 16).replace('T', ' ') : '-' }}
            </span>
          </template>
        </el-table-column>

        <el-table-column
          label="操作"
          width="220"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openDetail(row.id)"
            >
              详情
            </el-button>

            <!-- 草稿与驳回状态允许编辑与送审 -->
            <template v-if="row.status === 'DRAFT' || row.status === 'REJECTED'">
              <el-button
                link
                type="primary"
                size="small"
                @click="openEditDrawer(row.id)"
              >
                编辑
              </el-button>
              <el-button
                link
                type="warning"
                size="small"
                @click="handleSubmitNotice(row)"
              >
                送审
              </el-button>
              <el-popconfirm
                title="确定删除此技术通知单草稿？"
                @confirm="handleDeleteNotice(row.id)"
              >
                <template #reference>
                  <el-button
                    link
                    type="danger"
                    size="small"
                  >
                    删除
                  </el-button>
                </template>
              </el-popconfirm>
            </template>

            <!-- 审核中状态允许主管核准 -->
            <template v-if="row.status === 'IN_REVIEW'">
              <el-button
                link
                type="success"
                size="small"
                @click="openReviewDialog(row)"
              >
                审核
              </el-button>
            </template>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页控件 -->
      <div class="pagination-wrapper">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchList"
          @current-change="fetchList"
        />
      </div>
    </el-card>

    <!-- 1. 新建/编辑技术通知单抽屉 (Drawer) -->
    <el-drawer
      v-model="drawerVisible"
      :title="drawerIsEdit ? `编辑技术通知单 (${formData.notice_no || ''})` : '出具新技术通知单 (长周期物品急购交底)'"
      size="75%"
      direction="rtl"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
        class="drawer-form"
      >
        <el-alert
          type="info"
          :closable="false"
          show-icon
          style="margin-bottom: 16px;"
          title="【业务使命】技术部/技术中心根据销售通知单出具技术通知（采用非标作业号+J-XX），优先进行特种电机、泵头锻件毛坯、高压阀组等长周期急购件采购提报，同步进行技术设计！"
        />

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item
              label="非标作业号"
              prop="job_no"
            >
              <el-input
                v-model="formData.job_no"
                placeholder="例如 T26012 或 P26012"
                :disabled="drawerIsEdit"
                @blur="onJobNoBlur"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item
              label="出具部门"
              prop="dept_type"
            >
              <el-select
                v-model="formData.dept_type"
                style="width: 100%;"
                :disabled="drawerIsEdit"
                @change="onDeptTypeChange"
              >
                <el-option
                  label="技术部 (机械设计)"
                  value="MECH"
                />
                <el-option
                  label="技术中心 (自动化设计)"
                  value="AUTO"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="建议通知单号">
              <el-input
                :model-value="formData.notice_no || '自动计算生成中...'"
                disabled
                class="notice-no-preview"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="16">
            <el-form-item
              label="通知单主题"
              prop="title"
            >
              <el-input
                v-model="formData.title"
                placeholder="例如：超高压水射流泵头锻件与防爆电机长周期采购提报"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item
              label="紧急程度"
              prop="urgency_level"
            >
              <el-select
                v-model="formData.urgency_level"
                style="width: 100%;"
              >
                <el-option
                  label="普通 (NORMAL)"
                  value="NORMAL"
                />
                <el-option
                  label="紧迫 (URGENT)"
                  value="URGENT"
                />
                <el-option
                  label="特急/瓶颈件 (TOP_URGENT)"
                  value="TOP_URGENT"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="技术交底说明">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="填写技术交底、采购技术协议特殊要求或设计变更前置考量说明..."
          />
        </el-form-item>

        <!-- 附件上传区域 -->
        <el-form-item label="工程参考附件">
          <div class="attachment-section">
            <el-upload
              action="/api/v1/plm/tech-notices/upload-attachment"
              :headers="uploadHeaders"
              :on-success="handleUploadSuccess"
              :on-error="handleUploadError"
              :show-file-list="false"
              multiple
            >
              <el-button
                type="primary"
                plain
                :icon="Upload"
              >
                上传设计草图/技术协议摘录
              </el-button>
            </el-upload>
            <div
              v-if="formData.attachments && formData.attachments.length > 0"
              class="attachment-list"
            >
              <el-tag
                v-for="(att, idx) in formData.attachments"
                :key="idx"
                closable
                class="att-tag"
                @close="removeAttachment(idx)"
              >
                📎 {{ att.name }} ({{ (att.size / 1024).toFixed(1) }} KB)
              </el-tag>
            </div>
          </div>
        </el-form-item>

        <!-- 长周期急购件动态明细表格 -->
        <div class="items-section">
          <div class="items-header">
            <div class="items-title">
              <span>📦 长周期采购物品明细清单 (共 {{ formData.items.length }} 项)</span>
              <span class="sub-hint">零部件编码遵从规范：{作业号}-{原始零件码}[M]，如 T26012-JT75.1-1M</span>
            </div>
            <div class="items-actions">
              <el-dropdown @command="handleQuickTemplate">
                <el-button
                  type="primary"
                  plain
                  size="small"
                >
                  + 常用急购件模板 <el-icon class="el-icon--right">
                    <ArrowDown />
                  </el-icon>
                </el-button>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="FORGING">
                      超高压泵头锻件毛坯 (42CrMo)
                    </el-dropdown-item>
                    <el-dropdown-item command="MOTOR">
                      隔爆型三相异步电动机 (132kW)
                    </el-dropdown-item>
                    <el-dropdown-item command="PLC">
                      西门子 S7-1500 PLC 主控模块
                    </el-dropdown-item>
                    <el-dropdown-item command="VALVE">
                      超高压安全安全溢流阀组 (200MPa)
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
              <el-button
                type="success"
                plain
                size="small"
                :icon="Plus"
                @click="addBlankItem"
              >
                新增一行
              </el-button>
            </div>
          </div>

          <el-table
            :data="formData.items"
            border
            size="small"
            class="items-edit-table"
          >
            <el-table-column
              type="index"
              label="#"
              width="45"
              align="center"
            />
            <el-table-column
              label="物料/零件编码"
              width="180"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.item_code"
                  placeholder="如 T26012-JT75.1-1M"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="物品名称"
              min-width="150"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.item_name"
                  placeholder="如 液力端高压泵头锻件"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="规格型号/材质快照"
              min-width="160"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.spec"
                  placeholder="如 42CrMo 锻件探伤I级"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="数量"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-input-number
                  v-model="row.qty"
                  :min="1"
                  :precision="0"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="单位"
              width="70"
              align="center"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.unit"
                  placeholder="件"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="采购周期(天)"
              width="105"
              align="center"
            >
              <template #default="{ row }">
                <el-input-number
                  v-model="row.lead_time_days"
                  :min="1"
                  size="small"
                  controls-position="right"
                  style="width: 100%;"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="要求到货日期"
              width="145"
              align="center"
            >
              <template #default="{ row }">
                <el-date-picker
                  v-model="row.required_date"
                  type="date"
                  value-format="YYYY-MM-DD"
                  placeholder="选择日期"
                  size="small"
                  style="width: 100%;"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="建议供应商/品牌"
              min-width="130"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.suggested_supplier"
                  placeholder="如 二重/南阳防爆"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="技术质量协议关键指标"
              min-width="160"
            >
              <template #default="{ row }">
                <el-input
                  v-model="row.technical_requirement"
                  placeholder="如 附力学性能检验报告"
                  size="small"
                />
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="60"
              align="center"
              fixed="right"
            >
              <template #default="{ $index }">
                <el-button
                  link
                  type="danger"
                  size="small"
                  :icon="Delete"
                  @click="removeItemRow($index)"
                />
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-form>

      <template #footer>
        <div class="drawer-footer">
          <el-button @click="drawerVisible = false">
            取消
          </el-button>
          <el-button
            type="primary"
            :loading="submitLoading"
            @click="saveTechNotice"
          >
            保存单据草稿
          </el-button>
        </div>
      </template>
    </el-drawer>

    <!-- 2. 技术通知单详情弹窗 (Detail Dialog) -->
    <el-dialog
      v-model="detailVisible"
      :title="`技术通知单详情 — ${detailData?.notice_no || ''}`"
      width="80%"
      destroy-on-close
    >
      <div
        v-if="detailData"
        class="detail-container"
      >
        <!-- 主表基本信息 -->
        <el-descriptions
          :column="3"
          border
          size="small"
        >
          <el-descriptions-item label="通知单编号">
            <span class="highlight-code">{{ detailData.notice_no }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="非标作业号">
            <el-tag
              type="warning"
              effect="dark"
              class="job-tag-link"
              @click="goToJobChain(detailData.job_no)"
            >
              <el-icon><Share /></el-icon> {{ detailData.job_no }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="出具部门">
            <el-tag :type="detailData.dept_type === 'MECH' ? 'primary' : 'success'">
              {{ detailData.dept_name }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            label="通知单主题"
            :span="2"
          >
            <strong>{{ detailData.title }}</strong>
          </el-descriptions-item>
          <el-descriptions-item label="紧急程度">
            <el-tag
              v-if="detailData.urgency_level === 'TOP_URGENT'"
              type="danger"
              effect="dark"
            >
              特急/瓶颈件
            </el-tag>
            <el-tag
              v-else-if="detailData.urgency_level === 'URGENT'"
              type="danger"
            >
              紧迫
            </el-tag>
            <el-tag
              v-else
              type="info"
            >
              普通
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="编制设计师">
            {{ detailData.designer_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="审核主管">
            {{ detailData.approver_name || '待审核' }}
          </el-descriptions-item>
          <el-descriptions-item label="当前状态">
            <el-tag
              v-if="detailData.status === 'DRAFT'"
              type="info"
            >
              草稿
            </el-tag>
            <el-tag
              v-else-if="detailData.status === 'IN_REVIEW'"
              type="warning"
            >
              待主管审核
            </el-tag>
            <el-tag
              v-else-if="detailData.status === 'APPROVED'"
              type="success"
            >
              已核准下达物保采购
            </el-tag>
            <el-tag
              v-else-if="detailData.status === 'REJECTED'"
              type="danger"
            >
              已驳回
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            label="核准时间"
            :span="3"
          >
            {{ detailData.approval_time ? new Date(detailData.approval_time).toLocaleString('zh-CN') : '-' }}
            <span
              v-if="detailData.approval_comment"
              style="color: #64748b; margin-left: 12px;"
            >
              (意见: {{ detailData.approval_comment }})
            </span>
          </el-descriptions-item>
          <el-descriptions-item
            label="技术交底说明"
            :span="3"
          >
            <div style="white-space: pre-wrap; color: #334155;">
              {{ detailData.description || '无特殊工艺与技术交底说明' }}
            </div>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 钉钉闭环协同卡片 -->
        <el-card
          shadow="never"
          class="dingtalk-card"
          style="margin-top: 16px;"
        >
          <template #header>
            <div style="font-weight: 600; font-size: 14px; color: #0284c7; display: flex; align-items: center; gap: 6px;">
              <span>📱 钉钉官方待办闭环协同进展 (DingTalk Todo OpenAPI)</span>
            </div>
          </template>
          <el-row :gutter="16">
            <el-col :span="12">
              <div class="todo-item">
                <span class="todo-title">1. 技术主管审批待办：</span>
                <span
                  v-if="detailData.status === 'APPROVED'"
                  class="todo-state done"
                >
                  <el-icon><CircleCheckFilled /></el-icon> 主管已审核通过 · 待办已闭环销项
                </span>
                <span
                  v-else-if="detailData.status === 'IN_REVIEW'"
                  class="todo-state pending"
                >
                  <el-icon><Loading /></el-icon> 钉钉待办派发中 · 待主管核准
                </span>
                <span
                  v-else
                  class="todo-state draft"
                >草稿阶段尚未送审</span>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="todo-item">
                <span class="todo-title">2. 物保部采购任务待办 (唐波)：</span>
                <span
                  v-if="detailData.purchase_dingtalk_todo_id || detailData.status === 'APPROVED'"
                  class="todo-state purchase"
                >
                  <el-icon><Promotion /></el-icon> 已下发物保部采购任务 · 钉钉待办已送达唐波
                </span>
                <span
                  v-else
                  class="todo-state draft"
                >待技术主管核准后系统自动触发</span>
              </div>
            </el-col>
          </el-row>
        </el-card>

        <!-- 长周期急购件表格 -->
        <div style="margin-top: 16px;">
          <div style="font-weight: 600; font-size: 14px; margin-bottom: 8px; color: #1e293b;">
            📦 长周期物品急购清单 ({{ detailData.items?.length || 0 }} 项)：
          </div>
          <el-table
            :data="detailData.items || []"
            border
            stripe
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="#"
              width="45"
              align="center"
            />
            <el-table-column
              label="物料/零件编码"
              prop="item_code"
              width="180"
            >
              <template #default="{ row }">
                <span class="item-code-text">{{ row.item_code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="物品名称"
              prop="item_name"
              min-width="150"
            />
            <el-table-column
              label="规格型号/材质"
              prop="spec"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column
              label="提报数量"
              prop="qty"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <span style="font-weight: 600;">{{ row.qty }} {{ row.unit }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="供货周期"
              prop="lead_time_days"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="warning"
                  size="small"
                >
                  {{ row.lead_time_days }} 天
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="要求到货日期"
              prop="required_date"
              width="115"
              align="center"
            />
            <el-table-column
              label="建议供应商/品牌"
              prop="suggested_supplier"
              min-width="120"
              show-overflow-tooltip
            />
            <el-table-column
              label="技术质量协议要求"
              prop="technical_requirement"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column
              label="采购状态"
              prop="status"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.status === 'PENDING'"
                  type="warning"
                  size="small"
                >
                  待采购
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'IN_PURCHASE'"
                  type="primary"
                  size="small"
                >
                  采购中
                </el-tag>
                <el-tag
                  v-else-if="row.status === 'ARRIVED'"
                  type="success"
                  size="small"
                >
                  已入库
                </el-tag>
                <span v-else>{{ row.status }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 附件清单 -->
        <div
          v-if="detailData.attachments && detailData.attachments.length > 0"
          style="margin-top: 16px;"
        >
          <div style="font-weight: 600; font-size: 14px; margin-bottom: 8px; color: #1e293b;">
            📎 关联设计草图与技术协议附件：
          </div>
          <div class="attachment-display-list">
            <div
              v-for="(att, idx) in detailData.attachments"
              :key="idx"
              class="att-file-box"
              @click="downloadAtt(att.url, att.name)"
            >
              <el-icon><Document /></el-icon>
              <span class="att-name">{{ att.name }}</span>
              <span class="att-size">{{ (att.size / 1024).toFixed(1) }} KB</span>
              <el-button
                link
                type="primary"
                size="small"
              >
                下载
              </el-button>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 3. 主管审批弹窗 (Review Dialog) -->
    <el-dialog
      v-model="reviewVisible"
      :title="`技术主管审核 — ${reviewTarget?.notice_no || ''}`"
      width="540px"
      destroy-on-close
    >
      <div v-if="reviewTarget">
        <el-alert
          type="warning"
          :closable="false"
          show-icon
          style="margin-bottom: 16px;"
          title="审核通过后，单据状态变更为 APPROVED，系统将立即向物保部唐波下发长周期物品采购任务并派发钉钉待办！"
        />

        <el-descriptions
          :column="1"
          border
          size="small"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="单据编号">
            {{ reviewTarget.notice_no }}
          </el-descriptions-item>
          <el-descriptions-item label="非标作业号">
            {{ reviewTarget.job_no }}
          </el-descriptions-item>
          <el-descriptions-item label="通知单主题">
            {{ reviewTarget.title }}
          </el-descriptions-item>
          <el-descriptions-item label="急购件项目">
            {{ reviewTarget.item_count }} 项物资
          </el-descriptions-item>
        </el-descriptions>

        <el-form label-position="top">
          <el-form-item
            label="审批结论"
            required
          >
            <el-radio-group v-model="reviewAction">
              <el-radio-button label="PASS">
                <el-icon><Check /></el-icon> 核准通过 (下达物保部采购)
              </el-radio-button>
              <el-radio-button label="REJECT">
                <el-icon><Close /></el-icon> 驳回修改 (退回编制人)
              </el-radio-button>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="审核批注与指导意见">
            <el-input
              v-model="reviewComment"
              type="textarea"
              :rows="3"
              placeholder="请输入审核审批意见（如：同意长周期关键件提报，技术要求符合协议标准）"
            />
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div style="display: flex; justify-content: flex-end; gap: 10px;">
          <el-button @click="reviewVisible = false">
            取消
          </el-button>
          <el-button
            :type="reviewAction === 'PASS' ? 'success' : 'danger'"
            :loading="reviewLoading"
            @click="submitReviewDecision"
          >
            确认提交决策
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Delete,
  Upload,
  Share,
  Document,
  Document as DocumentText,
  Clock,
  CircleCheck,
  CircleCheckFilled,
  Box,
  Loading,
  Promotion,
  ArrowDown,
  Check,
  Close
} from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()
const route = useRoute()

// 检索过滤模型
const searchForm = reactive({
  job_no: '',
  dept_type: '',
  status: '',
  keyword: ''
})

// 表格与分页
const loading = ref(false)
const tableData = ref<any[]>([])
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 统计卡片指标
const statTotal = ref(0)
const statInReview = ref(0)
const statApproved = ref(0)
const statItemsCount = ref(0)

// 抽屉表单
const drawerVisible = ref(false)
const drawerIsEdit = ref(false)
const editNoticeId = ref<number | null>(null)
const submitLoading = ref(false)
const formRef = ref()

interface NoticeItemRow {
  item_code: string
  item_name: string
  spec: string
  qty: number
  unit: string
  lead_time_days: number
  required_date: string
  suggested_supplier: string
  technical_requirement: string
}

const formData = reactive({
  job_no: '',
  dept_type: 'MECH',
  notice_no: '',
  title: '',
  urgency_level: 'NORMAL',
  description: '',
  attachments: [] as any[],
  items: [] as NoticeItemRow[]
})

const formRules = {
  job_no: [{ required: true, message: '请输入非标作业号', trigger: 'blur' }],
  dept_type: [{ required: true, message: '请选择出具部门', trigger: 'change' }],
  title: [{ required: true, message: '请输入通知单主题', trigger: 'blur' }]
}

// 详情弹窗
const detailVisible = ref(false)
const detailData = ref<any>(null)

// 审核弹窗
const reviewVisible = ref(false)
const reviewTarget = ref<any>(null)
const reviewAction = ref<'PASS' | 'REJECT'>('PASS')
const reviewComment = ref('')
const reviewLoading = ref(false)

// 鉴权上传请求头
const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return token ? { Authorization: `Bearer ${token}` } : {}
})

// 穿透全链时间线
const goToJobChain = (jobNo: string) => {
  if (!jobNo) return
  router.push({
    path: `/erp/job-chain/${jobNo}`
  })
}

// 获取分页列表
const fetchList = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/plm/tech-notices', {
      params: {
        job_no: searchForm.job_no || undefined,
        dept_type: searchForm.dept_type || undefined,
        status: searchForm.status || undefined,
        keyword: searchForm.keyword || undefined,
        page: pagination.page,
        size: pagination.size
      }
    })
    tableData.value = res.items || []
    pagination.total = res.total || 0

    // 更新统计卡片
    statTotal.value = res.total || 0
    let inReviewCount = 0
    let approvedCount = 0
    let itemsSum = 0
    for (const it of tableData.value) {
      if (it.status === 'IN_REVIEW') inReviewCount++
      if (it.status === 'APPROVED') approvedCount++
      itemsSum += it.item_count || 0
    }
    statInReview.value = inReviewCount
    statApproved.value = approvedCount
    statItemsCount.value = itemsSum
  } catch (err: any) {
    ElMessage.error(err.message || '获取技术通知单列表失败')
  } finally {
    loading.value = false
  }
}

const resetSearch = () => {
  searchForm.job_no = ''
  searchForm.dept_type = ''
  searchForm.status = ''
  searchForm.keyword = ''
  pagination.page = 1
  fetchList()
}

// 自动向后端请求建议的下一个流水号
const queryNextNoticeNo = async () => {
  if (!formData.job_no) return
  try {
    const res: any = await api.get('/plm/tech-notices/next-no', {
      params: {
        job_no: formData.job_no.trim().toUpperCase(),
        dept_type: formData.dept_type
      }
    })
    formData.notice_no = res.next_notice_no
  } catch (err) {
    console.error('获取建议流水号异常:', err)
  }
}

const onJobNoBlur = () => {
  if (formData.job_no) {
    formData.job_no = formData.job_no.trim().toUpperCase()
    queryNextNoticeNo()
  }
}

const onDeptTypeChange = () => {
  queryNextNoticeNo()
}

// 打开新建抽屉
const openCreateDrawer = () => {
  drawerIsEdit.value = false
  editNoticeId.value = null
  formData.job_no = searchForm.job_no || ''
  formData.dept_type = (searchForm.dept_type as any) || 'MECH'
  formData.notice_no = ''
  formData.title = ''
  formData.urgency_level = 'NORMAL'
  formData.description = ''
  formData.attachments = []
  formData.items = []

  if (formData.job_no) {
    queryNextNoticeNo()
  }
  drawerVisible.value = true
}

// 打开编辑抽屉
const openEditDrawer = async (id: number) => {
  drawerIsEdit.value = true
  editNoticeId.value = id
  try {
    const res: any = await api.get(`/plm/tech-notices/${id}`)
    formData.job_no = res.job_no
    formData.dept_type = res.dept_type
    formData.notice_no = res.notice_no
    formData.title = res.title
    formData.urgency_level = res.urgency_level || 'NORMAL'
    formData.description = res.description || ''
    formData.attachments = res.attachments || []
    formData.items = (res.items || []).map((it: any) => ({
      item_code: it.item_code,
      item_name: it.item_name,
      spec: it.spec || '',
      qty: it.qty || 1,
      unit: it.unit || '件',
      lead_time_days: it.lead_time_days || 30,
      required_date: it.required_date || '',
      suggested_supplier: it.suggested_supplier || '',
      technical_requirement: it.technical_requirement || ''
    }))
    drawerVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '加载详情失败')
  }
}

// 增加空白明细行
const addBlankItem = () => {
  const defaultCode = formData.job_no ? `${formData.job_no}-` : ''
  formData.items.push({
    item_code: defaultCode,
    item_name: '',
    spec: '',
    qty: 1,
    unit: '件',
    lead_time_days: 30,
    required_date: '',
    suggested_supplier: '',
    technical_requirement: ''
  })
}

// 常用模板快速追加
const handleQuickTemplate = (templateType: string) => {
  const jNo = formData.job_no || 'T26xxx'
  if (templateType === 'FORGING') {
    formData.items.push({
      item_code: `${jNo}-JT75.1-1M`,
      item_name: '超高压液力端泵头锻件毛坯',
      spec: '42CrMo 锻打调质 HB280-320',
      qty: 3,
      unit: '件',
      lead_time_days: 45,
      required_date: '',
      suggested_supplier: '二重重投',
      technical_requirement: '探伤I级合格，附带力学性能与硬度检测报告'
    })
  } else if (templateType === 'MOTOR') {
    formData.items.push({
      item_code: `${jNo}-Y2-315M-4`,
      item_name: '隔爆型三相异步电动机',
      spec: '132kW 380V 50Hz dIIBT4 IP55',
      qty: 1,
      unit: '台',
      lead_time_days: 60,
      required_date: '',
      suggested_supplier: '南阳防爆 / 佳木斯电机',
      technical_requirement: '满足气体防爆与粉尘防爆双重国家认证'
    })
  } else if (templateType === 'PLC') {
    formData.items.push({
      item_code: `E-PLC-S71515`,
      item_name: 'PLC 控制器 CPU 1515-2 PN',
      spec: '西门子 6ES7515-2AM02-0AB0',
      qty: 1,
      unit: '台',
      lead_time_days: 75,
      required_date: '',
      suggested_supplier: '西门子授权核心分销商',
      technical_requirement: '全新原装带防伪码，支持 PROFINET 冗余通信'
    })
  } else if (templateType === 'VALVE') {
    formData.items.push({
      item_code: `${jNo}-V-200M-RV`,
      item_name: '超高压气控安全溢流阀组',
      spec: '耐压 200MPa 接口高压硬密封',
      qty: 2,
      unit: '套',
      lead_time_days: 40,
      required_date: '',
      suggested_supplier: '斯普瑞 / 派克',
      technical_requirement: '经 1.5 倍水压超压打压试验，附出厂试验证书'
    })
  }
}

// 移除明细行
const removeItemRow = (idx: number) => {
  formData.items.splice(idx, 1)
}

// 附件上传成功
const handleUploadSuccess = (res: any) => {
  if (res.code === 0 && res.data) {
    formData.attachments.push({
      name: res.data.name,
      url: res.data.url,
      size: res.data.size,
      uploaded_at: res.data.uploaded_at
    })
    ElMessage.success('附件上传成功')
  } else {
    ElMessage.error(res.msg || '附件上传失败')
  }
}

const handleUploadError = () => {
  ElMessage.error('网络异常，附件上传失败')
}

const removeAttachment = (idx: number) => {
  formData.attachments.splice(idx, 1)
}

const downloadAtt = (url: string, name: string) => {
  const link = document.createElement('a')
  link.href = url
  link.download = name
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

// 保存技术通知单草稿
const saveTechNotice = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return

    if (!formData.items || formData.items.length === 0) {
      ElMessage.warning('请至少提报一项长周期物品急购明细')
      return
    }

    submitLoading.value = true
    try {
      if (drawerIsEdit.value && editNoticeId.value) {
        await api.put(`/plm/tech-notices/${editNoticeId.value}`, {
          title: formData.title,
          dept_type: formData.dept_type,
          urgency_level: formData.urgency_level,
          description: formData.description,
          attachments: formData.attachments,
          items: formData.items
        })
        ElMessage.success('技术通知单已成功更新')
      } else {
        await api.post('/plm/tech-notices', {
          job_no: formData.job_no.trim().toUpperCase(),
          dept_type: formData.dept_type,
          title: formData.title,
          urgency_level: formData.urgency_level,
          description: formData.description,
          attachments: formData.attachments,
          items: formData.items
        })
        ElMessage.success('技术通知单已创建草稿！')
      }
      drawerVisible.value = false
      fetchList()
    } catch (err: any) {
      ElMessage.error(err.message || '保存单据失败')
    } finally {
      submitLoading.value = false
    }
  })
}

// 查看详情
const openDetail = async (id: number) => {
  try {
    const res: any = await api.get(`/plm/tech-notices/${id}`)
    detailData.value = res
    detailVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取技术通知单详情失败')
  }
}

// 提审通知单
const handleSubmitNotice = async (row: any) => {
  const leaderName = row.dept_type === 'MECH' ? '技术部主管 (陈建)' : '技术中心主管 (邱富彬)'
  await ElMessageBox.confirm(
    `确定将技术通知单【${row.notice_no}】送审至【${leaderName}】？系统将同步为其派发钉钉官方待办！`,
    '提审确认',
    { confirmButtonText: '立即送审', cancelButtonText: '取消', type: 'warning' }
  )

  try {
    const res: any = await api.post(`/plm/tech-notices/${row.id}/submit`)
    ElMessage.success(res.msg || '单据已成功送审至主管！')
    fetchList()
  } catch (err: any) {
    ElMessage.error(err.message || '提审失败')
  }
}

// 删除草稿
const handleDeleteNotice = async (id: number) => {
  try {
    await api.delete(`/plm/tech-notices/${id}`)
    ElMessage.success('技术通知单已删除')
    fetchList()
  } catch (err: any) {
    ElMessage.error(err.message || '删除失败')
  }
}

// 打开审核弹窗
const openReviewDialog = (row: any) => {
  reviewTarget.value = row
  reviewAction.value = 'PASS'
  reviewComment.value = ''
  reviewVisible.value = true
}

// 提交审核决策
const submitReviewDecision = async () => {
  if (!reviewTarget.value) return
  reviewLoading.value = true
  try {
    const res: any = await api.post(`/plm/tech-notices/${reviewTarget.value.id}/review`, {
      action: reviewAction.value,
      comment: reviewComment.value || (reviewAction.value === 'PASS' ? '同意长周期物品急购提报' : '驳回修改')
    })
    ElMessage.success(res.msg || '审核操作已完成！')
    reviewVisible.value = false
    fetchList()
  } catch (err: any) {
    ElMessage.error(err.message || '审核失败')
  } finally {
    reviewLoading.value = false
  }
}

onMounted(() => {
  // 解析路由参数中的联动带入
  if (route.query.job_no) {
    searchForm.job_no = String(route.query.job_no)
  }
  if (route.query.dept_type) {
    searchForm.dept_type = String(route.query.dept_type)
  }
  fetchList()

  // 若带入 action=create 则直接展开新建抽屉
  if (route.query.action === 'create' && route.query.job_no) {
    openCreateDrawer()
  }
})
</script>

<style scoped>
.tech-notice-page {
  padding: 16px;
  background-color: #f8fafc;
  min-height: calc(100vh - 84px);
}

.stat-row {
  margin-bottom: 16px;
}

.stat-card {
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.stat-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.stat-meta {
  display: flex;
  flex-direction: column;
}

.stat-title {
  font-size: 13px;
  color: #64748b;
  margin-bottom: 6px;
}

.stat-num {
  font-size: 26px;
  font-weight: 700;
  font-family: monospace;
}

.stat-num.primary { color: #0284c7; }
.stat-num.warning { color: #d97706; }
.stat-num.success { color: #16a34a; }
.stat-num.danger { color: #dc2626; }

.stat-icon-wrap {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.stat-icon-wrap.primary { background: #e0f2fe; color: #0284c7; }
.stat-icon-wrap.warning { background: #fef3c7; color: #d97706; }
.stat-icon-wrap.success { background: #dcfce7; color: #16a34a; }
.stat-icon-wrap.danger { background: #fee2e2; color: #dc2626; }

.search-card {
  margin-bottom: 16px;
  border-radius: 8px;
}

.search-form {
  margin-bottom: -16px;
}

.table-card {
  border-radius: 8px;
}

.notice-no-badge {
  font-family: monospace;
  font-weight: 700;
  color: #0369a1;
}

.job-tag-link {
  cursor: pointer;
  transition: all 0.2s;
}

.job-tag-link:hover {
  transform: scale(1.05);
  box-shadow: 0 2px 6px rgba(217, 119, 6, 0.3);
}

.item-badge {
  margin-top: 2px;
}

.dingtalk-sync-icons {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11px;
}

.dt-icon {
  padding: 2px 6px;
  border-radius: 4px;
  background-color: #f1f5f9;
  color: #94a3b8;
}

.dt-icon.active {
  background-color: #e0f2fe;
  color: #0284c7;
  font-weight: 600;
}

.dt-icon.active-purchase {
  background-color: #dcfce7;
  color: #16a34a;
  font-weight: 600;
}

.pagination-wrapper {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.drawer-form {
  padding: 0 8px;
}

.notice-no-preview :deep(input) {
  font-family: monospace;
  font-weight: 700;
  color: #0284c7;
}

.attachment-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.attachment-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.att-tag {
  padding: 4px 8px;
}

.items-section {
  margin-top: 20px;
  border-top: 1px dashed #e2e8f0;
  padding-top: 16px;
}

.items-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.items-title {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

.sub-hint {
  font-size: 12px;
  color: #64748b;
  font-weight: normal;
}

.items-actions {
  display: flex;
  gap: 8px;
}

.items-edit-table {
  width: 100%;
}

.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.highlight-code {
  font-family: monospace;
  font-weight: 700;
  color: #0284c7;
}

.dingtalk-card {
  background-color: #f0f9ff;
  border-color: #bae6fd;
}

.todo-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.todo-title {
  font-size: 13px;
  color: #334155;
  font-weight: 600;
}

.todo-state {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}

.todo-state.done { color: #16a34a; }
.todo-state.pending { color: #d97706; }
.todo-state.purchase { color: #0284c7; font-weight: 600; }
.todo-state.draft { color: #94a3b8; }

.item-code-text {
  font-family: monospace;
  font-weight: 600;
  color: #334155;
}

.attachment-display-list {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.att-file-box {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background-color: #f1f5f9;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  cursor: pointer;
  transition: all 0.2s;
}

.att-file-box:hover {
  background-color: #e2e8f0;
}

.att-name {
  font-size: 13px;
  color: #1e293b;
}

.att-size {
  font-size: 11px;
  color: #94a3b8;
}
</style>
