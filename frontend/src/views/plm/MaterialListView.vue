<template>
  <div class="material-page">
    <el-card
      shadow="never"
      class="search-card"
    >
      <el-form
        :inline="true"
        :model="searchForm"
        class="search-form"
      >
        <el-form-item label="物料编码/名称">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索物料编码、规范码、名称"
            clearable
            @keyup.enter="fetchMaterials"
          />
        </el-form-item>
        <el-form-item label="物料类别">
          <el-select
            v-model="searchForm.category"
            placeholder="全部类别"
            clearable
            style="width: 170px;"
          >
            <el-option
              label="成品整机 (CP)"
              value="CP"
            />
            <el-option
              label="部件装配 (BJ)"
              value="BJ"
            />
            <el-option
              label="自制零件 (LJ)"
              value="LJ"
            />
            <el-option
              label="外购件 (WG)"
              value="WG"
            />
            <el-option
              label="标准紧固件 (BZ)"
              value="BZ"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            @click="fetchMaterials"
          >
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button
            v-permission="['plm:item:create']"
            type="success"
            @click="openAddDialog"
          >
            <el-icon><Plus /></el-icon> 新建物料主档
          </el-button>
          <el-button
            type="info"
            plain
            @click="openCodingHelperDialog"
          >
            <el-icon><MagicStick /></el-icon> 编码助手
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="table-header-box">
          <div class="title">
            <el-icon><Management /></el-icon>
            <span>零部件主数据与工程版本链</span>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="materials"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="sort_code"
          label="排序码"
          width="85"
          align="center"
          sortable
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
              effect="plain"
            >
              {{ row.sort_code }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="code"
          label="物料编码 (Item ID)"
          min-width="170"
          sortable
        >
          <template #default="{ row }">
            <div>
              <span style="font-weight: 600; color: #409eff;">{{ row.code }}</span>
              <div
                v-if="row.norm_code && row.norm_code !== row.code"
                style="font-size: 11px; color: #909399;"
              >
                规范码: {{ row.norm_code }}
              </div>
            </div>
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
          label="物料类别"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getCategoryTag(row.category)"
              effect="plain"
            >
              {{ getCategoryName(row.category) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="spec"
          label="规格型号"
          min-width="140"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span>{{ row.spec || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="material_type"
          label="材质/材料"
          width="120"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span>{{ row.material_type || '-' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="revision"
          label="工程版本"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              effect="dark"
              type="primary"
              style="font-weight: bold;"
            >
              Rev {{ row.revision || 'A' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="lifecycle_state"
          label="版本状态"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getStateTag(row.lifecycle_state)"
              effect="light"
            >
              {{ getStateName(row.lifecycle_state) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="drawing_no"
          label="设计图号"
          min-width="140"
        >
          <template #default="{ row }">
            <div
              v-if="row.document"
              class="doc-badge-cell"
            >
              <el-tag
                size="small"
                type="primary"
                effect="plain"
              >
                <el-icon><Files /></el-icon> {{ row.document.doc_code }}
              </el-tag>
              <a
                v-if="row.drawing_url"
                :href="row.drawing_url"
                target="_blank"
                class="download-mini-icon"
                download
                title="下载图纸"
              >
                <el-icon><Download /></el-icon>
              </a>
            </div>
            <span v-else-if="row.drawing_no">{{ row.drawing_no }}</span>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="stock_qty"
          label="实时库存"
          width="115"
          align="right"
        >
          <template #default="{ row }">
            <el-tooltip
              content="点击查看 ERP 收发存凭证流水"
              placement="top"
            >
              <el-button
                link
                type="primary"
                size="small"
                @click="openStockMovementDrawer(row)"
              >
                <span style="font-weight: 600; font-size: 13px;">{{ Number(row.stock_qty || 0).toFixed(1) }}</span>
                <span style="font-size: 11px; margin-left: 3px; color: #909399;">{{ row.unit || '件' }}</span>
              </el-button>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="310"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openWhereUsedDrawer(row)"
            >
              <el-icon><Share /></el-icon> BOM引用
            </el-button>
            <el-button
              link
              type="primary"
              size="small"
              @click="openRevisionsDrawer(row)"
            >
              <el-icon><Clock /></el-icon> 版本链
            </el-button>
            <el-button
              v-permission="['plm:item:edit']"
              link
              type="warning"
              size="small"
              @click="openReviseDialog(row)"
            >
              <el-icon><DocumentCopy /></el-icon> 改版
            </el-button>
            <el-button
              v-if="row.lifecycle_state === 'DRAFT'"
              v-permission="['plm:item:edit']"
              link
              type="success"
              size="small"
              @click="handleQuickRelease(row)"
            >
              <el-icon><CircleCheck /></el-icon> 发布
            </el-button>
            <el-button
              v-permission="['plm:item:edit']"
              link
              type="primary"
              size="small"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              v-permission="['plm:item:delete']"
              link
              type="danger"
              size="small"
              @click="handleDelete(row)"
            >
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination-box">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next, jumper"
          @current-change="fetchMaterials"
          @size-change="fetchMaterials"
        />
      </div>
    </el-card>

    <!-- 新增/编辑物料弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? `编辑物料主档 [${formData.code}]` : '新建物料主档'"
      width="660px"
      destroy-on-close
    >
      <el-alert
        v-if="isEdit && formData.lifecycle_state === 'RELEASED'"
        title="当前版本处于【已发布】锁定状态：工程属性（规格、材质、耐压、图文档、成本）已被保护禁写。若需修改工程属性，请点击列表中【改版】派生新版本！"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
      >
        <el-divider content-position="left">
          物料主档基础信息
        </el-divider>
        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="物料编码"
              prop="code"
            >
              <el-input
                v-model="formData.code"
                placeholder="如: JT75-300/70, JT75.1, JT75.1-H, JT75.1-1, JT75.1-1M(坯料), WG-00001"
                :disabled="isEdit"
              >
                <template #append>
                  <el-button
                    v-if="!isEdit"
                    title="查重与校验"
                    @click="checkCodeInline"
                  >
                    查重
                  </el-button>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item
              label="物料类别"
              prop="category"
            >
              <el-select
                v-model="formData.category"
                placeholder="请选择"
                style="width: 100%;"
                @change="handleCategoryChange"
              >
                <el-option
                  label="成品整机 (CP)"
                  value="CP"
                />
                <el-option
                  label="部件装配 (BJ)"
                  value="BJ"
                />
                <el-option
                  label="自制零件 (LJ)"
                  value="LJ"
                />
                <el-option
                  label="外购件 (WG)"
                  value="WG"
                />
                <el-option
                  label="标准紧固件 (BZ)"
                  value="BZ"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="物料名称"
              prop="name"
            >
              <el-input
                v-model="formData.name"
                placeholder="如: 往复泵成品、机身75、内六角螺钉"
              />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item
              label="排序码"
              prop="sort_code"
            >
              <el-input-number
                v-model="formData.sort_code"
                :step="10"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="基本单位"
              prop="unit"
            >
              <el-input
                v-model="formData.unit"
                placeholder="件 / 台 / 套 / 根 / kg"
              />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item label="主档状态">
              <el-switch
                v-model="formData.status"
                :active-value="1"
                :inactive-value="0"
                active-text="有效"
                inactive-text="停用"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">
          {{ isEdit ? `工程设计属性 (Rev ${formData.revision || 'A'})` : '首发工程版本属性' }}
        </el-divider>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="关联受控图文档">
              <el-select
                v-model="formData.document_id"
                placeholder="绑定受控图文档主档"
                clearable
                filterable
                style="width: 100%;"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
                @change="handleDocSelectChange"
              >
                <el-option
                  v-for="d in docOptions"
                  :key="d.id"
                  :label="`[${d.doc_code}] ${d.doc_name} (Rev ${d.revision})`"
                  :value="d.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="设计图号"
              prop="drawing_no"
            >
              <el-input
                v-model="formData.drawing_no"
                placeholder="如未绑定图文档可手工填写"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="规格型号"
              prop="spec"
            >
              <el-input
                v-model="formData.spec"
                placeholder="如: 70MPa DN6 G1/4"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="材质/材料"
              prop="material_type"
            >
              <el-input
                v-model="formData.material_type"
                placeholder="如: 316L奥氏体不锈钢"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="耐压等级"
              prop="pressure_rating"
            >
              <el-input
                v-model="formData.pressure_rating"
                placeholder="如: 70MPa / 100MPa"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="标准成本"
              prop="cost_price"
            >
              <el-input-number
                v-model="formData.cost_price"
                :precision="2"
                :step="10"
                :min="0"
                style="width: 100%;"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="安全库存"
              prop="safety_stock"
            >
              <el-input-number
                v-model="formData.safety_stock"
                :min="0"
                style="width: 100%;"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              v-if="!isEdit"
              label="期初建账库存"
              prop="stock_qty"
            >
              <el-input-number
                v-model="formData.stock_qty"
                :min="0"
                style="width: 100%;"
              />
            </el-form-item>
            <el-form-item
              v-else
              label="当前库存结存"
            >
              <el-tag
                type="info"
                size="large"
                effect="plain"
                style="width: 100%; text-align: left;"
              >
                {{ Number(formData.stock_qty || 0).toFixed(1) }} {{ formData.unit || '件' }} (ERP凭证只读缓存)
              </el-tag>
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item
          label="技术备注"
          prop="notes"
        >
          <el-input
            v-model="formData.notes"
            type="textarea"
            placeholder="技术说明、工艺注意事项与备注"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="saving"
          @click="submitForm"
        >
          保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 编码助手对话框 -->
    <el-dialog
      v-model="codingHelperVisible"
      title="物料编码辅助生成向导"
      width="620px"
      destroy-on-close
    >
      <el-tabs v-model="activeHelperTab">
        <!-- 外购件流水 -->
        <el-tab-pane
          label="外购件流水号 (WG)"
          name="wg"
        >
          <el-alert
            title="外购件授予 WG-{5位流水号} (如 WG-00001)，由系统自动生成并发安全递增。"
            type="info"
            show-icon
            :closable="false"
            style="margin-bottom: 16px;"
          />
          <el-form label-width="120px">
            <el-form-item label="建议流水编码">
              <el-input
                v-model="helperWGCode"
                readonly
                style="width: 240px;"
              />
              <el-button
                type="primary"
                plain
                style="margin-left: 12px;"
                @click="fetchNextPurchasedCode"
              >
                <el-icon><Refresh /></el-icon> 刷新获取
              </el-button>
            </el-form-item>
            <el-form-item>
              <el-button
                type="success"
                @click="applyCodeToForm(helperWGCode, 'WG')"
              >
                填入并创建外购件
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 标准件三段式 -->
        <el-tab-pane
          label="标准件拼装 (BZ)"
          name="bz"
        >
          <el-alert
            title="标准件编码结构为 {标准号}-{规格}-{材质/性能等级后缀码}，去除标准号中的斜杠与空格。"
            type="info"
            show-icon
            :closable="false"
            style="margin-bottom: 16px;"
          />
          <el-form label-width="120px">
            <el-form-item label="标准号">
              <el-input
                v-model="helperBZForm.std_no"
                placeholder="如: GB/T 70.1, GB 1235-76"
                @input="previewBZCode"
              />
            </el-form-item>
            <el-form-item label="规格尺寸">
              <el-input
                v-model="helperBZForm.spec"
                placeholder="如: M6X10, 80X2.4"
                @input="previewBZCode"
              />
            </el-form-item>
            <el-form-item label="材质/性能等级">
              <el-input
                v-model="helperBZForm.suffix"
                placeholder="如: 8.8, 12.9, NBR, FKM, 304"
                @input="previewBZCode"
              />
            </el-form-item>
            <el-form-item label="生成标准编码">
              <el-tag
                size="large"
                type="primary"
                style="font-size: 14px; font-weight: 600;"
              >
                {{ helperBZPreview || '请输入上方参数' }}
              </el-tag>
            </el-form-item>
            <el-form-item>
              <el-button
                type="success"
                :disabled="!helperBZPreview"
                @click="applyCodeToForm(helperBZPreview, 'BZ', helperBZForm.spec, helperBZForm.suffix)"
              >
                填入并创建标准件
              </el-button>
            </el-form-item>
          </el-form>
        </el-tab-pane>

        <!-- 常用独立部件族 -->
        <el-tab-pane
          label="独立部件族库"
          name="family"
        >
          <el-alert
            title="现行独立代号部件族（ZF 阀组、QF 阀组、MF 密封等）维持原代号体系，支持动态维护。"
            type="info"
            show-icon
            :closable="false"
            style="margin-bottom: 16px;"
          />
          <el-table
            :data="partFamilies"
            size="small"
            border
            stripe
          >
            <el-table-column
              prop="code"
              label="族代号前缀"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag type="primary">
                  {{ row.code }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="label"
              label="部件族描述与层级"
            />
            <el-table-column
              label="操作"
              width="120"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  size="small"
                  link
                  type="primary"
                  @click="applyCodeToForm(`${row.code}.0`, 'BJ', '', '', row.label)"
                >
                  选用此族拟码
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-dialog>

    <!-- Where-Used BOM 多层使用清单反查抽屉 -->
    <el-drawer
      v-model="whereUsedDrawerVisible"
      :title="`BOM 多层使用清单反查 — [${activeWhereUsedMat?.code}] ${activeWhereUsedMat?.name}`"
      size="680px"
      destroy-on-close
    >
      <div v-loading="whereUsedLoading">
        <el-alert
          title="多产品共用件影响分析：展示该零部件在全厂所有产品装配与部件 BOM 中的挂载点、主用定额与备件数量。改版时需评估对全部使用方的影响。"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <div style="margin-bottom: 12px; font-weight: 600;">
          共计被 <span style="color: #409eff;">{{ whereUsedList.length }}</span> 处上级装配 BOM 引用：
        </div>

        <el-table
          :data="whereUsedList"
          border
          stripe
          size="small"
        >
          <el-table-column
            prop="parent_code"
            label="母件编码"
            min-width="140"
          >
            <template #default="{ row }">
              <span style="font-weight: 600; color: #409eff;">{{ row.parent_code }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="parent_name"
            label="母件名称"
            min-width="140"
            show-overflow-tooltip
          />
          <el-table-column
            prop="parent_revision"
            label="母件BOM版本"
            width="105"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                effect="light"
              >
                {{ row.parent_revision }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="quantity"
            label="装配主用"
            width="85"
            align="right"
          >
            <template #default="{ row }">
              {{ row.quantity }} {{ row.unit }}
            </template>
          </el-table-column>
          <el-table-column
            prop="spare_qty"
            label="备件数量"
            width="85"
            align="right"
          >
            <template #default="{ row }">
              <span :style="{ color: row.spare_qty > 0 ? '#e6a23c' : '#909399', fontWeight: row.spare_qty > 0 ? '600' : 'normal' }">
                {{ row.spare_qty }} {{ row.unit }}
              </span>
            </template>
          </el-table-column>
          <el-table-column
            prop="position_no"
            label="位号"
            width="80"
            align="center"
          />
        </el-table>
      </div>
    </el-drawer>

    <!-- 改版派生弹窗 -->
    <el-dialog
      v-model="reviseDialogVisible"
      :title="`物料改版派生 — [${currentReviseMat?.code}]`"
      width="600px"
      destroy-on-close
    >
      <el-alert
        title="改版将在保留原历史版本的同时派生新版本，初始处于草稿状态。新版本调整完毕并发布后，将成为当前最新生效版本。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form
        ref="reviseFormRef"
        :model="reviseForm"
        :rules="reviseRules"
        label-width="120px"
      >
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="新版本号"
              prop="new_revision"
            >
              <el-input
                v-model="reviseForm.new_revision"
                placeholder="如: B, C, V2.0"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="关联ECO单号"
              prop="change_order_no"
            >
              <el-input
                v-model="reviseForm.change_order_no"
                placeholder="如: ECO-2026-001"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item
          label="改版说明"
          prop="notes"
        >
          <el-input
            v-model="reviseForm.notes"
            type="textarea"
            placeholder="请详细记录本次改版的原因、工程变更要点"
          />
        </el-form-item>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="关联受控图文档">
              <el-select
                v-model="reviseForm.document_id"
                placeholder="选择绑定图文档"
                clearable
                filterable
                style="width: 100%;"
              >
                <el-option
                  v-for="d in docOptions"
                  :key="d.id"
                  :label="`[${d.doc_code}] ${d.doc_name} (Rev ${d.revision})`"
                  :value="d.id"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新规格型号">
              <el-input
                v-model="reviseForm.spec"
                placeholder="如需变更请输入"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="新耐压等级">
              <el-input
                v-model="reviseForm.pressure_rating"
                placeholder="如: 100MPa"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新标准成本">
              <el-input-number
                v-model="reviseForm.cost_price"
                :precision="2"
                :min="0"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
      </el-form>
      <template #footer>
        <el-button @click="reviseDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="revising"
          @click="submitRevise"
        >
          确认派生新版本
        </el-button>
      </template>
    </el-dialog>

    <!-- 版本链历史抽屉 -->
    <el-drawer
      v-model="revisionsDrawerVisible"
      :title="`物料版本链 — [${activeHistoryMat?.code}] ${activeHistoryMat?.name}`"
      size="620px"
      destroy-on-close
    >
      <div
        v-loading="revisionsLoading"
        class="revisions-drawer-content"
      >
        <el-timeline style="padding-top: 10px;">
          <el-timeline-item
            v-for="rev in historyRevisions"
            :key="rev.id"
            :type="rev.is_current ? 'primary' : 'info'"
            :hollow="!rev.is_current"
            :timestamp="rev.effective_date ? `生效时间: ${formatTime(rev.effective_date)}` : `创建时间: ${formatTime(rev.created_at)}`"
            placement="top"
          >
            <el-card
              shadow="hover"
              class="rev-card"
            >
              <div class="rev-card-header">
                <div class="rev-title">
                  <el-tag
                    size="large"
                    :type="rev.is_current ? 'primary' : 'info'"
                    effect="dark"
                  >
                    Rev {{ rev.revision }}
                  </el-tag>
                  <el-tag
                    :type="getStateTag(rev.lifecycle_state)"
                    style="margin-left: 8px;"
                  >
                    {{ getStateName(rev.lifecycle_state) }}
                  </el-tag>
                  <el-tag
                    v-if="rev.is_current"
                    type="success"
                    effect="plain"
                    style="margin-left: 8px;"
                  >
                    当前生效
                  </el-tag>
                </div>
                <div v-if="rev.lifecycle_state === 'DRAFT'">
                  <el-button
                    type="success"
                    size="small"
                    @click="handleReleaseFromDrawer(rev)"
                  >
                    发布生效
                  </el-button>
                </div>
              </div>

              <div class="rev-meta-grid">
                <div class="meta-item">
                  <span class="label">规格型号:</span> {{ rev.spec || '-' }}
                </div>
                <div class="meta-item">
                  <span class="label">材质:</span> {{ rev.material_type || '-' }}
                </div>
                <div class="meta-item">
                  <span class="label">耐压等级:</span> {{ rev.pressure_rating || '-' }}
                </div>
                <div class="meta-item">
                  <span class="label">关联图文档:</span>
                  <span v-if="rev.document">{{ rev.document.doc_code }} ({{ rev.document.doc_name }})</span>
                  <span v-else>{{ rev.drawing_no || '-' }}</span>
                </div>
                <div class="meta-item">
                  <span class="label">标准成本:</span> ¥{{ Number(rev.cost_price || 0).toFixed(2) }}
                </div>
                <div class="meta-item">
                  <span class="label">ECO变更单:</span> {{ rev.change_order_no || '-' }}
                </div>
              </div>

              <div
                v-if="rev.notes"
                class="rev-notes"
              >
                <span class="label">改版说明:</span> {{ rev.notes }}
              </div>
            </el-card>
          </el-timeline-item>
        </el-timeline>
      </div>
    </el-drawer>

    <!-- 收发存库存移动凭证流水抽屉 -->
    <el-drawer
      v-model="stockDrawerVisible"
      :title="`ERP 收发存凭证台账 — [${activeStockMat?.code}] ${activeStockMat?.name}`"
      size="720px"
      destroy-on-close
    >
      <div
        v-loading="stockLoading"
        class="stock-drawer-content"
      >
        <!-- 统计面板 -->
        <div
          v-if="stockSummary"
          class="stock-stat-box"
        >
          <div class="stat-card">
            <div class="stat-label">
              当前实时库存
            </div>
            <div class="stat-val primary">
              {{ Number(stockSummary.current_stock || 0).toFixed(1) }} {{ stockSummary.unit }}
            </div>
          </div>
          <div class="stat-card">
            <div class="stat-label">
              累计入库总量
            </div>
            <div class="stat-val success">
              +{{ Number(stockSummary.total_in || 0).toFixed(1) }} {{ stockSummary.unit }}
            </div>
          </div>
          <div class="stat-card">
            <div class="stat-label">
              累计出库总量
            </div>
            <div class="stat-val danger">
              -{{ Number(stockSummary.total_out || 0).toFixed(1) }} {{ stockSummary.unit }}
            </div>
          </div>
        </div>

        <div style="margin: 14px 0; display: flex; justify-content: space-between; align-items: center;">
          <div style="font-weight: 600; color: #303133; display: flex; align-items: center; gap: 6px;">
            <el-icon><Tickets /></el-icon>
            <span>出入库凭证流水明细</span>
          </div>
          <el-button
            type="primary"
            size="small"
            @click="openPostMovementDialog"
          >
            <el-icon><Plus /></el-icon> 出入库凭证过账
          </el-button>
        </div>

        <el-table
          :data="stockSummary?.recent_movements || []"
          border
          stripe
          size="small"
          style="width: 100%;"
        >
          <el-table-column
            prop="movement_no"
            label="凭证单号"
            min-width="140"
          />
          <el-table-column
            prop="movement_type"
            label="移动类型"
            width="110"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="getMovementTag(row.movement_type)"
              >
                {{ getMovementName(row.movement_type) }}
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
              <span :style="{ color: row.quantity > 0 ? '#67c23a' : '#f56c6c', fontWeight: 'bold' }">
                {{ row.quantity > 0 ? `+${row.quantity}` : row.quantity }}
              </span>
            </template>
          </el-table-column>
          <el-table-column
            prop="after_stock"
            label="结存库存"
            width="90"
            align="right"
          >
            <template #default="{ row }">
              {{ Number(row.after_stock).toFixed(1) }}
            </template>
          </el-table-column>
          <el-table-column
            prop="source_doc_no"
            label="关联源单"
            min-width="120"
            show-overflow-tooltip
          />
          <el-table-column
            prop="operator_name"
            label="经办人"
            width="90"
            align="center"
          />
          <el-table-column
            prop="movement_time"
            label="过账时间"
            width="150"
            align="center"
          >
            <template #default="{ row }">
              {{ formatTime(row.movement_time) }}
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- 出入库过账弹窗 -->
    <el-dialog
      v-model="postMovDialogVisible"
      :title="`出入库凭证过账 — [${activeStockMat?.code}] ${activeStockMat?.name}`"
      width="500px"
      destroy-on-close
    >
      <el-form
        ref="postMovFormRef"
        :model="postMovForm"
        :rules="postMovRules"
        label-width="100px"
      >
        <el-form-item
          label="移动类型"
          prop="movement_type"
        >
          <el-select
            v-model="postMovForm.movement_type"
            style="width: 100%;"
          >
            <el-option
              label="采购入库 (IN_PURCHASE)"
              value="IN_PURCHASE"
            />
            <el-option
              label="生产工单领料出库 (OUT_WORK_ORDER)"
              value="OUT_WORK_ORDER"
            />
            <el-option
              label="产成品完工入库 (IN_FINISH_GOODS)"
              value="IN_FINISH_GOODS"
            />
            <el-option
              label="车间退料入库 (IN_RETURN)"
              value="IN_RETURN"
            />
            <el-option
              label="质检报废出库 (OUT_SCRAP)"
              value="OUT_SCRAP"
            />
            <el-option
              label="盘盈调增 (ADJUST_IN)"
              value="ADJUST_IN"
            />
            <el-option
              label="盘亏调减 (ADJUST_OUT)"
              value="ADJUST_OUT"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="变动数量"
          prop="quantity"
        >
          <el-input-number
            v-model="postMovForm.quantity"
            :min="0.1"
            :step="1"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="关联源单号">
          <el-input
            v-model="postMovForm.source_doc_no"
            placeholder="如: WO-2026-0818-01 / PO-2026-001"
          />
        </el-form-item>
        <el-form-item label="库位/仓位">
          <el-input
            v-model="postMovForm.warehouse_location"
            placeholder="如: A-01-02 立体仓"
          />
        </el-form-item>
        <el-form-item label="批次号">
          <el-input
            v-model="postMovForm.batch_no"
            placeholder="如: BAT-20260901"
          />
        </el-form-item>
        <el-form-item label="过账说明">
          <el-input
            v-model="postMovForm.notes"
            placeholder="记录收发货具体说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="postMovDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="postingMov"
          @click="submitPostMovement"
        >
          确认过账
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Management,
  Clock,
  DocumentCopy,
  CircleCheck,
  Files,
  Download,
  MagicStick,
  Share
} from '@element-plus/icons-vue'
import api from '@/api'

const materials = ref<any[]>([])
const docOptions = ref<any[]>([])
const loading = ref(false)
const saving = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const formRef = ref()

const pagination = ref({
  page: 1,
  size: 20,
  total: 0
})

const searchForm = ref({
  keyword: '',
  category: ''
})

const formData = ref<any>({
  id: null,
  code: '',
  name: '',
  category: 'LJ',
  sort_code: 30,
  unit: '件',
  status: 1,
  notes: '',
  spec: '',
  material_type: '',
  pressure_rating: '70MPa',
  drawing_no: '',
  document_id: null,
  cost_price: 0,
  safety_stock: 0,
  stock_qty: 0,
  revision: 'A',
  lifecycle_state: 'DRAFT'
})

// 编码助手向导状态
const codingHelperVisible = ref(false)
const activeHelperTab = ref('wg')
const helperWGCode = ref('')
const helperBZForm = ref({
  std_no: 'GB/T 70.1',
  spec: 'M6X10',
  suffix: '8.8'
})
const helperBZPreview = ref('GBT70.1-M6X10-8.8')
const partFamilies = ref<any[]>([])

// Where-Used BOM 反查抽屉状态
const whereUsedDrawerVisible = ref(false)
const whereUsedLoading = ref(false)
const activeWhereUsedMat = ref<any>(null)
const whereUsedList = ref<any[]>([])

const formRules = {
  code: [{ required: true, message: '请输入物料编码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入物料名称', trigger: 'blur' }],
  category: [{ required: true, message: '请选择物料类别', trigger: 'change' }]
}

// 改版 (Revise) 相关
const reviseDialogVisible = ref(false)
const revising = ref(false)
const currentReviseMat = ref<any>(null)
const reviseFormRef = ref()
const reviseForm = ref({
  new_revision: 'B',
  change_order_no: '',
  notes: '',
  spec: '',
  pressure_rating: '',
  drawing_no: '',
  document_id: null,
  cost_price: 0
})

const reviseRules = {
  new_revision: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// 版本链历史抽屉
const revisionsDrawerVisible = ref(false)
const revisionsLoading = ref(false)
const activeHistoryMat = ref<any>(null)
const historyRevisions = ref<any[]>([])

// ERP 库存流水抽屉
const stockDrawerVisible = ref(false)
const stockLoading = ref(false)
const activeStockMat = ref<any>(null)
const stockSummary = ref<any>(null)

// 出入库过账弹窗
const postMovDialogVisible = ref(false)
const postingMov = ref(false)
const postMovFormRef = ref()
const postMovForm = ref({
  movement_type: 'IN_PURCHASE',
  quantity: 1,
  source_doc_no: '',
  warehouse_location: 'A-01-01',
  batch_no: '',
  notes: ''
})

const postMovRules = {
  movement_type: [{ required: true, message: '请选择移动类型', trigger: 'change' }],
  quantity: [{ required: true, message: '请输入变动数量', trigger: 'blur' }]
}

const fetchMaterials = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/materials', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        category: searchForm.value.category || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    materials.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载物料数据失败')
  } finally {
    loading.value = false
  }
}

const fetchDocOptions = async () => {
  try {
    const res: any = await api.get('/documents/options')
    docOptions.value = res || []
  } catch (e) {
    console.error('加载图文档选项失败', e)
  }
}

const handleDocSelectChange = (docId: number) => {
  const selectedDoc = docOptions.value.find((d: any) => d.id === docId)
  if (selectedDoc && !formData.value.drawing_no) {
    formData.value.drawing_no = selectedDoc.doc_code
  }
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.category = ''
  pagination.value.page = 1
  fetchMaterials()
}

const getStateTag = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: 'success',
    DRAFT: 'warning',
    IN_REVIEW: 'primary',
    OBSOLETE: 'info'
  }
  return map[state] || 'info'
}

const getStateName = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: '已发布生效',
    DRAFT: '设计草稿',
    IN_REVIEW: '签审中',
    OBSOLETE: '已废弃'
  }
  return map[state] || state || '草稿'
}

const getCategoryTag = (cat: string) => {
  const map: Record<string, string> = {
    CP: 'danger',
    PRODUCT: 'danger',
    BJ: 'primary',
    LJ: 'success',
    SELF_MADE: 'success',
    WG: 'warning',
    PURCHASED: 'warning',
    BZ: 'info',
    OUTSOURCED: 'info'
  }
  return map[cat] || 'info'
}

const getCategoryName = (cat: string) => {
  const map: Record<string, string> = {
    CP: '成品整机',
    PRODUCT: '成品整机',
    BJ: '部件装配',
    LJ: '自制零件',
    SELF_MADE: '自制件',
    WG: '外购件',
    PURCHASED: '外购件',
    BZ: '标准紧固件',
    OUTSOURCED: '外协件'
  }
  return map[cat] || cat
}

const checkCodeInline = async () => {
  if (!formData.value.code) {
    ElMessage.warning('请先输入物料编码')
    return
  }
  try {
    const res: any = await api.post('/materials/validate-code', {
      code: formData.value.code,
      category: formData.value.category,
      item_id: formData.value.id || undefined
    })
    if (res?.is_valid) {
      ElMessage.success(res.msg || '编码可用')
    } else {
      ElMessage.error(res?.msg || '编码校验未通过')
    }
  } catch (e: any) {
    ElMessage.error('校验失败')
  }
}

const openCodingHelperDialog = async () => {
  codingHelperVisible.value = true
  fetchNextPurchasedCode()
  fetchPartFamilies()
}

const fetchNextPurchasedCode = async () => {
  try {
    const res: any = await api.get('/materials/generate-purchased-code')
    helperWGCode.value = res?.code || ''
  } catch (e) {
    console.error(e)
  }
}

const previewBZCode = async () => {
  if (helperBZForm.value.std_no && helperBZForm.value.spec && helperBZForm.value.suffix) {
    try {
      const res: any = await api.post('/materials/format-standard-code', {
        standard_no: helperBZForm.value.std_no,
        spec: helperBZForm.value.spec,
        grade_or_material: helperBZForm.value.suffix
      })
      helperBZPreview.value = res?.code || ''
    } catch (e) {
      console.error(e)
    }
  }
}

const fetchPartFamilies = async () => {
  try {
    const res: any = await api.get('/materials/part-families')
    partFamilies.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const applyCodeToForm = (code: string, category: string, spec = '', material_type = '', name = '') => {
  formData.value.code = code
  formData.value.category = category
  if (spec) formData.value.spec = spec
  if (material_type) formData.value.material_type = material_type
  if (name && !formData.value.name) formData.value.name = name
  codingHelperVisible.value = false
  if (!dialogVisible.value) {
    isEdit.value = false
    dialogVisible.value = true
  }
}

const openWhereUsedDrawer = async (row: any) => {
  activeWhereUsedMat.value = row
  whereUsedDrawerVisible.value = true
  whereUsedLoading.value = true
  try {
    const res: any = await api.get(`/materials/${row.id}/where-used`)
    whereUsedList.value = res?.usages || []
  } catch (e) {
    ElMessage.error('加载 BOM 使用清单失败')
  } finally {
    whereUsedLoading.value = false
  }
}

const getMovementTag = (type: string) => {
  if (type.startsWith('IN_') || type === 'ADJUST_IN' || type === 'INITIAL_STOCK') return 'success'
  return 'danger'
}

const getMovementName = (type: string) => {
  const map: Record<string, string> = {
    IN_PURCHASE: '采购入库',
    OUT_WORK_ORDER: '工单领料',
    IN_FINISH_GOODS: '完工入库',
    IN_RETURN: '退料入库',
    OUT_SCRAP: '报废出库',
    ADJUST_IN: '盘盈调增',
    ADJUST_OUT: '盘亏调减',
    INITIAL_STOCK: '期初建账'
  }
  return map[type] || type
}

const formatTime = (timeStr: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
}

const handleCategoryChange = (cat: string) => {
  if (!isEdit.value) {
    const defaultSortMap: Record<string, number> = {
      CP: 10,
      BJ: 20,
      LJ: 30,
      BZ: 40,
      WG: 50
    }
    if (defaultSortMap[cat]) {
      formData.value.sort_code = defaultSortMap[cat]
    }
  }
}

const openAddDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    code: '',
    name: '',
    category: 'LJ',
    sort_code: 30,
    unit: '件',
    status: 1,
    notes: '',
    spec: '',
    material_type: '',
    pressure_rating: '70MPa',
    drawing_no: '',
    document_id: null,
    cost_price: 0,
    safety_stock: 0,
    stock_qty: 0,
    revision: 'A',
    lifecycle_state: 'DRAFT'
  }
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  formData.value = { ...row }
  dialogVisible.value = true
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (valid) {
      saving.value = true
      try {
        if (isEdit.value) {
          // 编辑时移除非法直接写 stock_qty
          const updatePayload = { ...formData.value }
          delete updatePayload.stock_qty
          await api.put(`/materials/${formData.value.id}`, updatePayload)
          ElMessage.success('物料主档及当前版本更新成功')
        } else {
          await api.post('/materials', formData.value)
          ElMessage.success('新增物料主档成功 (期初库存已自动生成建账凭证)')
        }
        dialogVisible.value = false
        fetchMaterials()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        saving.value = false
      }
    }
  })
}

// 快速发布版本
const handleQuickRelease = (row: any) => {
  ElMessageBox.confirm(
    `确认发布物料 [${row.code}] 的当前版本 [Rev ${row.revision || 'A'}] 吗？\n发布后该工程设计版本将物理锁定不可原地修改！`,
    '发布版本确认 (Freeze on Release)',
    {
      confirmButtonText: '确定发布生效',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      const revId = row.current_revision_id || (row.current_revision && row.current_revision.id)
      if (!revId) {
        ElMessage.error('无法定位版本ID')
        return
      }
      await api.post(`/materials/${row.id}/revisions/${revId}/release`, {})
      ElMessage.success(`版本 [Rev ${row.revision || 'A'}] 已成功发布生效并锁定！`)
      fetchMaterials()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    }
  })
}

// 打开改版弹窗
const openReviseDialog = (row: any) => {
  currentReviseMat.value = row
  const currRev = row.revision || 'A'
  let nextRev = 'B'
  if (currRev.length === 1 && currRev >= 'A' && currRev < 'Z') {
    nextRev = String.fromCharCode(currRev.charCodeAt(0) + 1)
  } else {
    nextRev = `${currRev}.1`
  }

  reviseForm.value = {
    new_revision: nextRev,
    change_order_no: `ECO-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`,
    notes: `基于版本 Rev ${currRev} 派生新版本`,
    spec: row.spec || '',
    pressure_rating: row.pressure_rating || '',
    drawing_no: row.drawing_no || '',
    document_id: row.document_id || null,
    cost_price: row.cost_price || 0
  }
  reviseDialogVisible.value = true
}

const submitRevise = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentReviseMat.value) {
      revising.value = true
      try {
        await api.post(`/materials/${currentReviseMat.value.id}/revise`, reviseForm.value)
        ElMessage.success(`成功派生新版本 [Rev ${reviseForm.value.new_revision}]！`)
        reviseDialogVisible.value = false
        fetchMaterials()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '改版派生失败')
      } finally {
        revising.value = false
      }
    }
  })
}

