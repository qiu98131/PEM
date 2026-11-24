<template>
  <div class="asm-sat-page">
    <el-card shadow="never">
      <template #header>
        <div class="toolbar">
          <div class="left-filters">
            <el-input
              v-model="keyword"
              placeholder="搜索 SAT单号 / 作业号 / 客户名称..."
              clearable
              style="width: 260px;"
              @keyup.enter="loadList"
            />
            <el-select
              v-model="statusFilter"
              placeholder="验收状态"
              clearable
              style="width: 160px;"
              @change="loadList"
            >
              <el-option
                label="调试安装中"
                value="IN_PROGRESS"
              />
              <el-option
                label="待售后审批"
                value="PENDING_CONFIRM"
              />
              <el-option
                label="终验收合格"
                value="PASSED"
              />
              <el-option
                label="整改中"
                value="RECTIFYING"
              />
            </el-select>
            <el-button
              type="primary"
              @click="loadList"
            >
              查询
            </el-button>
          </div>
          <div class="right-actions">
            <el-button
              type="success"
              plain
              @click="openFromShippingDialog"
            >
              从发货单建出厂档案
            </el-button>
            <el-button
              type="primary"
              @click="openCreateSatDialog"
            >
              + 新建现场安调验收单
            </el-button>
          </div>
        </div>
      </template>

      <el-alert
        type="info"
        :closable="false"
        style="margin-bottom: 12px;"
      >
        质保期双限规则：<strong>现场终验收 (SAT) 合格起 12 个月，或发货出库日起 18 个月，以先到者为准</strong>；终验收审批支持指定售后服务人员并同步闭环钉钉官方待办。
      </el-alert>

      <el-table
        v-loading="loading"
        :data="rows"
        border
        stripe
      >
        <el-table-column
          prop="sat_no"
          label="验收单号"
          width="145"
        />
        <el-table-column
          prop="serial_no"
          label="设备出厂编号 (SN)"
          width="180"
        />
        <el-table-column
          prop="job_no"
          label="作业号"
          width="100"
        />
        <el-table-column
          prop="customer_name"
          label="客户名称"
          min-width="180"
          show-overflow-tooltip
        />
        <el-table-column
          prop="engineer_name"
          label="调试工程师"
          width="110"
        />
        <el-table-column
          prop="approver_name"
          label="指定售后审批人"
          width="130"
        />
        <el-table-column
          label="双限质保区间"
          width="210"
        >
          <template #default="{ row }">
            <div v-if="row.warranty_end_date">
              <span>{{ row.warranty_start_date || '-' }} ~ {{ row.warranty_end_date }}</span>
              <el-tag
                size="small"
                style="margin-left: 6px;"
                :type="warrantyTagType(row.warranty_status)"
              >
                {{ warrantyStatusText(row.warranty_status) }}
              </el-tag>
            </div>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="status"
          label="验收状态"
          width="120"
        >
          <template #default="{ row }">
            <el-tag :type="satStatusTag(row.status)">
              {{ satStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="220"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.status !== 'PASSED'"
              type="primary"
              link
              size="small"
              @click="openSubmitDialog(row)"
            >
              提交售后审核
            </el-button>
            <el-button
              v-if="row.status !== 'PASSED'"
              type="success"
              link
              size="small"
              @click="openPassDialog(row)"
            >
              终验收合格
            </el-button>
            <el-button
              type="info"
              link
              size="small"
              @click="openDetailDrawer(row)"
            >
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 1. 从发货单一键建档 -->
    <el-dialog
      v-model="shippingDialogVisible"
      title="从 ERP 包装发货单一键生成出厂设备档案"
      width="560px"
    >
      <el-form
        :model="shippingForm"
        label-width="130px"
      >
        <el-form-item
          label="选择包装发货单"
          required
        >
          <el-select
            v-model="shippingForm.shipping_id"
            filterable
            placeholder="请选择发货单"
            style="width: 100%;"
          >
            <el-option
              v-for="s in shippings"
              :key="s.id"
              :label="`${s.shipping_no} | ${s.job_no} | ${s.customer_name}`"
              :value="s.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="出厂序列号 (选填)">
          <el-input
            v-model="shippingForm.serial_no"
            placeholder="留空则按发货单自动生成 SN"
          />
        </el-form-item>
        <el-form-item label="控制端运行系统">
          <el-select
            v-model="shippingForm.control_os"
            style="width: 100%;"
          >
            <el-option
              label="Windows (当前默认)"
              value="WINDOWS"
            />
            <el-option
              label="Ubuntu"
              value="UBUNTU"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="本地落盘数据库">
          <el-select
            v-model="shippingForm.local_db_type"
            style="width: 100%;"
          >
            <el-option
              label="MySQL (当前单机默认)"
              value="MYSQL"
            />
            <el-option
              label="PostgreSQL (后期切换)"
              value="POSTGRESQL"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="shippingDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitFromShipping"
        >
          立即建档
        </el-button>
      </template>
    </el-dialog>

    <!-- 2. 新建 SAT 验收单 -->
    <el-dialog
      v-model="createDialogVisible"
      title="新建现场安调与终验收 (SAT) 单"
      width="580px"
    >
      <el-form
        :model="createForm"
        label-width="135px"
      >
        <el-form-item
          label="选择出厂设备"
          required
        >
          <el-select
            v-model="createForm.asset_id"
            filterable
            placeholder="请选择设备档案"
            style="width: 100%;"
          >
            <el-option
              v-for="a in assets"
              :key="a.id"
              :label="`${a.serial_no} | ${a.asset_name} (${a.customer_name || '未绑定客户'})`"
              :value="a.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="指定售后审批人">
          <el-select
            v-model="createForm.approver_id"
            filterable
            clearable
            placeholder="默认指定售后服务人员"
            style="width: 100%;"
          >
            <el-option
              v-for="u in staffList"
              :key="u.id"
              :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''} (${u.department || '-'})`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="安装启动日期">
          <el-date-picker
            v-model="createForm.install_start_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="操作培训参训人">
          <el-input
            v-model="createForm.trainee_names"
            placeholder="例如：张工、李工"
          />
        </el-form-item>
        <el-form-item label="备注说明">
          <el-input
            v-model="createForm.notes"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitCreateSat"
        >
          创建验收单
        </el-button>
      </template>
    </el-dialog>

    <!-- 3. 提交指定售后人员审批 -->
    <el-dialog
      v-model="submitDialogVisible"
      title="提交 SAT 验收给指定售后服务人员审批"
      width="460px"
    >
      <el-form label-width="130px">
        <el-form-item label="指定售后审批人">
          <el-select
            v-model="submitApproverId"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="u in staffList"
              :key="u.id"
              :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''}`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="submitDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="confirmSubmitSat"
        >
          派发钉钉待办
        </el-button>
      </template>
    </el-dialog>

    <!-- 4. 终验收合格通过 -->
    <el-dialog
      v-model="passDialogVisible"
      title="确认现场终验收 (SAT) 合格并锁定质保"
      width="500px"
    >
      <el-form
        :model="passForm"
        label-width="135px"
      >
        <el-form-item
          label="终验收合格日期"
          required
        >
          <el-date-picker
            v-model="passForm.sat_pass_date"
            type="date"
            value-format="YYYY-MM-DD"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="指定售后审批人">
          <el-select
            v-model="passForm.approver_id"
            filterable
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="u in staffList"
              :key="u.id"
              :label="`${u.name}${u.is_after_sales_role ? ' [售后]' : ''}`"
              :value="u.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="已完成现场培训">
          <el-switch v-model="passForm.training_completed" />
        </el-form-item>
        <el-form-item label="验收签章备注">
          <el-input
            v-model="passForm.notes"
            type="textarea"
            :rows="2"
            placeholder="现场70MPa通水保压验收合格，双限质保自动锁定"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          @click="confirmPassSat"
        >
          确认合格并锁算质保
        </el-button>
      </template>
    </el-dialog>

    <!-- 5. 详情抽屉 -->
    <el-drawer
      v-model="detailDrawerVisible"
      :title="`现场终验收详情 - ${currentSat?.sat_no || ''}`"
      size="520px"
    >
      <div v-if="currentSat">
        <el-descriptions
          :column="1"
          border
          size="small"
        >
          <el-descriptions-item label="设备出厂编号">
            {{ currentSat.serial_no }}
          </el-descriptions-item>
          <el-descriptions-item label="客户名称">
            {{ currentSat.customer_name }}
          </el-descriptions-item>
          <el-descriptions-item label="指定售后审批人">
            {{ currentSat.approver_name || '-' }}
          </el-descriptions-item>
          <el-descriptions-item label="终验收合格日期">
            {{ currentSat.sat_pass_date || '待验收' }}
          </el-descriptions-item>
          <el-descriptions-item label="锁定质保期">
            {{ currentSat.warranty_start_date || '-' }} ~ {{ currentSat.warranty_end_date || '-' }} ({{ warrantyStatusText(currentSat.warranty_status) }})
          </el-descriptions-item>
        </el-descriptions>

        <h4 style="margin: 16px 0 8px;">
          现场通水试车核验项目
        </h4>
        <el-table
          :data="currentSat.commissioning_items || []"
          border
          size="small"
        >
          <el-table-column
            prop="item_name"
            label="调试项目"
          />
          <el-table-column
            prop="standard"
            label="验收基准"
          />
          <el-table-column
            prop="result"
            label="结论"
            width="90"
          />
        </el-table>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { asmApi } from '@/api/asm'

const loading = ref(false)
const keyword = ref('')
const statusFilter = ref('')
const rows = ref<any[]>([])
const assets = ref<any[]>([])
const shippings = ref<any[]>([])
const staffList = ref<any[]>([])

const shippingDialogVisible = ref(false)
const createDialogVisible = ref(false)
const submitDialogVisible = ref(false)
const passDialogVisible = ref(false)
const detailDrawerVisible = ref(false)
const currentSat = ref<any>(null)
const submitApproverId = ref<number | undefined>(undefined)

const shippingForm = ref({
  shipping_id: undefined as number | undefined,
  serial_no: '',
  control_os: 'WINDOWS',
  local_db_type: 'MYSQL'
})

const createForm = ref({
  asset_id: undefined as number | undefined,
  approver_id: undefined as number | undefined,
  install_start_date: '',
  trainee_names: '',
  notes: ''
})

const passForm = ref({
  sat_pass_date: new Date().toISOString().slice(0, 10),
  approver_id: undefined as number | undefined,
  training_completed: true,
  notes: ''
})

const warrantyTagType = (s?: string) => {
  if (s === 'IN_WARRANTY') return 'success'
  if (s === 'EXPIRING_SOON') return 'warning'
  if (s === 'OUT_OF_WARRANTY') return 'danger'
  return 'info'
}

const warrantyStatusText = (s?: string) => {
  const map: Record<string, string> = {
    PRE_ACTIVATED: '待验收暂估',
    IN_WARRANTY: '保内',
    EXPIRING_SOON: '即将过保',
    OUT_OF_WARRANTY: '已过保'
  }
  return map[s || ''] || s || '-'
}

const satStatusTag = (s: string) => {
  if (s === 'PASSED') return 'success'
  if (s === 'PENDING_CONFIRM') return 'warning'
  if (s === 'RECTIFYING') return 'danger'
  return 'info'
}

const satStatusText = (s: string) => {
  const map: Record<string, string> = {
    DRAFT: '草稿',
    IN_PROGRESS: '安装调试中',
    PENDING_CONFIRM: '待售后审批',
    PASSED: '终验收合格',
    RECTIFYING: '整改中'
  }
  return map[s] || s
}

const loadList = async () => {
  loading.value = true
  try {
    const res = await asmApi.listInstallations({
      keyword: keyword.value || undefined,
      status: statusFilter.value || undefined,
      page: 1,
      size: 50
    })
    rows.value = res.items || []
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '加载 SAT 列表失败')
  } finally {
    loading.value = false
  }
}

