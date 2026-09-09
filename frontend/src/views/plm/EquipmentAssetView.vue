<template>
  <div class="equipment-page">
    <!-- 1. 顶部数据指标汇总卡片 -->
    <el-row
      :gutter="16"
      class="stat-row"
    >
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-inner">
            <div class="stat-info">
              <span class="stat-label">出厂在运设备总数</span>
              <span class="stat-value">{{ assets.length }} <small>台</small></span>
            </div>
            <el-icon class="stat-icon blue">
              <Platform />
            </el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-inner">
            <div class="stat-info">
              <span class="stat-label">健康正常机台</span>
              <span class="stat-value green">{{ healthyCount }} <small>台</small></span>
            </div>
            <el-icon class="stat-icon green">
              <CircleCheck />
            </el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-inner">
            <div class="stat-info">
              <span class="stat-label">临近维保预警</span>
              <span class="stat-value warning">{{ warningCount }} <small>台</small></span>
            </div>
            <el-icon class="stat-icon warning">
              <Warning />
            </el-icon>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card
          shadow="hover"
          class="stat-card"
        >
          <div class="stat-inner">
            <div class="stat-info">
              <span class="stat-label">超期服役告警</span>
              <span class="stat-value danger">{{ criticalCount }} <small>台</small></span>
            </div>
            <el-icon class="stat-icon danger">
              <Bell />
            </el-icon>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 2. 主列表卡片 -->
    <el-card
      shadow="never"
      class="main-card"
      style="margin-top: 14px;"
    >
      <div class="toolbar-bar">
        <div class="left-filters">
          <el-input
            v-model="searchKeyword"
            placeholder="搜索机台出厂编号、设备名称或客户..."
            clearable
            style="width: 320px;"
            @keyup.enter="loadAssets"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-select
            v-model="statusFilter"
            placeholder="运行状态"
            clearable
            style="width: 140px;"
            @change="loadAssets"
          >
            <el-option
              label="全部状态"
              value=""
            />
            <el-option
              label="运行中 (RUNNING)"
              value="RUNNING"
            />
            <el-option
              label="维保中 (MAINTENANCE)"
              value="MAINTENANCE"
            />
            <el-option
              label="已退役 (RETIRED)"
              value="RETIRED"
            />
          </el-select>
          <el-button
            type="primary"
            plain
            @click="loadAssets"
          >
            <el-icon><Refresh /></el-icon> 查询
          </el-button>
        </div>

        <div class="right-actions">
          <el-button
            type="info"
            plain
            @click="openServiceKitsDialog"
          >
            <el-icon><Collection /></el-icon> 预制维保服务包
          </el-button>
          <el-button
            type="primary"
            @click="openCreateDialog"
          >
            <el-icon><Plus /></el-icon> 登记出厂新机台
          </el-button>
        </div>
      </div>

      <!-- 设备列表表格 -->
      <el-table
        v-loading="loading"
        :data="assets"
        border
        stripe
        style="width: 100%; margin-top: 14px;"
      >
        <el-table-column
          type="index"
          label="#"
          width="45"
          align="center"
        />
        <el-table-column
          prop="serial_no"
          label="出厂序列号"
          width="180"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              style="font-weight: 700;"
              @click="openNameplate(row)"
            >
              🏷️ {{ row.serial_no }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column
          prop="asset_name"
          label="设备资产名称"
          min-width="180"
          show-overflow-tooltip
        />
        <el-table-column
          label="出厂生产 MBOM"
          width="180"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="success"
            >
              {{ row.bom_code || `BOM-${row.bom_id}` }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="customer_name"
          label="交付客户单位"
          width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            {{ row.customer_name || '内部验证机组' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="running_hours"
          label="当前累计工时"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              effect="plain"
              type="primary"
            >
              ⏱️ {{ row.running_hours }} 小时
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="manufacture_date"
          label="制造出厂日"
          width="115"
          align="center"
        >
          <template #default="{ row }">
            {{ row.manufacture_date || '-' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="status"
          label="运行状态"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="row.status === 'RUNNING' ? 'success' : (row.status === 'MAINTENANCE' ? 'warning' : 'info')"
              size="small"
            >
              {{ row.status === 'RUNNING' ? '运行中' : (row.status === 'MAINTENANCE' ? '维保中' : '已退役') }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="数字孪生与追溯操作"
          width="280"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openNameplate(row)"
            >
              🏷️ 出厂铭牌
            </el-button>
            <el-button
              link
              type="success"
              size="small"
              @click="openHealthRadar(row)"
            >
              🩺 维保雷达
            </el-button>
            <el-button
              link
              type="warning"
              size="small"
              @click="openHoursUpdate(row)"
            >
              ⏱️ 工时填报
            </el-button>
            <el-button
              link
              type="danger"
              size="small"
              @click="handleDelete(row)"
            >
              归档
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 3. 出厂机台登记对话框 -->
    <el-dialog
      v-model="createVisible"
      title="🏭 登记出厂实物机台 (绑定生产 MBOM 与生成二维码)"
      width="680px"
      destroy-on-close
      :close-on-click-modal="false"
    >
      <el-form
        :model="createForm"
        label-width="120px"
        size="small"
      >
        <el-form-item
          label="出厂序列号"
          required
        >
          <el-input
            v-model="createForm.serial_no"
            placeholder="如：SN-202609-JT75-001"
          />
        </el-form-item>
        <el-form-item
          label="设备资产名称"
          required
        >
          <el-input
            v-model="createForm.asset_name"
            placeholder="如：70MPa 双柱塞柴油机撬装试压台"
          />
        </el-form-item>
        <el-form-item
          label="对应整机物料"
          required
        >
          <el-select
            v-model="createForm.material_id"
            placeholder="请选择已建账的整机物料"
            filterable
            style="width: 100%;"
            @change="handleMaterialSelect"
          >
            <el-option
              v-for="m in materials"
              :key="m.id"
              :label="`[${m.code}] ${m.name}`"
              :value="m.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="出厂实物MBOM"
          required
        >
          <el-select
            v-model="createForm.bom_id"
            placeholder="请选择该机台绑定的实物生产制造BOM"
            style="width: 100%;"
          >
            <el-option
              v-for="b in boms"
              :key="b.id"
              :label="`[${b.bom_type}] ${b.bom_code} (${b.version})`"
              :value="b.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="交付客户单位">
          <el-input
            v-model="createForm.customer_name"
            placeholder="如：中海油天津分公司 / 中石化胜利油田"
          />
        </el-form-item>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="出厂制造日期">
              <el-date-picker
                v-model="createForm.manufacture_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="现场投运日期">
              <el-date-picker
                v-model="createForm.commissioning_date"
                type="date"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item label="初始运行工时">
              <el-input-number
                v-model="createForm.running_hours"
                :min="0"
                :step="10"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="现场对接人">
              <el-input
                v-model="createForm.contact_person"
                placeholder="主管工程师姓名"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="createVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="handleCreateAsset"
        >
          立即登记并生码
        </el-button>
      </template>
    </el-dialog>

    <!-- 4. 金属工业风出厂铭牌与二维码弹窗 -->
    <el-dialog
      v-model="nameplateVisible"
      title="🏷️ 出厂设备参数工业铭牌与防伪数字二维码"
      width="680px"
      destroy-on-close
    >
      <div
        v-if="selectedAsset"
        class="nameplate-wrapper"
      >
        <div
          id="printNameplateArea"
          class="metal-nameplate"
        >
          <div class="nameplate-header">
            <div class="company-logo">
              JTJQ MACHINERY
            </div>
            <div class="nameplate-title">
              超 高 压 试 验 设 备 产 品 铭 牌
            </div>
            <div class="company-sub">
              MADE IN CHINA · 制造管理系统数字化凭据
            </div>
          </div>

          <div class="nameplate-body">
            <div class="param-grid">
              <div class="param-row">
                <span class="lbl">产品型号：</span>
                <span class="val">{{ selectedAsset.material?.code }}</span>
              </div>
              <div class="param-row">
                <span class="lbl">设备名称：</span>
                <span class="val">{{ selectedAsset.asset_name }}</span>
              </div>
              <div class="param-row">
                <span class="lbl">出厂编号：</span>
                <span class="val highlight">{{ selectedAsset.serial_no }}</span>
              </div>
              <div class="param-row">
                <span class="lbl">制造日期：</span>
                <span class="val">{{ selectedAsset.manufacture_date || '2026-09' }}</span>
              </div>
              <div class="param-row">
                <span class="lbl">出厂MBOM：</span>
                <span class="val">{{ selectedAsset.bom_code }}</span>
              </div>
              <div class="param-row">
                <span class="lbl">交付客户：</span>
                <span class="val">{{ selectedAsset.customer_name || '特种定制客户' }}</span>
              </div>
            </div>

            <!-- 右侧二维码与防伪标识 -->
            <div class="qr-box">
              <div class="qr-canvas-mount">
                <img
                  :src="qrCodeUrl"
                  alt="设备一机一码"
                  class="qr-img"
                >
              </div>
              <span class="qr-tip">微信 / 钉钉 扫码直达备件视界</span>
              <span class="qr-token-label">TOKEN: {{ selectedAsset.qr_token?.substring(0, 12) }}...</span>
            </div>
          </div>

          <div class="nameplate-footer">
            <span>严禁在超压及密封严重磨损状态下开机运行 · 售后维保请扫描右侧官方备件二维码</span>
          </div>
        </div>

        <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 16px;">
          <el-input
            :model-value="getPublicUrl(selectedAsset.qr_token)"
            readonly
            size="small"
            style="width: 440px;"
          >
            <template #prepend>
              扫码外链
            </template>
          </el-input>
          <el-button
            type="primary"
            size="small"
            @click="handlePrintNameplate"
          >
            🖨️ 打印出厂铭牌
          </el-button>
        </div>
      </div>
    </el-dialog>

    <!-- 5. 易损件寿命预警与维保雷达弹窗 -->
    <el-dialog
      v-model="healthVisible"
      title="🩺 易损件寿命定额预警与维保配件雷达"
      width="960px"
      destroy-on-close
    >
      <div
        v-if="healthData"
        class="health-analysis-container"
      >
        <!-- 顶部健康状态看板 -->
        <div
          class="health-header-card"
          :class="healthData.overall_status.toLowerCase()"
        >
          <div class="score-circle">
            <span class="num">{{ healthData.health_score }}</span>
            <span class="txt">健康指数</span>
          </div>
          <div class="health-meta">
            <div class="title-line">
              <span class="name">{{ healthData.asset_name }}</span>
              <el-tag
                :type="healthData.overall_status === 'HEALTHY' ? 'success' : (healthData.overall_status === 'WARNING' ? 'warning' : 'danger')"
                size="large"
                effect="dark"
              >
                {{ healthData.overall_status === 'HEALTHY' ? '状态健康 · 正常在运' : (healthData.overall_status === 'WARNING' ? '临近维保 · 提前备料' : '超期服役 · 必须更换') }}
              </el-tag>
            </div>
            <div class="sub-line">
              <span>出厂编号：<b>{{ healthData.serial_no }}</b></span>
              <span>累计运行工时：<b style="color: #409eff;">{{ healthData.running_hours }} 小时</b></span>
              <span>受监测易损耗材：<b>{{ healthData.total_wear_parts }} 项</b></span>
            </div>
          </div>
        </div>

        <!-- 易损耗材磨损寿命清单 -->
        <el-card
          shadow="never"
          class="parts-card"
          style="margin-top: 14px;"
        >
          <template #header>
            <div class="card-title">
              <span>📋 全机易损耗材磨损进度与寿命剩余明细</span>
              <div>
                <span class="legend healthy">● 正常在役 ({{ healthData.healthy_count }})</span>
                <span class="legend warning">● 临界预警 ({{ healthData.warning_count }})</span>
                <span class="legend expired">● 超期服役 ({{ healthData.expired_count }})</span>
              </div>
            </div>
          </template>

          <el-table
            :data="healthData.wear_parts"
            border
            size="small"
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="#"
              width="45"
              align="center"
            />
            <el-table-column
              prop="code"
              label="零件编码"
              width="140"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <b>{{ row.code }}</b>
              </template>
            </el-table-column>
            <el-table-column
              prop="name"
              label="零件名称"
              min-width="150"
              show-overflow-tooltip
            />
            <el-table-column
              prop="assembly_qty"
              label="整机装配数"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                {{ row.assembly_qty }} {{ row.unit }}
              </template>
            </el-table-column>
            <el-table-column
              prop="rated_lifespan_hours"
              label="额定寿命"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                {{ row.rated_lifespan_hours }}h
              </template>
            </el-table-column>
            <el-table-column
              label="磨损进度与剩余"
              min-width="180"
            >
              <template #default="{ row }">
                <el-progress
                  :percentage="Math.min(100, row.wear_ratio)"
                  :status="row.health_status === 'HEALTHY' ? 'success' : (row.health_status === 'WARNING' ? 'warning' : 'exception')"
                  :stroke-width="10"
                />
                <div style="display: flex; justify-content: space-between; font-size: 11px; color: #909399; margin-top: 3px;">
                  <span>磨损率: {{ row.wear_ratio }}%</span>
                  <span :style="{ color: row.remaining_hours <= 0 ? '#f56c6c' : '#67c23a', fontWeight: 600 }">
                    {{ row.remaining_hours > 0 ? `剩余 ${row.remaining_hours}h` : '已超期服役' }}
                  </span>
                </div>
              </template>
            </el-table-column>
            <el-table-column
              prop="failure_mode"
              label="典型失效模式"
              min-width="130"
              show-overflow-tooltip
            />
            <el-table-column
              label="维保更换指引"
              min-width="180"
              show-overflow-tooltip
            >
              <template #default="{ row }">
                <span style="font-size: 11px; color: #606266;">{{ row.maintenance_guide }}</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 智能推荐维保包 -->
        <el-card
          shadow="never"
          class="kits-card"
          style="margin-top: 14px;"
        >
          <template #header>
            <div class="card-title">
              <span>💡 针对当前机台工况的智能推荐维保套餐包 (Service Kits)</span>
            </div>
          </template>

          <el-row :gutter="12">
            <el-col
              v-for="k in healthData.recommended_kits"
              :key="k.kit_id"
              :span="12"
            >
              <div class="recommend-kit-item">
                <div class="kit-top">
                  <span class="kname">📦 {{ k.kit_name }}</span>
                  <span class="kprice">¥ {{ k.suggested_price.toFixed(2) }}</span>
                </div>
                <div class="kdesc">
                  <b>推荐原因：</b>{{ k.match_reason }}
                </div>
                <div class="kparts">
                  <b>包含关键备件：</b>
                  <el-tag
                    v-for="(pname, pidx) in k.included_parts"
                    :key="pidx"
                    size="small"
                    type="info"
                    style="margin-right: 4px; margin-bottom: 4px;"
                  >
                    {{ pname }}
                  </el-tag>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </div>
    </el-dialog>

    <!-- 6. 工时更新对话框 -->
    <el-dialog
      v-model="hoursVisible"
      title="⏱️ 现场累计运行工时更新填报"
      width="450px"
      destroy-on-close
    >
      <el-form
        label-width="110px"
        size="small"
      >
        <el-form-item label="出厂编号">
          <b>{{ selectedAsset?.serial_no }}</b>
        </el-form-item>
        <el-form-item label="最新运行工时(h)">
          <el-input-number
            v-model="updateHoursVal"
            :min="0"
            :step="10"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="巡检维保说明">
          <el-input
            v-model="updateHoursNotes"
            type="textarea"
            :rows="3"
            placeholder="填写本次例行点检、试验工况或更换配件说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="hoursVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingHours"
          @click="handleSaveHours"
        >
          保存工时
        </el-button>
      </template>
    </el-dialog>

    <!-- 维保包管理弹窗 -->
    <ServiceKitDialog ref="serviceKitDialogRef" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Platform,
  CircleCheck,
  Warning,
  Bell,
  Search,
  Refresh,
  Plus,
  Collection
} from '@element-plus/icons-vue'
import api from '@/api'
import ServiceKitDialog from '@/components/ServiceKitDialog.vue'

const assets = ref<any[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const statusFilter = ref('')

const materials = ref<any[]>([])
const boms = ref<any[]>([])

const healthyCount = ref(0)
const warningCount = ref(0)
const criticalCount = ref(0)

const createVisible = ref(false)
const saving = ref(false)
const createForm = ref({
  serial_no: '',
  asset_name: '',
  material_id: null as number | null,
  bom_id: null as number | null,
  customer_name: '',
  manufacture_date: new Date().toISOString().substring(0, 10),
  commissioning_date: '',
  running_hours: 0,
  contact_person: '',
  contact_phone: ''
})

const nameplateVisible = ref(false)
const selectedAsset = ref<any>(null)
const qrCodeUrl = ref('')

const healthVisible = ref(false)
const healthData = ref<any>(null)

const hoursVisible = ref(false)
const updateHoursVal = ref(0)
const updateHoursNotes = ref('')
const savingHours = ref(false)

const serviceKitDialogRef = ref<InstanceType<typeof ServiceKitDialog> | null>(null)

const route = useRoute()

onMounted(async () => {
  await loadAssets()
  await loadMaterialsAndBoms()
  if (route.query.material_id) {
    const mid = Number(route.query.material_id)
    const bid = route.query.bom_id ? Number(route.query.bom_id) : null
    openCreateDialog(mid, bid)
  }
})

const loadAssets = async () => {
  loading.value = true
  try {
    const params: any = {}
    if (searchKeyword.value.trim()) params.keyword = searchKeyword.value.trim()
    if (statusFilter.value) params.status = statusFilter.value
    const res = await api.get('/equipments', { params })
    assets.value = res || []

    // 统计预警
    let h = 0
    let w = 0
    let c = 0
    assets.value.forEach((a: any) => {
      if (a.running_hours >= 300) c++
      else if (a.running_hours >= 200) w++
      else h++
    })
    healthyCount.value = h
    warningCount.value = w
    criticalCount.value = c
  } catch (err: any) {
    ElMessage.error(err.message || '加载出厂机台列表失败')
  } finally {
    loading.value = false
  }
}

const loadMaterialsAndBoms = async () => {
  try {
    const resMat = await api.get('/materials', { params: { size: 500 } })
    materials.value = (resMat?.items || []).filter((m: any) => m.category === 'CP' || m.category === 'BJ')
  } catch {}
}

const handleMaterialSelect = async (mid: number) => {
  createForm.value.bom_id = null
  try {
    const resBoms = await api.get('/boms', { params: { material_id: mid } })
    boms.value = resBoms?.items || []
    if (boms.value.length > 0) {
      createForm.value.bom_id = boms.value[0].id
    }
  } catch {}
}

const openCreateDialog = async (prefillMid?: number, prefillBid?: number | null) => {
  const rnd = Math.floor(Math.random() * 900 + 100)
  const targetMid = prefillMid || materials.value[0]?.id || null
  createForm.value = {
    serial_no: `SN-2026-JT75-${rnd}`,
    asset_name: '70MPa 双柱塞高压试压机组',
    material_id: targetMid,
    bom_id: prefillBid || null,
    customer_name: '中海油天津分公司',
    manufacture_date: new Date().toISOString().substring(0, 10),
    commissioning_date: new Date().toISOString().substring(0, 10),
    running_hours: 0,
    contact_person: '王工',
    contact_phone: '13800000000'
  }
  if (targetMid) {
    await handleMaterialSelect(targetMid)
    if (prefillBid) {
      createForm.value.bom_id = prefillBid
    }
  }
  createVisible.value = true
}

const handleCreateAsset = async () => {
  if (!createForm.value.serial_no.trim() || !createForm.value.material_id || !createForm.value.bom_id) {
    ElMessage.warning('请补全序列号、物料与绑定的实物生产 BOM')
    return
  }
  saving.value = true
  try {
    await api.post('/equipments', createForm.value)
    ElMessage.success('成功登记出厂机台！')
    createVisible.value = false
    loadAssets()
  } catch (err: any) {
    ElMessage.error(err.message || '登记失败')
  } finally {
    saving.value = false
  }
}

const getPublicUrl = (token: string) => {
  if (!token) return ''
  const origin = window.location.origin
  return `${origin}/public/qr/${token}`
}

const openNameplate = (row: any) => {
  selectedAsset.value = row
  // 使用纯前端 SVG 二维码生成 API 或免费通用 API 生成二维码
  const targetUrl = encodeURIComponent(getPublicUrl(row.qr_token))
  qrCodeUrl.value = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${targetUrl}`
  nameplateVisible.value = true
}

const handlePrintNameplate = () => {
  window.print()
}

const openHealthRadar = async (row: any) => {
  try {
    const res = await api.get(`/equipments/${row.id}/health-analysis`)
    healthData.value = res
    healthVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '加载健康度雷达失败')
  }
}

const openHoursUpdate = (row: any) => {
  selectedAsset.value = row
  updateHoursVal.value = row.running_hours || 0
  updateHoursNotes.value = ''
  hoursVisible.value = true
}

const handleSaveHours = async () => {
  if (!selectedAsset.value) return
  savingHours.value = true
  try {
    await api.post(`/equipments/${selectedAsset.value.id}/running-hours`, {
      running_hours: updateHoursVal.value,
      notes: updateHoursNotes.value
    })
    ElMessage.success('运行工时已更新')
    hoursVisible.value = false
    loadAssets()
  } catch (err: any) {
    ElMessage.error(err.message || '更新工时失败')
  } finally {
    savingHours.value = false
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定归档出厂机台 [${row.serial_no}] 吗？`, '提示', { type: 'warning' })
    await api.delete(`/equipments/${row.id}`)
    ElMessage.success('已归档')
    loadAssets()
  } catch {}
}

const openServiceKitsDialog = () => {
  serviceKitDialogRef.value?.open()
}
</script>

<style scoped>
.equipment-page {
  padding: 16px;
}
.stat-card {
  border-radius: 8px;
}
.stat-inner {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.stat-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.stat-label {
  font-size: 13px;
  color: #909399;
}
.stat-value {
  font-size: 26px;
  font-weight: 700;
  color: #303133;
}
.stat-value.green { color: #67c23a; }
.stat-value.warning { color: #e6a23c; }
.stat-value.danger { color: #f56c6c; }
.stat-icon {
  font-size: 38px;
  padding: 8px;
  border-radius: 8px;
}
.stat-icon.blue { color: #409eff; background: #ecf5ff; }
.stat-icon.green { color: #67c23a; background: #f0f9eb; }
.stat-icon.warning { color: #e6a23c; background: #fdf6ec; }
.stat-icon.danger { color: #f56c6c; background: #fef0f0; }

.toolbar-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.left-filters {
  display: flex;
  gap: 12px;
}
.right-actions {
  display: flex;
  gap: 12px;
}

/* 金属工业拉丝铭牌样式 */
.nameplate-wrapper {
  padding: 10px;
}
.metal-nameplate {
  background: linear-gradient(135deg, #d3d7dc 0%, #edf0f3 50%, #b8bec5 100%);
  border: 3px solid #6c757d;
  border-radius: 6px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.15), inset 0 0 8px rgba(255,255,255,0.8);
  padding: 24px;
  color: #1a202c;
  font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
  position: relative;
}
.nameplate-header {
  border-bottom: 2px solid #2d3748;
  padding-bottom: 12px;
  margin-bottom: 16px;
  text-align: center;
}
.company-logo {
  font-size: 14px;
  letter-spacing: 4px;
  font-weight: 800;
  color: #4a5568;
}
.nameplate-title {
  font-size: 20px;
  font-weight: 900;
  letter-spacing: 3px;
  color: #1a202c;
  margin: 6px 0 2px;
}
.company-sub {
  font-size: 10px;
  letter-spacing: 1px;
  color: #718096;
}
.nameplate-body {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.param-grid {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.param-row {
  display: flex;
  font-size: 13px;
}
.param-row .lbl {
  width: 90px;
  font-weight: 700;
  color: #4a5568;
}
.param-row .val {
  flex: 1;
  font-weight: 600;
  color: #1a202c;
}
.param-row .val.highlight {
  font-size: 15px;
  font-weight: 900;
  color: #c53030;
}
.qr-box {
  width: 170px;
  display: flex;
  flex-direction: column;
  align-items: center;
  border-left: 1px dashed #718096;
  padding-left: 18px;
}
.qr-img {
  width: 120px;
  height: 120px;
  background: #fff;
  padding: 4px;
  border: 1px solid #cbd5e0;
  border-radius: 4px;
}
.qr-tip {
  font-size: 10px;
  color: #4a5568;
  margin-top: 6px;
  text-align: center;
}
.qr-token-label {
  font-size: 9px;
  color: #a0aec0;
  margin-top: 2px;
}
.nameplate-footer {
  border-top: 1px solid #a0aec0;
  margin-top: 18px;
  padding-top: 8px;
  font-size: 10px;
  color: #718096;
  text-align: center;
}

/* 维保雷达样式 */
.health-header-card {
  display: flex;
  align-items: center;
  gap: 20px;
  padding: 16px 20px;
  border-radius: 8px;
  background: #f8f9fa;
  border: 1px solid #e9ecef;
}
.health-header-card.healthy { border-left: 6px solid #67c23a; }
.health-header-card.warning { border-left: 6px solid #e6a23c; }
.health-header-card.critical { border-left: 6px solid #f56c6c; }
.score-circle {
  width: 76px;
  height: 76px;
  border-radius: 50%;
  background: #fff;
  border: 3px solid #409eff;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  box-shadow: 0 2px 8px rgba(0,0,0,0.08);
}
.score-circle .num { font-size: 24px; font-weight: 800; color: #409eff; }
.score-circle .txt { font-size: 10px; color: #909399; }
.health-meta { flex: 1; display: flex; flex-direction: column; gap: 8px; }
.title-line { display: flex; align-items: center; gap: 12px; }
.title-line .name { font-size: 17px; font-weight: 700; color: #303133; }
.sub-line { display: flex; gap: 20px; font-size: 13px; color: #606266; }
.card-title { display: flex; justify-content: space-between; align-items: center; font-weight: 600; }
.legend { font-size: 12px; margin-left: 12px; }
.legend.healthy { color: #67c23a; }
.legend.warning { color: #e6a23c; }
.legend.expired { color: #f56c6c; }

.recommend-kit-item {
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px;
  background: #fafbfc;
  margin-bottom: 10px;
}
.kit-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.kit-top .kname { font-weight: 700; font-size: 14px; color: #303133; }
.kit-top .kprice { font-weight: 800; color: #f56c6c; font-size: 15px; }
.kdesc { font-size: 12px; color: #606266; margin-bottom: 6px; }
.kparts { font-size: 12px; color: #909399; }
</style>
