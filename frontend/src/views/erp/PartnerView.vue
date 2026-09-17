<template>
  <div class="partner-page">
    <el-card
      shadow="never"
      class="tabs-card"
    >
      <el-tabs
        v-model="activeTab"
        class="partner-tabs"
        @tab-change="handleTabChange"
      >
        <!-- 选项卡 1: 客户主数据 -->
        <el-tab-pane
          label="客户主数据"
          name="customer"
        >
          <div class="tab-header">
            <el-form
              :inline="true"
              class="search-form"
            >
              <el-form-item label="关键字">
                <el-input
                  v-model="customerSearch.keyword"
                  placeholder="搜索客户编码、全称、联系人"
                  clearable
                  @keyup.enter="fetchCustomers"
                />
              </el-form-item>
              <el-form-item>
                <el-button
                  type="primary"
                  @click="fetchCustomers"
                >
                  <el-icon><Search /></el-icon> 查询
                </el-button>
                <el-button
                  v-permission="['erp:partner:create']"
                  type="success"
                  @click="openAddCustomerDialog"
                >
                  <el-icon><Plus /></el-icon> 新建客户主档
                </el-button>
              </el-form-item>
            </el-form>
          </div>

          <el-table
            v-loading="customerLoading"
            :data="customerList"
            stripe
            border
            style="width: 100%;"
          >
            <el-table-column
              prop="customer_code"
              label="客户编码"
              width="150"
              sortable
            >
              <template #default="{ row }">
                <span style="font-weight: 600; color: #409eff;">{{ row.customer_code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="customer_name"
              label="客户全称"
              min-width="200"
              show-overflow-tooltip
            />
            <el-table-column
              prop="short_name"
              label="客户简称"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  type="primary"
                  effect="plain"
                >
                  {{ row.short_name || '-' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="industry"
              label="行业领域"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span>{{ row.industry || '-' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="contact_person"
              label="主要联系人"
              width="110"
              align="center"
            />
            <el-table-column
              prop="contact_phone"
              label="联系电话"
              width="140"
              align="center"
            />
            <el-table-column
              prop="address"
              label="企业地址"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="status"
              label="状态"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 1 ? 'success' : 'info'"
                  size="small"
                >
                  {{ row.status === 1 ? '有效' : '停用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="150"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  v-permission="['erp:partner:edit']"
                  link
                  type="primary"
                  size="small"
                  @click="openEditCustomerDialog(row)"
                >
                  编辑
                </el-button>
                <el-button
                  v-permission="['erp:partner:delete']"
                  link
                  type="danger"
                  size="small"
                  @click="handleDeleteCustomer(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-box">
            <el-pagination
              v-model:current-page="customerPagination.page"
              v-model:page-size="customerPagination.size"
              :total="customerPagination.total"
              layout="total, prev, pager, next"
              @current-change="fetchCustomers"
            />
          </div>
        </el-tab-pane>

        <!-- 选项卡 2: 供应商主数据 -->
        <el-tab-pane
          label="供应商主数据"
          name="supplier"
        >
          <div class="tab-header">
            <el-form
              :inline="true"
              class="search-form"
            >
              <el-form-item label="关键字">
                <el-input
                  v-model="supplierSearch.keyword"
                  placeholder="搜索供应商编码、全称、联系人"
                  clearable
                  @keyup.enter="fetchSuppliers"
                />
              </el-form-item>
              <el-form-item label="类别">
                <el-select
                  v-model="supplierSearch.supplier_type"
                  placeholder="全部类别"
                  clearable
                  style="width: 150px;"
                >
                  <el-option
                    label="外购标准件"
                    value="STANDARD_PARTS"
                  />
                  <el-option
                    label="特种原材料"
                    value="RAW_MATERIAL"
                  />
                  <el-option
                    label="外协机加/热处理"
                    value="OUTSOURCE_MACHINING"
                  />
                  <el-option
                    label="仪器设备备件"
                    value="EQUIPMENT"
                  />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button
                  type="primary"
                  @click="fetchSuppliers"
                >
                  <el-icon><Search /></el-icon> 查询
                </el-button>
                <el-button
                  v-permission="['erp:partner:create']"
                  type="success"
                  @click="openAddSupplierDialog"
                >
                  <el-icon><Plus /></el-icon> 新建供应商主档
                </el-button>
              </el-form-item>
            </el-form>
          </div>

          <el-table
            v-loading="supplierLoading"
            :data="supplierList"
            stripe
            border
            style="width: 100%;"
          >
            <el-table-column
              prop="supplier_code"
              label="供应商编码"
              width="150"
              sortable
            >
              <template #default="{ row }">
                <span style="font-weight: 600; color: #67c23a;">{{ row.supplier_code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="supplier_name"
              label="供应商全称"
              min-width="200"
              show-overflow-tooltip
            />
            <el-table-column
              prop="short_name"
              label="简称"
              width="120"
              align="center"
            />
            <el-table-column
              prop="supplier_type"
              label="供货类型"
              width="140"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="getSupplierTypeTag(row.supplier_type)"
                >
                  {{ getSupplierTypeName(row.supplier_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="contact_person"
              label="对接人"
              width="110"
              align="center"
            />
            <el-table-column
              prop="contact_phone"
              label="联系电话"
              width="140"
              align="center"
            />
            <el-table-column
              prop="address"
              label="经营地址"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              label="操作"
              width="150"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <el-button
                  v-permission="['erp:partner:edit']"
                  link
                  type="primary"
                  size="small"
                  @click="openEditSupplierDialog(row)"
                >
                  编辑
                </el-button>
                <el-button
                  v-permission="['erp:partner:delete']"
                  link
                  type="danger"
                  size="small"
                  @click="handleDeleteSupplier(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <div class="pagination-box">
            <el-pagination
              v-model:current-page="supplierPagination.page"
              v-model:page-size="supplierPagination.size"
              :total="supplierPagination.total"
              layout="total, prev, pager, next"
              @current-change="fetchSuppliers"
            />
          </div>
        </el-tab-pane>

        <!-- 选项卡 3: 仓库与库存地点 -->
        <el-tab-pane
          label="仓库与库存地点"
          name="warehouse"
        >
          <div
            class="tab-header"
            style="justify-content: space-between;"
          >
            <el-alert
              title="公司为单厂区生产，默认启用【总厂装配中心主库】与立体货架储位。"
              type="info"
              show-icon
              :closable="false"
              style="max-width: 750px;"
            />
            <el-button
              type="success"
              @click="openAddWarehouseDialog"
            >
              <el-icon><Plus /></el-icon> 新建仓库主档
            </el-button>
          </div>

          <div
            v-loading="warehouseLoading"
            class="warehouse-grid"
          >
            <el-card
              v-for="wh in warehouseList"
              :key="wh.id"
              shadow="hover"
              class="wh-card"
            >
              <template #header>
                <div class="wh-card-header">
                  <div class="wh-title">
                    <span class="wh-name">{{ wh.warehouse_name }}</span>
                    <el-tag
                      size="small"
                      style="margin-left: 8px;"
                    >
                      {{ wh.warehouse_code }}
                    </el-tag>
                    <el-tag
                      v-if="wh.is_default"
                      size="small"
                      type="success"
                      effect="dark"
                      style="margin-left: 6px;"
                    >
                      默认主装库
                    </el-tag>
                  </div>
                  <div class="wh-actions">
                    <el-button
                      link
                      type="primary"
                      size="small"
                      @click="openAddLocationDialog(wh)"
                    >
                      <el-icon><Plus /></el-icon> 添加储位
                    </el-button>
                    <el-button
                      link
                      type="primary"
                      size="small"
                      @click="openEditWarehouseDialog(wh)"
                    >
                      编辑
                    </el-button>
                    <el-button
                      link
                      type="danger"
                      size="small"
                      @click="handleDeleteWarehouse(wh)"
                    >
                      删除
                    </el-button>
                  </div>
                </div>
              </template>

              <div class="wh-meta">
                <div><span class="label">厂区位置:</span> {{ wh.location_desc || '-' }}</div>
                <div><span class="label">库管负责人:</span> {{ wh.manager_name || '-' }}</div>
                <div><span class="label">管理要求:</span> {{ wh.notes || '-' }}</div>
              </div>

              <!-- 在库物资概况与直达按钮 -->
              <div
                class="wh-stock-bar"
                style="margin-top: 10px; padding: 10px 12px; background: #f4f9f4; border: 1px solid #e1f3d8; border-radius: 6px; display: flex; align-items: center; justify-content: space-between;"
              >
                <div style="display: flex; align-items: center; gap: 8px;">
                  <span style="font-weight: bold; color: #67c23a; font-size: 13px; display: flex; align-items: center; gap: 4px;">
                    <el-icon><Box /></el-icon> 在库物资:
                  </span>
                  <el-tag
                    type="success"
                    effect="dark"
                    size="small"
                  >
                    {{ wh.material_count || 0 }} 种物料
                  </el-tag>
                  <el-tag
                    type="primary"
                    effect="plain"
                    size="small"
                  >
                    总库存: {{ Number(wh.total_stock_qty || 0).toLocaleString() }}
                  </el-tag>
                </div>
                <el-button
                  type="success"
                  size="small"
                  @click="goToWarehouseStock(wh)"
                >
                  <el-icon><View /></el-icon> 查看在库物资清单
                </el-button>
              </div>

              <el-divider
                content-position="left"
                style="margin: 12px 0 8px 0;"
              >
                下属库位储位清单 ({{ wh.storage_locations ? wh.storage_locations.length : 0 }})
              </el-divider>

              <el-table
                :data="wh.storage_locations || []"
                border
                stripe
                size="small"
              >
                <el-table-column
                  prop="location_code"
                  label="储位编码"
                  width="140"
                >
                  <template #default="{ row }">
                    <span style="font-weight: 600; color: #e6a23c;">{{ row.location_code }}</span>
                  </template>
                </el-table-column>
                <el-table-column
                  prop="location_name"
                  label="储位名称 / 货架区域"
                  min-width="160"
                />
                <el-table-column
                  prop="is_default"
                  label="默认储位"
                  width="80"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-tag
                      v-if="row.is_default"
                      size="small"
                      type="success"
                    >
                      是
                    </el-tag>
                    <span
                      v-else
                      style="color: #c0c4cc;"
                    >-</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="操作"
                  width="120"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-button
                      link
                      type="primary"
                      size="small"
                      @click="openEditLocationDialog(wh, row)"
                    >
                      编辑
                    </el-button>
                    <el-button
                      link
                      type="danger"
                      size="small"
                      @click="handleDeleteLocation(row)"
                    >
                      删除
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </el-card>

            <div
              v-if="warehouseList.length === 0 && !warehouseLoading"
              style="grid-column: 1 / -1; padding: 40px 0;"
            >
              <el-empty description="暂无仓库主数据，点击上方【新建仓库主档】添加实际仓库" />
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 客户新建/编辑弹窗 -->
    <el-dialog
      v-model="customerDialogVisible"
      :title="isEditCustomer ? '编辑客户主档' : '新建客户主档'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="customerFormRef"
        :model="customerForm"
        :rules="customerRules"
        label-width="100px"
      >
        <el-form-item
          label="客户编码"
          prop="customer_code"
        >
          <el-input
            v-model="customerForm.customer_code"
            placeholder="如: CUST-HT-01"
            :disabled="isEditCustomer"
          />
        </el-form-item>
        <el-form-item
          label="客户全称"
          prop="customer_name"
        >
          <el-input
            v-model="customerForm.customer_name"
            placeholder="如: 中国航天科工某动力研究所"
          />
        </el-form-item>
        <el-form-item
          label="客户简称"
          prop="short_name"
        >
          <el-input
            v-model="customerForm.short_name"
            placeholder="如: 航天三院"
          />
        </el-form-item>
        <el-form-item
          label="行业领域"
          prop="industry"
        >
          <el-input
            v-model="customerForm.industry"
            placeholder="如: 航空航天 / 汽车军工"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="联系人">
              <el-input
                v-model="customerForm.contact_person"
                placeholder="刘部长"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input
                v-model="customerForm.contact_phone"
                placeholder="13800138000"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="电子邮箱">
          <el-input
            v-model="customerForm.email"
            placeholder="lab@space.cn"
          />
        </el-form-item>
        <el-form-item label="企业地址">
          <el-input
            v-model="customerForm.address"
            placeholder="厂房及办公地址"
          />
        </el-form-item>
        <el-form-item label="商务备注">
          <el-input
            v-model="customerForm.notes"
            type="textarea"
            placeholder="技术协议与合同备注"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="customerDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="customerSaving"
          @click="submitCustomer"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 供应商新建/编辑弹窗 -->
    <el-dialog
      v-model="supplierDialogVisible"
      :title="isEditSupplier ? '编辑供应商主档' : '新建供应商主档'"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="supplierFormRef"
        :model="supplierForm"
        :rules="supplierRules"
        label-width="100px"
      >
        <el-form-item
          label="供应商编码"
          prop="supplier_code"
        >
          <el-input
            v-model="supplierForm.supplier_code"
            placeholder="如: SUP-MAXPRO-01"
            :disabled="isEditSupplier"
          />
        </el-form-item>
        <el-form-item
          label="供应商全称"
          prop="supplier_name"
        >
          <el-input
            v-model="supplierForm.supplier_name"
            placeholder="如: 德国MAXPRO高压流体技术有限公司"
          />
        </el-form-item>
        <el-form-item
          label="供应商简称"
          prop="short_name"
        >
          <el-input
            v-model="supplierForm.short_name"
            placeholder="如: MAXPRO"
          />
        </el-form-item>
        <el-form-item
          label="供货类别"
          prop="supplier_type"
        >
          <el-select
            v-model="supplierForm.supplier_type"
            style="width: 100%;"
          >
            <el-option
              label="外购标准件 (STANDARD_PARTS)"
              value="STANDARD_PARTS"
            />
            <el-option
              label="特种原材料 (RAW_MATERIAL)"
              value="RAW_MATERIAL"
            />
            <el-option
              label="外协机加/镀层 (OUTSOURCE_MACHINING)"
              value="OUTSOURCE_MACHINING"
            />
            <el-option
              label="仪器设备备件 (EQUIPMENT)"
              value="EQUIPMENT"
            />
          </el-select>
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="对接联系人">
              <el-input
                v-model="supplierForm.contact_person"
                placeholder="张经理"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="联系电话">
              <el-input
                v-model="supplierForm.contact_phone"
                placeholder="021-68888888"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item label="经营地址">
          <el-input
            v-model="supplierForm.address"
            placeholder="经营地址"
          />
        </el-form-item>
        <el-form-item label="质量评价">
          <el-input
            v-model="supplierForm.notes"
            type="textarea"
            placeholder="供货资质、质保期与评价说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="supplierDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="supplierSaving"
          @click="submitSupplier"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 仓库新建/编辑弹窗 -->
    <el-dialog
      v-model="warehouseDialogVisible"
      :title="isEditWarehouse ? '编辑仓库主档' : '新建仓库主档'"
      width="500px"
      destroy-on-close
    >
      <el-form
        ref="warehouseFormRef"
        :model="warehouseForm"
        :rules="warehouseRules"
        label-width="100px"
      >
        <el-form-item
          label="仓库编码"
          prop="warehouse_code"
        >
          <el-input
            v-model="warehouseForm.warehouse_code"
            placeholder="如: WH-MAIN"
            :disabled="isEditWarehouse"
          />
        </el-form-item>
        <el-form-item
          label="仓库名称"
          prop="warehouse_name"
        >
          <el-input
            v-model="warehouseForm.warehouse_name"
            placeholder="如: 总厂装配中心主库"
          />
        </el-form-item>
        <el-form-item label="厂区位置">
          <el-input
            v-model="warehouseForm.location_desc"
            placeholder="如: 1号厂房西区"
          />
        </el-form-item>
        <el-form-item label="库管员">
          <el-input
            v-model="warehouseForm.manager_name"
            placeholder="孙仓管"
          />
        </el-form-item>
        <el-form-item label="默认主库">
          <el-switch
            v-model="warehouseForm.is_default"
            active-text="是"
            inactive-text="否"
          />
        </el-form-item>
        <el-form-item label="仓储说明">
          <el-input
            v-model="warehouseForm.notes"
            placeholder="管理要求说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="warehouseDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="warehouseSaving"
          @click="submitWarehouse"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 储位新建/编辑弹窗 -->
    <el-dialog
      v-model="locationDialogVisible"
      :title="isEditLocation ? `编辑 [${currentWarehouse?.warehouse_name}] 储位` : `为 [${currentWarehouse?.warehouse_name}] 添加储位`"
      width="460px"
      destroy-on-close
    >
      <el-form
        ref="locationFormRef"
        :model="locationForm"
        :rules="locationRules"
        label-width="100px"
      >
        <el-form-item
          label="储位编码"
          prop="location_code"
        >
          <el-input
            v-model="locationForm.location_code"
            placeholder="如: LOC-A01-02"
          />
        </el-form-item>
        <el-form-item
          label="储位名称"
          prop="location_name"
        >
          <el-input
            v-model="locationForm.location_name"
            placeholder="如: 高压标准件立体仓A区02架"
          />
        </el-form-item>
        <el-form-item label="默认储位">
          <el-switch
            v-model="locationForm.is_default"
            active-text="是"
            inactive-text="否"
          />
        </el-form-item>
        <el-form-item label="储位说明">
          <el-input
            v-model="locationForm.notes"
            placeholder="承重与规格限制"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="locationDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="locationSaving"
          @click="submitLocation"
        >
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus, Box, View } from '@element-plus/icons-vue'
import api from '@/api'

const route = useRoute()
const router = useRouter()
const getInitialTab = () => {
  const t = route.query.tab as string
  if (t === 'warehouse' || t === 'supplier' || t === 'customer') return t
  return 'customer'
}
const activeTab = ref(getInitialTab())

const goToWarehouseStock = (wh: any) => {
  router.push({
    path: '/erp/stock',
    query: { warehouse: wh.warehouse_name }
  })
}

watch(() => route.query.tab, (t) => {
  if (t === 'warehouse' || t === 'supplier' || t === 'customer') {
    activeTab.value = t
    handleTabChange(t)
  }
})

// ================= 客户主数据 =================
const customerList = ref<any[]>([])
const customerLoading = ref(false)
const customerSaving = ref(false)
const customerDialogVisible = ref(false)
const isEditCustomer = ref(false)
const customerFormRef = ref()
const customerSearch = ref({ keyword: '' })
const customerPagination = ref({ page: 1, size: 20, total: 0 })
const customerForm = ref<any>({
  customer_code: '',
  customer_name: '',
  short_name: '',
  industry: '',
  contact_person: '',
  contact_phone: '',
  email: '',
  address: '',
  notes: ''
})
const customerRules = {
  customer_code: [{ required: true, message: '请输入客户编码', trigger: 'blur' }],
  customer_name: [{ required: true, message: '请输入客户全称', trigger: 'blur' }]
}

const fetchCustomers = async () => {
  customerLoading.value = true
  try {
    const res: any = await api.get('/partners/customers', {
      params: {
        keyword: customerSearch.value.keyword || undefined,
        page: customerPagination.value.page,
        size: customerPagination.value.size
      }
    })
    customerList.value = res?.items || []
    customerPagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载客户数据失败')
  } finally {
    customerLoading.value = false
  }
}

const openAddCustomerDialog = () => {
  isEditCustomer.value = false
  customerForm.value = { customer_code: '', customer_name: '', short_name: '', industry: '', contact_person: '', contact_phone: '', email: '', address: '', notes: '' }
  customerDialogVisible.value = true
}

const openEditCustomerDialog = (row: any) => {
  isEditCustomer.value = true
  customerForm.value = { ...row }
  customerDialogVisible.value = true
}

const submitCustomer = async () => {
  if (!customerFormRef.value) return
  await customerFormRef.value.validate(async (valid: boolean) => {
    if (valid) {
      customerSaving.value = true
      try {
        if (isEditCustomer.value) {
          await api.put(`/partners/customers/${customerForm.value.id}`, customerForm.value)
          ElMessage.success('客户更新成功')
        } else {
          await api.post('/partners/customers', customerForm.value)
          ElMessage.success('客户创建成功')
        }
        customerDialogVisible.value = false
        fetchCustomers()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        customerSaving.value = false
      }
    }
  })
}

const handleDeleteCustomer = (row: any) => {
  ElMessageBox.confirm(`确认删除客户 [${row.customer_name}] 吗？`, '删除确认', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/partners/customers/${row.id}`)
      ElMessage.success('客户已删除')
      fetchCustomers()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

// ================= 供应商主数据 =================
const supplierList = ref<any[]>([])
const supplierLoading = ref(false)
const supplierSaving = ref(false)
const supplierDialogVisible = ref(false)
const isEditSupplier = ref(false)
const supplierFormRef = ref()
const supplierSearch = ref({ keyword: '', supplier_type: '' })
const supplierPagination = ref({ page: 1, size: 20, total: 0 })
const supplierForm = ref<any>({
  supplier_code: '',
  supplier_name: '',
  short_name: '',
  supplier_type: 'STANDARD_PARTS',
  contact_person: '',
  contact_phone: '',
  email: '',
  address: '',
  notes: ''
})
const supplierRules = {
  supplier_code: [{ required: true, message: '请输入供应商编码', trigger: 'blur' }],
  supplier_name: [{ required: true, message: '请输入供应商全称', trigger: 'blur' }]
}

const fetchSuppliers = async () => {
  supplierLoading.value = true
  try {
    const res: any = await api.get('/partners/suppliers', {
      params: {
        keyword: supplierSearch.value.keyword || undefined,
        supplier_type: supplierSearch.value.supplier_type || undefined,
        page: supplierPagination.value.page,
        size: supplierPagination.value.size
      }
    })
    supplierList.value = res?.items || []
    supplierPagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载供应商数据失败')
  } finally {
    supplierLoading.value = false
  }
}

const openAddSupplierDialog = () => {
  isEditSupplier.value = false
  supplierForm.value = { supplier_code: '', supplier_name: '', short_name: '', supplier_type: 'STANDARD_PARTS', contact_person: '', contact_phone: '', email: '', address: '', notes: '' }
  supplierDialogVisible.value = true
}

const openEditSupplierDialog = (row: any) => {
  isEditSupplier.value = true
  supplierForm.value = { ...row }
  supplierDialogVisible.value = true
}

const submitSupplier = async () => {
  if (!supplierFormRef.value) return
  await supplierFormRef.value.validate(async (valid: boolean) => {
    if (valid) {
      supplierSaving.value = true
      try {
        if (isEditSupplier.value) {
          await api.put(`/partners/suppliers/${supplierForm.value.id}`, supplierForm.value)
          ElMessage.success('供应商更新成功')
        } else {
          await api.post('/partners/suppliers', supplierForm.value)
          ElMessage.success('供应商创建成功')
        }
        supplierDialogVisible.value = false
        fetchSuppliers()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        supplierSaving.value = false
      }
    }
  })
}

const handleDeleteSupplier = (row: any) => {
  ElMessageBox.confirm(`确认删除供应商 [${row.supplier_name}] 吗？`, '删除确认', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/partners/suppliers/${row.id}`)
      ElMessage.success('供应商已删除')
      fetchSuppliers()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

const getSupplierTypeTag = (t: string) => {
  const map: Record<string, string> = {
    STANDARD_PARTS: 'primary',
    RAW_MATERIAL: 'warning',
    OUTSOURCE_MACHINING: 'danger',
    EQUIPMENT: 'info'
  }
  return map[t] || 'info'
}

const getSupplierTypeName = (t: string) => {
  const map: Record<string, string> = {
    STANDARD_PARTS: '外购标准件',
    RAW_MATERIAL: '特种原材料',
    OUTSOURCE_MACHINING: '外协机加/热处理',
    EQUIPMENT: '设备备件'
  }
  return map[t] || t
}

// ================= 仓库与库位管理 =================
const warehouseList = ref<any[]>([])
const warehouseLoading = ref(false)
const warehouseSaving = ref(false)
const warehouseDialogVisible = ref(false)
const isEditWarehouse = ref(false)
const warehouseFormRef = ref()
const warehouseForm = ref<any>({
  warehouse_code: '',
  warehouse_name: '',
  location_desc: '',
  manager_name: '',
  is_default: true,
  notes: ''
})
const warehouseRules = {
  warehouse_code: [{ required: true, message: '请输入仓库编码', trigger: 'blur' }],
  warehouse_name: [{ required: true, message: '请输入仓库名称', trigger: 'blur' }]
}

// 储位
const locationDialogVisible = ref(false)
const isEditLocation = ref(false)
const locationSaving = ref(false)
const currentWarehouse = ref<any>(null)
const locationFormRef = ref()
const locationForm = ref<any>({
  warehouse_id: null,
  location_code: '',
  location_name: '',
  is_default: false,
  notes: ''
})
const locationRules = {
  location_code: [{ required: true, message: '请输入储位编码', trigger: 'blur' }],
  location_name: [{ required: true, message: '请输入储位名称', trigger: 'blur' }]
}

const fetchWarehouses = async () => {
  warehouseLoading.value = true
  try {
    const res: any = await api.get('/partners/warehouses')
    warehouseList.value = res || []
  } catch (e) {
    ElMessage.error('加载仓库数据失败')
  } finally {
    warehouseLoading.value = false
  }
}

const openAddWarehouseDialog = () => {
  isEditWarehouse.value = false
  warehouseForm.value = { warehouse_code: '', warehouse_name: '', location_desc: '', manager_name: '', is_default: true, notes: '' }
  warehouseDialogVisible.value = true
}

const openEditWarehouseDialog = (wh: any) => {
  isEditWarehouse.value = true
  warehouseForm.value = { ...wh }
  warehouseDialogVisible.value = true
}

const submitWarehouse = async () => {
  if (!warehouseFormRef.value) return
  await warehouseFormRef.value.validate(async (valid: boolean) => {
    if (valid) {
      warehouseSaving.value = true
      try {
        if (isEditWarehouse.value) {
          await api.put(`/partners/warehouses/${warehouseForm.value.id}`, warehouseForm.value)
          ElMessage.success('仓库更新成功')
        } else {
          await api.post('/partners/warehouses', warehouseForm.value)
          ElMessage.success('仓库创建成功')
        }
        warehouseDialogVisible.value = false
        fetchWarehouses()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '保存失败')
      } finally {
        warehouseSaving.value = false
      }
    }
  })
}

const openAddLocationDialog = (wh: any) => {
  isEditLocation.value = false
  currentWarehouse.value = wh
  locationForm.value = { warehouse_id: wh.id, location_code: '', location_name: '', is_default: false, notes: '' }
  locationDialogVisible.value = true
}

const openEditLocationDialog = (wh: any, loc: any) => {
  isEditLocation.value = true
  currentWarehouse.value = wh
  locationForm.value = { ...loc }
  locationDialogVisible.value = true
}

const submitLocation = async () => {
  if (!locationFormRef.value) return
  await locationFormRef.value.validate(async (valid: boolean) => {
    if (valid) {
      locationSaving.value = true
      try {
        if (isEditLocation.value) {
          await api.put(`/partners/storage-locations/${locationForm.value.id}`, locationForm.value)
          ElMessage.success('储位更新成功')
        } else {
          await api.post('/partners/storage-locations', locationForm.value)
          ElMessage.success('储位创建成功')
        }
        locationDialogVisible.value = false
        fetchWarehouses()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || e.message || '保存失败')
      } finally {
        locationSaving.value = false
      }
    }
  })
}

const handleDeleteLocation = (row: any) => {
  ElMessageBox.confirm(`确认删除储位 [${row.location_code}] 吗？`, '删除确认', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/partners/storage-locations/${row.id}`)
      ElMessage.success('储位已删除')
      fetchWarehouses()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

const handleDeleteWarehouse = (wh: any) => {
  ElMessageBox.confirm(
    `确认删除仓库 [${wh.warehouse_name}] 及其下属所有储位吗？`,
    '删除确认',
    {
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.delete(`/partners/warehouses/${wh.id}`)
      ElMessage.success('仓库及其储位已删除')
      fetchWarehouses()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

const handleTabChange = (tab: string) => {
  if (tab === 'customer') fetchCustomers()
  else if (tab === 'supplier') fetchSuppliers()
  else if (tab === 'warehouse') fetchWarehouses()
}

onMounted(() => {
  handleTabChange(activeTab.value)
})
</script>

<style scoped>
.partner-page {
  display: flex;
  flex-direction: column;
}

.tabs-card {
  border-radius: 8px;
}

.tab-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.search-form {
  margin-bottom: -18px;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.warehouse-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(480px, 1fr));
  gap: 16px;
  margin-top: 12px;
}

.wh-card {
  border-radius: 8px;
}

.wh-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.wh-title {
  display: flex;
  align-items: center;
}

.wh-name {
  font-weight: 600;
  font-size: 15px;
  color: #303133;
}

.wh-meta {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 6px;
  font-size: 13px;
  color: #606266;
}

.wh-meta .label {
  color: #909399;
}
</style>
