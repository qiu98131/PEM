<template>
  <div>
    <!-- 成套技术资料受控发放弹窗 -->
    <el-dialog
      v-model="techDistributeDialogVisible"
      title="成套技术资料编制受控发放与车间工单联动"
      width="82%"
      destroy-on-close
    >
      <div style="margin-bottom: 16px;">
        <el-alert
          title="技术资料成套发放规程：由技术部（机械设计）与技术中心（自动化设计）汇总完成的成套工程图纸，加盖受控防伪红印并正式下发给车间与职能部门。勾选自动生成工单将直接驱动 MES 生产排产，实现图样数据秒级直达机加与装配工位！"
          type="warning"
          show-icon
          :closable="false"
        />
      </div>

      <el-form
        label-width="120px"
        size="default"
      >
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="非标作业号"
              required
            >
              <div style="display: flex; gap: 8px; width: 100%;">
                <el-input
                  v-model="techDistForm.job_no"
                  placeholder="如: T26012 或 P26012"
                  @change="handleLoadTechPackage"
                  @keyup.enter="handleLoadTechPackage"
                />
                <el-button
                  type="primary"
                  :loading="packageLoading"
                  @click="handleLoadTechPackage"
                >
                  提取成套资料
                </el-button>
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="建议发放单号">
              <el-input
                v-model="techDistForm.dist_no"
                placeholder="DIST-(T|P)YYNNN-XX"
                style="font-family: monospace; font-weight: bold; color: #e6a23c;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="资料包主题"
          required
        >
          <el-input
            v-model="techDistForm.title"
            placeholder="请输入成套技术资料发放主题"
          />
        </el-form-item>

        <!-- 资料包就绪统计卡片 -->
        <div
          v-if="techPackageData"
          style="background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px 16px; margin-bottom: 16px;"
        >
          <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
            <span style="font-weight: 600; color: #1e293b;">
              📦 作业号 [{{ techPackageData.job_no }}] 资料包编制概况
            </span>
            <div>
              <el-tag
                :type="techPackageData.is_ready_for_distribute ? 'success' : 'warning'"
                size="default"
              >
                {{ techPackageData.is_ready_for_distribute ? '✔ 全套图纸已核准 (就绪可发)' : '⏳ 部分图纸会签中' }}
              </el-tag>
            </div>
          </div>
          <el-row
            :gutter="12"
            style="font-size: 13px; color: #475569;"
          >
            <el-col :span="6">
              包含图纸总数：<strong style="color: #0284c7;">{{ techPackageData.total_docs }}</strong> 份
            </el-col>
            <el-col :span="6">
              会签核准通过：<strong style="color: #16a34a;">{{ techPackageData.approved_docs }}</strong> 份
            </el-col>
            <el-col :span="6">
              待审核图纸：<strong style="color: #dc2626;">{{ techPackageData.pending_docs }}</strong> 份
            </el-col>
            <el-col :span="6">
              关联技术通知单：<strong>{{ techPackageData.tech_notices?.length || 0 }}</strong> 份
            </el-col>
          </el-row>
        </div>

        <el-form-item
          label="受控接收部门"
          required
        >
          <el-checkbox-group v-model="techDistForm.target_depts">
            <el-checkbox
              label="机加车间"
              border
            >
              机加车间 (零部件制造)
            </el-checkbox>
            <el-checkbox
              label="装配车间"
              border
            >
              装配车间 (总成装配)
            </el-checkbox>
            <el-checkbox
              label="生计部"
              border
            >
              生计部 (生产计划)
            </el-checkbox>
            <el-checkbox
              label="物保部"
              border
            >
              物保部 (物料保障)
            </el-checkbox>
            <el-checkbox
              label="质保部"
              border
            >
              质保部 (质量检验)
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>

        <el-form-item label="生产工单联动">
          <el-switch
            v-model="techDistForm.auto_generate_work_orders"
            active-text="同步自动生成车间加工与装配工单 (MES WorkOrder)"
            inactive-text="仅图纸受控发放，暂不驱动工单"
          />
        </el-form-item>

        <el-form-item label="工艺交底备注">
          <el-input
            v-model="techDistForm.remark"
            type="textarea"
            :rows="2"
            placeholder="填写下料、特种加工、装配公差及关键工序质量控制交底事项"
          />
        </el-form-item>
      </el-form>

      <!-- 图纸明细勾选区 -->
      <div style="margin-top: 10px;">
        <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px;">
          <span style="font-weight: 600; font-size: 14px; color: #1e293b;">
            受控图纸明细清单 (已选 {{ selectedPackageDocs.length }} / {{ allPackageDocs.length }} 份)
          </span>
          <el-button
            size="small"
            type="primary"
            link
            @click="selectAllPackageDocs"
          >
            全选当前作业图纸
          </el-button>
        </div>
        <el-table
          ref="packageTableRef"
          :data="allPackageDocs"
          size="small"
          border
          stripe
          max-height="260"
          @selection-change="handlePackageSelectionChange"
        >
          <el-table-column
            type="selection"
            width="45"
            align="center"
          />
          <el-table-column
            prop="doc_code"
            label="图纸代号"
            width="180"
          >
            <template #default="{ row }">
              <span style="font-weight: 600; color: #2563eb;">{{ row.doc_code }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="doc_name"
            label="图纸名称"
            min-width="160"
            show-overflow-tooltip
          />
          <el-table-column
            prop="group_type"
            label="专业类别"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.group_type === '机械' ? 'primary' : (row.group_type === '电气自动化' ? 'success' : 'info')"
                size="small"
              >
                {{ row.group_type }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="revision"
            label="版本"
            width="70"
            align="center"
          >
            <template #default="{ row }">
              Rev {{ row.revision }}
            </template>
          </el-table-column>
          <el-table-column
            prop="cad_drawing_type"
            label="图纸类型"
            width="120"
            align="center"
          >
            <template #default="{ row }">
              {{ row.cad_drawing_type === 'ASSEMBLY_DRAWING' ? '装配总成图' : '零部件图' }}
            </template>
          </el-table-column>
          <el-table-column
            prop="lifecycle_state"
            label="当前审批状态"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.lifecycle_state === 'APPROVED' || row.lifecycle_state === 'RELEASED' ? 'success' : 'warning'"
                size="small"
              >
                {{ row.lifecycle_state === 'APPROVED' ? '会签通过待发' : (row.lifecycle_state === 'RELEASED' ? '已发布受控' : row.lifecycle_state) }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>

      <template #footer>
        <el-button @click="techDistributeDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="danger"
          :loading="distributeSubmitting"
          :disabled="selectedPackageDocs.length === 0"
          @click="submitTechDistribute"
        >
          🛡️ 加盖受控章并正式发放
        </el-button>
      </template>
    </el-dialog>

    <!-- 受控发放历史台账抽屉 -->
    <el-drawer
      v-model="distHistoryDrawerVisible"
      title="PLM 成套技术资料受控发放台账与工单联动跟踪"
      size="65%"
      destroy-on-close
    >
      <div style="padding: 0 10px;">
        <div style="display: flex; gap: 10px; margin-bottom: 12px;">
          <el-input
            v-model="distHistoryJobNo"
            placeholder="按非标作业号筛选，如 T26012"
            clearable
            style="width: 220px;"
            @keyup.enter="fetchDistHistory"
          />
          <el-button
            type="primary"
            :loading="distHistoryLoading"
            @click="fetchDistHistory"
          >
            查询台账
          </el-button>
        </div>

        <el-table
          v-loading="distHistoryLoading"
          :data="distHistoryList"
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
            prop="job_no"
            label="作业号"
            width="100"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                type="warning"
                size="small"
              >
                {{ row.job_no }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="title"
            label="发放主题"
            min-width="160"
            show-overflow-tooltip
          />
          <el-table-column
            label="接收车间/部门"
            min-width="180"
          >
            <template #default="{ row }">
              <div style="display: flex; flex-wrap: wrap; gap: 3px;">
                <el-tag
                  v-for="d in row.target_depts"
                  :key="d"
                  size="small"
                  type="info"
                >
                  {{ d }}
                </el-tag>
              </div>
            </template>
          </el-table-column>
          <el-table-column
            prop="work_orders_count"
            label="联动工单"
            width="90"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                :type="row.work_orders_count > 0 ? 'success' : 'info'"
                size="small"
              >
                {{ row.work_orders_count }} 笔
              </el-tag>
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
            width="140"
            align="center"
          />
          <el-table-column
            label="操作"
            width="130"
            align="center"
            fixed="right"
          >
            <template #default="{ row }">
              <el-button
                type="primary"
                size="small"
                link
                @click="openDistDetailModal(row.id)"
              >
                查看明细
              </el-button>
              <el-button
                type="success"
                size="small"
                link
                @click="handleReGenerateWorkOrders(row.id)"
              >
                补充工单
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 发放单详情与关联工单弹窗 -->
    <el-dialog
      v-model="distDetailModalVisible"
      title="技术资料受控发放单详情"
      width="60%"
      destroy-on-close
    >
      <div v-if="activeDistDetail">
        <el-descriptions
          :column="2"
          border
          size="small"
          style="margin-bottom: 16px;"
        >
          <el-descriptions-item label="发放单号">
            {{ activeDistDetail.dist_no }}
          </el-descriptions-item>
          <el-descriptions-item label="所属作业号">
            {{ activeDistDetail.job_no }}
          </el-descriptions-item>
          <el-descriptions-item label="发放人">
            {{ activeDistDetail.distributed_by }}
          </el-descriptions-item>
          <el-descriptions-item label="发放时间">
            {{ activeDistDetail.distributed_at }}
          </el-descriptions-item>
          <el-descriptions-item
            label="受控印章"
            :span="2"
          >
            <el-tag
              type="danger"
              size="small"
            >
              🛡️ {{ activeDistDetail.stamp_info?.stamp_no }} ({{ activeDistDetail.stamp_info?.stamp_text }})
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item
            label="接收部门"
            :span="2"
          >
            {{ activeDistDetail.target_depts?.join(', ') }}
          </el-descriptions-item>
        </el-descriptions>

        <div style="font-weight: 600; margin-bottom: 8px; font-size: 13px;">
          联动生成的车间生产工单 (共 {{ activeDistDetail.work_orders?.length || 0 }} 笔)
        </div>
        <el-table
          :data="activeDistDetail.work_orders || []"
          size="small"
          border
          stripe
          max-height="240"
        >
          <el-table-column
            prop="order_no"
            label="工单编号"
            width="160"
          />
          <el-table-column
            prop="doc_code"
            label="关联图纸代号"
            min-width="160"
          />
          <el-table-column
            prop="doc_revision"
            label="版本"
            width="70"
            align="center"
          />
          <el-table-column
            prop="current_step"
            label="当前工序"
            width="100"
            align="center"
          />
          <el-table-column
            prop="manager_name"
            label="负责人"
            width="90"
            align="center"
          />
          <el-table-column
            prop="status"
            label="工单状态"
            width="100"
            align="center"
          />
        </el-table>
      </div>
      <template #footer>
        <el-button @click="distDetailModalVisible = false">
          关闭
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

const emit = defineEmits<{
  (e: 'refresh'): void
}>()

const router = useRouter()

const techDistributeDialogVisible = ref(false)
const packageLoading = ref(false)
const distributeSubmitting = ref(false)
const techPackageData = ref<any>(null)
const allPackageDocs = ref<any[]>([])
const selectedPackageDocs = ref<any[]>([])
const packageTableRef = ref()

const techDistForm = ref({
  job_no: '',
  dist_no: '',
  title: '',
  target_depts: ['机加车间', '装配车间', '生计部', '物保部', '质保部'],
  remark: '',
  auto_generate_work_orders: true
})

const distHistoryDrawerVisible = ref(false)
const distHistoryLoading = ref(false)
const distHistoryJobNo = ref('')
const distHistoryList = ref<any[]>([])

const distDetailModalVisible = ref(false)
const activeDistDetail = ref<any>(null)

const openTechDistributeDialog = async (targetJobNo = '') => {
  techDistForm.value.job_no = targetJobNo
  techDistForm.value.dist_no = ''
  techDistForm.value.title = targetJobNo ? `【${targetJobNo}】成套技术资料生产制造受控发放包` : ''
  techDistForm.value.target_depts = ['机加车间', '装配车间', '生计部', '物保部', '质保部']
  techDistForm.value.remark = ''
  techDistForm.value.auto_generate_work_orders = true
  techPackageData.value = null
  allPackageDocs.value = []
  selectedPackageDocs.value = []

  techDistributeDialogVisible.value = true

  if (targetJobNo) {
    await handleLoadTechPackage()
  }
}

const handleLoadTechPackage = async () => {
  const jobNo = techDistForm.value.job_no?.trim()
  if (!jobNo) {
    ElMessage.warning('请输入需要发放的非标作业号')
    return
  }

  packageLoading.value = true
  try {
    const res: any = await api.get(`/documents/tech-packages/${jobNo}`)
    techPackageData.value = res

    const combined: any[] = []
    ;(res.mechanical_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '机械' }))
    ;(res.electrical_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '电气自动化' }))
    ;(res.general_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '综合图样' }))
    allPackageDocs.value = combined

    try {
      const noRes: any = await api.get('/documents/tech-packages/seq/next-dist-no', {
        params: { job_no: jobNo }
      })
      if (noRes?.next_dist_no) {
        techDistForm.value.dist_no = noRes.next_dist_no
      }
    } catch {
      techDistForm.value.dist_no = `DIST-${jobNo}-01`
    }

    if (!techDistForm.value.title) {
      techDistForm.value.title = `【${jobNo}】成套技术资料生产制造受控发放包`
    }

    setTimeout(() => {
      selectAllPackageDocs()
    }, 100)
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '加载成套技术资料失败')
  } finally {
    packageLoading.value = false
  }
}

