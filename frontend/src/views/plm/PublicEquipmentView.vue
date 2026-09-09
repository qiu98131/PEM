<template>
  <div class="public-equipment-page">
    <!-- 顶部状态栏 -->
    <header class="public-header">
      <div class="header-inner">
        <div class="brand">
          <span class="brand-badge">PLM 数字化孪生追溯</span>
          <h1 class="brand-title">
            试压装备一机一码健康档案
          </h1>
        </div>
        <div class="header-time">
          <el-tag
            size="small"
            effect="dark"
            type="info"
          >
            防伪工业铭牌凭证
          </el-tag>
        </div>
      </div>
    </header>

    <!-- 主体容器 -->
    <main class="public-container">
      <!-- 骨架加载中 -->
      <div
        v-if="loading"
        class="loading-state"
      >
        <el-skeleton
          :rows="10"
          animated
        />
      </div>

      <!-- 错误 / 无效凭证提示 -->
      <div
        v-else-if="errorMessage"
        class="error-state"
      >
        <el-result
          icon="error"
          title="机台档案未找到或凭据失效"
          :sub-title="errorMessage"
        >
          <template #extra>
            <el-button
              type="primary"
              @click="fetchData"
            >
              重新尝试
            </el-button>
          </template>
        </el-result>
      </div>

      <!-- 机台主卡片 -->
      <div
        v-else
        class="content-wrapper"
      >
        <!-- 1. 顶部机台铭牌与概览 -->
        <div class="equipment-hero-card">
          <div class="hero-top">
            <div class="sn-badge-group">
              <span class="sn-label">设备出厂编号 (SN)</span>
              <span class="sn-value">🏷️ {{ assetData?.serial_no }}</span>
            </div>
            <div
              class="status-pill"
              :class="assetData?.overall_status?.toLowerCase()"
            >
              <span class="dot" />
              {{ getHealthStatusText(assetData?.overall_status) }}
            </div>
          </div>

          <h2 class="hero-product-name">
            {{ assetData?.asset_name || assetData?.material_name }}
          </h2>
          <div class="hero-product-code">
            整机物料编码: {{ assetData?.material_code }}
            <span
              v-if="assetData?.spec"
              class="hero-spec"
            > | 规格: {{ assetData.spec }}</span>
          </div>

          <!-- 核心指标网格 -->
          <div class="metrics-grid">
            <div class="metric-box">
              <div class="metric-label">
                累计运行工时
              </div>
              <div class="metric-val highlight">
                {{ assetData?.running_hours?.toFixed(1) }} <span class="unit">小时</span>
              </div>
            </div>
            <div class="metric-box">
              <div class="metric-label">
                整机健康评分
              </div>
              <div
                class="metric-val"
                :class="getScoreColorClass(assetData?.health_score)"
              >
                {{ assetData?.health_score }} <span class="unit">分</span>
              </div>
            </div>
            <div class="metric-box">
              <div class="metric-label">
                交付客户单位
              </div>
              <div class="metric-val text-truncate">
                {{ assetData?.customer_name || '内部验证/标准机' }}
              </div>
            </div>
            <div class="metric-box">
              <div class="metric-label">
                制造出厂日期
              </div>
              <div class="metric-val text-truncate">
                {{ assetData?.manufacture_date || '-' }}
              </div>
            </div>
          </div>
        </div>

        <!-- 2. 智能维保服务配件包推荐 -->
        <div
          v-if="assetData?.available_kits && assetData?.available_kits.length > 0"
          class="section-card recommend-card"
        >
          <div class="section-title">
            <el-icon class="title-icon">
              <Suitcase />
            </el-icon>
            <span>适用标准化维保服务配件包</span>
            <el-tag
              size="small"
              type="success"
              effect="plain"
              class="recommend-tag"
            >
              原厂定额备件
            </el-tag>
          </div>
          <div class="kits-container">
            <div
              v-for="kit in assetData.available_kits"
              :key="kit.id || kit.kit_code"
              class="kit-badge-card"
            >
              <div class="kit-top">
                <div class="kit-name">
                  📦 {{ kit.kit_name }}
                </div>
                <el-tag
                  size="small"
                  type="primary"
                >
                  {{ kit.interval_hours }}h 周期更换
                </el-tag>
              </div>
              <div class="kit-code-badge">
                {{ kit.kit_code }}
              </div>
              <p class="kit-desc">
                {{ kit.description || '包含关键易损密封及核心阀体备品备件' }}
              </p>
              <div
                v-if="kit.items && kit.items.length > 0"
                class="kit-items-preview"
              >
                <div class="kit-items-title">
                  包含配件耗材清单：
                </div>
                <ul class="kit-items-list">
                  <li
                    v-for="item in kit.items"
                    :key="item.material_id || item.material_code"
                  >
                    <span class="item-name">{{ item.material?.name || item.material_name || item.material_code }}</span>
                    <span class="item-qty">x {{ item.quantity }} {{ item.unit || '件' }}</span>
                  </li>
                </ul>
              </div>
            </div>
          </div>
        </div>

        <!-- 3. 出厂 MBOM 易损件损耗健康雷达 -->
        <div class="section-card">
          <div class="section-title">
            <el-icon class="title-icon">
              <Odometer />
            </el-icon>
            <span>出厂实物 MBOM 易损件损耗雷达</span>
            <span class="item-count">共 {{ assetData?.wear_parts?.length || 0 }} 处关键寿命监测项</span>
          </div>

          <div
            v-if="!assetData?.wear_parts || assetData?.wear_parts.length === 0"
            class="empty-wear"
          >
            <el-empty
              description="该机型出厂 MBOM 未配置额定寿命耗材"
              :image-size="80"
            />
          </div>

          <div
            v-else
            class="wear-items-list"
          >
            <div
              v-for="item in assetData.wear_parts"
              :key="item.material_id || item.code"
              class="wear-card"
              :class="{ 'is-expired': item.health_status === 'EXPIRED', 'is-warning': item.health_status === 'WARNING' }"
            >
              <div class="wear-head">
                <div class="wear-info">
                  <span class="wear-name">{{ item.name }}</span>
                  <span class="wear-code">{{ item.code }} · 装配 {{ item.assembly_qty }} {{ item.unit || '件' }}</span>
                </div>
                <div class="wear-badge">
                  <el-tag
                    :type="item.health_status === 'EXPIRED' ? 'danger' : item.health_status === 'WARNING' ? 'warning' : 'success'"
                    size="small"
                    effect="dark"
                  >
                    {{ item.health_status === 'EXPIRED' ? '超期急需更换' : item.health_status === 'WARNING' ? '寿命临界预警' : '健康良好' }}
                  </el-tag>
                </div>
              </div>

              <!-- 磨损进度条 -->
              <div class="wear-progress-wrapper">
                <div class="progress-labels">
                  <span>磨损率: <strong>{{ item.wear_ratio }}%</strong></span>
                  <span>
                    剩余工时: 
                    <strong :class="{ 'text-danger': item.remaining_hours <= 0 }">
                      {{ item.remaining_hours > 0 ? item.remaining_hours.toFixed(1) + 'h' : '0h (已耗尽)' }}
                    </strong> 
                    / 额定: {{ item.rated_lifespan_hours }}h
                  </span>
                </div>
                <el-progress
                  :percentage="Math.min(100, Math.round(item.wear_ratio))"
                  :status="item.health_status === 'EXPIRED' ? 'exception' : item.health_status === 'WARNING' ? 'warning' : 'success'"
                  :stroke-width="10"
                  :show-text="false"
                />
              </div>

              <!-- 失效模式与更换工艺指引 -->
              <div
                v-if="item.failure_mode || item.maintenance_guide"
                class="wear-guide-box"
              >
                <div
                  v-if="item.failure_mode"
                  class="guide-row"
                >
                  <span class="guide-tag-label">⚠️ 典型失效:</span>
                  <span class="guide-tag-val">{{ item.failure_mode }}</span>
                </div>
                <div
                  v-if="item.maintenance_guide"
                  class="guide-row"
                >
                  <span class="guide-tag-label">🔧 工艺指引:</span>
                  <span class="guide-tag-val">{{ item.maintenance_guide }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 4. 底部服务与原厂技术支持 -->
        <div class="support-footer">
          <div class="support-content">
            <h3>原厂技术支持与正品维保备件</h3>
            <p>为保障超高压试压装备的额定压力精度、密封持久性与人身安全，请严格按维保规程选换原厂配件。</p>
            <div class="support-actions">
              <el-button
                type="primary"
                size="large"
                @click="handleContactService"
              >
                联系原厂售后服务 (400-800-8899)
              </el-button>
            </div>
          </div>
          <div class="copyright-notice">
            制造管理系统 (PLM+MES) · 数字化孪生一机一码全生命周期追溯平台
          </div>
        </div>
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import { ElMessage } from 'element-plus'
import { Suitcase, Odometer } from '@element-plus/icons-vue'

const route = useRoute()
const loading = ref(true)
const errorMessage = ref('')
const assetData = ref<any>(null)

const token = route.params.token as string

const fetchData = async () => {
  if (!token) {
    errorMessage.value = '未提供有效二维码追踪凭证'
    loading.value = false
    return
  }

  loading.value = true
  errorMessage.value = ''
  try {
    const res = await axios.get(`/api/v1/equipments/public/qr/${token}`)
    if (res.data && res.data.code === 0) {
      assetData.value = res.data.data
    } else {
      errorMessage.value = res.data?.msg || '获取机台出厂溯源档案失败'
    }
  } catch (err: any) {
    console.error('Fetch public QR data failed', err)
    errorMessage.value = err.response?.data?.detail || err.message || '网络通讯异常或凭据不存在'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  fetchData()
})

const getHealthStatusText = (status?: string) => {
  if (status === 'HEALTHY') return '健康良好'
  if (status === 'WARNING') return '临期预警'
  if (status === 'EXPIRED') return '超期急需维保'
  return '正常运行'
}

const getScoreColorClass = (score?: number) => {
  if (score === undefined || score === null) return ''
  if (score >= 85) return 'text-success'
  if (score >= 60) return 'text-warning'
  return 'text-danger'
}

const handleContactService = () => {
  ElMessage.success('请拨打售后热线 400-800-8899 或通过企业钉钉提交维保配件领料申请')
}
</script>

<style scoped>
.public-equipment-page {
  min-height: 100vh;
  background-color: #f1f5f9;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  color: #1e293b;
}

.public-header {
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
  color: #ffffff;
  padding: 16px 20px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.header-inner {
  max-width: 900px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.brand-badge {
  display: inline-block;
  font-size: 11px;
  letter-spacing: 1px;
  background: rgba(56, 189, 248, 0.2);
  color: #38bdf8;
  padding: 2px 8px;
  border-radius: 4px;
  margin-bottom: 4px;
  font-weight: 600;
}

.brand-title {
  font-size: 19px;
  font-weight: 700;
  margin: 0;
  letter-spacing: 0.5px;
}

.public-container {
  max-width: 900px;
  margin: 0 auto;
  padding: 16px 14px 40px;
}

.loading-state, .error-state {
  background: #ffffff;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
}

.content-wrapper {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* 机台概览大卡片 */
.equipment-hero-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
  border-left: 5px solid #2563eb;
}

.hero-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.sn-badge-group {
  display: flex;
  flex-direction: column;
}

.sn-label {
  font-size: 11px;
  color: #64748b;
  font-weight: 600;
}

.sn-value {
  font-size: 17px;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: 0.5px;
  font-family: 'Consolas', monospace;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 700;
}

.status-pill .dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

.status-pill.healthy {
  background: #ecfdf5;
  color: #059669;
}
.status-pill.healthy .dot {
  background: #10b981;
}

.status-pill.warning {
  background: #fffbeb;
  color: #d97706;
}
.status-pill.warning .dot {
  background: #f59e0b;
}

.status-pill.expired {
  background: #fef2f2;
  color: #dc2626;
}
.status-pill.expired .dot {
  background: #ef4444;
}

.hero-product-name {
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 4px 0;
}

.hero-product-code {
  font-size: 13px;
  color: #64748b;
  margin-bottom: 16px;
  font-family: 'Consolas', monospace;
}

.hero-spec {
  color: #475569;
}

.metrics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 10px;
}

.metric-box {
  background: #f8fafc;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}

.metric-label {
  font-size: 11px;
  color: #64748b;
  margin-bottom: 4px;
}

.metric-val {
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}

.metric-val.highlight {
  color: #2563eb;
  font-size: 17px;
}

.unit {
  font-size: 11px;
  font-weight: normal;
  color: #64748b;
}

.text-truncate {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.text-success { color: #10b981; }
.text-warning { color: #f59e0b; }
.text-danger { color: #ef4444; }

/* 区域通用卡片 */
.section-card {
  background: #ffffff;
  border-radius: 12px;
  padding: 18px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 14px;
  border-bottom: 1px solid #f1f5f9;
  padding-bottom: 10px;
}

.title-icon {
  color: #2563eb;
  font-size: 17px;
}

.item-count {
  font-size: 12px;
  color: #94a3b8;
  margin-left: auto;
  font-weight: normal;
}

/* 推荐维保包卡片 */
.recommend-card {
  background: linear-gradient(180deg, #f0fdf4 0%, #ffffff 50%);
  border: 1px solid #bbf7d0;
}

.recommend-tag {
  margin-left: 6px;
}

.kits-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 12px;
}

.kit-badge-card {
  background: #ffffff;
  border: 1px solid #86efac;
  border-radius: 8px;
  padding: 12px;
}

.kit-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.kit-name {
  font-weight: 700;
  color: #166534;
  font-size: 14px;
}

.kit-code-badge {
  font-size: 11px;
  color: #64748b;
  font-family: 'Consolas', monospace;
  margin-bottom: 6px;
}

.kit-desc {
  font-size: 12px;
  color: #4b5563;
  margin: 0 0 8px 0;
  line-height: 1.4;
}

.kit-items-preview {
  background: #f8fafc;
  border-radius: 6px;
  padding: 8px 10px;
}

.kit-items-title {
  font-size: 11px;
  color: #64748b;
  font-weight: 600;
  margin-bottom: 4px;
}

.kit-items-list {
  list-style: none;
  padding: 0;
  margin: 0;
  font-size: 12px;
}

.kit-items-list li {
  display: flex;
  justify-content: space-between;
  padding: 2px 0;
  color: #334155;
}

.item-qty {
  font-weight: 600;
  color: #2563eb;
}

/* 易损件损耗项 */
.wear-items-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.wear-card {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px;
  background: #ffffff;
}

.wear-card.is-warning {
  border-left: 4px solid #f59e0b;
  background: #fffdf5;
}

.wear-card.is-expired {
  border-left: 4px solid #ef4444;
  background: #fff5f5;
}

.wear-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.wear-name {
  font-weight: 700;
  font-size: 14px;
  color: #0f172a;
  display: block;
}

.wear-code {
  font-size: 11px;
  color: #64748b;
  font-family: 'Consolas', monospace;
}

.wear-progress-wrapper {
  margin-bottom: 8px;
}

.progress-labels {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #475569;
  margin-bottom: 4px;
}

.wear-guide-box {
  background: #f8fafc;
  border-radius: 6px;
  padding: 6px 8px;
  font-size: 11px;
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.guide-row {
  display: flex;
  align-items: flex-start;
  gap: 6px;
}

.guide-tag-label {
  color: #64748b;
  white-space: nowrap;
  font-weight: 600;
}

.guide-tag-val {
  color: #1e293b;
  line-height: 1.4;
}

/* 底部支持 */
.support-footer {
  margin-top: 10px;
  text-align: center;
}

.support-content {
  background: #ffffff;
  border-radius: 12px;
  padding: 20px 16px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.support-content h3 {
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 4px 0;
}

.support-content p {
  font-size: 12px;
  color: #64748b;
  margin: 0 0 14px 0;
}

.copyright-notice {
  font-size: 11px;
  color: #94a3b8;
  margin-top: 14px;
}
</style>