// 打开版本链抽屉
const openRevisionsDrawer = async (row: any) => {
  activeHistoryMat.value = row
  revisionsDrawerVisible.value = true
  revisionsLoading.value = true
  try {
    const res: any = await api.get(`/materials/${row.id}/revisions`)
    historyRevisions.value = res || []
  } catch (e) {
    ElMessage.error('加载版本链失败')
  } finally {
    revisionsLoading.value = false
  }
}

const handleReleaseFromDrawer = async (rev: any) => {
  try {
    await api.post(`/materials/${activeHistoryMat.value.id}/revisions/${rev.id}/release`, {})
    ElMessage.success(`版本 [Rev ${rev.revision}] 已成功发布生效！`)
    openRevisionsDrawer(activeHistoryMat.value)
    fetchMaterials()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '发布失败')
  }
}

// 打开 ERP 收发存库存流水抽屉
const openStockMovementDrawer = async (row: any) => {
  activeStockMat.value = row
  stockDrawerVisible.value = true
  stockLoading.value = true
  try {
    const res: any = await api.get(`/stock-movements/material/${row.id}/summary`)
    stockSummary.value = res
  } catch (e) {
    ElMessage.error('加载库存流水台账失败')
  } finally {
    stockLoading.value = false
  }
}

// 打开出入库过账弹窗
const openPostMovementDialog = () => {
  postMovForm.value = {
    movement_type: 'IN_PURCHASE',
    quantity: 1,
    source_doc_no: '',
    warehouse_location: 'A-01-01',
    batch_no: '',
    notes: ''
  }
  postMovDialogVisible.value = true
}

