<template>
  <div>
    <!-- 阶段 2.3: 图样多版本并排比对视窗 (Drawing Version Diff Viewer) -->
    <el-dialog
      v-model="compareDialogVisible"
      :title="`图样多版本工程比对 (Drawing Version Comparison) — [${compareDoc?.doc_code}] ${compareDoc?.doc_name}`"
      width="92%"
      top="4vh"
      destroy-on-close
    >
      <div class="compare-header-bar">
        <div class="compare-selects">
          <span class="compare-label">基准旧版:</span>
          <el-select
            v-model="selectedBaseRevId"
            style="width: 160px;"
            size="small"
            @change="fetchCompareData"
          >
            <el-option
              v-for="r in docRevisionsList"
              :key="r.id"
              :label="`Rev ${r.revision} (${r.lifecycle_state})`"
              :value="r.id"
            />
          </el-select>
          <span style="margin: 0 10px; color: #909399;">VS</span>
          <span class="compare-label">对比新版:</span>
          <el-select
            v-model="selectedCompareRevId"
            style="width: 160px;"
            size="small"
            @change="fetchCompareData"
          >
            <el-option
              v-for="r in docRevisionsList"
              :key="r.id"
              :label="`Rev ${r.revision} (${r.lifecycle_state})`"
              :value="r.id"
            />
          </el-select>
        </div>

        <!-- 模式切换 -->
        <div class="compare-mode-switch">
          <el-radio-group
            v-model="compareMode"
            size="small"
          >
            <el-radio-button label="SIDE">
              双屏并排联动比对 (Side-by-Side)
            </el-radio-button>
            <el-radio-button label="OVERLAY">
              差异叠图滑块透视 (Overlay)
            </el-radio-button>
          </el-radio-group>
        </div>

        <div
          v-if="compareMode === 'OVERLAY'"
          class="overlay-slider-box"
        >
          <span class="slider-label">新旧叠图透明度:</span>
          <el-slider
            v-model="overlayOpacity"
            :min="0"
            :max="100"
            style="width: 160px;"
          />
          <span class="opacity-val">{{ overlayOpacity }}%</span>
        </div>
      </div>

      <!-- 比对内容区 -->
      <div
        v-if="compareData"
        class="compare-viewer-container"
      >
        <!-- 模式 A: 双屏并排联动 -->
        <div
          v-if="compareMode === 'SIDE'"
          class="dual-screen-grid"
        >
          <div class="screen-panel">
            <div class="screen-title">
              基准版本: Rev {{ compareData.base_version.revision }}
              <el-tag
                size="small"
                type="info"
                style="margin-left:6px;"
              >
                {{ compareData.base_version.lifecycle_state }}
              </el-tag>
              <span
                v-if="compareData.base_version.change_order_no"
                style="font-size:12px; color:#e6a23c; margin-left:8px;"
              >
                变更单: {{ compareData.base_version.change_order_no }}
              </span>
            </div>
            <div class="screen-body">
              <iframe
                v-if="compareData.base_version.preview_url"
                :src="getSecureFileUrl(compareData.base_version.preview_url)"
                class="compare-frame"
                frameborder="0"
              />
              <el-image
                v-else-if="isImageFile(compareData.base_version.file_ext)"
                :src="getSecureFileUrl(compareData.base_version.file_path)"
                fit="contain"
                class="compare-img"
              />
              <div
                v-else
                class="no-preview-text"
              >
                暂无轻量预览件
              </div>
            </div>
          </div>

          <div class="screen-panel">
            <div class="screen-title">
              对比版本: Rev {{ compareData.compare_version.revision }}
              <el-tag
                size="small"
                type="success"
                style="margin-left:6px;"
              >
                {{ compareData.compare_version.lifecycle_state }}
              </el-tag>
              <span
                v-if="compareData.compare_version.change_order_no"
                style="font-size:12px; color:#e6a23c; margin-left:8px;"
              >
                变更单: {{ compareData.compare_version.change_order_no }}
              </span>
            </div>
            <div class="screen-body">
              <iframe
                v-if="compareData.compare_version.preview_url"
                :src="getSecureFileUrl(compareData.compare_version.preview_url)"
                class="compare-frame"
                frameborder="0"
              />
              <el-image
                v-else-if="isImageFile(compareData.compare_version.file_ext)"
                :src="getSecureFileUrl(compareData.compare_version.file_path)"
                fit="contain"
                class="compare-img"
              />
              <div
                v-else
                class="no-preview-text"
              >
                暂无轻量预览件
              </div>
            </div>
          </div>
        </div>

        <!-- 模式 B: 差异叠图滑块透视 -->
        <div
          v-else
          class="overlay-screen-box"
        >
          <div class="overlay-stage">
            <iframe
              v-if="compareData.base_version.preview_url"
              :src="getSecureFileUrl(compareData.base_version.preview_url)"
              class="overlay-base-frame"
              frameborder="0"
            />
            <iframe
              v-if="compareData.compare_version.preview_url"
              :src="getSecureFileUrl(compareData.compare_version.preview_url)"
              class="overlay-top-frame"
              :style="{ opacity: overlayOpacity / 100 }"
              frameborder="0"
            />
          </div>
        </div>
      </div>
    </el-dialog>

    <!-- 阶段 2.3: 装配爆炸图透视与 BOM 树联动抽屉 (Assembly Perspective) -->
    <el-drawer
      v-model="assemblyDrawerVisible"
      :title="`装配爆炸图透视与 BOM 树联动看板 — [${activeAssemblyDoc?.doc_code}]`"
      size="880px"
      destroy-on-close
    >
      <div class="assembly-layout">
        <div class="assembly-bom-tree">
          <div class="tree-header">
            <el-icon><Connection /></el-icon> 装配零件位号与结构树 (BOM Structure)
          </div>
          <el-table
            :data="assemblyBOMItems"
            border
            size="small"
            highlight-current-row
            @current-change="onSelectBOMItem"
          >
            <el-table-column
              prop="position_no"
              label="位号 (Balloon)"
              width="110"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  type="danger"
                  effect="plain"
                >
                  {{ row.position_no || 'POS-00' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="code"
              label="零件编码"
              width="130"
              show-overflow-tooltip
            />
            <el-table-column
              prop="name"
              label="零件名称"
              min-width="120"
              show-overflow-tooltip
            />
            <el-table-column
              prop="qty"
              label="装配用量"
              width="80"
              align="right"
            />
            <el-table-column
              prop="stock"
              label="在库库存"
              width="80"
              align="right"
            />
          </el-table>
        </div>

        <div class="assembly-preview-pane">
          <div class="pane-header">
            装配工程图透视视口
          </div>
          <iframe
            v-if="activeAssemblyDoc?.preview_url"
            :src="getSecureFileUrl(activeAssemblyDoc.preview_url)"
            class="assembly-frame"
            frameborder="0"
          />
          <el-image
            v-else-if="isImageFile(activeAssemblyDoc?.file_ext)"
            :src="getSecureFileUrl(activeAssemblyDoc?.file_path)"
            fit="contain"
            class="assembly-img"
          />
          <div
            v-else
            class="no-preview-text"
          >
            CAD 装配图需补传伴生 PDF 方可高精度透视查看
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Connection } from '@element-plus/icons-vue'
import api from '@/api'

const compareDialogVisible = ref(false)
const compareDoc = ref<any>(null)
const docRevisionsList = ref<any[]>([])
const selectedBaseRevId = ref<number | null>(null)
const selectedCompareRevId = ref<number | null>(null)
const compareMode = ref('SIDE')
const overlayOpacity = ref(50)
const compareData = ref<any>(null)

const assemblyDrawerVisible = ref(false)
const activeAssemblyDoc = ref<any>(null)
const assemblyBOMItems = ref<any[]>([])

const isImageFile = (ext?: string) => {
  if (!ext) return false
  return ['.png', '.jpg', '.jpeg', '.svg', '.gif'].includes(ext.toLowerCase())
}

const getSecureFileUrl = (urlOrPath?: string, isDownload = false) => {
  if (!urlOrPath) return ''
  const filename = urlOrPath.split('/').pop()?.split('?')[0]
  if (!filename) return ''
  const token = localStorage.getItem('token') || ''
  const disposition = isDownload ? 'attachment' : 'inline'
  return `/api/v1/documents/file/${filename}?token=${token}&disposition=${disposition}`
}

const openCompareDialog = async (doc: any) => {
  compareDoc.value = doc
  compareDialogVisible.value = true
  compareData.value = null

  try {
    const docId = doc.document_id || doc.id
    const res: any = await api.get(`/documents/${docId}`)
    docRevisionsList.value = res?.revisions || []
    if (docRevisionsList.value.length >= 2) {
      selectedCompareRevId.value = docRevisionsList.value[0].id
      selectedBaseRevId.value = docRevisionsList.value[1].id
      await fetchCompareData()
    } else if (docRevisionsList.value.length === 1) {
      selectedCompareRevId.value = docRevisionsList.value[0].id
      selectedBaseRevId.value = docRevisionsList.value[0].id
      await fetchCompareData()
    }
  } catch {
    ElMessage.error('加载图纸版本链失败')
  }
}

const fetchCompareData = async () => {
  if (!compareDoc.value || !selectedBaseRevId.value || !selectedCompareRevId.value) return
  try {
    const docId = compareDoc.value.document_id || compareDoc.value.id
    const res: any = await api.get(`/documents/${docId}/compare`, {
      params: {
        base_rev_id: selectedBaseRevId.value,
        compare_rev_id: selectedCompareRevId.value
      }
    })
    compareData.value = res
  } catch (e: any) {
    ElMessage.warning(e.response?.data?.msg || '比对数据获取失败')
  }
}

const openAssemblyDrawer = async (doc: any) => {
  activeAssemblyDoc.value = doc
  assemblyDrawerVisible.value = true
  assemblyBOMItems.value = []
  try {
    const matRes: any = await api.get('/materials', {
      params: { keyword: doc.doc_code, page: 1, size: 10 }
    })
    const matList = matRes?.items || []
    const matchedMat = matList.find((m: any) => m.code === doc.doc_code || m.code?.endsWith(`-${doc.doc_code}`)) || matList[0]
    if (matchedMat?.id) {
      const bomRes: any = await api.get('/boms', {
        params: { material_id: matchedMat.id, page: 1, size: 5 }
      })
      const bomList = bomRes?.items || []
      const targetBom = bomList.find((b: any) => b.is_current_effective) || bomList[0]
      if (targetBom?.items?.length) {
        assemblyBOMItems.value = targetBom.items.map((it: any, idx: number) => ({
          position_no: it.position_no || `POS-${String(idx + 1).padStart(2, '0')}`,
          code: it.child_material?.code || `ITEM-${it.child_material_id}`,
          name: it.child_material?.name || '关联子件',
          qty: it.quantity ?? 1.0,
          stock: it.child_material?.current_stock ?? 0
        }))
        return
      }
    }
  } catch {
    // 降级展示预设示意结构
  }
  assemblyBOMItems.value = [
    { position_no: 'POS-01', code: 'JT-VALVE-BODY', name: '高压阀体母体 (示意)', qty: 1.0, stock: 12 },
    { position_no: 'POS-02', code: 'JT-SEAL-O-RING', name: '全氟醚高压密封圈 (示意)', qty: 4.0, stock: 45 },
    { position_no: 'POS-03', code: 'JT-PLUNGER-70M', name: '陶瓷高压柱塞芯 (示意)', qty: 3.0, stock: 8 },
    { position_no: 'POS-04', code: 'JT-BOLT-M16', name: '12.9级高强紧固螺栓 (示意)', qty: 12.0, stock: 150 }
  ]
}

const onSelectBOMItem = (row: any) => {
  if (row) {
    ElMessage.info(`选中装配位号 [${row.position_no}] 零件: ${row.name} (在库结存 ${row.stock} 件)`)
  }
}

defineExpose({
  openCompareDialog,
  openAssemblyDrawer
})
</script>

<style scoped>
.compare-header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background-color: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 12px;
}

