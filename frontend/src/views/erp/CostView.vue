<template>
  <div class="cost-view-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <!-- 1. 顶部指标看板 -->
      <el-row
        :gutter="16"
        class="kpi-row"
      >
        <el-col :span="6">
          <div class="kpi-card total-revenue">
            <div class="kpi-label">
              非标作业合同总收入
            </div>
            <div class="kpi-value">
              ¥ {{ formatMoney(summaryMetrics.totalRevenue) }}
            </div>
            <div class="kpi-sub">
              有效作业卡片: {{ totalCards }} 份
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="kpi-card total-cost">
            <div class="kpi-label">
              实际制造总成本 (COGS)
            </div>
            <div class="kpi-value">
              ¥ {{ formatMoney(summaryMetrics.totalActualCost) }}
            </div>
            <div class="kpi-sub">
              标准制造成本: ¥ {{ formatMoney(summaryMetrics.totalStdCost) }}
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="kpi-card total-profit">
            <div class="kpi-label">
              全厂制造毛利总额
            </div>
            <div class="kpi-value">
              ¥ {{ formatMoney(summaryMetrics.totalGrossProfit) }}
            </div>
            <div class="kpi-sub">
              综合制造毛利率: {{ summaryMetrics.avgGrossMargin }}%
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="kpi-card cost-variance">
            <div class="kpi-label">
              成本差异 (实绩 - 标准)
            </div>
            <div
              class="kpi-value"
              :class="summaryMetrics.totalVariance >= 0 ? 'text-danger' : 'text-success'"
            >
              {{ summaryMetrics.totalVariance >= 0 ? '+' : '' }}¥ {{ formatMoney(summaryMetrics.totalVariance) }}
            </div>
            <div class="kpi-sub">
              {{ summaryMetrics.totalVariance >= 0 ? '总体制造成本超支' : '总体制造成本节约' }}
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 2. 头部操作与搜索栏 -->
      <div class="action-bar">
        <div class="left-actions">
          <el-button
            type="primary"
            @click="openCreateCardDialog"
          >
            <el-icon><Plus /></el-icon> 新建成本卡片
          </el-button>
          <el-button
            type="success"
            @click="openRollupDialog"
          >
            <el-icon><Cpu /></el-icon> 标准成本卷积
          </el-button>
          <el-button
            type="warning"
            @click="openRatesDialog"
          >
            <el-icon><Setting /></el-icon> 基准费率配置
          </el-button>
          <el-button
            type="danger"
            plain
            @click="openMonthEndDialog"
          >
            <el-icon><Lock /></el-icon> 期末月结控制
          </el-button>
          <el-radio-group
            v-model="filterStatus"
            size="small"
            @change="fetchCards"
          >
            <el-radio-button value="">
              全部
            </el-radio-button>
            <el-radio-button value="IN_PROGRESS">
              生产归集中
            </el-radio-button>
            <el-radio-button value="SETTLED">
              完工已结
            </el-radio-button>
            <el-radio-button value="CLOSED">
              月结封账
            </el-radio-button>
          </el-radio-group>
        </div>
        <div class="right-actions">
          <el-input
            v-model="searchJobNo"
            placeholder="搜索非标作业号 (T26xxx/P26xxx)..."
            clearable
            style="width: 260px;"
            @keyup.enter="fetchCards"
            @clear="fetchCards"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button
            :icon="Refresh"
            circle
            @click="fetchCards"
          />
        </div>
      </div>

      <!-- 3. 成本卡片主数据表格 -->
      <el-table
        v-loading="loading"
        :data="cardList"
        border
        stripe
        style="width: 100%; margin-top: 12px;"
      >
        <el-table-column
          prop="job_no"
          label="非标作业号"
          width="130"
          fixed="left"
        >
          <template #default="{ row }">
            <el-tag
              type="primary"
              effect="plain"
              style="font-weight: bold;"
            >
              {{ row.job_no }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="产成品主物料"
          min-width="180"
        >
          <template #default="{ row }">
            <div class="mat-cell">
              <span class="mat-code">{{ row.material_code }}</span>
              <span class="mat-name">{{ row.material_name }}</span>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="台数进度"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            {{ row.completed_qty }} / {{ row.plan_qty }} 台
          </template>
        </el-table-column>

        <el-table-column
          label="合同不含税收入"
          width="130"
          align="right"
        >
          <template #default="{ row }">
            ¥ {{ formatMoney(row.revenue_amount) }}
          </template>
        </el-table-column>

        <el-table-column
          label="标准制造成本"
          width="120"
          align="right"
        >
          <template #default="{ row }">
            ¥ {{ formatMoney(row.std_total_cost) }}
          </template>
        </el-table-column>

        <el-table-column
          label="实际制造总成本"
          width="130"
          align="right"
        >
          <template #default="{ row }">
            <span style="font-weight: 600;">¥ {{ formatMoney(row.actual_total_cost) }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="成本差异 (超支/节约)"
          width="150"
          align="right"
        >
          <template #default="{ row }">
            <span :class="row.variance_amount > 0 ? 'text-danger' : (row.variance_amount < 0 ? 'text-success' : '')">
              {{ row.variance_amount > 0 ? '+' : '' }}{{ formatMoney(row.variance_amount) }}
              ({{ row.variance_rate }}%)
            </span>
          </template>
        </el-table-column>

        <el-table-column
          label="制造毛利与毛利率"
          width="150"
          align="right"
        >
          <template #default="{ row }">
            <div :class="row.gross_profit >= 0 ? 'text-success' : 'text-danger'">
              ¥ {{ formatMoney(row.gross_profit) }}
              <div style="font-size: 11px; opacity: 0.8;">
                毛利率: {{ row.gross_margin }}%
              </div>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          label="结算状态"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.settlement_status === 'SETTLED' ? 'success' : (row.settlement_status === 'CLOSED' ? 'info' : 'warning')"
              size="small"
            >
              {{ row.settlement_status === 'SETTLED' ? '完工已结' : (row.settlement_status === 'CLOSED' ? '月结封账' : '归集中') }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="操作"
          width="260"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              type="primary"
              link
              size="small"
              :disabled="row.settlement_status === 'CLOSED'"
              @click="handleCollect(row)"
            >
              凭证归集
            </el-button>
            <el-button
              type="primary"
              link
              size="small"
              @click="openDetailDrawer(row)"
            >
              凭证明细
            </el-button>
            <el-button
              type="success"
              link
              size="small"
              :disabled="row.settlement_status !== 'IN_PROGRESS'"
              @click="handleSettle(row)"
            >
              完工结算
            </el-button>
            <el-button
              type="warning"
              link
              size="small"
              @click="openPnLDialog(row)"
            >
              获利分析
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页栏 -->
      <div class="pagination-bar">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="totalCards"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="fetchCards"
          @current-change="fetchCards"
        />
      </div>
    </el-card>

    <!-- 4. 抽屉：成本凭证明细流水 -->
    <el-drawer
      v-model="detailDrawerVisible"
      :title="`非标作业 [${currentCard?.job_no}] 实际成本发生凭证明细`"
      size="65%"
      destroy-on-close
    >
      <div
        v-if="currentCard"
        class="drawer-content"
      >
        <!-- 四项要素汇总卡片 -->
        <el-descriptions
          border
          :column="4"
          size="small"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="直接材料成本">
            ¥ {{ formatMoney(currentCard.actual_material_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="委外加工成本">
            ¥ {{ formatMoney(currentCard.actual_subcontract_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="直接人工成本">
            ¥ {{ formatMoney(currentCard.actual_labor_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="制造费用分摊">
            ¥ {{ formatMoney(currentCard.actual_overhead_cost) }}
          </el-descriptions-item>
        </el-descriptions>

        <!-- 凭证明细流水表 -->
        <el-table
          :data="currentCard.items || []"
          border
          stripe
          size="small"
        >
          <el-table-column
            prop="cost_category"
            label="成本要素"
            width="120"
          >
            <template #default="{ row }">
              <el-tag
                :type="getCategoryTagType(row.cost_category)"
                size="small"
              >
                {{ formatCategory(row.cost_category) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="source_doc_no"
            label="源单凭证号"
            width="150"
          />
          <el-table-column
            prop="material_name"
            label="物料/工序摘要"
            min-width="160"
          >
            <template #default="{ row }">
              {{ row.material_name || row.notes || '-' }}
            </template>
          </el-table-column>
          <el-table-column
            prop="quantity"
            label="数量/工时"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              {{ row.quantity }} {{ row.unit }}
            </template>
          </el-table-column>
          <el-table-column
            prop="unit_price"
            label="单价/费率"
            width="110"
            align="right"
          >
            <template #default="{ row }">
              ¥ {{ formatMoney(row.unit_price) }}
            </template>
          </el-table-column>
          <el-table-column
            prop="total_cost"
            label="计入成本金额"
            width="120"
            align="right"
          >
            <template #default="{ row }">
              <span style="font-weight: bold;">¥ {{ formatMoney(row.total_cost) }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="occurred_at"
            label="发生时间"
            width="160"
          >
            <template #default="{ row }">
              {{ formatDate(row.occurred_at) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 5. 弹窗：获利分析与毛利损益表 (Job PnL Statement) -->
    <el-dialog
      v-model="pnlDialogVisible"
      :title="`非标作业 [${pnlStatement?.job_no}] 获利分析与成本差异诊断报告`"
      width="750px"
      destroy-on-close
    >
      <div
        v-if="pnlStatement"
        class="pnl-content"
      >
        <!-- 收入与毛利概览 -->
        <el-row
          :gutter="12"
          style="margin-bottom: 16px;"
        >
          <el-col :span="6">
            <div class="pnl-box">
              <div class="pnl-box-label">
                合同不含税收入
              </div>
              <div class="pnl-box-val">
                ¥ {{ formatMoney(pnlStatement.revenue_amount) }}
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="pnl-box">
              <div class="pnl-box-label">
                销售制造成本 (COGS)
              </div>
              <div class="pnl-box-val">
                ¥ {{ formatMoney(pnlStatement.actual_cogs) }}
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="pnl-box">
              <div class="pnl-box-label">
                制造毛利额
              </div>
              <div
                class="pnl-box-val"
                :class="pnlStatement.gross_profit >= 0 ? 'text-success' : 'text-danger'"
              >
                ¥ {{ formatMoney(pnlStatement.gross_profit) }}
              </div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="pnl-box">
              <div class="pnl-box-label">
                制造毛利率
              </div>
              <div
                class="pnl-box-val"
                :class="pnlStatement.gross_margin >= 0 ? 'text-success' : 'text-danger'"
              >
                {{ pnlStatement.gross_margin }}%
              </div>
            </div>
          </el-col>
        </el-row>

        <!-- 四大成本构成占比条 -->
        <div style="margin-bottom: 18px;">
          <div style="font-size: 13px; font-weight: bold; margin-bottom: 6px;">
            制造成本要素构成占比
          </div>
          <el-progress
            :percentage="100"
            :format="() => `材料 ${pnlStatement.material_ratio}% | 外协 ${pnlStatement.subcontract_ratio}% | 人工 ${pnlStatement.labor_ratio}% | 制费 ${pnlStatement.overhead_ratio}%`"
            :stroke-width="20"
            striped
            striped-flow
          />
        </div>

        <!-- 差异分析与根因诊断表 -->
        <el-table
          :data="pnlStatement.variances"
          border
          size="small"
        >
          <el-table-column
            prop="cost_element"
            label="成本要素"
            width="180"
          />
          <el-table-column
            label="标准基准"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              ¥ {{ formatMoney(row.std_cost) }}
            </template>
          </el-table-column>
          <el-table-column
            label="实际发生"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              ¥ {{ formatMoney(row.actual_cost) }}
            </template>
          </el-table-column>
          <el-table-column
            label="差异额"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              <span :class="row.variance_amount > 0 ? 'text-danger' : (row.variance_amount < 0 ? 'text-success' : '')">
                {{ row.variance_amount > 0 ? '+' : '' }}{{ formatMoney(row.variance_amount) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column
            prop="analysis"
            label="动因剖析与诊断建议"
            min-width="180"
          />
        </el-table>
      </div>
      <template #footer>
        <el-button @click="pnlDialogVisible = false">
          关闭
        </el-button>
      </template>
    </el-dialog>

    <!-- 6. 弹窗：标准成本多级卷积试算 -->
    <el-dialog
      v-model="rollupDialogVisible"
      title="标准成本多级 MBOM 与工艺工时递归卷积试算"
      width="780px"
      destroy-on-close
    >
      <el-form
        :inline="true"
        style="margin-bottom: 12px;"
      >
        <el-form-item label="目标产成品">
          <el-select
            v-model="rollupForm.material_id"
            filterable
            placeholder="请选择物料..."
            style="width: 280px;"
          >
            <el-option
              v-for="m in productOptions"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="台套数">
          <el-input-number
            v-model="rollupForm.quantity"
            :min="1"
            :max="100"
            style="width: 120px;"
          />
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            :loading="rollupLoading"
            @click="executeRollup"
          >
            执行卷积试算
          </el-button>
        </el-form-item>
      </el-form>

      <div
        v-if="rollupResult"
        class="rollup-result-box"
      >
        <el-descriptions
          border
          :column="3"
          size="small"
          style="margin-bottom: 12px;"
        >
          <el-descriptions-item label="直接材料成本">
            ¥ {{ formatMoney(rollupResult.std_material_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="委外加工成本">
            ¥ {{ formatMoney(rollupResult.std_subcontract_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="直接人工成本">
            ¥ {{ formatMoney(rollupResult.std_labor_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="制造费用分摊">
            ¥ {{ formatMoney(rollupResult.std_overhead_cost) }}
          </el-descriptions-item>
          <el-descriptions-item label="标准总制造成本">
            <span style="font-weight: bold; color: #409eff;">¥ {{ formatMoney(rollupResult.std_total_cost) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="单台定额标准成本">
            ¥ {{ formatMoney(rollupResult.unit_std_cost) }} / 台
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: bold; margin-bottom: 6px; font-size: 13px;">
          底层物料拆解清单 (BOM 展开)
        </div>
        <el-table
          :data="rollupResult.components_breakdown"
          border
          stripe
          size="small"
          max-height="240"
        >
          <el-table-column
            prop="material_code"
            label="物料编码"
            width="150"
          />
          <el-table-column
            prop="material_name"
            label="物料名称"
            min-width="160"
          />
          <el-table-column
            prop="source_type"
            label="来源属性"
            width="100"
          />
          <el-table-column
            prop="bom_qty"
            label="单台用量"
            width="90"
            align="right"
          />
          <el-table-column
            prop="unit_price"
            label="标准单价"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              ¥ {{ formatMoney(row.unit_price) }}
            </template>
          </el-table-column>
          <el-table-column
            prop="subtotal"
            label="成本小计"
            width="110"
            align="right"
          >
            <template #default="{ row }">
              ¥ {{ formatMoney(row.subtotal) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-dialog>

    <!-- 7. 弹窗：工段工时与制造费用费率配置 -->
    <el-dialog
      v-model="ratesDialogVisible"
      title="工段工时与制造费用基准费率维护"
      width="700px"
      destroy-on-close
    >
      <div style="margin-bottom: 12px; display: flex; justify-content: space-between;">
        <el-button
          type="primary"
          size="small"
          @click="openAddRateDialog"
        >
          <el-icon><Plus /></el-icon> 新增工段费率
        </el-button>
        <el-button
          size="small"
          :icon="Refresh"
          circle
          @click="fetchRates"
        />
      </div>
      <el-table
        v-loading="ratesLoading"
        :data="ratesList"
        border
        size="small"
      >
        <el-table-column
          prop="work_center"
          label="工段/工作中心"
          width="160"
        />
        <el-table-column
          prop="effective_year_month"
          label="生效年月"
          width="110"
          align="center"
        />
        <el-table-column
          prop="labor_rate_per_hour"
          label="人工工时费率 (元/h)"
          width="150"
          align="right"
        >
          <template #default="{ row }">
            ¥ {{ row.labor_rate_per_hour }}
          </template>
        </el-table-column>
        <el-table-column
          prop="overhead_rate_per_hour"
          label="制造费用分摊率 (元/h)"
          width="160"
          align="right"
        >
          <template #default="{ row }">
            ¥ {{ row.overhead_rate_per_hour }}
          </template>
        </el-table-column>
        <el-table-column
          prop="notes"
          label="制定依据"
          min-width="120"
        />
      </el-table>
    </el-dialog>

    <!-- 8. 弹窗：新建非标作业成本卡片 -->
    <el-dialog
      v-model="createCardDialogVisible"
      title="新建并初始化非标作业成本卡片"
      width="540px"
      destroy-on-close
    >
      <el-form
        ref="cardFormRef"
        :model="cardForm"
        :rules="cardFormRules"
        label-width="130px"
      >
        <el-form-item
          label="非标作业号"
          prop="job_no"
        >
          <el-input
            v-model="cardForm.job_no"
            placeholder="例如: T26012 或 P26012"
          />
        </el-form-item>
        <el-form-item
          label="产成品物料"
          prop="material_id"
        >
          <el-select
            v-model="cardForm.material_id"
            filterable
            placeholder="选择成品物料..."
            style="width: 100%;"
          >
            <el-option
              v-for="m in productOptions"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="计划台数"
          prop="plan_qty"
        >
          <el-input-number
            v-model="cardForm.plan_qty"
            :min="1"
            :max="1000"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item
          label="合同不含税收入"
          prop="revenue_amount"
        >
          <el-input-number
            v-model="cardForm.revenue_amount"
            :min="0"
            :precision="2"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="备注说明">
          <el-input
            v-model="cardForm.notes"
            type="textarea"
            :rows="2"
            placeholder="选填，成本核算依据与定制说明..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createCardDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="createCardLoading"
          @click="submitCreateCard"
        >
          保存并卷积标准成本
        </el-button>
      </template>
    </el-dialog>

    <!-- 9. 弹窗：期末月结前置检查与封账控制 -->
    <el-dialog
      v-model="monthEndDialogVisible"
      title="期末月结前置严格检查与封账控制"
      width="680px"
      destroy-on-close
    >
      <div style="display: flex; gap: 12px; margin-bottom: 16px;">
        <el-date-picker
          v-model="monthEndYearMonth"
          type="month"
          placeholder="选择核算月份"
          value-format="YYYY-MM"
          style="width: 180px;"
        />
        <el-button
          type="primary"
          :loading="monthEndChecking"
          @click="checkMonthEnd"
        >
          执行前置检查 (阻断校验)
        </el-button>
      </div>

      <div
        v-if="monthEndCheckResult"
        class="month-end-result"
      >
        <el-alert
          :title="monthEndCheckResult.can_close ? '前置校验通过，当前核算期间允许执行封账归档' : '检测到阻断性异常，禁止月结封账！'"
          :type="monthEndCheckResult.can_close ? 'success' : 'error'"
          show-icon
          :closable="false"
          style="margin-bottom: 12px;"
        />

        <div style="font-size: 13px; margin-bottom: 8px;">
          检查作业卡片: {{ monthEndCheckResult.total_jobs_checked }} 份 ｜ 未结在制品作业: {{ monthEndCheckResult.unsettled_jobs_count }} 份
        </div>

        <el-table
          v-if="monthEndCheckResult.issues.length > 0"
          :data="monthEndCheckResult.issues"
          border
          size="small"
        >
          <el-table-column
            prop="severity"
            label="严重级别"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.severity === 'ERROR' ? 'danger' : 'warning'"
                size="small"
              >
                {{ row.severity === 'ERROR' ? '阻断拦截' : '财务警告' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="job_no"
            label="作业号"
            width="110"
          />
          <el-table-column
            prop="description"
            label="异常诊断原因"
            min-width="260"
          />
        </el-table>
      </div>

      <template #footer>
        <el-button @click="monthEndDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="danger"
          :disabled="!monthEndCheckResult || !monthEndCheckResult.can_close"
          :loading="monthEndClosing"
          @click="executeMonthEndClose"
        >
          确认封账归档
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { Plus, Cpu, Setting, Lock, Search, Refresh } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

// ==================== 1. 列表数据与筛选状态 ====================
const loading = ref(false)
const cardList = ref<any[]>([])
const totalCards = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const searchJobNo = ref('')

// 产成品物料选项缓存
const productOptions = ref<any[]>([])

const fetchProducts = async () => {
  try {
    const res = await api.get('/materials', { params: { category: 'CP', size: 100 } })
    if (res.data?.code === 0) {
      productOptions.value = res.data.data?.items || []
    }
  } catch (e) {
    console.warn('拉取产成品列表失败:', e)
  }
}

const fetchCards = async () => {
  loading.value = true
  try {
    const res = await api.get('/cost/cards', {
      params: {
        page: currentPage.value,
        size: pageSize.value,
        job_no: searchJobNo.value || undefined,
        settlement_status: filterStatus.value || undefined,
      },
    })
    if (res.data?.code === 0) {
      cardList.value = res.data.data?.items || []
      totalCards.value = res.data.data?.total || 0
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '加载成本卡片列表失败')
  } finally {
    loading.value = false
  }
}

// 顶部 KPI 聚合
const summaryMetrics = computed(() => {
  let totalRevenue = 0
  let totalActualCost = 0
  let totalStdCost = 0
  let totalGrossProfit = 0
  let totalVariance = 0

  cardList.value.forEach((c) => {
    totalRevenue += Number(c.revenue_amount || 0)
    totalActualCost += Number(c.actual_total_cost || 0)
    totalStdCost += Number(c.std_total_cost || 0)
    totalGrossProfit += Number(c.gross_profit || 0)
    totalVariance += Number(c.variance_amount || 0)
  })

  const avgGrossMargin = totalRevenue > 0 ? ((totalGrossProfit / totalRevenue) * 100).toFixed(2) : '0.00'

  return {
    totalRevenue,
    totalActualCost,
    totalStdCost,
    totalGrossProfit,
    totalVariance,
    avgGrossMargin,
  }
})

// ==================== 2. 凭证归集与完工结算 ====================
const handleCollect = async (row: any) => {
  try {
    const res = await api.post(`/cost/cards/${row.job_no}/collect`)
    if (res.data?.code === 0) {
      const data = res.data.data
      ElMessage.success(`归集完成！本次新增入账 ${data.new_items_collected} 笔凭证，累计实际成本 ¥${formatMoney(data.actual_total_cost)}`)
      fetchCards()
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '凭证归集失败')
  }
}

const handleSettle = (row: any) => {
  ElMessageBox.confirm(
    `确认对非标作业 [${row.job_no}] 执行完工实际成本结算结转？结转后将冻结变更。`,
    '完工结算确认',
    { confirmButtonText: '结转结算', cancelButtonText: '取消', type: 'warning' }
  ).then(async () => {
    try {
      const res = await api.post(`/cost/cards/${row.job_no}/settle`, {})
      if (res.data?.code === 0) {
        ElMessage.success(`作业 [${row.job_no}] 完工成本结算成功！`)
        fetchCards()
      }
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || '结算失败')
    }
  })
}

// ==================== 3. 凭证明细流水抽屉 ====================
const detailDrawerVisible = ref(false)
const currentCard = ref<any>(null)

const openDetailDrawer = async (row: any) => {
  try {
    const res = await api.get(`/cost/cards/${row.job_no}`)
    if (res.data?.code === 0) {
      currentCard.value = res.data.data
      detailDrawerVisible.value = true
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '加载凭证明细失败')
  }
}

// ==================== 4. 获利分析弹窗 (Job PnL) ====================
const pnlDialogVisible = ref(false)
const pnlStatement = ref<any>(null)

const openPnLDialog = async (row: any) => {
  try {
    const res = await api.get(`/cost/cards/${row.job_no}/pnl`)
    if (res.data?.code === 0) {
      pnlStatement.value = res.data.data
      pnlDialogVisible.value = true
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '加载获利分析失败')
  }
}

// ==================== 5. 标准成本卷积试算 ====================
const rollupDialogVisible = ref(false)
const rollupLoading = ref(false)
const rollupResult = ref<any>(null)
const rollupForm = reactive({
  material_id: undefined as number | undefined,
  quantity: 1,
})

const openRollupDialog = () => {
  rollupResult.value = null
  if (productOptions.value.length > 0 && !rollupForm.material_id) {
    rollupForm.material_id = productOptions.value[0].id
  }
  rollupDialogVisible.value = true
}

const executeRollup = async () => {
  if (!rollupForm.material_id) {
    ElMessage.warning('请选择核算产成品物料')
    return
  }
  rollupLoading.value = true
  try {
    const res = await api.post('/cost/rollup', {
      material_id: rollupForm.material_id,
      quantity: rollupForm.quantity,
    })
    if (res.data?.code === 0) {
      rollupResult.value = res.data.data
      ElMessage.success('标准成本卷积试算完成！')
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '卷积试算失败')
  } finally {
    rollupLoading.value = false
  }
}

// ==================== 6. 工段基准费率管理 ====================
const ratesDialogVisible = ref(false)
const ratesLoading = ref(false)
const ratesList = ref<any[]>([])

const fetchRates = async () => {
  ratesLoading.value = true
  try {
    const res = await api.get('/cost/rates')
    if (res.data?.code === 0) {
      ratesList.value = res.data.data || []
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '加载费率失败')
  } finally {
    ratesLoading.value = false
  }
}

const openRatesDialog = () => {
  fetchRates()
  ratesDialogVisible.value = true
}

const openAddRateDialog = () => {
  ElMessageBox.prompt('请输入新增工段/工作中心标识 (如 MACHINING, ASSEMBLY):', '新增费率', {
    confirmButtonText: '下一步',
    cancelButtonText: '取消',
  }).then(async ({ value }) => {
    if (!value) return
    try {
      await api.post('/cost/rates', {
        work_center: value.trim(),
        labor_rate_per_hour: 45.0,
        overhead_rate_per_hour: 25.0,
        effective_year_month: '2026-09',
        notes: '标准工时基准',
      })
      ElMessage.success('工段费率添加成功')
      fetchRates()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || '添加费率失败')
    }
  })
}

// ==================== 7. 新建成本卡片 ====================
const createCardDialogVisible = ref(false)
const createCardLoading = ref(false)
const cardFormRef = ref<FormInstance>()
const cardForm = reactive({
  job_no: '',
  material_id: undefined as number | undefined,
  plan_qty: 1,
  revenue_amount: 0,
  notes: '',
})

const cardFormRules: FormRules = {
  job_no: [{ required: true, message: '请输入非标作业号', trigger: 'blur' }],
  material_id: [{ required: true, message: '请选择产成品主物料', trigger: 'change' }],
  plan_qty: [{ required: true, message: '请输入计划台数', trigger: 'blur' }],
}

const openCreateCardDialog = () => {
  cardForm.job_no = ''
  cardForm.material_id = productOptions.value[0]?.id
  cardForm.plan_qty = 1
  cardForm.revenue_amount = 0
  cardForm.notes = ''
  createCardDialogVisible.value = true
}

const submitCreateCard = async () => {
  if (!cardFormRef.value) return
  await cardFormRef.value.validate(async (valid) => {
    if (!valid) return
    createCardLoading.value = true
    try {
      const res = await api.post('/cost/cards', cardForm)
      if (res.data?.code === 0) {
        ElMessage.success('非标作业成本卡片创建成功，标准成本已自动计算')
        createCardDialogVisible.value = false
        fetchCards()
      }
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || '创建失败')
    } finally {
      createCardLoading.value = false
    }
  })
}

// ==================== 8. 期末月结前置检查与封账 ====================
const monthEndDialogVisible = ref(false)
const monthEndChecking = ref(false)
const monthEndClosing = ref(false)
const monthEndYearMonth = ref('2026-09')
const monthEndCheckResult = ref<any>(null)

const openMonthEndDialog = () => {
  monthEndCheckResult.value = null
  monthEndDialogVisible.value = true
}

const checkMonthEnd = async () => {
  if (!monthEndYearMonth.value) {
    ElMessage.warning('请选择核算年月')
    return
  }
  monthEndChecking.value = true
  try {
    const res = await api.post('/cost/month-end/check', { year_month: monthEndYearMonth.value })
    if (res.data?.code === 0) {
      monthEndCheckResult.value = res.data.data
      if (res.data.data.can_close) {
        ElMessage.success('月结前置健康度检查通过！')
      } else {
        ElMessage.warning('检测到月结阻断项，请先整改')
      }
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '前置检查失败')
  } finally {
    monthEndChecking.value = false
  }
}

const executeMonthEndClose = () => {
  ElMessageBox.confirm(
    `警告：确认执行期间 [${monthEndYearMonth.value}] 月结封账？封账后该期间所有已结算作业成本卡片将被物理锁定只读！`,
    '期末月结高危操作',
    { confirmButtonText: '确认封账', cancelButtonText: '取消', type: 'error' }
  ).then(async () => {
    monthEndClosing.value = true
    try {
      const res = await api.post('/cost/month-end/close', { year_month: monthEndYearMonth.value, force: false })
      if (res.data?.code === 0) {
        ElMessage.success(`期间 [${monthEndYearMonth.value}] 成本月结封账成功！`)
        monthEndDialogVisible.value = false
        fetchCards()
      }
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || '封账失败')
    } finally {
      monthEndClosing.value = false
    }
  })
}

// ==================== 9. 格式化工具方法 ====================
const formatMoney = (val: any) => {
  if (val === null || val === undefined) return '0.00'
  return Number(val).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const formatDate = (val: any) => {
  if (!val) return '-'
  return String(val).replace('T', ' ').substring(0, 19)
}

const formatCategory = (cat: string) => {
  const map: Record<string, string> = {
    DIRECT_MATERIAL: '直接材料',
    SUBCONTRACT: '委外加工',
    DIRECT_LABOR: '直接人工',
    OVERHEAD: '制造费用分摊',
  }
  return map[cat] || cat
}

const getCategoryTagType = (cat: string) => {
  const map: Record<string, any> = {
    DIRECT_MATERIAL: 'primary',
    SUBCONTRACT: 'warning',
    DIRECT_LABOR: 'success',
    OVERHEAD: 'info',
  }
  return map[cat] || 'info'
}

onMounted(() => {
  fetchProducts()
  fetchCards()
})
</script>

<style scoped>
.cost-view-container {
  padding: 16px;
  background-color: #f5f7fa;
  min-height: calc(100vh - 100px);
}

.main-card {
  border-radius: 8px;
}

.kpi-row {
  margin-bottom: 16px;
}

.kpi-card {
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 14px 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.kpi-label {
  font-size: 13px;
  color: #909399;
  margin-bottom: 6px;
}

.kpi-value {
  font-size: 22px;
  font-weight: bold;
  color: #303133;
}

.kpi-sub {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.total-revenue .kpi-value {
  color: #409eff;
}

.total-profit .kpi-value {
  color: #67c23a;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 8px;
  border-bottom: 1px solid #ebeef5;
}

.left-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.right-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mat-cell {
  display: flex;
  flex-direction: column;
}

.mat-code {
  font-size: 12px;
  font-weight: bold;
  color: #303133;
}

.mat-name {
  font-size: 12px;
  color: #606266;
}

.text-danger {
  color: #f56c6c;
  font-weight: bold;
}

.text-success {
  color: #67c23a;
  font-weight: bold;
}

.pagination-bar {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.pnl-box {
  background: #f8f9fb;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 10px 12px;
  text-align: center;
}

.pnl-box-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.pnl-box-val {
  font-size: 16px;
  font-weight: bold;
}

.rollup-result-box {
  margin-top: 8px;
}
</style>
