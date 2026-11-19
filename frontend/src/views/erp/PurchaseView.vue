<template>
  <div class="purchase-view-container">
    <el-card
      shadow="never"
      class="main-card"
    >
      <el-tabs
        v-model="activeTab"
        class="purchase-tabs"
        @tab-change="handleTabChange"
      >
        <!-- ==================== TAB 1: 采购请购单池 (PR) ==================== -->
        <el-tab-pane name="pr">
          <template #label>
            <span class="tab-label">
              <el-icon><DocumentAdd /></el-icon>
              <span>采购请购单 (PR)</span>
            </span>
          </template>

          <div class="tab-action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openCreatePrDrawer"
              >
                <el-icon><Plus /></el-icon> 新建请购单
              </el-button>
              <el-button
                type="success"
                :disabled="selectedPrLines.length === 0"
                @click="handleConvertPrLinesToPo"
              >
                <el-icon><CopyDocument /></el-icon> 按供应商归集生成采购订单 (已选 {{ selectedPrLines.length }} 行)
              </el-button>
              <el-radio-group
                v-model="prFilterStatus"
                size="small"
                @change="fetchRequisitions"
              >
                <el-radio-button value="">
                  全部
                </el-radio-button>
                <el-radio-button value="DRAFT">
                  草案
                </el-radio-button>
                <el-radio-button value="PENDING_APPROVAL">
                  待审批
                </el-radio-button>
                <el-radio-button value="APPROVED">
                  已批准 (待转订单)
                </el-radio-button>
                <el-radio-button value="CLOSED">
                  已关闭
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="right-actions">
              <el-button
                circle
                title="刷新"
                @click="fetchRequisitions"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 请购单主列表 -->
          <el-table
            v-loading="loadingPr"
            :data="prList"
            stripe
            border
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              type="expand"
              width="45"
            >
              <template #default="{ row }">
                <div class="nested-lines-container">
                  <div class="nested-title">
                    请购明细行清单 (勾选可一键转采购订单)：
                  </div>
                  <el-table
                    :data="row.lines || []"
                    border
                    size="small"
                    style="width: 100%;"
                    @selection-change="(val: any[]) => handlePrLineSelectionChange(row, val)"
                  >
                    <el-table-column
                      type="selection"
                      width="45"
                      align="center"
                      :selectable="canSelectPrLine"
                    />
                    <el-table-column
                      label="行号"
                      prop="line_no"
                      width="60"
                      align="center"
                    />
                    <el-table-column
                      label="非标作业号"
                      width="120"
                      align="center"
                    >
                      <template #default="{ row: line }">
                        <span
                          v-if="line.job_no"
                          class="job-badge"
                        >{{ line.job_no }}</span>
                        <span
                          v-else
                          style="color: #94a3b8;"
                        >通用件</span>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="物料编码/名称"
                      min-width="180"
                    >
                      <template #default="{ row: line }">
                        <div><strong>{{ line.material_name }}</strong></div>
                        <div style="font-size: 11px; color: #64748b;">
                          {{ line.material_code }}
                        </div>
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="申请数量"
                      prop="qty"
                      width="90"
                      align="center"
                    />
                    <el-table-column
                      label="预估单价"
                      prop="estimated_price"
                      width="100"
                      align="center"
                    >
                      <template #default="{ row: line }">
                        ¥{{ line.estimated_price }}
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="期望交期"
                      prop="need_date"
                      width="110"
                      align="center"
                    />
                    <el-table-column
                      label="建议供应商"
                      min-width="140"
                    >
                      <template #default="{ row: line }">
                        {{ line.suggested_supplier_name || '系统自动寻源优选' }}
                      </template>
                    </el-table-column>
                    <el-table-column
                      label="转化状态"
                      width="110"
                      align="center"
                    >
                      <template #default="{ row: line }">
                        <el-tag
                          size="small"
                          :type="line.status === 'CONVERTED' ? 'success' : 'info'"
                        >
                          {{ line.status === 'CONVERTED' ? '已转PO' : '待转化' }}
                        </el-tag>
                      </template>
                    </el-table-column>
                  </el-table>
                </div>
              </template>
            </el-table-column>

            <el-table-column
              prop="req_no"
              label="请购单号"
              width="170"
            >
              <template #default="{ row }">
                <span class="mono-no">{{ row.req_no }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="title"
              label="请购主题"
              min-width="200"
              show-overflow-tooltip
            />
            <el-table-column
              prop="source_type"
              label="来源"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="row.source_type === 'MRP' ? 'primary' : 'warning'"
                >
                  {{ row.source_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="预估总金额"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span class="money-text">¥{{ Number(row.total_estimated_amount || 0).toLocaleString() }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="applicant_name"
              label="申请人"
              width="110"
              align="center"
            />
            <el-table-column
              prop="status"
              label="状态"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="getPrStatusTagType(row.status)"
                >
                  {{ getPrStatusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="申请时间"
              width="160"
            >
              <template #default="{ row }">
                {{ formatTime(row.applied_at) }}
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
                  v-if="row.status === 'DRAFT'"
                  link
                  type="warning"
                  size="small"
                  @click="handleSubmitPr(row)"
                >
                  提交审批
                </el-button>
                <el-button
                  v-if="row.status === 'PENDING_APPROVAL'"
                  link
                  type="success"
                  size="small"
                  @click="handleApprovePr(row)"
                >
                  批准通过
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- ==================== TAB 2: 采购订单 (PO) ==================== -->
        <el-tab-pane name="po">
          <template #label>
            <span class="tab-label">
              <el-icon><ShoppingBag /></el-icon>
              <span>采购订单 (PO)</span>
            </span>
          </template>

          <div class="tab-action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openCreatePoDrawer"
              >
                <el-icon><Plus /></el-icon> 手动开立采购订单
              </el-button>
              <el-radio-group
                v-model="poFilterStatus"
                size="small"
                @change="fetchOrders"
              >
                <el-radio-button value="">
                  全部
                </el-radio-button>
                <el-radio-button value="DRAFT">
                  草案
                </el-radio-button>
                <el-radio-button value="IN_TRANSIT">
                  在途执行
                </el-radio-button>
                <el-radio-button value="PARTIALLY_RECEIVED">
                  部分收货
                </el-radio-button>
                <el-radio-button value="RECEIVED">
                  全部入库
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="right-actions">
              <el-button
                circle
                title="刷新"
                @click="fetchOrders"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <!-- 采购订单表格 -->
          <el-table
            v-loading="loadingPo"
            :data="poList"
            stripe
            border
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="po_no"
              label="订单号"
              width="170"
            >
              <template #default="{ row }">
                <span class="mono-no">{{ row.po_no }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="title"
              label="采购合同主题"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="supplier_name"
              label="供应商"
              min-width="150"
              show-overflow-tooltip
            />
            <el-table-column
              label="含税总金额"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span class="money-text">¥{{ Number(row.total_amount || 0).toLocaleString() }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="buyer_name"
              label="采购员"
              width="110"
              align="center"
            />
            <el-table-column
              label="价格超限预警"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.price_over_limit"
                  size="small"
                  type="danger"
                  effect="dark"
                >
                  超基准5%
                </el-tag>
                <el-tag
                  v-else
                  size="small"
                  type="success"
                  effect="plain"
                >
                  价格合规
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="订单状态"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="getPoStatusTagType(row.status)"
                >
                  {{ getPoStatusLabel(row.status) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="order_date"
              label="订购日期"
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
                  @click="openPoDetailDrawer(row)"
                >
                  明细详情
                </el-button>
                <el-button
                  v-if="row.status === 'DRAFT' || row.status === 'PENDING_APPROVAL'"
                  link
                  type="success"
                  size="small"
                  @click="openApprovePoDialog(row)"
                >
                  审批入途
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- ==================== TAB 3: 供应商报价价格库 ==================== -->
        <el-tab-pane name="price">
          <template #label>
            <span class="tab-label">
              <el-icon><Money /></el-icon>
              <span>供应商报价库 (ADR-005)</span>
            </span>
          </template>

          <div class="tab-action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openCreatePriceDialog"
              >
                <el-icon><Plus /></el-icon> 登记基准单价
              </el-button>
              <span class="sub-tip">💡 基准单价为全厂采购价格红线：下单超 5% 强制拦截会签</span>
            </div>
            <div class="right-actions">
              <el-button
                circle
                title="刷新"
                @click="fetchPrices"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingPrice"
            :data="priceList"
            stripe
            border
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="supplier_name"
              label="供应商"
              min-width="160"
            />
            <el-table-column
              prop="material_code"
              label="物料编码"
              width="140"
            />
            <el-table-column
              prop="material_name"
              label="物料名称"
              min-width="180"
            />
            <el-table-column
              label="基准单价(含税)"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span class="money-text">¥{{ row.unit_price }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="税率"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                {{ Math.round((row.tax_rate || 0.13) * 100) }}%
              </template>
            </el-table-column>
            <el-table-column
              prop="valid_from"
              label="生效起始"
              width="110"
              align="center"
            />
            <el-table-column
              prop="valid_to"
              label="生效截止"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                {{ row.valid_to || '长期有效' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="source"
              label="价格来源"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  type="info"
                >
                  {{ row.source }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="notes"
              label="说明"
              min-width="160"
              show-overflow-tooltip
            />
          </el-table>
        </el-tab-pane>

        <!-- ==================== TAB 4: 采购发票台账 ==================== -->
        <el-tab-pane name="invoice">
          <template #label>
            <span class="tab-label">
              <el-icon><Tickets /></el-icon>
              <span>发票与对账台账</span>
            </span>
          </template>

          <div class="tab-action-bar">
            <div class="left-actions">
              <el-button
                type="primary"
                @click="openCreateInvoiceDialog"
              >
                <el-icon><Plus /></el-icon> 登记采购发票
              </el-button>
            </div>
            <div class="right-actions">
              <el-button
                circle
                title="刷新"
                @click="fetchInvoices"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingInvoice"
            :data="invoiceList"
            stripe
            border
            style="width: 100%; margin-top: 12px;"
          >
            <el-table-column
              prop="invoice_no"
              label="发票号码"
              width="160"
            />
            <el-table-column
              prop="supplier_name"
              label="开票供应商"
              min-width="160"
            />
            <el-table-column
              label="发票金额"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span class="money-text">¥{{ Number(row.invoice_amount || 0).toLocaleString() }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="累计实付金额"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span style="color: #10b981; font-weight: 600;">¥{{ Number(row.paid_amount || 0).toLocaleString() }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="invoice_date"
              label="开票日期"
              width="110"
              align="center"
            />
            <el-table-column
              prop="due_date"
              label="应付款日期"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                {{ row.due_date || '-' }}
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="付款状态"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="row.status === 'PAID' ? 'success' : row.status === 'PARTIALLY_PAID' ? 'warning' : 'info'"
                >
                  {{ row.status === 'PAID' ? '已付清' : row.status === 'PARTIALLY_PAID' ? '部分付款' : '未付款' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="110"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  v-if="row.status !== 'PAID'"
                  link
                  type="success"
                  size="small"
                  @click="openPayDialog(row)"
                >
                  登记付款
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 5. 采购订单详情抽屉 -->
    <el-drawer
      v-model="poDetailDrawerVisible"
      title="采购订单明细与执行敞口跟踪"
      size="65%"
      destroy-on-close
    >
      <div
        v-if="selectedPo"
        class="po-detail-content"
      >
        <div class="po-banner">
          <div><strong>采购订单号：</strong>{{ selectedPo.po_no }}</div>
          <div><strong>供应商：</strong>{{ selectedPo.supplier_name }}</div>
          <div>
            <strong>状态：</strong><el-tag size="small">
              {{ getPoStatusLabel(selectedPo.status) }}
            </el-tag>
          </div>
          <div><strong>总金额：</strong>¥{{ selectedPo.total_amount }}</div>
        </div>

        <el-table
          :data="selectedPo.lines || []"
          border
          stripe
          style="width: 100%; margin-top: 16px;"
        >
          <el-table-column
            prop="line_no"
            label="行"
            width="50"
            align="center"
          />
          <el-table-column
            label="作业号"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <span
                v-if="row.job_no"
                class="job-badge"
              >{{ row.job_no }}</span>
              <span
                v-else
                style="color: #94a3b8;"
              >公共</span>
            </template>
          </el-table-column>
          <el-table-column
            label="采购物料"
            min-width="160"
          >
            <template #default="{ row }">
              <div>{{ row.material_name }}</div>
              <div style="font-size: 11px; color: #64748b;">
                {{ row.material_code }}
              </div>
            </template>
          </el-table-column>
          <el-table-column
            label="采购数量"
            prop="qty"
            width="85"
            align="center"
          />
          <el-table-column
            label="含税单价"
            width="95"
            align="center"
          >
            <template #default="{ row }">
              ¥{{ row.unit_price }}
            </template>
          </el-table-column>
          <el-table-column
            label="未收敞口(open)"
            prop="open_qty"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <span style="font-weight: 700; color: #dc2626;">{{ row.open_qty }}</span>
            </template>
          </el-table-column>
          <el-table-column
            label="已收良品"
            prop="received_qty"
            width="90"
            align="center"
          >
            <template #default="{ row }">
              <span style="font-weight: 700; color: #10b981;">{{ row.received_qty }}</span>
            </template>
          </el-table-column>
          <el-table-column
            label="交期"
            prop="need_date"
            width="105"
            align="center"
          />
        </el-table>
      </div>
    </el-drawer>

    <!-- 6. 价格超限 5% 会签审批对话框 (ADR-005) -->
    <el-dialog
      v-model="approvePoDialogVisible"
      title="采购订单审批通过 (入途生效)"
      width="480px"
      destroy-on-close
    >
      <div
        v-if="currentApprovingPo?.price_over_limit"
        class="over-limit-alert"
      >
        <el-icon><WarningFilled /></el-icon>
        <div>
          <strong>价格超限预警 (ADR-005)：</strong><br>
          该采购订单包含高于供应商价格库基准价 5% 的物料，必须履行价格超限会签节点审批！
        </div>
      </div>
      <div
        v-else
        class="normal-alert"
      >
        <el-icon><CircleCheckFilled /></el-icon>
        <span>采购价格在基准价合理浮动范围内，确认审批通过后订单将正式转入在途 (IN_TRANSIT) 执行。</span>
      </div>

      <el-form
        label-width="120px"
        style="margin-top: 16px;"
      >
        <el-form-item
          v-if="currentApprovingPo?.price_over_limit"
          label="超限确认"
        >
          <el-checkbox v-model="approveOverLimit">
            确认通过超限价格会签审批
          </el-checkbox>
        </el-form-item>
        <el-form-item label="成交价回填">
          <el-checkbox v-model="updateBenchmarkPrice">
            将当前成交单价自动回填更新至供应商价格库
          </el-checkbox>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="approvePoDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitApprovePo"
        >
          确认审批
        </el-button>
      </template>
    </el-dialog>

    <!-- 7. 发票登记付款对话框 -->
    <el-dialog
      v-model="payDialogVisible"
      title="登记采购发票付款"
      width="420px"
      destroy-on-close
    >
      <el-form
        :model="payForm"
        label-width="100px"
      >
        <el-form-item label="发票号">
          <el-input
            :model-value="currentPayingInvoice?.invoice_no"
            disabled
          />
        </el-form-item>
        <el-form-item label="发票总额">
          <el-input
            :model-value="`¥${currentPayingInvoice?.invoice_amount}`"
            disabled
          />
        </el-form-item>
        <el-form-item label="已付金额">
          <el-input
            :model-value="`¥${currentPayingInvoice?.paid_amount}`"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="本次实付"
          required
        >
          <el-input-number
            v-model="payForm.amount"
            :min="1"
            :max="(currentPayingInvoice?.invoice_amount || 0) - (currentPayingInvoice?.paid_amount || 0)"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="付款备注">
          <el-input
            v-model="payForm.notes"
            placeholder="如：电汇付首期款"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="payDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          @click="submitPayInvoice"
        >
          确认付款
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 新建请购单抽屉 ==================== -->
    <el-drawer
      v-model="createPrDrawerVisible"
      title="新建采购请购单 (PR)"
      size="760px"
      :destroy-on-close="true"
    >
      <el-form
        :model="newPrForm"
        label-width="110px"
        label-position="right"
      >
        <el-alert
          title="可在请购单池手工登记外购需求（如车间辅料、紧急备件），也可直接由 MRP 批量建议自动生成"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 18px;"
        />
        <el-form-item label="请购单号">
          <el-input
            :model-value="nextPrNo || '系统自动生成单号'"
            disabled
          />
        </el-form-item>
        <el-form-item
          label="请购主题"
          required
        >
          <el-input
            v-model="newPrForm.title"
            placeholder="如：车间常规易损件采购、9月外购标准件请购"
            clearable
          />
        </el-form-item>
        <el-form-item label="请购原因/说明">
          <el-input
            v-model="newPrForm.notes"
            type="textarea"
            :rows="2"
            placeholder="填写本次请购原因、用途说明等"
          />
        </el-form-item>

        <div style="display: flex; justify-content: space-between; align-items: center; margin: 16px 0 10px;">
          <span style="font-weight: 600; font-size: 14px; color: #1e293b;">请购明细清单 (共 {{ newPrForm.lines.length }} 项)</span>
          <el-button
            type="primary"
            size="small"
            plain
            @click="handleAddPrLine"
          >
            <el-icon><Plus /></el-icon> 添加物料行
          </el-button>
        </div>

        <el-table
          :data="newPrForm.lines"
          border
          size="small"
          style="width: 100%; margin-bottom: 16px;"
        >
          <el-table-column
            label="#"
            type="index"
            width="45"
            align="center"
          />
          <el-table-column
            label="物料名称/编码"
            min-width="200"
          >
            <template #default="{ row }">
              <el-select
                v-model="row.material_id"
                filterable
                remote
                reserve-keyword
                placeholder="搜索物料编码/名称"
                :remote-method="searchMaterials"
                :loading="materialLoading"
                style="width: 100%;"
                @change="(id: number) => handleMaterialChange(row, id)"
              >
                <el-option
                  v-for="item in candidateMaterials"
                  :key="item.id"
                  :label="`${item.name} (${item.code})`"
                  :value="item.id"
                />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column
            label="非标作业号"
            width="120"
          >
            <template #default="{ row }">
              <el-input
                v-model="row.job_no"
                placeholder="如 T26012"
                size="small"
              />
            </template>
          </el-table-column>
          <el-table-column
            label="请购数量"
            width="110"
          >
            <template #default="{ row }">
              <el-input-number
                v-model="row.qty"
                :min="1"
                :precision="0"
                size="small"
                style="width: 100%;"
              />
            </template>
          </el-table-column>
          <el-table-column
            label="预估单价(元)"
            width="110"
          >
            <template #default="{ row }">
              <el-input-number
                v-model="row.estimated_price"
                :min="0"
                :precision="2"
                size="small"
                style="width: 100%;"
              />
            </template>
          </el-table-column>
          <el-table-column
            label="期望到货日"
            width="135"
          >
            <template #default="{ row }">
              <el-date-picker
                v-model="row.need_date"
                type="date"
                value-format="YYYY-MM-DD"
                placeholder="选择日期"
                size="small"
                style="width: 100%;"
              />
            </template>
          </el-table-column>
          <el-table-column
            label="建议供应商"
            width="150"
          >
            <template #default="{ row }">
              <el-select
                v-model="row.suggested_supplier_id"
                placeholder="可选建议供应商"
                clearable
                filterable
                size="small"
                style="width: 100%;"
              >
                <el-option
                  v-for="sup in candidateSuppliers"
                  :key="sup.id"
                  :label="sup.name"
                  :value="sup.id"
                />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column
            label="操作"
            width="60"
            align="center"
          >
            <template #default="{ $index }">
              <el-button
                type="danger"
                link
                @click="newPrForm.lines.splice($index, 1)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <div style="text-align: right; font-size: 13px; color: #64748b; margin-bottom: 20px;">
          预计总金额：<span style="font-size: 16px; font-weight: 700; color: #e11d48;">¥{{ calculateEstimatedTotal() }}</span>
        </div>
      </el-form>
      <template #footer>
        <el-button @click="createPrDrawerVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submittingPr"
          @click="submitCreatePr"
        >
          立即提交请购单
        </el-button>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  DocumentAdd,
  ShoppingBag,
  Money,
  Tickets,
  Plus,
  CopyDocument,
  Refresh,
  WarningFilled,
  CircleCheckFilled
} from '@element-plus/icons-vue'
import api from '@/api'

const activeTab = ref('pr')

// PR 相关状态
const prList = ref<any[]>([])
const loadingPr = ref(false)
const prFilterStatus = ref('')
const selectedPrLines = ref<any[]>([])

// PO 相关状态
const poList = ref<any[]>([])
const loadingPo = ref(false)
const poFilterStatus = ref('')
const poDetailDrawerVisible = ref(false)
const selectedPo = ref<any>(null)

// 审批 PO 状态
const approvePoDialogVisible = ref(false)
const currentApprovingPo = ref<any>(null)
const approveOverLimit = ref(false)
const updateBenchmarkPrice = ref(true)

// 价格库状态
const priceList = ref<any[]>([])
const loadingPrice = ref(false)

// 发票台账状态
const invoiceList = ref<any[]>([])
const loadingInvoice = ref(false)
const payDialogVisible = ref(false)
const currentPayingInvoice = ref<any>(null)
const payForm = reactive({
  amount: 0,
  notes: ''
})

// 标签映射
const getPrStatusLabel = (s: string) => {
  switch (s) {
    case 'DRAFT': return '草案'
    case 'PENDING_APPROVAL': return '待审批'
    case 'APPROVED': return '已批准'
    case 'CLOSED': return '已闭环'
    default: return s
  }
}

const getPrStatusTagType = (s: string) => {
  switch (s) {
    case 'DRAFT': return 'info'
    case 'PENDING_APPROVAL': return 'warning'
    case 'APPROVED': return 'success'
    case 'CLOSED': return 'info'
    default: return 'info'
  }
}

const getPoStatusLabel = (s: string) => {
  switch (s) {
    case 'DRAFT': return '草案'
    case 'IN_TRANSIT': return '在途执行'
    case 'PARTIALLY_RECEIVED': return '部分到货'
    case 'RECEIVED': return '全部入库'
    default: return s
  }
}

const getPoStatusTagType = (s: string) => {
  switch (s) {
    case 'DRAFT': return 'info'
    case 'IN_TRANSIT': return 'primary'
    case 'PARTIALLY_RECEIVED': return 'warning'
    case 'RECEIVED': return 'success'
    default: return 'info'
  }
}

const formatTime = (isoStr?: string) => {
  if (!isoStr) return '-'
  return isoStr.replace('T', ' ').slice(0, 19)
}

// 1. 获取请购单列表
const fetchRequisitions = async () => {
  loadingPr.value = true
  selectedPrLines.value = []
  try {
    const res: any = await api.get('/purchase/requisitions', {
      params: { status: prFilterStatus.value || undefined }
    })
    prList.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取请购单列表失败')
  } finally {
    loadingPr.value = false
  }
}

const canSelectPrLine = (line: any) => {
  return line.status === 'PENDING'
}

const handlePrLineSelectionChange = (_parentPr: any, lines: any[]) => {
  selectedPrLines.value = lines
}

const handleSubmitPr = async (row: any) => {
  try {
    await api.post(`/purchase/requisitions/${row.id}/submit`)
    ElMessage.success('请购单提交审批成功')
    fetchRequisitions()
  } catch (err: any) {
    ElMessage.error(err.message || '提交请购单失败')
  }
}

const handleApprovePr = async (row: any) => {
  try {
    await api.post(`/purchase/requisitions/${row.id}/approve`)
    ElMessage.success('请购单已批准通过，进入待转采购订单池')
    fetchRequisitions()
  } catch (err: any) {
    ElMessage.error(err.message || '审批请购单失败')
  }
}

// 多行批量按供应商归集生成 PO
const handleConvertPrLinesToPo = () => {
  if (selectedPrLines.value.length === 0) return
  ElMessageBox.confirm(
    `当前已选 ${selectedPrLines.value.length} 个请购明细行。系统将自动按物料优选/建议供应商进行智能归集，生成一个或多个采购订单草案 (PO)。是否继续？`,
    '自动归集转采购订单',
    {
      confirmButtonText: '确定生成',
      cancelButtonText: '取消',
      type: 'info'
    }
  ).then(async () => {
    try {
      const lineIds = selectedPrLines.value.map(x => x.id)
      const res: any = await api.post('/purchase/requisitions/convert-to-po', {
        req_line_ids: lineIds
      })
      ElMessage.success(`转化成功：已自动按供应商拆分生成 ${res.length} 张采购订单草案！`)
      fetchRequisitions()
      activeTab.value = 'po'
      fetchOrders()
    } catch (err: any) {
      ElMessage.error(err.message || '转采购订单失败')
    }
  })
}

// 2. 采购订单 (PO)
const fetchOrders = async () => {
  loadingPo.value = true
  try {
    const res: any = await api.get('/purchase/orders', {
      params: { status: poFilterStatus.value || undefined }
    })
    poList.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取采购订单列表失败')
  } finally {
    loadingPo.value = false
  }
}

const openPoDetailDrawer = (po: any) => {
  selectedPo.value = po
  poDetailDrawerVisible.value = true
}

const openApprovePoDialog = (po: any) => {
  currentApprovingPo.value = po
  approveOverLimit.value = false
  updateBenchmarkPrice.value = true
  approvePoDialogVisible.value = true
}

const submitApprovePo = async () => {
  if (!currentApprovingPo.value) return
  if (currentApprovingPo.value.price_over_limit && !approveOverLimit.value) {
    ElMessage.warning('订单包含价格超限物料，必须勾选确认会签审批方可批准通过！')
    return
  }

  try {
    await api.post(`/purchase/orders/${currentApprovingPo.value.id}/approve`, {
      approve_over_limit: approveOverLimit.value,
      update_benchmark_price: updateBenchmarkPrice.value
    })
    ElMessage.success('采购订单已审批生效，正式进入在途执行！')
    approvePoDialogVisible.value = false
    fetchOrders()
  } catch (err: any) {
    ElMessage.error(err.message || '审批采购订单失败')
  }
}

// 3. 价格库
const fetchPrices = async () => {
  loadingPrice.value = true
  try {
    const res: any = await api.get('/purchase/prices')
    priceList.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取价格库列表失败')
  } finally {
    loadingPrice.value = false
  }
}

// 4. 发票台账
const fetchInvoices = async () => {
  loadingInvoice.value = true
  try {
    const res: any = await api.get('/purchase/invoices')
    invoiceList.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err.message || '获取发票列表失败')
  } finally {
    loadingInvoice.value = false
  }
}

const openPayDialog = (inv: any) => {
  currentPayingInvoice.value = inv
  payForm.amount = Number((inv.invoice_amount - inv.paid_amount).toFixed(2))
  payForm.notes = ''
  payDialogVisible.value = true
}

const submitPayInvoice = async () => {
  if (!currentPayingInvoice.value || payForm.amount <= 0) return
  try {
    await api.post(`/purchase/invoices/${currentPayingInvoice.value.id}/pay`, null, {
      params: { pay_amount: payForm.amount, notes: payForm.notes }
    })
    ElMessage.success('发票付款登记成功！')
    payDialogVisible.value = false
    fetchInvoices()
  } catch (err: any) {
    ElMessage.error(err.message || '登记付款失败')
  }
}

const handleTabChange = (t: any) => {
  if (t === 'pr') fetchRequisitions()
  else if (t === 'po') fetchOrders()
  else if (t === 'price') fetchPrices()
  else if (t === 'invoice') fetchInvoices()
}

// ==================== 新建请购单抽屉逻辑 ====================
const createPrDrawerVisible = ref(false)
const submittingPr = ref(false)
const nextPrNo = ref('')
const candidateMaterials = ref<any[]>([])
const candidateSuppliers = ref<any[]>([])
const materialLoading = ref(false)

const newPrForm = reactive({
  title: '',
  notes: '',
  lines: [] as Array<{
    material_id: number | null
    material_code: string
    material_name: string
    job_no: string
    qty: number
    unit: string
    estimated_price: number
    need_date: string
    suggested_supplier_id: number | null
    notes: string
  }>
})

const getDefaultNeedDate = () => {
  const d = new Date()
  d.setDate(d.getDate() + 7)
  return d.toISOString().split('T')[0]
}

const handleAddPrLine = () => {
  newPrForm.lines.push({
    material_id: null,
    material_code: '',
    material_name: '',
    job_no: '',
    qty: 1,
    unit: '件',
    estimated_price: 0,
    need_date: getDefaultNeedDate(),
    suggested_supplier_id: null,
    notes: ''
  })
}

const searchMaterials = async (query: string = '') => {
  materialLoading.value = true
  try {
    const res: any = await api.get('/materials', {
      params: { keyword: query.trim(), size: 50 }
    })
    candidateMaterials.value = res.items || res || []
  } catch (e) {
    candidateMaterials.value = []
  } finally {
    materialLoading.value = false
  }
}

const fetchSuppliers = async () => {
  try {
    const res: any = await api.get('/partners/suppliers')
    candidateSuppliers.value = res.items || res || []
  } catch (e) {
    candidateSuppliers.value = []
  }
}

const handleMaterialChange = (row: any, matId: number) => {
  const target = candidateMaterials.value.find(m => m.id === matId)
  if (target) {
    row.material_code = target.code
    row.material_name = target.name
    row.unit = target.unit || '件'
    row.estimated_price = target.price || 0
  }
}

const calculateEstimatedTotal = () => {
  const total = newPrForm.lines.reduce((sum, line) => {
    return sum + (Number(line.qty) || 0) * (Number(line.estimated_price) || 0)
  }, 0)
  return total.toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const openCreatePrDrawer = async () => {
  try {
    const res: any = await api.get('/purchase/requisitions/next-no')
    nextPrNo.value = res.next_pr_no || ''
  } catch (e) {
    nextPrNo.value = ''
  }

  newPrForm.title = ''
  newPrForm.notes = ''
  newPrForm.lines = []
  handleAddPrLine()

  await searchMaterials()
  await fetchSuppliers()
  createPrDrawerVisible.value = true
}

const submitCreatePr = async () => {
  if (!newPrForm.title.trim()) {
    ElMessage.warning('请输入请购主题')
    return
  }
  if (newPrForm.lines.length === 0) {
    ElMessage.warning('请至少添加一行请购明细物料')
    return
  }
  for (let i = 0; i < newPrForm.lines.length; i++) {
    const l = newPrForm.lines[i]
    if (!l.material_id) {
      ElMessage.warning(`第 ${i + 1} 行请选择物料`)
      return
    }
    if (!l.qty || l.qty <= 0) {
      ElMessage.warning(`第 ${i + 1} 行请填写有效的请购数量`)
      return
    }
    if (!l.need_date) {
      ElMessage.warning(`第 ${i + 1} 行请选择期望到货日期`)
      return
    }
  }

  submittingPr.value = true
  try {
    const payload = {
      title: newPrForm.title.trim(),
      source_type: 'MANUAL',
      notes: newPrForm.notes ? newPrForm.notes.trim() : null,
      lines: newPrForm.lines.map(l => ({
        material_id: l.material_id,
        job_no: l.job_no ? l.job_no.trim() : null,
        qty: Number(l.qty),
        unit: l.unit || '件',
        estimated_price: Number(l.estimated_price) || 0.0,
        need_date: l.need_date,
        suggested_supplier_id: l.suggested_supplier_id || null,
        notes: l.notes ? l.notes.trim() : null
      }))
    }
    await api.post('/purchase/requisitions', payload)
    ElMessage.success('采购请购单创建成功！')
    createPrDrawerVisible.value = false
    fetchRequisitions()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '创建请购单失败')
  } finally {
    submittingPr.value = false
  }
}

// 占位功能提示
const openCreatePoDrawer = () => ElMessage.info('采购订单支持从请购单自动归集生成，亦支持线下紧急合同手动录入')
const openCreatePriceDialog = () => ElMessage.info('价格库会在每次采购订单批准成交后自动回填维护，也可手动设定基准价')
const openCreateInvoiceDialog = () => ElMessage.info('收到供应商纸质/电子发票后，可输入发票号与税额登记进台账')

onMounted(() => {
  fetchRequisitions()
})
</script>

<style scoped>
.purchase-view-container {
  padding: 16px;
  background-color: #f1f5f9;
  min-height: calc(100vh - 100px);
}

.main-card {
  border-radius: 8px;
}

.tab-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
}

.tab-action-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  padding: 8px 0;
}

.left-actions {
  display: flex;
  align-items: center;
  gap: 12px;
}

.sub-tip {
  font-size: 12px;
  color: #64748b;
  margin-left: 8px;
}

.mono-no {
  font-family: monospace;
  font-weight: 700;
  color: #0f172a;
}

.job-badge {
  font-weight: 700;
  color: #d97706;
}

.money-text {
  font-weight: 700;
  color: #059669;
}

.nested-lines-container {
  padding: 12px 16px;
  background-color: #f8fafc;
  border-radius: 6px;
}

.nested-title {
  font-size: 13px;
  font-weight: 700;
  color: #334155;
  margin-bottom: 8px;
}

.po-banner {
  background-color: #f8fafc;
  padding: 12px 16px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
  display: flex;
  gap: 20px;
  font-size: 13px;
}

.over-limit-alert {
  background-color: #fef2f2;
  border: 1px solid #fecaca;
  color: #b91c1c;
  padding: 12px;
  border-radius: 6px;
  display: flex;
  gap: 10px;
  align-items: flex-start;
  font-size: 13px;
}

.normal-alert {
  background-color: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #15803d;
  padding: 12px;
  border-radius: 6px;
  display: flex;
  gap: 10px;
  align-items: center;
  font-size: 13px;
}
</style>