const selectAllPackageDocs = () => {
  if (packageTableRef.value && allPackageDocs.value.length > 0) {
    allPackageDocs.value.forEach(row => {
      packageTableRef.value.toggleRowSelection(row, true)
    })
  }
}

const handlePackageSelectionChange = (val: any[]) => {
  selectedPackageDocs.value = val
}

const submitTechDistribute = async () => {
  if (!techDistForm.value.job_no?.trim()) {
    ElMessage.warning('非标作业号不能为空')
    return
  }
  if (!techDistForm.value.title?.trim()) {
    ElMessage.warning('资料包主题不能为空')
    return
  }
  if (!techDistForm.value.target_depts || techDistForm.value.target_depts.length === 0) {
    ElMessage.warning('请至少选择一个受控接收部门')
    return
  }
  if (selectedPackageDocs.value.length === 0) {
    ElMessage.warning('请在明细列表中勾选需要受控发放的图纸')
    return
  }

  const payload = {
    job_no: techDistForm.value.job_no.trim(),
    dist_no: techDistForm.value.dist_no?.trim() || undefined,
    title: techDistForm.value.title.trim(),
    target_depts: techDistForm.value.target_depts,
    items: selectedPackageDocs.value.map(d => ({
      doc_id: d.doc_id,
      doc_code: d.doc_code,
      doc_name: d.doc_name,
      revision: d.revision || 'A',
      drawing_stage: d.drawing_stage,
      cad_drawing_type: d.cad_drawing_type,
      preview_url: d.preview_url,
      companion_3d_url: d.companion_3d_url
    })),
    remark: techDistForm.value.remark,
    auto_generate_work_orders: techDistForm.value.auto_generate_work_orders
  }

  distributeSubmitting.value = true
  try {
    const res: any = await api.post('/documents/tech-packages/distribute', payload)
    techDistributeDialogVisible.value = false
    emit('refresh')

    ElMessageBox.confirm(
      `受控发放成功！已正式下发 ${payload.items.length} 份图样至 [${payload.target_depts.join(', ')}]，` +
      `已自动驱动生成 ${res?.work_orders_count || 0} 笔车间加工/装配工单。\n是否立即前往查看作业号全价值链全景视图？`,
      '发放完成通知',
      {
        confirmButtonText: '查看全链看板',
        cancelButtonText: '留在图文档中心',
        type: 'success'
      }
    ).then(() => {
      router.push(`/erp/job-chain/${payload.job_no}`)
    }).catch(() => {})
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '成套资料受控发放失败')
  } finally {
    distributeSubmitting.value = false
  }
}

