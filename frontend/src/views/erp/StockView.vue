<template>
  <div class="stock-view-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <!-- 1. 顶部全厂库存宏观 KPI 看板 -->
      <el-row
        :gutter="16"
        class="kpi-row"
      >
        <el-col :span="6">
          <div class="kpi-card total-cat">
            <div class="kpi-label">
              在库物料品类数
            </div>
            <div class="kpi-value">
              {{ summaryMetrics.total_categories }} <span class="unit">种</span>
            </div>
            <div class="kpi-sub">
              覆盖自制件、采购件与成品
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="kpi-card total-stock">
            <div class="kpi-label">
              全厂实时库存总件数
            </div>
            <div class="kpi-value">
              {{ formatNumber(summaryMetrics.total_stock_count) }} <span class="unit">件</span>
            </div>
            <div class="kpi-sub">
              由底层凭证严格推导过账
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div
            class="kpi-card low-stock"
            :class="{ active: filterWarningStatus === 'LOW' }"
            @click="quickFilterStatus('LOW')"
          >
            <div class="kpi-label">
              低库存预警物料
            </div>
            <div class="kpi-value text-warning">
              {{ summaryMetrics.low_stock_count }} <span class="unit">种</span>
            </div>
            <div class="kpi-sub">
              低于安全库存线 (点击筛选)
            </div>
          </div>
        </el-col>
        <el-col :span="6">
          <div
            class="kpi-card empty-stock"
            :class="{ active: filterWarningStatus === 'EMPTY' }"
            @click="quickFilterStatus('EMPTY')"
          >
            <div class="kpi-label">
              缺料 / 零库存物料
            </div>
            <div class="kpi-value text-danger">
              {{ summaryMetrics.empty_stock_count }} <span class="unit">种</span>
            </div>
            <div class="kpi-sub">
              在库结存为 0 (点击筛选)
            </div>
          </div>
        </el-col>
      </el-row>

      <!-- 2. 主选项卡：实时库存台账、入库记录、出库记录、全部收发存流水 -->
      <el-tabs
        v-model="activeTab"
        type="card"
        @tab-change="handleTabChange"
      >
        <!-- ==================== Tab 1: 实时库存台账与预警 ==================== -->
        <el-tab-pane
          label="实时库存台账与预警"
          name="inventory"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openPostMovementDialog('IN')"
              >
                <el-icon><Plus /></el-icon> 快捷入库过账
              </el-button>
              <el-button
                type="danger"
                plain
                @click="openPostMovementDialog('OUT')"
              >
                <el-icon><Minus /></el-icon> 快捷出库过账
              </el-button>
              <el-button
                type="warning"
                plain
                :loading="batchInitLoading"
                @click="handleBatchInitMethodB"
              >
                <el-icon><MagicStick /></el-icon> 主物料转库存 (方式B)
              </el-button>
              <el-select
                v-model="filterWarehouse"
                placeholder="所属仓库"
                clearable
                style="width: 130px;"
                @change="fetchInventory"
              >
                <el-option
                  label="全部仓库"
                  value=""
                />
                <el-option
                  label="零件库"
                  value="零件库"
                />
                <el-option
                  label="配套库"
                  value="配套库"
                />
                <el-option
                  label="成品库"
                  value="成品库"
                />
              </el-select>
              <el-select
                v-model="filterCategory"
                placeholder="物料类别"
                clearable
                style="width: 140px;"
                @change="fetchInventory"
              >
                <el-option
                  label="全部类别"
                  value=""
                />
                <el-option
                  label="成品 (CP)"
                  value="CP"
                />
                <el-option
                  label="部件 (BJ)"
                  value="BJ"
                />
                <el-option
                  label="自制零件 (LJ)"
                  value="LJ"
                />
                <el-option
                  label="外购采购件 (WG)"
                  value="WG"
                />
                <el-option
                  label="标准件 (BZ)"
                  value="BZ"
                />
              </el-select>
              <el-radio-group
                v-model="filterWarningStatus"
                size="small"
                @change="fetchInventory"
              >
                <el-radio-button value="ALL">
                  全部
                </el-radio-button>
                <el-radio-button value="LOW">
                  低库存预警
                </el-radio-button>
                <el-radio-button value="EMPTY">
                  缺料零库存
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="right-actions">
              <el-input
                v-model="searchKeyword"
                placeholder="搜索物料编码 / 名称..."
                clearable
                style="width: 260px;"
                @keyup.enter="fetchInventory"
                @clear="fetchInventory"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-button
                :icon="Refresh"
                circle
                @click="fetchInventory"
              />
            </div>
          </div>

          <el-table
            v-loading="inventoryLoading"
            :data="inventoryList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="material_code"
              label="物料编码"
              width="180"
              fixed="left"
            >
              <template #default="{ row }">
                <el-link
                  type="primary"
                  style="font-weight: bold;"
                  @click="openMaterialSummaryDrawer(row)"
                >
                  {{ row.material_code }}
                </el-link>
              </template>
            </el-table-column>

            <el-table-column
              prop="material_name"
              label="物料名称"
              min-width="180"
            />

            <el-table-column
              prop="spec"
              label="规格型号 / 材质"
              min-width="160"
            >
              <template #default="{ row }">
                {{ row.spec || '-' }}
              </template>
            </el-table-column>

            <el-table-column
              prop="category"
              label="类别"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getCategoryTagType(row.category)"
                  size="small"
                >
                  {{ formatCategory(row.category) }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="warehouse_name"
              label="所属仓库"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.warehouse_name === '成品库'"
                  type="success"
                  effect="light"
                  size="small"
                >
                  {{ row.warehouse_name }}
                </el-tag>
                <el-tag
                  v-else-if="row.warehouse_name === '零件库'"
                  type="primary"
                  effect="light"
                  size="small"
                >
                  {{ row.warehouse_name }}
                </el-tag>
                <el-tag
                  v-else
                  type="warning"
                  effect="light"
                  size="small"
                >
                  {{ row.warehouse_name || '配套库' }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="warehouse_location"
              label="默认储位"
              width="160"
            >
              <template #default="{ row }">
                <span style="font-family: monospace; font-size: 13px;">{{ row.warehouse_location || '-' }}</span>
              </template>
            </el-table-column>

            <el-table-column
              prop="unit"
              label="单位"
              width="70"
              align="center"
            />

            <el-table-column
              prop="current_stock"
              label="实时在库结存"
              width="140"
              align="right"
            >
              <template #default="{ row }">
                <span
                  style="font-size: 15px; font-weight: bold;"
                  :class="row.current_stock <= 0 ? 'text-danger' : (row.current_stock < row.safety_stock ? 'text-warning' : '')"
                >
                  {{ formatNumber(row.current_stock) }}
                </span>
              </template>
            </el-table-column>

            <el-table-column
              prop="safety_stock"
              label="安全库存线"
              width="110"
              align="right"
            >
              <template #default="{ row }">
                {{ formatNumber(row.safety_stock) }}
              </template>
            </el-table-column>

            <el-table-column
              prop="stock_status"
              label="库存状态"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.stock_status === 'NORMAL'"
                  type="success"
                  size="small"
                >
                  库存充裕
                </el-tag>
                <el-tag
                  v-else-if="row.stock_status === 'LOW'"
                  type="warning"
                  effect="dark"
                  size="small"
                >
                  低库存预警
                </el-tag>
                <el-tag
                  v-else
                  type="danger"
                  effect="dark"
                  size="small"
                >
                  缺货零库存
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              label="估算结存货值"
              width="130"
              align="right"
            >
              <template #default="{ row }">
                ¥ {{ formatMoney(row.total_value) }}
              </template>
            </el-table-column>

            <el-table-column
              label="操作"
              width="200"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="openMaterialSummaryDrawer(row)"
                >
                  收发存明细
                </el-button>
                <el-button
                  type="success"
                  link
                  size="small"
                  @click="quickPostForMaterial(row, 'IN')"
                >
                  入库
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  @click="quickPostForMaterial(row, 'OUT')"
                >
                  出库
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-bar">
            <el-pagination
              v-model:current-page="inventoryPage"
              v-model:page-size="inventorySize"
              :page-sizes="[10, 20, 50, 100]"
              :total="inventoryTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchInventory"
              @current-change="fetchInventory"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 2: 入库记录流水 ==================== -->
        <el-tab-pane
          label="入库记录台账"
          name="inbound"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-radio-group
                v-model="inboundFilterType"
                size="small"
                @change="fetchMovements"
              >
                <el-radio-button value="">
                  全部入库
                </el-radio-button>
                <el-radio-button value="IN_PURCHASE">
                  采购收货入库
                </el-radio-button>
                <el-radio-button value="IN_FINISH_GOODS">
                  完工产出入库
                </el-radio-button>
                <el-radio-button value="IN_SUBCONTRACT">
                  外协回厂入库
                </el-radio-button>
                <el-radio-button value="IN_RETURN">
                  车间退料入库
                </el-radio-button>
                <el-radio-button value="ADJUST_IN">
                  盘盈调增
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="right-actions">
              <el-input
                v-model="movementKeyword"
                placeholder="搜索入库单号 (MOV-) / 物料 / 源单号..."
                clearable
                style="width: 280px;"
                @keyup.enter="fetchMovements"
                @clear="fetchMovements"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-button
                :icon="Refresh"
                circle
                @click="fetchMovements"
              />
            </div>
          </div>

          <el-table
            v-loading="movementLoading"
            :data="movementList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="movement_no"
              label="入库凭证单号"
              width="170"
              fixed="left"
            >
              <template #default="{ row }">
                <el-tag
                  type="success"
                  effect="plain"
                  style="font-weight: bold;"
                >
                  {{ row.movement_no }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="movement_type"
              label="入库类型"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="success"
                  size="small"
                >
                  {{ formatMovementType(row.movement_type) }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="material_code"
              label="物料编码"
              width="170"
            />
            <el-table-column
              prop="material_name"
              label="物料名称"
              min-width="160"
            />

            <el-table-column
              prop="quantity"
              label="入库数量"
              width="120"
              align="right"
            >
              <template #default="{ row }">
                <span
                  class="text-success"
                  style="font-weight: bold; font-size: 14px;"
                >
                  +{{ formatNumber(row.quantity) }} {{ row.unit }}
                </span>
              </template>
            </el-table-column>

            <el-table-column
              label="结存变化 (过账前 ➔ 过账后)"
              width="190"
              align="center"
            >
              <template #default="{ row }">
                {{ formatNumber(row.before_stock) }} ➔ <span style="font-weight: bold; color: #67c23a;">{{ formatNumber(row.after_stock) }}</span> {{ row.unit }}
              </template>
            </el-table-column>

            <el-table-column
              prop="source_doc_no"
              label="关联源单号"
              width="160"
            >
              <template #default="{ row }">
                {{ row.source_doc_no || '-' }}
              </template>
            </el-table-column>

            <el-table-column
              prop="warehouse_location"
              label="库位"
              width="100"
            />
            <el-table-column
              prop="operator_name"
              label="经办人"
              width="110"
            />

            <el-table-column
              prop="movement_time"
              label="入库时间"
              width="160"
            >
              <template #default="{ row }">
                {{ formatDate(row.movement_time) }}
              </template>
            </el-table-column>

            <el-table-column
              prop="notes"
              label="备注说明"
              min-width="140"
            />
          </el-table>

          <div class="pagination-bar">
            <el-pagination
              v-model:current-page="movementPage"
              v-model:page-size="movementSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="movementTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchMovements"
              @current-change="fetchMovements"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 3: 出库记录流水 ==================== -->
        <el-tab-pane
          label="出库记录台账"
          name="outbound"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-radio-group
                v-model="outboundFilterType"
                size="small"
                @change="fetchMovements"
              >
                <el-radio-button value="">
                  全部出库
                </el-radio-button>
                <el-radio-button value="OUT_WORK_ORDER">
                  车间领料出库
                </el-radio-button>
                <el-radio-button value="OUT_SUBCONTRACT">
                  外协毛坯发出
                </el-radio-button>
                <el-radio-button value="OUT_SCRAP">
                  质检报废出库
                </el-radio-button>
                <el-radio-button value="ADJUST_OUT">
                  盘亏调减
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="right-actions">
              <el-input
                v-model="movementKeyword"
                placeholder="搜索出库单号 (MOV-) / 物料 / 工单号..."
                clearable
                style="width: 280px;"
                @keyup.enter="fetchMovements"
                @clear="fetchMovements"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-button
                :icon="Refresh"
                circle
                @click="fetchMovements"
              />
            </div>
          </div>

          <el-table
            v-loading="movementLoading"
            :data="movementList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="movement_no"
              label="出库凭证单号"
              width="170"
              fixed="left"
            >
              <template #default="{ row }">
                <el-tag
                  type="danger"
                  effect="plain"
                  style="font-weight: bold;"
                >
                  {{ row.movement_no }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="movement_type"
              label="出库类型"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="danger"
                  size="small"
                >
                  {{ formatMovementType(row.movement_type) }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="material_code"
              label="物料编码"
              width="170"
            />
            <el-table-column
              prop="material_name"
              label="物料名称"
              min-width="160"
            />

            <el-table-column
              prop="quantity"
              label="出库数量"
              width="120"
              align="right"
            >
              <template #default="{ row }">
                <span
                  class="text-danger"
                  style="font-weight: bold; font-size: 14px;"
                >
                  {{ formatNumber(row.quantity) }} {{ row.unit }}
                </span>
              </template>
            </el-table-column>

            <el-table-column
              label="结存变化 (过账前 ➔ 过账后)"
              width="190"
              align="center"
            >
              <template #default="{ row }">
                {{ formatNumber(row.before_stock) }} ➔ <span style="font-weight: bold; color: #f56c6c;">{{ formatNumber(row.after_stock) }}</span> {{ row.unit }}
              </template>
            </el-table-column>

            <el-table-column
              prop="source_doc_no"
              label="关联源单号 (工单/外协)"
              width="170"
            >
              <template #default="{ row }">
                {{ row.source_doc_no || '-' }}
              </template>
            </el-table-column>

            <el-table-column
              prop="warehouse_location"
              label="库位"
              width="100"
            />
            <el-table-column
              prop="operator_name"
              label="经办人"
              width="110"
            />

            <el-table-column
              prop="movement_time"
              label="出库时间"
              width="160"
            >
              <template #default="{ row }">
                {{ formatDate(row.movement_time) }}
              </template>
            </el-table-column>

            <el-table-column
              prop="notes"
              label="备注说明"
              min-width="140"
            />
          </el-table>

          <div class="pagination-bar">
            <el-pagination
              v-model:current-page="movementPage"
              v-model:page-size="movementSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="movementTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchMovements"
              @current-change="fetchMovements"
            />
          </div>
        </el-tab-pane>

        <!-- ==================== Tab 4: 全部收发存流水 ==================== -->
        <el-tab-pane
          label="全部收发存流水台账"
          name="all"
        >
          <div class="action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openPostMovementDialog('IN')"
              >
                <el-icon><Plus /></el-icon> 登记入库凭证
              </el-button>
              <el-button
                type="danger"
                plain
                @click="openPostMovementDialog('OUT')"
              >
                <el-icon><Minus /></el-icon> 登记出库凭证
              </el-button>
            </div>
            <div class="right-actions">
              <el-input
                v-model="movementKeyword"
                placeholder="搜索单号 / 物料 / 单据 / 经办人..."
                clearable
                style="width: 280px;"
                @keyup.enter="fetchMovements"
                @clear="fetchMovements"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-button
                :icon="Refresh"
                circle
                @click="fetchMovements"
              />
            </div>
          </div>

          <el-table
            v-loading="movementLoading"
            :data="movementList"
            border
            stripe
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="movement_no"
              label="凭证单号"
              width="170"
              fixed="left"
            />
            <el-table-column
              prop="movement_type"
              label="移动类型"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.quantity > 0 ? 'success' : 'danger'"
                  size="small"
                >
                  {{ formatMovementType(row.movement_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="material_code"
              label="物料编码"
              width="170"
            />
            <el-table-column
              prop="material_name"
              label="物料名称"
              min-width="160"
            />
            <el-table-column
              prop="quantity"
              label="变动数量"
              width="120"
              align="right"
            >
              <template #default="{ row }">
                <span
                  :class="row.quantity > 0 ? 'text-success' : 'text-danger'"
                  style="font-weight: bold;"
                >
                  {{ row.quantity > 0 ? '+' : '' }}{{ formatNumber(row.quantity) }} {{ row.unit }}
                </span>
              </template>
            </el-table-column>
            <el-table-column
              label="结存变化"
              width="170"
              align="center"
            >
              <template #default="{ row }">
                {{ formatNumber(row.before_stock) }} ➔ <b>{{ formatNumber(row.after_stock) }}</b>
              </template>
            </el-table-column>
            <el-table-column
              prop="source_doc_no"
              label="关联源单号"
              width="160"
            />
            <el-table-column
              prop="operator_name"
              label="经办人"
              width="100"
            />
            <el-table-column
              prop="movement_time"
              label="过账时间"
              width="160"
            >
              <template #default="{ row }">
                {{ formatDate(row.movement_time) }}
              </template>
            </el-table-column>
            <el-table-column
              prop="notes"
              label="凭证摘要"
              min-width="140"
            />
          </el-table>

          <div class="pagination-bar">
            <el-pagination
              v-model:current-page="movementPage"
              v-model:page-size="movementSize"
              :page-sizes="[10, 20, 50, 100]"
              :total="movementTotal"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchMovements"
              @current-change="fetchMovements"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 3. 抽屉：单物料收发存汇总与最近流水 -->
    <el-drawer
      v-model="summaryDrawerVisible"
      :title="`物料 [${selectedMaterialSummary?.material_code}] 收发存时间线台账`"
      size="60%"
      destroy-on-close
    >
      <div
        v-if="selectedMaterialSummary"
        class="drawer-summary-content"
      >
        <el-descriptions
          border
          :column="3"
          size="small"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="物料名称">
            {{ selectedMaterialSummary.material_name }}
          </el-descriptions-item>
          <el-descriptions-item label="基本单位">
            {{ selectedMaterialSummary.unit }}
          </el-descriptions-item>
          <el-descriptions-item label="当前实时结存">
            <span style="font-size: 16px; font-weight: bold; color: #409eff;">
              {{ formatNumber(selectedMaterialSummary.current_stock) }} {{ selectedMaterialSummary.unit }}
            </span>
          </el-descriptions-item>
          <el-descriptions-item label="累计入库总量">
            <span
              class="text-success"
              style="font-weight: bold;"
            >+{{ formatNumber(selectedMaterialSummary.total_in) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="累计出库总量">
            <span
              class="text-danger"
              style="font-weight: bold;"
            >-{{ formatNumber(selectedMaterialSummary.total_out) }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: bold; margin-bottom: 8px; font-size: 13px;">
          最近收发存变动记录流水 (MSEG 凭证)
        </div>
        <el-table
          :data="selectedMaterialSummary.recent_movements || []"
          border
          stripe
          size="small"
        >
          <el-table-column
            prop="movement_no"
            label="凭证号"
            width="160"
          />
          <el-table-column
            prop="movement_type"
            label="移动类型"
            width="120"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.quantity > 0 ? 'success' : 'danger'"
                size="small"
              >
                {{ formatMovementType(row.movement_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="quantity"
            label="变动数量"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              <span :class="row.quantity > 0 ? 'text-success' : 'text-danger'">
                {{ row.quantity > 0 ? '+' : '' }}{{ formatNumber(row.quantity) }}
              </span>
            </template>
          </el-table-column>
          <el-table-column
            label="结存变化"
            width="140"
            align="center"
          >
            <template #default="{ row }">
              {{ row.before_stock }} ➔ {{ row.after_stock }}
            </template>
          </el-table-column>
          <el-table-column
            prop="source_doc_no"
            label="关联源单"
            width="150"
          />
          <el-table-column
            prop="movement_time"
            label="发生时间"
            width="150"
          >
            <template #default="{ row }">
              {{ formatDate(row.movement_time) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 4. 弹窗：出入库凭证过账 -->
    <el-dialog
      v-model="postDialogVisible"
      :title="postDialogMode === 'IN' ? '登记入库凭证过账 (Goods Inbound Post)' : '登记出库凭证过账 (Goods Outbound Post)'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="postFormRef"
        :model="postForm"
        :rules="postFormRules"
        label-width="120px"
      >
        <el-form-item
          label="目标物料"
          prop="material_id"
        >
          <el-select
            v-model="postForm.material_id"
            filterable
            remote
            :remote-method="searchMaterialsRemote"
            :loading="materialSearchLoading"
            placeholder="输入物料编码或名称搜索..."
            style="width: 100%;"
            @change="handleSelectMaterial"
          >
            <el-option
              v-for="m in allMaterialsOptions"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="移动凭证类型"
          prop="movement_type"
        >
          <el-select
            v-model="postForm.movement_type"
            style="width: 100%;"
          >
            <template v-if="postDialogMode === 'IN'">
              <el-option
                label="采购收货入库 (IN_PURCHASE)"
                value="IN_PURCHASE"
              />
              <el-option
                label="产成品完工入库 (IN_FINISH_GOODS)"
                value="IN_FINISH_GOODS"
              />
              <el-option
                label="外协回厂入库 (IN_SUBCONTRACT)"
                value="IN_SUBCONTRACT"
              />
              <el-option
                label="车间退料入库 (IN_RETURN)"
                value="IN_RETURN"
              />
              <el-option
                label="期初建账入库 (INITIAL_STOCK)"
                value="INITIAL_STOCK"
              />
              <el-option
                label="盘点调账盘盈 (ADJUST_IN)"
                value="ADJUST_IN"
              />
            </template>
            <template v-else>
              <el-option
                label="车间生产领料出库 (OUT_WORK_ORDER)"
                value="OUT_WORK_ORDER"
              />
              <el-option
                label="委外外协毛坯发出 (OUT_SUBCONTRACT)"
                value="OUT_SUBCONTRACT"
              />
              <el-option
                label="质检报废出库 (OUT_SCRAP)"
                value="OUT_SCRAP"
              />
              <el-option
                label="盘点调账盘亏 (ADJUST_OUT)"
                value="ADJUST_OUT"
              />
            </template>
          </el-select>
        </el-form-item>

        <el-form-item
          label="变动数量"
          prop="quantity"
        >
          <el-input-number
            v-model="postForm.quantity"
            :min="0.001"
            :precision="2"
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item label="库位标识">
          <el-input
            v-model="postForm.warehouse_location"
            placeholder="如 A-01-02"
          />
        </el-form-item>

        <el-form-item label="批次号">
          <el-input
            v-model="postForm.batch_no"
            placeholder="选填，如 B20260901"
          />
        </el-form-item>

        <el-form-item label="关联源单号">
          <el-input
            v-model="postForm.source_doc_no"
            placeholder="如工单号 WO-xxx / 采购单号 PO-xxx"
          />
        </el-form-item>

        <el-form-item label="凭证摘要说明">
          <el-input
            v-model="postForm.notes"
            type="textarea"
            :rows="2"
            placeholder="出入库经办说明与依据..."
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="postDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="posting"
          @click="submitPostMovement"
        >
          确认过账写入凭证
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { Plus, Minus, Search, Refresh, MagicStick } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

const route = useRoute()

// ==================== 1. Tab 控制与宏观 KPI ====================
const activeTab = ref('inventory')

const summaryMetrics = reactive({
  total_categories: 0,
  total_stock_count: 0,
  low_stock_count: 0,
  empty_stock_count: 0,
})

// ==================== 2. Tab 1: 实时库存台账 ====================
const inventoryLoading = ref(false)
const inventoryList = ref<any[]>([])
const inventoryTotal = ref(0)
const inventoryPage = ref(1)
const inventorySize = ref(20)
const filterWarehouse = ref((route.query.warehouse as string) || '')
const filterCategory = ref('')
const filterWarningStatus = ref('ALL')
const searchKeyword = ref('')
const allMaterialsOptions = ref<any[]>([])
const materialSearchLoading = ref(false)
const batchInitLoading = ref(false)

const searchMaterialsRemote = async (query: string) => {
  if (!query || !query.trim()) {
    fetchAllMaterialOptions()
    return
  }
  materialSearchLoading.value = true
  try {
    const res: any = await api.get('/materials', { params: { keyword: query.trim(), size: 50 } })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    allMaterialsOptions.value = data.items || []
  } catch (e) {
    console.warn('远程搜索物料失败:', e)
  } finally {
    materialSearchLoading.value = false
  }
}

watch(
  () => route.query.warehouse,
  (w) => {
    filterWarehouse.value = (w as string) || ''
    inventoryPage.value = 1
    fetchInventory()
  }
)

const quickFilterStatus = (status: string) => {
  activeTab.value = 'inventory'
  filterWarningStatus.value = filterWarningStatus.value === status ? 'ALL' : status
  fetchInventory()
}

const fetchAllMaterialOptions = async () => {
  try {
    const res: any = await api.get('/materials', { params: { size: 200 } })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    allMaterialsOptions.value = data.items || (Array.isArray(res) ? res : [])
  } catch (e) {
    console.warn('拉取物料选项失败:', e)
  }
}

const fetchInventory = async () => {
  inventoryLoading.value = true
  try {
    const res: any = await api.get('/stock-movements/inventory', {
      params: {
        page: inventoryPage.value,
        size: inventorySize.value,
        warehouse: filterWarehouse.value || undefined,
        category: filterCategory.value || undefined,
        warning_status: filterWarningStatus.value !== 'ALL' ? filterWarningStatus.value : undefined,
        keyword: searchKeyword.value || undefined,
      },
    })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    inventoryList.value = data.items || []
    inventoryTotal.value = data.total || 0
    if (data.summary) {
      Object.assign(summaryMetrics, data.summary)
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e?.message || '加载实时库存台账失败')
  } finally {
    inventoryLoading.value = false
  }
}

const handleBatchInitMethodB = async () => {
  try {
    await ElMessageBox.confirm(
      '系统将自动执行方式B主物料期初建账规则：\n' +
      '1. 自制件/部件/外协件 (LJ/BJ/WX) ➔ 零件库 (50件，库位 CW-A01-01)\n' +
      '2. 外购件/标准件 (WG/BZ) ➔ 配套库 (200件，库位 CW-PT01-01)\n' +
      '3. 成品 (CP) ➔ 成品库 (10台，库位 CW-CP01-01)\n\n' +
      '仅对当前零库存物料生效，自动补齐缺失工程版本并原子过账不可篡改期初凭证。确认执行吗？',
      '主物料批量转入库存 (方式B)',
      {
        confirmButtonText: '立即执行建账',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )

    batchInitLoading.value = true
    const res: any = await api.post('/stock-movements/batch-init-method-b')
    const data = res?.total_initialized !== undefined ? res : (res?.data?.data || res?.data || {})
    ElMessage.success(`主物料期初建账成功！共转入 ${data.total_initialized ?? 0} 种物料，累计入库 ${data.total_pieces ?? 0} 件`)
    await fetchInventory()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.msg || e?.message || '批量建账失败')
    }
  } finally {
    batchInitLoading.value = false
  }
}

// ==================== 3. Tab 2/3/4: 出入库凭证流水 ====================
const movementLoading = ref(false)
const movementList = ref<any[]>([])
const movementTotal = ref(0)
const movementPage = ref(1)
const movementSize = ref(20)
const inboundFilterType = ref('')
const outboundFilterType = ref('')
const movementKeyword = ref('')

const fetchMovements = async () => {
  movementLoading.value = true
  try {
    let typeGroup: string | undefined = undefined
    let mType: string | undefined = undefined

    if (activeTab.value === 'inbound') {
      typeGroup = 'IN'
      mType = inboundFilterType.value || undefined
    } else if (activeTab.value === 'outbound') {
      typeGroup = 'OUT'
      mType = outboundFilterType.value || undefined
    }

    const res: any = await api.get('/stock-movements', {
      params: {
        page: movementPage.value,
        size: movementSize.value,
        type_group: typeGroup,
        movement_type: mType,
        keyword: movementKeyword.value || undefined,
      },
    })
    const data = res?.items !== undefined ? res : (res?.data?.data || res?.data || {})
    movementList.value = data.items || []
    movementTotal.value = data.total || 0
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e?.message || '加载出入库流水失败')
  } finally {
    movementLoading.value = false
  }
}

const handleTabChange = (tabName: any) => {
  if (tabName === 'inventory') {
    fetchInventory()
  } else {
    movementPage.value = 1
    movementKeyword.value = ''
    fetchMovements()
  }
}

// ==================== 4. 单物料收发存明细抽屉 ====================
const summaryDrawerVisible = ref(false)
const selectedMaterialSummary = ref<any>(null)

const openMaterialSummaryDrawer = async (row: any) => {
  try {
    const res: any = await api.get(`/stock-movements/material/${row.material_id}/summary`)
    const data = res?.material !== undefined ? res : (res?.data?.data || res?.data || {})
    selectedMaterialSummary.value = data
    summaryDrawerVisible.value = true
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e?.message || '拉取物料收发存明细失败')
  }
}

// ==================== 5. 快捷出入库凭证过账弹窗 ====================
const postDialogVisible = ref(false)
const postDialogMode = ref<'IN' | 'OUT'>('IN')
const posting = ref(false)
const postFormRef = ref<FormInstance>()
const postForm = reactive({
  material_id: undefined as number | undefined,
  movement_type: 'IN_PURCHASE',
  quantity: 1,
  unit: '件',
  warehouse_location: 'A-01-01',
  batch_no: '',
  source_doc_no: '',
  notes: '',
})

const postFormRules: FormRules = {
  material_id: [{ required: true, message: '请选择物料', trigger: 'change' }],
  movement_type: [{ required: true, message: '请选择移动类型', trigger: 'change' }],
  quantity: [{ required: true, message: '请输入数量', trigger: 'blur' }],
}

const openPostMovementDialog = (mode: 'IN' | 'OUT') => {
  postDialogMode.value = mode
  postForm.material_id = undefined
  postForm.movement_type = mode === 'IN' ? 'IN_PURCHASE' : 'OUT_WORK_ORDER'
  postForm.quantity = 1
  postForm.batch_no = ''
  postForm.source_doc_no = ''
  postForm.notes = ''
  postDialogVisible.value = true
}

const quickPostForMaterial = (row: any, mode: 'IN' | 'OUT') => {
  postDialogMode.value = mode
  postForm.material_id = row.material_id
  postForm.unit = row.unit || '件'
  postForm.movement_type = mode === 'IN' ? 'IN_PURCHASE' : 'OUT_WORK_ORDER'
  postForm.quantity = 1
  const cat = (row.category || '').toUpperCase()
  postForm.warehouse_location =
    row.warehouse_location ||
    (cat === 'CP' ? 'CW-CP01-01' : ['LJ', 'BJ', 'WX'].includes(cat) ? 'CW-A01-01' : 'CW-PT01-01')
  postForm.batch_no = ''
  postForm.source_doc_no = ''
  postForm.notes = `快捷${mode === 'IN' ? '入库' : '出库'}`
  if (!allMaterialsOptions.value.some((it) => it.id === row.material_id)) {
    allMaterialsOptions.value.unshift({
      id: row.material_id,
      code: row.material_code,
      name: row.material_name,
      unit: row.unit,
      category: row.category,
    })
  }
  postDialogVisible.value = true
}

const handleSelectMaterial = (matId: number) => {
  const m = allMaterialsOptions.value.find((it) => it.id === matId)
  if (m) {
    postForm.unit = m.unit || '件'
    const cat = (m.category || '').toUpperCase()
    if (cat === 'CP') {
      postForm.warehouse_location = 'CW-CP01-01'
    } else if (['LJ', 'BJ', 'WX'].includes(cat)) {
      postForm.warehouse_location = 'CW-A01-01'
    } else {
      postForm.warehouse_location = 'CW-PT01-01'
    }
  }
}

const submitPostMovement = async () => {
  if (!postFormRef.value) return
  await postFormRef.value.validate(async (valid) => {
    if (!valid) return
    posting.value = true
    try {
      const res: any = await api.post('/stock-movements', {
        material_id: postForm.material_id,
        movement_type: postForm.movement_type,
        quantity: postForm.quantity,
        unit: postForm.unit,
        warehouse_location: postForm.warehouse_location,
        batch_no: postForm.batch_no || undefined,
        source_doc_no: postForm.source_doc_no || undefined,
        source_doc_type: 'MANUAL',
        notes: postForm.notes || undefined,
      })
      ElMessage.success('凭证过账成功！实时结存已更新。')
      postDialogVisible.value = false
      fetchInventory()
      if (activeTab.value !== 'inventory') {
        fetchMovements()
      }
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || e?.message || '过账失败')
    } finally {
      posting.value = false
    }
  })
}

// ==================== 6. 格式化工具方法 ====================
const formatNumber = (val: any) => {
  if (val === null || val === undefined) return '0'
  return Number(val).toLocaleString('zh-CN', { maximumFractionDigits: 2 })
}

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
    CP: '产成品',
    BJ: '部件',
    LJ: '零件',
    WG: '外购件',
    BZ: '标准件',
  }
  return map[cat] || cat || '-'
}

const getCategoryTagType = (cat: string) => {
  const map: Record<string, any> = {
    CP: 'primary',
    BJ: 'success',
    LJ: 'warning',
    WG: 'info',
    BZ: '',
  }
  return map[cat] || 'info'
}

const formatMovementType = (type: string) => {
  const map: Record<string, string> = {
    IN_PURCHASE: '采购入库 (+)',
    IN_FINISH_GOODS: '完工入库 (+)',
    IN_SUBCONTRACT: '外协回厂 (+)',
    IN_RETURN: '车间退料 (+)',
    INITIAL_STOCK: '期初建账 (+)',
    ADJUST_IN: '盘盈调增 (+)',
    OUT_WORK_ORDER: '生产领料 (-)',
    OUT_SUBCONTRACT: '外协发出 (-)',
    OUT_SCRAP: '质检报废 (-)',
    ADJUST_OUT: '盘亏调减 (-)',
  }
  return map[type] || type
}

onMounted(() => {
  fetchAllMaterialOptions()
  fetchInventory()
})
</script>

<style scoped>
.stock-view-container {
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
  transition: all 0.2s ease;
}

.kpi-card.low-stock,
.kpi-card.empty-stock {
  cursor: pointer;
}

.kpi-card.low-stock:hover,
.kpi-card.empty-stock:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 10px rgba(0, 0, 0, 0.08);
}

.kpi-card.active {
  border-color: #409eff;
  background-color: #ecf5ff;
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

.kpi-value .unit {
  font-size: 13px;
  font-weight: normal;
  color: #909399;
}

.kpi-sub {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}

.total-cat .kpi-value {
  color: #409eff;
}

.total-stock .kpi-value {
  color: #67c23a;
}

.text-warning {
  color: #e6a23c;
}

.text-danger {
  color: #f56c6c;
}

.text-success {
  color: #67c23a;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding: 10px 0;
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

.pagination-bar {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.drawer-summary-content {
  padding: 4px;
}
</style>
