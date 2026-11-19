<template>
  <div class="vehicle-mgmt-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <!-- 1. 顶部宏观统计 KPI 栏 -->
      <el-row
        :gutter="12"
        class="kpi-row"
      >
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card blue">
            <div class="kpi-label">
              公司现有车辆
            </div>
            <div class="kpi-value">
              {{ summary.total_vehicles }} <span class="unit">辆</span>
            </div>
            <div class="kpi-sub">
              货{{ summary.truck_count }} · 小{{ summary.car_count }}
            </div>
          </div>
        </el-col>
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card green">
            <div class="kpi-label">
              在库空闲待命
            </div>
            <div class="kpi-value text-success">
              {{ summary.available_count }} <span class="unit">辆</span>
            </div>
            <div class="kpi-sub">
              可随时派单出车
            </div>
          </div>
        </el-col>
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card orange">
            <div class="kpi-label">
              已派车 / 外出
            </div>
            <div class="kpi-value text-warning">
              {{ summary.busy_count }} <span class="unit">辆</span>
            </div>
            <div class="kpi-sub">
              执行或待门卫放行
            </div>
          </div>
        </el-col>
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card indigo">
            <div class="kpi-label">
              流转中申请单
            </div>
            <div class="kpi-value">
              {{ summary.in_progress_applies }} <span class="unit">单</span>
            </div>
            <div class="kpi-sub">
              审批与出车闭环中
            </div>
          </div>
        </el-col>
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card red">
            <div class="kpi-label">
              待门卫核签
            </div>
            <div class="kpi-value text-danger">
              {{ summary.pending_guard_count }} <span class="unit">单</span>
            </div>
            <div class="kpi-sub">
              单独用车出入登记
            </div>
          </div>
        </el-col>
        <el-col
          :xs="8"
          :sm="8"
          :md="4"
        >
          <div class="kpi-card slate">
            <div class="kpi-label">
              下一接续单号
            </div>
            <div class="kpi-value mono">
              {{ summary.next_apply_no || 'CG202611845' }}
            </div>
            <div class="kpi-sub">
              累计 {{ summary.total_applies }} 条
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 2. 六辆车实时态势卡片栏 (3 货车 + 3 小车) -->
      <div class="fleet-strip">
        <div class="strip-header">
          <span class="strip-title">
            <el-icon><Van /></el-icon> 车队实时态势（3 辆货车 + 3 辆小车）
          </span>
          <span
            v-if="!isMobile"
            class="strip-tip"
          >支持随时补充车牌号；派车与门卫核签将自动联动更新车辆状态</span>
        </div>
        <el-row :gutter="10">
          <el-col
            v-for="v in fleetList"
            :key="v.id"
            :xs="12"
            :sm="12"
            :md="8"
            :lg="4"
          >
            <div
              class="fleet-card"
              :class="'status-' + v.current_status.toLowerCase()"
            >
              <div class="fc-top">
                <el-tag
                  size="small"
                  :type="v.vehicle_category === 'TRUCK' ? 'warning' : 'primary'"
                  effect="dark"
                >
                  {{ v.vehicle_category === 'TRUCK' ? '货车' : '小车' }}
                </el-tag>
                <el-tag
                  size="small"
                  :type="vehicleStatusTagType(v.current_status)"
                >
                  {{ vehicleStatusLabel(v.current_status) }}
                </el-tag>
              </div>
              <div class="fc-name">
                {{ v.vehicle_name }}
              </div>
              <div class="fc-plate">
                <span v-if="v.plate_no">车牌：<b>{{ v.plate_no }}</b></span>
                <el-button
                  v-else
                  v-permission="['erp:vehicle:manage']"
                  type="primary"
                  link
                  size="small"
                  @click="openEditVehicleDialog(v)"
                >
                  + 补充车牌号
                </el-button>
              </div>
              <div class="fc-meta">
                <span>默认司机：{{ v.default_driver_name || '未指定' }}</span>
                <span
                  v-if="v.exempt_guard_explain"
                  class="exempt-tag"
                >免填未归说明</span>
              </div>
              <div
                v-if="v.active_apply"
                class="fc-active"
                @click="openDetailDrawer(v.active_apply.id)"
              >
                <div>当前：{{ v.active_apply.applicant_name }} ({{ v.active_apply.apply_no }})</div>
                <div class="fc-dest">
                  往：{{ v.active_apply.destination || '见详情' }}
                </div>
              </div>
              <div class="fc-actions">
                <el-button
                  v-permission="['erp:vehicle:apply']"
                  type="primary"
                  link
                  size="small"
                  @click="openCreateDialog(v.vehicle_type_label)"
                >
                  申请此车型
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:manage']"
                  type="info"
                  link
                  size="small"
                  @click="openEditVehicleDialog(v)"
                >
                  维护档案
                </el-button>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>

      <!-- 3. 主选项卡 -->
      <el-tabs
        v-model="activeTab"
        type="card"
        @tab-change="handleTabChange"
      >
        <!-- ==================== Tab 1: 用车申请与审批台账 ==================== -->
        <el-tab-pane
          label="用车申请与派车审批台账"
          name="applies"
        >
          <!-- PC 端搜索工具栏 -->
          <div
            v-if="!isMobile"
            class="action-bar"
          >
            <div class="left-filters">
              <el-input
                v-model="searchForm.keyword"
                placeholder="单号/标题/用车人/地点/司机/作业号"
                clearable
                style="width: 240px;"
                @keyup.enter="fetchApplies"
              />
              <el-select
                v-model="searchForm.status"
                placeholder="单据状态"
                clearable
                style="width: 120px;"
                @change="fetchApplies"
              >
                <el-option
                  label="进行中"
                  value="IN_PROGRESS"
                />
                <el-option
                  label="已生效"
                  value="EFFECTIVE"
                />
                <el-option
                  label="草稿"
                  value="DRAFT"
                />
                <el-option
                  label="已驳回"
                  value="REJECTED"
                />
                <el-option
                  label="已取消"
                  value="CANCELLED"
                />
              </el-select>
              <el-select
                v-model="searchForm.current_node"
                placeholder="当前节点"
                clearable
                style="width: 140px;"
                @change="fetchApplies"
              >
                <el-option
                  label="申请部门主管"
                  value="DEPT_APPROVAL"
                />
                <el-option
                  label="党政办-小车"
                  value="PARTY_OFFICE"
                />
                <el-option
                  label="物保部派车"
                  value="LOGISTICS_DISPATCH"
                />
                <el-option
                  label="门卫核签"
                  value="GUARD_CHECK"
                />
                <el-option
                  label="特殊情况说明"
                  value="SPECIAL_EXPLAIN"
                />
                <el-option
                  label="已办结"
                  value="COMPLETED"
                />
              </el-select>
              <el-select
                v-model="searchForm.requested_car_type"
                placeholder="拟申请车型"
                clearable
                style="width: 130px;"
                @change="fetchApplies"
              >
                <el-option
                  v-for="ct in CAR_TYPE_OPTIONS"
                  :key="ct"
                  :label="ct"
                  :value="ct"
                />
              </el-select>
              <el-select
                v-model="searchForm.apply_reason"
                placeholder="用车事由"
                clearable
                style="width: 120px;"
                @change="fetchApplies"
              >
                <el-option
                  v-for="rs in REASON_OPTIONS"
                  :key="rs"
                  :label="rs"
                  :value="rs"
                />
              </el-select>
              <el-button
                type="primary"
                @click="fetchApplies"
              >
                <el-icon><Search /></el-icon> 查询
              </el-button>
            </div>

            <div class="right-actions">
              <el-button
                v-permission="['erp:vehicle:apply']"
                type="success"
                @click="openCreateDialog()"
              >
                <el-icon><Plus /></el-icon> 发起用车申请
              </el-button>
              <el-button
                v-permission="['erp:vehicle:manage']"
                type="warning"
                plain
                @click="openImportDialog"
              >
                <el-icon><Upload /></el-icon> 导入氚云历史数据
              </el-button>
              <el-button
                plain
                @click="handleExportCsv"
              >
                <el-icon><Download /></el-icon> 导出台账 CSV
              </el-button>
            </div>
          </div>

          <!-- PC 端 18 列完整数据表格 -->
          <el-table
            v-if="!isMobile"
            v-loading="loadingApplies"
            :data="applyList"
            border
            stripe
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              prop="apply_no"
              label="申请单号"
              width="125"
              fixed="left"
            >
              <template #default="{ row }">
                <el-link
                  type="primary"
                  :underline="false"
                  @click="openDetailDrawer(row.id)"
                >
                  <b>{{ row.apply_no }}</b>
                </el-link>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="单据状态"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="applyStatusTagType(row.status)"
                >
                  {{ applyStatusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="current_node"
              label="当前节点"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  effect="plain"
                  :type="row.current_node === 'COMPLETED' ? 'success' : 'warning'"
                >
                  {{ NODE_LABELS[row.current_node] || row.current_node }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="data_title"
              label="数据标题"
              min-width="220"
              show-overflow-tooltip
            />
            <el-table-column
              prop="applicant_name"
              label="用车人"
              width="85"
            />
            <el-table-column
              prop="department_name"
              label="用车部门"
              width="110"
              show-overflow-tooltip
            />
            <el-table-column
              prop="planned_start_time"
              label="计划用车时间"
              width="145"
            />
            <el-table-column
              prop="passenger_count"
              label="用车人数"
              width="85"
              align="center"
            />
            <el-table-column
              prop="trip_type"
              label="行程类型"
              width="80"
              align="center"
            />
            <el-table-column
              prop="apply_reason"
              label="用车事由"
              width="95"
            />
            <el-table-column
              prop="detailed_address"
              label="详细地址"
              min-width="150"
              show-overflow-tooltip
            />
            <el-table-column
              prop="driver_name"
              label="驾驶员"
              width="85"
            >
              <template #default="{ row }">
                {{ row.driver_name || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="vehicle_name"
              label="车辆"
              width="105"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.vehicle_name"
                  size="small"
                  type="info"
                >
                  {{ row.vehicle_name }}
                </el-tag>
                <span
                  v-else
                  class="text-muted"
                >{{ row.requested_car_type }} (待派)</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="dispatch_mode"
              label="车辆调配"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                {{ row.dispatch_mode || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="actual_out_time"
              label="车辆外出时间"
              width="145"
            >
              <template #default="{ row }">
                <span v-if="row.actual_out_time">{{ row.actual_out_time }}</span>
                <el-tag
                  v-else-if="row.no_out_record"
                  size="small"
                  type="info"
                >
                  {{ row.no_out_record }}
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="actual_return_time"
              label="车辆返回时间"
              width="145"
            >
              <template #default="{ row }">
                <span v-if="row.actual_return_time">{{ row.actual_return_time }}</span>
                <el-tag
                  v-else-if="row.no_return_record"
                  size="small"
                  type="warning"
                >
                  {{ row.no_return_record }}
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="temp_situation"
              label="临时情况"
              width="125"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.temp_situation"
                  size="small"
                  type="danger"
                >
                  {{ row.temp_situation }}
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="job_no"
              label="关联作业号"
              width="100"
            >
              <template #default="{ row }">
                {{ row.job_no || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="140"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="openDetailDrawer(row.id)"
                >
                  {{ row.status === 'IN_PROGRESS' ? '查看/办理' : '详情' }}
                </el-button>
                <el-button
                  v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                  v-permission="['erp:vehicle:apply']"
                  type="success"
                  link
                  size="small"
                  @click="handleSubmitDraft(row)"
                >
                  提交
                </el-button>
                <el-button
                  v-if="row.status === 'IN_PROGRESS' || row.status === 'DRAFT'"
                  v-permission="['erp:vehicle:apply']"
                  type="danger"
                  link
                  size="small"
                  @click="handleCancelApply(row)"
                >
                  取消
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 手机端：钉钉氚云风格筛选胶囊 + 单据卡片流 -->
          <div
            v-else
            v-loading="loadingApplies"
            class="mobile-apply-view"
          >
            <div class="mobile-search-row">
              <el-input
                v-model="searchForm.keyword"
                placeholder="搜单号 / 用车人 / 地点 / 司机"
                clearable
                prefix-icon="Search"
                @keyup.enter="fetchApplies"
                @clear="fetchApplies"
              />
              <el-button
                type="primary"
                @click="fetchApplies"
              >
                搜索
              </el-button>
            </div>

            <div class="mobile-pill-bar">
              <el-tag
                v-for="pill in MOBILE_FILTER_PILLS"
                :key="pill.key"
                :effect="mobileFilterPill === pill.key ? 'dark' : 'plain'"
                :type="mobileFilterPill === pill.key ? 'primary' : 'info'"
                round
                class="filter-pill"
                @click="selectMobilePill(pill.key)"
              >
                {{ pill.label }}
              </el-tag>
            </div>

            <el-empty
              v-if="applyList.length === 0"
              description="暂无符合条件的用车单据"
            />

            <div
              v-for="row in applyList"
              :key="'m-apply-' + row.id"
              class="mobile-doc-card"
              @click="openDetailDrawer(row.id)"
            >
              <div class="mdc-header">
                <span class="mdc-no">{{ row.apply_no }}</span>
                <div class="mdc-tags">
                  <el-tag
                    size="small"
                    :type="applyStatusTagType(row.status)"
                  >
                    {{ applyStatusLabel(row.status) }}
                  </el-tag>
                  <el-tag
                    size="small"
                    effect="plain"
                    :type="row.current_node === 'COMPLETED' ? 'success' : 'warning'"
                  >
                    {{ NODE_LABELS[row.current_node] || row.current_node }}
                  </el-tag>
                </div>
              </div>

              <div class="mdc-title">
                {{ row.data_title }}
              </div>

              <div class="mdc-grid">
                <div><span>用车人：</span><b>{{ row.applicant_name }}</b> ({{ row.department_name || '-' }})</div>
                <div><span>事由人数：</span>{{ row.apply_reason }} · {{ row.passenger_count }} ({{ row.trip_type }})</div>
                <div><span>车型车辆：</span><b>{{ row.vehicle_name || `${row.requested_car_type} (待派)` }}</b></div>
                <div><span>驾驶员：</span>{{ row.driver_name || '待指派' }} {{ row.dispatch_mode ? `· ${row.dispatch_mode}` : '' }}</div>
                <div class="mdc-full">
                  <span>目的地：</span>{{ row.destination_region || '' }} {{ row.detailed_address || '-' }}
                </div>
                <div class="mdc-full">
                  <span>计划时间：</span>{{ row.planned_start_time }}
                </div>
                <div
                  v-if="row.actual_out_time || row.no_out_record || row.actual_return_time || row.no_return_record"
                  class="mdc-full"
                >
                  <span>门卫核签：</span>
                  外出 {{ row.actual_out_time || row.no_out_record || '-' }} ／ 返回 {{ row.actual_return_time || row.no_return_record || '-' }}
                </div>
              </div>

              <div
                class="mdc-footer"
                @click.stop
              >
                <el-button
                  type="primary"
                  size="small"
                  @click="openDetailDrawer(row.id)"
                >
                  {{ row.status === 'IN_PROGRESS' ? '办理 / 审批' : '查看详情' }}
                </el-button>
                <el-button
                  v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
                  v-permission="['erp:vehicle:apply']"
                  type="success"
                  size="small"
                  plain
                  @click="handleSubmitDraft(row)"
                >
                  提交审批
                </el-button>
                <el-button
                  v-if="row.status === 'IN_PROGRESS' || row.status === 'DRAFT'"
                  v-permission="['erp:vehicle:apply']"
                  type="danger"
                  size="small"
                  plain
                  @click="handleCancelApply(row)"
                >
                  取消
                </el-button>
              </div>
            </div>
          </div>

          <div class="pagination-wrap">
            <el-pagination
              v-model:current-page="pagination.page"
              v-model:page-size="pagination.size"
              :total="pagination.total"
              :page-sizes="[20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchApplies"
              @current-change="fetchApplies"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 2: 门卫室快捷核签工作台 ==================== -->
        <el-tab-pane
          name="guard"
        >
          <template #label>
            <span>
              门卫室快捷核签台
              <el-badge
                v-if="guardApplies.length > 0"
                :value="guardApplies.length"
                class="tab-badge"
              />
            </span>
          </template>
          <div class="guard-tip-bar">
            <el-alert
              title="门卫核签说明：单独用车派单完成后自动流转至门卫核签台。保卫人员可一键登记车辆外出时间、返回时间；若未出行或当日未返回，可快捷标记（除【理想-ONE】外，标记无外出/无返回后自动转物保部唐波填写特殊情况说明）。"
              type="info"
              show-icon
              :closable="false"
            />
          </div>

          <el-table
            v-if="!isMobile"
            v-loading="loadingGuard"
            :data="guardApplies"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="apply_no"
              label="申请单号"
              width="125"
            />
            <el-table-column
              prop="vehicle_name"
              label="放行车辆"
              width="115"
            >
              <template #default="{ row }">
                <el-tag type="primary">
                  {{ row.vehicle_name }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="driver_name"
              label="驾驶员"
              width="95"
            />
            <el-table-column
              prop="applicant_name"
              label="用车人"
              width="95"
            />
            <el-table-column
              prop="planned_start_time"
              label="计划出发时间"
              width="150"
            />
            <el-table-column
              prop="detailed_address"
              label="目的地/详细地址"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="actual_out_time"
              label="外出登记"
              width="155"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.actual_out_time"
                  type="success"
                >
                  {{ row.actual_out_time }}
                </el-tag>
                <span
                  v-else
                  class="text-muted"
                >待出厂登记</span>
              </template>
            </el-table-column>
            <el-table-column
              label="门卫快捷操作"
              width="380"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="primary"
                  size="small"
                  @click="quickGuardAction(row, 'OUT')"
                >
                  登记出厂外出
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:guard']"
                  type="success"
                  size="small"
                  @click="quickGuardAction(row, 'RETURN')"
                >
                  登记回厂返回
                </el-button>
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  size="small"
                  @click="quickGuardAction(row, 'NO_OUT')"
                >
                  未出发
                </el-button>
                <el-button
                  v-if="row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  size="small"
                  @click="quickGuardAction(row, 'NO_RETURN')"
                >
                  当日未归
                </el-button>
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="danger"
                  plain
                  size="small"
                  @click="quickGuardAction(row, 'TEMP_CANCEL')"
                >
                  未按计划出行
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 手机端门卫核签大按钮卡片列表 -->
          <div
            v-else
            v-loading="loadingGuard"
            class="mobile-guard-list"
          >
            <el-empty
              v-if="guardApplies.length === 0"
              description="暂无待门卫核签车辆"
            />
            <div
              v-for="row in guardApplies"
              :key="'mg-' + row.id"
              class="mobile-doc-card"
            >
              <div class="mdc-header">
                <span class="mdc-no">{{ row.apply_no }}</span>
                <el-tag type="primary">
                  {{ row.vehicle_name }}
                </el-tag>
              </div>
              <div class="mdc-grid">
                <div><span>驾驶员：</span><b>{{ row.driver_name || '-' }}</b></div>
                <div><span>用车人：</span>{{ row.applicant_name }}</div>
                <div class="mdc-full">
                  <span>计划出发：</span>{{ row.planned_start_time }}
                </div>
                <div class="mdc-full">
                  <span>目的地：</span>{{ row.detailed_address || row.destination_region || '-' }}
                </div>
                <div class="mdc-full">
                  <span>当前状态：</span>
                  <el-tag
                    v-if="row.actual_out_time"
                    size="small"
                    type="success"
                  >
                    已外出 ({{ row.actual_out_time }})
                  </el-tag>
                  <el-tag
                    v-else
                    size="small"
                    type="warning"
                  >
                    待出厂放行登记
                  </el-tag>
                </div>
              </div>
              <div class="mobile-guard-actions">
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="primary"
                  @click="quickGuardAction(row, 'OUT')"
                >
                  登记出厂外出
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:guard']"
                  type="success"
                  @click="quickGuardAction(row, 'RETURN')"
                >
                  登记回厂返回
                </el-button>
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  @click="quickGuardAction(row, 'NO_OUT')"
                >
                  未出发
                </el-button>
                <el-button
                  v-if="row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  @click="quickGuardAction(row, 'NO_RETURN')"
                >
                  当日未归
                </el-button>
                <el-button
                  v-if="!row.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="danger"
                  plain
                  @click="quickGuardAction(row, 'TEMP_CANCEL')"
                >
                  未按计划出行
                </el-button>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 3: 车辆档案与车牌维护 ==================== -->
        <el-tab-pane
          label="车辆档案与车牌管理"
          name="fleet"
        >
          <div class="action-bar">
            <span class="strip-tip">公司现有 3 辆货车（5吨/10吨/微货）与 3 辆小车（比亚迪-秦/理想-ONE/奥迪-A6L），可在此随时补充车牌号、保险及年检到期日。</span>
            <el-button
              v-permission="['erp:vehicle:manage']"
              type="primary"
              @click="openAddVehicleDialog"
            >
              <el-icon><Plus /></el-icon> 新增车辆
            </el-button>
          </div>
          <el-table
            v-if="!isMobile"
            :data="fleetList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              prop="vehicle_code"
              label="车辆编码"
              width="130"
            />
            <el-table-column
              prop="vehicle_name"
              label="车辆名称"
              width="130"
            />
            <el-table-column
              prop="plate_no"
              label="车牌号"
              width="130"
            >
              <template #default="{ row }">
                <b v-if="row.plate_no">{{ row.plate_no }}</b>
                <span
                  v-else
                  class="text-muted"
                >待补充</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="vehicle_category"
              label="车辆大类"
              width="95"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="row.vehicle_category === 'TRUCK' ? 'warning' : 'primary'">
                  {{ row.vehicle_category === 'TRUCK' ? '货车' : '小车' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="vehicle_type_label"
              label="对应申请车型"
              width="120"
            />
            <el-table-column
              prop="capacity_spec"
              label="载重/规格"
              width="150"
            />
            <el-table-column
              prop="default_driver_name"
              label="默认驾驶员"
              width="110"
            />
            <el-table-column
              prop="current_status"
              label="实时状态"
              width="115"
              align="center"
            >
              <template #default="{ row }">
                <el-tag :type="vehicleStatusTagType(row.current_status)">
                  {{ vehicleStatusLabel(row.current_status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="exempt_guard_explain"
              label="未归免填说明"
              width="115"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.exempt_guard_explain"
                  size="small"
                  type="success"
                >
                  是 (免填)
                </el-tag>
                <span v-else>否</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="insurance_expire_date"
              label="保险到期日"
              width="115"
            >
              <template #default="{ row }">
                {{ row.insurance_expire_date || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="inspection_expire_date"
              label="年检到期日"
              width="115"
            >
              <template #default="{ row }">
                {{ row.inspection_expire_date || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="notes"
              label="备注"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              label="操作"
              width="110"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  v-permission="['erp:vehicle:manage']"
                  type="primary"
                  link
                  size="small"
                  @click="openEditVehicleDialog(row)"
                >
                  编辑/补车牌
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 手机端车辆档案卡片列表 -->
          <div
            v-else
            class="mobile-fleet-list"
          >
            <div
              v-for="row in fleetList"
              :key="'mf-' + row.id"
              class="mobile-doc-card"
            >
              <div class="mdc-header">
                <span class="mdc-no">{{ row.vehicle_name }}</span>
                <div class="mdc-tags">
                  <el-tag
                    size="small"
                    :type="row.vehicle_category === 'TRUCK' ? 'warning' : 'primary'"
                  >
                    {{ row.vehicle_category === 'TRUCK' ? '货车' : '小车' }}
                  </el-tag>
                  <el-tag
                    size="small"
                    :type="vehicleStatusTagType(row.current_status)"
                  >
                    {{ vehicleStatusLabel(row.current_status) }}
                  </el-tag>
                </div>
              </div>
              <div class="mdc-grid">
                <div><span>车牌号：</span><b>{{ row.plate_no || '待补充' }}</b></div>
                <div><span>默认司机：</span>{{ row.default_driver_name || '-' }}</div>
                <div><span>规格：</span>{{ row.capacity_spec || '-' }}</div>
                <div><span>申请分类：</span>{{ row.vehicle_type_label }}</div>
                <div><span>保险到期：</span>{{ row.insurance_expire_date || '-' }}</div>
                <div><span>年检到期：</span>{{ row.inspection_expire_date || '-' }}</div>
                <div class="mdc-full">
                  <span>备注：</span>{{ row.notes || '-' }}
                </div>
              </div>
              <div class="mdc-footer">
                <el-button
                  v-permission="['erp:vehicle:manage']"
                  type="primary"
                  size="small"
                  @click="openEditVehicleDialog(row)"
                >
                  编辑 / 补充车牌号
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:apply']"
                  type="success"
                  size="small"
                  plain
                  @click="openCreateDialog(row.vehicle_type_label)"
                >
                  申请此车型
                </el-button>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 手机端底部悬浮【发起用车申请】主按钮 (对标钉钉氚云) -->
    <div
      v-if="isMobile && activeTab === 'applies'"
      v-permission="['erp:vehicle:apply']"
      class="mobile-fab-wrap"
    >
      <el-button
        type="primary"
        size="large"
        round
        class="mobile-fab-btn"
        @click="openCreateDialog()"
      >
        <el-icon><Plus /></el-icon> 发起用车申请
      </el-button>
    </div>

    <!-- ==================== 弹窗 1: 发起用车申请 (完全对标氚云动态显隐) ==================== -->
    <el-dialog
      v-model="createDialogVisible"
      :title="`发起用车申请（预计单号：${nextApplyNo}）`"
      :width="isMobile ? '95%' : '780px'"
      :top="isMobile ? '3vh' : '5vh'"
      destroy-on-close
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        :label-position="isMobile ? 'top' : 'right'"
        :label-width="isMobile ? 'auto' : '120px'"
      >
        <el-divider content-position="left">
          一、用车申请单基础信息
        </el-divider>
        <el-row :gutter="16">
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="用车人"
              required
            >
              <el-select
                v-model="createForm.applicant_id"
                filterable
                placeholder="请选择用车人"
                style="width: 100%;"
                @change="handleApplicantChange"
              >
                <el-option
                  v-for="u in userOptions"
                  :key="u.id"
                  :label="`${u.name} (${u.department || u.organize_name || '部门'})`"
                  :value="u.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="用车部门"
              required
            >
              <el-input
                v-model="createForm.department_name"
                placeholder="自动带出所属部门"
              />
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="用车人数"
              required
            >
              <el-select
                v-model="createForm.passenger_count"
                style="width: 100%;"
              >
                <el-option
                  v-for="cnt in PASSENGER_OPTIONS"
                  :key="cnt"
                  :label="cnt"
                  :value="cnt"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <!-- 氚云显隐规则：用车人数 == "1人" 时隐藏随车人员 -->
          <el-col
            v-if="createForm.passenger_count !== '1人'"
            :xs="24"
            :sm="12"
          >
            <el-form-item label="随车人员">
              <el-select
                v-model="createForm.companions"
                multiple
                filterable
                allow-create
                placeholder="若有随车同行人员请选择"
                style="width: 100%;"
              >
                <el-option
                  v-for="u in userOptions"
                  :key="u.id"
                  :label="u.name"
                  :value="u.name"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="用车事由"
              required
            >
              <el-select
                v-model="createForm.apply_reason"
                style="width: 100%;"
              >
                <el-option
                  v-for="rs in REASON_OPTIONS"
                  :key="rs"
                  :label="rs"
                  :value="rs"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <!-- 氚云显隐规则：用车事由 != "其它" 时隐藏其它事由 -->
          <el-col
            v-if="createForm.apply_reason === '其它'"
            :xs="24"
            :sm="12"
          >
            <el-form-item label="其它事由">
              <el-input
                v-model="createForm.other_reason"
                type="textarea"
                :rows="2"
                placeholder="用车事由选择“其它”时填写"
              />
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="行程类型"
              required
            >
              <el-radio-group v-model="createForm.trip_type">
                <el-radio label="单程">
                  单程
                </el-radio>
                <el-radio label="往返">
                  往返
                </el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="拟申请车型"
              required
            >
              <el-radio-group v-model="createForm.requested_car_type">
                <el-radio
                  v-for="ct in CAR_TYPE_OPTIONS"
                  :key="ct"
                  :label="ct"
                >
                  {{ ct }}
                </el-radio>
              </el-radio-group>
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="计划用车时间"
              required
            >
              <el-date-picker
                v-model="createForm.planned_start_time"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm"
                placeholder="选择计划出发时间"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <!-- 氚云显隐规则：行程类型 == "单程" 时隐藏计划返回时间 -->
          <el-col
            v-if="createForm.trip_type !== '单程'"
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="计划返回时间"
              required
            >
              <el-date-picker
                v-model="createForm.planned_return_time"
                type="datetime"
                value-format="YYYY-MM-DD HH:mm:ss"
                format="YYYY-MM-DD HH:mm"
                placeholder="选择计划返回时间"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item
              label="目的地(省-市-县)"
              required
            >
              <el-input
                v-model="createForm.destination_region"
                placeholder="如：四川省-成都市-龙泉驿区"
              />
            </el-form-item>
          </el-col>
          <el-col
            :xs="24"
            :sm="12"
          >
            <el-form-item label="关联非标作业号">
              <el-input
                v-model="createForm.job_no"
                placeholder="选填（如 T26012），便于成本归集"
              />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item
              label="详细地址"
              required
            >
              <el-input
                v-model="createForm.detailed_address"
                type="textarea"
                :rows="2"
                placeholder="请填写具体地址，如：单位名称"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">
          取消
        </el-button>
        <el-button
          :loading="submitLoading"
          @click="submitCreateApply(true)"
        >
          暂存草稿
        </el-button>
        <el-button
          type="primary"
          :loading="submitLoading"
          @click="submitCreateApply(false)"
        >
          立即提交审批
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 抽屉 2: 全流程详情与各节点审批办理 ==================== -->
    <el-drawer
      v-model="detailDrawerVisible"
      :title="activeApply ? `用车申请单：${activeApply.apply_no}（${NODE_LABELS[activeApply.current_node] || activeApply.current_node}）` : '单据详情'"
      :size="isMobile ? '100%' : '720px'"
      destroy-on-close
    >
      <div
        v-if="activeApply"
        class="detail-drawer-body"
      >
        <!-- 1. 流程进度步骤条 -->
        <el-steps
          :active="currentStepIndex"
          finish-status="success"
          :align-center="!isMobile"
          :simple="isMobile"
          class="flow-steps"
        >
          <el-step title="发起申请" />
          <el-step title="部门主管" />
          <el-step
            v-if="activeApply.requested_car_type === '小车'"
            title="党政办(汪胜)"
          />
          <el-step title="物保部派车(唐波)" />
          <el-step
            v-if="activeApply.dispatch_mode !== '合并用车'"
            title="门卫核签"
          />
          <el-step
            v-if="activeApply.current_node === 'SPECIAL_EXPLAIN' || activeApply.special_explanation"
            title="特殊情况说明"
          />
          <el-step title="流程办结" />
        </el-steps>

        <!-- 2. 节点办理操作区（根据当前节点动态呈现） -->
        <div
          v-if="activeApply.status === 'IN_PROGRESS'"
          class="node-action-card"
        >
          <!-- 节点2：申请部门主管 -->
          <template v-if="activeApply.current_node === 'DEPT_APPROVAL'">
            <div class="nac-title">
              当前办理节点：申请部门主管审批（必填部门意见与用车等级）
            </div>
            <el-form
              :model="deptForm"
              :label-position="isMobile ? 'top' : 'right'"
              :label-width="isMobile ? 'auto' : '110px'"
              size="default"
            >
              <el-form-item
                label="用车等级"
                required
              >
                <el-select
                  v-model="deptForm.urgency_level"
                  style="width: 100%;"
                >
                  <el-option
                    v-for="lv in URGENCY_OPTIONS"
                    :key="lv"
                    :label="lv"
                    :value="lv"
                  />
                </el-select>
              </el-form-item>
              <el-form-item
                label="用车部门意见"
                required
              >
                <el-input
                  v-model="deptForm.dept_opinion"
                  type="textarea"
                  :rows="2"
                  placeholder="请输入部门主管审批意见"
                />
              </el-form-item>
              <div class="nac-btns">
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="primary"
                  :loading="actionLoading"
                  @click="handleDeptApprove(true)"
                >
                  同意并流转 ({{ activeApply.requested_car_type === '小车' ? '转党政办' : '直转物保部' }})
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="danger"
                  plain
                  :loading="actionLoading"
                  @click="handleDeptApprove(false)"
                >
                  驳回申请
                </el-button>
              </div>
            </el-form>
          </template>

          <!-- 节点3：党政办-小车 (汪胜) -->
          <template v-else-if="activeApply.current_node === 'PARTY_OFFICE'">
            <div class="nac-title">
              当前办理节点：党政办-小车审核（汪胜）
            </div>
            <el-form
              :model="partyForm"
              :label-position="isMobile ? 'top' : 'right'"
              :label-width="isMobile ? 'auto' : '110px'"
            >
              <el-form-item
                label="党政办意见"
                required
              >
                <el-input
                  v-model="partyForm.party_office_opinion"
                  type="textarea"
                  :rows="2"
                  placeholder="请输入党政办审核意见"
                />
              </el-form-item>
              <div class="nac-btns">
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="primary"
                  :loading="actionLoading"
                  @click="handlePartyApprove(true)"
                >
                  同意转物保部派车
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="danger"
                  plain
                  :loading="actionLoading"
                  @click="handlePartyApprove(false)"
                >
                  退回/驳回
                </el-button>
              </div>
            </el-form>
          </template>

          <!-- 节点4：物保部派车 (唐波) -->
          <template v-else-if="activeApply.current_node === 'LOGISTICS_DISPATCH'">
            <div class="nac-title">
              当前办理节点：物保部调度派车（唐波 · 派车后自动抄送驾驶员 + 谭洪明 + 缪铭）
            </div>

            <!-- 智能排班冲突与拼车建议提示 -->
            <el-alert
              v-if="dispatchConflicts.carpool_candidates.length > 0"
              type="info"
              :closable="false"
              style="margin-bottom: 12px;"
            >
              <template #title>
                同日共有 {{ dispatchConflicts.carpool_candidates.length }} 笔用车单据，可供参考是否【合并用车】：
              </template>
              <div
                v-for="c in dispatchConflicts.carpool_candidates"
                :key="c.id"
                style="font-size: 12px; line-height: 1.6;"
              >
                • {{ c.apply_no }} · {{ c.applicant_name }} ({{ c.requested_car_type }} / {{ c.urgency_level || '未定级' }}) · {{ c.planned_start_time }} 往 {{ c.destination }}
              </div>
            </el-alert>

            <el-form
              :model="logisticsForm"
              :label-position="isMobile ? 'top' : 'right'"
              :label-width="isMobile ? 'auto' : '110px'"
            >
              <el-row :gutter="12">
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item
                    label="指派车辆"
                    required
                  >
                    <el-select
                      v-model="logisticsForm.vehicle_name"
                      placeholder="请选择 6 辆车之一"
                      style="width: 100%;"
                      @change="handleDispatchVehicleChange"
                    >
                      <el-option
                        v-for="v in fleetList"
                        :key="v.id"
                        :label="`${v.vehicle_name}${v.plate_no ? ' (' + v.plate_no + ')' : ''} - ${vehicleStatusLabel(v.current_status)}`"
                        :value="v.vehicle_name"
                      />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item
                    label="指派驾驶员"
                    required
                  >
                    <el-select
                      v-model="logisticsForm.driver_name"
                      filterable
                      allow-create
                      placeholder="选择或输入驾驶员"
                      style="width: 100%;"
                    >
                      <el-option
                        v-for="drv in driverNameOptions"
                        :key="drv"
                        :label="drv"
                        :value="drv"
                      />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item
                    label="车辆调配"
                    required
                  >
                    <el-radio-group v-model="logisticsForm.dispatch_mode">
                      <el-radio label="单独用车">
                        单独用车
                      </el-radio>
                      <el-radio label="合并用车">
                        合并用车
                      </el-radio>
                    </el-radio-group>
                  </el-form-item>
                </el-col>
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item label="微调人数">
                    <el-select
                      v-model="logisticsForm.passenger_count"
                      style="width: 100%;"
                    >
                      <el-option
                        v-for="cnt in PASSENGER_OPTIONS"
                        :key="cnt"
                        :label="cnt"
                        :value="cnt"
                      />
                    </el-select>
                  </el-form-item>
                </el-col>
                <el-col :span="24">
                  <el-form-item
                    label="物保部意见"
                    required
                  >
                    <el-input
                      v-model="logisticsForm.logistics_opinion"
                      type="textarea"
                      :rows="2"
                      placeholder="请输入物保部派车审批意见"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
              <div
                v-if="dispatchConflicts.busy_vehicles[logisticsForm.vehicle_name]"
                class="conflict-warn"
              >
                ⚠️ 提示：{{ logisticsForm.vehicle_name }} 在相近时段已有单据占用：{{ dispatchConflicts.busy_vehicles[logisticsForm.vehicle_name] }}
              </div>
              <div class="nac-btns">
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="primary"
                  :loading="actionLoading"
                  @click="handleLogisticsDispatch(true)"
                >
                  确认派车并抄送 ({{ logisticsForm.dispatch_mode === '合并用车' ? '直接办结' : '转门卫核签' }})
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="danger"
                  plain
                  :loading="actionLoading"
                  @click="handleLogisticsDispatch(false)"
                >
                  不同意/退回
                </el-button>
              </div>
            </el-form>
          </template>

          <!-- 节点5：门卫核签 -->
          <template v-else-if="activeApply.current_node === 'GUARD_CHECK'">
            <div class="nac-title">
              当前办理节点：门卫室核签（保卫人员）
            </div>
            <el-form
              :model="guardForm"
              :label-position="isMobile ? 'top' : 'right'"
              :label-width="isMobile ? 'auto' : '115px'"
            >
              <el-row :gutter="12">
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item label="车辆外出时间">
                    <el-date-picker
                      v-model="guardForm.actual_out_time"
                      type="datetime"
                      value-format="YYYY-MM-DD HH:mm:ss"
                      format="YYYY-MM-DD HH:mm"
                      placeholder="登记出厂时间"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </el-col>
                <el-col
                  :xs="24"
                  :sm="12"
                >
                  <el-form-item label="车辆返回时间">
                    <el-date-picker
                      v-model="guardForm.actual_return_time"
                      type="datetime"
                      value-format="YYYY-MM-DD HH:mm:ss"
                      format="YYYY-MM-DD HH:mm"
                      placeholder="登记回厂时间"
                      style="width: 100%;"
                    />
                  </el-form-item>
                </el-col>
              </el-row>
              <div class="nac-btns">
                <el-button
                  v-if="!activeApply.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="primary"
                  :loading="actionLoading"
                  @click="handleGuardSubmit('OUT', false)"
                >
                  保存外出时间 (车辆置为外出中)
                </el-button>
                <el-button
                  v-permission="['erp:vehicle:guard']"
                  type="success"
                  :loading="actionLoading"
                  @click="handleGuardSubmit('RETURN', true)"
                >
                  确认返厂核签并办结
                </el-button>
                <el-button
                  v-if="!guardForm.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  :loading="actionLoading"
                  @click="handleGuardSubmit('NO_OUT', true)"
                >
                  当日未从公司出发
                </el-button>
                <el-button
                  v-if="!guardForm.actual_return_time"
                  v-permission="['erp:vehicle:guard']"
                  type="warning"
                  plain
                  :loading="actionLoading"
                  @click="handleGuardSubmit('NO_RETURN', true)"
                >
                  当日未返回公司
                </el-button>
                <el-button
                  v-if="!guardForm.actual_out_time"
                  v-permission="['erp:vehicle:guard']"
                  type="danger"
                  plain
                  :loading="actionLoading"
                  @click="handleGuardSubmit('TEMP_CANCEL', true)"
                >
                  当日未按计划出行
                </el-button>
              </div>
            </el-form>
          </template>

          <!-- 节点6：特殊情况说明（理想-ONE除外） -->
          <template v-else-if="activeApply.current_node === 'SPECIAL_EXPLAIN'">
            <div class="nac-title">
              当前办理节点：特殊情况说明（物保部唐波 · 车辆无外出/返回记录闭环）
            </div>
            <el-form
              :model="specialForm"
              :label-position="isMobile ? 'top' : 'right'"
              :label-width="isMobile ? 'auto' : '115px'"
            >
              <el-form-item
                label="特殊情况说明"
                required
              >
                <el-input
                  v-model="specialForm.special_explanation"
                  type="textarea"
                  :rows="3"
                  placeholder="请说明车辆当日未从公司出发或未返回公司的具体原因"
                />
              </el-form-item>
              <div class="nac-btns">
                <el-button
                  v-permission="['erp:vehicle:approve']"
                  type="primary"
                  :loading="actionLoading"
                  @click="handleSpecialExplain"
                >
                  提交说明并办结归档
                </el-button>
              </div>
            </el-form>
          </template>
        </div>

        <!-- 3. 四大表单区块详情展示 -->
        <el-descriptions
          title="一、用车申请单信息"
          :column="isMobile ? 1 : 2"
          border
          size="small"
          class="desc-block"
        >
          <el-descriptions-item label="申请单号">
            {{ activeApply.apply_no }}
          </el-descriptions-item>
          <el-descriptions-item label="申请时间">
            {{ activeApply.created_at }}
          </el-descriptions-item>
          <el-descriptions-item label="用车人">
            {{ activeApply.applicant_name }}
          </el-descriptions-item>
          <el-descriptions-item label="用车部门">
            {{ activeApply.department_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="用车人数">
            {{ activeApply.passenger_count }}
          </el-descriptions-item>
          <el-descriptions-item
            v-if="activeApply.passenger_count !== '1人'"
            label="随车人员"
          >
            {{ (activeApply.companions || []).join('、') || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="用车事由">
            {{ activeApply.apply_reason }}
          </el-descriptions-item>
          <el-descriptions-item
            v-if="activeApply.apply_reason === '其它'"
            label="其它事由"
          >
            {{ activeApply.other_reason || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="行程类型">
            {{ activeApply.trip_type }}
          </el-descriptions-item>
          <el-descriptions-item label="拟申请车型">
            {{ activeApply.requested_car_type }}
          </el-descriptions-item>
          <el-descriptions-item label="计划用车时间">
            {{ activeApply.planned_start_time }}
          </el-descriptions-item>
          <el-descriptions-item
            v-if="activeApply.trip_type !== '单程'"
            label="计划返回时间"
          >
            {{ activeApply.planned_return_time || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="目的地">
            {{ activeApply.destination_region || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="关联作业号">
            {{ activeApply.job_no || '-' }}
          </el-descriptions-item>
          <el-descriptions-item
            label="详细地址"
            :span="isMobile ? 1 : 2"
          >
            {{ activeApply.detailed_address || '-' }}
          </el-descriptions-item>
        </el-descriptions>

        <el-descriptions
          title="二、各级审批与三、车辆分配"
          :column="isMobile ? 1 : 2"
          border
          size="small"
          class="desc-block"
        >
          <el-descriptions-item label="用车等级">
            {{ activeApply.urgency_level || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="用车部门意见">
            {{ activeApply.dept_opinion || '-' }} ({{ activeApply.dept_approver_name || '待批' }})
          </el-descriptions-item>
          <el-descriptions-item
            v-if="activeApply.requested_car_type === '小车'"
            label="党政办意见"
          >
            {{ activeApply.party_office_opinion || '-' }} ({{ activeApply.party_approver_name || '待批' }})
          </el-descriptions-item>
          <el-descriptions-item label="物保部意见">
            {{ activeApply.logistics_opinion || '-' }} ({{ activeApply.logistics_approver_name || '待批' }})
          </el-descriptions-item>
          <el-descriptions-item label="指派驾驶员">
            {{ activeApply.driver_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="指派车辆">
            {{ activeApply.vehicle_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="车辆调配">
            {{ activeApply.dispatch_mode || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="抄送对象">
            <span v-if="activeApply.cc_records && activeApply.cc_records.length">
              {{ activeApply.cc_records.map((c: any) => c.name).join('、') }}
            </span>
            <span v-else>-</span>
          </el-descriptions-item>
        </el-descriptions>

        <el-descriptions
          title="四、门卫室核签记录"
          :column="isMobile ? 1 : 2"
          border
          size="small"
          class="desc-block"
        >
          <el-descriptions-item label="车辆外出时间">
            {{ activeApply.actual_out_time || activeApply.no_out_record || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="车辆返回时间">
            {{ activeApply.actual_return_time || activeApply.no_return_record || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="临时情况">
            {{ activeApply.temp_situation || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="门卫核签人">
            {{ activeApply.guard_signer_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item
            v-if="activeApply.special_explanation || activeApply.current_node === 'SPECIAL_EXPLAIN'"
            label="特殊情况说明"
            :span="isMobile ? 1 : 2"
          >
            {{ activeApply.special_explanation || '-' }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 4. 流转轨迹时间线 -->
        <div class="trail-section">
          <div class="trail-title">
            流程流转全轨迹
          </div>
          <el-timeline>
            <el-timeline-item
              v-for="(t, idx) in activeApply.audit_trail || []"
              :key="idx"
              :timestamp="t.time"
              placement="top"
            >
              <b>{{ t.node_label }}</b> · {{ t.operator }} ({{ t.action }})
              <div
                v-if="t.comment"
                class="trail-comment"
              >
                {{ t.comment }}
              </div>
            </el-timeline-item>
          </el-timeline>
        </div>
      </div>
    </el-drawer>

    <!-- ==================== 弹窗 3: 车辆档案编辑 / 补充车牌号 ==================== -->
    <el-dialog
      v-model="vehicleDialogVisible"
      :title="vehicleForm.id ? `编辑车辆档案：${vehicleForm.vehicle_name}` : '新增公司车辆'"
      :width="isMobile ? '95%' : '560px'"
      destroy-on-close
    >
      <el-form
        :model="vehicleForm"
        :label-position="isMobile ? 'top' : 'right'"
        :label-width="isMobile ? 'auto' : '115px'"
      >
        <el-form-item
          v-if="!vehicleForm.id"
          label="车辆编码"
          required
        >
          <el-input
            v-model="vehicleForm.vehicle_code"
            placeholder="如 VEH-CAR-04"
          />
        </el-form-item>
        <el-form-item
          label="车辆名称"
          required
        >
          <el-input
            v-model="vehicleForm.vehicle_name"
            placeholder="如 货车(5吨) / 比亚迪-秦"
          />
        </el-form-item>
        <el-form-item label="车牌号码">
          <el-input
            v-model="vehicleForm.plate_no"
            placeholder="请补充车牌号码，如 川A·XXXXX"
            clearable
          />
        </el-form-item>
        <el-form-item label="车辆大类">
          <el-radio-group v-model="vehicleForm.vehicle_category">
            <el-radio label="TRUCK">
              货车 (TRUCK)
            </el-radio>
            <el-radio label="CAR">
              小车 (CAR)
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="拟申请车型分类">
          <el-select
            v-model="vehicleForm.vehicle_type_label"
            style="width: 100%;"
          >
            <el-option
              v-for="ct in CAR_TYPE_OPTIONS"
              :key="ct"
              :label="ct"
              :value="ct"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="载重/座位数">
          <el-input
            v-model="vehicleForm.capacity_spec"
            placeholder="如 核载 5 吨 / 5 座"
          />
        </el-form-item>
        <el-form-item label="默认驾驶员">
          <el-select
            v-model="vehicleForm.default_driver_name"
            filterable
            allow-create
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="drv in driverNameOptions"
              :key="drv"
              :label="drv"
              :value="drv"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="当前状态">
          <el-select
            v-model="vehicleForm.current_status"
            style="width: 100%;"
          >
            <el-option
              label="在库空闲 (AVAILABLE)"
              value="AVAILABLE"
            />
            <el-option
              label="已派车待发 (RESERVED)"
              value="RESERVED"
            />
            <el-option
              label="外出执行中 (OUT)"
              value="OUT"
            />
            <el-option
              label="维修保养中 (MAINTENANCE)"
              value="MAINTENANCE"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="保险到期日">
          <el-date-picker
            v-model="vehicleForm.insurance_expire_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="年检到期日">
          <el-date-picker
            v-model="vehicleForm.inspection_expire_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="免填未归说明">
          <el-switch v-model="vehicleForm.exempt_guard_explain" />
          <span style="margin-left: 8px; font-size: 12px; color: #909399;">开启后，门卫标记未外出/未归时跳过特殊说明节点</span>
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="vehicleForm.notes"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="vehicleDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="vehicleSaveLoading"
          @click="saveVehicle"
        >
          保存档案
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 弹窗 4: 钉钉氚云历史台账导入 ==================== -->
    <el-dialog
      v-model="importDialogVisible"
      title="导入钉钉氚云《用车申请》历史数据"
      :width="isMobile ? '95%' : '620px'"
      destroy-on-close
    >
      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 14px;"
      >
        可直接上传从钉钉氚云导出的 <b>.xlsx</b> 或 <b>.csv</b> 文件（支持自动识别氚云中文表头如“申请单号、用车人、计划用车时间、驾驶员、车辆、车辆外出时间”等），系统将自动按单号去重导入。
      </el-alert>
      <div style="margin-bottom: 14px; display: flex; align-items: center; gap: 12px;">
        <el-button
          type="primary"
          link
          @click="handleDownloadTemplate"
        >
          <el-icon><Download /></el-icon> 下载标准氚云兼容 CSV 模板
        </el-button>
        <el-checkbox v-model="importSkipDuplicates">
          跳过重复单号/重复标题记录
        </el-checkbox>
      </div>
      <el-upload
        drag
        action=""
        :auto-upload="false"
        :limit="1"
        accept=".csv,.xlsx"
        :on-change="handleImportFileSelect"
        :on-remove="() => { importSelectedFile = null }"
      >
        <el-icon class="el-icon--upload">
          <UploadFilled />
        </el-icon>
        <div class="el-upload__text">
          将氚云导出的文件拖到此处，或 <em>点击选取 (.xlsx / .csv)</em>
        </div>
      </el-upload>
      <div
        v-if="importResultMsg"
        style="margin-top: 12px;"
      >
        <el-alert
          :title="importResultMsg"
          type="success"
          show-icon
          :closable="false"
        />
      </div>
      <template #footer>
        <el-button @click="importDialogVisible = false">
          关闭
        </el-button>
        <el-button
          type="primary"
          :loading="importLoading"
          :disabled="!importSelectedFile"
          @click="submitImportFile"
        >
          开始解析并导入
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, watch, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useMobile } from '@/composables/useMobile'
import { ElMessage, ElMessageBox } from 'element-plus'

const route = useRoute()
const authStore = useAuthStore()
const { isMobile } = useMobile()

const MOBILE_FILTER_PILLS = [
  { key: 'ALL', label: '全部' },
  { key: 'IN_PROGRESS', label: '进行中' },
  { key: 'GUARD_CHECK', label: '待门卫核签' },
  { key: 'EFFECTIVE', label: '已生效' },
  { key: 'DRAFT', label: '草稿' }
]
const mobileFilterPill = ref('ALL')

const selectMobilePill = (key: string) => {
  mobileFilterPill.value = key
  searchForm.status = ''
  searchForm.current_node = ''
  if (key === 'IN_PROGRESS' || key === 'EFFECTIVE' || key === 'DRAFT') {
    searchForm.status = key
  } else if (key === 'GUARD_CHECK') {
    searchForm.current_node = 'GUARD_CHECK'
  }
  pagination.page = 1
  fetchApplies()
}

const CAR_TYPE_OPTIONS = ['小车', '微货', '货车(5吨)', '货车(10吨)']
const PASSENGER_OPTIONS = ['1人', '2人', '3人', '4人', '5人', '5人以上', '仅驾驶员']
const REASON_OPTIONS = ['行政公差', '采购外协', '会议学习', '人员接送', '维修调试', '产品配送', '其它']
const URGENCY_OPTIONS = [
  '常规用车（预约固定，按时发车）',
  '紧急用车（及时响应，优先安排）',
  '弹性用车（可拼可改，灵活调配）'
]
const DEFAULT_DRIVER_NAMES = ['张书涛', '黄勇', '陈斌']

const NODE_LABELS: Record<string, string> = {
  DRAFT: '草稿',
  DEPT_APPROVAL: '申请部门主管',
  PARTY_OFFICE: '党政办-小车',
  LOGISTICS_DISPATCH: '物保部派车',
  GUARD_CHECK: '门卫核签',
  SPECIAL_EXPLAIN: '特殊情况说明',
  COMPLETED: '已办结',
  REJECTED: '已驳回',
  CANCELLED: '已取消'
}

const activeTab = ref('applies')
const summary = ref<any>({
  total_vehicles: 6,
  truck_count: 3,
  car_count: 3,
  available_count: 6,
  busy_count: 0,
  in_progress_applies: 0,
  pending_guard_count: 0,
  total_applies: 0,
  next_apply_no: 'CG202611845'
})
const fleetList = ref<any[]>([])
const applyList = ref<any[]>([])
const guardApplies = ref<any[]>([])
const userOptions = ref<any[]>([])

const loadingApplies = ref(false)
const loadingGuard = ref(false)
const nextApplyNo = ref('CG202611845')

const searchForm = reactive({
  keyword: '',
  status: '',
  current_node: '',
  requested_car_type: '',
  apply_reason: ''
})
const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

// 新建申请弹窗
const createDialogVisible = ref(false)
const submitLoading = ref(false)
const createForm = reactive<any>({
  applicant_id: null,
  applicant_name: '',
  department_id: null,
  department_name: '',
  passenger_count: '1人',
  companions: [],
  apply_reason: '行政公差',
  other_reason: '',
  trip_type: '往返',
  requested_car_type: '小车',
  planned_start_time: '',
  planned_return_time: '',
  destination_region: '',
  detailed_address: '',
  job_no: ''
})

// 详情与办理抽屉
const detailDrawerVisible = ref(false)
const activeApply = ref<any>(null)
const actionLoading = ref(false)

const deptForm = reactive({
  dept_opinion: '同意用车',
  urgency_level: '常规用车（预约固定，按时发车）'
})
const partyForm = reactive({
  party_office_opinion: '同意'
})
const logisticsForm = reactive({
  logistics_opinion: '同意派车',
  driver_name: '张书涛',
  vehicle_name: '比亚迪-秦',
  dispatch_mode: '单独用车',
  passenger_count: '1人'
})
const dispatchConflicts = reactive<{ busy_vehicles: Record<string, string>; carpool_candidates: any[] }>({
  busy_vehicles: {},
  carpool_candidates: []
})
const guardForm = reactive({
  actual_out_time: '',
  actual_return_time: ''
})
const specialForm = reactive({
  special_explanation: ''
})

// 车辆档案编辑弹窗
const vehicleDialogVisible = ref(false)
const vehicleSaveLoading = ref(false)
const vehicleForm = reactive<any>({
  id: null,
  vehicle_code: '',
  vehicle_name: '',
  plate_no: '',
  vehicle_category: 'CAR',
  vehicle_type_label: '小车',
  capacity_spec: '',
  default_driver_name: '',
  current_status: 'AVAILABLE',
  exempt_guard_explain: false,
  insurance_expire_date: '',
  inspection_expire_date: '',
  notes: ''
})

// 导入弹窗
const importDialogVisible = ref(false)
const importLoading = ref(false)
const importSkipDuplicates = ref(true)
const importSelectedFile = ref<File | null>(null)
const importResultMsg = ref('')

const driverNameOptions = computed(() => {
  const names = new Set<string>(DEFAULT_DRIVER_NAMES)
  fleetList.value.forEach((v) => {
    if (v.default_driver_name) names.add(v.default_driver_name)
  })
  userOptions.value.forEach((u) => {
    if (u.name) names.add(u.name)
  })
  return Array.from(names)
})

const currentStepIndex = computed(() => {
  if (!activeApply.value) return 0
  const node = activeApply.value.current_node
  const isCar = activeApply.value.requested_car_type === '小车'
  const isMerge = activeApply.value.dispatch_mode === '合并用车'
  const hasSpecial = node === 'SPECIAL_EXPLAIN' || !!activeApply.value.special_explanation

  if (node === 'DRAFT') return 0
  if (node === 'DEPT_APPROVAL') return 1
  if (node === 'PARTY_OFFICE') return 2
  if (node === 'LOGISTICS_DISPATCH') return isCar ? 3 : 2
  if (node === 'GUARD_CHECK') return isCar ? 4 : 3
  if (node === 'SPECIAL_EXPLAIN') return isCar ? 5 : 4
  if (node === 'COMPLETED') {
    let totalSteps = 4
    if (isCar) totalSteps += 1
    if (!isMerge) totalSteps += 1
    if (hasSpecial) totalSteps += 1
    return totalSteps
  }
  return 1
})

const vehicleStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    AVAILABLE: '在库空闲',
    RESERVED: '已派车待发',
    OUT: '外出执行中',
    MAINTENANCE: '维保停用'
  }
  return map[status] || status
}

const vehicleStatusTagType = (status: string) => {
  const map: Record<string, any> = {
    AVAILABLE: 'success',
    RESERVED: 'primary',
    OUT: 'warning',
    MAINTENANCE: 'danger'
  }
  return map[status] || 'info'
}

const applyStatusLabel = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿',
    IN_PROGRESS: '进行中',
    EFFECTIVE: '已生效',
    CANCELLED: '已取消',
    REJECTED: '已驳回'
  }
  return map[status] || status
}

const applyStatusTagType = (status: string) => {
  const map: Record<string, any> = {
    DRAFT: 'info',
    IN_PROGRESS: 'warning',
    EFFECTIVE: 'success',
    CANCELLED: 'info',
    REJECTED: 'danger'
  }
  return map[status] || 'info'
}

const formatNowStr = (offsetHours = 0) => {
  const d = new Date(Date.now() + offsetHours * 3600 * 1000)
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:00`
}

const fetchSummaryAndFleet = async () => {
  try {
    const [sumRes, fleetRes] = await Promise.all([
      api.get('/erp/vehicles/summary'),
      api.get('/erp/vehicles/fleet')
    ])
    if (sumRes) summary.value = sumRes
    if (Array.isArray(fleetRes)) fleetList.value = fleetRes
  } catch (e) {
    console.error(e)
  }
}

const fetchApplies = async () => {
  loadingApplies.value = true
  try {
    const params: Record<string, any> = {
      page: pagination.page,
      size: pagination.size
    }
    if (searchForm.keyword) params.keyword = searchForm.keyword
    if (searchForm.status) params.status = searchForm.status
    if (searchForm.current_node) params.current_node = searchForm.current_node
    if (searchForm.requested_car_type) params.requested_car_type = searchForm.requested_car_type
    if (searchForm.apply_reason) params.apply_reason = searchForm.apply_reason

    const res = await api.get('/erp/vehicles/applies', { params })
    applyList.value = res?.items || []
    pagination.total = res?.total || 0
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取用车台账失败')
  } finally {
    loadingApplies.value = false
  }
}

const fetchGuardApplies = async () => {
  loadingGuard.value = true
  try {
    const res = await api.get('/erp/vehicles/applies', {
      params: { current_node: 'GUARD_CHECK', page: 1, size: 100 }
    })
    guardApplies.value = res?.items || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingGuard.value = false
  }
}

const fetchUsers = async () => {
  try {
    const res = await api.get('/users/all')
    if (Array.isArray(res)) userOptions.value = res
  } catch (e) {}
}

const refreshAll = async () => {
  await Promise.all([fetchSummaryAndFleet(), fetchApplies(), fetchGuardApplies()])
}

const handleTabChange = (tabName: string | number) => {
  if (tabName === 'guard') fetchGuardApplies()
  if (tabName === 'fleet') fetchSummaryAndFleet()
  if (tabName === 'applies') fetchApplies()
}

const handleApplicantChange = (uid: number) => {
  const found = userOptions.value.find((u) => u.id === uid)
  if (found) {
    createForm.applicant_name = found.name
    createForm.department_id = found.organize_id || null
    createForm.department_name = found.organize_name || found.department || ''
  }
}

const openCreateDialog = async (presetCarType?: string) => {
  try {
    const res = await api.get('/erp/vehicles/applies/next-no')
    if (res?.next_apply_no) nextApplyNo.value = res.next_apply_no
  } catch (e) {}

  const curUser = authStore.user
  createForm.applicant_id = curUser?.id || null
  createForm.applicant_name = curUser?.name || ''
  createForm.department_id = curUser?.organize_id || null
  createForm.department_name = curUser?.department || ''
  createForm.passenger_count = '1人'
  createForm.companions = []
  createForm.apply_reason = '行政公差'
  createForm.other_reason = ''
  createForm.trip_type = '往返'
  createForm.requested_car_type = presetCarType || '小车'
  createForm.planned_start_time = formatNowStr(1)
  createForm.planned_return_time = formatNowStr(5)
  createForm.destination_region = ''
  createForm.detailed_address = ''
  createForm.job_no = ''
  createDialogVisible.value = true
}

const submitCreateApply = async (saveAsDraft: boolean) => {
  if (!createForm.detailed_address || !createForm.planned_start_time) {
    ElMessage.warning('请完整填写计划用车时间与详细地址')
    return
  }
  if (!saveAsDraft && createForm.trip_type === '往返' && !createForm.planned_return_time) {
    ElMessage.warning('往返行程必须填写计划返回时间')
    return
  }
  submitLoading.value = true
  try {
    const payload = {
      ...createForm,
      companions: createForm.passenger_count === '1人' ? [] : createForm.companions,
      planned_return_time: createForm.trip_type === '单程' ? null : createForm.planned_return_time || null,
      save_as_draft: saveAsDraft
    }
    await api.post('/erp/vehicles/applies', payload)
    ElMessage.success(saveAsDraft ? '已暂存草稿' : '用车申请已提交至部门主管审批')
    createDialogVisible.value = false
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '提交失败')
  } finally {
    submitLoading.value = false
  }
}

const openDetailDrawer = async (applyId: number) => {
  try {
    const data = await api.get(`/erp/vehicles/applies/${applyId}`)
    activeApply.value = data
    deptForm.dept_opinion = data.dept_opinion || '同意用车'
    deptForm.urgency_level = data.urgency_level || '常规用车（预约固定，按时发车）'
    partyForm.party_office_opinion = data.party_office_opinion || '同意'
    logisticsForm.logistics_opinion = data.logistics_opinion || '同意派车'
    logisticsForm.dispatch_mode = data.dispatch_mode || '单独用车'
    logisticsForm.passenger_count = data.passenger_count || '1人'

    // 预选匹配车型的第一辆可用车
    const matchedVeh = fleetList.value.find(
      (v) => v.vehicle_type_label === data.requested_car_type && v.current_status === 'AVAILABLE'
    ) || fleetList.value.find((v) => v.vehicle_type_label === data.requested_car_type)
    logisticsForm.vehicle_name = data.vehicle_name || matchedVeh?.vehicle_name || '比亚迪-秦'
    logisticsForm.driver_name = data.driver_name || matchedVeh?.default_driver_name || '张书涛'

    guardForm.actual_out_time = data.actual_out_time || formatNowStr(0)
    guardForm.actual_return_time = data.actual_return_time || formatNowStr(0)
    specialForm.special_explanation = data.special_explanation || ''

    if (data.current_node === 'LOGISTICS_DISPATCH') {
      try {
        const cRes = await api.get('/erp/vehicles/applies/conflicts', {
          params: {
            planned_start_time: data.planned_start_time,
            planned_return_time: data.planned_return_time || undefined,
            exclude_apply_id: data.id
          }
        })
        dispatchConflicts.busy_vehicles = cRes?.busy_vehicles || {}
        dispatchConflicts.carpool_candidates = cRes?.carpool_candidates || []
      } catch (e) {}
    }
    detailDrawerVisible.value = true
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取单据详情失败')
  }
}

const handleDispatchVehicleChange = (vName: string) => {
  const v = fleetList.value.find((item) => item.vehicle_name === vName)
  if (v && v.default_driver_name) {
    logisticsForm.driver_name = v.default_driver_name
  }
}

const handleDeptApprove = async (approved: boolean) => {
  if (!deptForm.dept_opinion.trim()) {
    ElMessage.warning('请填写用车部门意见')
    return
  }
  actionLoading.value = true
  try {
    await api.post(`/erp/vehicles/applies/${activeApply.value.id}/dept-approve`, {
      approved,
      dept_opinion: deptForm.dept_opinion,
      urgency_level: deptForm.urgency_level
    })
    ElMessage.success(approved ? '部门审批通过' : '已驳回申请')
    await openDetailDrawer(activeApply.value.id)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    actionLoading.value = false
  }
}

const handlePartyApprove = async (approved: boolean) => {
  if (!partyForm.party_office_opinion.trim()) {
    ElMessage.warning('请填写党政办意见')
    return
  }
  actionLoading.value = true
  try {
    await api.post(`/erp/vehicles/applies/${activeApply.value.id}/party-approve`, {
      approved,
      party_office_opinion: partyForm.party_office_opinion
    })
    ElMessage.success(approved ? '党政办审核通过，已转物保部派车' : '已退回申请')
    await openDetailDrawer(activeApply.value.id)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    actionLoading.value = false
  }
}

const handleLogisticsDispatch = async (approved: boolean) => {
  if (!logisticsForm.logistics_opinion.trim()) {
    ElMessage.warning('请填写物保部意见')
    return
  }
  actionLoading.value = true
  try {
    await api.post(`/erp/vehicles/applies/${activeApply.value.id}/logistics-dispatch`, {
      approved,
      logistics_opinion: logisticsForm.logistics_opinion,
      driver_name: logisticsForm.driver_name,
      vehicle_name: logisticsForm.vehicle_name,
      dispatch_mode: logisticsForm.dispatch_mode,
      passenger_count: logisticsForm.passenger_count
    })
    ElMessage.success(approved ? '派车成功并已推送抄送通知' : '已驳回派车')
    await openDetailDrawer(activeApply.value.id)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '操作失败')
  } finally {
    actionLoading.value = false
  }
}

const handleGuardSubmit = async (action: string, finalize: boolean) => {
  actionLoading.value = true
  try {
    const payload: Record<string, any> = { action, finalize }
    if (action === 'OUT') payload.actual_out_time = guardForm.actual_out_time || formatNowStr(0)
    if (action === 'RETURN') payload.actual_return_time = guardForm.actual_return_time || formatNowStr(0)
    if (action === 'NO_OUT') payload.no_out_record = '当日未从公司出发'
    if (action === 'NO_RETURN') payload.no_return_record = '当日未返回公司'
    if (action === 'TEMP_CANCEL') payload.temp_situation = '当日未按计划出行'

    await api.post(`/erp/vehicles/applies/${activeApply.value.id}/guard-check`, payload)
    ElMessage.success('门卫核签状态已更新')
    await openDetailDrawer(activeApply.value.id)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '核签操作失败')
  } finally {
    actionLoading.value = false
  }
}

const quickGuardAction = async (row: any, action: string) => {
  try {
    const payload: Record<string, any> = { action, finalize: action !== 'OUT' }
    if (action === 'OUT') payload.actual_out_time = formatNowStr(0)
    if (action === 'RETURN') payload.actual_return_time = formatNowStr(0)
    if (action === 'NO_OUT') payload.no_out_record = '当日未从公司出发'
    if (action === 'NO_RETURN') payload.no_return_record = '当日未返回公司'
    if (action === 'TEMP_CANCEL') payload.temp_situation = '当日未按计划出行'

    await api.post(`/erp/vehicles/applies/${row.id}/guard-check`, payload)
    ElMessage.success(`单据 ${row.apply_no} 门卫核签已更新`)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '核签失败')
  }
}

const handleSpecialExplain = async () => {
  if (!specialForm.special_explanation.trim()) {
    ElMessage.warning('请填写特殊情况说明')
    return
  }
  actionLoading.value = true
  try {
    await api.post(`/erp/vehicles/applies/${activeApply.value.id}/special-explain`, {
      special_explanation: specialForm.special_explanation
    })
    ElMessage.success('特殊情况说明已提交，单据已办结生效')
    await openDetailDrawer(activeApply.value.id)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '提交失败')
  } finally {
    actionLoading.value = false
  }
}

const handleSubmitDraft = async (row: any) => {
  try {
    await api.post(`/erp/vehicles/applies/${row.id}/submit`)
    ElMessage.success(`单据 ${row.apply_no} 已提交审批`)
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '提交失败')
  }
}

const handleCancelApply = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确认取消用车申请单 ${row.apply_no} 吗？`, '取消确认', {
      type: 'warning'
    })
    await api.post(`/erp/vehicles/applies/${row.id}/cancel`, { reason: '用户主动取消' })
    ElMessage.success('申请单已取消')
    await refreshAll()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e.response?.data?.detail || '取消失败')
    }
  }
}

// 车辆档案编辑
const openAddVehicleDialog = () => {
  Object.assign(vehicleForm, {
    id: null,
    vehicle_code: '',
    vehicle_name: '',
    plate_no: '',
    vehicle_category: 'CAR',
    vehicle_type_label: '小车',
    capacity_spec: '',
    default_driver_name: '',
    current_status: 'AVAILABLE',
    exempt_guard_explain: false,
    insurance_expire_date: '',
    inspection_expire_date: '',
    notes: ''
  })
  vehicleDialogVisible.value = true
}

const openEditVehicleDialog = (v: any) => {
  Object.assign(vehicleForm, {
    id: v.id,
    vehicle_code: v.vehicle_code,
    vehicle_name: v.vehicle_name,
    plate_no: v.plate_no || '',
    vehicle_category: v.vehicle_category,
    vehicle_type_label: v.vehicle_type_label,
    capacity_spec: v.capacity_spec || '',
    default_driver_name: v.default_driver_name || '',
    current_status: v.current_status,
    exempt_guard_explain: !!v.exempt_guard_explain,
    insurance_expire_date: v.insurance_expire_date || '',
    inspection_expire_date: v.inspection_expire_date || '',
    notes: v.notes || ''
  })
  vehicleDialogVisible.value = true
}

const saveVehicle = async () => {
  if (!vehicleForm.vehicle_name) {
    ElMessage.warning('请填写车辆名称')
    return
  }
  vehicleSaveLoading.value = true
  try {
    const payload = {
      vehicle_code: vehicleForm.vehicle_code || undefined,
      vehicle_name: vehicleForm.vehicle_name,
      plate_no: vehicleForm.plate_no || null,
      vehicle_category: vehicleForm.vehicle_category,
      vehicle_type_label: vehicleForm.vehicle_type_label,
      capacity_spec: vehicleForm.capacity_spec || null,
      default_driver_name: vehicleForm.default_driver_name || null,
      current_status: vehicleForm.current_status,
      exempt_guard_explain: vehicleForm.exempt_guard_explain,
      insurance_expire_date: vehicleForm.insurance_expire_date || null,
      inspection_expire_date: vehicleForm.inspection_expire_date || null,
      notes: vehicleForm.notes || null
    }
    if (vehicleForm.id) {
      await api.put(`/erp/vehicles/fleet/${vehicleForm.id}`, payload)
      ElMessage.success('车辆档案已更新')
    } else {
      await api.post('/erp/vehicles/fleet', payload)
      ElMessage.success('车辆档案已新增')
    }
    vehicleDialogVisible.value = false
    await fetchSummaryAndFleet()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    vehicleSaveLoading.value = false
  }
}

// 导出 & 导入
const downloadAuthenticatedBlob = async (url: string, filename: string) => {
  try {
    const token = localStorage.getItem('token')
    const res = await axios.get(url, {
      responseType: 'blob',
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    const blob = new Blob([res.data], { type: 'text/csv;charset=utf-8;' })
    const link = document.createElement('a')
    link.href = URL.createObjectURL(blob)
    link.download = filename
    link.click()
    URL.revokeObjectURL(link.href)
  } catch (e) {
    ElMessage.error('下载失败，请检查登录状态或权限')
  }
}

const handleExportCsv = () => {
  const qs = searchForm.status ? `?status=${encodeURIComponent(searchForm.status)}` : ''
  downloadAuthenticatedBlob(`/api/v1/erp/vehicles/applies/export/csv${qs}`, '车辆用车申请台账.csv')
}

const handleDownloadTemplate = () => {
  downloadAuthenticatedBlob('/api/v1/erp/vehicles/applies/import-template/csv', '氚云车辆台账导入模板.csv')
}

const openImportDialog = () => {
  importSelectedFile.value = null
  importResultMsg.value = ''
  importDialogVisible.value = true
}

const handleImportFileSelect = (uploadFile: any) => {
  importSelectedFile.value = uploadFile.raw || null
  importResultMsg.value = ''
}

const submitImportFile = async () => {
  if (!importSelectedFile.value) return
  importLoading.value = true
  try {
    const fd = new FormData()
    fd.append('file', importSelectedFile.value)
    const res = await api.post(
      `/erp/vehicles/applies/import-file?skip_duplicates=${importSkipDuplicates.value}`,
      fd,
      { headers: { 'Content-Type': 'multipart/form-data' } }
    )
    importResultMsg.value = `导入成功！新增 ${res?.imported_count ?? 0} 条历史记录，跳过重复 ${res?.skipped_count ?? 0} 条。`
    ElMessage.success('氚云历史台账导入完成')
    await refreshAll()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '导入失败')
  } finally {
    importLoading.value = false
  }
}

const applyRouteQuery = async () => {
  if (route.query.tab === 'guard' || route.query.tab === 'fleet' || route.query.tab === 'applies') {
    activeTab.value = String(route.query.tab)
    if (activeTab.value === 'guard') await fetchGuardApplies()
  }
  if (route.query.action === 'create') {
    await openCreateDialog()
  }
  if (route.query.apply_no) {
    searchForm.keyword = String(route.query.apply_no)
    await fetchApplies()
    const matched = applyList.value.find((x) => x.apply_no === searchForm.keyword)
    if (matched) {
      openDetailDrawer(matched.id)
    }
  }
}

watch(
  () => route.query,
  () => {
    applyRouteQuery()
  }
)

onMounted(async () => {
  await Promise.all([refreshAll(), fetchUsers()])
  await applyRouteQuery()
})
</script>

<style scoped>
.vehicle-mgmt-container {
  padding: 12px;
}

.kpi-row {
  margin-bottom: 14px;
}

.kpi-card {
  border-radius: 8px;
  padding: 12px 14px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-left: 4px solid #409eff;
}
.kpi-card.green { border-left-color: #67c23a; }
.kpi-card.orange { border-left-color: #e6a23c; }
.kpi-card.indigo { border-left-color: #6366f1; }
.kpi-card.red { border-left-color: #f56c6c; }
.kpi-card.slate { border-left-color: #475569; }

.kpi-label {
  font-size: 12px;
  color: #64748b;
  margin-bottom: 4px;
}
.kpi-value {
  font-size: 22px;
  font-weight: 700;
  color: #0f172a;
}
.kpi-value.mono {
  font-size: 16px;
  line-height: 28px;
  font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
}
.kpi-value .unit {
  font-size: 12px;
  font-weight: 400;
  color: #64748b;
}
.kpi-sub {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 2px;
}
.text-success { color: #67c23a; }
.text-warning { color: #e6a23c; }
.text-danger { color: #f56c6c; }
.text-muted { color: #94a3b8; }

.fleet-strip {
  margin-bottom: 16px;
  padding: 12px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}
.strip-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}
.strip-title {
  font-weight: 600;
  font-size: 14px;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 6px;
}
.strip-tip {
  font-size: 12px;
  color: #64748b;
}

.fleet-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px;
  margin-bottom: 8px;
  transition: box-shadow 0.2s;
}
.fleet-card:hover {
  box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);
}
.fleet-card.status-out {
  border-color: #f59e0b;
  background: #fffbeb;
}
.fleet-card.status-reserved {
  border-color: #60a5fa;
  background: #eff6ff;
}
.fleet-card.status-maintenance {
  border-color: #f87171;
  background: #fef2f2;
}

.fc-top {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
}
.fc-name {
  font-size: 15px;
  font-weight: 600;
  color: #0f172a;
}
.fc-plate {
  font-size: 12px;
  color: #475569;
  min-height: 22px;
  margin-top: 2px;
}
.fc-meta {
  font-size: 12px;
  color: #64748b;
  margin-top: 4px;
  display: flex;
  justify-content: space-between;
}
.exempt-tag {
  color: #10b981;
  font-size: 11px;
}
.fc-active {
  margin-top: 6px;
  padding: 5px 6px;
  background: rgba(59, 130, 246, 0.08);
  border-radius: 4px;
  font-size: 11px;
  color: #1e40af;
  cursor: pointer;
}
.fc-dest {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.fc-actions {
  margin-top: 6px;
  padding-top: 6px;
  border-top: 1px dashed #e2e8f0;
  display: flex;
  justify-content: space-between;
}

.action-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}
.left-filters,
.right-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.pagination-wrap {
  margin-top: 12px;
  display: flex;
  justify-content: flex-end;
}

.tab-badge {
  margin-left: 6px;
}

.detail-drawer-body {
  padding: 0 4px;
}
.flow-steps {
  margin-bottom: 18px;
}
.node-action-card {
  background: #f0f9ff;
  border: 1px solid #bae6fd;
  border-radius: 8px;
  padding: 14px;
  margin-bottom: 16px;
}
.nac-title {
  font-weight: 600;
  font-size: 14px;
  color: #0369a1;
  margin-bottom: 12px;
}
.nac-btns {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}
.conflict-warn {
  margin-bottom: 10px;
  padding: 8px 10px;
  background: #fef3c7;
  color: #92400e;
  border-radius: 4px;
  font-size: 12px;
}
.desc-block {
  margin-bottom: 16px;
}
.trail-section {
  margin-top: 16px;
}
.trail-title {
  font-weight: 600;
  font-size: 14px;
  margin-bottom: 10px;
  color: #1e293b;
}
.trail-comment {
  color: #64748b;
  font-size: 12px;
  margin-top: 2px;
}

.mobile-search-row {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
}

.mobile-pill-bar {
  display: flex;
  gap: 8px;
  overflow-x: auto;
  padding-bottom: 8px;
  margin-bottom: 8px;
  scrollbar-width: none;
}
.mobile-pill-bar::-webkit-scrollbar {
  display: none;
}
.filter-pill {
  flex-shrink: 0;
  cursor: pointer;
  padding: 0 12px;
  height: 28px;
  line-height: 26px;
}

.mobile-doc-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 12px;
  margin-bottom: 10px;
  box-shadow: 0 1px 4px rgba(15, 23, 42, 0.04);
}
.mdc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.mdc-no {
  font-weight: 700;
  font-size: 14px;
  color: #0f172a;
}
.mdc-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.mdc-title {
  font-size: 13px;
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 8px;
}
.mdc-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px 10px;
  font-size: 12px;
  color: #475569;
  line-height: 1.5;
}
.mdc-grid span {
  color: #94a3b8;
}
.mdc-full {
  grid-column: 1 / -1;
}
.mdc-footer {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed #e2e8f0;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.mobile-guard-actions {
  margin-top: 10px;
  padding-top: 10px;
  border-top: 1px dashed #e2e8f0;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.mobile-guard-actions .el-button {
  margin-left: 0 !important;
  flex: 1 1 46%;
}

.mobile-fab-wrap {
  position: fixed;
  right: 16px;
  bottom: 70px;
  z-index: 850;
}
.mobile-fab-btn {
  box-shadow: 0 6px 18px rgba(64, 158, 255, 0.45);
  font-weight: 600;
  padding: 0 20px;
}

@media (max-width: 767px) {
  .vehicle-mgmt-container {
    padding: 0;
  }
  .kpi-card {
    padding: 8px 10px;
    margin-bottom: 8px;
  }
  .kpi-value {
    font-size: 17px;
  }
  .kpi-value.mono {
    font-size: 12px;
    line-height: 22px;
  }
  .fleet-strip {
    padding: 8px;
    margin-bottom: 10px;
  }
  .pagination-wrap {
    justify-content: center;
  }
}
</style>