const openDistHistoryDrawer = async (defaultJobNo = '') => {
  distHistoryDrawerVisible.value = true
  distHistoryJobNo.value = defaultJobNo
  await fetchDistHistory()
}

const fetchDistHistory = async () => {
  distHistoryLoading.value = true
  try {
    const res: any = await api.get('/documents/tech-packages/distributions/list', {
      params: {
        job_no: distHistoryJobNo.value?.trim() || undefined,
        page: 1,
        size: 50
      }
    })
    distHistoryList.value = res?.items || []
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '获取发放台账失败')
  } finally {
    distHistoryLoading.value = false
  }
}

const openDistDetailModal = async (distId: number) => {
  try {
    const res: any = await api.get(`/documents/tech-packages/distributions/${distId}`)
    activeDistDetail.value = res
    distDetailModalVisible.value = true
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.msg || e?.message || '获取发放详情失败')
  }
}

const handleReGenerateWorkOrders = async (distId: number) => {
  try {
    await ElMessageBox.confirm('确定要根据此受控发放单明细补充生成/更新车间工单吗？', '提示', {
      confirmButtonText: '确定生成',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const res: any = await api.post('/documents/tech-packages/generate-work-orders', {
      dist_id: distId
    })
    ElMessage.success(`操作成功！已生成/更新 ${res?.length || 0} 笔生产工单`)
    await fetchDistHistory()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e?.response?.data?.msg || e?.message || '生成工单失败')
    }
  }
}

defineExpose({
  openTechDistributeDialog,
  openDistHistoryDrawer
})
</script>
