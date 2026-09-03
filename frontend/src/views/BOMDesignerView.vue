<template>
  <div class="bom-page">
    <!-- 顶栏母件产品选择与全局版本状态 -->
    <el-card
      shadow="never"
      class="bom-header-card"
    >
      <div class="header-content">
        <div class="product-selector-group">
          <div class="selector-item">
            <span class="label">母件 / 产品：</span>
            <el-select
              v-model="selectedMaterialId"
              placeholder="请选择母件产品或部件"
              filterable
              clearable
              style="width: 320px;"
              @change="handleMaterialChange"
            >
              <el-option
                v-for="m in productOptions"
                :key="m.id"
                :label="`[${getCategoryName(m.category)}] ${m.code} - ${m.name}`"
                :value="m.id"
              >
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span>
                    <el-tag
                      :type="getCategoryTag(m.category)"
                      size="small"
                      style="margin-right: 6px;"
                    >
                      {{ getCategoryName(m.category) }}
                    </el-tag>
                    <b style="color: #409eff;">{{ m.code }}</b> {{ m.name }}
                  </span>
                  <el-tag
                    v-if="m.has_bom"
                    type="success"
                    size="small"
                    effect="plain"
                  >
                    已有BOM
                  </el-tag>
                </div>
              </el-option>
            </el-select>
          </div>

          <div
            v-if="bomVersions.length > 0"
            class="selector-item"
          >
            <span class="label">BOM 版本：</span>
            <el-select
              v-model="selectedBomId"
              placeholder="选择BOM版本"
              style="width: 240px;"
              @change="handleBomVersionChange"
            >
              <el-option
                v-for="b in bomVersions"
                :key="b.id"
                :label="`${b.version} (${b.status === 'RELEASED' ? (b.is_current_effective ? '已发布·当前生效' : '已发布·历史') : (b.status === 'IN_REVIEW' ? '会签中' : '草稿')})`"
                :value="b.id"
              />
            </el-select>
          </div>
        </div>

        <div class="header-actions">
          <!-- 始终常驻的【新建 BOM】按钮 -->
          <el-button
            v-permission="['plm:bom:create']"
            type="primary"
            @click="openCreateBomDialog"
          >
            <el-icon><Plus /></el-icon> 新建 BOM
          </el-button>

          <template v-if="currentBom">
            <el-tag
              :type="currentBom.status === 'RELEASED' ? (currentBom.is_current_effective ? 'success' : 'info') : (currentBom.status === 'IN_REVIEW' ? 'warning' : 'info')"
              size="large"
              effect="dark"
            >
              BOM {{ currentBom.version }} [{{ currentBom.status === 'RELEASED' ? (currentBom.is_current_effective ? '已发布 · 当前生效' : '已发布历史') : (currentBom.status === 'IN_REVIEW' ? '会签审批中 (IN_REVIEW)' : '设计草稿 (DRAFT)') }}]
            </el-tag>

            <!-- 审批进度查看 (仅在 IN_REVIEW 状态或有流程时) -->
            <el-button
              v-if="currentBom.status === 'IN_REVIEW' || currentBom.flow_instance_id"
              type="warning"
              plain
              @click="openApprovalDialog"
            >
              <el-icon><Tickets /></el-icon> 会签审批流
            </el-button>

            <!-- 送审按钮 (草稿状态) -->
            <el-button
              v-if="currentBom.status === 'DRAFT'"
              v-permission="['plm:bom:approve']"
              type="primary"
              plain
              @click="openSubmitApprovalDialog"
            >
              <el-icon><Promotion /></el-icon> 发起送审
            </el-button>

            <!-- 快捷发布 (草稿状态) -->
            <el-button
              v-if="currentBom.status === 'DRAFT'"
              v-permission="['plm:bom:approve']"
              type="success"
              @click="handleReleaseBOM"
            >
              <el-icon><CircleCheck /></el-icon> 快捷发布
            </el-button>

            <el-button
              v-permission="['plm:bom:create']"
              type="warning"
              @click="openReviseDialog"
            >
              <el-icon><DocumentCopy /></el-icon> 升版 (Revise)
            </el-button>

            <el-button
              type="info"
              @click="openDiffDialog"
            >
              <el-icon><DataAnalysis /></el-icon> 版本比对
            </el-button>

            <!-- 添加子项零部件 -->
            <el-button
              type="success"
              plain
              :disabled="currentBom.status === 'RELEASED' || currentBom.status === 'IN_REVIEW'"
              @click="openAddItemDialog"
            >
              <el-icon><Plus /></el-icon> 添加子项
            </el-button>
          </template>
        </div>
      </div>
    </el-card>

    <!-- 当没有选中 BOM 时的友好引导卡片 -->
    <el-card
      v-if="!currentBom"
      shadow="never"
      class="empty-guide-card"
    >
      <div class="empty-guide-content">
        <el-empty
          :description="selectedMaterial ? `物料 [${selectedMaterial.code}] ${selectedMaterial.name} 尚未创建 BOM 单据` : '请先在左上方选择母件产品或部件，或点击下方按钮新建 BOM'"
        >
          <template #extra>
            <div style="display: flex; gap: 14px; justify-content: center;">
              <el-button
                v-if="selectedMaterial"
                type="success"
                size="large"
                @click="createQuickBomForSelected"
              >
                <el-icon><Plus /></el-icon> 为当前物料创建初始 BOM (V1.0)
              </el-button>
              <el-button
                type="primary"
                size="large"
                @click="openCreateBomDialog"
              >
                <el-icon><DocumentAdd /></el-icon> 新建任意母件 BOM 单据
              </el-button>
            </div>
          </template>
        </el-empty>
      </div>
    </el-card>

    <!-- 主体多视图切换 Tabs (当有 BOM 时展示) -->
    <el-card
      v-else
      shadow="never"
      class="bom-body-card"
    >
      <el-tabs
        v-model="activeTab"
        type="border-card"
        @tab-change="handleTabChange"
      >
        <!-- Tab 1: 多级装配树形结构 -->
        <el-tab-pane name="tree">
          <template #label>
            <span class="tab-label">
              <el-icon><Share /></el-icon>
              <span>多级装配结构树</span>
            </span>
          </template>

          <div class="view-toolbar">
            <div class="sub-info">
              <span
                v-if="currentBom?.status === 'RELEASED'"
                style="color: #67c23a; font-weight: 500;"
              >
                🔒 已发布生效版本已物理锁定防篡改。如需调整装配结构，请点击上方【升版 (Revise)】。
              </span>
              <span
                v-else-if="currentBom?.status === 'IN_REVIEW'"
                style="color: #e6a23c; font-weight: 500;"
              >
                ⏳ 当前 BOM 正在走《PLM 工程 BOM 会签发布审批流》，结构已冻结。
              </span>
              <span
                v-else
                style="color: #409eff;"
              >
                ✏️ 当前为设计草稿版本，可点击右上角【+ 添加子项】装配零部件并设置备件定额。
              </span>
            </div>
            <div class="view-actions">
              <el-tag
                v-if="currentBom?.bom_family_id"
                size="small"
                type="primary"
                effect="plain"
              >
                家族谱系: {{ currentBom.bom_family_id }}
              </el-tag>
            </div>
          </div>

          <!-- 若树中无子项，给出快捷添加子项引导 -->
          <div
            v-if="(!bomTreeData[0]?.children || bomTreeData[0]?.children.length === 0) && currentBom?.status === 'DRAFT'"
            class="empty-tree-guide"
          >
            <el-alert
              title="当前 BOM 单据中尚未添加任何子项零部件，请点击右侧按钮开始装配："
              type="info"
              :closable="false"
              show-icon
            >
              <el-button
                type="primary"
                size="small"
                style="margin-left: 12px;"
                @click="openAddItemDialog"
              >
                <el-icon><Plus /></el-icon> 立即添加首个零部件
              </el-button>
            </el-alert>
          </div>

          <el-table
            v-loading="loading"
            :data="bomTreeData"
            row-key="key"
            border
            default-expand-all
            :tree-props="{ children: 'children', hasChildren: 'hasChildren' }"
            style="width: 100%; margin-top: 10px;"
          >
            <el-table-column
              prop="position_no"
              label="位号 / 序号"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  effect="plain"
                  type="info"
                >
                  {{ row.position_no || '-' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="code"
              label="物料编码 / 代号"
              min-width="190"
            >
              <template #default="{ row }">
                <span style="font-weight: 600; color: #409eff;">{{ row.code }}</span>
                <el-tag
                  v-if="row.is_cycle"
                  type="danger"
                  size="small"
                  effect="dark"
                  style="margin-left: 6px;"
                >
                  环路截断
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="name"
              label="零部件名称"
              min-width="180"
              show-overflow-tooltip
            />
            <el-table-column
              prop="category"
              label="物料类别"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getCategoryTag(row.category)"
                  effect="light"
                  size="small"
                >
                  {{ getCategoryName(row.category) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="revision"
              label="工程版本"
              width="85"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  effect="plain"
                  type="primary"
                >
                  Rev {{ row.revision || 'A' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="spec"
              label="规格型号"
              min-width="140"
              show-overflow-tooltip
            />

            <!-- 单机定额用量 (含主装配 + 备件) -->
            <el-table-column
              label="装配定额"
              min-width="160"
              align="center"
            >
              <template #default="{ row }">
                <div
                  v-if="row.position_no === '0'"
                  style="color: #909399;"
                >
                  顶层整机
                </div>
                <div
                  v-else
                  class="quota-cell"
                >
                  <span
                    class="quota-main"
                    title="单机装配主用数量"
                  >主: <b>{{ row.quantity }}</b></span>
                  <span
                    v-if="row.spare_qty > 0"
                    class="quota-spare"
                    title="备件定额数量"
                  > + 备: <b>{{ row.spare_qty }}</b></span>
                  <span class="quota-unit">{{ row.unit || '件' }}</span>
                </div>
              </template>
            </el-table-column>

            <!-- 图物一体化关联图纸 -->
            <el-table-column
              label="关联工程图"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <template v-if="row.has_drawing && row.drawing_info">
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="handlePreviewDrawing(row.drawing_info)"
                  >
                    <el-icon><Picture /></el-icon> 查图 (Rev {{ row.drawing_info.revision }})
                  </el-button>
                </template>
                <span
                  v-else
                  style="color: #c0c4cc; font-size: 12px;"
                >无图纸</span>
              </template>
            </el-table-column>

            <el-table-column
              prop="process_notes"
              label="工艺装配说明"
              min-width="160"
              show-overflow-tooltip
            />

            <el-table-column
              label="操作"
              width="190"
              align="center"
              fixed="right"
            >
              <template #default="{ row }">
                <!-- 给当前部件快速添加子项 -->
                <el-button
                  v-if="(row.category === 'BJ' || row.position_no === '0') && currentBom?.status === 'DRAFT'"
                  link
                  type="success"
                  size="small"
                  @click="openAddItemDialogForParent(row)"
                >
                  + 加子项
                </el-button>
                <!-- 下钻子装配 (仅限部件 BJ 或有装配物料) -->
                <el-button
                  v-if="(row.category === 'BJ' || row.children?.length > 0) && row.material_id !== currentBom?.material_id"
                  link
                  type="primary"
                  size="small"
                  @click="handleDrillDownAssembly(row)"
                >
                  下钻
                </el-button>
                <el-button
                  v-if="row.position_no !== '0' && currentBom?.status === 'DRAFT'"
                  link
                  type="danger"
                  size="small"
                  @click="handleRemoveChildItem(row)"
                >
                  移除
                </el-button>
                <span
                  v-else-if="currentBom?.status !== 'DRAFT' && row.position_no !== '0'"
                  style="color: #909399; font-size: 12px;"
                >
                  锁定
                </span>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <!-- Tab 2: 多层物料定额平铺汇总 (生产与采购总清单) -->
        <el-tab-pane name="aggregate">
          <template #label>
            <span class="tab-label">
              <el-icon><List /></el-icon>
              <span>多层物料定额平铺汇总</span>
            </span>
          </template>

          <!-- 汇总概览统计卡片 -->
          <div
            v-if="aggregatedData"
            class="agg-kpi-row"
          >
            <div class="kpi-card">
              <span class="kpi-num">{{ aggregatedData.total_items_count }}</span>
              <span class="kpi-label">物料总品类数</span>
            </div>
            <div class="kpi-card info">
              <span class="kpi-num">{{ aggregatedData.category_counts?.BJ || 0 }}</span>
              <span class="kpi-label">部件装配 (BJ)</span>
            </div>
            <div class="kpi-card success">
              <span class="kpi-num">{{ aggregatedData.category_counts?.LJ || 0 }}</span>
              <span class="kpi-label">自制零件 (LJ)</span>
            </div>
            <div class="kpi-card warning">
              <span class="kpi-num">{{ aggregatedData.category_counts?.WG || 0 }}</span>
              <span class="kpi-label">核心外购件 (WG)</span>
            </div>
            <div class="kpi-card danger">
              <span class="kpi-num">{{ aggregatedData.category_counts?.BZ || 0 }}</span>
              <span class="kpi-label">紧固标准件 (BZ)</span>
            </div>
            <div class="kpi-card highlight">
              <span class="kpi-num">{{ aggregatedData.grand_total_units }}</span>
              <span class="kpi-label">全机总件数 (主 {{ aggregatedData.total_assembly_units }} + 备 {{ aggregatedData.total_spare_units }})</span>
            </div>
          </div>

          <!-- 过滤工具栏 -->
          <div class="agg-filter-toolbar">
            <div class="filter-left">
              <span class="filter-label">物料类别过滤：</span>
              <el-radio-group
                v-model="aggCategoryFilter"
                size="small"
              >
                <el-radio-button label="ALL">
                  全部 ({{ filteredAggItems.length }})
                </el-radio-button>
                <el-radio-button label="BJ">
                  部件
                </el-radio-button>
                <el-radio-button label="LJ">
                  自制件
                </el-radio-button>
                <el-radio-button label="WG">
                  外购件
                </el-radio-button>
                <el-radio-button label="BZ">
                  标准件
                </el-radio-button>
              </el-radio-group>
            </div>
            <div class="filter-right">
              <el-input
                v-model="aggSearchKeyword"
                placeholder="搜索编码 / 名称 / 规格型号..."
                clearable
                style="width: 260px;"
                size="small"
              >
                <template #prefix>
                  <el-icon><Search /></el-icon>
                </template>
              </el-input>
              <el-button
                type="primary"
                size="small"
                plain
                @click="fetchAggregatedBOM(currentBom.id)"
              >
                <el-icon><Refresh /></el-icon> 重新卷积汇总
              </el-button>
            </div>
          </div>

          <!-- 平铺汇总表 -->
          <el-table
            v-loading="aggLoading"
            :data="pagedAggItems"
            border
            stripe
            style="width: 100%; margin-top: 10px;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="60"
              align="center"
            />
            <el-table-column
              prop="code"
              label="物料编码 / 代号"
              min-width="170"
            >
              <template #default="{ row }">
                <span style="font-weight: 600; color: #409eff;">{{ row.code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="name"
              label="物料名称"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column
              prop="category"
              label="类别"
              width="95"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="getCategoryTag(row.category)"
                  effect="light"
                  size="small"
                >
                  {{ getCategoryName(row.category) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="spec"
              label="规格型号 / 材质"
              min-width="150"
              show-overflow-tooltip
            />
            <el-table-column
              prop="pressure_rating"
              label="耐压等级"
              width="95"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.pressure_rating"
                  type="danger"
                  effect="plain"
                  size="small"
                >
                  {{ row.pressure_rating }}
                </el-tag>
                <span
                  v-else
                  style="color: #c0c4cc;"
                >-</span>
              </template>
            </el-table-column>

            <!-- 多层累计定额核算 -->
            <el-table-column
              prop="total_assembly_qty"
              label="主装配累计用量"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span style="font-weight: bold; color: #303133;">{{ row.total_assembly_qty }} {{ row.unit }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="total_spare_qty"
              label="备件累计用量"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <span
                  v-if="row.total_spare_qty > 0"
                  style="font-weight: bold; color: #e6a23c;"
                >
                  {{ row.total_spare_qty }} {{ row.unit }}
                </span>
                <span
                  v-else
                  style="color: #c0c4cc;"
                >0 {{ row.unit }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="grand_total_qty"
              label="全机总定额合计"
              width="140"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  type="success"
                  effect="dark"
                  size="small"
                >
                  {{ row.grand_total_qty }} {{ row.unit }}
                </el-tag>
              </template>
            </el-table-column>

            <el-table-column
              prop="positions_summary"
              label="装配位号分布"
              min-width="130"
              show-overflow-tooltip
            />

            <!-- 图纸在线调阅 -->
            <el-table-column
              label="工程图纸"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <template v-if="row.has_drawing && row.drawing_info">
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="handlePreviewDrawing(row.drawing_info)"
                  >
                    <el-icon><Picture /></el-icon> 查图
                  </el-button>
                </template>
                <span
                  v-else
                  style="color: #c0c4cc; font-size: 12px;"
                >-</span>
              </template>
            </el-table-column>
          </el-table>

          <!-- 汇总表分页 -->
          <div class="agg-pagination">
            <el-pagination
              v-model:current-page="aggPage"
              v-model:page-size="aggPageSize"
              :page-sizes="[20, 50, 100]"
              layout="total, sizes, prev, pager, next"
              :total="filteredAggItems.length"
            />
          </div>
        </el-tab-pane>
      </el-tabs>
    </el-card>

    <!-- 新建 BOM 单据弹窗 -->
    <el-dialog
      v-model="createBomDialogVisible"
      title="新建产品结构 / BOM 单据"
      width="580px"
      destroy-on-close
    >
      <el-form
        ref="createBomFormRef"
        :model="createBomForm"
        :rules="createBomRules"
        label-width="120px"
      >
        <el-form-item
          label="母件物料"
          prop="material_id"
        >
          <div style="display: flex; gap: 10px; width: 100%; align-items: center;">
            <el-select
              v-model="createBomForm.material_id"
              placeholder="请选择作为装配母件的产品或部件"
              filterable
              style="flex: 1;"
              @change="handleCreateBomMaterialChange"
            >
              <el-option
                v-for="m in parentMaterialOptions"
                :key="m.id"
                :label="`[${getCategoryName(m.category)}] ${m.code} - ${m.name}`"
                :value="m.id"
              >
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span>
                    <el-tag
                      :type="getCategoryTag(m.category)"
                      size="small"
                      style="margin-right: 6px;"
                    >
                      {{ getCategoryName(m.category) }}
                    </el-tag>
                    <b>{{ m.code }}</b> {{ m.name }}
                  </span>
                  <el-tag
                    v-if="m.has_bom"
                    type="success"
                    size="small"
                    effect="plain"
                  >
                    已有BOM
                  </el-tag>
                </div>
              </el-option>
              <template #empty>
                <div style="padding: 12px; text-align: center;">
                  <span style="color: #909399; font-size: 13px;">暂未找到可选的母件物料</span>
                  <div style="margin-top: 8px;">
                    <el-button
                      type="primary"
                      size="small"
                      @click="goToMaterialPage"
                    >
                      前往【零部件主数据】新建物料
                    </el-button>
                  </div>
                </div>
              </template>
            </el-select>
            <el-button
              type="primary"
              link
              @click="goToMaterialPage"
            >
              + 去主数据新建
            </el-button>
          </div>
        </el-form-item>

        <el-form-item
          label="BOM 类型"
          prop="bom_type"
        >
          <el-radio-group v-model="createBomForm.bom_type">
            <el-radio label="MBOM">
              MBOM (制造装配BOM)
            </el-radio>
            <el-radio label="EBOM">
              EBOM (研发设计BOM)
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item
              label="初始版本号"
              prop="version"
            >
              <el-input
                v-model="createBomForm.version"
                placeholder="如: V1.0"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="初始状态"
              prop="status"
            >
              <el-select
                v-model="createBomForm.status"
                style="width: 100%;"
              >
                <el-option
                  label="设计草稿 (DRAFT)"
                  value="DRAFT"
                />
                <el-option
                  label="直接生效 (RELEASED)"
                  value="RELEASED"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="BOM 单据编号"
          prop="bom_code"
        >
          <el-input
            v-model="createBomForm.bom_code"
            placeholder="留空系统自动生成，如 BOM-CP01-V1.0"
          />
        </el-form-item>

        <el-form-item
          label="备注说明"
          prop="notes"
        >
          <el-input
            v-model="createBomForm.notes"
            type="textarea"
            placeholder="填写 BOM 编制说明、机型配置或结构特征"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createBomDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="creatingBom"
          @click="submitCreateBom"
        >
          立即创建 BOM
        </el-button>
      </template>
    </el-dialog>

    <!-- 添加 BOM 子项零部件弹窗 -->
    <el-dialog
      v-model="addItemDialogVisible"
      :title="addItemParentTitle"
      width="580px"
      destroy-on-close
    >
      <el-form
        ref="itemFormRef"
        :model="itemForm"
        :rules="itemRules"
        label-width="120px"
      >
        <el-form-item
          label="所属父装配"
          prop="parent_material_id"
        >
          <el-select
            v-model="itemForm.parent_material_id"
            placeholder="请选择装配挂载的父节点"
            style="width: 100%;"
            @change="handleParentMaterialChange"
          >
            <el-option
              v-for="p in parentAssemblyOptions"
              :key="p.id"
              :label="p.label"
              :value="p.id"
            >
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span>
                  <el-tag
                    :type="p.isRoot ? 'danger' : 'primary'"
                    size="small"
                    style="margin-right: 6px;"
                  >
                    {{ p.isRoot ? '顶层整机' : '子部件' }}
                  </el-tag>
                  <b>{{ p.code }}</b> {{ p.name }}
                </span>
                <span
                  v-if="p.isRoot"
                  style="color: #909399; font-size: 12px;"
                >当前BOM母件</span>
              </div>
            </el-option>
          </el-select>
        </el-form-item>

        <el-form-item
          label="选择子零部件"
          prop="child_material_id"
        >
          <el-select
            v-model="itemForm.child_material_id"
            placeholder="选择零部件物料"
            filterable
            style="width: 100%;"
          >
            <el-option
              v-for="m in allMaterials"
              :key="m.id"
              :label="`[${getCategoryName(m.category)}] ${m.code} - ${m.name} Rev ${m.revision || 'A'}${m.id === itemForm.parent_material_id ? ' [父装配自身-禁止自选]' : ''}`"
              :value="m.id"
              :disabled="m.id === itemForm.parent_material_id"
            />
          </el-select>
        </el-form-item>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item
              label="单机主用定额"
              prop="quantity"
            >
              <el-input-number
                v-model="itemForm.quantity"
                :min="1"
                :step="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="备件定额"
              prop="spare_qty"
            >
              <el-input-number
                v-model="itemForm.spare_qty"
                :min="0"
                :step="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="12">
          <el-col :span="12">
            <el-form-item
              label="计量单位"
              prop="unit"
            >
              <el-input
                v-model="itemForm.unit"
                placeholder="件 / 套 / 支 / 台"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="装配位号/序号"
              prop="position_no"
            >
              <el-input
                v-model="itemForm.position_no"
                placeholder="如: 0010 / 0020 / A-01"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="工艺装配要求"
          prop="process_notes"
        >
          <el-input
            v-model="itemForm.process_notes"
            type="textarea"
            placeholder="填写装配注意事项、紧固扭矩、润滑与密封要求"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addItemDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingItem"
          @click="submitAddItem"
        >
          确定添加
        </el-button>
      </template>
    </el-dialog>

    <!-- 发起 BOM 送审弹窗 -->
    <el-dialog
      v-model="submitApprovalDialogVisible"
      title="发起《PLM 工程 BOM 会签与发布审批流》"
      width="540px"
      destroy-on-close
    >
      <el-alert
        title="送审后 BOM 单据状态将转为 IN_REVIEW，装配明细将被冻结防篡改，并推送到工艺与标准化审查节点。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="110px">
        <el-form-item label="BOM 编号">
          <el-input
            :model-value="currentBom?.bom_code"
            disabled
          />
        </el-form-item>
        <el-form-item label="版本号">
          <el-input
            :model-value="currentBom?.version"
            disabled
          />
        </el-form-item>
        <el-form-item label="送审说明">
          <el-input
            v-model="approvalSubmitNotes"
            type="textarea"
            :rows="3"
            placeholder="请简述本次 BOM 编制说明、变更点或会签注意事项"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="submitApprovalDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submittingApproval"
          @click="submitBOMApproval"
        >
          确认送审
        </el-button>
      </template>
    </el-dialog>

    <!-- 会签审批流进度与审核弹窗 -->
    <el-dialog
      v-model="approvalDialogVisible"
      title="PLM 工程 BOM 会签与发布审批流程"
      width="650px"
      destroy-on-close
    >
      <div
        v-loading="approvalLoading"
        class="approval-flow-box"
      >
        <el-alert
          :title="approvalData?.instance ? `实例单号: ${approvalData.instance.instance_code} ｜ 当前节点: ${approvalData.instance.current_node_name}` : '审批状态就绪'"
          :type="approvalData?.status === 'RELEASED' ? 'success' : (approvalData?.status === 'IN_REVIEW' ? 'warning' : 'info')"
          show-icon
          :closable="false"
          style="margin-bottom: 18px;"
        />

        <el-timeline style="padding-left: 10px;">
          <el-timeline-item
            v-for="(t, idx) in approvalData?.tasks || []"
            :key="idx"
            :timestamp="t.finish_time || '处理中'"
            :type="t.status === 'AGREED' ? 'success' : (t.status === 'REJECTED' ? 'danger' : 'primary')"
            :hollow="t.status === 'PENDING'"
          >
            <div class="task-node-card">
              <div class="task-node-header">
                <span class="node-title">{{ t.node_name }}</span>
                <el-tag
                  size="small"
                  :type="t.status === 'AGREED' ? 'success' : (t.status === 'REJECTED' ? 'danger' : 'warning')"
                >
                  {{ t.status === 'AGREED' ? '已同意' : (t.status === 'REJECTED' ? '已驳回' : '待审批') }}
                </el-tag>
              </div>
              <div class="task-node-body">
                <span>处理人：{{ t.assignee_name }}</span>
                <p
                  v-if="t.comment"
                  class="task-comment"
                >
                  意见：{{ t.comment }}
                </p>
              </div>
            </div>
          </el-timeline-item>
        </el-timeline>

        <!-- 审核操作区 (若处于 IN_REVIEW 状态) -->
        <div
          v-if="currentBom?.status === 'IN_REVIEW'"
          class="approval-action-card"
        >
          <div class="action-title">
            ✍️ 签审意见填报
          </div>
          <el-input
            v-model="flowComment"
            type="textarea"
            placeholder="填写工艺审查或批准意见..."
            style="margin-bottom: 12px;"
          />
          <div style="text-align: right; display: flex; justify-content: flex-end; gap: 10px;">
            <el-button
              type="danger"
              plain
              :loading="operatingFlow"
              @click="handleApproveFlow('REJECT')"
            >
              驳回至草稿
            </el-button>
            <el-button
              type="success"
              :loading="operatingFlow"
              @click="handleApproveFlow('PASS')"
            >
              同意推进 / 终审发布
            </el-button>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button @click="approvalDialogVisible = false">
          关闭
        </el-button>
      </template>
    </el-dialog>

    <!-- BOM 升版弹窗 -->
    <el-dialog
      v-model="reviseDialogVisible"
      :title="`BOM 升版派生 — [${currentBom?.bom_code}]`"
      width="560px"
      destroy-on-close
    >
      <el-alert
        title="BOM 升版将继承当前家族谱系键，完整克隆当前所有子项明细并生成新版本（初始处于草稿状态）。新版本发布后将自动切换为唯一当前生效生产BOM。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form
        ref="reviseFormRef"
        :model="reviseForm"
        :rules="reviseRules"
        label-width="110px"
      >
        <el-form-item
          label="新 BOM 版本号"
          prop="new_version"
        >
          <el-input
            v-model="reviseForm.new_version"
            placeholder="如: V2.0, V1.1"
          />
        </el-form-item>
        <el-form-item
          label="关联ECO变更单"
          prop="change_order_no"
        >
          <el-input
            v-model="reviseForm.change_order_no"
            placeholder="如: ECO-2026-008"
          />
        </el-form-item>
        <el-form-item
          label="版本变更说明"
          prop="notes"
        >
          <el-input
            v-model="reviseForm.notes"
            type="textarea"
            placeholder="详细说明本次 BOM 变更的原因与零部件调整要点"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviseDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="revising"
          @click="submitReviseBOM"
        >
          确认升版派生
        </el-button>
      </template>
    </el-dialog>

    <!-- BOM 版本差异比对弹窗 -->
    <el-dialog
      v-model="diffDialogVisible"
      title="BOM 版本差异对比"
      width="820px"
      destroy-on-close
    >
      <div class="diff-header-bar">
        <div class="diff-select-group">
          <span>基准版本：</span>
          <el-select
            v-model="diffBaseBomId"
            style="width: 180px;"
            @change="fetchBOMDiff"
          >
            <el-option
              v-for="b in bomVersions"
              :key="b.id"
              :label="`${b.version} (${b.bom_code})`"
              :value="b.id"
            />
          </el-select>
        </div>
        <span class="diff-vs-tag">VS</span>
        <div class="diff-select-group">
          <span>对比版本：</span>
          <el-select
            v-model="diffTargetBomId"
            style="width: 180px;"
            @change="fetchBOMDiff"
          >
            <el-option
              v-for="b in bomVersions"
              :key="b.id"
              :label="`${b.version} (${b.bom_code})`"
              :value="b.id"
            />
          </el-select>
        </div>
        <el-button
          type="primary"
          size="small"
          @click="fetchBOMDiff"
        >
          刷新对比
        </el-button>
      </div>

      <el-table
        v-loading="diffLoading"
        :data="diffResultItems"
        border
        stripe
        style="width: 100%; margin-top: 14px;"
      >
        <el-table-column
          prop="diff_type"
          label="变更类型"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getDiffTagType(row.diff_type)"
              effect="dark"
            >
              {{ getDiffTypeName(row.diff_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="child_code"
          label="物料编码"
          min-width="140"
        >
          <template #default="{ row }">
            <span style="font-weight: 600;">{{ row.child_code }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="child_name"
          label="物料名称"
          min-width="160"
          show-overflow-tooltip
        />
        <el-table-column
          label="基准版本用量"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <span
              v-if="row.old_quantity !== null"
              style="color: #909399;"
            >
              {{ row.old_quantity }} {{ row.unit }}
            </span>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          label="目标版本用量"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <span
              v-if="row.new_quantity !== null"
              :style="{ color: row.diff_type === 'MODIFIED' ? '#e6a23c' : (row.diff_type === 'ADDED' ? '#67c23a' : 'inherit'), fontWeight: 'bold' }"
            >
              {{ row.new_quantity }} {{ row.unit }}
            </span>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          label="装配位号变化"
          min-width="130"
          align="center"
        >
          <template #default="{ row }">
            <span v-if="row.old_position || row.new_position">
              {{ row.old_position || '-' }} ➔ {{ row.new_position || '-' }}
            </span>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- 图文档在线查图弹窗 (支持一键全屏与独立新标签查图) -->
    <el-dialog
      v-model="previewDialogVisible"
      :title="`在线查图 — ${previewDocTitle}`"
      :fullscreen="isPreviewFullscreen"
      :width="isPreviewFullscreen ? '100%' : '1000px'"
      destroy-on-close
      class="preview-viewer-dialog"
    >
      <template #header>
        <div class="preview-dialog-header">
          <div class="preview-title-box">
            <el-icon><Picture /></el-icon>
            <span class="title-text">在线查图 — {{ previewDocTitle }}</span>
          </div>
          <div class="preview-actions-box">
            <el-button
              type="primary"
              link
              size="small"
              @click="togglePreviewFullscreen"
            >
              <el-icon><FullScreen v-if="!isPreviewFullscreen" /><ScaleToOriginal v-else /></el-icon>
              {{ isPreviewFullscreen ? '还原窗口' : '全屏显示' }}
            </el-button>
            <el-button
              type="success"
              link
              size="small"
              @click="openDrawingInNewTab"
            >
              <el-icon><TopRight /></el-icon> 独立新标签查图
            </el-button>
          </div>
        </div>
      </template>
      <div
        class="preview-container"
        :class="{ 'is-fullscreen': isPreviewFullscreen }"
      >
        <iframe
          v-if="previewDocUrl"
          :src="previewDocUrl"
          class="preview-frame"
          frameborder="0"
        />
        <div
          v-else
          class="preview-empty"
        >
          <el-empty description="暂未生成在线预览件 (请上传 PDF 或工程图样)" />
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Share,
  Plus,
  CircleCheck,
  DocumentCopy,
  DataAnalysis,
  List,
  Search,
  Refresh,
  Picture,
  Tickets,
  Promotion,
  FullScreen,
  ScaleToOriginal,
  TopRight,
  DocumentAdd
} from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()
const activeTab = ref('tree')
const loading = ref(false)
const allMaterials = ref<any[]>([])
const productOptions = ref<any[]>([])
const selectedMaterialId = ref<number | null>(null)
const selectedBomId = ref<number | null>(null)
const bomVersions = ref<any[]>([])
const currentBom = ref<any>(null)
const bomTreeData = ref<any[]>([])

const goToMaterialPage = () => {
  router.push('/materials')
}

// 排除标准件 (BZ / STANDARD)，其余成品、部件、自制件均可作为装配母件
const parentMaterialOptions = computed(() => {
  const list = allMaterials.value.filter((m: any) => m.category !== 'BZ' && m.category !== 'STANDARD')
  return list.length > 0 ? list : allMaterials.value
})

// 当前选中的物料对象
const selectedMaterial = computed(() => {
  if (!selectedMaterialId.value) return null
  return allMaterials.value.find((m: any) => m.id === selectedMaterialId.value) || null
})

// 新建 BOM 对话框
const createBomDialogVisible = ref(false)
const creatingBom = ref(false)
const createBomFormRef = ref()
const createBomForm = ref({
  material_id: null as number | null,
  bom_code: '',
  bom_type: 'MBOM',
  version: 'V1.0',
  status: 'DRAFT',
  notes: '初始新建BOM'
})

const createBomRules = {
  material_id: [{ required: true, message: '请选择母件物料', trigger: 'change' }],
  version: [{ required: true, message: '请输入版本号', trigger: 'blur' }]
}

// 汇总数据
const aggLoading = ref(false)
const aggregatedData = ref<any>(null)
const aggCategoryFilter = ref('ALL')
const aggSearchKeyword = ref('')
const aggPage = ref(1)
const aggPageSize = ref(20)

// 添加子项
const addItemDialogVisible = ref(false)
const savingItem = ref(false)
const itemFormRef = ref()
const itemForm = ref({
  parent_material_id: null as number | null,
  child_material_id: null as number | null,
  quantity: 1,
  spare_qty: 0,
  unit: '件',
  position_no: '',
  process_notes: ''
})

const itemRules = {
  parent_material_id: [{ required: true, message: '请选择所属父装配', trigger: 'change' }],
  child_material_id: [{ required: true, message: '请选择子零部件', trigger: 'change' }]
}

// 动态收集当前装配树中所有可作为父节点的物料 (顶层整机 + 树中全部部件)
const parentAssemblyOptions = computed(() => {
  const options: any[] = []
  // 1. 顶层整机
  if (currentBom.value?.material) {
    options.push({
      id: currentBom.value.material.id,
      code: currentBom.value.material.code,
      name: currentBom.value.material.name,
      category: currentBom.value.material.category,
      isRoot: true,
      label: `[顶层整机] ${currentBom.value.material.code} - ${currentBom.value.material.name}`
    })
  } else if (bomTreeData.value[0]) {
    const root = bomTreeData.value[0]
    options.push({
      id: root.material_id,
      code: root.code,
      name: root.name,
      category: root.category,
      isRoot: true,
      label: `[顶层整机] ${root.code} - ${root.name}`
    })
  }

  // 2. 递归收集树中出现的部件 (BJ 或包含子项的装配)
  const collectAssemblies = (nodes: any[]) => {
    for (const n of nodes) {
      if ((n.category === 'BJ' || n.children?.length > 0) && n.material_id !== currentBom.value?.material_id) {
        if (!options.some((o: any) => o.id === n.material_id)) {
          options.push({
            id: n.material_id,
            code: n.code,
            name: n.name,
            category: n.category,
            isRoot: false,
            label: `[子部件] ${n.code} - ${n.name}`
          })
        }
      }
      if (n.children && n.children.length > 0) {
        collectAssemblies(n.children)
      }
    }
  }

  if (bomTreeData.value.length > 0) {
    collectAssemblies(bomTreeData.value)
  }

  return options
})

// 添加子项弹窗动态标题
const addItemParentTitle = computed(() => {
  const p = parentAssemblyOptions.value.find((o: any) => o.id === itemForm.value.parent_material_id)
  if (p) {
    return `添加子零部件 — 所属父装配: [${p.code}] ${p.name} (${p.isRoot ? '顶层整机' : '子部件'})`
  }
  return '添加 BOM 子项零部件'
})

const handleParentMaterialChange = (val: number) => {
  if (itemForm.value.child_material_id === val) {
    itemForm.value.child_material_id = null
  }
}

// 为指定父装配快速打开添加弹窗
const openAddItemDialogForParent = (row: any) => {
  itemForm.value = {
    parent_material_id: row.material_id,
    child_material_id: null,
    quantity: 1,
    spare_qty: 0,
    unit: '件',
    position_no: `00${((row.children?.length || 0) + 1) * 10}`,
    process_notes: ''
  }
  addItemDialogVisible.value = true
}

// 升版 (Revise)
const reviseDialogVisible = ref(false)
const revising = ref(false)
const reviseFormRef = ref()
const reviseForm = ref({
  new_version: 'V2.0',
  change_order_no: '',
  notes: ''
})

const reviseRules = {
  new_version: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// BOM Diff
const diffDialogVisible = ref(false)
const diffLoading = ref(false)
const diffBaseBomId = ref<number | null>(null)
const diffTargetBomId = ref<number | null>(null)
const diffResultItems = ref<any[]>([])

// 审批流
const submitApprovalDialogVisible = ref(false)
const submittingApproval = ref(false)
const approvalSubmitNotes = ref('')
const approvalDialogVisible = ref(false)
const approvalLoading = ref(false)
const operatingFlow = ref(false)
const approvalData = ref<any>(null)
const flowComment = ref('')

// 在线查图
const previewDialogVisible = ref(false)
const previewDocTitle = ref('')
const previewDocUrl = ref('')
const isPreviewFullscreen = ref(false)

const getCategoryTag = (cat: string) => {
  const map: Record<string, string> = {
    CP: 'danger',
    PRODUCT: 'danger',
    BJ: 'primary',
    ASSEMBLY: 'primary',
    LJ: 'success',
    SELF_MADE: 'success',
    WG: 'warning',
    PURCHASED: 'warning',
    BZ: 'info',
    STANDARD: 'info'
  }
  return map[cat] || 'info'
}

const getCategoryName = (cat: string) => {
  const map: Record<string, string> = {
    CP: '成品整机',
    PRODUCT: '成品整机',
    BJ: '部件装配',
    ASSEMBLY: '部件装配',
    LJ: '自制零件',
    SELF_MADE: '自制零件',
    WG: '外购件',
    PURCHASED: '外购件',
    BZ: '标准件',
    STANDARD: '标准件'
  }
  return map[cat] || cat
}

const getDiffTagType = (type: string) => {
  const map: Record<string, string> = {
    ADDED: 'success',
    REMOVED: 'danger',
    MODIFIED: 'warning',
    UNCHANGED: 'info'
  }
  return map[type] || 'info'
}

const getDiffTypeName = (type: string) => {
  const map: Record<string, string> = {
    ADDED: '新增物料',
    REMOVED: '删减物料',
    MODIFIED: '用量/位号变更',
    UNCHANGED: '无变化'
  }
  return map[type] || type
}

// 汇总过滤计算
const filteredAggItems = computed(() => {
  const list = aggregatedData.value?.items || []
  return list.filter((item: any) => {
    if (aggCategoryFilter.value !== 'ALL') {
      const c = item.category
      if (aggCategoryFilter.value === 'BJ' && c !== 'BJ' && c !== 'ASSEMBLY') return false
      if (aggCategoryFilter.value === 'LJ' && c !== 'LJ' && c !== 'SELF_MADE') return false
      if (aggCategoryFilter.value === 'WG' && c !== 'WG' && c !== 'PURCHASED') return false
      if (aggCategoryFilter.value === 'BZ' && c !== 'BZ' && c !== 'STANDARD') return false
    }
    if (aggSearchKeyword.value) {
      const kw = aggSearchKeyword.value.toLowerCase().trim()
      const matchCode = (item.code || '').toLowerCase().includes(kw)
      const matchName = (item.name || '').toLowerCase().includes(kw)
      const matchSpec = (item.spec || '').toLowerCase().includes(kw)
      if (!matchCode && !matchName && !matchSpec) return false
    }
    return true
  })
})

const pagedAggItems = computed(() => {
  const start = (aggPage.value - 1) * aggPageSize.value
  return filteredAggItems.value.slice(start, start + aggPageSize.value)
})

// 加载全部物料与 BOM 列表
const fetchMaterials = async () => {
  try {
    // 1. 获取物料列表
    const res: any = await api.get('/materials', { params: { size: 500 } })
    const items = res?.items || []
    allMaterials.value = items

    // 2. 获取已有 BOM 的列表，以便标记和优先默认选中
    let existingBomList: any[] = []
    try {
      const bomsRes: any = await api.get('/boms', { params: { size: 200 } })
      existingBomList = bomsRes?.items || []
    } catch (e) {
      console.warn('获取已有BOM列表失败', e)
    }

    const bomMaterialIds = new Set(existingBomList.map((b: any) => b.material_id))

    // 筛选支持作为母件建 BOM 的物料（成品 CP、部件 BJ、自制件 LJ 或已有 BOM 的物料）
    productOptions.value = items
      .filter((m: any) =>
        m.category === 'CP' ||
        m.category === 'BJ' ||
        m.category === 'PRODUCT' ||
        m.category === 'SELF_MADE' ||
        m.category === 'LJ' ||
        bomMaterialIds.has(m.id)
      )
      .map((m: any) => ({
        ...m,
        has_bom: bomMaterialIds.has(m.id)
      }))

    // 排序：已有 BOM 的优先排在前面，便于用户即开即看
    productOptions.value.sort((a: any, b: any) => {
      if (a.has_bom && !b.has_bom) return -1
      if (!a.has_bom && b.has_bom) return 1
      return 0
    })

    // 默认自动选中第一个已有 BOM 的物料，否则选第一个物料
    if (productOptions.value.length > 0 && !selectedMaterialId.value) {
      const defaultOption = productOptions.value.find((p: any) => p.has_bom) || productOptions.value[0]
      selectedMaterialId.value = defaultOption.id
      await fetchBOMList(selectedMaterialId.value!)
    }
  } catch (e) {
    console.error('加载物料失败', e)
  }
}

const fetchBOMList = async (materialId: number, preferredBomId?: number | null) => {
  try {
    const res: any = await api.get('/boms', { params: { material_id: materialId } })
    const list = res?.items || []
    bomVersions.value = list

    if (list.length > 0) {
      // 优先采用显式指定的 preferredBomId，其次当前选中的 selectedBomId，最后才是生效版本或最新版本
      const targetId = preferredBomId || selectedBomId.value
      let targetBom = list.find((b: any) => b.id === targetId)
      if (!targetBom) {
        targetBom = list.find((b: any) => b.is_current_effective) || list[0]
      }
      selectedBomId.value = targetBom.id
      currentBom.value = targetBom
      await fetchBOMTree(targetBom.id)
      if (activeTab.value === 'aggregate') {
        await fetchAggregatedBOM(targetBom.id)
      }
    } else {
      selectedBomId.value = null
      currentBom.value = null
      bomTreeData.value = []
      aggregatedData.value = null
    }
  } catch (e) {
    console.error('加载BOM列表失败', e)
  }
}

const fetchBOMTree = async (bomId: number) => {
  loading.value = true
  try {
    const res: any = await api.get(`/boms/${bomId}/tree`)
    bomTreeData.value = res?.tree ? [res.tree] : []
    const detail: any = await api.get(`/boms/${bomId}`)
    currentBom.value = detail
  } catch (e: any) {
    ElMessage.error('加载 BOM 结构失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    loading.value = false
  }
}

const fetchAggregatedBOM = async (bomId: number) => {
  aggLoading.value = true
  try {
    const res: any = await api.get(`/boms/${bomId}/aggregate`)
    aggregatedData.value = res
  } catch (e: any) {
    ElMessage.error('加载汇总定额失败: ' + (e.response?.data?.detail || e.message))
  } finally {
    aggLoading.value = false
  }
}

const handleTabChange = (tabName: string) => {
  if (tabName === 'aggregate' && currentBom.value?.id) {
    fetchAggregatedBOM(currentBom.value.id)
  }
}

const handleMaterialChange = async (val: number | null) => {
  if (val) {
    await fetchBOMList(val)
  } else {
    selectedBomId.value = null
    currentBom.value = null
    bomVersions.value = []
    bomTreeData.value = []
    aggregatedData.value = null
  }
}

const handleBomVersionChange = async (bomId: number) => {
  await fetchBOMTree(bomId)
  if (activeTab.value === 'aggregate') {
    await fetchAggregatedBOM(bomId)
  }
}

// 部件下钻编辑
const handleDrillDownAssembly = async (row: any) => {
  selectedMaterialId.value = row.material_id
  await fetchBOMList(row.material_id)
  ElMessage.success(`已切换至部件 [${row.code}] 的独立装配视图`)
}

// 在线查图
const handlePreviewDrawing = (drawingInfo: any) => {
  const url = drawingInfo.preview_url || drawingInfo.file_path
  if (!url) {
    ElMessage.warning('该工程图文档尚未生成在线预览文件')
    return
  }
  previewDocTitle.value = `${drawingInfo.doc_name || drawingInfo.doc_code} (Rev ${drawingInfo.revision})`
  previewDocUrl.value = url.startsWith('http') ? url : url
  isPreviewFullscreen.value = false
  previewDialogVisible.value = true
}

const togglePreviewFullscreen = () => {
  isPreviewFullscreen.value = !isPreviewFullscreen.value
}

const openDrawingInNewTab = () => {
  if (previewDocUrl.value) {
    window.open(previewDocUrl.value, '_blank')
  }
}

// 打开新建 BOM 弹窗
const openCreateBomDialog = () => {
  createBomForm.value = {
    material_id: selectedMaterialId.value || null,
    bom_code: selectedMaterial.value ? `BOM-${selectedMaterial.value.code}-V1.0` : '',
    bom_type: 'MBOM',
    version: 'V1.0',
    status: 'DRAFT',
    notes: '初始新建BOM单据'
  }
  createBomDialogVisible.value = true
}

// 为当前选中的物料一键快速建 BOM
const createQuickBomForSelected = () => {
  if (!selectedMaterial.value) return
  createBomForm.value = {
    material_id: selectedMaterial.value.id,
    bom_code: `BOM-${selectedMaterial.value.code}-V1.0`,
    bom_type: 'MBOM',
    version: 'V1.0',
    status: 'DRAFT',
    notes: `为 [${selectedMaterial.value.code}] ${selectedMaterial.value.name} 建立初始制造装配 BOM`
  }
  createBomDialogVisible.value = true
}

const handleCreateBomMaterialChange = (mid: number) => {
  const m = allMaterials.value.find((item: any) => item.id === mid)
  if (m) {
    createBomForm.value.bom_code = `BOM-${m.code}-${createBomForm.value.version || 'V1.0'}`
  }
}

const submitCreateBom = async () => {
  if (!createBomFormRef.value) return
  await createBomFormRef.value.validate(async (valid: boolean) => {
    if (valid) {
      creatingBom.value = true
      try {
        const res: any = await api.post('/boms', {
          material_id: createBomForm.value.material_id,
          bom_type: createBomForm.value.bom_type,
          version: createBomForm.value.version,
          status: createBomForm.value.status,
          bom_code: createBomForm.value.bom_code || undefined,
          notes: createBomForm.value.notes,
          items: []
        })
        ElMessage.success('BOM 单据创建成功！现可点击【添加子项】装配零部件')
        createBomDialogVisible.value = false
        selectedMaterialId.value = createBomForm.value.material_id
        await fetchMaterials()
        await fetchBOMList(selectedMaterialId.value!)
        if (res?.id) {
          selectedBomId.value = res.id
          await fetchBOMTree(res.id)
        }
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '创建 BOM 失败')
      } finally {
        creatingBom.value = false
      }
    }
  })
}

// 添加子项
const openAddItemDialog = () => {
  itemForm.value = {
    parent_material_id: currentBom.value?.material_id || (bomTreeData.value[0]?.material_id || null),
    child_material_id: null,
    quantity: 1,
    spare_qty: 0,
    unit: '件',
    position_no: `00${(bomTreeData.value[0]?.children?.length || 0) * 10 + 10}`,
    process_notes: ''
  }
  addItemDialogVisible.value = true
}

const submitAddItem = async () => {
  if (!itemFormRef.value) return
  await itemFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentBom.value) {
      savingItem.value = true
      try {
        await api.post(`/boms/${currentBom.value.id}/items`, {
          parent_material_id: itemForm.value.parent_material_id || currentBom.value.material_id,
          child_material_id: itemForm.value.child_material_id,
          quantity: itemForm.value.quantity,
          spare_qty: itemForm.value.spare_qty || 0,
          unit: itemForm.value.unit,
          position_no: itemForm.value.position_no,
          process_notes: itemForm.value.process_notes
        })

        ElMessage.success('子项零部件装配成功！')
        addItemDialogVisible.value = false
        await fetchBOMTree(currentBom.value.id)
        if (activeTab.value === 'aggregate') {
          await fetchAggregatedBOM(currentBom.value.id)
        }
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '添加失败')
      } finally {
        savingItem.value = false
      }
    }
  })
}

// 移除子项
const handleRemoveChildItem = (row: any) => {
  ElMessageBox.confirm(`确定从父装配中移除 "${row.name} (${row.code})" 吗？`, '移除确认', {
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/boms/${currentBom.value.id}/items`, {
        params: {
          child_material_id: row.material_id,
          parent_material_id: row.parent_material_id || currentBom.value.material_id
        }
      })
      ElMessage.success('已成功从父装配中移除该零部件')
      await fetchBOMTree(currentBom.value.id)
      if (activeTab.value === 'aggregate') {
        await fetchAggregatedBOM(currentBom.value.id)
      }
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '移除失败')
    }
  })
}

// 发起送审
const openSubmitApprovalDialog = () => {
  approvalSubmitNotes.value = `提请工艺会签审查与技术主管批准 — [${currentBom.value?.bom_code}]`
  submitApprovalDialogVisible.value = true
}

const submitBOMApproval = async () => {
  if (!currentBom.value) return
  submittingApproval.value = true
  try {
    await api.post(`/boms/${currentBom.value.id}/submit-approval`, { notes: approvalSubmitNotes.value })
    ElMessage.success('已成功发起《PLM 工程 BOM 会签与发布审批流》！')
    submitApprovalDialogVisible.value = false
    await fetchBOMList(selectedMaterialId.value!)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '送审失败')
  } finally {
    submittingApproval.value = false
  }
}

// 查看审批流进度
const openApprovalDialog = async () => {
  if (!currentBom.value) return
  approvalDialogVisible.value = true
  approvalLoading.value = true
  flowComment.value = ''
  try {
    const res: any = await api.get(`/boms/${currentBom.value.id}/approval-status`)
    approvalData.value = res
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取审批进度失败')
  } finally {
    approvalLoading.value = false
  }
}

// 推进审批流
const handleApproveFlow = async (action: 'PASS' | 'REJECT') => {
  if (!currentBom.value) return
  operatingFlow.value = true
  try {
    const res: any = await api.post(`/boms/${currentBom.value.id}/approve-flow`, null, {
      params: {
        action,
        comment: flowComment.value || (action === 'PASS' ? '审查合格同意' : '审查未通过退回')
      }
    })
    ElMessage.success(res?.msg || '操作成功')
    await openApprovalDialog()
    await fetchBOMList(selectedMaterialId.value!)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '审批操作失败')
  } finally {
    operatingFlow.value = false
  }
}

// 快捷发布
const handleReleaseBOM = () => {
  ElMessageBox.confirm(
    `确认直接发布 BOM [${currentBom.value.bom_code} (${currentBom.value.version})] 吗？\n发布后该版本将锁定为当前生效生产 BOM，禁止直接修改！`,
    'BOM 快捷发布确认',
    {
      confirmButtonText: '确定发布生效',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.post(`/boms/${currentBom.value.id}/release`, {})
      ElMessage.success(`BOM 版本 [${currentBom.value.version}] 已成功发布生效！`)
      await fetchBOMList(selectedMaterialId.value!)
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    }
  })
}

// 升版 (Revise)
const openReviseDialog = () => {
  const currV = currentBom.value?.version || 'V1.0'
  let nextV = 'V2.0'
  if (currV.startsWith('V') && !isNaN(parseFloat(currV.substring(1)))) {
    const num = parseFloat(currV.substring(1))
    nextV = `V${(num + 1.0).toFixed(1)}`
  }
  reviseForm.value = {
    new_version: nextV,
    change_order_no: `ECO-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
    notes: `基于版本 ${currV} 升版派生`
  }
  reviseDialogVisible.value = true
}

const submitReviseBOM = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentBom.value) {
      revising.value = true
      try {
        const res: any = await api.post(`/boms/${currentBom.value.id}/revise`, reviseForm.value)
        ElMessage.success(`成功升版派生新版本 [${reviseForm.value.new_version}]！当前处于草稿状态，可自由添加或移除零部件。`)
        reviseDialogVisible.value = false
        await fetchBOMList(selectedMaterialId.value!, res?.id)
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '升版失败')
      } finally {
        revising.value = false
      }
    }
  })
}

// 打开 BOM Diff
const openDiffDialog = () => {
  if (bomVersions.value.length < 2) {
    ElMessage.info('当前母件仅有单个 BOM 版本，建议先进行【升版】派生新版本后再比对差异！')
  }
  diffBaseBomId.value = bomVersions.value[0]?.id || currentBom.value?.id
  diffTargetBomId.value = bomVersions.value.length > 1 ? bomVersions.value[1].id : currentBom.value?.id
  diffDialogVisible.value = true
  fetchBOMDiff()
}

const fetchBOMDiff = async () => {
  if (!diffBaseBomId.value || !diffTargetBomId.value) return
  diffLoading.value = true
  try {
    const res: any = await api.get('/boms/compare/diff', {
      params: {
        base_bom_id: diffBaseBomId.value,
        target_bom_id: diffTargetBomId.value
      }
    })
    diffResultItems.value = res?.diff_items || []
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'BOM比对失败')
  } finally {
    diffLoading.value = false
  }
}

onMounted(() => {
  fetchMaterials()
})
</script>

<style scoped>
.bom-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.bom-header-card {
  border-radius: 8px;
}

.header-content {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
}

.product-selector-group {
  display: flex;
  align-items: center;
  gap: 20px;
}

.selector-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.label {
  font-weight: 600;
  color: #303133;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.empty-guide-card {
  border-radius: 8px;
  min-height: 420px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.empty-guide-content {
  padding: 40px 0;
}

.empty-tree-guide {
  margin-bottom: 12px;
}

.bom-body-card {
  border-radius: 8px;
}

.tab-label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
}

.view-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 12px;
  background: #fafafa;
  border-radius: 4px;
  margin-bottom: 12px;
}

.quota-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.quota-main {
  color: #303133;
}

.quota-spare {
  color: #e6a23c;
  background: #fdf6ec;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 12px;
}

.quota-unit {
  color: #909399;
  font-size: 12px;
}

/* 汇总概览 KPI 卡片 */
.agg-kpi-row {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
  margin-bottom: 14px;
}

.kpi-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 12px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}

.kpi-card.info { background: #f0f9ff; border-color: #bae6fd; }
.kpi-card.success { background: #f0fdf4; border-color: #bbf7d0; }
.kpi-card.warning { background: #fffbeb; border-color: #fde68a; }
.kpi-card.danger { background: #fef2f2; border-color: #fecaca; }
.kpi-card.highlight { background: #f5f3ff; border-color: #ddd6fe; }

.kpi-num {
  font-size: 20px;
  font-weight: bold;
  color: #1e293b;
}

.kpi-label {
  font-size: 12px;
  color: #64748b;
  margin-top: 4px;
}

.agg-filter-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 14px;
  background: #f8fafc;
  border-radius: 6px;
}

.filter-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.filter-label {
  font-size: 13px;
  color: #475569;
}

.filter-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.agg-pagination {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}

/* 审批流程 */
.approval-flow-box {
  max-height: 480px;
  overflow-y: auto;
}

.task-node-card {
  background: #f8fafc;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
}

.task-node-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 6px;
}

.node-title {
  font-weight: 600;
  color: #1e293b;
}

.task-comment {
  margin-top: 4px;
  color: #3b82f6;
  font-size: 13px;
}

.approval-action-card {
  margin-top: 18px;
  padding: 14px;
  background: #fff;
  border: 1px dashed #409eff;
  border-radius: 6px;
}

.action-title {
  font-weight: 600;
  color: #1e293b;
  margin-bottom: 8px;
}

/* Diff 对比 */
.diff-header-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #f5f7fa;
  padding: 12px 16px;
  border-radius: 6px;
}

.diff-select-group {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.diff-vs-tag {
  font-weight: bold;
  color: #409eff;
  font-size: 16px;
}

/* 查图弹窗与全屏样式 */
.preview-dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-right: 28px;
}

.preview-title-box {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 16px;
  color: #303133;
}

.preview-actions-box {
  display: flex;
  align-items: center;
  gap: 16px;
}

.preview-container {
  width: 100%;
  height: 680px;
  background: #2b2b2b;
  border-radius: 6px;
  overflow: hidden;
  transition: all 0.25s ease-in-out;
}

.preview-container.is-fullscreen {
  height: calc(100vh - 125px);
  border-radius: 0;
}

.preview-frame {
  width: 100%;
  height: 100%;
  border: none;
  display: block;
}

.preview-empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  background: #fff;
}
</style>
