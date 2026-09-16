<template>
  <div class="job-chain-page">
    <!-- 顶部检索与概览卡片 -->
    <el-card
      shadow="never"
      class="search-card"
    >
      <div class="search-header">
        <div class="title-section">
          <h2>
            <el-icon color="#409EFF">
              <Share />
            </el-icon>
            非标作业号全价值链全景视图 (JobChainView)
          </h2>
          <p class="subtitle">
            输入非标作业号（如 T26012 / P26012），一屏横向穿透：订单合同 ➔ 工程图纸 ➔ 生效MBOM ➔ 生产工单 ➔ 质检打压
          </p>
        </div>
        <div class="input-section">
          <el-input
            v-model="inputJobNo"
            placeholder="输入非标作业号，例如 T26001"
            clearable
            style="width: 260px;"
            @keyup.enter="handleSearch"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button
            type="primary"
            :loading="loading"
            @click="handleSearch"
          >
            穿透追溯
          </el-button>
        </div>
      </div>
    </el-card>

    <!-- 作业号台账主信息条 -->
    <div
      v-if="chainData"
      class="job-overview-bar"
    >
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="info-card">
            <span class="info-label">非标作业号 (Job No)</span>
            <span class="info-value highlight">{{ chainData.job_no }}</span>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="info-card">
            <span class="info-label">作业类型</span>
            <span class="info-value">
              <el-tag
                :type="chainData.job_type === 'T' ? 'warning' : 'info'"
                effect="dark"
              >
                {{ chainData.job_type === 'T' ? 'T (特殊整机/成台)' : 'P (特殊配件)' }}
              </el-tag>
            </span>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="info-card">
            <span class="info-label">订货客户</span>
            <span class="info-value">{{ chainData.customer_name || '-' }}</span>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="info-card">
            <span class="info-label">当前总状态</span>
            <span class="info-value">
              <el-tag type="success">{{ chainData.status }}</el-tag>
            </span>
          </div>
        </el-col>
      </el-row>
    </div>

    <!-- ⏱️ 项目全生命周期进度计划甘特图 -->
    <el-card
      v-if="chainData"
      shadow="never"
      class="gantt-section-card"
      style="margin-bottom: 20px;"
    >
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <div style="display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 15px; color: #303133;">
            <el-icon color="#409EFF">
              <Calendar />
            </el-icon>
            <span>项目全生命周期进度计划甘特图 (Plan vs Actual 45天基准双轨横道)</span>
          </div>
          <div>
            <el-button
              size="small"
              :type="showGantt ? 'primary' : 'info'"
              plain
              @click="showGantt = !showGantt"
            >
              {{ showGantt ? '收起甘特图 ▲' : '展开甘特图 ▼' }}
            </el-button>
          </div>
        </div>
      </template>

      <div v-show="showGantt">
        <GanttChart
          v-if="ganttData"
          :tasks="ganttData.tasks"
          :summary="ganttData.summary"
          @task-click="handleGanttTaskClick"
        />
        <el-skeleton
          v-else-if="ganttLoading"
          :rows="6"
          animated
        />
      </div>
    </el-card>

    <!-- 全链穿透五步时间线看板 -->
    <div
      v-if="chainData"
      class="chain-content"
    >
      <el-timeline class="chain-timeline">
        <!-- 阶段 1: 销售订单与商务合同 -->
        <el-timeline-item
          id="stage-anchor-1"
          timestamp="阶段一：销售订单与商务合同 (ERP-ORD)"
          placement="top"
          type="primary"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#409eff"><Document /></el-icon>
                  销售订单单据：{{ chainData.order_info?.order_no || '无对应订单' }}
                </span>
                <el-tag
                  size="small"
                  type="primary"
                >
                  {{ chainData.order_info?.status || '已确认' }}
                </el-tag>
              </div>
            </template>
            <el-descriptions
              :column="3"
              border
              size="small"
            >
              <el-descriptions-item label="订单类型">
                {{ chainData.order_info?.order_type || chainData.job_type }}
              </el-descriptions-item>
              <el-descriptions-item label="签约日期">
                {{ chainData.order_info?.sign_date || '-' }}
              </el-descriptions-item>
              <el-descriptions-item label="承诺交期">
                {{ chainData.order_info?.promise_date || '-' }}
              </el-descriptions-item>
            </el-descriptions>

            <div
              v-if="chainData.order_info?.lines && chainData.order_info.lines.length > 0"
              style="margin-top: 12px;"
            >
              <span class="sub-table-title">订食物料明细行：</span>
              <el-table
                :data="chainData.order_info.lines"
                size="small"
                border
                stripe
                style="margin-top: 6px;"
              >
                <el-table-column
                  prop="material_code"
                  label="物料编码"
                  width="180"
                />
                <el-table-column
                  prop="material_name"
                  label="物料名称"
                  min-width="180"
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
                <el-table-column
                  label="关联制造MBOM"
                  min-width="140"
                >
                  <template #default="{ row }">
                    <span
                      v-if="row.bom_id"
                      style="color: #67c23a; font-weight: 500;"
                    >
                      MBOM ID: {{ row.bom_id }}
                    </span>
                    <span
                      v-else
                      style="color: #e6a23c;"
                    >未绑定</span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-card>
        </el-timeline-item>

        <!-- 阶段 2: 技术通知单与长周期急购件提报 -->
        <el-timeline-item
          timestamp="阶段二：技术通知单与长周期物品采购 (PLM-TECH-NOTICE)"
          placement="top"
          type="warning"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#e6a23c"><Promotion /></el-icon>
                  技术通知单 ({{ chainData.tech_notice_info?.notice_count || 0 }} 份 · 共提报急购件 {{ chainData.tech_notice_info?.total_long_lead_items || 0 }} 项)
                </span>
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span style="font-size: 12px; color: #d97706; font-weight: 500;">
                    先进行长周期物品采购，同步进行设计！
                  </span>
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="goToTechNotice(chainData.job_no)"
                  >
                    前往技术通知单台账 ➔
                  </el-button>
                </div>
              </div>
            </template>

            <!-- 技术通知单列表与采购明细 -->
            <div v-if="chainData.tech_notice_info?.notices && chainData.tech_notice_info.notices.length > 0">
              <div
                v-for="tn in chainData.tech_notice_info.notices"
                :key="tn.id"
                class="tech-notice-group-box"
              >
                <div class="tn-header-row">
                  <div class="tn-title-badge">
                    <span class="tn-no">{{ tn.notice_no }}</span>
                    <el-tag
                      :type="tn.dept_type === 'MECH' ? 'primary' : 'success'"
                      size="small"
                    >
                      {{ tn.dept_type === 'MECH' ? '技术部(机械)' : '技术中心(自动化)' }}
                    </el-tag>
                    <span class="tn-title-text">{{ tn.title }}</span>
                  </div>
                  <div class="tn-meta-badges">
                    <span class="tn-designer">编制人: {{ tn.designer_name || '-' }}</span>
                    <el-tag
                      v-if="tn.status === 'APPROVED'"
                      type="success"
                      size="small"
                    >
                      已核准 ({{ tn.approver_name }})
                    </el-tag>
                    <el-tag
                      v-else-if="tn.status === 'IN_REVIEW'"
                      type="warning"
                      size="small"
                    >
                      待审核
                    </el-tag>
                    <el-tag
                      v-else
                      type="info"
                      size="small"
                    >
                      {{ tn.status }}
                    </el-tag>
                  </div>
                </div>

                <!-- 采购物资表格 -->
                <el-table
                  v-if="tn.items && tn.items.length > 0"
                  :data="tn.items"
                  size="small"
                  border
                  stripe
                  style="margin-top: 8px;"
                >
                  <el-table-column
                    prop="item_code"
                    label="物料/零件编码"
                    width="180"
                  >
                    <template #default="{ row }">
                      <span style="font-family: monospace; font-weight: 600; color: #0284c7;">{{ row.item_code }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column
                    prop="item_name"
                    label="急购物资名称"
                    min-width="150"
                  />
                  <el-table-column
                    prop="spec"
                    label="规格型号/材质"
                    min-width="160"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    label="提报数量"
                    width="90"
                    align="center"
                  >
                    <template #default="{ row }">
                      <span style="font-weight: 600;">{{ row.qty }} {{ row.unit }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column
                    label="供货周期"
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
                    prop="required_date"
                    label="要求到货日期"
                    width="115"
                    align="center"
                  />
                  <el-table-column
                    prop="suggested_supplier"
                    label="建议供应商/品牌"
                    min-width="120"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="technical_requirement"
                    label="技术协议质量要求"
                    min-width="150"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="status"
                    label="采购流转状态"
                    width="105"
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
            </div>
            <div
              v-else
              style="padding: 16px; text-align: center; color: #94a3b8; font-size: 13px;"
            >
              该作业号暂未出具技术通知单。
              <el-button
                type="primary"
                link
                size="small"
                @click="goToTechNoticeCreate(chainData.job_no)"
              >
                立即出具技术通知单 ➔
              </el-button>
            </div>
          </el-card>
        </el-timeline-item>

        <!-- 阶段 3: 受控工程图纸 -->
        <el-timeline-item
          timestamp="阶段三：受控工程图纸与设计交付 (PLM-DOC)"
          placement="top"
          type="warning"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#e6a23c"><Files /></el-icon>
                  受控图文档 ({{ chainData.engineering_info?.doc_count || 0 }} 份)
                </span>
                <div style="display: flex; align-items: center; gap: 10px;">
                  <span style="font-size: 12px; color: #909399;">
                    三阶段生命周期：定型(REGULAR) / 临时(TEMPORARY) / 试制(PROTOTYPE)
                  </span>
                  <el-button
                    type="primary"
                    size="small"
                    link
                    @click="goToTechDistribution(chainData.job_no)"
                  >
                    成套资料受控发放 ➔
                  </el-button>
                </div>
              </div>
            </template>

            <!-- 成套技术资料受控发放单记录 (DIST) -->
            <div
              v-if="chainData.engineering_info?.distributions && chainData.engineering_info.distributions.length > 0"
              style="margin-bottom: 16px; border: 1px solid #fed7aa; border-radius: 8px; padding: 12px; background: #fffaf0;"
            >
              <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
                <span style="font-weight: 600; font-size: 13px; color: #9a3412; display: flex; align-items: center; gap: 6px;">
                  <el-tag
                    type="danger"
                    effect="dark"
                    size="small"
                  >成套受控发放</el-tag>
                  技术资料发放记录 (共 {{ chainData.engineering_info.distributions.length }} 笔)
                </span>
                <span style="font-size: 11px; color: #78350f;">已完成技术部/技术中心会签审核，定向受控派发至加工与装配车间</span>
              </div>
              <el-table
                :data="chainData.engineering_info.distributions"
                size="small"
                border
                stripe
              >
                <el-table-column
                  prop="dist_no"
                  label="发放单号"
                  width="160"
                >
                  <template #default="{ row }">
                    <span style="font-weight: 600; color: #d97706;">{{ row.dist_no }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="title"
                  label="发放资料主题"
                  min-width="180"
                  show-overflow-tooltip
                />
                <el-table-column
                  label="接收车间/部门"
                  min-width="200"
                >
                  <template #default="{ row }">
                    <div style="display: flex; flex-wrap: wrap; gap: 4px;">
                      <el-tag
                        v-for="d in row.target_depts"
                        :key="d"
                        size="small"
                        type="warning"
                        effect="plain"
                      >
                        {{ d }}
                      </el-tag>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="item_count"
                  label="图纸数"
                  width="80"
                  align="center"
                >
                  <template #default="{ row }">
                    <span style="font-weight: 600;">{{ row.item_count }} 份</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="distributed_by"
                  label="发放人"
                  width="90"
                  align="center"
                />
                <el-table-column
                  prop="distributed_at"
                  label="发放时间"
                  width="150"
                  align="center"
                />
                <el-table-column
                  label="受控印章"
                  width="140"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      v-if="row.stamp_info"
                      type="danger"
                      size="small"
                    >
                      🛡️ {{ row.stamp_info.stamp_no }}
                    </el-tag>
                    <span
                      v-else
                      style="color: #94a3b8;"
                    >-</span>
                  </template>
                </el-table-column>
              </el-table>
            </div>

            <!-- 图纸清单明细 -->
            <div v-if="chainData.engineering_info?.documents && chainData.engineering_info.documents.length > 0">
              <el-table
                :data="chainData.engineering_info.documents"
                size="small"
                border
                stripe
              >
                <el-table-column
                  prop="doc_code"
                  label="图纸代号"
                  width="180"
                />
                <el-table-column
                  prop="doc_name"
                  label="图纸名称"
                  min-width="180"
                />
                <el-table-column
                  prop="revision"
                  label="版本"
                  width="80"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      size="small"
                      type="info"
                    >
                      Rev {{ row.revision || 'A' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="drawing_stage"
                  label="生命周期阶段"
                  width="120"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      :type="row.drawing_stage === 'REGULAR' ? 'success' : (row.drawing_stage === 'TEMPORARY' ? 'warning' : 'info')"
                      size="small"
                    >
                      {{ row.drawing_stage === 'REGULAR' ? '定型图' : (row.drawing_stage === 'TEMPORARY' ? '临时非标图' : '样机试制图') }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="lifecycle_state"
                  label="受控状态"
                  width="100"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      :type="row.lifecycle_state === 'RELEASED' ? 'success' : 'warning'"
                      size="small"
                    >
                      {{ row.lifecycle_state === 'RELEASED' ? '已生效发布' : (row.lifecycle_state || row.status) }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  label="轻量查图"
                  width="100"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-button
                      v-if="row.preview_url"
                      type="primary"
                      link
                      size="small"
                      @click="previewDrawing(row.preview_url, row.doc_name)"
                    >
                      秒级查图
                    </el-button>
                    <span
                      v-else
                      style="color: #94a3b8; font-size: 11px;"
                    >无预览件</span>
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <el-empty
              v-else
              description="当前作业号尚未挂接专属设计图纸"
              :image-size="60"
            />
          </el-card>
        </el-timeline-item>

        <!-- 阶段 4: 生效制造 MBOM -->
        <el-timeline-item
          timestamp="阶段四：生效制造装配 MBOM (PLM-BOM)"
          placement="top"
          type="success"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#67c23a"><Operation /></el-icon>
                  制造 BOM 核心架构
                </span>
                <el-tag
                  v-if="chainData.engineering_info?.mbom?.is_current_effective"
                  type="success"
                  size="small"
                >
                  当前版本唯一生效
                </el-tag>
              </div>
            </template>
            <div v-if="chainData.engineering_info?.mbom">
              <el-descriptions
                :column="3"
                border
                size="small"
              >
                <el-descriptions-item label="MBOM 单号">
                  <span style="font-weight: 600; color: #409eff;">{{ chainData.engineering_info.mbom.bom_code }}</span>
                </el-descriptions-item>
                <el-descriptions-item label="版本号">
                  {{ chainData.engineering_info.mbom.version }}
                </el-descriptions-item>
                <el-descriptions-item label="生效标记">
                  <el-tag
                    type="success"
                    size="small"
                  >
                    生效中 (已锁定)
                  </el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>
            <el-empty
              v-else
              description="尚未关联生效的制造 MBOM"
              :image-size="60"
            />
          </el-card>
        </el-timeline-item>

        <!-- 阶段 5: MES 生产排产工单 -->
        <el-timeline-item
          timestamp="阶段五：MES 车间制造与工单派发 (MES-WO)"
          placement="top"
          type="info"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#909399"><List /></el-icon>
                  车间排产工单 ({{ chainData.production_info?.wo_count || 0 }} 批次)
                </span>
              </div>
            </template>
            <div v-if="chainData.production_info?.work_orders && chainData.production_info.work_orders.length > 0">
              <el-table
                :data="chainData.production_info.work_orders"
                size="small"
                border
                stripe
              >
                <el-table-column
                  prop="order_no"
                  label="工单编号"
                  width="160"
                />
                <el-table-column
                  prop="doc_code"
                  label="关联受控图纸"
                  min-width="160"
                >
                  <template #default="{ row }">
                    <div
                      v-if="row.doc_code"
                      style="display: flex; align-items: center; gap: 4px;"
                    >
                      <el-icon color="#e6a23c">
                        <Files />
                      </el-icon>
                      <span style="font-weight: 500;">{{ row.doc_code }}</span>
                      <el-tag
                        v-if="row.doc_revision"
                        size="small"
                        type="info"
                      >
                        Rev {{ row.doc_revision }}
                      </el-tag>
                    </div>
                    <span
                      v-else
                      style="color: #94a3b8;"
                    >-</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="免CAD查图"
                  width="110"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-button
                      v-if="row.drawing_url"
                      type="success"
                      size="small"
                      link
                      @click="previewDrawing(row.drawing_url, row.doc_code)"
                    >
                      <el-icon style="margin-right: 2px;">
                        <Document />
                      </el-icon> 在线查图
                    </el-button>
                    <span
                      v-else
                      style="color: #94a3b8; font-size: 11px;"
                    >未挂图</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="plan_qty"
                  label="计划产量"
                  width="90"
                  align="center"
                />
                <el-table-column
                  prop="completed_qty"
                  label="已完工量"
                  width="90"
                  align="center"
                />
                <el-table-column
                  prop="current_step"
                  label="当前工序"
                  width="110"
                />
                <el-table-column
                  prop="manager_name"
                  label="负责人"
                  width="90"
                  align="center"
                />
                <el-table-column
                  prop="status"
                  label="状态"
                  width="100"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag size="small">
                      {{ row.status }}
                    </el-tag>
                  </template>
                </el-table-column>
              </el-table>
            </div>
            <el-empty
              v-else
              description="暂无排产工单记录"
              :image-size="60"
            />
          </el-card>
        </el-timeline-item>

        <!-- 阶段 6: 机械与自动化现场协同联机调试 -->
        <el-timeline-item
          timestamp="阶段六：机械与自动化协同联机调试 (MES-COMMISSIONING)"
          placement="top"
          type="warning"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#e6a23c"><Tools /></el-icon>
                  机械与自动化协同联机调试 ({{ chainData.commissioning_info?.comm_count || 0 }} 份记录)
                </span>
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span style="font-size: 12px; color: #d97706; font-weight: 500;">
                    技术部(陈建)与技术中心(邱富彬)现场联合试车与双签闭环
                  </span>
                  <el-button
                    type="primary"
                    size="small"
                    @click="openCreateCommDialog"
                  >
                    + 发起联机调试单
                  </el-button>
                </div>
              </div>
            </template>

            <div v-if="chainData.commissioning_info?.records && chainData.commissioning_info.records.length > 0">
              <div
                v-for="comm in chainData.commissioning_info.records"
                :key="comm.id"
                class="comm-box"
              >
                <!-- 头部单号与综合判定 -->
                <div class="comm-header-row">
                  <div class="comm-left">
                    <span class="comm-no">{{ comm.comm_no }}</span>
                    <span class="comm-title">{{ comm.title }}</span>
                  </div>
                  <div class="comm-right">
                    <span style="font-size: 12px; color: #64748b;">综合试车判定：</span>
                    <el-tag
                      v-if="comm.overall_result === 'PASS'"
                      type="success"
                      effect="dark"
                      size="small"
                    >
                      ✔ 试车合格 (双签通过)
                    </el-tag>
                    <el-tag
                      v-else-if="comm.overall_result === 'RETEST'"
                      type="danger"
                      effect="dark"
                      size="small"
                    >
                      ✘ 整改复调试
                    </el-tag>
                    <el-tag
                      v-else
                      type="warning"
                      effect="dark"
                      size="small"
                    >
                      ⏳ 联合调试中
                    </el-tag>
                  </div>
                </div>

                <!-- 机械与电气工程师双签栏 -->
                <el-row
                  :gutter="16"
                  style="margin-top: 12px;"
                >
                  <!-- 机械工程师签名区 -->
                  <el-col :span="12">
                    <div class="sign-card mech-card">
                      <div class="sign-card-title">
                        <span>🔧 机械工程调试 (技术部/陈建)</span>
                        <el-tag
                          :type="comm.mech_status === 'PASS' ? 'success' : (comm.mech_status === 'FAIL' ? 'danger' : 'info')"
                          size="small"
                        >
                          {{ comm.mech_status === 'PASS' ? '机械判定合格' : (comm.mech_status === 'FAIL' ? '机械判定不合格' : '待机械签署') }}
                        </el-tag>
                      </div>
                      <div class="sign-card-body">
                        <div class="sign-meta">
                          <span>签署人: <b>{{ comm.mech_engineer_name || '陈建 (技术部)' }}</b></span>
                          <span>时间: {{ comm.mech_sign_time || '-' }}</span>
                        </div>
                        <div class="sign-notes">
                          实测记录: {{ comm.mech_notes || '同轴度与动平衡运转良好，主轴承温升平稳' }}
                        </div>
                        <div style="margin-top: 8px; text-align: right;">
                          <el-button
                            v-if="comm.mech_status !== 'PASS'"
                            type="primary"
                            size="small"
                            plain
                            @click="openSignDialog(comm, 'MECH')"
                          >
                            机械工程师现场签署 ➔
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </el-col>

                  <!-- 自动化工程师签名区 -->
                  <el-col :span="12">
                    <div class="sign-card elec-card">
                      <div class="sign-card-title">
                        <span>⚡ 电气自动化调试 (技术中心/邱富彬)</span>
                        <el-tag
                          :type="comm.elec_status === 'PASS' ? 'success' : (comm.elec_status === 'FAIL' ? 'danger' : 'info')"
                          size="small"
                        >
                          {{ comm.elec_status === 'PASS' ? '电气判定合格' : (comm.elec_status === 'FAIL' ? '电气判定不合格' : '待自动化签署') }}
                        </el-tag>
                      </div>
                      <div class="sign-card-body">
                        <div class="sign-meta">
                          <span>签署人: <b>{{ comm.elec_engineer_name || '邱富彬 (技术中心)' }}</b></span>
                          <span>时间: {{ comm.elec_sign_time || '-' }}</span>
                        </div>
                        <div class="sign-notes">
                          实测记录: {{ comm.elec_notes || 'PLC通信毫秒级心跳正常，变频平滑，拍下急停全动力自锁安全切断' }}
                        </div>
                        <div style="margin-top: 8px; text-align: right;">
                          <el-button
                            v-if="comm.elec_status !== 'PASS'"
                            type="success"
                            size="small"
                            plain
                            @click="openSignDialog(comm, 'ELEC')"
                          >
                            自动化工程师现场签署 ➔
                          </el-button>
                        </div>
                      </div>
                    </div>
                  </el-col>
                </el-row>

                <!-- 现场实测参数与检测项目清单 -->
                <div style="margin-top: 12px;">
                  <span class="sub-table-title">实测调试细项明细：</span>
                  <el-table
                    :data="comm.test_items || []"
                    size="small"
                    border
                    stripe
                    style="margin-top: 6px;"
                  >
                    <el-table-column
                      prop="category"
                      label="专业类别"
                      width="110"
                      align="center"
                    >
                      <template #default="{ row }">
                        <el-tag
                          :type="row.category === 'ELECTRICAL' ? 'success' : (row.category === 'MECHANICAL' ? 'primary' : 'danger')"
                          size="small"
                        >
                          {{ row.category === 'ELECTRICAL' ? '电气自动化' : (row.category === 'MECHANICAL' ? '机械装配' : '安全连锁') }}
                        </el-tag>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="item_name"
                      label="试验检验项目"
                      min-width="160"
                    />
                    <el-table-column
                      prop="standard"
                      label="设计标准与技术指标"
                      min-width="200"
                      show-overflow-tooltip
                    />
                    <el-table-column
                      prop="actual"
                      label="现场实测值/现象"
                      min-width="180"
                      show-overflow-tooltip
                    />
                    <el-table-column
                      prop="result"
                      label="单项判定"
                      width="90"
                      align="center"
                    >
                      <template #default="{ row }">
                        <el-tag
                          :type="row.result === 'PASS' ? 'success' : 'danger'"
                          size="small"
                        >
                          {{ row.result === 'PASS' ? '合格' : '待测' }}
                        </el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                </div>
              </div>
            </div>
            <el-empty
              v-else
              description="该作业号尚未生成联机调试记录"
              :image-size="60"
            >
              <template #extra>
                <el-button
                  type="primary"
                  size="small"
                  @click="openCreateCommDialog"
                >
                  立即发起联机调试 ➔
                </el-button>
              </template>
            </el-empty>
          </el-card>
        </el-timeline-item>

        <!-- 阶段 7: 质量验收与 PLC 压力检测合格证 -->
        <el-timeline-item
          timestamp="阶段七：PLC 压力检测验收与出厂合格证 (MES-QC)"
          placement="top"
          type="success"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#67c23a"><CircleCheck /></el-icon>
                  PLC 保压质检与高压合格证 ({{ chainData.quality_info?.test_count || 0 }} 份试验记录)
                </span>
                <el-button
                  type="success"
                  size="small"
                  @click="openPressureDialog"
                >
                  + 录入打压试验数据
                </el-button>
              </div>
            </template>

            <div v-if="chainData.quality_info?.tests && chainData.quality_info.tests.length > 0">
              <el-table
                :data="chainData.quality_info.tests"
                size="small"
                border
                stripe
              >
                <el-table-column
                  prop="cert_no"
                  label="合格证书编号"
                  width="180"
                >
                  <template #default="{ row }">
                    <span style="font-family: monospace; font-weight: 700; color: #059669;">{{ row.cert_no || '-' }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="sn_code"
                  label="工件/机台 SN"
                  width="140"
                />
                <el-table-column
                  prop="stage"
                  label="检验阶段"
                  width="110"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      :type="row.stage === 'FINAL_ACCEPTANCE' ? 'success' : 'info'"
                      size="small"
                    >
                      {{ row.stage === 'FINAL_ACCEPTANCE' ? '出厂终检' : '过程件试' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="test_type"
                  label="试验类型"
                  min-width="140"
                />
                <el-table-column
                  prop="target_pressure_mpa"
                  label="目标保压(MPa)"
                  width="110"
                  align="center"
                >
                  <template #default="{ row }">
                    <span style="font-weight: 600;">{{ row.target_pressure_mpa }} MPa</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="actual_max_pressure"
                  label="实测最高值"
                  width="110"
                  align="center"
                >
                  <template #default="{ row }">
                    <span style="color: #0284c7; font-weight: 600;">{{ row.actual_max_pressure }} MPa</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="hold_time_seconds"
                  label="保压时长"
                  width="90"
                  align="center"
                >
                  <template #default="{ row }">
                    <span>{{ row.hold_time_seconds }} 秒</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="actual_drop_mpa"
                  label="降压值"
                  width="85"
                  align="center"
                >
                  <template #default="{ row }">
                    <span :style="{ color: row.actual_drop_mpa <= (row.allow_drop_mpa || 0.5) ? '#16a34a' : '#dc2626' }">
                      {{ row.actual_drop_mpa }} MPa
                    </span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="result"
                  label="判定结论"
                  width="90"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      :type="row.result === 'PASS' ? 'success' : 'danger'"
                      size="small"
                    >
                      {{ row.result === 'PASS' ? '合格' : '不合格' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="inspector_name"
                  label="验收终检人"
                  width="100"
                  align="center"
                />
                <el-table-column
                  prop="test_time"
                  label="试验时间"
                  width="150"
                  align="center"
                />
              </el-table>
            </div>
            <el-empty
              v-else
              description="暂无高压保压检测合格证记录"
              :image-size="60"
            />
          </el-card>
        </el-timeline-item>

        <!-- 阶段 8: 出厂包装发货与出库交付 -->
        <el-timeline-item
          timestamp="阶段八：出厂包装发运与出库交付 (ERP-SHIPPING)"
          placement="top"
          type="primary"
          size="large"
        >
          <el-card
            shadow="hover"
            class="node-card"
          >
            <template #header>
              <div class="node-card-header">
                <span class="node-title">
                  <el-icon color="#0284c7"><Van /></el-icon>
                  装箱清单 (Packing List) 与物流承运交付 ({{ chainData.shipping_info?.shipping_count || 0 }} 份发运单)
                </span>
                <el-button
                  type="primary"
                  size="small"
                  @click="openCreateShippingDialog"
                >
                  + 编制包装发运单
                </el-button>
              </div>
            </template>

            <div v-if="chainData.shipping_info?.orders && chainData.shipping_info.orders.length > 0">
              <div
                v-for="ship in chainData.shipping_info.orders"
                :key="ship.id"
                class="ship-box"
              >
                <div class="ship-header-row">
                  <div class="ship-left">
                    <span class="ship-no">{{ ship.shipping_no }}</span>
                    <el-tag
                      :type="ship.status === 'SHIPPED' ? 'success' : (ship.status === 'PACKED' ? 'warning' : 'info')"
                      size="small"
                      effect="dark"
                    >
                      {{ ship.status === 'SHIPPED' ? '✔ 已出库装运' : (ship.status === 'PACKED' ? '📦 已打包备妥' : ship.status) }}
                    </el-tag>
                    <el-tag
                      v-if="ship.dingtalk_notice_sent"
                      type="success"
                      size="small"
                    >
                      📱 钉钉发货通知已触达
                    </el-tag>
                  </div>
                  <div class="ship-right">
                    <el-button
                      v-if="ship.status !== 'SHIPPED'"
                      type="success"
                      size="small"
                      @click="openConfirmShipDialog(ship)"
                    >
                      质检放行并确认发货出库 ➔
                    </el-button>
                  </div>
                </div>

                <el-descriptions
                  :column="4"
                  border
                  size="small"
                  style="margin-top: 10px;"
                >
                  <el-descriptions-item label="收货客户">
                    {{ ship.customer_name }}
                  </el-descriptions-item>
                  <el-descriptions-item label="收货联系人">
                    {{ ship.contact_person || '-' }} ({{ ship.contact_phone || '-' }})
                  </el-descriptions-item>
                  <el-descriptions-item label="承运物流/专车">
                    {{ ship.carrier_name || '待派车' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="运单流水号">
                    <span style="font-family: monospace; font-weight: 600;">{{ ship.tracking_no || '-' }}</span>
                  </el-descriptions-item>
                  <el-descriptions-item label="发货日期">
                    {{ ship.ship_date || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="预计到达">
                    {{ ship.estimated_arrival_date || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="包装经办人">
                    {{ ship.packager_name || '-' }}
                  </el-descriptions-item>
                  <el-descriptions-item label="出厂放行质检">
                    <span style="color: #059669; font-weight: 600;">{{ ship.inspector_name || '待放行' }}</span>
                  </el-descriptions-item>
                  <el-descriptions-item
                    label="发货目的地址"
                    :span="4"
                  >
                    {{ ship.shipping_address || '按客户合同指定地址' }}
                  </el-descriptions-item>
                </el-descriptions>

                <!-- 装箱清单明细 -->
                <div style="margin-top: 12px;">
                  <span class="sub-table-title">装箱清单 (Packing List) 明细明细：</span>
                  <el-table
                    :data="ship.packing_items || []"
                    size="small"
                    border
                    stripe
                    style="margin-top: 6px;"
                  >
                    <el-table-column
                      prop="box_no"
                      label="包装箱号"
                      width="100"
                      align="center"
                    />
                    <el-table-column
                      prop="item_code"
                      label="物料代号"
                      width="160"
                    />
                    <el-table-column
                      prop="item_name"
                      label="品名规格"
                      min-width="180"
                    />
                    <el-table-column
                      label="装箱数量"
                      width="100"
                      align="center"
                    >
                      <template #default="{ row }">
                        <span style="font-weight: 600;">{{ row.qty }} {{ row.unit }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="package_size"
                      label="包装箱尺寸"
                      min-width="140"
                    />
                    <el-table-column
                      prop="gross_weight"
                      label="毛重(kg)"
                      width="100"
                      align="center"
                    >
                      <template #default="{ row }">
                        <span>{{ row.gross_weight ? row.gross_weight + ' kg' : '-' }}</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      prop="notes"
                      label="防护说明"
                      min-width="160"
                      show-overflow-tooltip
                    />
                  </el-table>
                </div>
              </div>
            </div>
            <el-empty
              v-else
              description="该作业号尚未建立出厂包装发货单"
              :image-size="60"
            >
              <template #extra>
                <el-button
                  type="primary"
                  size="small"
                  @click="openCreateShippingDialog"
                >
                  立即编制包装发货单 ➔
                </el-button>
              </template>
            </el-empty>
          </el-card>
        </el-timeline-item>
      </el-timeline>
    </div>

    <!-- 无数据占位 -->
    <el-card
      v-else
      shadow="never"
      class="empty-card"
    >
      <el-empty description="请输入并查询有效非标作业号以查看全链视图">
        <template #extra>
          <div class="demo-hints">
            <span>示例作业号：</span>
            <el-button
              size="small"
              link
              type="primary"
              @click="searchWithJob('T26001')"
            >
              T26001
            </el-button>
            <el-button
              size="small"
              link
              type="primary"
              @click="searchWithJob('P26001')"
            >
              P26001
            </el-button>
          </div>
        </template>
      </el-empty>
    </el-card>

    <!-- 弹窗 1: 发起联机调试单 -->
    <el-dialog
      v-model="commDialogVisible"
      title="发起机电一体化联机调试单"
      width="600px"
      destroy-on-close
    >
      <el-form
        ref="commFormRef"
        :model="commForm"
        label-width="120px"
      >
        <el-form-item label="所属作业号">
          <el-input
            :value="chainData?.job_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="调试主题"
          required
        >
          <el-input
            v-model="commForm.title"
            placeholder="如：【T26012】成套装备机电联合调试"
          />
        </el-form-item>
        <el-form-item label="机械工程师">
          <el-input
            v-model="commForm.mech_engineer_name"
            placeholder="默认：陈建 (技术部)"
          />
        </el-form-item>
        <el-form-item label="自动化工程师">
          <el-input
            v-model="commForm.elec_engineer_name"
            placeholder="默认：邱富彬 (技术中心)"
          />
        </el-form-item>
        <el-form-item label="调试环境/要求">
          <el-input
            v-model="commForm.notes"
            type="textarea"
            :rows="3"
            placeholder="现场供电、高压管路连接与安全警示防护准备情况..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="commDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="commSubmitting"
          @click="submitCreateComm"
        >
          确定发起
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 2: 机电工程师签署结论 -->
    <el-dialog
      v-model="signDialogVisible"
      :title="signType === 'MECH' ? '机械工程师现场调试签署 (陈建)' : '电气自动化工程师现场调试签署 (邱富彬)'"
      width="540px"
      destroy-on-close
    >
      <el-form
        :model="signForm"
        label-width="110px"
      >
        <el-form-item label="调试单号">
          <el-input
            :value="currentSignComm?.comm_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="专业结论"
          required
        >
          <el-radio-group v-model="signForm.status">
            <el-radio value="PASS">
              合格通过 (PASS)
            </el-radio>
            <el-radio value="FAIL">
              不合格/整改 (FAIL)
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          label="实测记录说明"
          required
        >
          <el-input
            v-model="signForm.notes"
            type="textarea"
            :rows="3"
            :placeholder="signType === 'MECH' ? '如：同轴度径向跳动0.028mm，空载运行温升26℃合格' : '如：PLC心跳通讯正常，急停毫秒级切断动力自锁合格'"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="signDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="signSubmitting"
          @click="submitSign"
        >
          确认签署
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 3: 录入压力试验合格证数据 -->
    <el-dialog
      v-model="pressureDialogVisible"
      title="录入出厂打压检测数据与合格证书"
      width="640px"
      destroy-on-close
    >
      <el-form
        :model="pressureForm"
        label-width="130px"
      >
        <el-form-item label="所属作业号">
          <el-input
            :value="chainData?.job_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="工件/机台 SN"
          required
        >
          <el-input
            v-model="pressureForm.sn_code"
            placeholder="如：SN-T26012-01"
          />
        </el-form-item>
        <el-form-item label="试验类型">
          <el-select
            v-model="pressureForm.test_type"
            style="width: 100%;"
          >
            <el-option
              label="超高压水压保压终检"
              value="超高压水压保压终检"
            />
            <el-option
              label="高压气密性试验"
              value="高压气密性试验"
            />
            <el-option
              label="极限爆破强度试验"
              value="极限爆破强度试验"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="目标压力 (MPa)"
              required
            >
              <el-input-number
                v-model="pressureForm.target_pressure_mpa"
                :min="1"
                :max="400"
                :precision="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="实测峰值 (MPa)"
              required
            >
              <el-input-number
                v-model="pressureForm.actual_max_pressure"
                :min="1"
                :max="450"
                :precision="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="保压时长 (秒)">
              <el-input-number
                v-model="pressureForm.hold_time_seconds"
                :min="60"
                :step="60"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="实测降压 (MPa)">
              <el-input-number
                v-model="pressureForm.actual_drop_mpa"
                :min="0"
                :max="10"
                :precision="2"
                :step="0.05"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="终检验收人">
          <el-input
            v-model="pressureForm.inspector_name"
            placeholder="质保检验负责人"
          />
        </el-form-item>
        <el-form-item label="出厂评语">
          <el-input
            v-model="pressureForm.notes"
            placeholder="全压保压无滴漏与结构变形，符合出厂技术协议要求"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="pressureDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="pressureSubmitting"
          @click="submitPressureTest"
        >
          生成出厂合格证
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 4: 编制包装发运单 -->
    <el-dialog
      v-model="shippingDialogVisible"
      title="编制包装发运单 (装箱清单 Packing List)"
      width="640px"
      destroy-on-close
    >
      <el-form
        :model="shippingForm"
        label-width="120px"
      >
        <el-form-item label="所属作业号">
          <el-input
            :value="chainData?.job_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="订货客户"
          required
        >
          <el-input v-model="shippingForm.customer_name" />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="收货联系人">
              <el-input
                v-model="shippingForm.contact_person"
                placeholder="如：李科长"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input
                v-model="shippingForm.contact_phone"
                placeholder="手机号/座机"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="发货目的地址">
          <el-input
            v-model="shippingForm.shipping_address"
            placeholder="客户指定工厂/收货站地址"
          />
        </el-form-item>
        <el-form-item label="承运物流/车牌">
          <el-input
            v-model="shippingForm.carrier_name"
            placeholder="如：德邦物流 / 专车车牌号"
          />
        </el-form-item>
        <el-form-item label="货运单号">
          <el-input
            v-model="shippingForm.tracking_no"
            placeholder="物流单号"
          />
        </el-form-item>
        <el-form-item label="装箱备注">
          <el-input
            v-model="shippingForm.notes"
            placeholder="防震木箱加固，随带合格证书及管路配件袋"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="shippingDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="shippingSubmitting"
          @click="submitCreateShipping"
        >
          保存发货单
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 5: 质检放行并确认发货出库 -->
    <el-dialog
      v-model="confirmShipDialogVisible"
      title="质检出厂放行并确认发货出库"
      width="540px"
      destroy-on-close
    >
      <el-form
        :model="confirmShipForm"
        label-width="120px"
      >
        <el-form-item label="发运单号">
          <el-input
            :value="currentShipOrder?.shipping_no"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="承运公司/车牌"
          required
        >
          <el-input
            v-model="confirmShipForm.carrier_name"
            placeholder="承运单位"
          />
        </el-form-item>
        <el-form-item
          label="物流运单号"
          required
        >
          <el-input
            v-model="confirmShipForm.tracking_no"
            placeholder="运单号"
          />
        </el-form-item>
        <el-form-item label="随车司机电话">
          <el-input
            v-model="confirmShipForm.driver_phone"
            placeholder="司机电话"
          />
        </el-form-item>
        <el-form-item label="预计到达日期">
          <el-date-picker
            v-model="confirmShipForm.estimated_arrival_date"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择预计送达日期"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="放行出库说明">
          <el-input
            v-model="confirmShipForm.notes"
            placeholder="外包装完好，雨布覆盖扎牢，准予出厂放行！"
          />
        </el-form-item>
      </el-form>
      <div style="font-size: 12px; color: #e6a23c; margin-bottom: 12px; padding: 0 10px;">
        💡 确认出库后系统将：自动扣减库存移动凭证 ➔ 推进订单与项目状态至 DELIVERED ➔ 向销售总监与经办人员推送钉钉发货通知！
      </div>
      <template #footer>
        <el-button @click="confirmShipDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="confirmShipSubmitting"
          @click="submitConfirmShip"
        >
          出厂放行出库
        </el-button>
      </template>
    </el-dialog>

    <!-- 在线免 CAD 轻量查图弹窗 (PDF / 3D) -->
    <el-dialog
      v-model="previewDialogVisible"
      :title="currentPreviewTitle"
      width="80%"
      destroy-on-close
    >
      <div style="height: 65vh; display: flex; justify-content: center; align-items: center; background: #0f172a; border-radius: 6px; overflow: hidden;">
        <iframe
          v-if="currentPreviewUrl && (currentPreviewUrl.endsWith('.pdf') || currentPreviewUrl.includes('/preview/'))"
          :src="currentPreviewUrl"
          style="width: 100%; height: 100%; border: none;"
        />
        <div
          v-else
          style="color: #fff; text-align: center; padding: 20px;"
        >
          <p style="font-size: 16px; margin-bottom: 12px;">
            受控工程图样 / 伴生轻量模型预览
          </p>
          <el-button
            type="primary"
            size="default"
            tag="a"
            :href="currentPreviewUrl"
            target="_blank"
          >
            在新标签页中打开图样文件
          </el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import GanttChart from '@/components/GanttChart.vue'
import {
  Calendar,
  Share,
  Search,
  Document,
  Files,
  Operation,
  List,
  CircleCheck,
  Promotion,
  Tools,
  Van
} from '@element-plus/icons-vue'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const inputJobNo = ref('')
const loading = ref(false)
const chainData = ref<any>(null)
const showGantt = ref(true)
const ganttData = ref<any>(null)
const ganttLoading = ref(false)

const fetchGantt = async (jobNo: string) => {
  ganttLoading.value = true
  try {
    const res: any = await api.get(`/erp/jobs/${jobNo}/gantt`)
    ganttData.value = res || null
  } catch (e) {
    console.error('加载项目甘特图失败', e)
    ganttData.value = null
  } finally {
    ganttLoading.value = false
  }
}

const handleGanttTaskClick = (task: any) => {
  ElMessage.info(`已定位至阶段 P${task.stage_no}: ${task.name}`)
  const el = document.getElementById(`stage-anchor-${task.stage_no}`)
  if (el) {
    el.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }
}

const previewDialogVisible = ref(false)
const currentPreviewUrl = ref('')
const currentPreviewTitle = ref('')

const previewDrawing = (url: string, title?: string) => {
  if (!url) {
    ElMessage.warning('暂无图样预览文件')
    return
  }
  currentPreviewUrl.value = url
  currentPreviewTitle.value = title ? `受控图样在线查阅: [${title}]` : '受控图样在线查阅'
  previewDialogVisible.value = true
}

const goToTechNotice = (jobNo: string) => {
  if (!jobNo) return
  router.push({
    path: '/plm/tech-notice',
    query: { job_no: jobNo }
  })
}

const goToTechNoticeCreate = (jobNo: string) => {
  if (!jobNo) return
  router.push({
    path: '/plm/tech-notice',
    query: { job_no: jobNo, action: 'create' }
  })
}

const handleSearch = async () => {
  if (!inputJobNo.value.trim()) {
    ElMessage.warning('请输入需要查询的非标作业号')
    return
  }

  loading.value = true
  try {
    const res: any = await api.get(`/erp/jobs/${inputJobNo.value.trim()}/chain`)
    chainData.value = res
    fetchGantt(inputJobNo.value.trim())
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '未找到该作业号全链档案')
    chainData.value = null
  } finally {
    loading.value = false
  }
}

const searchWithJob = (jobNo: string) => {
  inputJobNo.value = jobNo
  handleSearch()
}

// ---------------- 联机调试单交互 ----------------
const commDialogVisible = ref(false)
const commSubmitting = ref(false)
const commForm = reactive({
  title: '',
  mech_engineer_name: '陈建',
  elec_engineer_name: '邱富彬',
  notes: ''
})

const openCreateCommDialog = () => {
  commForm.title = `【${chainData.value?.job_no}】成套装备机电联合试车与安全联锁调试`
  commForm.notes = '试验台就绪，动力电源与通水管路已连接，进入联机调试'
  commDialogVisible.value = true
}

const submitCreateComm = async () => {
  if (!commForm.title) {
    ElMessage.warning('请输入调试主题')
    return
  }
  commSubmitting.value = true
  try {
    await api.post('/mes/commissioning', {
      job_no: chainData.value?.job_no,
      project_id: chainData.value?.project_id,
      title: commForm.title,
      mech_engineer_name: commForm.mech_engineer_name,
      elec_engineer_name: commForm.elec_engineer_name,
      notes: commForm.notes
    })
    ElMessage.success('机电协同联机调试单发起成功')
    commDialogVisible.value = false
    handleSearch()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '发起失败')
  } finally {
    commSubmitting.value = false
  }
}

// ---------------- 机电工程师双签交互 ----------------
const signDialogVisible = ref(false)
const signSubmitting = ref(false)
const signType = ref<'MECH' | 'ELEC'>('MECH')
const currentSignComm = ref<any>(null)
const signForm = reactive({
  status: 'PASS',
  notes: ''
})

const openSignDialog = (comm: any, type: 'MECH' | 'ELEC') => {
  currentSignComm.value = comm
  signType.value = type
  signForm.status = 'PASS'
  signForm.notes = type === 'MECH'
    ? '主轴对中同轴度0.028mm，空载连续运转40分钟轴承温升24℃，机械运行平稳合格'
    : '工业以太网心跳实时无丢包，急停拍下0.05秒全动力切断安全自锁，自动化控制合格'
  signDialogVisible.value = true
}

const submitSign = async () => {
  if (!currentSignComm.value) return
  signSubmitting.value = true
  try {
    if (signType.value === 'MECH') {
      await api.post(`/mes/commissioning/${currentSignComm.value.id}/sign-mech`, {
        mech_status: signForm.status,
        mech_notes: signForm.notes
      })
      ElMessage.success('机械工程师调试结论签署成功')
    } else {
      await api.post(`/mes/commissioning/${currentSignComm.value.id}/sign-elec`, {
        elec_status: signForm.status,
        elec_notes: signForm.notes
      })
      ElMessage.success('自动化工程师调试结论签署成功')
    }
    signDialogVisible.value = false
    handleSearch()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '签署失败')
  } finally {
    signSubmitting.value = false
  }
}

// ---------------- 打压检测合格证录入交互 ----------------
const pressureDialogVisible = ref(false)
const pressureSubmitting = ref(false)
const pressureForm = reactive({
  sn_code: '',
  test_type: '超高压水压保压终检',
  target_pressure_mpa: 60.0,
  actual_max_pressure: 60.5,
  hold_time_seconds: 600,
  allow_drop_mpa: 0.5,
  actual_drop_mpa: 0.1,
  inspector_name: '李质保部长',
  notes: '全压保压10分钟无滴漏与微渗，结构密封完好，合格出厂'
})

const openPressureDialog = () => {
  pressureForm.sn_code = `SN-${chainData.value?.job_no}-01`
  pressureDialogVisible.value = true
}

const submitPressureTest = async () => {
  if (!pressureForm.sn_code) {
    ElMessage.warning('请输入工件/机台SN码')
    return
  }
  pressureSubmitting.value = true
  try {
    await api.post('/pressure-tests', {
      job_no: chainData.value?.job_no,
      project_id: chainData.value?.project_id,
      stage: 'FINAL_ACCEPTANCE',
      sn_code: pressureForm.sn_code,
      test_type: pressureForm.test_type,
      target_pressure_mpa: pressureForm.target_pressure_mpa,
      actual_max_pressure: pressureForm.actual_max_pressure,
      hold_time_seconds: pressureForm.hold_time_seconds,
      allow_drop_mpa: pressureForm.allow_drop_mpa,
      actual_drop_mpa: pressureForm.actual_drop_mpa,
      inspector_name: pressureForm.inspector_name,
      notes: pressureForm.notes,
      curve_data: [
        { t: 0, p: 0 },
        { t: 120, p: 30.0 },
        { t: 300, p: pressureForm.actual_max_pressure },
        { t: 600, p: Number((pressureForm.actual_max_pressure - pressureForm.actual_drop_mpa).toFixed(2)) }
      ]
    })
    ElMessage.success('高压保压检测记录已保存，合格证编号已生成')
    pressureDialogVisible.value = false
    handleSearch()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '录入失败')
  } finally {
    pressureSubmitting.value = false
  }
}

// ---------------- 包装发运单交互 ----------------
const shippingDialogVisible = ref(false)
const shippingSubmitting = ref(false)
const shippingForm = reactive({
  customer_name: '',
  contact_person: '',
  contact_phone: '',
  shipping_address: '',
  carrier_name: '德邦精准卡航',
  tracking_no: '',
  notes: '精密防震木箱包装，随带全套出厂文件袋'
})

const openCreateShippingDialog = () => {
  shippingForm.customer_name = chainData.value?.customer_name || ''
  shippingForm.contact_person = '刘主任'
  shippingForm.contact_phone = '13800138000'
  shippingForm.shipping_address = '客户指定现场收货仓'
  shippingForm.carrier_name = '德邦精准卡航'
  shippingForm.tracking_no = `DPK-${chainData.value?.job_no}-888`
  shippingDialogVisible.value = true
}

const submitCreateShipping = async () => {
  shippingSubmitting.value = true
  try {
    await api.post('/erp/shipping', {
      job_no: chainData.value?.job_no,
      order_id: chainData.value?.order_info?.order_id,
      project_id: chainData.value?.project_id,
      customer_name: shippingForm.customer_name,
      contact_person: shippingForm.contact_person,
      contact_phone: shippingForm.contact_phone,
      shipping_address: shippingForm.shipping_address,
      carrier_name: shippingForm.carrier_name,
      tracking_no: shippingForm.tracking_no,
      notes: shippingForm.notes
    })
    ElMessage.success('出厂包装发运单已建立')
    shippingDialogVisible.value = false
    handleSearch()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '创建失败')
  } finally {
    shippingSubmitting.value = false
  }
}

// ---------------- 质检放行出库交互 ----------------
const confirmShipDialogVisible = ref(false)
const confirmShipSubmitting = ref(false)
const currentShipOrder = ref<any>(null)
const confirmShipForm = reactive({
  carrier_name: '',
  tracking_no: '',
  driver_phone: '13911112222',
  estimated_arrival_date: '',
  notes: '出厂封箱完好，装车绑扎牢固，准予放行'
})

const openConfirmShipDialog = (ship: any) => {
  currentShipOrder.value = ship
  confirmShipForm.carrier_name = ship.carrier_name || '德邦精准卡航'
  confirmShipForm.tracking_no = ship.tracking_no || `DPK-${chainData.value?.job_no}-888`
  const today = new Date()
  today.setDate(today.getDate() + 3)
  confirmShipForm.estimated_arrival_date = today.toISOString().split('T')[0]
  confirmShipDialogVisible.value = true
}

const submitConfirmShip = async () => {
  if (!currentShipOrder.value) return
  if (!confirmShipForm.carrier_name || !confirmShipForm.tracking_no) {
    ElMessage.warning('请补充承运单位与运单号')
    return
  }
  confirmShipSubmitting.value = true
  try {
    await api.post(`/erp/shipping/${currentShipOrder.value.id}/confirm`, {
      carrier_name: confirmShipForm.carrier_name,
      tracking_no: confirmShipForm.tracking_no,
      driver_phone: confirmShipForm.driver_phone,
      estimated_arrival_date: confirmShipForm.estimated_arrival_date,
      notes: confirmShipForm.notes
    })
    ElMessage.success('质检放行出库成功！库存已扣减，订单推进至 DELIVERED')
    confirmShipDialogVisible.value = false
    handleSearch()
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '出库失败')
  } finally {
    confirmShipSubmitting.value = false
  }
}

onMounted(() => {
  const paramNo = (route.params.jobNo as string) || (route.query.job_no as string)
  if (paramNo) {
    inputJobNo.value = paramNo
    handleSearch()
  } else {
    // 默认展示示范作业号 T26012
    inputJobNo.value = 'T26012'
    handleSearch()
  }
})
</script>

<style scoped>
.job-chain-page {
  padding: 16px;
}
.search-card {
  margin-bottom: 16px;
}
.search-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}
.title-section h2 {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  display: flex;
  align-items: center;
  gap: 8px;
  color: #1e293b;
}
.subtitle {
  margin: 6px 0 0 0;
  font-size: 13px;
  color: #64748b;
}
.input-section {
  display: flex;
  gap: 10px;
}
.job-overview-bar {
  margin-bottom: 20px;
}
.info-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px 18px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.info-label {
  font-size: 12px;
  color: #94a3b8;
}
.info-value {
  font-size: 16px;
  font-weight: 600;
  color: #1e293b;
}
.info-value.highlight {
  color: #e6a23c;
  font-size: 18px;
  letter-spacing: 0.5px;
}
.chain-content {
  background: #ffffff;
  padding: 24px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
}
.chain-timeline {
  padding: 10px 10px 10px 0;
}
.node-card {
  margin-top: 8px;
}
.node-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.node-title {
  font-weight: 600;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 6px;
}
.sub-table-title {
  font-size: 12px;
  color: #64748b;
  font-weight: 500;
}
.tech-notice-group-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 12px;
}
.tn-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.tn-title-badge {
  display: flex;
  align-items: center;
  gap: 8px;
}
.tn-no {
  font-family: monospace;
  font-weight: 700;
  color: #0284c7;
  font-size: 14px;
}
.tn-title-text {
  font-weight: 600;
  color: #1e293b;
  font-size: 13px;
}
.tn-meta-badges {
  display: flex;
  align-items: center;
  gap: 10px;
}
.tn-designer {
  font-size: 12px;
  color: #64748b;
}
.comm-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 14px;
}
.comm-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.comm-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.comm-no {
  font-family: monospace;
  font-weight: 700;
  color: #d97706;
  font-size: 14px;
}
.comm-title {
  font-weight: 600;
  color: #1e293b;
  font-size: 13px;
}
.sign-card {
  border-radius: 6px;
  padding: 12px;
  border: 1px solid #e2e8f0;
}
.mech-card {
  background: #f0f9ff;
  border-color: #bae6fd;
}
.elec-card {
  background: #f0fdf4;
  border-color: #bbf7d0;
}
.sign-card-title {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 13px;
  margin-bottom: 8px;
}
.sign-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #64748b;
  margin-bottom: 6px;
}
.sign-notes {
  font-size: 12px;
  color: #334155;
  background: #ffffff;
  padding: 6px 10px;
  border-radius: 4px;
  border: 1px dashed #cbd5e1;
}
.ship-box {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 14px;
  margin-bottom: 14px;
}
.ship-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.ship-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.ship-no {
  font-family: monospace;
  font-weight: 700;
  color: #0284c7;
  font-size: 14px;
}
.empty-card {
  padding: 60px 0;
}
.demo-hints {
  font-size: 13px;
  color: #94a3b8;
  margin-top: 10px;
}
</style>