.compare-label {
  font-size: 13px;
  font-weight: 600;
  color: #475569;
  margin-right: 6px;
}

.overlay-slider-box {
  display: flex;
  align-items: center;
  gap: 8px;
}

.slider-label {
  font-size: 12px;
  color: #64748b;
}

.opacity-val {
  font-size: 12px;
  font-weight: 700;
  color: #2563eb;
  width: 35px;
}

.compare-viewer-container {
  height: 72vh;
}

.dual-screen-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  height: 100%;
}

.screen-panel {
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.screen-title {
  padding: 6px 12px;
  background-color: #f1f5f9;
  font-weight: 600;
  font-size: 13px;
  border-bottom: 1px solid #cbd5e1;
}

.screen-body {
  flex: 1;
  position: relative;
  background-color: #334155;
}

.compare-frame,
.compare-img {
  width: 100%;
  height: 100%;
  border: none;
}

.overlay-screen-box {
  height: 100%;
  position: relative;
  border: 1px solid #cbd5e1;
}

.overlay-stage {
  width: 100%;
  height: 100%;
  position: relative;
}

.overlay-base-frame {
  width: 100%;
  height: 100%;
  position: absolute;
  top: 0;
  left: 0;
  border: none;
}

.overlay-top-frame {
  width: 100%;
  height: 100%;
  position: absolute;
  top: 0;
  left: 0;
  border: none;
  pointer-events: none;
}

.assembly-layout {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 14px;
  height: 80vh;
}

.assembly-bom-tree {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px;
  overflow-y: auto;
}

.tree-header {
  font-size: 13px;
  font-weight: 700;
  margin-bottom: 10px;
  color: #1e293b;
  display: flex;
  align-items: center;
  gap: 6px;
}

.assembly-preview-pane {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.pane-header {
  padding: 8px 12px;
  background-color: #f8fafc;
  font-weight: 600;
  font-size: 13px;
  border-bottom: 1px solid #e2e8f0;
}

.assembly-frame,
.assembly-img {
  flex: 1;
  width: 100%;
  border: none;
}
</style>
