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
                <span class="kpi-title">已签合同总额</span>
                <span class="kpi-val highlight-money">¥ {{ kpiData.totalAmount.toLocaleString() }}</span>
                <span class="kpi-sub">已生效非标装备合同</span>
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
                <span class="kpi-title">售前技术方案</span>
                <span class="kpi-val highlight-blue">{{ proposalsList.length }} <small style="font-size: 13px;">项</small></span>
                <span class="kpi-sub">在制及评审通过方案</span>
              </div>
              <div class="kpi-icon job-icon">
                <el-icon><Files /></el-icon>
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
                <span class="kpi-title">商务报价谈判中</span>
                <span class="kpi-val highlight-green">{{ quotationsList.length }} <small style="font-size: 13px;">笔</small></span>
                <span class="kpi-sub">客户满意转化率 85%</span>
              </div>
              <div class="kpi-icon rate-icon">
                <el-icon><Coin /></el-icon>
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
                <span class="kpi-title">法定技术协议</span>
                <span class="kpi-val highlight-purple">{{ agreementsList.length }} <small style="font-size: 13px;">份</small></span>
                <span class="kpi-sub">技术交底与工况锁定</span>
              </div>
              <div class="kpi-icon cust-icon">
                <el-icon><DocumentChecked /></el-icon>
              </div>
            </div>
          </el-card>
        </el-col>
      </el-row>
    </div>

    <!-- 2. 销售综合管理主卡片 (全链路 Tabs 导航) -->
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
            <span class="header-title">销售管理一体化集成工作台 (Sales Hub)</span>
            <el-tag
              type="info"
              size="small"
              effect="plain"
              style="margin-left: 8px;"
            >
              方案制作 · 联合评审 · 成本报价 · 转化技术协议 · 订单立项 · 全链甘特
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
        <!-- Tab 1: 售前方案制作 -->
        <el-tab-pane name="proposals">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Files /></el-icon>
              <span>1. 方案制作 ({{ proposalsList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-form
                :inline="true"
                :model="proposalSearch"
                size="small"
              >
                <el-form-item label="方案/客户/装备">
                  <el-input
                    v-model="proposalSearch.keyword"
                    placeholder="搜索方案号、客户或装备类别"
                    clearable
                    @keyup.enter="fetchProposals"
                  />
                </el-form-item>
                <el-form-item label="状态">
                  <el-select
                    v-model="proposalSearch.status"
                    placeholder="全部状态"
                    clearable
                    style="width: 130px;"
                  >
                    <el-option
                      label="草稿编制"
                      value="DRAFT"
                    />
                    <el-option
                      label="评审中"
                      value="REVIEWING"
                    />
                    <el-option
                      label="评审通过"
                      value="APPROVED"
                    />
                    <el-option
                      label="已驳回"
                      value="REJECTED"
                    />
                    <el-option
                      label="已报价"
                      value="QUOTED"
                    />
                    <el-option
                      label="已转技术协议"
                      value="CONVERTED"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="fetchProposals"
                  >
                    <el-icon><Search /></el-icon> 查询
                  </el-button>
                  <el-button @click="resetProposalSearch">
                    重置
                  </el-button>
                </el-form-item>
              </el-form>

              <div>
                <el-button
                  type="success"
                  size="small"
                  @click="openProposalDialog()"
                >
                  <el-icon><Plus /></el-icon> 新建售前技术方案
                </el-button>
              </div>
            </div>

            <el-table
              v-loading="proposalsLoading"
              :data="proposalsList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="proposal_no"
                label="方案编号"
                width="150"
              >
                <template #default="{ row }">
                  <span
                    style="font-weight: 700; color: #409eff; cursor: pointer;"
                    @click="viewProposalDetail(row.id)"
                  >{{ row.proposal_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="title"
                label="方案主题/项目名称"
                min-width="220"
                show-overflow-tooltip
              />
              <el-table-column
                prop="customer_name"
                label="订货客户"
                min-width="160"
                show-overflow-tooltip
              />
              <el-table-column
                prop="target_device_type"
                label="目标装备类别"
                min-width="140"
                show-overflow-tooltip
              />
              <el-table-column
                prop="pressure_rating"
                label="工作压力"
                width="100"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    effect="plain"
                    type="danger"
                  >
                    {{ row.pressure_rating || '常规' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="version"
                label="版本"
                width="80"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    type="info"
                  >
                    {{ row.version }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="status"
                label="状态"
                width="110"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="getProposalStatusTag(row.status)"
                  >
                    {{ getProposalStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="author_name"
                label="编制人"
                width="100"
                align="center"
              />
              <el-table-column
                prop="created_at"
                label="创建日期"
                width="140"
                align="center"
              />
              <el-table-column
                label="操作"
                width="280"
                align="center"
                fixed="right"
              >
                <template #default="{ row }">
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="viewProposalDetail(row.id)"
                  >
                    详情
                  </el-button>
                  <el-button
                    v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                    link
                    type="primary"
                    size="small"
                    @click="openProposalDialog(row)"
                  >
                    编辑
                  </el-button>
                  <el-button
                    v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                    link
                    type="warning"
                    size="small"
                    @click="submitProposalForReview(row)"
                  >
                    提交评审
                  </el-button>
                  <el-button
                    v-if="row.status === 'APPROVED'"
                    link
                    type="success"
                    size="small"
                    style="font-weight: 700;"
                    @click="fastCreateQuotationFromProposal(row)"
                  >
                    <el-icon><Coin /></el-icon> 编制报价
                  </el-button>
                  <el-button
                    link
                    type="info"
                    size="small"
                    @click="cloneProposalVersion(row)"
                  >
                    升版
                  </el-button>
                  <el-popconfirm
                    v-if="row.status === 'DRAFT'"
                    title="确认删除该草稿方案？"
                    @confirm="deleteProposal(row.id)"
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
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 2: 方案联合评审 -->
        <el-tab-pane name="reviews">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Stamp /></el-icon>
              <span>2. 方案评审</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <div style="font-size: 13px; color: #606266;">
                <el-icon color="#E6A23C">
                  <WarningFilled />
                </el-icon>
                技术部、工艺部、生产部与物保部联合对方案的技术可行性、设备选型工况及交付周期进行可行性把关。
              </div>
              <el-button
                type="primary"
                size="small"
                @click="fetchProposals"
              >
                <el-icon><Refresh /></el-icon> 刷新待评审列表
              </el-button>
            </div>

            <el-table
              v-loading="proposalsLoading"
              :data="proposalsList.filter(p => p.status === 'REVIEWING' || p.status === 'APPROVED' || p.status === 'REJECTED')"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="proposal_no"
                label="方案编号"
                width="150"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #409eff;">{{ row.proposal_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="title"
                label="方案主题"
                min-width="200"
                show-overflow-tooltip
              />
              <el-table-column
                prop="customer_name"
                label="客户单位"
                min-width="160"
                show-overflow-tooltip
              />
              <el-table-column
                prop="pressure_rating"
                label="额定工况压力"
                width="110"
                align="center"
              />
              <el-table-column
                prop="status"
                label="当前评审状态"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="getProposalStatusTag(row.status)"
                  >
                    {{ getProposalStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="reviews_count"
                label="评审记录"
                width="90"
                align="center"
              >
                <template #default="{ row }">
                  <el-badge
                    :value="row.reviews_count"
                    class="item"
                    type="primary"
                  >
                    <span>已审</span>
                  </el-badge>
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="200"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    v-if="row.status === 'REVIEWING'"
                    type="warning"
                    size="small"
                    @click="openReviewDialog(row)"
                  >
                    <el-icon><EditPen /></el-icon> 提交评审意见
                  </el-button>
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="viewProposalDetail(row.id)"
                  >
                    查看评审意见
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 3: 方案成本测算与报价 -->
        <el-tab-pane name="quotations">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Coin /></el-icon>
              <span>3. 方案报价 ({{ quotationsList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-form
                :inline="true"
                :model="quoteSearch"
                size="small"
              >
                <el-form-item label="报价单号/客户/方案">
                  <el-input
                    v-model="quoteSearch.keyword"
                    placeholder="搜索单号、客户或方案号"
                    clearable
                    @keyup.enter="fetchQuotations"
                  />
                </el-form-item>
                <el-form-item label="状态">
                  <el-select
                    v-model="quoteSearch.status"
                    placeholder="全部状态"
                    clearable
                    style="width: 140px;"
                  >
                    <el-option
                      label="草稿编制中"
                      value="DRAFT"
                    />
                    <el-option
                      label="已发客户谈判"
                      value="SENT"
                    />
                    <el-option
                      label="客户满意接受"
                      value="CUSTOMER_ACCEPTED"
                    />
                    <el-option
                      label="客户要求调价"
                      value="CUSTOMER_REJECTED"
                    />
                    <el-option
                      label="已转技术协议"
                      value="CONVERTED"
                    />
                  </el-select>
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="fetchQuotations"
                  >
                    <el-icon><Search /></el-icon> 查询
                  </el-button>
                </el-form-item>
              </el-form>

              <div>
                <el-button
                  type="success"
                  size="small"
                  @click="openQuotationDialog()"
                >
                  <el-icon><Plus /></el-icon> 编制销售报价单
                </el-button>
              </div>
            </div>

            <el-table
              v-loading="quotationsLoading"
              :data="quotationsList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="quotation_no"
                label="报价单号"
                width="140"
              >
                <template #default="{ row }">
                  <span
                    style="font-weight: 700; color: #409eff; cursor: pointer;"
                    @click="viewQuotationDetail(row.id)"
                  >{{ row.quotation_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="title"
                label="报价主题"
                min-width="200"
                show-overflow-tooltip
              />
              <el-table-column
                prop="customer_name"
                label="客户名称"
                min-width="160"
                show-overflow-tooltip
              />
              <el-table-column
                prop="proposal_no"
                label="来源方案号"
                width="130"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.proposal_no"
                    size="small"
                    type="info"
                  >
                    {{ row.proposal_no }}
                  </el-tag>
                  <span
                    v-else
                    class="empty-text"
                  >直接报价</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="total_cost"
                label="核算总成本"
                width="120"
                align="right"
              >
                <template #default="{ row }">
                  <span style="color: #606266;">¥ {{ Number(row.total_cost || 0).toLocaleString() }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="profit_rate"
                label="毛利率"
                width="90"
                align="center"
              >
                <template #default="{ row }">
                  <span>{{ (Number(row.profit_rate || 0) * 100).toFixed(1) }}%</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="total_quote_price"
                label="最终含税总报价"
                width="140"
                align="right"
              >
                <template #default="{ row }">
                  <span style="font-weight: 700; color: #f56c6c; font-size: 13px;">¥ {{ Number(row.total_quote_price || 0).toLocaleString() }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="status"
                label="报价状态"
                width="130"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="getQuotationStatusTag(row.status)"
                  >
                    {{ getQuotationStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="salesperson_name"
                label="销售负责人"
                width="100"
                align="center"
              />
              <el-table-column
                label="操作"
                width="280"
                align="center"
                fixed="right"
              >
                <template #default="{ row }">
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="viewQuotationDetail(row.id)"
                  >
                    详情
                  </el-button>

                  <el-button
                    v-if="row.status === 'DRAFT' || row.status === 'CUSTOMER_REJECTED'"
                    link
                    type="primary"
                    size="small"
                    @click="openQuotationDialog(row)"
                  >
                    测算调价
                  </el-button>

                  <el-button
                    v-if="row.status === 'DRAFT' || row.status === 'CUSTOMER_REJECTED'"
                    link
                    type="warning"
                    size="small"
                    @click="sendQuotationToCustomer(row)"
                  >
                    发送客户
                  </el-button>

                  <el-button
                    v-if="row.status === 'SENT'"
                    link
                    type="success"
                    size="small"
                    @click="openFeedbackDialog(row)"
                  >
                    录入客户反馈
                  </el-button>

                  <!-- 核心！用户满意后转化为技术协议按钮 -->
                  <el-button
                    v-if="row.status === 'CUSTOMER_ACCEPTED'"
                    type="success"
                    size="small"
                    style="font-weight: 700;"
                    @click="convertToAgreement(row)"
                  >
                    <el-icon><StarFilled /></el-icon> 转化为技术协议
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 4: 技术协议 -->
        <el-tab-pane name="agreements">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><DocumentChecked /></el-icon>
              <span>4. 技术协议 ({{ agreementsList.length }})</span>
            </span>
          </template>

          <div class="tab-content-box">
            <div class="table-actions-bar">
              <el-form
                :inline="true"
                :model="agreementSearch"
                size="small"
              >
                <el-form-item label="协议单号/客户/方案">
                  <el-input
                    v-model="agreementSearch.keyword"
                    placeholder="搜索协议单号、客户或方案号"
                    clearable
                    @keyup.enter="fetchAgreements"
                  />
                </el-form-item>
                <el-form-item>
                  <el-button
                    type="primary"
                    @click="fetchAgreements"
                  >
                    <el-icon><Search /></el-icon> 查询
                  </el-button>
                </el-form-item>
              </el-form>

              <div style="font-size: 13px; color: #67c23a; font-weight: 600;">
                <el-icon><CircleCheckFilled /></el-icon> 用户满意后转化为法定技术协议，锁定额定工况指标与验收试验规范！
              </div>
            </div>

            <el-table
              v-loading="agreementsLoading"
              :data="agreementsList"
              stripe
              border
              size="small"
              style="width: 100%;"
            >
              <el-table-column
                prop="agreement_no"
                label="技术协议编号"
                width="150"
              >
                <template #default="{ row }">
                  <span
                    style="font-weight: 700; color: #67c23a; cursor: pointer;"
                    @click="viewAgreementDetail(row.id)"
                  >{{ row.agreement_no }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="title"
                label="技术协议名称"
                min-width="220"
                show-overflow-tooltip
              />
              <el-table-column
                prop="customer_name"
                label="签约客户"
                min-width="160"
                show-overflow-tooltip
              />
              <el-table-column
                prop="quotation_no"
                label="关联报价单"
                width="130"
                align="center"
              />
              <el-table-column
                prop="proposal_no"
                label="关联方案"
                width="130"
                align="center"
              />
              <el-table-column
                prop="status"
                label="协议状态"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    :type="getAgreementStatusTag(row.status)"
                  >
                    {{ getAgreementStatusName(row.status) }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="sales_order_no"
                label="关联销售订单"
                width="140"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.sales_order_no"
                    size="small"
                    type="primary"
                    style="cursor: pointer;"
                    @click="goToSalesOrder(row.sales_order_no)"
                  >
                    {{ row.sales_order_no }}
                  </el-tag>
                  <span
                    v-else
                    class="empty-text"
                  >待转化订单</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="effective_date"
                label="生效日期"
                width="110"
                align="center"
              />
              <el-table-column
                label="操作"
                width="240"
                align="center"
                fixed="right"
              >
                <template #default="{ row }">
                  <el-button
                    link
                    type="primary"
                    size="small"
                    @click="viewAgreementDetail(row.id)"
                  >
                    查看协议
                  </el-button>

                  <el-button
                    v-if="row.status === 'DRAFT' || row.status === 'UNDER_SIGNING'"
                    type="warning"
                    size="small"
                    @click="openSignDialog(row)"
                  >
                    双方签署盖章
                  </el-button>

                  <!-- 签署生效后直接生成非标销售订单 -->
                  <el-button
                    v-if="row.status === 'SIGNED_EFFECTIVE' && !row.sales_order_id"
                    type="primary"
                    size="small"
                    style="font-weight: 700;"
                    @click="openConvertToOrderDialog(row)"
                  >
                    <el-icon><Promotion /></el-icon> 生成销售订单
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 5: 非标销售订单 -->
        <el-tab-pane name="orders">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Document /></el-icon>
              <span>5. 销售订单 ({{ ordersList.length }})</span>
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
                prop="technical_agreement_no"
                label="关联合同技术协议"
                width="150"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.technical_agreement_no"
                    size="small"
                    type="success"
                  >
                    {{ row.technical_agreement_no }}
                  </el-tag>
                  <span
                    v-else
                    class="empty-text"
                  >无协议</span>
                </template>
              </el-table-column>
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

        <!-- Tab 6: 项目立项台账 -->
        <el-tab-pane name="projects">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Folder /></el-icon>
              <span>6. 项目立项台账 ({{ projectsList.length }})</span>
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

        <!-- Tab 7: 作业号全生命周期甘特看板 -->
        <el-tab-pane name="gantt">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><Calendar /></el-icon>
              <span>7. 作业号甘特图</span>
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

        <!-- Tab 8: 客户主档 -->
        <el-tab-pane name="partners">
          <template #label>
            <span class="tab-label-custom">
              <el-icon><OfficeBuilding /></el-icon>
              <span>8. 客户主档 ({{ partnersList.length }})</span>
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

    <!-- ========================= 对话框 1: 新建/编辑方案 ========================= -->
    <el-dialog
      v-model="proposalDialogVisible"
      :title="proposalForm.id ? '编辑售前技术方案' : '新建售前技术方案'"
      width="800px"
      destroy-on-close
    >
      <el-form
        :model="proposalForm"
        label-width="120px"
        size="small"
      >
        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="方案主题"
              required
            >
              <el-input
                v-model="proposalForm.title"
                placeholder="如：某航天院所140MPa气体高压增压与爆破试验机技术方案"
              />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item
              label="订货客户"
              required
            >
              <el-select
                v-model="proposalForm.customer_id"
                placeholder="请选择客户"
                filterable
                style="width: 100%;"
                @change="handleCustomerChange"
              >
                <el-option
                  v-for="c in partnersList"
                  :key="c.id"
                  :label="c.name"
                  :value="c.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="目标装备类别">
              <el-input
                v-model="proposalForm.target_device_type"
                placeholder="如：超高压气体增压试验机 / 耐压脉冲试验台"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="额定工作压力"
              required
            >
              <el-input
                v-model="proposalForm.pressure_rating"
                placeholder="如：70MPa / 140MPa / 280MPa"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="试验工作介质">
              <el-input
                v-model="proposalForm.medium"
                placeholder="如：高纯氮气/氦气/水"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="额定工作流量">
              <el-input
                v-model="proposalForm.flow_rate"
                placeholder="如：5.5 L/min"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="试验温度范围">
              <el-input
                v-model="proposalForm.temperature_range"
                placeholder="如：-40℃ ~ +80℃"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="8">
            <el-form-item label="驱动方式">
              <el-select
                v-model="proposalForm.drive_mode"
                style="width: 100%;"
              >
                <el-option
                  label="气动增压驱动 (Pneumatic)"
                  value="气动增压驱动"
                />
                <el-option
                  label="伺服电动驱动 (Servo Electric)"
                  value="伺服电动驱动"
                />
                <el-option
                  label="液压驱动 (Hydraulic)"
                  value="液压驱动"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item label="控制系统">
              <el-input
                v-model="proposalForm.control_system"
                placeholder="如：PLC+工控机实时采集控制"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="防爆设计">
              <el-switch
                v-model="proposalForm.explosion_proof"
                active-text="是"
                inactive-text="否"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="预估交期(天)">
              <el-input-number
                v-model="proposalForm.lead_time_days"
                :min="10"
                :max="365"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预估预算金额">
              <el-input-number
                v-model="proposalForm.budget_amount"
                :min="0"
                :step="10000"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="技术路线概述">
          <el-input
            v-model="proposalForm.technical_summary"
            type="textarea"
            :rows="3"
            placeholder="简述核心液压/气动增压拓扑原理、选型匹配依据与安全联锁保护逻辑"
          />
        </el-form-item>

        <!-- 拟选核心配置清单 -->
        <el-form-item label="拟选核心配置">
          <div style="width: 100%;">
            <el-table
              :data="proposalForm.configurations"
              size="small"
              border
              style="margin-bottom: 8px;"
            >
              <el-table-column
                label="核心部件名称"
                min-width="160"
              >
                <template #default="{ row }">
                  <el-input
                    v-model="row.item_name"
                    placeholder="部件名称"
                    size="small"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="选型规格型号"
                min-width="160"
              >
                <template #default="{ row }">
                  <el-input
                    v-model="row.spec_model"
                    placeholder="规格参数"
                    size="small"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="数量"
                width="90"
              >
                <template #default="{ row }">
                  <el-input-number
                    v-model="row.qty"
                    :min="1"
                    size="small"
                    style="width: 100%;"
                    :controls="false"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="单位"
                width="70"
              >
                <template #default="{ row }">
                  <el-input
                    v-model="row.unit"
                    size="small"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="预估单价(元)"
                width="120"
              >
                <template #default="{ row }">
                  <el-input-number
                    v-model="row.estimated_cost"
                    :min="0"
                    size="small"
                    style="width: 100%;"
                    :controls="false"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="60"
                align="center"
              >
                <template #default="{ $index }">
                  <el-button
                    link
                    type="danger"
                    size="small"
                    @click="removeConfigItem($index)"
                  >
                    删
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
            <el-button
              type="primary"
              link
              size="small"
              @click="addConfigItem"
            >
              <el-icon><Plus /></el-icon> 增加配置行
            </el-button>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="proposalDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingProposal"
          @click="saveProposal"
        >
          保存方案
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 对话框 2: 方案评审提交 ========================= -->
    <el-dialog
      v-model="reviewDialogVisible"
      title="方案多部门联合评审签署"
      width="650px"
      destroy-on-close
    >
      <div
        v-if="activeReviewProposal"
        style="background: #f8fafc; padding: 12px; border-radius: 6px; margin-bottom: 16px; border: 1px solid #e2e8f0;"
      >
        <div><strong>方案编号:</strong> {{ activeReviewProposal.proposal_no }} ({{ activeReviewProposal.title }})</div>
        <div style="margin-top: 6px;">
          <strong>客户单位:</strong> {{ activeReviewProposal.customer_name }} | <strong>额定压力:</strong> {{ activeReviewProposal.pressure_rating }}
        </div>
      </div>

      <el-form
        :model="reviewForm"
        label-width="120px"
        size="small"
      >
        <el-form-item
          label="评审部门"
          required
        >
          <el-select
            v-model="reviewForm.dept_name"
            style="width: 100%;"
          >
            <el-option
              label="技术部 (机械/流体)"
              value="技术部"
            />
            <el-option
              label="技术中心 (电气/自动化)"
              value="技术中心"
            />
            <el-option
              label="生产部 / 制造中心"
              value="生产部"
            />
            <el-option
              label="物保部 (采购/供应链)"
              value="物保部"
            />
            <el-option
              label="质保部 (检验与安全)"
              value="质保部"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="评审结论"
          required
        >
          <el-radio-group v-model="reviewForm.review_result">
            <el-radio value="APPROVED">
              评审通过 (APPROVED)
            </el-radio>
            <el-radio value="REVISE">
              需修改 (REVISE)
            </el-radio>
            <el-radio value="REJECTED">
              评审驳回 (REJECTED)
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="综合可行性评分">
          <el-slider
            v-model="reviewForm.feasibility_score"
            :step="1"
            show-input
            style="width: 90%;"
          />
        </el-form-item>

        <el-form-item label="制造交期评估">
          <el-select
            v-model="reviewForm.delivery_assessment"
            style="width: 100%;"
          >
            <el-option
              label="周期充裕可行 (FEASIBLE)"
              value="FEASIBLE"
            />
            <el-option
              label="工期紧张需协调 (TIGHT)"
              value="TIGHT"
            />
            <el-option
              label="风险较大 (RISKY)"
              value="RISKY"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="技术与工艺难点">
          <el-input
            v-model="reviewForm.tech_risks"
            type="textarea"
            :rows="2"
            placeholder="说明卡套密封、超高压管路焊接、防爆电气等工艺风险点"
          />
        </el-form-item>

        <el-form-item label="采购与成本难点">
          <el-input
            v-model="reviewForm.cost_risks"
            type="textarea"
            :rows="2"
            placeholder="说明进口泵阀供货周期或长周期特殊件风险"
          />
        </el-form-item>

        <el-form-item label="综合评审意见">
          <el-input
            v-model="reviewForm.comment"
            type="textarea"
            :rows="3"
            placeholder="填写部门审核结论与批注意见"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="reviewDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingReview"
          @click="submitReview"
        >
          签署评审意见
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 对话框 3: 编制/测算报价单 ========================= -->
    <el-dialog
      v-model="quotationDialogVisible"
      :title="quotationForm.id ? '编辑调整销售报价单' : '编制方案销售报价单'"
      width="820px"
      destroy-on-close
    >
      <el-form
        :model="quotationForm"
        label-width="120px"
        size="small"
      >
        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="报价主题"
              required
            >
              <el-input
                v-model="quotationForm.title"
                placeholder="如：某航天所140MPa高压增压系统正式销售报价"
              />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item label="关联技术方案">
              <el-select
                v-model="quotationForm.proposal_id"
                placeholder="选择已通过的方案"
                clearable
                style="width: 100%;"
                @change="handleQuoteProposalChange"
              >
                <el-option
                  v-for="p in proposalsList.filter(p => p.status === 'APPROVED' || p.status === 'QUOTED')"
                  :key="p.id"
                  :label="p.proposal_no + ' (' + p.customer_name + ')'"
                  :value="p.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="订货客户"
              required
            >
              <el-input
                v-model="quotationForm.customer_name"
                placeholder="客户单位全称"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="销售负责人">
              <el-input
                v-model="quotationForm.salesperson_name"
                placeholder="销售经理"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="承诺交期(天)">
              <el-input-number
                v-model="quotationForm.delivery_cycle_days"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 成本构成拆解测算器 -->
        <el-divider content-position="left">
          <span style="color: #409eff; font-weight: 700;">分项成本拆解与测算 (料/工/费/运/设)</span>
        </el-divider>

        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="外购主材成本">
              <el-input-number
                v-model="quotationForm.material_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="机加自制加工费">
              <el-input-number
                v-model="quotationForm.manufacturing_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="工序外协处理费">
              <el-input-number
                v-model="quotationForm.outsource_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="12">
          <el-col :span="8">
            <el-form-item label="装配调试试验费">
              <el-input-number
                v-model="quotationForm.assembly_test_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="专项研发设计费">
              <el-input-number
                v-model="quotationForm.dev_design_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="8">
            <el-form-item label="包装与运输费">
              <el-input-number
                v-model="quotationForm.shipping_cost"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">
          <span style="color: #e6a23c; font-weight: 700;">毛利率测算与含税对外报价</span>
        </el-divider>

        <el-row
          :gutter="12"
          style="background: #fafafa; padding: 10px 0; border-radius: 6px;"
        >
          <el-col :span="6">
            <el-form-item label="测算成本合计">
              <span style="font-weight: 700; color: #303133;">¥ {{ computedTotalCost.toLocaleString() }}</span>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="目标毛利率">
              <el-input-number
                v-model="quotationForm.profit_rate"
                :min="0"
                :max="0.9"
                :step="0.05"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item label="商务让利折扣">
              <el-input-number
                v-model="quotationForm.discount_amount"
                :min="0"
                :controls="false"
                style="width: 100%;"
                @change="calcQuotationPrice"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item
              label="最终含税总报价"
              required
            >
              <el-input-number
                v-model="quotationForm.total_quote_price"
                :min="0"
                :controls="false"
                style="width: 100%; font-weight: 700; color: #f56c6c;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="商务付款条款"
          style="margin-top: 14px;"
        >
          <el-input
            v-model="quotationForm.payment_terms"
            placeholder="预付30%，发货前30%，终验30%，质保金10%满1年结清"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="quotationDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingQuotation"
          @click="saveQuotation"
        >
          保存报价单
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 对话框 4: 客户反馈满意确认 ========================= -->
    <el-dialog
      v-model="feedbackDialogVisible"
      title="客户商务沟通与满意度确认"
      width="560px"
      destroy-on-close
    >
      <div
        v-if="activeFeedbackQuotation"
        style="margin-bottom: 16px;"
      >
        <div><strong>报价单:</strong> {{ activeFeedbackQuotation.quotation_no }} - {{ activeFeedbackQuotation.title }}</div>
        <div style="color: #f56c6c; font-weight: 700; margin-top: 4px;">
          当前含税总报价: ¥ {{ Number(activeFeedbackQuotation.total_quote_price || 0).toLocaleString() }}
        </div>
      </div>

      <el-form
        :model="feedbackForm"
        label-width="110px"
        size="small"
      >
        <el-form-item
          label="客户反馈结论"
          required
        >
          <el-radio-group v-model="feedbackForm.is_accepted">
            <el-radio :value="true">
              <span style="color: #67c23a; font-weight: 700;">客户满意接受 (CUSTOMER_ACCEPTED)</span>
            </el-radio>
            <el-radio :value="false">
              <span style="color: #f56c6c;">客户要求调价/驳回 (CUSTOMER_REJECTED)</span>
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item label="客户洽谈意见">
          <el-input
            v-model="feedbackForm.feedback"
            type="textarea"
            :rows="4"
            placeholder="客户对技术规格与报价总额已确认认可，同意进入技术协议签署阶段。"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="feedbackDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingFeedback"
          @click="submitCustomerFeedback"
        >
          确认提交反馈
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 对话框 5: 技术协议盖章签署生效 ========================= -->
    <el-dialog
      v-model="signDialogVisible"
      title="双方正式签署盖章技术协议"
      width="560px"
      destroy-on-close
    >
      <div
        v-if="activeSignAgreement"
        style="margin-bottom: 14px; background: #f0f9eb; padding: 10px; border-radius: 6px;"
      >
        <div><strong>技术协议编号:</strong> {{ activeSignAgreement.agreement_no }}</div>
        <div><strong>协议名称:</strong> {{ activeSignAgreement.title }}</div>
      </div>

      <el-form
        :model="signForm"
        label-width="110px"
        size="small"
      >
        <el-form-item
          label="我方签署代表"
          required
        >
          <el-input
            v-model="signForm.our_signatory"
            placeholder="如：谭洪明 (总工程师)"
          />
        </el-form-item>
        <el-form-item
          label="客户签署代表"
          required
        >
          <el-input
            v-model="signForm.customer_signatory"
            placeholder="如：张处长 (装备保障部)"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="签署日期">
              <el-date-picker
                v-model="signForm.sign_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="生效日期">
              <el-date-picker
                v-model="signForm.effective_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>

      <template #footer>
        <el-button @click="signDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="savingSign"
          @click="submitSignAgreement"
        >
          签署并生效
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 对话框 6: 技术协议一键生成销售订单 ========================= -->
    <el-dialog
      v-model="toOrderDialogVisible"
      title="由技术协议一键生成非标销售订单"
      width="520px"
      destroy-on-close
    >
      <div
        v-if="activeToOrderAgreement"
        style="margin-bottom: 14px;"
      >
        <div><strong>基于协议:</strong> {{ activeToOrderAgreement.agreement_no }}</div>
        <div><strong>客户单位:</strong> {{ activeToOrderAgreement.customer_name }}</div>
      </div>

      <el-form
        :model="toOrderForm"
        label-width="110px"
        size="small"
      >
        <el-form-item
          label="订单类型"
          required
        >
          <el-radio-group v-model="toOrderForm.order_type">
            <el-radio value="T">
              非标特殊整机 (T号)
            </el-radio>
            <el-radio value="P">
              非标配件 (P号)
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="销售员姓名">
          <el-input
            v-model="toOrderForm.salesperson_name"
            placeholder="销售负责人"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="toOrderDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingToOrder"
          @click="submitConvertToOrder"
        >
          立即生成订单
        </el-button>
      </template>
    </el-dialog>

    <!-- ========================= 抽屉: 方案详情预览 ========================= -->
    <el-drawer
      v-model="proposalDrawerVisible"
      title="售前技术方案全景详情"
      size="60%"
      destroy-on-close
    >
      <div
        v-if="currentProposalDetail"
        style="padding: 10px;"
      >
        <el-descriptions
          :column="2"
          border
          size="small"
          title="方案核心工况指标"
        >
          <el-descriptions-item label="方案编号">
            {{ currentProposalDetail.proposal_no }}
          </el-descriptions-item>
          <el-descriptions-item label="方案版本">
            {{ currentProposalDetail.version }}
          </el-descriptions-item>
          <el-descriptions-item
            label="方案主题"
            :span="2"
          >
            {{ currentProposalDetail.title }}
          </el-descriptions-item>
          <el-descriptions-item label="客户名称">
            {{ currentProposalDetail.customer_name }}
          </el-descriptions-item>
          <el-descriptions-item label="装备类别">
            {{ currentProposalDetail.target_device_type }}
          </el-descriptions-item>
          <el-descriptions-item label="额定压力">
            <el-tag
              type="danger"
              size="small"
            >
              {{ currentProposalDetail.pressure_rating }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="工作介质">
            {{ currentProposalDetail.medium }}
          </el-descriptions-item>
          <el-descriptions-item label="额定流量">
            {{ currentProposalDetail.flow_rate }}
          </el-descriptions-item>
          <el-descriptions-item label="工作温度">
            {{ currentProposalDetail.temperature_range }}
          </el-descriptions-item>
          <el-descriptions-item label="驱动方式">
            {{ currentProposalDetail.drive_mode }}
          </el-descriptions-item>
          <el-descriptions-item label="控制系统">
            {{ currentProposalDetail.control_system }}
          </el-descriptions-item>
          <el-descriptions-item label="防爆设计">
            {{ currentProposalDetail.explosion_proof ? '是 (防爆)' : '否' }}
          </el-descriptions-item>
          <el-descriptions-item label="预估交期">
            {{ currentProposalDetail.lead_time_days }} 天
          </el-descriptions-item>
        </el-descriptions>

        <div style="margin-top: 16px;">
          <h4>技术路线概述</h4>
          <div style="background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 13px; line-height: 1.6;">
            {{ currentProposalDetail.technical_summary || '未填写技术路线概述' }}
          </div>
        </div>

        <div style="margin-top: 16px;">
          <h4>拟选核心配置清单 ({{ currentProposalDetail.configurations?.length || 0 }})</h4>
          <el-table
            :data="currentProposalDetail.configurations || []"
            size="small"
            border
            stripe
          >
            <el-table-column
              prop="item_name"
              label="部件名称"
              min-width="140"
            />
            <el-table-column
              prop="spec_model"
              label="选型规格"
              min-width="140"
            />
            <el-table-column
              prop="qty"
              label="数量"
              width="80"
              align="center"
            />
            <el-table-column
              prop="unit"
              label="单位"
              width="60"
              align="center"
            />
            <el-table-column
              prop="estimated_cost"
              label="预估单价"
              width="110"
              align="right"
            >
              <template #default="{ row }">
                ¥ {{ Number(row.estimated_cost || 0).toLocaleString() }}
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div style="margin-top: 16px;">
          <h4>联合评审记录 ({{ currentProposalDetail.reviews?.length || 0 }})</h4>
          <el-timeline style="margin-top: 10px;">
            <el-timeline-item
              v-for="r in currentProposalDetail.reviews || []"
              :key="r.id"
              :type="r.review_result === 'APPROVED' ? 'success' : (r.review_result === 'REJECTED' ? 'danger' : 'warning')"
              :timestamp="r.reviewed_at"
            >
              <div style="font-weight: 700;">
                {{ r.dept_name }} - {{ r.reviewer_name }} (结论: {{ r.review_result }}) | 评分: {{ r.feasibility_score }}分
              </div>
              <div style="margin-top: 4px; color: #606266;">
                {{ r.comment }}
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </div>
    </el-drawer>

    <!-- ========================= 抽屉: 技术协议全文预览 ========================= -->
    <el-drawer
      v-model="agreementDrawerVisible"
      title="技术协议全文与工况规范"
      size="60%"
      destroy-on-close
    >
      <div
        v-if="currentAgreementDetail"
        style="padding: 10px;"
      >
        <div style="text-align: center; margin-bottom: 20px;">
          <h2 style="margin: 0; color: #1e293b;">
            {{ currentAgreementDetail.title }}
          </h2>
          <div style="color: #64748b; font-size: 13px; margin-top: 6px;">
            协议编号: {{ currentAgreementDetail.agreement_no }} | 版本: {{ currentAgreementDetail.version }}
          </div>
        </div>

        <el-descriptions
          :column="2"
          border
          size="small"
          title="协议核心工况与设计参数规范"
        >
          <el-descriptions-item label="签约客户">
            {{ currentAgreementDetail.customer_name }}
          </el-descriptions-item>
          <el-descriptions-item label="协议状态">
            <el-tag :type="getAgreementStatusTag(currentAgreementDetail.status)">
              {{ getAgreementStatusName(currentAgreementDetail.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="额定工作压力">
            <el-tag type="danger">
              {{ currentAgreementDetail.technical_params?.pressure_rating || '见技术指标' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="工作测试介质">
            {{ currentAgreementDetail.technical_params?.medium || '常规' }}
          </el-descriptions-item>
          <el-descriptions-item label="流量规格">
            {{ currentAgreementDetail.technical_params?.flow_rate || '常规' }}
          </el-descriptions-item>
          <el-descriptions-item label="驱动与控制">
            {{ currentAgreementDetail.technical_params?.drive_mode }} / {{ currentAgreementDetail.technical_params?.control_system }}
          </el-descriptions-item>
          <el-descriptions-item label="质保期限">
            {{ currentAgreementDetail.warranty_period_months }} 个月
          </el-descriptions-item>
          <el-descriptions-item label="生效日期">
            {{ currentAgreementDetail.effective_date || '签署后生效' }}
          </el-descriptions-item>
        </el-descriptions>

        <div style="margin-top: 16px;">
          <h4>一、 验收与试验技术标准</h4>
          <div style="background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 13px; line-height: 1.8; white-space: pre-wrap;">
            {{ currentAgreementDetail.acceptance_criteria }}
          </div>
        </div>

        <div style="margin-top: 16px;">
          <h4>二、 供货范围与交付物清单 ({{ currentAgreementDetail.scope_of_supply?.length || 0 }})</h4>
          <el-table
            :data="currentAgreementDetail.scope_of_supply || []"
            size="small"
            border
            stripe
          >
            <el-table-column
              prop="item_name"
              label="设备/部件名称"
              min-width="160"
            />
            <el-table-column
              prop="spec"
              label="规格技术要求"
              min-width="160"
            />
            <el-table-column
              prop="qty"
              label="数量"
              width="80"
              align="center"
            />
            <el-table-column
              prop="unit"
              label="单位"
              width="70"
              align="center"
            />
          </el-table>
        </div>

        <div style="margin-top: 16px;">
          <h4>三、 随机交付技术文件</h4>
          <div style="background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 13px; line-height: 1.8; white-space: pre-wrap;">
            {{ currentAgreementDetail.doc_deliverables }}
          </div>
        </div>

        <div style="margin-top: 16px;">
          <h4>四、 售后与技术支持承诺</h4>
          <div style="background: #f8fafc; padding: 12px; border-radius: 6px; font-size: 13px; line-height: 1.8;">
            {{ currentAgreementDetail.service_commitment }}
          </div>
        </div>
      </div>
    </el-drawer>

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
              按非标作业号（T整机/P配件）实时汇总
            </span>
          </div>
          <el-button
            type="primary"
            size="small"
            @click="fetchGlobalProjectsGantt"
          >
            <el-icon><Refresh /></el-icon> 刷新进度
          </el-button>
        </div>

        <div
          v-if="globalProjectsGantt.length > 0"
          style="display: flex; flex-direction: column; gap: 24px;"
        >
          <div
            v-for="prj in globalProjectsGantt"
            :key="prj.job_no"
            style="background: #ffffff; border: 1px solid #ebeef5; border-radius: 8px; padding: 14px;"
          >
            <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
              <div>
                <el-tag
                  type="warning"
                  effect="dark"
                  style="font-weight: 700;"
                >
                  {{ prj.job_no }}
                </el-tag>
                <span style="font-weight: 700; margin-left: 8px; font-size: 14px;">{{ prj.name }}</span>
                <span style="color: #909399; margin-left: 10px; font-size: 12px;">客户: {{ prj.customer }}</span>
              </div>
              <el-button
                link
                type="primary"
                size="small"
                @click="goToJobChain(prj.job_no)"
              >
                作业号全景穿透 ➔
              </el-button>
            </div>
            <GanttChart
              v-if="prj.ganttData"
              :tasks="prj.ganttData.tasks"
              :summary="prj.ganttData.summary"
              @task-click="handleGanttTaskClick"
            />
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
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
  Promotion,
  Files,
  Stamp,
  Coin,
  DocumentChecked,
  Plus,
  StarFilled,
  WarningFilled,
  CircleCheckFilled,
  EditPen
} from '@element-plus/icons-vue'
import api from '@/api'
import GanttChart from '@/components/GanttChart.vue'

const router = useRouter()
const activeTab = ref('proposals')
const quickJobNo = ref('')

// KPI 数据
const kpiData = reactive({
  totalAmount: 12800000,
  activeJobsCount: 14,
  onTimeRate: 98.5,
  customersCount: 26
})

// ==================== 1. 方案制作模块状态 ====================
const proposalsLoading = ref(false)
const proposalsList = ref<any[]>([])
const proposalSearch = reactive({ keyword: '', status: '' })
const proposalDialogVisible = ref(false)
const savingProposal = ref(false)
const proposalDrawerVisible = ref(false)
const currentProposalDetail = ref<any>(null)

const proposalForm = reactive<any>({
  id: undefined,
  title: '',
  customer_id: undefined,
  customer_name: '',
  lead_time_days: 45,
  budget_amount: 0,
  target_device_type: '',
  pressure_rating: '',
  medium: '',
  flow_rate: '',
  temperature_range: '',
  drive_mode: '气动增压驱动',
  control_system: '',
  explosion_proof: false,
  technical_summary: '',
  configurations: [] as any[],
  notes: ''
})

const getProposalStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    REVIEWING: 'warning',
    APPROVED: 'success',
    REJECTED: 'danger',
    QUOTED: 'primary',
    CONVERTED: 'success'
  }
  return map[status] || 'info'
}

const getProposalStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿编制',
    REVIEWING: '评审中',
    APPROVED: '评审通过',
    REJECTED: '已驳回',
    QUOTED: '已报价',
    CONVERTED: '已转协议'
  }
  return map[status] || status
}

const fetchProposals = async () => {
  proposalsLoading.value = true
  try {
    const res: any = await api.get('/erp/proposals', {
      params: {
        keyword: proposalSearch.keyword || undefined,
        status: proposalSearch.status || undefined,
        page: 1,
        size: 100
      }
    })
    proposalsList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取方案列表失败:', err)
  } finally {
    proposalsLoading.value = false
  }
}

const resetProposalSearch = () => {
  proposalSearch.keyword = ''
  proposalSearch.status = ''
  fetchProposals()
}

const openProposalDialog = (row?: any) => {
  if (row) {
    proposalForm.id = row.id
    proposalForm.title = row.title
    proposalForm.customer_id = row.customer_id
    proposalForm.customer_name = row.customer_name
    proposalForm.lead_time_days = row.lead_time_days || 45
    proposalForm.budget_amount = row.budget_amount || 0
    proposalForm.target_device_type = row.target_device_type || ''
    proposalForm.pressure_rating = row.pressure_rating || ''
    proposalForm.medium = row.medium || ''
    proposalForm.flow_rate = row.flow_rate || ''
    proposalForm.temperature_range = row.temperature_range || ''
    proposalForm.drive_mode = row.drive_mode || '气动增压驱动'
    proposalForm.control_system = row.control_system || ''
    proposalForm.explosion_proof = !!row.explosion_proof
    proposalForm.technical_summary = row.technical_summary || ''
    proposalForm.configurations = row.configurations ? JSON.parse(JSON.stringify(row.configurations)) : []
    proposalForm.notes = row.notes || ''
  } else {
    proposalForm.id = undefined
    proposalForm.title = ''
    proposalForm.customer_id = partnersList.value.length > 0 ? partnersList.value[0].id : undefined
    proposalForm.customer_name = partnersList.value.length > 0 ? partnersList.value[0].name : ''
    proposalForm.lead_time_days = 45
    proposalForm.budget_amount = 0
    proposalForm.target_device_type = '超高压气体增压试验机'
    proposalForm.pressure_rating = '140MPa'
    proposalForm.medium = '高纯氮气/洁净水'
    proposalForm.flow_rate = '5.5 L/min'
    proposalForm.temperature_range = '-40℃ ~ +120℃'
    proposalForm.drive_mode = '气动增压驱动'
    proposalForm.control_system = 'PLC + 上位工控机自动化数据采集系统'
    proposalForm.explosion_proof = false
    proposalForm.technical_summary = '拟采用气动高压双增压泵组合驱动，具备自动保压与微机数据采集曲线归档功能。'
    proposalForm.configurations = [
      { item_name: '气动双级高压增压泵', spec_model: 'MAXPRO DLE75-2', qty: 1, unit: '台', estimated_cost: 45000 },
      { item_name: '超高压气控针阀组', spec_model: '200MPa耐压', qty: 4, unit: '套', estimated_cost: 12000 }
    ]
    proposalForm.notes = ''
  }
  proposalDialogVisible.value = true
}

const handleCustomerChange = (val: any) => {
  const cust = partnersList.value.find(c => c.id === val)
  if (cust) {
    proposalForm.customer_name = cust.name
  }
}

const addConfigItem = () => {
  proposalForm.configurations.push({
    item_name: '',
    spec_model: '',
    qty: 1,
    unit: '台',
    estimated_cost: 0
  })
}

const removeConfigItem = (index: number) => {
  proposalForm.configurations.splice(index, 1)
}

const saveProposal = async () => {
  if (!proposalForm.title || !proposalForm.customer_name) {
    ElMessage.warning('请填写方案主题和订货客户！')
    return
  }
  savingProposal.value = true
  try {
    if (proposalForm.id) {
      await api.put(`/erp/proposals/${proposalForm.id}`, proposalForm)
      ElMessage.success('方案修改成功')
    } else {
      await api.post('/erp/proposals', proposalForm)
      ElMessage.success('方案创建成功')
    }
    proposalDialogVisible.value = false
    fetchProposals()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '保存方案失败')
  } finally {
    savingProposal.value = false
  }
}

const submitProposalForReview = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认提交方案 [${row.proposal_no}] 进入多部门联合评审？`, '提示', {
      type: 'warning'
    })
    await api.post(`/erp/proposals/${row.id}/submit-review`)
    ElMessage.success('方案已成功提交评审！')
    fetchProposals()
  } catch (err) {}
}

const cloneProposalVersion = async (row: any) => {
  try {
    const res: any = await api.post(`/erp/proposals/${row.id}/clone-version`)
    ElMessage.success(`方案升版成功，新方案编号: ${res.data?.data?.proposal_no || ''}`)
    fetchProposals()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '升版失败')
  }
}

const deleteProposal = async (id: number) => {
  try {
    await api.delete(`/erp/proposals/${id}`)
    ElMessage.success('方案已删除')
    fetchProposals()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '删除失败')
  }
}

const viewProposalDetail = async (id: number) => {
  try {
    const res: any = await api.get(`/erp/proposals/${id}`)
    currentProposalDetail.value = res.data?.data || null
    proposalDrawerVisible.value = true
  } catch (err) {
    ElMessage.error('获取方案详情失败')
  }
}

// ==================== 2. 方案评审模块 ====================
const reviewDialogVisible = ref(false)
const savingReview = ref(false)
const activeReviewProposal = ref<any>(null)
const reviewForm = reactive({
  dept_name: '技术部',
  review_result: 'APPROVED',
  feasibility_score: 95,
  delivery_assessment: 'FEASIBLE',
  tech_risks: '',
  cost_risks: '',
  comment: '方案工况参数与拟选零部件性能指标满足客户需求，制造周期合理，同意评审通过并进入报价阶段。'
})

const openReviewDialog = (row: any) => {
  activeReviewProposal.value = row
  reviewForm.dept_name = '技术部'
  reviewForm.review_result = 'APPROVED'
  reviewForm.feasibility_score = 95
  reviewForm.delivery_assessment = 'FEASIBLE'
  reviewForm.tech_risks = ''
  reviewForm.cost_risks = ''
  reviewForm.comment = '方案工况参数满足客户指标，建议批准报价。'
  reviewDialogVisible.value = true
}

const submitReview = async () => {
  if (!activeReviewProposal.value) return
  savingReview.value = true
  try {
    await api.post(`/erp/proposals/${activeReviewProposal.value.id}/reviews`, reviewForm)
    ElMessage.success('评审意见已签署提交！')
    reviewDialogVisible.value = false
    fetchProposals()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '签署评审失败')
  } finally {
    savingReview.value = false
  }
}

// ==================== 3. 方案报价模块 ====================
const quotationsLoading = ref(false)
const quotationsList = ref<any[]>([])
const quoteSearch = reactive({ keyword: '', status: '' })
const quotationDialogVisible = ref(false)
const savingQuotation = ref(false)

const quotationForm = reactive<any>({
  id: undefined,
  title: '',
  proposal_id: undefined,
  customer_id: undefined,
  customer_name: '',
  salesperson_name: '销售工程师',
  validity_days: 30,
  delivery_cycle_days: 45,
  material_cost: 80000,
  manufacturing_cost: 25000,
  outsource_cost: 8000,
  assembly_test_cost: 12000,
  dev_design_cost: 15000,
  shipping_cost: 5000,
  profit_rate: 0.25,
  tax_rate: 0.13,
  discount_amount: 0,
  total_quote_price: 195000,
  payment_terms: '预付30%，出厂检验合格付30%，现场终验合格付30%，质保金10%满1年结清',
  items: []
})

const computedTotalCost = computed(() => {
  return (
    Number(quotationForm.material_cost || 0) +
    Number(quotationForm.manufacturing_cost || 0) +
    Number(quotationForm.outsource_cost || 0) +
    Number(quotationForm.assembly_test_cost || 0) +
    Number(quotationForm.dev_design_cost || 0) +
    Number(quotationForm.shipping_cost || 0)
  )
})

const calcQuotationPrice = () => {
  const cost = computedTotalCost.value
  const profit = Number(quotationForm.profit_rate || 0.25)
  if (profit < 1.0 && cost > 0) {
    const suggested = Math.round(cost / (1.0 - profit) - Number(quotationForm.discount_amount || 0))
    quotationForm.total_quote_price = suggested
  }
}

const getQuotationStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    SENT: 'warning',
    CUSTOMER_ACCEPTED: 'success',
    CUSTOMER_REJECTED: 'danger',
    CONVERTED: 'success'
  }
  return map[status] || 'info'
}

const getQuotationStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿编制',
    SENT: '已报客户谈判',
    CUSTOMER_ACCEPTED: '客户满意接受',
    CUSTOMER_REJECTED: '客户要求调价',
    CONVERTED: '已转技术协议'
  }
  return map[status] || status
}

const fetchQuotations = async () => {
  quotationsLoading.value = true
  try {
    const res: any = await api.get('/erp/quotations', {
      params: {
        keyword: quoteSearch.keyword || undefined,
        status: quoteSearch.status || undefined,
        page: 1,
        size: 100
      }
    })
    quotationsList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取报价单失败:', err)
  } finally {
    quotationsLoading.value = false
  }
}

const fastCreateQuotationFromProposal = (proposal: any) => {
  activeTab.value = 'quotations'
  openQuotationDialog(undefined, proposal)
}

const openQuotationDialog = (row?: any, fromProposal?: any) => {
  if (row) {
    quotationForm.id = row.id
    quotationForm.title = row.title
    quotationForm.proposal_id = row.proposal_id
    quotationForm.customer_id = row.customer_id
    quotationForm.customer_name = row.customer_name
    quotationForm.salesperson_name = row.salesperson_name || ''
    quotationForm.validity_days = row.validity_days || 30
    quotationForm.delivery_cycle_days = row.delivery_cycle_days || 45
    quotationForm.material_cost = row.material_cost || 0
    quotationForm.manufacturing_cost = row.manufacturing_cost || 0
    quotationForm.outsource_cost = row.outsource_cost || 0
    quotationForm.assembly_test_cost = row.assembly_test_cost || 0
    quotationForm.dev_design_cost = row.dev_design_cost || 0
    quotationForm.shipping_cost = row.shipping_cost || 0
    quotationForm.profit_rate = row.profit_rate || 0.25
    quotationForm.tax_rate = row.tax_rate || 0.13
    quotationForm.discount_amount = row.discount_amount || 0
    quotationForm.total_quote_price = row.total_quote_price || 0
    quotationForm.payment_terms = row.payment_terms || ''
    quotationForm.items = row.items || []
  } else if (fromProposal) {
    quotationForm.id = undefined
    quotationForm.title = `${fromProposal.title} 销售报价单`
    quotationForm.proposal_id = fromProposal.id
    quotationForm.customer_id = fromProposal.customer_id
    quotationForm.customer_name = fromProposal.customer_name
    quotationForm.salesperson_name = '销售工程师'
    quotationForm.delivery_cycle_days = fromProposal.lead_time_days || 45
    quotationForm.material_cost = 85000
    quotationForm.manufacturing_cost = 25000
    quotationForm.outsource_cost = 8000
    quotationForm.assembly_test_cost = 12000
    quotationForm.dev_design_cost = 15000
    quotationForm.shipping_cost = 5000
    quotationForm.profit_rate = 0.25
    quotationForm.tax_rate = 0.13
    quotationForm.discount_amount = 0
    calcQuotationPrice()
    quotationForm.payment_terms = '预付30%，出厂检验合格付30%，现场终验合格付30%，质保金10%满1年结清'
    quotationForm.items = [
      { line_no: 1, item_name: fromProposal.target_device_type || '定制高压试验装备', spec: fromProposal.pressure_rating || '', qty: 1, unit: '台', unit_price: quotationForm.total_quote_price, total_price: quotationForm.total_quote_price }
    ]
  } else {
    quotationForm.id = undefined
    quotationForm.title = ''
    quotationForm.proposal_id = undefined
    quotationForm.customer_id = undefined
    quotationForm.customer_name = ''
    quotationForm.salesperson_name = '销售工程师'
    quotationForm.material_cost = 50000
    quotationForm.manufacturing_cost = 20000
    quotationForm.outsource_cost = 5000
    quotationForm.assembly_test_cost = 8000
    quotationForm.dev_design_cost = 10000
    quotationForm.shipping_cost = 3000
    quotationForm.profit_rate = 0.25
    calcQuotationPrice()
    quotationForm.payment_terms = '预付30%，出厂检验合格付30%，现场终验合格付30%，质保金10%满1年结清'
    quotationForm.items = []
  }
  quotationDialogVisible.value = true
}

const handleQuoteProposalChange = (val: any) => {
  const p = proposalsList.value.find(it => it.id === val)
  if (p) {
    quotationForm.title = `${p.title} 销售报价单`
    quotationForm.customer_id = p.customer_id
    quotationForm.customer_name = p.customer_name
    quotationForm.delivery_cycle_days = p.lead_time_days || 45
    calcQuotationPrice()
  }
}

const saveQuotation = async () => {
  if (!quotationForm.title || !quotationForm.customer_name) {
    ElMessage.warning('请填写报价主题和客户名称！')
    return
  }
  savingQuotation.value = true
  try {
    if (quotationForm.id) {
      await api.put(`/erp/quotations/${quotationForm.id}`, quotationForm)
      ElMessage.success('报价单修改成功')
    } else {
      await api.post('/erp/quotations', quotationForm)
      ElMessage.success('报价单编制成功')
    }
    quotationDialogVisible.value = false
    fetchQuotations()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '保存报价单失败')
  } finally {
    savingQuotation.value = false
  }
}

const sendQuotationToCustomer = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认向客户 [${row.customer_name}] 发送正式报价单 [${row.quotation_no}]？`, '提示', {
      type: 'warning'
    })
    await api.post(`/erp/quotations/${row.id}/send`)
    ElMessage.success('报价单已成功发送客户！进入商务谈判流程。')
    fetchQuotations()
  } catch (err) {}
}

const feedbackDialogVisible = ref(false)
const savingFeedback = ref(false)
const activeFeedbackQuotation = ref<any>(null)
const feedbackForm = reactive({
  is_accepted: true,
  feedback: '客户对技术规格与报价总额已确认认可，同意进入技术协议签署阶段。'
})

const openFeedbackDialog = (row: any) => {
  activeFeedbackQuotation.value = row
  feedbackForm.is_accepted = true
  feedbackForm.feedback = '客户对技术规格与报价总额已确认认可，同意进入技术协议签署阶段。'
  feedbackDialogVisible.value = true
}

const submitCustomerFeedback = async () => {
  if (!activeFeedbackQuotation.value) return
  savingFeedback.value = true
  try {
    await api.post(`/erp/quotations/${activeFeedbackQuotation.value.id}/feedback`, feedbackForm)
    if (feedbackForm.is_accepted) {
      ElMessage.success('客户已满意接受！已解锁【转化为技术协议】按钮！')
    } else {
      ElMessage.info('客户反馈已记录')
    }
    feedbackDialogVisible.value = false
    fetchQuotations()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '提交反馈失败')
  } finally {
    savingFeedback.value = false
  }
}

// ==================== 4. 用户满意后转化为技术协议 ====================
const convertToAgreement = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `客户已对报价满意！是否立即将报价单 [${row.quotation_no}] 转化为正式《技术协议书》？系统将自动继承工况技术指标与供货范围！`,
      '转化为技术协议确认',
      { type: 'success', confirmButtonText: '立即转化', cancelButtonText: '取消' }
    )
    const res: any = await api.post(`/erp/quotations/${row.id}/convert-to-agreement`)
    ElMessage.success(res.data?.msg || '恭喜！已成功转化为正式技术协议！')
    fetchQuotations()
    fetchAgreements()
    // 自动切换至技术协议 Tab 并高亮展示
    activeTab.value = 'agreements'
  } catch (err: any) {
    if (err !== 'cancel') {
      ElMessage.error(err.response?.data?.msg || '转化技术协议失败')
    }
  }
}

// ==================== 5. 技术协议模块 ====================
const agreementsLoading = ref(false)
const agreementsList = ref<any[]>([])
const agreementSearch = reactive({ keyword: '' })
const agreementDrawerVisible = ref(false)
const currentAgreementDetail = ref<any>(null)

const signDialogVisible = ref(false)
const savingSign = ref(false)
const activeSignAgreement = ref<any>(null)
const signForm = reactive({
  our_signatory: '谭洪明 (总工程师)',
  customer_signatory: '张处长 (装备技术部)',
  sign_date: new Date().toISOString().split('T')[0],
  effective_date: new Date().toISOString().split('T')[0]
})

const toOrderDialogVisible = ref(false)
const savingToOrder = ref(false)
const activeToOrderAgreement = ref<any>(null)
const toOrderForm = reactive({
  order_type: 'T',
  salesperson_name: '销售工程师'
})

const getAgreementStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    UNDER_SIGNING: 'warning',
    SIGNED_EFFECTIVE: 'success',
    SUPERSEDED: 'danger'
  }
  return map[status] || 'info'
}

const getAgreementStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '草案拟定',
    UNDER_SIGNING: '双方盖章中',
    SIGNED_EFFECTIVE: '已签署生效',
    SUPERSEDED: '已升版替代'
  }
  return map[status] || status
}

const fetchAgreements = async () => {
  agreementsLoading.value = true
  try {
    const res: any = await api.get('/erp/agreements', {
      params: {
        keyword: agreementSearch.keyword || undefined,
        page: 1,
        size: 100
      }
    })
    agreementsList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取技术协议失败:', err)
  } finally {
    agreementsLoading.value = false
  }
}

const viewAgreementDetail = async (id: number) => {
  try {
    const res: any = await api.get(`/erp/agreements/${id}`)
    currentAgreementDetail.value = res.data?.data || null
    agreementDrawerVisible.value = true
  } catch (err) {
    ElMessage.error('获取技术协议详情失败')
  }
}

const openSignDialog = (row: any) => {
  activeSignAgreement.value = row
  signForm.our_signatory = '谭洪明 (总工)'
  signForm.customer_signatory = '装备部负责人'
  signDialogVisible.value = true
}

const submitSignAgreement = async () => {
  if (!activeSignAgreement.value) return
  savingSign.value = true
  try {
    await api.post(`/erp/agreements/${activeSignAgreement.value.id}/sign`, signForm)
    ElMessage.success('技术协议已正式双方盖章签署生效！')
    signDialogVisible.value = false
    fetchAgreements()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '签署失败')
  } finally {
    savingSign.value = false
  }
}

const openConvertToOrderDialog = (row: any) => {
  activeToOrderAgreement.value = row
  toOrderForm.order_type = 'T'
  toOrderForm.salesperson_name = '销售工程师'
  toOrderDialogVisible.value = true
}

const submitConvertToOrder = async () => {
  if (!activeToOrderAgreement.value) return
  savingToOrder.value = true
  try {
    const res: any = await api.post(`/erp/agreements/${activeToOrderAgreement.value.id}/convert-to-order`, toOrderForm)
    ElMessage.success(`销售订单创建成功！订单编号: ${res.data?.data?.sales_order_no || ''}`)
    toOrderDialogVisible.value = false
    fetchAgreements()
    fetchOrders()
    // 切换到订单 Tab
    activeTab.value = 'orders'
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '生成销售订单失败')
  } finally {
    savingToOrder.value = false
  }
}

const goToSalesOrder = (orderNo: string) => {
  router.push('/erp/order')
}

// ==================== 原有模块状态 (订单/项目/伙伴/甘特) ====================
const ordersLoading = ref(false)
const ordersList = ref<any[]>([])
const orderSearch = reactive({ keyword: '' })

const projectsLoading = ref(false)
const projectsList = ref<any[]>([])

const partnersLoading = ref(false)
const partnersList = ref<any[]>([])

const ganttTargetJobNo = ref('T26012')
const ganttLoading = ref(false)
const currentGanttData = ref<any>(null)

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
      params: { keyword: orderSearch.keyword || undefined, page: 1, size: 50 }
    })
    ordersList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取销售订单失败:', err)
  } finally {
    ordersLoading.value = false
  }
}

const fetchProjects = async () => {
  projectsLoading.value = true
  try {
    const res: any = await api.get('/projects', { params: { page: 1, size: 50 } })
    projectsList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取项目立项台账失败:', err)
  } finally {
    projectsLoading.value = false
  }
}

const fetchPartners = async () => {
  partnersLoading.value = true
  try {
    const res: any = await api.get('/erp/partners/customers', { params: { page: 1, size: 100 } })
    partnersList.value = res.data?.data?.items || res.data?.items || []
  } catch (err) {
    console.error('获取业务伙伴失败:', err)
  } finally {
    partnersLoading.value = false
  }
}

const fetchTargetJobGantt = async () => {
  if (!ganttTargetJobNo.value) return
  ganttLoading.value = true
  try {
    const res: any = await api.get(`/erp/orders/gantt/${ganttTargetJobNo.value.trim()}`)
    currentGanttData.value = res.data?.data || null
  } catch (err) {
    currentGanttData.value = null
  } finally {
    ganttLoading.value = false
  }
}

const loadJobGanttDirectly = (jobNo: string) => {
  ganttTargetJobNo.value = jobNo
  activeTab.value = 'gantt'
  fetchTargetJobGantt()
}

const goToJobChain = (jobNo: string) => {
  if (jobNo) router.push(`/erp/job-chain/${jobNo}`)
  else router.push('/erp/job-chain')
}

const handleQuickSearch = () => {
  if (!quickJobNo.value) {
    ElMessage.warning('请输入作业号进行全链追踪！')
    return
  }
  goToJobChain(quickJobNo.value.trim())
}

const openGlobalGantt = async () => {
  globalGanttVisible.value = true
  await fetchGlobalProjectsGantt()
}

const fetchGlobalProjectsGantt = async () => {
  globalGanttLoading.value = true
  try {
    const pRes: any = await api.get('/projects', { params: { page: 1, size: 15 } })
    const projects = pRes.data?.data?.items || pRes.data?.items || []
    const results: any[] = []
    for (const prj of projects) {
      if (prj.job_no) {
        try {
          const gRes: any = await api.get(`/erp/orders/gantt/${prj.job_no}`)
          results.push({ ...prj, ganttData: gRes.data?.data || null })
        } catch {
          results.push({ ...prj, ganttData: null })
        }
      }
    }
    globalProjectsGantt.value = results
  } catch (err) {
    console.error('获取全厂甘特看板失败:', err)
  } finally {
    globalGanttLoading.value = false
  }
}

const handleGanttTaskClick = (task: any) => {
  ElMessage.info(`已穿透选中工序任务: ${task.name} (进度: ${task.progress}%)`)
}

const handleTabChange = (tab: any) => {
  if (tab === 'proposals') fetchProposals()
  else if (tab === 'quotations') fetchQuotations()
  else if (tab === 'agreements') fetchAgreements()
  else if (tab === 'orders') fetchOrders()
  else if (tab === 'projects') fetchProjects()
  else if (tab === 'partners') fetchPartners()
  else if (tab === 'gantt') fetchTargetJobGantt()
}

onMounted(() => {
  fetchProposals()
  fetchQuotations()
  fetchAgreements()
  fetchOrders()
  fetchPartners()
})
</script>

<style scoped>
.sales-management-page {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.kpi-board-row {
  margin-bottom: 4px;
}

.kpi-card {
  border-radius: 8px;
  border: 1px solid #ebeef5;
  transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1);
}

.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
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
  flex-wrap: wrap;
  gap: 8px;
}

.empty-text {
  color: #c0c4cc;
  font-size: 12px;
}
</style>