const submitPostMovement = async () => {
  if (!postMovFormRef.value) return
  await postMovFormRef.value.validate(async (valid: boolean) => {
    if (valid && activeStockMat.value) {
      postingMov.value = true
      try {
        await api.post('/stock-movements', {
          material_id: activeStockMat.value.id,
          movement_type: postMovForm.value.movement_type,
          quantity: postMovForm.value.quantity,
          source_doc_no: postMovForm.value.source_doc_no,
          warehouse_location: postMovForm.value.warehouse_location,
          batch_no: postMovForm.value.batch_no,
          notes: postMovForm.value.notes
        })
        ElMessage.success('出入库凭证过账成功，库存已更新！')
        postMovDialogVisible.value = false
        openStockMovementDrawer(activeStockMat.value)
        fetchMaterials()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '过账失败')
      } finally {
        postingMov.value = false
      }
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要软删除物料 "${row.name} (${row.code})" 及其全部历史版本吗？`, '删除提示', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/materials/${row.id}`)
      ElMessage.success('删除成功')
      fetchMaterials()
    } catch (e: any) {
      ElMessage.error('删除失败: ' + (e.response?.data?.detail || e.message))
    }
  })
}

onMounted(() => {
  fetchMaterials()
  fetchDocOptions()
})
</script>