const loadBaseOptions = async () => {
  try {
    const [assetList, staff] = await Promise.all([
      asmApi.listEquipments(),
      asmApi.listServiceStaff()
    ])
    assets.value = assetList || []
    staffList.value = staff || []
  } catch (e) {}
}

const openFromShippingDialog = async () => {
  try {
    const res = await asmApi.listShippings(50)
    shippings.value = res.items || []
  } catch (e) {}
  shippingDialogVisible.value = true
}

const submitFromShipping = async () => {
  if (!shippingForm.value.shipping_id) {
    ElMessage.warning('请选择发货单')
    return
  }
  try {
    const asset = await asmApi.createAssetFromShipping(shippingForm.value.shipping_id, {
      serial_no: shippingForm.value.serial_no || undefined,
      control_os: shippingForm.value.control_os,
      local_db_type: shippingForm.value.local_db_type
    })
    ElMessage.success(`成功建档出厂设备 ${asset.serial_no}`)
    shippingDialogVisible.value = false
    await loadBaseOptions()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '建档失败')
  }
}

const openCreateSatDialog = async () => {
  await loadBaseOptions()
  createDialogVisible.value = true
}

const submitCreateSat = async () => {
  if (!createForm.value.asset_id) {
    ElMessage.warning('请选择出厂设备')
    return
  }
  try {
    await asmApi.createInstallation({
      asset_id: createForm.value.asset_id,
      approver_id: createForm.value.approver_id,
      install_start_date: createForm.value.install_start_date || undefined,
      trainee_names: createForm.value.trainee_names || undefined,
      notes: createForm.value.notes || undefined
    })
    ElMessage.success('已新建现场验收单')
    createDialogVisible.value = false
    loadList()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '创建失败')
  }
}

const openSubmitDialog = (row: any) => {
  currentSat.value = row
  submitApproverId.value = row.approver_id || staffList.value[0]?.id
  submitDialogVisible.value = true
}

const confirmSubmitSat = async () => {
  if (!currentSat.value) return
  try {
    await asmApi.submitInstallation(currentSat.value.id, submitApproverId.value)
    ElMessage.success('已提交并派发钉钉审批待办')
    submitDialogVisible.value = false
    loadList()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '提交失败')
  }
}

const openPassDialog = (row: any) => {
  currentSat.value = row
  passForm.value.approver_id = row.approver_id
  passDialogVisible.value = true
}

const confirmPassSat = async () => {
  if (!currentSat.value) return
  try {
    await asmApi.passInstallation(currentSat.value.id, passForm.value)
    ElMessage.success('终验收已通过并锁定双限质保期')
    passDialogVisible.value = false
    loadList()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '验收确认失败')
  }
}

const openDetailDrawer = (row: any) => {
  currentSat.value = row
  detailDrawerVisible.value = true
}

onMounted(() => {
  loadList()
  loadBaseOptions()
})
</script>

<style scoped>
.asm-sat-page {
  padding: 4px;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.left-filters,
.right-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
</style>
