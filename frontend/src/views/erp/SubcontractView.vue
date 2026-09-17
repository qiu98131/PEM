<template>
  <div class="subcontract-view-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <!-- 头部操作与搜索栏 -->
      <div class="action-bar">
        <div class="left-actions">
          <el-button
            type="primary"
            @click="openCreateDrawer"
          >
            <el-icon><Plus /></el-icon> 新建外协订单
          </el-button>
          <el-button
            type="success"
            @click="openMrpConvertDialog"
          >
            <el-icon><Cpu /></el-icon> MRP建议转委外
          </el-button>
          <el-radio-group
            v-model="filterStatus"
            size="small"
            @change="fetchOrders"
          >
            <el-radio-button value="">
              全部
            </el-radio-button>
            <el-radio-button value="DRAFT">
              草案
            </el-radio-button>
            <el-radio-button value="APPROVED">
              已批准
            </el-radio-button>
            <el-radio-button value="ISSUED">
              已发料
            </el-radio-button>
            <el-radio-button value="PARTIALLY_RECEIVED">
              部分回厂
            </el-radio-button>
            <el-radio-button value="COMPLETED">
              已完工
            </el-radio-button>
          </el-radio-group>
        </div>
        <div class="right-actions">
          <el-input
            v-model="searchOrderNo"
            placeholder="搜索外协订单号 (SCO-)..."
            clearable
            style="width: 220px;"
            @keyup.enter="fetchOrders"
            @clear="fetchOrders"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-input
            v-model="searchJobNo"
            placeholder="搜索非标作业号 (T26xxx)..."
            clearable
            style="width: 200px; margin-left: 8px;"
            @keyup.enter="fetchOrders"
            @clear="fetchOrders"
          />
          <el-button
            circle
            title="刷新"
            style="margin-left: 8px;"
            @click="fetchOrders"
          >
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 订单主表格 -->
      <el-table
        v-loading="loading"
        :data="orderList"
        stripe
        border
        style="width: 100%; margin-top: 14px;"
      >
        <!-- 展开行：展示加工明细与毛坯配料清单 -->
        <el-table-column
          type="expand"
          width="45"
        >
          <template #default="{ row }">
            <div class="expand-content">
              <div class="section-title">
                <el-icon><Operation /></el-icon> 加工工序与目标零件明细：
              </div>
              <el-table
                :data="row.lines || []"
                border
                size="small"
                style="width: 100%; margin-bottom: 12px;"
              >
                <el-table-column
                  prop="line_no"
                  label="行号"
                  width="55"
                  align="center"
                />
                <el-table-column
                  label="加工目标零件"
                  min-width="180"
                >
                  <template #default="{ row: l }">
                    <div style="font-weight: bold; color: #303133;">
                      {{ l.target_material_code }}
                    </div>
                    <div style="font-size: 12px; color: #909399;">
                      {{ l.target_material_name }}
                    </div>
                  </template>
                </el-table-column>
                <el-table-column
                  label="非标作业号"
                  width="130"
                  align="center"
                >
                  <template #default="{ row: l }">
                    <el-tag
                      v-if="l.job_no"
                      type="warning"
                      size="small"
                      effect="plain"
                    >
                      {{ l.job_no }}
                    </el-tag>
                    <span
                      v-else
                      style="color: #c0c4cc;"
                    >公共件</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="plan_qty"
                  label="计划加工量"
                  width="100"
                  align="right"
                >
                  <template #default="{ row: l }">
                    {{ l.plan_qty }} {{ l.unit }}
                  </template>
                </el-table-column>
                <el-table-column
                  label="回厂合格入库"
                  width="120"
                  align="right"
                >
                  <template #default="{ row: l }">
                    <span :style="{ color: l.completed_qty >= l.plan_qty ? '#67c23a' : '#e6a23c', fontWeight: 'bold' }">
                      {{ l.completed_qty }} / {{ l.plan_qty }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="unit_processing_fee"
                  label="加工单价(含税)"
                  width="120"
                  align="right"
                >
                  <template #default="{ row: l }">
                    ¥{{ l.unit_processing_fee.toFixed(2) }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="total_fee"
                  label="加工费总计"
                  width="110"
                  align="right"
                >
                  <template #default="{ row: l }">
                    ¥{{ l.total_fee.toFixed(2) }}
                  </template>
                </el-table-column>
                <el-table-column
                  prop="need_date"
                  label="要求交期"
                  width="110"
                  align="center"
                />
                <el-table-column
                  prop="process_requirement"
                  label="工序与公差标准"
                  min-width="160"
                  show-overflow-tooltip
                />
              </el-table>

              <!-- 配套发料毛坯清单 -->
              <div
                class="section-title"
                style="margin-top: 10px;"
              >
                <el-icon><Box /></el-icon> 配套供料毛坯/原材料明细 (凭证出库)：
              </div>
              <el-table
                :data="getFlatComponents(row)"
                border
                size="small"
                style="width: 100%;"
                empty-text="无需带料或暂未设置毛坯清单"
              >
                <el-table-column
                  prop="line_id"
                  label="对应加工行"
                  width="90"
                  align="center"
                />
                <el-table-column
                  label="毛坯物料编码/名称"
                  min-width="200"
                >
                  <template #default="{ row: c }">
                    <span style="font-weight: bold; color: #409eff;">{{ c.material_code }}</span>
                    <span style="margin-left: 8px; font-size: 12px; color: #606266;">{{ c.material_name }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="非标作业号"
                  width="120"
                  align="center"
                >
                  <template #default="{ row: c }">
                    <el-tag
                      v-if="c.job_no"
                      type="info"
                      size="small"
                    >
                      {{ c.job_no }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="required_qty"
                  label="定额需发量"
                  width="100"
                  align="right"
                >
                  <template #default="{ row: c }">
                    {{ c.required_qty }} {{ c.unit }}
                  </template>
                </el-table-column>
                <el-table-column
                  label="实际已发出量"
                  width="110"
                  align="right"
                >
                  <template #default="{ row: c }">
                    <span :style="{ color: c.issued_qty >= c.required_qty ? '#67c23a' : '#f56c6c', fontWeight: 'bold' }">
                      {{ c.issued_qty }}
                    </span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="发料状态"
                  width="100"
                  align="center"
                >
                  <template #default="{ row: c }">
                    <el-tag
                      :type="c.status === 'ISSUED' ? 'success' : 'warning'"
                      size="small"
                    >
                      {{ c.status === 'ISSUED' ? '已发出' : '待发出' }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="stock_movement_id"
                  label="出库凭证号"
                  width="130"
                  align="center"
                >
                  <template #default="{ row: c }">
                    <span v-if="c.stock_movement_id">MOV-{{ c.stock_movement_id }}</span>
                    <span
                      v-else
                      style="color: #c0c4cc;"
                    >-</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="notes"
                  label="发料备注"
                  min-width="120"
                  show-overflow-tooltip
                />
              </el-table>
            </div>
          </template>
        </el-table-column>

        <!-- 主表列 -->
        <el-table-column
          prop="order_no"
          label="外协单号"
          width="170"
          align="center"
        >
          <template #default="{ row }">
            <span style="font-family: monospace; font-weight: bold; color: #303133;">{{ row.order_no }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="title"
          label="外协加工主题"
          min-width="200"
          show-overflow-tooltip
        />
        <el-table-column
          label="加工商"
          width="150"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <el-icon style="vertical-align: -2px; margin-right: 4px;">
              <OfficeBuilding />
            </el-icon>
            {{ row.supplier_name || `供应商 #${row.supplier_id}` }}
          </template>
        </el-table-column>
        <el-table-column
          label="订单状态"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getStatusTagType(row.status)"
              effect="light"
            >
              {{ getStatusLabel(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="source_type"
          label="需求来源"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.source_type === 'MRP'"
              type="success"
              size="small"
            >
              MRP
            </el-tag>
            <el-tag
              v-else-if="row.source_type === 'WORK_ORDER'"
              type="info"
              size="small"
            >
              工单
            </el-tag>
            <el-tag
              v-else
              size="small"
            >
              手工
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="total_processing_fee"
          label="加工费总额"
          width="120"
          align="right"
        >
          <template #default="{ row }">
            <span style="font-weight: bold; color: #409eff;">¥{{ row.total_processing_fee.toFixed(2) }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="order_date"
          label="开单日期"
          width="110"
          align="center"
        />
        <el-table-column
          prop="buyer_name"
          label="经办人"
          width="100"
          align="center"
        />

        <!-- 操作栏 -->
        <el-table-column
          label="协同操作"
          width="260"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'DRAFT' || row.status === 'PENDING_APPROVAL'"
              link
              type="primary"
              size="small"
              @click="handleApprove(row)"
            >
              审批
            </el-button>

            <el-button
              v-if="['APPROVED', 'ISSUED', 'PARTIALLY_RECEIVED'].includes(row.status)"
              link
              type="warning"
              size="small"
              @click="openIssueDialog(row)"
            >
              毛坯发料
            </el-button>

            <el-button
              v-if="['APPROVED', 'ISSUED', 'PARTIALLY_RECEIVED'].includes(row.status)"
              link
              type="success"
              size="small"
              @click="openInspectDialog(row)"
            >
              质检入库
            </el-button>

            <el-button
              link
              type="info"
              size="small"
              @click="openSettlementDialog(row)"
            >
              对账台账
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <!-- 分页栏 -->
      <div class="pagination-bar">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="fetchOrders"
          @size-change="fetchOrders"
        />
      </div>
    </el-card>

    <!-- ==================== 1. 新建外协订单抽屉 ==================== -->
    <el-drawer
      v-model="createDrawerVisible"
      title="新建外协委外订单 (SCO)"
      size="70%"
      direction="rtl"
    >
      <el-form
        :model="createForm"
        label-width="110px"
      >
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="外协主题"
              required
            >
              <el-input
                v-model="createForm.title"
                placeholder="如: T26012 柱塞外协磨削与表面调质"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="委外加工商"
              required
            >
              <el-select
                v-model="createForm.supplier_id"
                placeholder="选择加工供应商"
                filterable
                style="width: 100%;"
              >
                <el-option
                  v-for="s in supplierList"
                  :key="s.id"
                  :label="`${s.supplier_name} (${s.supplier_code})`"
                  :value="s.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="开单日期">
              <el-date-picker
                v-model="createForm.order_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="币种">
              <el-input
                v-model="createForm.currency"
                disabled
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="技术标准说明">
          <el-input
            v-model="createForm.notes"
            type="textarea"
            :rows="2"
            placeholder="公差要求、粗糙度、检测技术规范等"
          />
        </el-form-item>

        <!-- 加工行动态维护 -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin: 16px 0 8px;">
          <div style="font-weight: bold; font-size: 14px; color: #303133;">
            <el-icon><List /></el-icon> 外协加工明细行 (支持多行及配料)：
          </div>
          <el-button
            type="primary"
            size="small"
            @click="addCreateLine"
          >
            <el-icon><Plus /></el-icon> 添加加工行
          </el-button>
        </div>

        <el-card
          v-for="(line, idx) in createForm.lines"
          :key="idx"
          shadow="never"
          style="margin-bottom: 12px; background: #fbfbfc;"
        >
          <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
            <span style="font-weight: bold; color: #409eff;">第 {{ idx + 1 }} 行</span>
            <el-button
              link
              type="danger"
              size="small"
              @click="removeCreateLine(idx)"
            >
              <el-icon><Delete /></el-icon> 删除该行
            </el-button>
          </div>

          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item
                label="目标物料ID"
                label-width="90px"
                required
              >
                <el-input-number
                  v-model="line.target_material_id"
                  :min="1"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item
                label="非标作业号"
                label-width="90px"
              >
                <el-input
                  v-model="line.job_no"
                  placeholder="如 T26012"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item
                label="加工数量"
                label-width="90px"
                required
              >
                <el-input-number
                  v-model="line.plan_qty"
                  :min="1"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="12">
            <el-col :span="8">
              <el-form-item
                label="单价(含税)"
                label-width="90px"
                required
              >
                <el-input-number
                  v-model="line.unit_processing_fee"
                  :min="0"
                  :precision="2"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item
                label="税率"
                label-width="90px"
              >
                <el-input-number
                  v-model="line.tax_rate"
                  :min="0"
                  :max="1"
                  :step="0.01"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
            <el-col :span="8">
              <el-form-item
                label="承诺交期"
                label-width="90px"
                required
              >
                <el-date-picker
                  v-model="line.need_date"
                  type="date"
                  value-format="YYYY-MM-DD"
                  style="width: 100%;"
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item
            label="工序要求"
            label-width="90px"
          >
            <el-input
              v-model="line.process_requirement"
              placeholder="如: 调质 HB240-280, 外圆留余量 0.5mm"
            />
          </el-form-item>

          <!-- 该行配料毛坯 -->
          <div style="background: #f4f4f5; padding: 8px 12px; border-radius: 4px; margin-top: 6px;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
              <span style="font-size: 13px; font-weight: bold; color: #606266;">供料毛坯明细</span>
              <el-button
                link
                type="primary"
                size="small"
                @click="addComponentToLine(line)"
              >
                <el-icon><Plus /></el-icon> 增加毛坯料
              </el-button>
            </div>
            <div
              v-for="(comp, cIdx) in line.components"
              :key="cIdx"
              style="display: flex; gap: 8px; margin-bottom: 6px;"
            >
              <el-input-number
                v-model="comp.material_id"
                placeholder="毛坯物料ID"
                :min="1"
                size="small"
                style="width: 140px;"
              />
              <el-input
                v-model="comp.job_no"
                placeholder="作业号"
                size="small"
                style="width: 110px;"
              />
              <el-input-number
                v-model="comp.required_qty"
                placeholder="定额数量"
                :min="1"
                size="small"
                style="width: 120px;"
              />
              <el-input
                v-model="comp.unit"
                placeholder="单位"
                size="small"
                style="width: 70px;"
              />
              <el-input
                v-model="comp.notes"
                placeholder="毛坯说明"
                size="small"
                style="flex: 1;"
              />
              <el-button
                link
                type="danger"
                size="small"
                @click="line.components.splice(cIdx, 1)"
              >
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </el-card>
      </el-form>

      <template #footer>
        <el-button @click="createDrawerVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitting"
          @click="submitCreateOrder"
        >
          立即创建
        </el-button>
      </template>
    </el-drawer>

    <!-- ==================== 2. MRP SUB 建议转外协单弹窗 ==================== -->
    <el-dialog
      v-model="mrpConvertVisible"
      title="承接 MRP 建议转外协委外加工单"
      width="550px"
    >
      <el-form label-width="120px">
        <el-form-item
          label="MRP 建议 ID"
          required
        >
          <el-input
            v-model="mrpConvertForm.idsInput"
            placeholder="输入 MRP 建议ID，多个逗号分隔如 101,102"
          />
        </el-form-item>
        <el-form-item
          label="委外加工商"
          required
        >
          <el-select
            v-model="mrpConvertForm.supplier_id"
            placeholder="选择加工供应商"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="s in supplierList"
              :key="s.id"
              :label="`${s.supplier_name} (${s.supplier_code})`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="委外订单主题">
          <el-input
            v-model="mrpConvertForm.title"
            placeholder="可选，留空将自动生成"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="mrpConvertVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitting"
          @click="submitMrpConvert"
        >
          开始转化
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 3. 委外毛坯发出调拨出库抽屉 (StockMovement OUT_SUBCONTRACT) ==================== -->
    <el-dialog
      v-model="issueDialogVisible"
      title="委外毛坯/原材料发出调拨出库 (凭证核销)"
      width="680px"
    >
      <div
        v-if="currentOrder"
        style="margin-bottom: 12px; font-size: 13px; color: #606266;"
      >
        外协单号：<strong>{{ currentOrder.order_no }}</strong> ｜ 加工商：<strong>{{ currentOrder.supplier_name }}</strong>
      </div>
      <el-table
        :data="issueItemList"
        border
        size="small"
      >
        <el-table-column
          prop="material_code"
          label="毛坯物料编码"
          min-width="150"
        />
        <el-table-column
          prop="material_name"
          label="毛坯名称"
          min-width="130"
        />
        <el-table-column
          prop="job_no"
          label="作业号"
          width="100"
          align="center"
        />
        <el-table-column
          label="定额/未发量"
          width="110"
          align="right"
        >
          <template #default="{ row }">
            {{ row.required_qty - row.issued_qty }} {{ row.unit }}
          </template>
        </el-table-column>
        <el-table-column
          label="本次发料数量"
          width="130"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.issue_qty"
              :min="0"
              :max="row.required_qty - row.issued_qty"
              size="small"
              style="width: 100%;"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="出库仓库"
          width="140"
        >
          <template #default="{ row }">
            <el-select
              v-model="row.warehouse_id"
              placeholder="选择仓库"
              size="small"
            >
              <el-option
                v-for="w in warehouseList"
                :key="w.id"
                :label="w.warehouse_name"
                :value="w.id"
              />
            </el-select>
          </template>
        </el-table-column>
      </el-table>
      <div style="margin-top: 12px;">
        <el-input
          v-model="issueNotes"
          placeholder="出库调拨摘要说明 (可选)"
        />
      </div>
      <template #footer>
        <el-button @click="issueDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitting"
          @click="submitIssue"
        >
          确认发料调拨出库
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 4. 外协回厂质检与凭证入库弹窗 (StockMovement IN_SUBCONTRACT) ==================== -->
    <el-dialog
      v-model="inspectDialogVisible"
      title="外协回厂质检与凭证入库过账"
      width="750px"
    >
      <div
        v-if="currentOrder"
        style="margin-bottom: 12px; font-size: 13px; color: #606266;"
      >
        外协单号：<strong>{{ currentOrder.order_no }}</strong> ｜ 加工商：<strong>{{ currentOrder.supplier_name }}</strong>
      </div>
      <el-table
        :data="inspectItemList"
        border
        size="small"
      >
        <el-table-column
          prop="target_material_code"
          label="加工目标零件"
          min-width="150"
        />
        <el-table-column
          prop="job_no"
          label="作业号"
          width="100"
          align="center"
        />
        <el-table-column
          label="未入库量"
          width="90"
          align="right"
        >
          <template #default="{ row }">
            {{ row.plan_qty - row.completed_qty }} {{ row.unit }}
          </template>
        </el-table-column>
        <el-table-column
          label="报检数"
          width="95"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.inspect_qty"
              :min="0"
              size="small"
              style="width: 100%;"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="合格数"
          width="95"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.qualified_qty"
              :min="0"
              size="small"
              style="width: 100%;"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="让步接收"
          width="95"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.concession_qty"
              :min="0"
              size="small"
              style="width: 100%;"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="报废退回"
          width="95"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.rejected_qty"
              :min="0"
              size="small"
              style="width: 100%;"
            />
          </template>
        </el-table-column>
        <el-table-column
          label="入库仓库"
          width="120"
        >
          <template #default="{ row }">
            <el-select
              v-model="row.warehouse_id"
              placeholder="仓库"
              size="small"
            >
              <el-option
                v-for="w in warehouseList"
                :key="w.id"
                :label="w.warehouse_name"
                :value="w.id"
              />
            </el-select>
          </template>
        </el-table-column>
      </el-table>
      <div style="margin-top: 12px;">
        <el-input
          v-model="inspectNotes"
          placeholder="质检检验说明 / 不合格缺陷说明 (可选)"
        />
      </div>
      <template #footer>
        <el-button @click="inspectDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="submitting"
          @click="submitInspect"
        >
          确认质检并入库
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 5. 加工费对账台账结算详情弹窗 ==================== -->
    <el-dialog
      v-model="settlementVisible"
      title="外协委外加工费结算对账台账"
      width="850px"
    >
      <div
        v-if="settlementData"
        class="settlement-container"
      >
        <el-descriptions
          :column="3"
          border
          size="small"
          style="margin-bottom: 14px;"
        >
          <el-descriptions-item label="外协单号">
            {{ settlementData.order_no }}
          </el-descriptions-item>
          <el-descriptions-item label="加工商">
            {{ settlementData.supplier_name }}
          </el-descriptions-item>
          <el-descriptions-item label="订单状态">
            <el-tag
              :type="getStatusTagType(settlementData.status)"
              size="small"
            >
              {{ getStatusLabel(settlementData.status) }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="订购总金额">
            <span style="font-weight: bold; color: #909399;">¥{{ settlementData.total_ordered_fee.toFixed(2) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="已完工应结金额">
            <span style="font-weight: bold; color: #67c23a; font-size: 16px;">¥{{ settlementData.total_completed_fee.toFixed(2) }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="结算税额">
            ¥{{ settlementData.total_tax_amount.toFixed(2) }}
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: bold; margin-bottom: 8px; font-size: 13px;">
          各行明细对账表：
        </div>
        <el-table
          :data="settlementData.lines"
          border
          size="small"
        >
          <el-table-column
            prop="line_no"
            label="行号"
            width="55"
            align="center"
          />
          <el-table-column
            prop="target_material_code"
            label="零件编码"
            min-width="160"
          />
          <el-table-column
            prop="job_no"
            label="作业号"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                v-if="row.job_no"
                type="warning"
                size="small"
              >
                {{ row.job_no }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="plan_qty"
            label="计划量"
            width="80"
            align="right"
          />
          <el-table-column
            prop="completed_qty"
            label="实收合格量"
            width="95"
            align="right"
          >
            <template #default="{ row }">
              <span style="font-weight: bold; color: #67c23a;">{{ row.completed_qty }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="unit_processing_fee"
            label="加工单价"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              ¥{{ row.unit_processing_fee.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column
            prop="ordered_fee"
            label="订购额"
            width="100"
            align="right"
          >
            <template #default="{ row }">
              ¥{{ row.ordered_fee.toFixed(2) }}
            </template>
          </el-table-column>
          <el-table-column
            prop="completed_fee"
            label="应结金额"
            width="110"
            align="right"
          >
            <template #default="{ row }">
              <span style="font-weight: bold; color: #409eff;">¥{{ row.completed_fee.toFixed(2) }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="settled_tax"
            label="税额"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              ¥{{ row.settled_tax.toFixed(2) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
      <template #footer>
        <el-button @click="settlementVisible = false">
          关闭
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Plus,
  Cpu,
  Refresh,
  Search,
  Operation,
  Box,
  OfficeBuilding,
  List,
  Delete
} from '@element-plus/icons-vue'
import api from '@/api'

// 状态字典
const statusMap: Record<string, { label: string; type: 'info' | 'warning' | 'primary' | 'success' | 'danger' }> = {
  DRAFT: { label: '草案', type: 'info' },
  PENDING_APPROVAL: { label: '待审批', type: 'warning' },
  APPROVED: { label: '已批准', type: 'primary' },
  ISSUED: { label: '已发料', type: 'warning' },
  PARTIALLY_RECEIVED: { label: '部分回厂', type: 'warning' },
  COMPLETED: { label: '已完工', type: 'success' },
  CANCELLED: { label: '已取消', type: 'danger' }
}

const getStatusLabel = (s: string) => statusMap[s]?.label || s
const getStatusTagType = (s: string) => statusMap[s]?.type || 'info'

// 列表与分页
const loading = ref(false)
const submitting = ref(false)
const orderList = ref<any[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const filterStatus = ref('')
const searchOrderNo = ref('')
const searchJobNo = ref('')

// 基础数据字典
const supplierList = ref<any[]>([])
const warehouseList = ref<any[]>([])

// 展平毛坯组件供嵌套表格显示
const getFlatComponents = (order: any) => {
  const comps: any[] = []
  if (order.lines) {
    for (const l of order.lines) {
      if (l.components) {
        for (const c of l.components) {
          comps.push({ ...c, line_no: l.line_no })
        }
      }
    }
  }
  return comps
}

// 刷新外协订单主列表
const fetchOrders = async () => {
  loading.value = true
  try {
    const res = await api.get('/subcontract/orders', {
      params: {
        page: currentPage.value,
        size: pageSize.value,
        status: filterStatus.value || undefined,
        order_no: searchOrderNo.value.trim() || undefined,
        job_no: searchJobNo.value.trim() || undefined
      }
    })
    orderList.value = res.items || []
    total.value = res.total || 0
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '加载外协订单失败')
  } finally {
    loading.value = false
  }
}

// 加载基础数据 (供应商、仓库)
const fetchBaseData = async () => {
  try {
    const sRes = await api.get('/partners/suppliers', { params: { size: 100 } })
    supplierList.value = sRes.items || []
  } catch (e) {
    console.error('获取供应商失败', e)
  }

  try {
    const wRes = await api.get('/partners/warehouses', { params: { size: 100 } })
    warehouseList.value = wRes.items || []
  } catch (e) {
    console.error('获取仓库失败', e)
  }
}

// 审批订单
const handleApprove = (row: any) => {
  ElMessageBox.confirm(`确认审批通过外协订单 [${row.order_no}] 吗？`, '外协审批', {
    confirmButtonText: '通过',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.post(`/subcontract/orders/${row.id}/approve`)
      ElMessage.success('订单审批通过')
      fetchOrders()
    } catch (err: any) {
      ElMessage.error(err.response?.data?.msg || '审批失败')
    }
  })
}

// ==================== 新建外协订单抽屉 ====================
const createDrawerVisible = ref(false)
const createForm = reactive({
  title: '',
  supplier_id: undefined as number | undefined,
  currency: 'CNY',
  order_date: new Date().toISOString().substring(0, 10),
  notes: '',
  lines: [] as any[]
})

const openCreateDrawer = () => {
  createForm.title = ''
  createForm.supplier_id = undefined
  createForm.notes = ''
  createForm.lines = [
    {
      target_material_id: 1,
      job_no: '',
      plan_qty: 10,
      unit: '件',
      unit_processing_fee: 50,
      tax_rate: 0.13,
      need_date: new Date().toISOString().substring(0, 10),
      process_requirement: '',
      components: []
    }
  ]
  createDrawerVisible.value = true
}

const addCreateLine = () => {
  createForm.lines.push({
    target_material_id: 1,
    job_no: '',
    plan_qty: 10,
    unit: '件',
    unit_processing_fee: 50,
    tax_rate: 0.13,
    need_date: new Date().toISOString().substring(0, 10),
    process_requirement: '',
    components: []
  })
}

const removeCreateLine = (idx: number) => {
  createForm.lines.splice(idx, 1)
}

const addComponentToLine = (line: any) => {
  line.components.push({
    material_id: 1,
    job_no: line.job_no || '',
    required_qty: line.plan_qty || 1,
    unit: '件',
    notes: ''
  })
}

const submitCreateOrder = async () => {
  if (!createForm.title) {
    ElMessage.warning('请输入外协主题')
    return
  }
  if (!createForm.supplier_id) {
    ElMessage.warning('请选择外协加工商')
    return
  }
  if (!createForm.lines || createForm.lines.length === 0) {
    ElMessage.warning('请至少添加一条加工明细')
    return
  }

  submitting.value = true
  try {
    await api.post('/subcontract/orders', createForm)
    ElMessage.success('外协委外订单创建成功')
    createDrawerVisible.value = false
    fetchOrders()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '创建外协订单失败')
  } finally {
    submitting.value = false
  }
}

// ==================== MRP 建议转化 ====================
const mrpConvertVisible = ref(false)
const mrpConvertForm = reactive({
  idsInput: '',
  supplier_id: undefined as number | undefined,
  title: ''
})

const openMrpConvertDialog = () => {
  mrpConvertForm.idsInput = ''
  mrpConvertForm.supplier_id = undefined
  mrpConvertForm.title = ''
  mrpConvertVisible.value = true
}

const submitMrpConvert = async () => {
  if (!mrpConvertForm.idsInput) {
    ElMessage.warning('请输入 MRP 建议 ID')
    return
  }
  if (!mrpConvertForm.supplier_id) {
    ElMessage.warning('请选择委外供应商')
    return
  }

  const ids = mrpConvertForm.idsInput
    .split(',')
    .map(s => parseInt(s.trim()))
    .filter(n => !isNaN(n))

  if (ids.length === 0) {
    ElMessage.warning('未能解析到合法的建议 ID')
    return
  }

  submitting.value = true
  try {
    await api.post('/subcontract/orders/convert-from-mrp', {
      mrp_suggestion_ids: ids,
      supplier_id: mrpConvertForm.supplier_id,
      title: mrpConvertForm.title.trim() || undefined
    })
    ElMessage.success('MRP 委外建议转化成功！')
    mrpConvertVisible.value = false
    fetchOrders()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '转化失败')
  } finally {
    submitting.value = false
  }
}

// ==================== 委外毛坯发料出库 ====================
const issueDialogVisible = ref(false)
const currentOrder = ref<any>(null)
const issueItemList = ref<any[]>([])
const issueNotes = ref('')

const openIssueDialog = (row: any) => {
  currentOrder.value = row
  issueNotes.value = ''
  const items: any[] = []
  const defaultWh = warehouseList.value.length > 0 ? warehouseList.value[0].id : 1

  if (row.lines) {
    for (const l of row.lines) {
      if (l.components) {
        for (const c of l.components) {
          const remain = c.required_qty - c.issued_qty
          if (remain > 0) {
            items.push({
              component_id: c.id,
              material_code: c.material_code,
              material_name: c.material_name,
              job_no: c.job_no,
              required_qty: c.required_qty,
              issued_qty: c.issued_qty,
              issue_qty: remain,
              unit: c.unit,
              warehouse_id: c.warehouse_id || defaultWh
            })
          }
        }
      }
    }
  }

  if (items.length === 0) {
    ElMessage.info('当前订单无待发料毛坯项')
    return
  }

  issueItemList.value = items
  issueDialogVisible.value = true
}

const submitIssue = async () => {
  if (!currentOrder.value) return
  const toSend = issueItemList.value.filter(i => i.issue_qty > 0)
  if (toSend.length === 0) {
    ElMessage.warning('请至少填报一项发料数量大于 0 的毛坯')
    return
  }

  submitting.value = true
  try {
    await api.post(`/subcontract/orders/${currentOrder.value.id}/issue`, {
      order_id: currentOrder.value.id,
      items: toSend.map(i => ({
        component_id: i.component_id,
        issue_qty: i.issue_qty,
        warehouse_id: i.warehouse_id
      })),
      notes: issueNotes.value.trim() || undefined
    })
    ElMessage.success('委外发料调拨出库成功，已生成凭证！')
    issueDialogVisible.value = false
    fetchOrders()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '发料出库失败')
  } finally {
    submitting.value = false
  }
}

// ==================== 外协回厂质检入库 ====================
const inspectDialogVisible = ref(false)
const inspectItemList = ref<any[]>([])
const inspectNotes = ref('')

const openInspectDialog = (row: any) => {
  currentOrder.value = row
  inspectNotes.value = ''
  const items: any[] = []
  const defaultWh = warehouseList.value.length > 0 ? warehouseList.value[0].id : 1

  if (row.lines) {
    for (const l of row.lines) {
      const remain = l.plan_qty - l.completed_qty
      if (remain > 0) {
        items.push({
          line_id: l.id,
          target_material_code: l.target_material_code,
          job_no: l.job_no,
          plan_qty: l.plan_qty,
          completed_qty: l.completed_qty,
          unit: l.unit,
          inspect_qty: remain,
          qualified_qty: remain,
          concession_qty: 0,
          rejected_qty: 0,
          warehouse_id: defaultWh
        })
      }
    }
  }

  if (items.length === 0) {
    ElMessage.info('当前订单所有加工行均已完工入库')
    return
  }

  inspectItemList.value = items
  inspectDialogVisible.value = true
}

const submitInspect = async () => {
  if (!currentOrder.value) return
  const toSend = inspectItemList.value.filter(i => (i.qualified_qty + i.concession_qty) > 0)
  if (toSend.length === 0) {
    ElMessage.warning('有效入库数量（合格+让步接收）必须大于 0')
    return
  }

  submitting.value = true
  try {
    await api.post(`/subcontract/orders/${currentOrder.value.id}/inspect`, {
      order_id: currentOrder.value.id,
      items: toSend.map(i => ({
        line_id: i.line_id,
        inspect_qty: i.inspect_qty,
        qualified_qty: i.qualified_qty,
        concession_qty: i.concession_qty,
        rejected_qty: i.rejected_qty,
        warehouse_id: i.warehouse_id,
        defect_desc: inspectNotes.value.trim() || undefined
      })),
      notes: inspectNotes.value.trim() || undefined
    })
    ElMessage.success('外协回厂质检入库成功，已生成入库凭证！')
    inspectDialogVisible.value = false
    fetchOrders()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '质检入库失败')
  } finally {
    submitting.value = false
  }
}

// ==================== 加工费对账台账 ====================
const settlementVisible = ref(false)
const settlementData = ref<any>(null)

const openSettlementDialog = async (row: any) => {
  try {
    const res = await api.get(`/subcontract/orders/${row.id}/settlement`)
    settlementData.value = res
    settlementVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.response?.data?.msg || '获取对账台账失败')
  }
}

onMounted(() => {
  fetchOrders()
  fetchBaseData()
})
</script>

<style scoped>
.subcontract-view-container {
  padding: 16px;
  background-color: #f0f2f5;
  min-height: calc(100vh - 84px);
}

.main-card {
  border-radius: 6px;
}

.action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.left-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.right-actions {
  display: flex;
  align-items: center;
}

.expand-content {
  padding: 12px 18px;
  background: #fdfdfd;
  border-left: 3px solid #409eff;
}

.section-title {
  font-size: 13px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 8px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.pagination-bar {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>