<style scoped>
.material-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.search-card {
  border-radius: 8px;
}

.search-form {
  margin-bottom: -18px;
}

.table-card {
  border-radius: 8px;
}

.table-header-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  color: #303133;
}

.doc-badge-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}

.download-mini-icon {
  color: #409eff;
  display: inline-flex;
  align-items: center;
  font-size: 14px;
}

.download-mini-icon:hover {
  color: #66b1ff;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.revisions-drawer-content {
  padding: 0 10px;
}

.rev-card {
  border-radius: 8px;
  margin-bottom: 8px;
}

.rev-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

.rev-title {
  display: flex;
  align-items: center;
}

.rev-meta-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  font-size: 13px;
  color: #606266;
}

.meta-item .label {
  color: #909399;
  font-weight: 500;
  margin-right: 4px;
}

.rev-notes {
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px dashed #ebeef5;
  font-size: 13px;
  color: #606266;
}

.rev-notes .label {
  color: #909399;
  font-weight: 500;
  margin-right: 4px;
}

.stock-drawer-content {
  padding: 0 10px;
}

.stock-stat-box {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.stat-card {
  background-color: #f8f9fb;
  border-radius: 6px;
  padding: 12px 14px;
  border: 1px solid #ebeef5;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-bottom: 6px;
}

.stat-val {
  font-size: 18px;
  font-weight: bold;
}

.stat-val.primary {
  color: #409eff;
}

.stat-val.success {
  color: #67c23a;
}

.stat-val.danger {
  color: #f56c6c;
}
</style>