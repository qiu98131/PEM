<template>
  <div class="order-management-page">
    <el-card
      shadow="never"
      class="table-card"
    >
      <!-- 顶部搜索与操作栏 -->
      <div class="header-actions">
        <el-form
          :inline="true"
          class="search-form"
          @submit.prevent
        >
          <el-form-item label="关键字">
            <el-input
              v-model="searchForm.keyword"
              placeholder="搜索订单号、客户、作业号"
              clearable
              @keyup.enter="fetchOrderList"
            />
          </el-form-item>
          <el-form-item label="订单类型">
            <el-select
              v-model="searchForm.order_type"
              placeholder="全部类型"
              clearable
              style="width: 130px;"
              @change="fetchOrderList"
            >
              <el-option
                label="T (非标整机)"
                value="T"
              />
              <el-option
                label="P (非标配件)"
                value="P"
              />
              <el-option
                label="STD (标准品)"
                value="STD"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="订单状态">
            <el-select
              v-model="searchForm.status"
              placeholder="全部状态"
              clearable
              style="width: 140px;"
              @change="fetchOrderList"
            >
              <el-option
                label="草稿 (DRAFT)"
                value="DRAFT"
              />
              <el-option
                label="评审中 (IN_REVIEW)"
                value="IN_REVIEW"
              />
              <el-option
                label="已确认 (CONFIRMED)"
                value="CONFIRMED"
              />
              <el-option
                label="生产中 (IN_PRODUCTION)"
                value="IN_PRODUCTION"
              />
              <el-option
                label="已交付 (DELIVERED)"
                value="DELIVERED"
              />
              <el-option
                label="已关闭 (CLOSED)"
                value="CLOSED"
              />
              <el-option
                label="已驳回 (REJECTED)"
                value="REJECTED"
              />
            </el-select>
          </el-form-item>
          <el-form-item>
            <el-button
              type="primary"
              @click="fetchOrderList"
            >
              <el-icon><Search /></el-icon> 查询
            </el-button>
            <el-button
              v-permission="['erp:order:create']"
              type="success"
              @click="openCreateDrawer"
            >
              <el-icon><Plus /></el-icon> 新建销售订单
            </el-button>
          </el-form-item>
        </el-form>
      </div>

      <!-- 订单主表格 -->
      <el-table
        v-loading="loading"
        :data="orderList"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="order_no"
          label="订单编号"
          width="150"
          sortable
        >
          <template #default="{ row }">
            <span
              class="order-no-link"
              @click="viewDetail(row)"
            >{{ row.order_no }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="customer_name"
          label="客户名称"
          min-width="160"
          show-overflow-tooltip
        />
        <el-table-column
          label="合同信息"
          width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div v-if="row.contract_no">
              <span style="font-weight: 500;">{{ row.contract_no }}</span>
              <el-tag
                size="small"
                type="info"
                style="margin-left: 6px;"
              >
                {{ row.contract_type }}类
              </el-tag>
            </div>
            <span
              v-else
              style="color: #909399; font-size: 12px;"
            >无合同号</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="salesperson_name"
          label="销售员"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <span>{{ row.salesperson_name || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="order_type"
          label="类型"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getOrderTypeTag(row.order_type)"
              effect="plain"
              size="small"
            >
              {{ formatOrderType(row.order_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="risk_level"
          label="风险自评"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getRiskTag(row.risk_level)"
              size="small"
              effect="light"
            >
              {{ formatRisk(row.risk_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="附件"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <div style="font-size: 12px; display: flex; justify-content: center; gap: 4px;">
              <el-tag
                v-if="row.contract_attachments && row.contract_attachments.length > 0"
                size="small"
                type="info"
              >
                合同:{{ row.contract_attachments.length }}
              </el-tag>
              <el-tag
                v-if="row.risk_attachments && row.risk_attachments.length > 0"
                size="small"
                type="warning"
              >
                风险:{{ row.risk_attachments.length }}
              </el-tag>
              <span
                v-if="(!row.contract_attachments || row.contract_attachments.length === 0) && (!row.risk_attachments || row.risk_attachments.length === 0)"
                style="color: #c0c4cc;"
              >-</span>
            </div>
          </template>
        </el-table-column>
        <el-table-column
          prop="job_no"
          label="非标作业号"
          width="135"
          align="center"
        >
          <template #default="{ row }">
            <el-tooltip
              v-if="row.job_no"
              content="点击一屏穿透全链时间线 (JobChainView)"
              placement="top"
            >
              <el-tag
                type="warning"
                effect="dark"
                class="job-no-tag"
                @click="goToJobChain(row.job_no)"
              >
                <el-icon><Share /></el-icon> {{ row.job_no }}
              </el-tag>
            </el-tooltip>
            <span
              v-else
              style="color: #909399; font-size: 12px;"
            >未签发</span>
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
              :type="getStatusTag(row.status)"
              size="small"
            >
              {{ formatStatus(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="total_amount"
          label="合同总金额"
          width="130"
          align="right"
        >
          <template #default="{ row }">
            <span
              v-if="row.total_amount !== null && row.total_amount !== undefined"
              class="amount-text"
            >
              ¥ {{ Number(row.total_amount).toLocaleString('zh-CN', { minimumFractionDigits: 2 }) }}
            </span>
            <span
              v-else
              style="color: #c0c4cc; font-size: 12px; font-style: italic;"
            >
              *** (受控隐藏)
            </span>
          </template>
        </el-table-column>
        <el-table-column
          label="销售通知/转技术"
          width="155"
          align="center"
        >
          <template #default="{ row }">
            <div v-if="row.sales_notice_issued">
              <el-tag
                size="small"
                type="success"
                effect="dark"
                style="cursor: pointer;"
                @click="openSalesNoticeViewDialog(row)"
              >
                <el-icon><Document /></el-icon> {{ row.sales_notice_no }}
              </el-tag>
              <div style="font-size: 11px; margin-top: 3px;">
                <el-tag
                  size="small"
                  :type="row.has_automation ? 'primary' : 'info'"
                  effect="plain"
                >
                  {{ row.has_automation ? '机电协同' : '纯机械' }}
                </el-tag>
              </div>
            </div>
            <div v-else>
              <el-button
                v-if="row.status === 'CONFIRMED' || row.status === 'IN_PRODUCTION' || (row.status === 'IN_REVIEW' && row.job_no)"
                v-permission="['erp:order:edit']"
                size="small"
                type="warning"
                plain
                @click="openSalesNoticeDialog(row)"
              >
                出具销售通知
              </el-button>
              <span
                v-else
                style="color: #909399; font-size: 12px;"
              >待合同核准</span>
            </div>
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
          width="360"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button-group>
              <el-button
                size="small"
                type="primary"
                link
                @click="viewDetail(row)"
              >
                详情
              </el-button>
              <el-button
                v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                v-permission="['erp:order:edit']"
                size="small"
                type="primary"
                link
                @click="openEditDrawer(row)"
              >
                编辑
              </el-button>
              <el-button
                v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                v-permission="['erp:order:submit']"
                size="small"
                type="warning"
                link
                @click="handleSubmitReview(row)"
              >
                送审
              </el-button>
              <el-button
                v-if="row.status === 'IN_REVIEW' || row.review_stage || row.status === 'CONFIRMED'"
                size="small"
                type="success"
                link
                @click="openReviewDialog(row)"
              >
                审批看板
              </el-button>
              <el-button
                v-if="row.sales_notice_issued"
                size="small"
                type="success"
                link
                @click="openSalesNoticeViewDialog(row)"
              >
                通知单
              </el-button>
              <el-button
                v-else-if="row.status === 'CONFIRMED' || row.status === 'IN_PRODUCTION' || (row.status === 'IN_REVIEW' && row.job_no)"
                v-permission="['erp:order:edit']"
                size="small"
                type="primary"
                link
                @click="openSalesNoticeDialog(row)"
              >
                出销售通知
              </el-button>
              <el-button
                v-if="!row.job_no && (row.status === 'DRAFT' || row.status === 'IN_REVIEW')"
                v-permission="['erp:order:approve']"
                size="small"
                type="warning"
                link
                @click="handleConfirmAndSignJob(row)"
              >
                直接签发
              </el-button>
              <el-button
                size="small"
                type="info"
                link
                @click="handleOpenAtpDialog(row)"
              >
                ATP试算
              </el-button>
              <el-button
                v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                v-permission="['erp:order:delete']"
                size="small"
                type="danger"
                link
                @click="handleDeleteOrder(row)"
              >
                删除
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页控制 -->
      <div class="pagination-bar">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchOrderList"
          @current-change="fetchOrderList"
        />
      </div>
    </el-card>

    <!-- 订单新建/编辑抽屉 (三层模型结构 + 合同与多附件支持) -->
    <el-drawer
      v-model="drawerVisible"
      :title="drawerTitle"
      size="80%"
      destroy-on-close
    >
      <el-form
        ref="orderFormRef"
        :model="orderForm"
        :rules="orderRules"
        label-width="110px"
        class="order-edit-form"
      >
        <el-divider content-position="left">
          1. 销售订单抬头与合同信息 (Header)
        </el-divider>
        <el-row :gutter="20">
          <el-col :span="8">
            <el-form-item label="订单编号">
              <el-input
                v-model="orderForm.order_no"
                placeholder="留空则系统自动编号 SO-YYYY-NNN"
                :disabled="isEdit"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item
              label="客户名称"
              prop="customer_name"
            >
              <div style="display: flex; width: 100%; gap: 6px;">
                <el-select
                  v-model="orderForm.customer_id"
                  filterable
                  clearable
                  placeholder="请选择或搜索客户"
                  style="flex: 1;"
                  @change="onCustomerSelect"
                  @clear="onCustomerClear"
                >
                  <el-option
                    v-for="c in customerOptions"
                    :key="c.id"
                    :label="c.short_name ? `${c.name} (${c.short_name})` : c.name"
                    :value="c.id"
                  >
                    <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                      <span style="font-weight: 500;">{{ c.name }}</span>
                      <span style="color: #94a3b8; font-size: 12px; margin-left: 10px;">{{ c.code }}</span>
                    </div>
                  </el-option>
                  <template #footer>
                    <div style="padding: 6px 12px; border-top: 1px solid #f1f5f9; text-align: center;">
                      <el-button
                        type="primary"
                        link
                        size="small"
                        :icon="Plus"
                        @click="openQuickCustomerDialog"
                      >
                        + 没有找到？在此页面快速新增客户
                      </el-button>
                    </div>
                  </template>
                </el-select>
                <el-tooltip
                  content="若客户尚未建档，可直接在此页面快速新增"
                  placement="top"
                >
                  <el-button
                    type="primary"
                    plain
                    :icon="Plus"
                    @click="openQuickCustomerDialog"
                  >
                    新建客户
                  </el-button>
                </el-tooltip>
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item
              label="订单类型"
              prop="order_type"
            >
              <el-select
                v-model="orderForm.order_type"
                style="width: 100%;"
                @change="onOrderTypeChange"
              >
                <el-option
                  label="T - 非标特殊整机 (自动签发 T26xxx)"
                  value="T"
                />
                <el-option
                  label="P - 特殊配件/维保备件 (自动签发 P26xxx)"
                  value="P"
                />
                <el-option
                  label="STD - 标准化常备整机"
                  value="STD"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col
            :span="24"
            style="margin-bottom: 12px;"
          >
            <el-alert
              v-if="orderForm.order_type === 'STD'"
              type="success"
              :closable="false"
              show-icon
              title="【定型量产产品通道 (STD)】适用成熟定型机型。订单明细行必须绑定已生效的制造 MBOM，评审直接走销售总监（谭洪明）快速审核通道。"
            />
            <el-alert
              v-else-if="orderForm.order_type === 'T'"
              type="warning"
              :closable="false"
              show-icon
              title="【非标特殊整机通道 (T)】适用按单定制设备。前期合同评审允许 BOM 留空（以技术协议为准），评审通过出销售通知签发 T26xxx 并派发技术设计。"
            />
            <el-alert
              v-else-if="orderForm.order_type === 'P'"
              type="info"
              :closable="false"
              show-icon
              title="【特殊配件/备件通道 (P)】适用备品备件维保订单。走销售总监快速审批，核准后自动原子签发 P26xxx 作业号。"
            />
          </el-col>
          <el-col :span="8">
            <el-form-item label="合同编号">
              <el-input
                v-model="orderForm.contract_no"
                placeholder="填写双方签署的合同编号"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="合同类型">
              <el-select
                v-model="orderForm.contract_type"
                style="width: 100%;"
              >
                <el-option
                  label="A类 (重大项目/非标主机)"
                  value="A"
                />
                <el-option
                  label="B类 (普通项目/成套设备)"
                  value="B"
                />
                <el-option
                  label="C类 (常规配件/零星订购)"
                  value="C"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="销售人员">
              <el-select
                v-model="orderForm.salesperson_id"
                placeholder="选择销售人员"
                filterable
                clearable
                style="width: 100%;"
                @change="onSalespersonChange"
              >
                <el-option
                  v-for="u in usersOptions"
                  :key="u.id"
                  :label="`${u.name} (${u.username})`"
                  :value="u.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="风险自评">
              <el-select
                v-model="orderForm.risk_level"
                style="width: 100%;"
              >
                <el-option
                  label="低风险 (常规条款/标准交期)"
                  value="LOW"
                />
                <el-option
                  label="中风险 (交期紧张/有质保保证金)"
                  value="MEDIUM"
                />
                <el-option
                  label="高风险 (严格赔偿/特殊技术协议)"
                  value="HIGH"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item
              label="承诺交期"
              prop="promise_date"
            >
              <el-date-picker
                v-model="orderForm.promise_date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="客户合同承诺交期"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="合同签订日">
              <el-date-picker
                v-model="orderForm.sign_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="增值税率">
              <el-input-number
                v-model="orderForm.tax_rate"
                :step="0.01"
                :min="0"
                :max="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="自动化控制">
              <el-switch
                v-model="orderForm.has_automation"
                active-text="包含自动化"
                inactive-text="纯机械结构"
              />
            </el-form-item>
          </el-col>
          <el-col :span="16">
            <el-form-item label="商务备注">
              <el-input
                v-model="orderForm.notes"
                type="textarea"
                :rows="2"
                placeholder="填写商务交付、付款节点及技术要求"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 合同多附件与风险依据多附件卡片 -->
        <el-row
          :gutter="20"
          style="margin-bottom: 16px;"
        >
          <el-col :span="12">
            <div class="attachment-upload-box">
              <div class="attach-box-header">
                <span class="attach-box-title">
                  <el-icon><Document /></el-icon> 合同文本及协议附件 (支持多附件)
                </span>
                <el-upload
                  action=""
                  :http-request="(req: any) => handleUploadAttachment(req, 'contract')"
                  :show-file-list="false"
                  multiple
                >
                  <el-button
                    size="small"
                    type="primary"
                    plain
                  >
                    <el-icon><Paperclip /></el-icon> 上传合同附件
                  </el-button>
                </el-upload>
              </div>
              <div
                v-if="!orderForm.contract_attachments || orderForm.contract_attachments.length === 0"
                class="attach-empty"
              >
                暂无合同附件，请点击右上角上传
              </div>
              <div
                v-else
                class="attach-list"
              >
                <div
                  v-for="(att, aIdx) in orderForm.contract_attachments"
                  :key="aIdx"
                  class="attach-item"
                >
                  <div class="attach-info">
                    <el-icon><Document /></el-icon>
                    <a
                      :href="`/api/v1/erp/orders/attachment-file/contract/${att.filename}`"
                      target="_blank"
                      class="attach-link"
                      style="margin-left: 5px;"
                    >
                      {{ att.filename }}
                    </a>
                    <span class="attach-meta">({{ formatFileSize(att.size) }})</span>
                  </div>
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="removeAttachment('contract', aIdx)"
                  >
                    删除
                  </el-button>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="attachment-upload-box">
              <div class="attach-box-header">
                <span class="attach-box-title">
                  <el-icon><Document /></el-icon> 销售自评风险依据附件 (支持多附件)
                </span>
                <el-upload
                  action=""
                  :http-request="(req: any) => handleUploadAttachment(req, 'risk')"
                  :show-file-list="false"
                  multiple
                >
                  <el-button
                    size="small"
                    type="warning"
                    plain
                  >
                    <el-icon><Paperclip /></el-icon> 上传风险依据
                  </el-button>
                </el-upload>
              </div>
              <div
                v-if="!orderForm.risk_attachments || orderForm.risk_attachments.length === 0"
                class="attach-empty"
              >
                暂无风险评估附件，可上传付款背书、交期备忘等
              </div>
              <div
                v-else
                class="attach-list"
              >
                <div
                  v-for="(att, aIdx) in orderForm.risk_attachments"
                  :key="aIdx"
                  class="attach-item"
                >
                  <div class="attach-info">
                    <el-icon><Document /></el-icon>
                    <a
                      :href="`/api/v1/erp/orders/attachment-file/risk/${att.filename}`"
                      target="_blank"
                      class="attach-link"
                      style="margin-left: 5px;"
                    >
                      {{ att.filename }}
                    </a>
                    <span class="attach-meta">({{ formatFileSize(att.size) }})</span>
                  </div>
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="removeAttachment('risk', aIdx)"
                  >
                    删除
                  </el-button>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>

        <el-divider content-position="left">
          <span>2. 订购产品物料明细行 (Line Items)</span>
          <el-button
            type="primary"
            size="small"
            style="margin-left: 15px;"
            @click="handleAddLine"
          >
            <el-icon><Plus /></el-icon> 添加行项目
          </el-button>
          <span style="margin-left: 20px; font-size: 13px; font-weight: normal; color: #475569;">
            订单总额: <strong style="color: #059669; font-size: 15px;">¥ {{ formatCurrency(totalOrderAmount) }}</strong>
          </span>
        </el-divider>

        <div
          v-if="!orderForm.lines || orderForm.lines.length === 0"
          class="empty-lines-tip"
        >
          暂未添加订单物料行，请点击上方按钮添加！
        </div>

        <div
          v-for="(line, idx) in orderForm.lines"
          :key="idx"
          class="line-item-card"
        >
          <div class="line-header">
            <span class="line-title">行 #{{ idx + 1 }}</span>
            <div>
              <el-button
                size="small"
                type="warning"
                plain
                @click="openSuperBomConfig(idx)"
              >
                超级 BOM 选配派生
              </el-button>
              <el-button
                size="small"
                type="danger"
                link
                @click="handleRemoveLine(idx)"
              >
                删除行
              </el-button>
            </div>
          </div>

          <!-- 第一行：物料选择与制造 MBOM 绑定 -->
          <el-row :gutter="15">
            <el-col :span="12">
              <el-form-item
                label="选择物料"
                required
              >
                <el-select
                  v-model="line.material_id"
                  placeholder="选择整机或配件物料"
                  filterable
                  style="width: 100%;"
                  @change="(val: number) => onMaterialChange(idx, val)"
                >
                  <el-option
                    v-for="m in materialOptions"
                    :key="m.id"
                    :label="`${m.code} - ${m.name}`"
                    :value="m.id"
                  />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                :label="orderForm.order_type === 'STD' ? '绑定MBOM (定型必选)' : '绑定MBOM (非标前期选填)'"
                :required="orderForm.order_type === 'STD'"
              >
                <el-select
                  v-model="line.bom_id"
                  :placeholder="orderForm.order_type === 'STD' ? '定型产品必须绑定生效制造 MBOM' : '非标产品前期可留空（待技术出图后回填）'"
                  clearable
                  filterable
                  style="width: 100%;"
                >
                  <el-option
                    v-for="b in mbomOptions"
                    :key="b.id"
                    :label="`${b.bom_code} (${b.version}) - ${b.status}`"
                    :value="b.id"
                  />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 第二行：订购数量、含税单价(元)、合计金额(元) 独立一行，金额显示框拉长，支持上百万并保留两位小数 -->
          <el-row :gutter="15">
            <el-col :span="7">
              <el-form-item
                label="订购数量"
                required
              >
                <el-input-number
                  v-model="line.qty"
                  :min="1"
                  :max="9999999"
                  :step="1"
                  controls-position="right"
                  placeholder="数量"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item label="含税单价(元)">
                <el-input-number
                  v-model="line.unit_price"
                  :min="0"
                  :max="999999999.99"
                  :precision="2"
                  :step="1000"
                  controls-position="right"
                  placeholder="0.00"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="9">
              <el-form-item label="合计金额(元)">
                <el-input
                  :model-value="formatCurrency((line.qty || 0) * (line.unit_price || 0))"
                  readonly
                  class="amount-display-input"
                  style="width: 100%;"
                  placeholder="0.00"
                >
                  <template #prefix>
                    <span style="color: #059669; font-weight: 700; margin-right: 2px;">¥</span>
                  </template>
                </el-input>
              </el-form-item>
            </el-col>
          </el-row>

          <!-- 计划行 Schedule Lines (分批交付) -->
          <div class="schedule-section">
            <div class="schedule-title">
              <span>交付计划分批 (Schedule Lines，用于多台套分批交付与MPS毛需求):</span>
              <el-button
                size="small"
                type="primary"
                link
                @click="handleAddSchedule(idx)"
              >
                + 增加交付批次
              </el-button>
            </div>
            <el-table
              :data="line.schedules"
              size="small"
              border
              style="margin-top: 8px;"
            >
              <el-table-column
                label="台套分批号"
                width="140"
              >
                <template #default="{ row: sch }">
                  <el-input
                    v-model="sch.set_no"
                    size="small"
                    placeholder="如 -01, -02"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="本批交付数量"
                width="140"
              >
                <template #default="{ row: sch }">
                  <el-input-number
                    v-model="sch.qty"
                    size="small"
                    :min="1"
                    style="width: 100%;"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="本批承诺交期"
                min-width="180"
              >
                <template #default="{ row: sch }">
                  <el-date-picker
                    v-model="sch.promise_date"
                    type="date"
                    value-format="YYYY-MM-DD"
                    size="small"
                    style="width: 100%;"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="80"
                align="center"
              >
                <template #default="{ $index: sIdx }">
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="handleRemoveSchedule(idx, sIdx)"
                  >
                    移除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </div>
      </el-form>

      <template #footer>
        <div
          class="drawer-footer"
          style="display: flex; justify-content: space-between; align-items: center;"
        >
          <div style="font-size: 14px; color: #475569;">
            订单总额合计：<span style="color: #059669; font-size: 18px; font-weight: 700; font-family: 'Roboto Mono', Consolas, monospace;">¥ {{ formatCurrency(totalOrderAmount) }}</span>
          </div>
          <div>
            <el-button @click="drawerVisible = false">
              取消
            </el-button>
            <el-button
              type="primary"
              :loading="saving"
              @click="handleSaveOrder"
            >
              保存订单草稿
            </el-button>
          </div>
        </div>
      </template>
    </el-drawer>

    <!-- 全景合同评审与审批看板模态框 -->
    <el-dialog
      v-model="reviewDialogVisible"
      :title="`合同评审会签看板 - [${currentReviewOrder?.order_no || ''}]`"
      width="920px"
      destroy-on-close
    >
      <div v-loading="reviewLoading">
        <!-- 顶部信息摘要 -->
        <div class="review-header-banner">
          <div class="banner-item">
            <span class="banner-label">订单号:</span>
            <span class="banner-value">{{ currentReviewOrder?.order_no }}</span>
          </div>
          <div class="banner-item">
            <span class="banner-label">订货客户:</span>
            <span class="banner-value">{{ currentReviewOrder?.customer_name }}</span>
          </div>
          <div class="banner-item">
            <span class="banner-label">合同类型:</span>
            <el-tag
              size="small"
              type="info"
            >
              {{ currentReviewOrder?.contract_no || '无合同号' }} ({{ currentReviewOrder?.contract_type }}类)
            </el-tag>
          </div>
          <div class="banner-item">
            <span class="banner-label">风险等级:</span>
            <el-tag
              :type="getRiskTag(currentReviewOrder?.risk_level)"
              size="small"
            >
              {{ formatRisk(currentReviewOrder?.risk_level) }}
            </el-tag>
          </div>
          <div class="banner-item">
            <span class="banner-label">当前流转阶段:</span>
            <el-tag
              :type="getStageTag(reviewProgressData?.current_stage)"
              effect="dark"
              size="small"
            >
              {{ formatStage(reviewProgressData?.current_stage) }}
            </el-tag>
          </div>
        </div>

        <!-- 流程步骤条 (非标整机 T 类专属五阶段) -->
        <el-steps
          v-if="currentReviewOrder?.order_type === 'T'"
          :active="getStepActive(reviewProgressData?.current_stage)"
          finish-status="success"
          align-center
          style="margin: 20px 0;"
        >
          <el-step
            title="六部门初审"
            description="并行初评·独立驳回"
          />
          <el-step
            title="六部门再确认"
            description="通览意见·退回起点"
          />
          <el-step
            title="市场部审核"
            description="意见采纳·专业风险"
          />
          <el-step
            title="领导终审"
            description="签发T号·派发钉钉"
          />
          <el-step
            title="阅签闭环"
            description="指定人查阅·待办销项"
          />
        </el-steps>

        <!-- 分支 A：常规品 (STD) 与 配件 (P) 快速审批卡片 -->
        <div
          v-if="currentReviewOrder?.order_type !== 'T' || reviewProgressData?.current_stage === 'FAST_SALES_MGR'"
          class="stage-section fast-mgr-section"
        >
          <div class="section-title">
            销售总监快速审核 (销售总监：谭洪明 · 钉钉待办推送)
          </div>
          <p style="font-size: 13px; color: #64748b; margin-bottom: 10px;">
            常规产品与零星配件订单无需走六部门长流程会签，由销售总监（谭洪明）把关并同步推送钉钉待办。审核通过后配件订单自动原子签发 <code>P26xxx</code> 作业号并转入确认生产。
          </p>
          <el-form label-width="90px">
            <el-form-item label="审核批注">
              <el-input
                v-model="fastReviewComment"
                type="textarea"
                :rows="2"
                placeholder="请输入审核批注或驳回说明..."
              />
            </el-form-item>
            <div style="display: flex; justify-content: flex-end; gap: 10px;">
              <el-button
                type="danger"
                plain
                @click="submitFastReview('REJECT')"
              >
                驳回订单
              </el-button>
              <el-button
                type="success"
                @click="submitFastReview('PASS')"
              >
                审核通过 (配件自动签发 P 号)
              </el-button>
            </div>
          </el-form>
        </div>

        <!-- 分支 B：非标整机 T 类 深度五阶段审批卡片 -->
        <div v-else>
          <!-- 阶段 1 & 2：六部门会签网格看板 (行级任务隔离，彻底解决多部门覆盖 Bug) -->
          <div
            v-if="currentReviewOrder?.order_type === 'T' || reviewProgressData?.department_tasks?.length > 0"
            class="stage-section"
          >
            <div class="section-title">
              {{ reviewProgressData?.current_stage === 'S2_DEPT_RECONFIRM' ? '第二阶段：六部门再次确认 (通览全部门意见，此时及后续驳回直接退回发起人草稿)' : '第一阶段：六部门并行初审与销售员处理意见 (各部门独立行级加锁，某部门意见独立驳回与答复)' }}
            </div>
            <div class="dept-grid">
              <div
                v-for="dept in displayDepartments"
                :key="dept.dept_code"
                class="dept-card"
                :class="{
                  'status-agreed': dept.status === 'PASS' || dept.status === 'AGREED',
                  'status-rejected': dept.status === 'REJECTED'
                }"
              >
                <div class="dept-card-header">
                  <div>
                    <span class="dept-name">{{ dept.dept_name }}</span>
                    <span
                      v-if="dept.assignee_name"
                      style="font-size: 12px; color: #64748b; margin-left: 6px; font-weight: normal;"
                    >
                      ({{ dept.assignee_name }})
                    </span>
                  </div>
                  <el-tag
                    size="small"
                    :type="dept.status === 'PASS' || dept.status === 'AGREED' ? 'success' : dept.status === 'REJECTED' ? 'danger' : 'info'"
                  >
                    {{ dept.status === 'PASS' || dept.status === 'AGREED' ? '已同意' : dept.status === 'REJECTED' ? '有意见/驳回' : '待审核' }}
                  </el-tag>
                </div>
                <div class="dept-card-body">
                  <div class="opinion-block">
                    <div class="opinion-title">
                      部门审查意见:
                    </div>
                    <div
                      v-if="dept.comment"
                      class="dept-comment-text"
                    >
                      {{ dept.comment }}
                    </div>
                    <div
                      v-else
                      style="color: #94a3b8; font-style: italic;"
                    >
                      暂无评审意见
                    </div>
                  </div>

                  <!-- 销售员处理意见 / 采纳答复 -->
                  <div
                    v-if="dept.sales_reply"
                    class="sales-reply-box"
                  >
                    <div class="sales-reply-title">
                      <el-icon><User /></el-icon> 销售员处理意见:
                    </div>
                    <div class="sales-reply-content">
                      {{ dept.sales_reply }}
                    </div>
                  </div>

                  <div
                    v-if="dept.operator_name"
                    class="dept-operator-meta"
                  >
                    审查人: {{ dept.operator_name }}
                  </div>
                </div>
                <div
                  v-if="reviewProgressData?.current_stage === 'S1_DEPT_INITIAL' || reviewProgressData?.current_stage === 'S2_DEPT_RECONFIRM'"
                  class="dept-card-footer"
                >
                  <el-button
                    v-if="dept.status === 'REJECTED'"
                    size="small"
                    type="warning"
                    link
                    @click="openAdoptModal(dept)"
                  >
                    沟通答复
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    link
                    @click="openDeptReviewModal(dept)"
                  >
                    本部门审核
                  </el-button>
                </div>
              </div>
            </div>
          </div>

          <!-- 阶段 3：市场部经理审核卡片 -->
          <div
            v-if="reviewProgressData?.current_stage === 'S3_MARKET' || reviewProgressData?.market_adoption_opinion || reviewProgressData?.market_risk_identification || reviewProgressData?.current_stage === 'S4_LEADERSHIP' || reviewProgressData?.current_stage === 'S5_READ_OPINION' || reviewProgressData?.current_stage === 'COMPLETED'"
            class="stage-section"
          >
            <div class="section-title">
              第三阶段：市场部经理审核 (市场部负责人：周海涛 · 汇总各部门意见采纳情况，录入专业风险识别)
            </div>
            <el-form
              label-width="120px"
              class="stage-form"
            >
              <el-form-item label="部门意见采纳">
                <el-input
                  v-model="marketReviewForm.adoption_opinion"
                  type="textarea"
                  :rows="2"
                  placeholder="汇总各部门意见采纳及沟通处理结果..."
                  :disabled="reviewProgressData?.current_stage !== 'S3_MARKET'"
                />
              </el-form-item>
              <el-form-item label="专业风险识别">
                <el-input
                  v-model="marketReviewForm.risk_identification"
                  type="textarea"
                  :rows="2"
                  placeholder="由市场部把关商务与履约关键风险点..."
                  :disabled="reviewProgressData?.current_stage !== 'S3_MARKET'"
                />
              </el-form-item>
              <div
                v-if="reviewProgressData?.current_stage === 'S3_MARKET'"
                style="display: flex; justify-content: flex-end; gap: 10px;"
              >
                <el-button
                  type="danger"
                  plain
                  @click="submitMarketReview('REJECT')"
                >
                  驳回修改 (退回草稿)
                </el-button>
                <el-button
                  type="primary"
                  @click="submitMarketReview('PASS')"
                >
                  市场部审核通过
                </el-button>
              </div>
            </el-form>
          </div>

          <!-- 阶段 4：领导终审卡片 -->
          <div
            v-if="reviewProgressData?.current_stage === 'S4_LEADERSHIP' || reviewProgressData?.leadership_vp_comment || reviewProgressData?.leadership_gm_comment || reviewProgressData?.current_stage === 'S5_READ_OPINION' || reviewProgressData?.current_stage === 'COMPLETED'"
            class="stage-section"
          >
            <div class="section-title">
              第四阶段：销售总监/总经理终审 (销售总监：谭洪明 · 终审通过原子签发 T26xxx 作业号，并向指定人员下发钉钉待办)
            </div>
            <el-form
              label-width="120px"
              class="stage-form"
            >
              <el-form-item label="主管副总意见">
                <el-input
                  v-model="leadershipReviewForm.vp_comment"
                  type="textarea"
                  :rows="2"
                  placeholder="副总经理审批意见..."
                  :disabled="reviewProgressData?.current_stage !== 'S4_LEADERSHIP'"
                />
              </el-form-item>
              <el-form-item label="总经理终审意见">
                <el-input
                  v-model="leadershipReviewForm.gm_comment"
                  type="textarea"
                  :rows="2"
                  placeholder="总经理终审批准意见..."
                  :disabled="reviewProgressData?.current_stage !== 'S4_LEADERSHIP'"
                />
              </el-form-item>
              <el-form-item label="指定阅签人员">
                <el-select
                  v-model="leadershipReviewForm.receiver_user_ids"
                  multiple
                  filterable
                  placeholder="选择需要查阅领导批示意见并销项的人员 (系统将自动派送钉钉待办)"
                  style="width: 100%;"
                  :disabled="reviewProgressData?.current_stage !== 'S4_LEADERSHIP'"
                >
                  <el-option
                    v-for="u in usersOptions"
                    :key="u.id"
                    :label="`${u.name} (${u.username})`"
                    :value="u.id"
                  />
                </el-select>
              </el-form-item>
              <div
                v-if="reviewProgressData?.current_stage === 'S4_LEADERSHIP'"
                style="display: flex; justify-content: flex-end; gap: 10px;"
              >
                <el-button
                  type="danger"
                  plain
                  @click="submitLeadershipReview('REJECT')"
                >
                  终审驳回 (退回草稿)
                </el-button>
                <el-button
                  type="success"
                  @click="submitLeadershipReview('PASS')"
                >
                  终审通过 (签发 T 号并派发钉钉待办)
                </el-button>
              </div>
            </el-form>
          </div>

          <!-- 阶段 5：指定人员查阅签收与钉钉待办销项闭环 -->
          <div
            v-if="reviewProgressData?.current_stage === 'S5_READ_OPINION' || reviewProgressData?.current_stage === 'COMPLETED'"
            class="stage-section"
          >
            <div class="section-title">
              第五阶段：领导意见查阅与钉钉待办销项闭环
            </div>
            <div style="background: #f8fafc; padding: 12px; border-radius: 6px; margin-bottom: 12px; font-size: 13px;">
              <div><strong>副总意见：</strong>{{ reviewProgressData?.leadership_vp_comment || '无' }}</div>
              <div style="margin-top: 4px;">
                <strong>总经理意见：</strong>{{ reviewProgressData?.leadership_gm_comment || '无' }}
              </div>
              <div style="margin-top: 4px;">
                <strong>市场部风险识别：</strong>{{ reviewProgressData?.market_risk_identification || '无' }}
              </div>
            </div>

            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
              <span style="font-size: 13px; font-weight: 600; color: #475569;">领导指定人员查阅状态表 (已联动钉钉 Todo OpenAPI 官方待办):</span>
              <el-button
                v-if="reviewProgressData?.current_stage === 'S5_READ_OPINION'"
                type="success"
                size="small"
                @click="handleConfirmOpinionRead"
              >
                <el-icon><Check /></el-icon> 我已查阅并签收领导意见 (关闭钉钉待办)
              </el-button>
            </div>

            <el-table
              :data="reviewProgressData?.leadership_receivers || []"
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="user_name"
                label="指定人员"
                width="130"
              />
              <el-table-column
                prop="dept_name"
                label="所属部门"
                width="140"
              />
              <el-table-column
                label="查阅状态"
                width="110"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    :type="row.is_read ? 'success' : 'warning'"
                    size="small"
                  >
                    {{ row.is_read ? '已阅已销项' : '待阅待办中' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="read_at"
                label="签收时间"
                width="170"
                align="center"
              >
                <template #default="{ row }">
                  <span>{{ row.read_at || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="dingtalk_task_id"
                label="钉钉官方待办任务号"
                min-width="160"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  <span style="font-family: monospace; font-size: 12px; color: #64748b;">{{ row.dingtalk_task_id || '未生成' }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <!-- 阶段 6：出具销售通知单 (转技术派工协同) -->
          <div
            v-if="currentReviewOrder?.status === 'CONFIRMED' || reviewProgressData?.current_stage === 'COMPLETED' || reviewProgressData?.current_stage === 'S5_READ_OPINION' || currentReviewOrder?.job_no"
            class="stage-section"
            style="border: 1px solid #67c23a; background: #f0f9eb; padding: 16px; border-radius: 8px; margin-top: 16px;"
          >
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div>
                <div style="font-weight: 600; color: #2e7d32; font-size: 15px; margin-bottom: 4px; display: flex; align-items: center; gap: 6px;">
                  <el-icon><Check /></el-icon>
                  <span>合同评审已完成 · 已签发作业号：<strong style="color: #d97706;">{{ currentReviewOrder?.job_no || 'T26xxx' }}</strong></span>
                </div>
                <div style="font-size: 13px; color: #475569;">
                  <span v-if="currentReviewOrder?.sales_notice_issued">
                    已于 {{ currentReviewOrder?.sales_notice_time }} 成功出具销售通知单 [{{ currentReviewOrder?.sales_notice_no }}]，已向设计团队下发钉钉待办。
                  </span>
                  <span v-else>
                    下一步：由销售人员出具【销售通知单】，将技术协议与设计要求转交技术部（机械设计）与技术中心（自动化控制）。
                  </span>
                </div>
              </div>
              <div>
                <el-button
                  v-if="!currentReviewOrder?.sales_notice_issued"
                  type="success"
                  size="default"
                  @click="openSalesNoticeDialog(currentReviewOrder)"
                >
                  <el-icon><Document /></el-icon> 出具销售通知单 (转技术)
                </el-button>
                <el-button
                  v-else
                  type="primary"
                  size="default"
                  plain
                  @click="openSalesNoticeViewDialog(currentReviewOrder)"
                >
                  <el-icon><Document /></el-icon> 查看销售通知单详情
                </el-button>
              </div>
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="reviewDialogVisible = false">
          关闭看板
        </el-button>
      </template>
    </el-dialog>

    <!-- 部门独立审核对话框 (行级隔离保护防覆盖) -->
    <el-dialog
      v-model="deptReviewModalVisible"
      :title="`部门独立审核 - ${selectedDeptTask?.dept_name || ''}`"
      width="500px"
      destroy-on-close
    >
      <el-form label-width="90px">
        <el-form-item label="审核结论">
          <el-radio-group v-model="deptReviewAction">
            <el-radio value="PASS">
              审核同意
            </el-radio>
            <el-radio value="REJECT">
              有意见/独立驳回
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="审查意见">
          <el-input
            v-model="deptReviewComment"
            type="textarea"
            :rows="3"
            placeholder="请填写本部门审查意见或驳回改进要求..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="deptReviewModalVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="deptSubmitting"
          @click="submitDeptReview"
        >
          提交本部门审核 (行级隔离)
        </el-button>
      </template>
    </el-dialog>

    <!-- 意见采纳沟通答复对话框 -->
    <el-dialog
      v-model="adoptModalVisible"
      :title="`针对 ${selectedAdoptDept?.dept_name || ''} 意见的采纳沟通答复`"
      width="500px"
      destroy-on-close
    >
      <div style="background: #fef2f2; border: 1px solid #fecaca; padding: 10px; border-radius: 4px; margin-bottom: 12px; font-size: 13px;">
        <strong>部门原意见：</strong>{{ selectedAdoptDept?.comment || '无' }}
      </div>
      <el-form label-width="90px">
        <el-form-item label="沟通答复">
          <el-input
            v-model="adoptReplyComment"
            type="textarea"
            :rows="3"
            placeholder="请说明已采纳的整改方案或沟通结果，提交后该部门将进入复核..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="adoptModalVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="adoptSubmitting"
          @click="submitAdoptReply"
        >
          提交答复并提请复核
        </el-button>
      </template>
    </el-dialog>

    <!-- ATP 交付承诺可用量试算弹窗 -->
    <el-dialog
      v-model="atpDialogVisible"
      title="ATP 订单交付承诺可用量试算看板"
      width="750px"
      destroy-on-close
    >
      <div v-loading="atpLoading">
        <el-alert
          :type="atpResult?.all_sufficient ? 'success' : 'warning'"
          :title="atpResult?.all_sufficient ? '交付资源试算：全部订食物料供应充足，可按期承诺交付！' : '交付资源预警：部分物料供应不足，需安排排产工单或外协紧急采购！'"
          show-icon
          :closable="false"
          style="margin-bottom: 15px;"
        />
        <el-table
          :data="atpResult?.atp_items || []"
          border
          stripe
          style="width: 100%;"
        >
          <el-table-column
            prop="material_code"
            label="物料编码"
            width="140"
          />
          <el-table-column
            prop="material_name"
            label="物料名称"
            min-width="150"
            show-overflow-tooltip
          />
          <el-table-column
            prop="demand_qty"
            label="订货需求"
            width="90"
            align="center"
          />
          <el-table-column
            prop="stock_available_qty"
            label="公共在库"
            width="90"
            align="center"
          />
          <el-table-column
            prop="in_production_qty"
            label="在制工单"
            width="90"
            align="center"
          />
          <el-table-column
            prop="total_available_supply"
            label="可用供给"
            width="90"
            align="center"
          />
          <el-table-column
            prop="is_sufficient"
            label="状态"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.is_sufficient ? 'success' : 'danger'"
                size="small"
              >
                {{ row.is_sufficient ? '满足' : '短缺' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
      <template #footer>
        <el-button
          type="primary"
          @click="atpDialogVisible = false"
        >
          关闭
        </el-button>
      </template>
    </el-dialog>

    <!-- 快速新建客户主档案对话框 -->
    <el-dialog
      v-model="quickCustomerDialogVisible"
      title="在此页面快速新建客户档案"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="quickCustomerFormRef"
        :model="quickCustomerForm"
        :rules="quickCustomerRules"
        label-width="95px"
      >
        <el-form-item
          label="客户全称"
          prop="customer_name"
        >
          <el-input
            v-model="quickCustomerForm.customer_name"
            placeholder="请输入客户企业完整全称 (必填)"
          />
        </el-form-item>
        <el-form-item
          label="客户简称"
          prop="short_name"
        >
          <el-input
            v-model="quickCustomerForm.short_name"
            placeholder="如：中核二三、上海核工院 (选填)"
          />
        </el-form-item>
        <el-form-item
          label="客户编码"
          prop="customer_code"
        >
          <el-input
            v-model="quickCustomerForm.customer_code"
            placeholder="留空则系统自动分配 CUST-YYYYMM-NNN 唯一编码"
          />
        </el-form-item>
        <el-form-item
          label="行业领域"
          prop="industry"
        >
          <el-select
            v-model="quickCustomerForm.industry"
            placeholder="请选择或输入行业领域"
            filterable
            allow-create
            clearable
            style="width: 100%;"
          >
            <el-option
              label="核电与核化工装备"
              value="核电与核化工装备"
            />
            <el-option
              label="石油化工及储运"
              value="石油化工及储运"
            />
            <el-option
              label="船舶与海洋工程"
              value="船舶与海洋工程"
            />
            <el-option
              label="航空航天及国防"
              value="航空航天及国防"
            />
            <el-option
              label="特种高压流体与泵阀"
              value="特种高压流体与泵阀"
            />
            <el-option
              label="通用机械与科研试验"
              value="通用机械与科研试验"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item
              label="联系人"
              prop="contact_person"
            >
              <el-input
                v-model="quickCustomerForm.contact_person"
                placeholder="业务联系人"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="联系电话"
              prop="contact_phone"
            >
              <el-input
                v-model="quickCustomerForm.contact_phone"
                placeholder="手机号/座机"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item
          label="备注说明"
          prop="notes"
        >
          <el-input
            v-model="quickCustomerForm.notes"
            type="textarea"
            :rows="2"
            placeholder="可补充客户送货地址、合作要求等说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="quickCustomerDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="quickCustomerSubmitting"
          @click="submitQuickCreateCustomer"
        >
          立即保存并关联选定
        </el-button>
      </template>
    </el-dialog>

    <!-- 出具销售通知单 (转技术派工) 对话框 -->
    <el-dialog
      v-model="salesNoticeDialogVisible"
      title="出具销售通知单 (转技术派工与钉钉待办闭环)"
      width="700px"
      destroy-on-close
    >
      <div style="background: #eff6ff; border: 1px solid #bfdbfe; padding: 12px 16px; border-radius: 6px; margin-bottom: 16px; font-size: 13px; color: #1e3a8a;">
        <div style="font-weight: 600; margin-bottom: 4px;">
          📌 销售通知单出具指引：
        </div>
        <div>
          1. 提交后系统将正式出具全局唯一销售通知单号 (如 <code>SN-2026-001</code>)；
        </div>
        <div>
          2. 若非标订单尚未签发作业号，将在此时原子签发 <strong>T26xxx / P26xxx</strong> 并生成主台账；
        </div>
        <div>
          3. 自动向所选主责技术人员下发<strong>钉钉官方待办任务</strong>，启动图纸绘制与长周期物料采购。
        </div>
      </div>

      <el-descriptions
        border
        :column="2"
        size="small"
        style="margin-bottom: 16px;"
      >
        <el-descriptions-item label="销售订单号">
          <span style="font-weight: 600;">{{ salesNoticeForm.order_no }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="非标作业号">
          <span
            v-if="salesNoticeForm.job_no"
            style="font-weight: 600; color: #d97706;"
          >{{ salesNoticeForm.job_no }}</span>
          <el-tag
            v-else
            size="small"
            type="warning"
          >
            将原子自动签发
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="订货客户">
          {{ salesNoticeForm.customer_name }}
        </el-descriptions-item>
        <el-descriptions-item label="承诺交期">
          {{ salesNoticeForm.promise_date || '未约定' }}
        </el-descriptions-item>
      </el-descriptions>

      <el-form label-width="140px">
        <el-form-item label="自动化控制设计">
          <el-radio-group v-model="salesNoticeForm.has_automation">
            <el-radio :value="false">
              纯机械结构 (仅派发技术部，技术中心不参与)
            </el-radio>
            <el-radio :value="true">
              机电一体化 (同时派发技术部机械与技术中心自动化)
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          label="技术部 (机械主责)"
          required
        >
          <el-select
            v-model="salesNoticeForm.mech_designer_id"
            filterable
            placeholder="请选择技术部机械设计主责设计师"
            style="width: 100%;"
          >
            <el-option
              v-for="u in usersOptions"
              :key="u.id"
              :label="`${u.name} (${u.username})`"
              :value="u.id"
            />
          </el-select>
          <div style="font-size: 12px; color: #64748b; margin-top: 4px;">
            默认负责人：陈建（技术部）。负责机械结构图、装配图绘制及长周期钢材毛坯提报。
          </div>
        </el-form-item>

        <el-form-item
          v-if="salesNoticeForm.has_automation"
          label="技术中心 (电气主责)"
          required
        >
          <el-select
            v-model="salesNoticeForm.auto_designer_id"
            filterable
            placeholder="请选择技术中心自动化设计主责设计师"
            style="width: 100%;"
          >
            <el-option
              v-for="u in usersOptions"
              :key="u.id"
              :label="`${u.name} (${u.username})`"
              :value="u.id"
            />
          </el-select>
          <div style="font-size: 12px; color: #64748b; margin-top: 4px;">
            默认负责人：邱富彬（技术中心）。负责 PLC/电控系统、仪表传感器协议设计及电气件提报。
          </div>
        </el-form-item>

        <el-form-item label="技术协议与交底说明">
          <el-input
            v-model="salesNoticeForm.sales_notice_notes"
            type="textarea"
            :rows="3"
            placeholder="请填写给技术部门的交底重点、用户特殊技术协议要点、工况环境要求等..."
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="salesNoticeDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="salesNoticeSubmitting"
          @click="submitSalesNotice"
        >
          确认出具并转技术派工 (下发钉钉待办)
        </el-button>
      </template>
    </el-dialog>

    <!-- 销售通知单详情及技术派工闭环详情弹窗 -->
    <el-dialog
      v-model="salesNoticeViewDialogVisible"
      :title="`销售通知单详情 - ${salesNoticeDetail?.sales_notice_no || ''}`"
      width="820px"
      destroy-on-close
    >
      <div v-loading="salesNoticeDetailLoading">
        <div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #3b82f6; padding-bottom: 8px; margin-bottom: 16px;">
          <div>
            <span style="font-size: 18px; font-weight: 700; color: #1e293b;">内部销售通知单 (生产技术指令)</span>
            <span style="margin-left: 12px; font-family: monospace; font-size: 15px; color: #2563eb; font-weight: 600;">
              {{ salesNoticeDetail?.sales_notice_no }}
            </span>
          </div>
          <div>
            <el-tag
              :type="salesNoticeDetail?.has_automation ? 'primary' : 'info'"
              effect="dark"
            >
              {{ salesNoticeDetail?.has_automation ? '机电一体化协同' : '纯机械结构设计' }}
            </el-tag>
          </div>
        </div>

        <el-descriptions
          border
          :column="3"
          size="small"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="销售订单号">
            {{ salesNoticeDetail?.order_no }}
          </el-descriptions-item>
          <el-descriptions-item label="非标作业号">
            <span style="font-weight: 700; color: #d97706; font-family: monospace;">
              {{ salesNoticeDetail?.job_no || '未签发' }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="订货客户">
            {{ salesNoticeDetail?.customer_name }}
          </el-descriptions-item>
          <el-descriptions-item label="合同编号">
            {{ salesNoticeDetail?.contract_no || '无' }}
          </el-descriptions-item>
          <el-descriptions-item label="销售业务员">
            {{ salesNoticeDetail?.salesperson_name || '未指定' }}
          </el-descriptions-item>
          <el-descriptions-item label="合同交期">
            {{ salesNoticeDetail?.promise_date || '未约定' }}
          </el-descriptions-item>
          <el-descriptions-item
            label="出具时间"
            :span="3"
          >
            {{ salesNoticeDetail?.sales_notice_time ? new Date(salesNoticeDetail.sales_notice_time).toLocaleString('zh-CN') : '未出具' }}
          </el-descriptions-item>
          <el-descriptions-item
            label="技术交底说明"
            :span="3"
          >
            <div style="white-space: pre-wrap; color: #334155;">
              {{ salesNoticeDetail?.sales_notice_notes || '无特殊技术说明' }}
            </div>
          </el-descriptions-item>
        </el-descriptions>

        <!-- 订货产品清单 -->
        <div style="margin-bottom: 16px;">
          <div style="font-weight: 600; font-size: 14px; margin-bottom: 8px; color: #334155;">
            📦 订购产品及规格明细：
          </div>
          <el-table
            :data="salesNoticeDetail?.lines || []"
            border
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="#"
              width="50"
              align="center"
            />
            <el-table-column
              prop="material_code"
              label="物料编码"
              width="160"
            />
            <el-table-column
              prop="material_name"
              label="产品名称"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column
              prop="spec"
              label="规格型号"
              min-width="130"
              show-overflow-tooltip
            />
            <el-table-column
              prop="qty"
              label="订货数量"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <span>{{ row.qty }} {{ row.unit }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- 技术任务分发与钉钉待办闭环 -->
        <div>
          <div style="font-weight: 600; font-size: 14px; margin-bottom: 8px; color: #334155; display: flex; justify-content: space-between; align-items: center;">
            <span>🚀 技术任务分发协同状态 (已接入钉钉 Todo OpenAPI):</span>
            <span style="font-size: 12px; color: #64748b;">
              派发部门: 技术部(机械) {{ salesNoticeDetail?.has_automation ? '、技术中心(自动化)' : '' }}
            </span>
          </div>

          <el-table
            :data="salesNoticeDetail?.tech_tasks || []"
            border
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              prop="task_type"
              label="任务类别"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.task_type === 'MECH' ? 'primary' : 'warning'"
                  size="small"
                >
                  {{ row.task_type === 'MECH' ? '机械设计' : '自动化设计' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="dept_name"
              label="负责部门"
              width="110"
              align="center"
            />
            <el-table-column
              prop="designer_name"
              label="主责设计师"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <span style="font-weight: 600;">{{ row.designer_name }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="任务状态"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 'PENDING' ? 'warning' : 'success'"
                  size="small"
                >
                  {{ row.status === 'PENDING' ? '处理中' : '已完成' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="dingtalk_todo_id"
              label="钉钉官方待办 TaskID"
              min-width="160"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <span style="font-family: monospace; color: #475569; font-size: 12px;">
                  {{ row.dingtalk_todo_id || '已自动派送' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column
              prop="notes"
              label="交底说明"
              min-width="150"
              show-overflow-tooltip
            />
            <el-table-column
              label="后续协同"
              width="150"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="goToTechNoticeFromOrder(salesNoticeDetail?.job_no, row.task_type)"
                >
                  出具技术通知单 ➔
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>

      <template #footer>
        <el-button
          type="primary"
          @click="salesNoticeViewDialogVisible = false"
        >
          关闭
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Share, Document, Paperclip, Check, User } from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()

// 列表查询
const loading = ref(false)
const orderList = ref<any[]>([])
const searchForm = ref({
  keyword: '',
  order_type: '',
  status: ''
})
const pagination = ref({ page: 1, size: 20, total: 0 })

// 抽屉表单
const drawerVisible = ref(false)
const drawerTitle = ref('新建销售订单')
const isEdit = ref(false)
const saving = ref(false)
const orderFormRef = ref()
const currentOrderId = ref<number | null>(null)

const orderForm = ref<any>({
  order_no: '',
  customer_id: null,
  customer_name: '',
  order_type: 'T',
  contract_no: '',
  contract_type: 'A',
  salesperson_id: null,
  salesperson_name: '',
  risk_level: 'LOW',
  contract_attachments: [],
  risk_attachments: [],
  has_automation: false,
  sales_notice_notes: '',
  mech_designer_id: null,
  mech_designer_name: '',
  auto_designer_id: null,
  auto_designer_name: '',
  promise_date: '',
  sign_date: '',
  tax_rate: 0.13,
  notes: '',
  lines: []
})

const orderRules = {
  customer_name: [{ required: true, message: '请选择或快速新建订货客户', trigger: 'change' }],
  order_type: [{ required: true, message: '请选择订单类型', trigger: 'change' }]
}

// 选项数据
const customerOptions = ref<any[]>([])
const materialOptions = ref<any[]>([])
const mbomOptions = ref<any[]>([])
const usersOptions = ref<any[]>([])

// 出具销售通知单对话框状态
const salesNoticeDialogVisible = ref(false)
const salesNoticeSubmitting = ref(false)
const currentSalesNoticeOrder = ref<any>(null)
const salesNoticeForm = ref({
  order_id: 0,
  order_no: '',
  job_no: '',
  customer_name: '',
  total_amount: 0,
  promise_date: '',
  has_automation: false,
  mech_designer_id: null as number | null,
  mech_designer_name: '',
  auto_designer_id: null as number | null,
  auto_designer_name: '',
  sales_notice_notes: ''
})

// 销售通知单详情看板状态
const salesNoticeViewDialogVisible = ref(false)
const salesNoticeDetailLoading = ref(false)
const salesNoticeDetail = ref<any>(null)

// 快速新建客户主档案模态框与表单
const quickCustomerDialogVisible = ref(false)
const quickCustomerSubmitting = ref(false)
const quickCustomerFormRef = ref()
const quickCustomerForm = ref({
  customer_name: '',
  short_name: '',
  customer_code: '',
  industry: '',
  contact_person: '',
  contact_phone: '',
  notes: ''
})

const quickCustomerRules = {
  customer_name: [{ required: true, message: '请输入客户企业全称', trigger: 'blur' }]
}

// 会签与审批看板状态
const reviewDialogVisible = ref(false)
const reviewLoading = ref(false)
const currentReviewOrder = ref<any>(null)
const reviewProgressData = ref<any>(null)

// 快速审核 (STD/P)
const fastReviewComment = ref('')

// 部门独立审核模态框 (防覆盖)
const deptReviewModalVisible = ref(false)
const selectedDeptTask = ref<any>(null)
const deptReviewAction = ref('PASS')
const deptReviewComment = ref('')
const deptSubmitting = ref(false)

// 采纳答复模态框
const adoptModalVisible = ref(false)
const selectedAdoptDept = ref<any>(null)
const adoptReplyComment = ref('')
const adoptSubmitting = ref(false)

// 市场部审核表单
const marketReviewForm = ref({
  adoption_opinion: '',
  risk_identification: ''
})

// 领导终审表单
const leadershipReviewForm = ref({
  vp_comment: '',
  gm_comment: '',
  receiver_user_ids: [] as number[]
})

// ATP 看板
const atpDialogVisible = ref(false)
const atpLoading = ref(false)
const atpResult = ref<any>(null)

// 格式化与 Tag 工具
const formatOrderType = (t: string) => {
  if (t === 'T') return 'T (非标整机)'
  if (t === 'P') return 'P (非标配件)'
  return t || '标准品'
}

const getOrderTypeTag = (t: string) => {
  if (t === 'T') return 'warning'
  if (t === 'P') return 'info'
  return 'success'
}

const formatStatus = (s: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿',
    IN_REVIEW: '评审中',
    CONFIRMED: '已确认',
    IN_PRODUCTION: '生产中',
    DELIVERED: '已交付',
    CLOSED: '已关闭',
    REJECTED: '已驳回'
  }
  return map[s] || s
}

const getStatusTag = (s: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    IN_REVIEW: 'warning',
    CONFIRMED: 'primary',
    IN_PRODUCTION: '',
    DELIVERED: 'success',
    CLOSED: 'info',
    REJECTED: 'danger'
  }
  return map[s] || 'info'
}

const formatRisk = (r: string) => {
  const map: Record<string, string> = {
    LOW: '低风险',
    MEDIUM: '中风险',
    HIGH: '高风险'
  }
  return map[r] || r || '低风险'
}

const getRiskTag = (r: string) => {
  if (r === 'HIGH') return 'danger'
  if (r === 'MEDIUM') return 'warning'
  return 'success'
}

const formatFileSize = (bytes: number) => {
  if (!bytes) return '0 B'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

const formatCurrency = (val: number | string | null | undefined) => {
  const num = Number(val)
  if (isNaN(num) || num === null || num === undefined) return '0.00'
  return num.toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })
}

const totalOrderAmount = computed(() => {
  if (!orderForm.value.lines || orderForm.value.lines.length === 0) return 0
  return orderForm.value.lines.reduce(
    (sum, l) => sum + (Number(l.qty) || 0) * (Number(l.unit_price) || 0),
    0
  )
})

const formatStage = (st: string) => {
  const map: Record<string, string> = {
    S1_DEPT_INITIAL: '第一阶段：六部门并行初审',
    S2_DEPT_RECONFIRM: '第二阶段：六部门再次确认',
    S3_MARKET: '第三阶段：市场部经理审核',
    S4_LEADERSHIP: '第四阶段：领导终审与交底指派',
    S5_READ_OPINION: '第五阶段：指定人员阅签中',
    FAST_SALES_MGR: '常规品/配件：销售经理快速审核',
    COMPLETED: '全流程办结已生效',
    DRAFT: '草稿阶段',
    REJECTED: '已退回起点(草稿)'
  }
  return map[st] || st || '流转中'
}

const getStageTag = (st: string) => {
  if (st === 'COMPLETED') return 'success'
  if (st === 'REJECTED') return 'danger'
  return 'warning'
}

const getStepActive = (st: string) => {
  if (st === 'S1_DEPT_INITIAL') return 0
  if (st === 'S2_DEPT_RECONFIRM') return 1
  if (st === 'S3_MARKET') return 2
  if (st === 'S4_LEADERSHIP') return 3
  if (st === 'S5_READ_OPINION') return 4
  if (st === 'COMPLETED') return 5
  return 0
}

// 统一六部门标准定义
const STANDARD_DEPTS = [
  { dept_code: 'dept_finance', dept_name: '财务部' },
  { dept_code: 'dept_material', dept_name: '物保部' },
  { dept_code: 'dept_tech', dept_name: '技术部' },
  { dept_code: 'dept_tech_center', dept_name: '技术中心' },
  { dept_code: 'dept_production_planning', dept_name: '生计部' },
  { dept_code: 'dept_qa', dept_name: '质保部' }
]

const displayDepartments = computed(() => {
  const currentTasks = reviewProgressData.value?.department_tasks || []
  const isReconfirm = reviewProgressData.value?.current_stage === 'S2_DEPT_RECONFIRM'
  const targetStage = isReconfirm ? 'RECONFIRM' : 'INITIAL'

  return STANDARD_DEPTS.map((d) => {
    const found = currentTasks.find(
      (t: any) => t.dept_code === d.dept_code && t.stage === targetStage
    ) || currentTasks.find((t: any) => t.dept_code === d.dept_code)
    return {
      dept_code: d.dept_code,
      dept_name: d.dept_name,
      status: found?.status || 'PENDING',
      comment: found?.comment || '',
      sales_reply: found?.sales_reply || '',
      operator_name: found?.operator_name || '',
      updated_at: found?.updated_at || ''
    }
  })
})

// 查询订单列表
const fetchOrderList = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/erp/orders', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        order_type: searchForm.value.order_type || undefined,
        status: searchForm.value.status || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    orderList.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e: any) {
    ElMessage.error(e?.message || '加载订单列表失败')
  } finally {
    loading.value = false
  }
}

// 加载客户快捷选项
const loadCustomerOptions = async () => {
  try {
    const res: any = await api.get('/partners/customers/options')
    customerOptions.value = res || []
  } catch (e) {
    console.warn('加载客户选项失败', e)
  }
}

// 客户下拉选择与清空联动
const onCustomerSelect = (custId: number | null) => {
  if (custId) {
    const c = customerOptions.value.find((it) => it.id === custId)
    if (c) {
      orderForm.value.customer_id = c.id
      orderForm.value.customer_name = c.name
    }
  } else {
    orderForm.value.customer_id = null
    orderForm.value.customer_name = ''
  }
}

const onCustomerClear = () => {
  orderForm.value.customer_id = null
  orderForm.value.customer_name = ''
}

// 快速新建客户表单交互
const openQuickCustomerDialog = () => {
  quickCustomerForm.value = {
    customer_name: '',
    short_name: '',
    customer_code: '',
    industry: '',
    contact_person: '',
    contact_phone: '',
    notes: ''
  }
  quickCustomerDialogVisible.value = true
}

const submitQuickCreateCustomer = async () => {
  if (!quickCustomerFormRef.value) return
  await quickCustomerFormRef.value.validate()

  quickCustomerSubmitting.value = true
  try {
    const res: any = await api.post('/partners/customers', quickCustomerForm.value)
    ElMessage.success(`客户 [${res.customer_name}] 创建成功并已自动关联到当前订单！`)
    await loadCustomerOptions()
    orderForm.value.customer_id = res.id
    orderForm.value.customer_name = res.customer_name
    quickCustomerDialogVisible.value = false
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '快速创建客户失败')
  } finally {
    quickCustomerSubmitting.value = false
  }
}

// 加载选项数据
const loadBaseOptions = async () => {
  try {
    await loadCustomerOptions()

    const matRes: any = await api.get('/materials', { params: { size: 100 } })
    materialOptions.value = matRes?.items || []

    const bomRes: any = await api.get('/boms', {
      params: { bom_type: 'MBOM', is_current_effective: true, size: 100 }
    })
    mbomOptions.value = bomRes?.items || []

    const usersRes: any = await api.get('/users', { params: { size: 200 } })
    usersOptions.value = usersRes?.items || []
  } catch (e) {
    console.warn('加载选项失败', e)
  }
}

// 销售员改变联动
const onSalespersonChange = (uid: number) => {
  const u = usersOptions.value.find((it) => it.id === uid)
  if (u) {
    orderForm.value.salesperson_name = u.name
  } else {
    orderForm.value.salesperson_name = ''
  }
}

// 上传附件
const handleUploadAttachment = async (req: any, category: string) => {
  const formData = new FormData()
  formData.append('file', req.file)
  try {
    const res: any = await api.post(`/erp/orders/upload-attachment?category=${category}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    const item = res
    if (category === 'contract') {
      if (!orderForm.value.contract_attachments) orderForm.value.contract_attachments = []
      orderForm.value.contract_attachments.push(item)
    } else {
      if (!orderForm.value.risk_attachments) orderForm.value.risk_attachments = []
      orderForm.value.risk_attachments.push(item)
    }
    ElMessage.success('附件上传成功')
  } catch (e: any) {
    ElMessage.error(e?.message || '附件上传失败')
  }
}

// 删除已上传附件
const removeAttachment = (category: string, idx: number) => {
  if (category === 'contract') {
    orderForm.value.contract_attachments.splice(idx, 1)
  } else {
    orderForm.value.risk_attachments.splice(idx, 1)
  }
}

// 物料选择联动
const onMaterialChange = (idx: number, mid: number) => {
  const m = materialOptions.value.find((it) => it.id === mid)
  if (m && orderForm.value.lines[idx]) {
    orderForm.value.lines[idx].material_code = m.code
    orderForm.value.lines[idx].material_name = m.name
  }
}

// 跳转作业号全链
const goToJobChain = (jobNo: string) => {
  router.push(`/erp/job-chain/${jobNo}`)
}

// 订单类型切换联动
const onOrderTypeChange = (type: string) => {
  if (type === 'STD') {
    (orderForm.value.lines || []).forEach((l: any) => {
      if (!l.bom_id && mbomOptions.value.length > 0) {
        l.bom_id = mbomOptions.value[0].id
      }
    })
  }
}

// 打开新建
const openCreateDrawer = () => {
  isEdit.value = false
  currentOrderId.value = null
  drawerTitle.value = '新建销售订单'
  orderForm.value = {
    order_no: '',
    customer_id: null,
    customer_name: '',
    order_type: 'T',
    contract_no: '',
    contract_type: 'A',
    salesperson_id: null,
    salesperson_name: '',
    risk_level: 'LOW',
    contract_attachments: [],
    risk_attachments: [],
    has_automation: false,
    sales_notice_notes: '',
    mech_designer_id: null,
    mech_designer_name: '',
    auto_designer_id: null,
    auto_designer_name: '',
    promise_date: '',
    sign_date: '',
    tax_rate: 0.13,
    notes: '',
    lines: [
      {
        line_no: 1,
        material_id: materialOptions.value[0]?.id || null,
        bom_id: null, // 非标定制整机 T 默认前期留空，待技术出图回填
        qty: 1,
        unit: '台',
        unit_price: 0,
        schedules: [{ set_no: '-01', qty: 1, promise_date: '' }]
      }
    ]
  }
  drawerVisible.value = true
}

// 打开编辑
const openEditDrawer = async (row: any) => {
  isEdit.value = true
  currentOrderId.value = row.id
  drawerTitle.value = `编辑销售订单 [${row.order_no}]`
  try {
    const detail: any = await api.get(`/erp/orders/${row.id}`)
    let matchedCustId = detail.customer_id || null
    if (!matchedCustId && detail.customer_name && customerOptions.value.length > 0) {
      const found = customerOptions.value.find((c: any) => c.name === detail.customer_name)
      if (found) {
        matchedCustId = found.id
      }
    }
    if (detail.customer_name && !matchedCustId) {
      matchedCustId = -Math.floor(Math.random() * 100000)
      customerOptions.value.unshift({
        id: matchedCustId,
        code: '历史数据',
        name: detail.customer_name
      })
    }

    orderForm.value = {
      order_no: detail.order_no,
      customer_id: matchedCustId,
      customer_name: detail.customer_name,
      order_type: detail.order_type,
      contract_no: detail.contract_no || '',
      contract_type: detail.contract_type || 'A',
      salesperson_id: detail.salesperson_id || null,
      salesperson_name: detail.salesperson_name || '',
      risk_level: detail.risk_level || 'LOW',
      contract_attachments: detail.contract_attachments || [],
      risk_attachments: detail.risk_attachments || [],
      has_automation: detail.has_automation ?? false,
      sales_notice_notes: detail.sales_notice_notes || '',
      mech_designer_id: detail.mech_designer_id || null,
      mech_designer_name: detail.mech_designer_name || '',
      auto_designer_id: detail.auto_designer_id || null,
      auto_designer_name: detail.auto_designer_name || '',
      promise_date: detail.promise_date || '',
      sign_date: detail.sign_date || '',
      tax_rate: detail.tax_rate || 0.13,
      notes: detail.notes || '',
      lines: (detail.lines || []).map((l: any) => ({
        material_id: l.material_id,
        bom_id: l.bom_id,
        qty: l.qty,
        unit: l.unit,
        unit_price: l.unit_price || 0,
        schedules: l.schedules && l.schedules.length > 0 ? l.schedules : [{ set_no: '-01', qty: l.qty, promise_date: detail.promise_date }]
      }))
    }
    drawerVisible.value = true
  } catch (e: any) {
    ElMessage.error(e?.message || '读取订单详情失败')
  }
}

// 查看详情
const viewDetail = async (row: any) => {
  openEditDrawer(row)
}

// 明细行增删
const handleAddLine = () => {
  orderForm.value.lines.push({
    line_no: orderForm.value.lines.length + 1,
    material_id: materialOptions.value[0]?.id || null,
    bom_id: orderForm.value.order_type === 'STD' ? (mbomOptions.value[0]?.id || null) : null,
    qty: 1,
    unit: '台',
    unit_price: 0,
    schedules: [{ set_no: `-0${orderForm.value.lines.length + 1}`, qty: 1, promise_date: orderForm.value.promise_date || '' }]
  })
}

const handleRemoveLine = (idx: number) => {
  orderForm.value.lines.splice(idx, 1)
}

const handleAddSchedule = (lineIdx: number) => {
  const line = orderForm.value.lines[lineIdx]
  if (!line.schedules) line.schedules = []
  const nextSet = line.schedules.length + 1
  line.schedules.push({
    set_no: `-0${nextSet}`,
    qty: 1,
    promise_date: orderForm.value.promise_date || ''
  })
}

const handleRemoveSchedule = (lineIdx: number, sIdx: number) => {
  orderForm.value.lines[lineIdx].schedules.splice(sIdx, 1)
}

const openSuperBomConfig = (idx: number) => {
  ElMessage.info(`可在超级 BOM 选配器中派生 100% 制造 MBOM 并绑定至行 #${idx + 1}`)
}

// 保存订单
const handleSaveOrder = async () => {
  if (!orderFormRef.value) return
  await orderFormRef.value.validate()

  // 双轨制前端拦截：定型产品 (STD) 必须选择有效 MBOM
  if (orderForm.value.order_type === 'STD') {
    const lines = orderForm.value.lines || []
    for (let i = 0; i < lines.length; i++) {
      if (!lines[i].bom_id) {
        ElMessage.warning(`定型产品（STD）属于成熟量产机型，必须绑定制造 MBOM！请为行 #${i + 1} 选择 MBOM`)
        return
      }
    }
  }

  saving.value = true
  try {
    const payload = { ...orderForm.value }
    if (payload.customer_id && payload.customer_id < 0) {
      payload.customer_id = null
    }
    if (isEdit.value && currentOrderId.value) {
      await api.put(`/erp/orders/${currentOrderId.value}`, payload)
      ElMessage.success('销售订单已更新')
    } else {
      await api.post('/erp/orders', payload)
      ElMessage.success('销售订单草稿创建成功')
    }
    drawerVisible.value = false
    fetchOrderList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '保存订单失败')
  } finally {
    saving.value = false
  }
}

// 发起送审
const handleSubmitReview = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确认将订单 [${row.order_no}] 提交合同评审会签？将按规则分流派发待办任务！`,
      '提示',
      { type: 'warning' }
    )
    await api.post(`/erp/orders/${row.id}/submit-review`)
    ElMessage.success('合同评审流转已成功发起！')
    fetchOrderList()
    openReviewDialog(row)
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.msg || e?.message || '发起评审失败')
    }
  }
}

// 打开全景会签与审批看板
const openReviewDialog = async (row: any) => {
  currentReviewOrder.value = row
  reviewDialogVisible.value = true
  await refreshReviewProgress()
}

// 刷新全景审批流进度
const refreshReviewProgress = async () => {
  if (!currentReviewOrder.value) return
  reviewLoading.value = true
  try {
    const res: any = await api.get(`/erp/orders/${currentReviewOrder.value.id}/review-progress`)
    reviewProgressData.value = res
    marketReviewForm.value = {
      adoption_opinion: res?.market_adoption_opinion || '',
      risk_identification: res?.market_risk_identification || ''
    }
    leadershipReviewForm.value = {
      vp_comment: res?.leadership_vp_comment || '',
      gm_comment: res?.leadership_gm_comment || '',
      receiver_user_ids: (res?.leadership_receivers || []).map((r: any) => r.user_id)
    }
  } catch (e: any) {
    ElMessage.error(e?.message || '读取审批进度失败')
  } finally {
    reviewLoading.value = false
  }
}

// 销售经理快速审核 (STD/P)
const submitFastReview = async (action: string) => {
  try {
    await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/fast`, {
      action,
      comment: fastReviewComment.value
    })
    ElMessage.success('快速审核处理完成')
    fastReviewComment.value = ''
    refreshReviewProgress()
    fetchOrderList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '审核提交失败')
  }
}

// 打开部门独立审核对话框 (行级隔离)
const openDeptReviewModal = (dept: any) => {
  selectedDeptTask.value = dept
  deptReviewAction.value = 'PASS'
  deptReviewComment.value = dept.comment || ''
  deptReviewModalVisible.value = true
}

// 提交部门独立审核
const submitDeptReview = async () => {
  deptSubmitting.value = true
  const isReconfirm = reviewProgressData.value?.current_stage === 'S2_DEPT_RECONFIRM'
  try {
    await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/dept`, {
      dept_code: selectedDeptTask.value.dept_code,
      action: deptReviewAction.value,
      comment: deptReviewComment.value,
      is_reconfirm: isReconfirm
    })
    ElMessage.success(`${selectedDeptTask.value.dept_name} 审核已提交 (行级隔离保护完成)`)
    deptReviewModalVisible.value = false
    refreshReviewProgress()
    fetchOrderList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '部门审核失败')
  } finally {
    deptSubmitting.value = false
  }
}

// 打开采纳答复弹窗
const openAdoptModal = (dept: any) => {
  selectedAdoptDept.value = dept
  adoptReplyComment.value = ''
  adoptModalVisible.value = true
}

// 提交采纳答复
const submitAdoptReply = async () => {
  if (!adoptReplyComment.value.trim()) {
    ElMessage.warning('请填写采纳沟通答复说明')
    return
  }
  adoptSubmitting.value = true
  try {
    await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/adopt`, {
      dept_code: selectedAdoptDept.value.dept_code,
      reply_comment: adoptReplyComment.value
    })
    ElMessage.success('已提交沟通答复，已重新提请该部门复核')
    adoptModalVisible.value = false
    refreshReviewProgress()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '提交答复失败')
  } finally {
    adoptSubmitting.value = false
  }
}

// 提交市场部审核
const submitMarketReview = async (action: string) => {
  try {
    await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/market`, {
      action,
      comment: action === 'PASS' ? '市场部审核通过' : '市场部驳回修改',
      adoption_opinion: marketReviewForm.value.adoption_opinion,
      risk_identification: marketReviewForm.value.risk_identification
    })
    ElMessage.success('市场部审核处理完成')
    refreshReviewProgress()
    fetchOrderList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '市场部审核失败')
  }
}

// 提交领导终审 (自动签发 T26xxx 作业号并派送钉钉待办)
const submitLeadershipReview = async (action: string) => {
  try {
    const res: any = await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/leadership`, {
      action,
      vp_comment: leadershipReviewForm.value.vp_comment,
      gm_comment: leadershipReviewForm.value.gm_comment,
      receiver_user_ids: leadershipReviewForm.value.receiver_user_ids
    })
    ElMessage.success(res?.msg || '领导终审完成！')
    refreshReviewProgress()
    fetchOrderList()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '领导终审失败')
  }
}

// 查阅签收领导意见 (完成钉钉待办闭环)
const handleConfirmOpinionRead = async () => {
  try {
    const res: any = await api.post(`/erp/orders/${currentReviewOrder.value.id}/review/read-opinion`)
    ElMessage.success(res?.msg || '已成功确认查阅领导意见！')
    refreshReviewProgress()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '签收失败')
  }
}

// 直接确认并原子签发作业号
const handleConfirmAndSignJob = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `重要门禁提醒：\n确认订单 [${row.order_no}] 将正式原子签发全局唯一非标作业号（如 ${row.order_type === 'P' ? 'P26xxx' : 'T26xxx'}），并将单据纳入全厂作业台账。是否立即签发？`,
      '确认签发非标作业号',
      { type: 'warning' }
    )
    const res: any = await api.post(`/erp/orders/${row.id}/confirm`)
    ElMessage.success(res?.msg || '作业号签发成功！')
    fetchOrderList()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.msg || e?.message || '签发失败')
    }
  }
}

// ATP 交付可用量试算
const handleOpenAtpDialog = async (row: any) => {
  atpDialogVisible.value = true
  atpLoading.value = true
  try {
    const res: any = await api.get(`/erp/orders/${row.id}/atp`)
    atpResult.value = res
  } catch (e: any) {
    ElMessage.error(e?.message || 'ATP 试算失败')
  } finally {
    atpLoading.value = false
  }
}

// 删除订单
const handleDeleteOrder = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认作废并删除销售订单 [${row.order_no}]？`, '警告', { type: 'error' })
    await api.delete(`/erp/orders/${row.id}`)
    ElMessage.success('订单已作废删除')
    fetchOrderList()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.msg || e?.message || '删除失败')
    }
  }
}

// 出具销售通知单
const openSalesNoticeDialog = (row: any) => {
  currentSalesNoticeOrder.value = row
  const defaultMech = usersOptions.value.find((it) => it.name === '陈建')
  const defaultAuto = usersOptions.value.find((it) => it.name === '邱富彬')

  salesNoticeForm.value = {
    order_id: row.id,
    order_no: row.order_no,
    job_no: row.job_no || '',
    customer_name: row.customer_name,
    total_amount: row.total_amount || 0,
    promise_date: row.promise_date || '',
    has_automation: row.has_automation ?? false,
    mech_designer_id: row.mech_designer_id || (defaultMech ? defaultMech.id : null),
    mech_designer_name: row.mech_designer_name || (defaultMech ? defaultMech.name : ''),
    auto_designer_id: row.auto_designer_id || (defaultAuto ? defaultAuto.id : null),
    auto_designer_name: row.auto_designer_name || (defaultAuto ? defaultAuto.name : ''),
    sales_notice_notes: row.sales_notice_notes || ''
  }
  salesNoticeDialogVisible.value = true
}

// 提交出具销售通知单 (转技术派工)
const submitSalesNotice = async () => {
  if (!salesNoticeForm.value.mech_designer_id) {
    ElMessage.warning('请选择技术部机械设计主责设计师')
    return
  }
  if (salesNoticeForm.value.has_automation && !salesNoticeForm.value.auto_designer_id) {
    ElMessage.warning('当前勾选了自动化设计，请选择技术中心自动化设计主责设计师')
    return
  }

  const mechUser = usersOptions.value.find((u) => u.id === salesNoticeForm.value.mech_designer_id)
  const autoUser = usersOptions.value.find((u) => u.id === salesNoticeForm.value.auto_designer_id)

  salesNoticeSubmitting.value = true
  try {
    const payload = {
      has_automation: salesNoticeForm.value.has_automation,
      mech_designer_id: salesNoticeForm.value.mech_designer_id,
      mech_designer_name: mechUser?.name || '',
      auto_designer_id: salesNoticeForm.value.has_automation ? salesNoticeForm.value.auto_designer_id : null,
      auto_designer_name: salesNoticeForm.value.has_automation ? (autoUser?.name || '') : null,
      sales_notice_notes: salesNoticeForm.value.sales_notice_notes
    }

    const res: any = await api.post(`/erp/orders/${salesNoticeForm.value.order_id}/sales-notice`, payload)
    ElMessage.success(res?.msg || '销售通知单出具成功！已派发技术部与技术中心待办任务。')
    salesNoticeDialogVisible.value = false
    fetchOrderList()
    // 自动打开详情预览
    openSalesNoticeViewDialog({ id: salesNoticeForm.value.order_id })
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '出具销售通知单失败')
  } finally {
    salesNoticeSubmitting.value = false
  }
}

// 打开查看销售通知单详情
const openSalesNoticeViewDialog = async (row: any) => {
  salesNoticeViewDialogVisible.value = true
  salesNoticeDetailLoading.value = true
  try {
    const res: any = await api.get(`/erp/orders/${row.id}/sales-notice`)
    salesNoticeDetail.value = res
  } catch (e: any) {
    ElMessage.error(e?.message || '获取销售通知单详情失败')
  } finally {
    salesNoticeDetailLoading.value = false
  }
}

// 从销售通知单详情跳转至出具技术通知单
const goToTechNoticeFromOrder = (jobNo?: string, deptType?: string) => {
  if (!jobNo) {
    ElMessage.warning('当前销售通知单尚未签发非标作业号')
    return
  }
  salesNoticeViewDialogVisible.value = false
  router.push({
    path: '/plm/tech-notice',
    query: {
      job_no: jobNo,
      dept_type: deptType || 'MECH',
      action: 'create'
    }
  })
}

onMounted(() => {
  fetchOrderList()
  loadBaseOptions()
})
</script>

<style scoped>
.order-management-page {
  padding: 16px;
}
.header-actions {
  margin-bottom: 16px;
}
.order-no-link {
  font-weight: 600;
  color: #409eff;
  cursor: pointer;
}
.order-no-link:hover {
  text-decoration: underline;
}
.job-no-tag {
  cursor: pointer;
  font-weight: 600;
  letter-spacing: 0.5px;
}
.amount-text {
  font-weight: 600;
  color: #67c23a;
}
.pagination-bar {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
.order-edit-form {
  padding: 0 10px;
}
.attachment-upload-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  min-height: 110px;
}
.attach-box-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.attach-box-title {
  font-weight: 600;
  font-size: 13px;
  color: #334155;
  display: flex;
  align-items: center;
  gap: 4px;
}
.attach-empty {
  font-size: 12px;
  color: #94a3b8;
  padding: 12px 0;
  text-align: center;
}
.attach-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.attach-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #e2e8f0;
  font-size: 12px;
}
.attach-info {
  display: flex;
  align-items: center;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.attach-link {
  color: #409eff;
  text-decoration: none;
}
.attach-link:hover {
  text-decoration: underline;
}
.attach-meta {
  color: #94a3b8;
  margin-left: 6px;
}
.line-item-card {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 14px;
}
.line-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.line-title {
  font-weight: 600;
  color: #334155;
}
.empty-lines-tip {
  text-align: center;
  color: #94a3b8;
  padding: 20px;
  border: 1px dashed #cbd5e1;
  border-radius: 6px;
  margin-bottom: 15px;
}
.schedule-section {
  margin-top: 12px;
  background: #ffffff;
  padding: 10px;
  border-radius: 4px;
}
.schedule-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 13px;
  color: #64748b;
}
.drawer-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}
.review-header-banner {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 20px;
  background: #f1f5f9;
  padding: 12px 16px;
  border-radius: 6px;
}
.banner-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}
.banner-label {
  color: #64748b;
}
.banner-value {
  font-weight: 600;
  color: #1e293b;
}
.stage-section {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 16px;
}
.section-title {
  font-weight: 600;
  font-size: 14px;
  color: #1e293b;
  margin-bottom: 12px;
  border-left: 3px solid #409eff;
  padding-left: 8px;
}
.dept-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.dept-card {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px;
  background: #f8fafc;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 130px;
}
.dept-card.status-agreed {
  border-color: #67c23a;
  background: #f0fdf4;
}
.dept-card.status-rejected {
  border-color: #f56c6c;
  background: #fef2f2;
}
.dept-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}
.dept-name {
  font-weight: 600;
  font-size: 13px;
  color: #334155;
}
.dept-card-body {
  flex: 1;
  font-size: 12px;
  color: #475569;
  margin-bottom: 8px;
}
.opinion-block {
  margin-bottom: 6px;
}
.opinion-title {
  font-weight: 600;
  color: #334155;
  font-size: 11px;
  margin-bottom: 3px;
}
.sales-reply-box {
  background: #eff6ff;
  border-left: 3px solid #3b82f6;
  border-radius: 4px;
  padding: 6px 8px;
  margin-top: 6px;
  margin-bottom: 6px;
}
.sales-reply-title {
  font-weight: 600;
  color: #1d4ed8;
  font-size: 11px;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 3px;
}
.sales-reply-content {
  color: #1e3a8a;
  line-height: 1.4;
  font-size: 12px;
  white-space: pre-wrap;
  word-break: break-all;
}
.dept-comment-text {
  line-height: 1.4;
  white-space: pre-wrap;
  word-break: break-all;
}
.dept-operator-meta {
  color: #94a3b8;
  font-size: 11px;
  margin-top: 4px;
}
.dept-card-footer {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
}
.fast-mgr-section {
  background: #fffbeb;
  border-color: #fde68a;
}
.stage-form {
  margin-top: 10px;
}
.amount-display-input :deep(.el-input__inner) {
  font-family: 'Roboto Mono', 'SFMono-Regular', Consolas, Menlo, monospace;
  font-weight: 600;
  color: #059669;
  font-size: 14px;
}
</style>
