<template>
  <div class="document-page">
    <!-- 图纸三大阶段多维视界 Tab -->
    <div class="stage-nav-bar">
      <el-radio-group
        v-model="currentStageTab"
        size="large"
        @change="handleStageTabChange"
      >
        <el-radio-button label="ALL">
          <el-icon style="margin-right: 4px;">
            <Files />
          </el-icon> 全部图库
        </el-radio-button>
        <el-radio-button label="STANDARD">
          <span style="font-weight: 600;">📐 定型图库 (成熟量产)</span>
        </el-radio-button>
        <el-radio-button label="TEMPORARY">
          <span style="font-weight: 600;">📦 临时非标图库 (按单定制)</span>
        </el-radio-button>
        <el-radio-button label="PROTOTYPE">
          <span style="font-weight: 600;">🔬 试制图库 (研发样机)</span>
        </el-radio-button>
      </el-radio-group>
    </div>

    <!-- 阶段业务规则指引提示条 -->
    <el-alert
      v-if="currentStageTab === 'TEMPORARY'"
      title="临时非标图管理规则：按单定制图纸在项目执行期间生效；产品交付结项后应执行【封存休眠】以防车间混淆投料。未来同类非标再订货时，可【唤醒再启用】或【以图改图派生新临时图】。"
      type="warning"
      show-icon
      :closable="false"
      style="margin-bottom: 12px;"
    />
    <el-alert
      v-if="currentStageTab === 'PROTOTYPE'"
      title="研发试制样机图管理规则：试制图纸用于试验件试制与打压检验，非批量量产受控。样机经水压/气密试验验证合格后，技术主管点击【申请转定型】正式发布为量产定型图。"
      type="error"
      show-icon
      :closable="false"
      style="margin-bottom: 12px;"
    />

    <el-card
      shadow="never"
      class="search-card"
    >
      <el-form
        :inline="true"
        class="search-form"
      >
        <el-form-item label="关键字">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索编码、名称、图号、文件名、编制人"
            clearable
            style="width: 200px;"
            @keyup.enter="fetchDocuments"
          />
        </el-form-item>

        <!-- 临时非标专属过滤 -->
        <el-form-item
          v-if="currentStageTab === 'TEMPORARY' || currentStageTab === 'ALL'"
          label="临时图状态"
        >
          <el-select
            v-model="searchForm.temp_status"
            placeholder="全部状态"
            clearable
            style="width: 140px;"
            @change="fetchDocuments"
          >
            <el-option
              label="🟢 执行生效中"
              value="ACTIVE"
            />
            <el-option
              label="💤 交付已封存"
              value="SHELVED"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          v-if="currentStageTab === 'TEMPORARY' || currentStageTab === 'ALL'"
          label="非标作业号"
        >
          <el-input
            v-model="searchForm.project_no"
            placeholder="如: T26012 或 P26012"
            clearable
            style="width: 170px;"
            @keyup.enter="fetchDocuments"
          />
        </el-form-item>

        <el-form-item label="文档类型">
          <el-select
            v-model="searchForm.doc_type"
            placeholder="全部类型"
            clearable
            style="width: 150px;"
          >
            <el-option
              label="二维工程图 (2D_CAD)"
              value="2D_CAD"
            />
            <el-option
              label="三维数模 (3D_MODEL)"
              value="3D_MODEL"
            />
            <el-option
              label="技术规范书 (TECH_SPEC)"
              value="TECH_SPEC"
            />
            <el-option
              label="压力试验报告 (TEST_REPORT)"
              value="TEST_REPORT"
            />
            <el-option
              label="工艺规程卡 (PROCESS_CARD)"
              value="PROCESS_CARD"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="密级受控">
          <el-select
            v-model="searchForm.security_level"
            placeholder="全部密级"
            clearable
            style="width: 130px;"
          >
            <el-option
              label="内部公开 (PUBLIC)"
              value="PUBLIC"
            />
            <el-option
              label="内部受控 (INTERNAL)"
              value="INTERNAL"
            />
            <el-option
              label="核心商密 (CONFIDENTIAL)"
              value="CONFIDENTIAL"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            @click="fetchDocuments"
          >
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button
            v-permission="['plm:doc:create']"
            type="success"
            @click="openAddDialog"
          >
            <el-icon><Plus /></el-icon> 新建图纸主档
          </el-button>
          <el-button
            type="warning"
            plain
            @click="openTechDistributeDialog()"
          >
            <el-icon><Promotion /></el-icon> 成套资料受控发放
          </el-button>
          <el-button
            type="info"
            plain
            @click="openDistHistoryDrawer()"
          >
            <el-icon><List /></el-icon> 受控发放台账
          </el-button>
          <el-button
            v-permission="['plm:doc:borrow']"
            type="info"
            plain
            @click="openBorrowDrawer()"
          >
            <el-icon><List /></el-icon> 借阅台账
          </el-button>
          <el-button
            type="info"
            plain
            @click="helpDialogVisible = true"
          >
            <el-icon><QuestionFilled /></el-icon> 操作指南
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
            <el-icon><Files /></el-icon>
            <span>图文档对象管理</span>
            <el-button
              link
              type="info"
              size="small"
              title="打开图文档操作指南"
              @click="helpDialogVisible = true"
            >
              <el-icon><QuestionFilled /></el-icon> 帮助
            </el-button>
          </div>
          <el-tag
            type="info"
            effect="plain"
          >
            CAD入库规范校验 · 伴生PDF轻量预览 · 会签工作流直连 · 版本发布锁定
          </el-tag>
        </div>
      </template>

      <!-- 手机端卡片列表（≤768px 时替代宽表） -->
      <div
        v-if="isMobile"
        v-loading="loading"
        class="mobile-doc-list"
      >
        <div
          v-for="doc in documents"
          :key="doc.id"
          class="mobile-doc-card"
        >
          <div class="mdc-head">
            <span class="mdc-code">{{ doc.doc_code }}</span>
            <el-tag
              :type="getStateTag(doc.lifecycle_state)"
              effect="light"
              size="small"
            >
              {{ getStateName(doc.lifecycle_state) }}
            </el-tag>
          </div>
          <div class="mdc-name">
            {{ doc.doc_name }}
          </div>
          <div class="mdc-meta">
            <el-tag
              v-if="doc.drawing_stage === 'STANDARD'"
              type="primary"
              effect="light"
              size="small"
            >
              📐 定型图
            </el-tag>
            <el-tag
              v-else-if="doc.drawing_stage === 'TEMPORARY'"
              type="warning"
              effect="light"
              size="small"
            >
              📦 临时非标
            </el-tag>
            <el-tag
              v-else-if="doc.drawing_stage === 'PROTOTYPE'"
              type="danger"
              effect="light"
              size="small"
            >
              🔬 试制样机
            </el-tag>
            <el-tag
              effect="dark"
              type="primary"
              size="small"
            >
              Rev {{ doc.revision || 'A' }}
            </el-tag>
            <span
              v-if="doc.project_no"
              class="mdc-proj"
            >{{ doc.project_no }}</span>
          </div>
          <div
            v-if="doc.file_name"
            class="mdc-file"
          >
            📎 {{ doc.file_name }}
            <el-tag
              v-if="isIframePreviewable(doc.preview_url)"
              size="small"
              type="success"
              effect="plain"
            >
              PDF已就绪
            </el-tag>
          </div>
          <div class="mdc-time">
            {{ formatTime(doc.effective_date || doc.updated_at || doc.created_at) }}
          </div>
          <div class="mdc-actions">
            <el-button
              size="small"
              type="primary"
              @click="openPreviewDialog(doc)"
            >
              查图
            </el-button>
            <el-button
              v-if="doc.lifecycle_state === 'DRAFT'"
              v-permission="['plm:doc:approve']"
              size="small"
              type="warning"
              @click="openApprovalDialog(doc)"
            >
              送审
            </el-button>
            <el-button
              v-if="doc.lifecycle_state === 'IN_REVIEW'"
              size="small"
              type="warning"
              @click="openApprovalDialog(doc)"
            >
              审批流
            </el-button>
            <el-button
              v-if="doc.lifecycle_state === 'RELEASED'"
              v-permission="['plm:doc:revise']"
              size="small"
              type="warning"
              @click="openReviseDialog(doc)"
            >
              改版
            </el-button>
            <el-button
              v-if="doc.lifecycle_state === 'RELEASED'"
              size="small"
              type="success"
              @click="openDistributeDialog(doc)"
            >
              发放
            </el-button>
            <el-button
              v-if="doc.lifecycle_state === 'RELEASED'"
              v-permission="['plm:doc:borrow']"
              size="small"
              type="info"
              @click="openBorrowDialog(doc)"
            >
              借阅
            </el-button>
            <el-button
              size="small"
              type="info"
              @click="openRevisionsDrawer(doc)"
            >
              版本链
            </el-button>
            <el-button
              v-if="doc.drawing_stage === 'PROTOTYPE'"
              v-permission="['plm:doc:edit']"
              size="small"
              type="danger"
              @click="openPromoteDialog(doc)"
            >
              转定型
            </el-button>
          </div>
          <div
            v-if="doc.drawing_stage === 'TEMPORARY'"
            class="mdc-actions"
          >
            <el-button
              v-if="doc.temp_status === 'ACTIVE'"
              v-permission="['plm:doc:edit']"
              size="small"
              @click="handleShelve(doc)"
            >
              封存
            </el-button>
            <el-button
              v-else-if="doc.temp_status === 'SHELVED'"
              v-permission="['plm:doc:edit']"
              size="small"
              type="success"
              @click="openReactivateDialog(doc)"
            >
              唤醒
            </el-button>
            <el-button
              v-permission="['plm:doc:create']"
              size="small"
              type="primary"
              @click="openCloneDialog(doc)"
            >
              派生
            </el-button>
          </div>
        </div>
        <el-empty
          v-if="documents.length === 0"
          description="暂无图文档"
        />
      </div>
      <el-table
        v-else
        v-loading="loading"
        :data="documents"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="doc_code"
          label="图文档编码"
          min-width="160"
          sortable
        >
          <template #default="{ row }">
            <span style="font-weight: 600; color: #409eff;">{{ row.doc_code }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="doc_name"
          label="图纸 / 文档名称"
          min-width="190"
          show-overflow-tooltip
        />
        <el-table-column
          label="图样阶段 / 状态"
          width="155"
          align="center"
        >
          <template #default="{ row }">
            <div style="display: flex; flex-direction: column; align-items: center; gap: 4px;">
              <el-tag
                v-if="row.drawing_stage === 'STANDARD'"
                type="primary"
                effect="light"
                size="small"
              >
                📐 定型图 (量产)
              </el-tag>
              <el-tag
                v-else-if="row.drawing_stage === 'TEMPORARY'"
                type="warning"
                effect="light"
                size="small"
              >
                📦 临时非标
              </el-tag>
              <el-tag
                v-else-if="row.drawing_stage === 'PROTOTYPE'"
                type="danger"
                effect="light"
                size="small"
              >
                🔬 试制样机
              </el-tag>
              <el-tag
                v-else
                type="info"
                size="small"
              >
                {{ row.drawing_stage || '定型图' }}
              </el-tag>

              <!-- 临时非标独有休眠/生效标记 -->
              <template v-if="row.drawing_stage === 'TEMPORARY'">
                <el-tag
                  v-if="row.temp_status === 'SHELVED'"
                  type="info"
                  effect="dark"
                  size="small"
                >
                  💤 交付已封存
                </el-tag>
                <el-tag
                  v-else
                  type="success"
                  effect="plain"
                  size="small"
                >
                  🟢 执行生效中
                </el-tag>
              </template>
            </div>
          </template>
        </el-table-column>
        <el-table-column
          label="非标作业号 / 客户"
          min-width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div v-if="row.project_no || row.customer_name">
              <div style="font-weight: 600; color: #303133;">
                <el-tag
                  v-if="row.project_no"
                  size="small"
                  type="warning"
                  effect="plain"
                  style="font-family: monospace; font-weight: 700; margin-bottom: 2px;"
                >
                  {{ row.project_no }}
                </el-tag>
                <span v-else>-</span>
              </div>
              <div style="font-size: 12px; color: #909399;">
                {{ row.customer_name || '非标定制' }}
              </div>
            </div>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="revision"
          label="工程版本"
          width="90"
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
          prop="cad_software"
          label="CAD工具"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getCADTagType(row.cad_software)"
              effect="plain"
              size="small"
            >
              {{ row.cad_software || 'CAXA' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="lifecycle_state"
          label="状态"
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
          prop="security_level"
          label="密级"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getSecurityTag(row.security_level)"
              effect="dark"
              size="small"
            >
              {{ getSecurityName(row.security_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="file_name"
          label="源文件与轻量预览"
          min-width="200"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <div
              v-if="row.file_path"
              class="file-link-box"
            >
              <el-icon color="#409eff">
                <Paperclip />
              </el-icon>
              <a
                href="javascript:void(0)"
                class="file-link"
                title="点击在线查阅图纸"
                @click="openPreviewDialog(row)"
              >
                {{ row.file_name || 'CAD源文件' }}
              </a>
              <span
                v-if="row.file_size"
                style="font-size: 11px; color: #909399; margin-left: 4px;"
              >
                ({{ formatFileSize(row.file_size) }})
              </span>
              <el-tooltip
                v-if="isIframePreviewable(row.preview_url)"
                content="轻量化伴生 PDF 预览件已就绪，点击在线高清查图"
                placement="top"
              >
                <el-tag
                  size="small"
                  type="success"
                  effect="plain"
                  style="margin-left: 6px; cursor: pointer;"
                  @click="openPreviewDialog(row)"
                >
                  <el-icon style="vertical-align: middle; margin-right: 2px;">
                    <View />
                  </el-icon>
                  PDF已就绪
                </el-tag>
              </el-tooltip>
              <el-tooltip
                content="安全下载原始 CAD / 物理文件到本地"
                placement="top"
              >
                <el-button
                  link
                  type="primary"
                  size="small"
                  style="margin-left: 6px;"
                  @click.stop="handleDownload(row)"
                >
                  <el-icon><Download /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
            <span
              v-else
              style="color: #c0c4cc;"
            >未挂载物理文件</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="created_at"
          label="生效/更新时间"
          width="155"
          align="center"
        >
          <template #default="{ row }">
            {{ formatTime(row.effective_date || row.updated_at || row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="495"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <!-- 3D 数字样机在线视界 -->
            <el-button
              v-if="row.companion_3d_url || row.doc_type === '3D_MODEL' || is3DFormat(row.file_ext)"
              link
              type="success"
              size="small"
              @click="openThreeDViewer(row)"
            >
              <el-icon><Box /></el-icon> 3D 视界
            </el-button>

            <!-- 在线查图预览 -->
            <el-button
              link
              type="primary"
              size="small"
              @click="openPreviewDialog(row)"
            >
              <el-icon><View /></el-icon> 查图
            </el-button>

            <!-- 临时非标专属：封存休眠 (生效中) / 唤醒再启用 (已封存) / 派生新图 -->
            <template v-if="row.drawing_stage === 'TEMPORARY'">
              <el-button
                v-if="row.temp_status === 'ACTIVE'"
                v-permission="['plm:doc:edit']"
                link
                type="info"
                size="small"
                @click="handleShelve(row)"
              >
                <el-icon><FolderRemove /></el-icon> 封存
              </el-button>
              <el-button
                v-else-if="row.temp_status === 'SHELVED'"
                v-permission="['plm:doc:edit']"
                link
                type="success"
                size="small"
                @click="openReactivateDialog(row)"
              >
                <el-icon><RefreshRight /></el-icon> 唤醒
              </el-button>
              <el-button
                v-permission="['plm:doc:create']"
                link
                type="primary"
                size="small"
                @click="openCloneDialog(row)"
              >
                <el-icon><DocumentCopy /></el-icon> 派生
              </el-button>
              <el-button
                link
                type="warning"
                size="small"
                title="非标作业成本核算：将此图纸零部件或成台进主物料档案库建档"
                @click="openCreateMaterialDialog(row)"
              >
                <el-icon><Tickets /></el-icon> 进主物料
              </el-button>
            </template>

            <!-- 试制图纸专属：申请转定型 -->
            <el-button
              v-else-if="row.drawing_stage === 'PROTOTYPE'"
              v-permission="['plm:doc:edit']"
              link
              type="danger"
              size="small"
              @click="openPromoteDialog(row)"
            >
              <el-icon><CircleCheck /></el-icon> 转定型
            </el-button>

            <!-- 送审 (仅草稿状态) -->
            <el-button
              v-if="row.lifecycle_state === 'DRAFT'"
              v-permission="['plm:doc:approve']"
              link
              type="warning"
              size="small"
              @click="openApprovalDialog(row)"
            >
              <el-icon><Position /></el-icon> 送审
            </el-button>

            <!-- 签审中进度看板 -->
            <el-button
              v-else-if="row.lifecycle_state === 'IN_REVIEW'"
              link
              type="warning"
              size="small"
              @click="openApprovalDialog(row)"
            >
              <el-icon><Loading /></el-icon> 审批流
            </el-button>

            <!-- 改版 (仅已发布状态) -->
            <el-button
              v-else-if="row.lifecycle_state === 'RELEASED'"
              v-permission="['plm:doc:revise']"
              link
              type="warning"
              size="small"
              @click="openReviseDialog(row)"
            >
              <el-icon><DocumentCopy /></el-icon> 改版
            </el-button>

            <!-- 受控发放 (已发布状态) -->
            <el-button
              v-if="row.lifecycle_state === 'RELEASED'"
              link
              type="success"
              size="small"
              @click="openDistributeDialog(row)"
            >
              <el-icon><Share /></el-icon> 发放
            </el-button>

            <!-- 审批流与流转历程 (已发布状态) -->
            <el-button
              v-if="row.lifecycle_state === 'RELEASED'"
              link
              type="primary"
              size="small"
              @click="openApprovalDialog(row)"
            >
              <el-icon><Tickets /></el-icon> 流程
            </el-button>

            <!-- 版本链流水 -->
            <el-button
              link
              type="info"
              size="small"
              @click="openRevisionsDrawer(row)"
            >
              <el-icon><Clock /></el-icon> 版本链
            </el-button>

            <el-dropdown
              trigger="click"
              style="margin-left: 8px;"
            >
              <el-button
                link
                type="primary"
                size="small"
              >
                更多 <el-icon><ArrowDown /></el-icon>
              </el-button>
              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item
                    v-permission="['plm:doc:edit']"
                    @click="openEditDialog(row)"
                  >
                    编辑主档信息
                  </el-dropdown-item>
                  <el-dropdown-item
                    v-if="row.lifecycle_state === 'DRAFT'"
                    v-permission="['plm:doc:release']"
                    @click="handleQuickRelease(row)"
                  >
                    跳过审批直接发布
                  </el-dropdown-item>
                  <el-dropdown-item
                    v-if="row.lifecycle_state === 'RELEASED'"
                    v-permission="['plm:doc:borrow']"
                    @click="openBorrowDialog(row)"
                  >
                    申请借阅
                  </el-dropdown-item>
                  <el-dropdown-item
                    @click="openCompareDialog(row)"
                  >
                    <el-icon><CopyDocument /></el-icon> 版本并排比对 (Diff)
                  </el-dropdown-item>
                  <el-dropdown-item
                    @click="openAssemblyDrawer(row)"
                  >
                    <el-icon><Connection /></el-icon> 装配透视与BOM联动
                  </el-dropdown-item>
                  <el-dropdown-item
                    v-permission="['plm:doc:delete']"
                    divided
                    style="color: #f56c6c;"
                    @click="handleDelete(row)"
                  >
                    删除图文档
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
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
          @current-change="fetchDocuments"
          @size-change="fetchDocuments"
        />
      </div>
    </el-card>

    <!-- 新建/编辑图文档弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? `编辑图文档主档 [${formData.doc_code}]` : '新建图文档主档与首版入库'"
      width="680px"
      destroy-on-close
    >
      <el-alert
        v-if="!isEdit"
        title="二期 CAD 入库规范：图纸物理文件名需严格与零部件代号对齐（如 JT75.1-1.exb），禁止在文件名中包含 _RevA、-V1 等版次号。支持 CAD 源文件与同名轻量化 PDF 预览文件成对归档。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <el-alert
        v-if="isEdit && formData.lifecycle_state === 'RELEASED'"
        title="当前图文档版本已发布生效并锁定：物理文件与工程属性禁止原地修改。若需升级图纸文件，请使用【改版】派生新版本！"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="115px"
      >
        <el-divider content-position="left">
          图文档基础信息
        </el-divider>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="文档编码"
              prop="doc_code"
            >
              <el-input
                v-model="formData.doc_code"
                placeholder="如: JT75.1-1 或 DOC-2026-001"
                :disabled="isEdit"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="图文档名称"
              prop="doc_name"
            >
              <el-input
                v-model="formData.doc_name"
                placeholder="如: 机身75零件二维工程图"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="图样分类阶段"
              prop="drawing_stage"
            >
              <el-select
                v-model="formData.drawing_stage"
                placeholder="请选择图样分类"
                style="width: 100%;"
                :disabled="isEdit"
              >
                <el-option
                  label="📐 定型图纸 (成熟量产)"
                  value="STANDARD"
                />
                <el-option
                  label="📦 临时图纸 (非标订货)"
                  value="TEMPORARY"
                />
                <el-option
                  label="🔬 试制图纸 (研发样机)"
                  value="PROTOTYPE"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="密级受控"
              prop="security_level"
            >
              <el-select
                v-model="formData.security_level"
                placeholder="请选择"
                style="width: 100%;"
              >
                <el-option
                  label="内部公开 (PUBLIC)"
                  value="PUBLIC"
                />
                <el-option
                  label="内部受控 (INTERNAL)"
                  value="INTERNAL"
                />
                <el-option
                  label="核心商密 (CONFIDENTIAL)"
                  value="CONFIDENTIAL"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <!-- 临时非标图专属关联非标作业号与客户信息 -->
        <el-row
          v-if="formData.drawing_stage === 'TEMPORARY'"
          :gutter="16"
        >
          <el-col :span="12">
            <el-form-item
              label="非标作业号"
              prop="project_no"
            >
              <el-input
                v-model="formData.project_no"
                placeholder="如: T26012(整机) 或 P26012(配件)"
                clearable
                @input="formData.project_no = (formData.project_no || '').toUpperCase()"
              >
                <template #append>
                  <el-dropdown @command="handleQuickGenProjectNo">
                    <el-button type="primary">
                      生成 <el-icon><ArrowDown /></el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item command="MACHINE">
                          特殊整机 (T26...)
                        </el-dropdown-item>
                        <el-dropdown-item command="PART">
                          特殊配件 (P26...)
                        </el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </template>
              </el-input>
              <div style="font-size: 11px; color: #909399; margin-top: 2px;">
                规则：(T|P) + 年份 + 三位流水（T-整机，P-配件，如 T26012、P26012）
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="订货客户名称"
              prop="customer_name"
            >
              <el-input
                v-model="formData.customer_name"
                placeholder="如: 航天某动力研究所"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="CAD设计软件"
              prop="cad_software"
            >
              <el-select
                v-model="formData.cad_software"
                placeholder="选择软件"
                style="width: 100%;"
              >
                <el-option
                  label="CAXA 电子图板 (.exb)"
                  value="CAXA"
                />
                <el-option
                  label="SolidWorks 三维 (.sldprt/.sldasm)"
                  value="SOLIDWORKS"
                />
                <el-option
                  label="AutoCAD 格式 (.dwg/.dxf)"
                  value="AUTOCAD"
                />
                <el-option
                  label="通用轻量化 PDF (.pdf)"
                  value="PDF"
                />
                <el-option
                  label="其他技术文档"
                  value="OTHER"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              label="文档技术类型"
              prop="doc_type"
            >
              <el-select
                v-model="formData.doc_type"
                placeholder="选择类型"
                style="width: 100%;"
              >
                <el-option
                  label="二维工程图 (2D_CAD)"
                  value="2D_CAD"
                />
                <el-option
                  label="三维数模 (3D_MODEL)"
                  value="3D_MODEL"
                />
                <el-option
                  label="技术规范书 (TECH_SPEC)"
                  value="TECH_SPEC"
                />
                <el-option
                  label="压力试验报告 (TEST_REPORT)"
                  value="TEST_REPORT"
                />
                <el-option
                  label="工艺规程卡 (PROCESS_CARD)"
                  value="PROCESS_CARD"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider content-position="left">
          {{ isEdit ? `版本与挂载文件 (Rev ${formData.revision || 'A'})` : '首发版本图纸成对上传 (自动创建 Rev A)' }}
        </el-divider>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="CAD实体源文件">
              <el-upload
                class="compact-uploader"
                drag
                action="/api/v1/documents/upload"
                :headers="uploadHeaders"
                :show-file-list="false"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
                :on-success="handleUploadSuccess"
                :on-error="handleUploadError"
              >
                <el-icon class="el-icon--upload">
                  <UploadFilled />
                </el-icon>
                <div class="el-upload__text">
                  拖拽 <em>CAD源文件</em> 到此处<br>
                  <small style="color: #909399;">.exb, .dwg, .sldprt, .step, .x_t, .stl</small>
                </div>
              </el-upload>
              <div
                v-if="formData.file_name"
                class="uploaded-badge"
              >
                <el-tag
                  type="primary"
                  size="default"
                >
                  {{ formData.file_name }} ({{ formatFileSize(formData.file_size) }})
                </el-tag>
              </div>
            </el-form-item>
          </el-col>

          <el-col :span="12">
            <el-form-item label="伴生PDF预览件">
              <el-upload
                class="compact-uploader"
                drag
                action="/api/v1/documents/upload"
                :headers="uploadHeaders"
                :show-file-list="false"
                :disabled="isEdit && formData.lifecycle_state === 'RELEASED'"
                :on-success="handlePreviewUploadSuccess"
                :on-error="handleUploadError"
              >
                <el-icon
                  class="el-icon--upload"
                  style="color: #67c23a;"
                >
                  <View />
                </el-icon>
                <div class="el-upload__text">
                  拖拽 <em>导出的PDF预览件</em><br>
                  <small style="color: #67c23a;">用于免插件高清在线查图</small>
                </div>
              </el-upload>
              <div
                v-if="isIframePreviewable(formData.preview_url)"
                class="uploaded-badge"
              >
                <el-tag
                  type="success"
                  size="default"
                >
                  已关联在线预览件
                </el-tag>
              </div>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          v-if="formData.file_hash"
          label="SHA256哈希"
        >
          <span style="font-family: monospace; font-size: 12px; color: #909399;">{{ formData.file_hash }}</span>
        </el-form-item>

        <el-form-item
          label="改版/编制说明"
          prop="notes"
        >
          <el-input
            v-model="formData.notes"
            type="textarea"
            placeholder="记录图文档技术说明与版本编制要求"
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

    <!-- 图文档在线查图看板弹窗 -->
    <el-dialog
      v-model="previewDialogVisible"
      :title="`图纸在线查阅 — [${currentPreviewDoc?.doc_code}] ${currentPreviewDoc?.doc_name} (Rev ${currentPreviewDoc?.revision})`"
      :fullscreen="isPreviewFullscreen"
      :width="isPreviewFullscreen ? '100%' : '88%'"
      :top="isPreviewFullscreen ? '0' : '3vh'"
      destroy-on-close
      class="drawing-preview-dialog"
    >
      <div class="preview-toolbar">
        <div class="info-meta">
          <el-tag type="primary">
            Rev {{ currentPreviewDoc?.revision }}
          </el-tag>
          <el-tag
            :type="getStateTag(currentPreviewDoc?.lifecycle_state)"
            style="margin-left: 6px;"
          >
            {{ getStateName(currentPreviewDoc?.lifecycle_state) }}
          </el-tag>
          <el-tag
            v-if="currentPreviewDoc?.project_no"
            type="warning"
            effect="plain"
            style="margin-left: 8px; font-weight: 700; font-family: monospace;"
          >
            非标作业号: {{ currentPreviewDoc.project_no }}
          </el-tag>
          <el-tag
            v-if="currentPreviewDoc?.customer_name"
            type="info"
            effect="plain"
            style="margin-left: 6px;"
          >
            客户: {{ currentPreviewDoc.customer_name }}
          </el-tag>
          <el-tag
            v-if="currentPreviewDoc?.change_order_no"
            type="warning"
            effect="dark"
            style="margin-left: 8px; font-weight: 700;"
          >
            更改文件号: {{ currentPreviewDoc.change_order_no }}
          </el-tag>
          <span style="margin-left: 12px; color: #606266; font-size: 13px;">
            图纸文件: <strong>{{ currentPreviewDoc?.file_name || '未上传' }}</strong>
          </span>
          <span
            v-if="currentPreviewDoc?.file_hash"
            style="margin-left: 12px; color: #909399; font-size: 11px;"
          >
            SHA256: {{ currentPreviewDoc.file_hash.substring(0, 16) }}...
          </span>
        </div>
        <div class="actions">
          <!-- 一键全屏切换 -->
          <el-button
            size="small"
            :type="isPreviewFullscreen ? 'warning' : 'primary'"
            @click="togglePreviewFullscreen"
          >
            <el-icon>
              <ScaleToOriginal v-if="isPreviewFullscreen" />
              <FullScreen v-else />
            </el-icon>
            {{ isPreviewFullscreen ? '还原窗口' : '全屏显示' }}
          </el-button>

          <!-- 3D 数字样机视界 -->
          <el-button
            v-if="currentPreviewDoc?.companion_3d_url || currentPreviewDoc?.doc_type === '3D_MODEL' || is3DFormat(currentPreviewDoc?.file_ext)"
            size="small"
            type="success"
            @click="openThreeDViewer(currentPreviewDoc)"
          >
            <el-icon><Box /></el-icon> 3D 数字样机视界
          </el-button>

          <!-- 独立标签页全屏查看 -->
          <el-button
            v-if="isIframePreviewable(currentPreviewDoc?.preview_url) || isImageFile(currentPreviewDoc?.file_ext)"
            size="small"
            type="success"
            plain
            @click="openInNewTab(isIframePreviewable(currentPreviewDoc?.preview_url) ? currentPreviewDoc?.preview_url : currentPreviewDoc?.file_path)"
          >
            <el-icon><TopRight /></el-icon> 独立新标签查图
          </el-button>

          <el-button
            size="small"
            type="warning"
            plain
            @click="openCompareDialog(currentPreviewDoc)"
          >
            <el-icon><CopyDocument /></el-icon> 版本比对
          </el-button>

          <el-button
            size="small"
            type="info"
            plain
            @click="openAssemblyDrawer(currentPreviewDoc)"
          >
            <el-icon><Connection /></el-icon> 装配透视
          </el-button>

          <el-button
            size="small"
            type="primary"
            plain
            @click="handleDownload(currentPreviewDoc)"
          >
            <el-icon><Download /></el-icon> 下载源文件
          </el-button>

          <!-- 受控红章开关 (已发布或有受控快照) -->
          <el-button
            v-if="currentPreviewDoc?.lifecycle_state === 'RELEASED' || currentPreviewDoc?.sign_records"
            size="small"
            :type="showStamp ? 'danger' : 'default'"
            plain
            @click="showStamp = !showStamp"
          >
            <el-icon><CircleCheck /></el-icon> {{ showStamp ? '隐藏受控章' : '显示受控章' }}
          </el-button>

          <!-- 会签签署栏开关 -->
          <el-button
            v-if="currentPreviewDoc?.lifecycle_state === 'RELEASED' || currentPreviewDoc?.sign_records"
            size="small"
            :type="showSignBlock ? 'primary' : 'default'"
            plain
            @click="showSignBlock = !showSignBlock"
          >
            <el-icon><Tickets /></el-icon> {{ showSignBlock ? '隐藏签署栏' : '查看签署栏' }}
          </el-button>

          <!-- 受控分发设置 -->
          <el-button
            v-if="currentPreviewDoc?.lifecycle_state === 'RELEASED'"
            size="small"
            type="success"
            plain
            @click="openDistributeDialog(currentPreviewDoc)"
          >
            <el-icon><Share /></el-icon> 受控分发
          </el-button>

          <!-- 查看完整审批流转历程 -->
          <el-button
            v-if="currentPreviewDoc?.flow_instance_id || currentPreviewDoc?.lifecycle_state !== 'DRAFT'"
            size="small"
            type="primary"
            plain
            @click="openApprovalDialog(currentPreviewDoc)"
          >
            <el-icon><Tickets /></el-icon> 审批流历程
          </el-button>

          <!-- 审图标注模式开关 -->
          <el-switch
            v-model="markupMode"
            inline-prompt
            active-text="审图标注开"
            inactive-text="标注关"
            style="margin-left: 10px;"
            @change="toggleMarkupMode"
          />
        </div>
      </div>

      <!-- 审图标注工具条 (当开启审图标注时显现) -->
      <div
        v-if="markupMode"
        class="markup-toolbar-bar"
      >
        <div class="tool-group">
          <span class="tool-label">标注工具:</span>
          <el-radio-group
            v-model="activeTool"
            size="small"
          >
            <el-radio-button label="RECT">
              矩形框选 [□]
            </el-radio-button>
            <el-radio-button label="CLOUD">
              审图云线 [☁]
            </el-radio-button>
            <el-radio-button label="ARROW">
              指示箭头 [➔]
            </el-radio-button>
            <el-radio-button label="TEXT">
              文本批注 [T]
            </el-radio-button>
          </el-radio-group>
        </div>

        <div class="tool-group">
          <span class="tool-label">颜色等级:</span>
          <el-radio-group
            v-model="activeColor"
            size="small"
          >
            <el-radio-button label="#F56C6C">
              <span style="color:#F56C6C;">● 特急修改</span>
            </el-radio-button>
            <el-radio-button label="#E6A23C">
              <span style="color:#E6A23C;">● 工艺建议</span>
            </el-radio-button>
            <el-radio-button label="#67C23A">
              <span style="color:#67C23A;">● 审图符合</span>
            </el-radio-button>
          </el-radio-group>
        </div>

        <div class="tool-tip">
          <span
            v-if="!canEditAnnotations"
            style="color:#e6a23c;"
          >
            🔒 本版本已发布锁定，历史批注为只读归档模式
          </span>
          <span
            v-else
            style="color:#409eff;"
          >
            💡 拖拽画框/云线/箭头（文本工具可直接单击放置），点击已有标注可查看详情、标记整改或删除
          </span>
        </div>

        <el-button
          size="small"
          type="primary"
          plain
          @click="annotationDrawerVisible = true"
        >
          <el-icon><Tickets /></el-icon> 批注清单 / 删除 ({{ annotations.length }})
        </el-button>
      </div>

      <!-- 预览主体 -->
      <div
        ref="previewContainerRef"
        :class="['preview-container', { 'is-fullscreen': isPreviewFullscreen }]"
        @mousedown="onCanvasMouseDown"
        @mousemove="onCanvasMouseMove"
        @mouseup="onCanvasMouseUp"
      >
        <!-- 审图标注 SVG 矢量叠加层 -->
        <svg
          v-if="markupMode"
          class="annotation-overlay-svg"
          :viewBox="`0 0 ${svgSize.width} ${svgSize.height}`"
        >
          <!-- 既有批注渲染 -->
          <g
            v-for="anno in annotations"
            :key="anno.id"
            class="annotation-group"
            :class="{ 'is-selected': selectedAnnotation?.id === anno.id }"
            @mousedown.stop
            @click.stop="selectAnnotation(anno)"
          >
            <!-- 1. 矩形框选 -->
            <template v-if="anno.annotation_type === 'RECT'">
              <rect
                :x="Math.min(anno.coord_x, anno.coord_x + anno.width) * svgSize.width"
                :y="Math.min(anno.coord_y, anno.coord_y + anno.height) * svgSize.height"
                :width="Math.max(12, Math.abs(anno.width) * svgSize.width)"
                :height="Math.max(12, Math.abs(anno.height) * svgSize.height)"
                :stroke="anno.color"
                stroke-width="2.2"
                :fill="hexToRgba(anno.color, 0.08)"
                stroke-dasharray="5,3"
                rx="2"
              />
            </template>

            <!-- 2. 审图云线 (外凸连续圆弧波浪路径) -->
            <template v-else-if="anno.annotation_type === 'CLOUD'">
              <path
                :d="buildCloudPath(anno.coord_x * svgSize.width, anno.coord_y * svgSize.height, anno.width * svgSize.width, anno.height * svgSize.height)"
                :stroke="anno.color"
                stroke-width="2.4"
                :fill="hexToRgba(anno.color, 0.08)"
                stroke-linejoin="round"
              />
            </template>

            <!-- 3. 360° 任意方向指示箭头 -->
            <template v-else-if="anno.annotation_type === 'ARROW'">
              <line
                :x1="anno.coord_x * svgSize.width"
                :y1="anno.coord_y * svgSize.height"
                :x2="(anno.coord_x + anno.width) * svgSize.width"
                :y2="(anno.coord_y + anno.height) * svgSize.height"
                stroke="transparent"
                stroke-width="14"
              />
              <circle
                :cx="anno.coord_x * svgSize.width"
                :cy="anno.coord_y * svgSize.height"
                r="3.5"
                :fill="anno.color"
                stroke="#ffffff"
                stroke-width="1"
              />
              <line
                :x1="anno.coord_x * svgSize.width"
                :y1="anno.coord_y * svgSize.height"
                :x2="buildArrowShape(anno.coord_x * svgSize.width, anno.coord_y * svgSize.height, (anno.coord_x + anno.width) * svgSize.width, (anno.coord_y + anno.height) * svgSize.height).shaftX2"
                :y2="buildArrowShape(anno.coord_x * svgSize.width, anno.coord_y * svgSize.height, (anno.coord_x + anno.width) * svgSize.width, (anno.coord_y + anno.height) * svgSize.height).shaftY2"
                :stroke="anno.color"
                stroke-width="2.6"
                stroke-linecap="round"
              />
              <polygon
                v-if="buildArrowShape(anno.coord_x * svgSize.width, anno.coord_y * svgSize.height, (anno.coord_x + anno.width) * svgSize.width, (anno.coord_y + anno.height) * svgSize.height).valid"
                :points="buildArrowShape(anno.coord_x * svgSize.width, anno.coord_y * svgSize.height, (anno.coord_x + anno.width) * svgSize.width, (anno.coord_y + anno.height) * svgSize.height).headPoints"
                :fill="anno.color"
              />
            </template>

            <!-- 4. 文本批注 (定位图钉 + 气泡卡片) -->
            <template v-if="anno.annotation_type === 'TEXT'">
              <circle
                :cx="getTextCalloutLayout(anno).px"
                :cy="getTextCalloutLayout(anno).py"
                r="6"
                :fill="anno.color"
                stroke="#ffffff"
                stroke-width="2"
              />
              <line
                :x1="getTextCalloutLayout(anno).px"
                :y1="getTextCalloutLayout(anno).py"
                :x2="getTextCalloutLayout(anno).boxX"
                :y2="getTextCalloutLayout(anno).boxY + getTextCalloutLayout(anno).cardH / 2"
                :stroke="anno.color"
                stroke-width="1.5"
                stroke-dasharray="2,2"
              />
              <rect
                :x="getTextCalloutLayout(anno).boxX"
                :y="getTextCalloutLayout(anno).boxY"
                :width="getTextCalloutLayout(anno).cardW"
                :height="getTextCalloutLayout(anno).cardH"
                rx="5"
                fill="rgba(255, 255, 255, 0.96)"
                :stroke="anno.color"
                stroke-width="1.5"
              />
              <rect
                :x="getTextCalloutLayout(anno).boxX"
                :y="getTextCalloutLayout(anno).boxY"
                width="4"
                :height="getTextCalloutLayout(anno).cardH"
                rx="2"
                :fill="anno.color"
              />
              <text
                :x="getTextCalloutLayout(anno).boxX + 10"
                :y="getTextCalloutLayout(anno).boxY + 18"
                fill="#1f2937"
                font-size="12"
                font-weight="600"
                class="anno-text-tag"
              >
                {{ getTextCalloutLayout(anno).display }}
              </text>
              <g
                v-if="canEditAnnotations"
                class="anno-quick-del"
                :transform="`translate(${getTextCalloutLayout(anno).boxX + getTextCalloutLayout(anno).cardW + 11}, ${getTextCalloutLayout(anno).boxY + getTextCalloutLayout(anno).cardH / 2})`"
                @mousedown.stop
                @click.stop="confirmDeleteAnnotation(anno)"
              >
                <title>删除标注</title>
                <circle
                  r="8"
                  fill="#f56c6c"
                  stroke="#ffffff"
                  stroke-width="1.5"
                />
                <line
                  x1="-3"
                  y1="-3"
                  x2="3"
                  y2="3"
                  stroke="#ffffff"
                  stroke-width="1.6"
                  stroke-linecap="round"
                />
                <line
                  x1="3"
                  y1="-3"
                  x2="-3"
                  y2="3"
                  stroke="#ffffff"
                  stroke-width="1.6"
                  stroke-linecap="round"
                />
              </g>
            </template>

            <!-- 矩形 / 云线 / 箭头统一顶部彩色胶囊标签 + 快捷删除钮 -->
            <template v-else>
              <rect
                :x="getAnnotationTagPos(anno).x"
                :y="getAnnotationTagPos(anno).y"
                :width="getAnnotationTagPos(anno).width"
                height="20"
                rx="4"
                :fill="anno.color"
              />
              <text
                :x="getAnnotationTagPos(anno).x + 7"
                :y="getAnnotationTagPos(anno).y + 14"
                fill="#ffffff"
                font-size="11"
                font-weight="600"
                class="anno-text-tag"
              >
                {{ getAnnotationTagPos(anno).label }}
              </text>
              <g
                v-if="canEditAnnotations"
                class="anno-quick-del"
                :transform="`translate(${getAnnotationTagPos(anno).x + getAnnotationTagPos(anno).width + 10}, ${getAnnotationTagPos(anno).y + 10})`"
                @mousedown.stop
                @click.stop="confirmDeleteAnnotation(anno)"
              >
                <title>删除标注</title>
                <circle
                  r="8"
                  fill="#f56c6c"
                  stroke="#ffffff"
                  stroke-width="1.5"
                />
                <line
                  x1="-3"
                  y1="-3"
                  x2="3"
                  y2="3"
                  stroke="#ffffff"
                  stroke-width="1.6"
                  stroke-linecap="round"
                />
                <line
                  x1="3"
                  y1="-3"
                  x2="-3"
                  y2="3"
                  stroke="#ffffff"
                  stroke-width="1.6"
                  stroke-linecap="round"
                />
              </g>
            </template>
          </g>

          <!-- 正在绘制的动态实时预览（随选中工具形态变化） -->
          <template v-if="isDrawing">
            <rect
              v-if="activeTool === 'RECT'"
              :x="Math.min(drawStartX, drawCurrentX) * svgSize.width"
              :y="Math.min(drawStartY, drawCurrentY) * svgSize.height"
              :width="Math.abs(drawCurrentX - drawStartX) * svgSize.width"
              :height="Math.abs(drawCurrentY - drawStartY) * svgSize.height"
              :stroke="activeColor"
              stroke-width="2.2"
              :fill="hexToRgba(activeColor, 0.12)"
              stroke-dasharray="4,3"
            />
            <path
              v-else-if="activeTool === 'CLOUD'"
              :d="buildCloudPath(drawStartX * svgSize.width, drawStartY * svgSize.height, (drawCurrentX - drawStartX) * svgSize.width, (drawCurrentY - drawStartY) * svgSize.height)"
              :stroke="activeColor"
              stroke-width="2.4"
              :fill="hexToRgba(activeColor, 0.12)"
              stroke-linejoin="round"
            />
            <g v-else-if="activeTool === 'ARROW'">
              <circle
                :cx="drawStartX * svgSize.width"
                :cy="drawStartY * svgSize.height"
                r="3.5"
                :fill="activeColor"
              />
              <line
                :x1="drawStartX * svgSize.width"
                :y1="drawStartY * svgSize.height"
                :x2="buildArrowShape(drawStartX * svgSize.width, drawStartY * svgSize.height, drawCurrentX * svgSize.width, drawCurrentY * svgSize.height).shaftX2"
                :y2="buildArrowShape(drawStartX * svgSize.width, drawStartY * svgSize.height, drawCurrentX * svgSize.width, drawCurrentY * svgSize.height).shaftY2"
                :stroke="activeColor"
                stroke-width="2.6"
                stroke-linecap="round"
              />
              <polygon
                v-if="buildArrowShape(drawStartX * svgSize.width, drawStartY * svgSize.height, drawCurrentX * svgSize.width, drawCurrentY * svgSize.height).valid"
                :points="buildArrowShape(drawStartX * svgSize.width, drawStartY * svgSize.height, drawCurrentX * svgSize.width, drawCurrentY * svgSize.height).headPoints"
                :fill="activeColor"
              />
            </g>
            <g v-else-if="activeTool === 'TEXT'">
              <circle
                :cx="drawStartX * svgSize.width"
                :cy="drawStartY * svgSize.height"
                r="6"
                :fill="activeColor"
                stroke="#ffffff"
                stroke-width="2"
              />
              <rect
                :x="drawStartX * svgSize.width + 12"
                :y="drawStartY * svgSize.height - 14"
                width="136"
                height="28"
                rx="5"
                fill="rgba(255, 255, 255, 0.92)"
                :stroke="activeColor"
                stroke-width="1.5"
                stroke-dasharray="3,2"
              />
              <text
                :x="drawStartX * svgSize.width + 22"
                :y="drawStartY * svgSize.height + 4"
                :fill="activeColor"
                font-size="12"
                font-weight="600"
              >
                松开录入文本批注...
              </text>
            </g>
          </template>
        </svg>

        <!-- 图面点击标注时弹出的操作浮层卡片 -->
        <div
          v-if="markupMode && selectedAnnotation"
          class="anno-popover-card"
          :style="getSelectedPopoverStyle()"
          @mousedown.stop
          @mouseup.stop
          @click.stop
        >
          <div class="anno-popover-header">
            <div class="anno-popover-tags">
              <el-tag
                size="small"
                effect="plain"
              >
                {{ getToolLabel(selectedAnnotation.annotation_type) }}
              </el-tag>
              <el-tag
                size="small"
                :type="selectedAnnotation.status === 'RESOLVED' ? 'success' : 'danger'"
              >
                {{ selectedAnnotation.status === 'RESOLVED' ? '已整改闭环' : '待处理意见' }}
              </el-tag>
            </div>
            <el-button
              link
              size="small"
              @click="selectedAnnotation = null"
            >
              <el-icon><Close /></el-icon>
            </el-button>
          </div>
          <div class="anno-popover-content">
            {{ selectedAnnotation.content }}
          </div>
          <div class="anno-popover-meta">
            <span>{{ selectedAnnotation.created_by || '审图员' }}</span>
            <span>{{ formatTime(selectedAnnotation.created_at) }}</span>
          </div>
          <div class="anno-popover-actions">
            <el-button
              v-if="selectedAnnotation.status !== 'RESOLVED' && canEditAnnotations"
              type="success"
              size="small"
              plain
              @click="resolveAnnotation(selectedAnnotation)"
            >
              <el-icon><Check /></el-icon> 标记已整改
            </el-button>
            <el-button
              v-if="canEditAnnotations"
              type="danger"
              size="small"
              plain
              @click="confirmDeleteAnnotation(selectedAnnotation)"
            >
              <el-icon><Delete /></el-icon> 删除标注
            </el-button>
          </div>
        </div>
        <!-- 1. 若有有效二维 PDF/图片预览件，嵌入原生高清交互 (全鉴权安全流，严禁把 .glb/.stl 等 3D 文件塞入 iframe) -->
        <div
          v-if="isIframePreviewable(currentPreviewDoc?.preview_url)"
          :class="['pdf-viewer-box', { 'is-fullscreen': isPreviewFullscreen }]"
        >
          <iframe
            :src="getSecureFileUrl(currentPreviewDoc.preview_url)"
            class="pdf-frame"
            frameborder="0"
          />
        </div>

        <!-- 2. 若直接为图片格式 (全鉴权安全流) -->
        <div
          v-else-if="isImageFile(currentPreviewDoc?.file_ext)"
          class="image-viewer-box"
        >
          <el-image
            :src="getSecureFileUrl(currentPreviewDoc?.file_path)"
            fit="contain"
            :preview-src-list="[getSecureFileUrl(currentPreviewDoc?.file_path)]"
            :style="{ width: '100%', height: isPreviewFullscreen ? 'calc(100vh - 140px)' : '72vh' }"
          />
        </div>

        <!-- 3. 若为 CAD 专有格式 / 仅 3D 模型 / 尚未挂载物理文件与伴生 PDF -->
        <div
          v-else
          class="cad-guide-box"
        >
          <el-result
            icon="info"
            :title="getCadGuideTitle(currentPreviewDoc)"
            :sub-title="getCadGuideSubTitle(currentPreviewDoc)"
          >
            <template #extra>
              <div style="display: flex; gap: 12px; justify-content: center; flex-wrap: wrap;">
                <el-upload
                  v-if="currentPreviewDoc?.lifecycle_state !== 'OBSOLETE' && (is3DFormat(currentPreviewDoc?.file_ext) || currentPreviewDoc?.doc_type === '3D_MODEL')"
                  action="#"
                  accept=".glb,.gltf,.stl"
                  :show-file-list="false"
                  :disabled="supplementUploading"
                  :http-request="(opt: any) => handleSupplementCompanionUpload(opt, '3d')"
                >
                  <el-button
                    type="success"
                    :loading="supplementUploading"
                  >
                    <el-icon><Box /></el-icon> 补传伴生 3D 模型 (.glb/.stl)
                  </el-button>
                </el-upload>
                <el-upload
                  v-if="currentPreviewDoc?.lifecycle_state !== 'OBSOLETE'"
                  action="#"
                  accept=".pdf,.png,.jpg,.jpeg,.svg,.webp"
                  :show-file-list="false"
                  :disabled="supplementUploading"
                  :http-request="(opt: any) => handleSupplementCompanionUpload(opt, '2d')"
                >
                  <el-button
                    :type="is3DFormat(currentPreviewDoc?.file_ext) ? 'default' : 'success'"
                    :loading="supplementUploading"
                  >
                    <el-icon><UploadFilled /></el-icon> 补传伴生 PDF 预览件
                  </el-button>
                </el-upload>
                <el-button
                  v-if="currentPreviewDoc?.companion_3d_url || isDirectWeb3DFormat(currentPreviewDoc?.file_ext) || is3DFormat(currentPreviewDoc?.file_ext)"
                  type="warning"
                  plain
                  @click="openThreeDViewer(currentPreviewDoc)"
                >
                  <el-icon><Box /></el-icon> 打开 3D 数字视窗
                </el-button>
                <el-button
                  v-if="currentPreviewDoc?.file_path"
                  type="primary"
                  @click="handleDownload(currentPreviewDoc)"
                >
                  <el-icon><Download /></el-icon> 安全下载源文件本地查图
                </el-button>
              </div>
            </template>
          </el-result>
        </div>

        <!-- 4. 高保真红色双圈工程受控章 (仅在已发布或含受控快照时显现) -->
        <div
          v-if="showStamp && (currentPreviewDoc?.lifecycle_state === 'RELEASED' || currentPreviewDoc?.sign_records)"
          class="controlled-stamp-overlay"
        >
          <svg
            width="220"
            height="150"
            viewBox="0 0 220 150"
            xmlns="http://www.w3.org/2000/svg"
          >
            <!-- 红色外椭圆/圆环 -->
            <ellipse
              cx="110"
              cy="75"
              rx="104"
              ry="70"
              fill="rgba(255, 255, 255, 0.05)"
              stroke="#cf1322"
              stroke-width="3"
              opacity="0.88"
            />
            <!-- 红色内虚线椭圆/圆环 -->
            <ellipse
              cx="110"
              cy="75"
              rx="97"
              ry="63"
              fill="none"
              stroke="#cf1322"
              stroke-width="1.5"
              stroke-dasharray="6,2"
              opacity="0.88"
            />

            <!-- 顶部公司名 -->
            <text
              x="110"
              y="33"
              text-anchor="middle"
              fill="#cf1322"
              font-size="13"
              font-weight="900"
              letter-spacing="2"
            >
              四川杰特机器有限公司
            </text>

            <!-- 中心受控方框与字样 -->
            <rect
              x="36"
              y="43"
              width="148"
              height="25"
              rx="3"
              fill="none"
              stroke="#cf1322"
              stroke-width="1.8"
            />
            <text
              x="110"
              y="61"
              text-anchor="middle"
              fill="#cf1322"
              font-size="15"
              font-weight="900"
              letter-spacing="4"
            >
              ★ 受控图纸 ★
            </text>

            <!-- 下部图号与受控编号 -->
            <text
              x="110"
              y="83"
              text-anchor="middle"
              fill="#cf1322"
              font-size="11"
              font-weight="bold"
            >
              图号: {{ currentPreviewDoc?.doc_code }} (Rev {{ currentPreviewDoc?.revision }})
            </text>
            <text
              x="110"
              y="98"
              text-anchor="middle"
              fill="#cf1322"
              font-size="10"
              font-weight="600"
            >
              受控号: {{ currentPreviewDoc?.sign_records?.stamp?.stamp_no || ('CTRL-' + currentPreviewDoc?.doc_code) }}
            </text>

            <!-- 底部发行部门与受控日期 -->
            <text
              x="110"
              y="114"
              text-anchor="middle"
              fill="#cf1322"
              font-size="9.5"
              font-weight="600"
              letter-spacing="1"
            >
              技术中心 · {{ currentPreviewDoc?.sign_records?.stamp?.controlled_date || formatTime(currentPreviewDoc?.effective_date || currentPreviewDoc?.created_at).substring(0, 10) }}
            </text>
          </svg>
        </div>

        <!-- 5. 电子会签签署栏与受控分发凭证 (GB/T 10609) -->
        <div
          v-if="showSignBlock && (currentPreviewDoc?.lifecycle_state === 'RELEASED' || currentPreviewDoc?.sign_records)"
          :class="['sign-block-overlay', { 'is-collapsed': isSignBlockCollapsed }]"
        >
          <div class="sign-block-header">
            <div class="sign-title">
              <el-icon><Tickets /></el-icon>
              <span>工程图样电子会签签署栏 (GB/T 10609)</span>
            </div>
            <div class="sign-actions">
              <el-tag
                size="small"
                type="danger"
                effect="plain"
              >
                {{ currentPreviewDoc?.sign_records?.stamp?.stamp_no || '受控归档' }}
              </el-tag>
              <el-button
                link
                size="small"
                type="success"
                style="margin-left: 6px;"
                @click="openApprovalDialog(currentPreviewDoc)"
              >
                查看审批历程
              </el-button>
              <el-button
                link
                size="small"
                type="primary"
                @click="isSignBlockCollapsed = !isSignBlockCollapsed"
              >
                {{ isSignBlockCollapsed ? '展开签署栏' : '折叠' }}
              </el-button>
            </div>
          </div>

          <div
            v-show="!isSignBlockCollapsed"
            class="sign-block-body"
          >
            <table class="sign-table">
              <tbody>
                <tr>
                  <td class="st-label">
                    编制人员
                  </td>
                  <td class="st-val">
                    <strong>{{ currentPreviewDoc?.sign_records?.designer?.name || currentPreviewDoc?.created_by || '设计员' }}</strong>
                    <small class="st-time">{{ currentPreviewDoc?.sign_records?.designer?.date?.substring(0, 10) || '-' }}</small>
                  </td>
                  <td class="st-label">
                    终审批准
                  </td>
                  <td class="st-val">
                    <strong style="color: #67c23a;">{{ currentPreviewDoc?.sign_records?.approver?.name || '技术主管' }}</strong>
                    <small class="st-time">{{ currentPreviewDoc?.sign_records?.approver?.date?.substring(0, 10) || '-' }}</small>
                  </td>
                </tr>
                <tr>
                  <td class="st-label">
                    会签审查
                  </td>
                  <td
                    colspan="3"
                    class="st-val"
                  >
                    <div class="reviewers-list">
                      <span
                        v-for="(revItem, idx) in (currentPreviewDoc?.sign_records?.reviewers || [{ name: '工艺会签组', comment: '会签审查合格', date: '' }])"
                        :key="idx"
                        class="reviewer-item"
                      >
                        <el-icon color="#67c23a"><CircleCheck /></el-icon>
                        <strong style="margin-left: 2px;">{{ revItem.name }}</strong>
                        <small style="color: #909399; margin-left: 2px;">({{ revItem.comment || '同意' }})</small>
                        <small
                          v-if="revItem.date"
                          class="st-time"
                        >{{ revItem.date.substring(0, 10) }}</small>
                        <span
                          v-if="idx < (currentPreviewDoc?.sign_records?.reviewers?.length || 1) - 1"
                          style="color: #c0c4cc; margin: 0 4px;"
                        >|</span>
                      </span>
                    </div>
                  </td>
                </tr>
                <tr>
                  <td class="st-label">
                    受控发放
                  </td>
                  <td
                    colspan="3"
                    class="st-val"
                  >
                    <div class="distribute-depts-tags">
                      <el-tag
                        v-for="d in (currentPreviewDoc?.sign_records?.distribute?.departments || currentPreviewDoc?.distribute_depts || ['下料车间', '金工车间', '总装车间', '质保部'])"
                        :key="d"
                        size="small"
                        type="success"
                        effect="light"
                        style="margin-right: 4px; margin-bottom: 2px;"
                      >
                        {{ d }}
                      </el-tag>
                      <small style="color: #909399; margin-left: 6px;">
                        发放人: {{ currentPreviewDoc?.sign_records?.distribute?.distributor || currentPreviewDoc?.sign_records?.distribute?.name || currentPreviewDoc?.created_by || '-' }}
                      </small>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </el-dialog>

    <DocWorkflowAndRevisionModals
      ref="workflowModalsRef"
      @refresh="fetchDocuments"
      @preview="openPreviewDialog"
      @open-3d="openThreeDViewer"
      @download="handleDownload"
      @distributed="onDocumentDistributed"
    />

    <!-- 阶段 2.3: 审图标注清单侧边栏抽屉 -->
    <el-drawer
      v-model="annotationDrawerVisible"
      :title="`审图标注与审查意见清单 — [Rev ${currentPreviewDoc?.revision}]`"
      size="420px"
      destroy-on-close
    >
      <div
        v-if="annotations.length === 0"
        style="color: #909399; text-align: center; margin-top: 40px;"
      >
        当前版本暂无审图标注，可在查图区划定区域添加
      </div>
      <div
        v-else
        class="anno-list-box"
      >
        <el-card
          v-for="anno in annotations"
          :key="anno.id"
          shadow="hover"
          class="anno-card"
          :class="{ 'is-resolved': anno.status === 'RESOLVED' }"
        >
          <div class="anno-header">
            <div style="display: flex; align-items: center; gap: 6px;">
              <el-tag
                size="small"
                effect="plain"
              >
                {{ getToolLabel(anno.annotation_type) }}
              </el-tag>
              <el-tag
                size="small"
                :type="anno.status === 'RESOLVED' ? 'success' : 'danger'"
              >
                {{ anno.status === 'RESOLVED' ? '已整改闭环' : '待处理意见' }}
              </el-tag>
            </div>
            <span class="anno-author">{{ anno.created_by }} · {{ formatTime(anno.created_at) }}</span>
          </div>
          <div class="anno-content">
            {{ anno.content }}
          </div>
          <div class="anno-footer">
            <el-button
              v-if="anno.status !== 'RESOLVED' && canEditAnnotations"
              type="success"
              link
              size="small"
              @click="resolveAnnotation(anno)"
            >
              <el-icon><Check /></el-icon> 标记为已整改闭环
            </el-button>
            <el-button
              v-if="canEditAnnotations"
              type="danger"
              link
              size="small"
              @click="confirmDeleteAnnotation(anno)"
            >
              <el-icon><Delete /></el-icon> 删除标注
            </el-button>
          </div>
        </el-card>
      </div>
    </el-drawer>

    <!-- 阶段 2.3: 录入新批注意见简易对话框 -->
    <el-dialog
      v-model="newAnnoDialogVisible"
      title="录入审图标注意见"
      width="450px"
      append-to-body
    >
      <el-form label-width="80px">
        <el-form-item label="标注类型">
          <el-tag size="small">
            {{ getToolLabel(activeTool) }}
          </el-tag>
        </el-form-item>
        <el-form-item
          label="审查意见"
          required
        >
          <el-input
            v-model="newAnnoContent"
            type="textarea"
            :rows="3"
            placeholder="如：倒角由 C0.5 改为 C1.0，补充打压孔工艺槽深"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="newAnnoDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitNewAnnotation"
        >
          确认提交批注
        </el-button>
      </template>
    </el-dialog>

    <DocCompareAndAssemblyModals ref="compareAndAssemblyRef" />

    <!-- 阶段 2.3+ : Three.js 3D 数字样机在线查看弹窗 -->
    <ThreeDViewerDialog
      v-model="threeDDialogVisible"
      :doc-code="threeDDocCode"
      :doc-name="threeDDocName"
      :model-url="threeDModelUrl"
      :file-ext="threeDFileExt"
    />

    <DocStageLifecycleModals
      ref="stageLifecycleRef"
      @refresh="fetchDocuments"
    />

    <DocTechPackageCenter
      ref="techPackageCenterRef"
      @refresh="fetchDocuments"
    />

    <!-- PDM 操作指南：界面内帮助弹窗（与《PDM图文档操作指南》Word V1.0 一致的简版） -->
    <el-dialog
      v-model="helpDialogVisible"
      title="图文档操作指南（简版）"
      width="860px"
      top="5vh"
    >
      <el-alert
        title="完整版见《PDM图文档操作指南》Word 文档（V1.0，2026-11-21）。下面是页面上最常用的内容，点条目展开。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 12px;"
      />
      <el-collapse v-model="helpActiveNames">
        <el-collapse-item
          title="1 · 快速上手：5 步跑通一次"
          name="1"
        >
          <p>① 顶部页签选图库（定型 / 临时非标 / 试制）；② 关键字搜图（编码、图名、图号、文件名、编制人、关联物料、备注都能搜）；③ 点【查图】在线看图（有 PDF 直接看，没有就补传 PDF）；④ 草稿【送审】，审批通过自动发布；⑤ 已发布图纸【发放】给部门、【申请借阅】外借，台账里都能查到。</p>
        </el-collapse-item>
        <el-collapse-item
          title="2 · 三大图库"
          name="2"
        >
          <p>定型图：成熟量产图，发布后锁定，只能改版。临时非标图：按单定制，必须填非标作业号（T 整机 / P 配件 + 年份 + 三位流水，如 T26012）；交付结项后点【封存休眠】，再订货可【唤醒再启用】或【以图改图派生】。试制图：只用于样机试制与打压检验，合格后【申请转定型】。</p>
        </el-collapse-item>
        <el-collapse-item
          title="3 · 查图与搜索"
          name="3"
        >
          <p>搜“高压”能命中 3 条（含按关联物料命中的）；搜图号如 ZF.1-01、文件名如 DWG-M-VB-01-A.dwg 都能定位。CAD 源文件没有伴生 PDF 时页内看不了图，点【补传伴生 PDF 预览件】即可；三维模型补传 .glb / .stl。已发布图纸可显示受控章、查看签署栏，审图可用标注工具（矩形框 / 云线 / 箭头 / 文本）。</p>
        </el-collapse-item>
        <el-collapse-item
          title="4 · 审批、发布与改版"
          name="4"
        >
          <p>草稿（DRAFT）→【送审】→ 会签审批中（IN_REVIEW）→ 通过自动发布锁定（RELEASED），驳回退回草稿。已发布图纸文件与属性锁定，要改只能点【改版】派生新版。跳过审批直接发布只有超级管理员和 PDM 图文档管理员能看到。</p>
        </el-collapse-item>
        <el-collapse-item
          title="5 · 发放与借阅"
          name="5"
        >
          <p>发放：已发布图纸点【发放】选部门，系统自动写发放台账（DIST- 单号）；成套发放用【成套资料受控发放】。借阅：只有已发布图纸能借，同一人同一版本有未还记录不能重复借；归还在【借阅台账】点【归还】。</p>
        </el-collapse-item>
        <el-collapse-item
          title="6 · 权限：谁能点什么"
          name="6"
        >
          <p>按钮按权限显示，没有的按钮直接不出现。工程师、PDM 管理员：新建、编辑、送审、改版、发放、借阅；查阅者与车间、质检、销售：查看、查图、借阅；删除只有超级管理员；直接发布只有超级管理员与 PDM 管理员。</p>
        </el-collapse-item>
        <el-collapse-item
          title="7 · 常见问题"
          name="7"
        >
          <p>搜不到：换编码、图名、图号或文件名试试，物料没关联、备注没写的图只能按编码搜。查图空白：没传伴生 PDF，补传即可。找不到送审 / 改版：先看状态列（送审只在草稿、改版只在已发布），再看权限。手机：图文档页已适配手机（卡片列表，底部导航点【图文档】直达），其余复杂内页（如 BOM 设计器）仍建议用电脑操作。通知：钉钉未配置，只看站内信。</p>
        </el-collapse-item>
      </el-collapse>
      <template #footer>
        <el-button @click="helpDialogVisible = false">
          知道了
        </el-button>
      </template>
    </el-dialog>

    <!-- PDM 借阅：申请借阅弹窗 -->
    <el-dialog
      v-model="borrowDialogVisible"
      title="申请借阅受控图纸"
      width="520px"
    >
      <div
        v-if="currentBorrowDoc"
        style="margin-bottom: 12px; color: #606266;"
      >
        图纸：<strong>{{ currentBorrowDoc.doc_code }} {{ currentBorrowDoc.doc_name }}</strong> (Rev {{ currentBorrowDoc.revision }})
      </div>
      <el-alert
        title="仅已发布（RELEASED）的图纸可借；同一人同一版本有未还记录时不能重复借。归还在【借阅台账】里点【归还】。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 12px;"
      />
      <el-form
        :model="borrowForm"
        label-width="110px"
      >
        <el-form-item label="借阅用途">
          <el-input
            v-model="borrowForm.borrow_purpose"
            placeholder="如：车间加工查图、质检比对"
          />
        </el-form-item>
        <el-form-item label="预计归还时间">
          <el-date-picker
            v-model="borrowForm.expected_return_date"
            type="datetime"
            placeholder="选择预计归还时间"
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="备注">
          <el-input
            v-model="borrowForm.notes"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="borrowDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitBorrow"
        >
          确认借阅
        </el-button>
      </template>
    </el-dialog>

    <!-- PDM 借阅台账抽屉 -->
    <el-drawer
      v-model="borrowDrawerVisible"
      title="图文档借阅台账"
      size="62%"
    >
      <el-table
        :data="borrowRecords"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="borrow_no"
          label="借阅单号"
          width="170"
        />
        <el-table-column
          prop="doc_code"
          label="图文档编码"
          width="170"
        />
        <el-table-column
          prop="doc_name"
          label="图纸名称"
          min-width="180"
        />
        <el-table-column
          prop="borrower_name"
          label="借阅人"
          width="100"
          align="center"
        />
        <el-table-column
          prop="borrow_time"
          label="借阅时间"
          width="165"
          align="center"
        >
          <template #default="{ row }">
            {{ formatTime(row.borrow_time) }}
          </template>
        </el-table-column>
        <el-table-column
          prop="status"
          label="状态"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag :type="row.status === 'BORROWED' ? 'warning' : 'success'">
              {{ row.status === 'BORROWED' ? '借出未还' : '已归还' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'BORROWED'"
              link
              type="primary"
              size="small"
              @click="returnBorrow(row)"
            >
              归还
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>

    <!-- PDM 单图受控发放台账抽屉 -->
    <el-drawer
      v-model="distHistoryDrawerVisible"
      title="单图受控发放台账"
      size="72%"
    >
      <el-table
        :data="distHistoryRecords"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="dist_no"
          label="发放单号"
          width="150"
        />
        <el-table-column
          prop="job_no"
          label="作业号"
          width="100"
          align="center"
        />
        <el-table-column
          label="图纸"
          min-width="220"
        >
          <template #default="{ row }">
            <span v-if="row.doc_revisions && row.doc_revisions.length">{{ row.doc_revisions[0].doc_code }} Rev {{ row.doc_revisions[0].revision }}<br>{{ row.doc_revisions[0].doc_name }}</span>
            <span v-else>{{ row.title }}</span>
          </template>
        </el-table-column>
        <el-table-column
          label="发放部门"
          min-width="160"
        >
          <template #default="{ row }">
            {{ (row.target_depts || []).join('、') }}
          </template>
        </el-table-column>
        <el-table-column
          prop="distributor_name"
          label="发放人"
          width="90"
          align="center"
        />
        <el-table-column
          prop="distribute_time"
          label="发放时间"
          width="160"
          align="center"
        />
        <el-table-column
          prop="status"
          label="状态"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-tag type="success">
              {{ row.status === 'DISTRIBUTED' ? '已发放' : row.status }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Files,
  Clock,
  DocumentCopy,
  Paperclip,
  UploadFilled,
  View,
  Download,
  Position,
  Loading,
  ArrowDown,
  FullScreen,
  ScaleToOriginal,
  TopRight,
  EditPen,
  CopyDocument,
  Connection,
  Check,
  Delete,
  Aim,
  Tickets,
  Share,
  WarningFilled,
  Box,
  FolderRemove,
  CircleCheck,
  Bell,
  QuestionFilled,
  Close
} from '@element-plus/icons-vue'
import api from '@/api'
import { useMobile } from '@/composables/useMobile'
import ThreeDViewerDialog from '@/components/ThreeDViewerDialog.vue'
import DocCompareAndAssemblyModals from './components/DocCompareAndAssemblyModals.vue'
import DocStageLifecycleModals from './components/DocStageLifecycleModals.vue'
import DocTechPackageCenter from './components/DocTechPackageCenter.vue'
import DocWorkflowAndRevisionModals from './components/DocWorkflowAndRevisionModals.vue'

const route = useRoute()
const router = useRouter()
const { isMobile } = useMobile()

// ==================== 成套技术资料受控发放与车间工单联动 (委托子组件) ====================
const techPackageCenterRef = ref<InstanceType<typeof DocTechPackageCenter> | null>(null)

const openTechDistributeDialog = (targetJobNo?: string) => {
  const initJobNo = targetJobNo || searchForm.value.project_no || (route.query.project_no as string) || (route.query.job_no as string) || ''
  techPackageCenterRef.value?.openTechDistributeDialog(initJobNo)
}

const distHistoryDrawerVisible = ref(false)
const helpDialogVisible = ref(false)
const helpActiveNames = ref(['1'])
const distHistoryRecords = ref<any[]>([])

const openDistHistoryDrawer = async () => {
  distHistoryDrawerVisible.value = true
  await fetchDistHistory()
}

const fetchDistHistory = async () => {
  try {
    const res: any = await api.get('/documents/distributions/list', { params: { page: 1, size: 50 } })
    distHistoryRecords.value = res?.items || []
  } catch (e: any) {
    ElMessage.error('加载发放台账失败')
  }
}

// ==================== PDM 借阅台账 ====================
const borrowDrawerVisible = ref(false)
const borrowDialogVisible = ref(false)
const borrowRecords = ref<any[]>([])
const currentBorrowDoc = ref<any>(null)
const borrowForm = ref({ borrow_purpose: '', expected_return_date: '', notes: '' })

const openBorrowDrawer = async () => {
  borrowDrawerVisible.value = true
  await fetchBorrows()
}

const fetchBorrows = async () => {
  try {
    const res: any = await api.get('/documents/borrow/list', { params: { page: 1, size: 50 } })
    borrowRecords.value = res?.items || []
  } catch (e: any) {
    ElMessage.error('加载借阅台账失败')
  }
}

const openBorrowDialog = (row: any) => {
  currentBorrowDoc.value = row
  borrowForm.value = { borrow_purpose: '', expected_return_date: '', notes: '' }
  borrowDialogVisible.value = true
}

const submitBorrow = async () => {
  if (!currentBorrowDoc.value) return
  const revId = currentBorrowDoc.value.current_revision_id || (currentBorrowDoc.value.current_revision && currentBorrowDoc.value.current_revision.id)
  if (!revId) {
    ElMessage.error('未找到当前生效版本')
    return
  }
  try {
    await api.post(`/documents/${currentBorrowDoc.value.id}/revisions/${revId}/borrow`, borrowForm.value)
    ElMessage.success('借阅登记成功')
    borrowDialogVisible.value = false
    await fetchBorrows()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '借阅失败')
  }
}

const returnBorrow = async (row: any) => {
  try {
    await api.post(`/documents/borrow/${row.id}/return`, {})
    ElMessage.success('已归还')
    await fetchBorrows()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '归还失败')
  }
}


// ==================== 阶段 2.3+ : 3D 样机在线查看器状态与逻辑 ====================
const is3DFormat = (ext?: string) => {
  if (!ext) return false
  const lower = ext.toLowerCase()
  return ['.sldprt', '.sldasm', '.step', '.stp', '.x_t', '.x_b', '.stl', '.glb', '.gltf'].includes(lower)
}

const threeDDialogVisible = ref(false)
const threeDDocCode = ref('')
const threeDDocName = ref('')
const threeDModelUrl = ref('')
const threeDFileExt = ref('')

const openThreeDViewer = (row: any) => {
  threeDDocCode.value = row.doc_code || ''
  threeDDocName.value = row.doc_name || ''
  threeDFileExt.value = row.file_ext || ''
  // 伴生 3D 模型优先，若主文件本身就是 GLB/GLTF/STL 也可以直接加载
  const isDirectWeb3D = ['.glb', '.gltf', '.stl'].includes((row.file_ext || '').toLowerCase())
  threeDModelUrl.value = row.companion_3d_url || (isDirectWeb3D ? row.file_path : '')
  threeDDialogVisible.value = true
}

// 阶段 2.3: Visual PLM 审图标注 (Markup / Annotation) 状态与逻辑
const markupMode = ref(false)
const activeTool = ref('RECT')
const activeColor = ref('#F56C6C')
const annotations = ref<any[]>([])
const annotationDrawerVisible = ref(false)
const newAnnoDialogVisible = ref(false)
const newAnnoContent = ref('')
const selectedAnnotation = ref<any | null>(null)

const previewContainerRef = ref<HTMLElement | null>(null)
const svgSize = ref({ width: 1000, height: 700 })
let previewResizeObserver: ResizeObserver | null = null

const canEditAnnotations = computed(() => {
  const st = currentPreviewDoc.value?.lifecycle_state
  return st !== 'RELEASED' && st !== 'OBSOLETE'
})

const syncSvgSize = () => {
  const el = previewContainerRef.value
  if (!el) return
  const rect = el.getBoundingClientRect()
  if (rect.width > 20 && rect.height > 20) {
    svgSize.value = {
      width: Math.round(rect.width),
      height: Math.round(rect.height)
    }
  }
}

onBeforeUnmount(() => {
  if (previewResizeObserver) {
    previewResizeObserver.disconnect()
    previewResizeObserver = null
  }
})

const hexToRgba = (hex?: string, alpha = 0.12): string => {
  const raw = (hex || '').trim().replace('#', '')
  if (/^[0-9a-fA-F]{6}$/.test(raw)) {
    const r = parseInt(raw.slice(0, 2), 16)
    const g = parseInt(raw.slice(2, 4), 16)
    const b = parseInt(raw.slice(4, 6), 16)
    return `rgba(${r}, ${g}, ${b}, ${alpha})`
  }
  return `rgba(245, 108, 108, ${alpha})`
}

const getToolLabel = (type?: string): string => {
  if (type === 'CLOUD') return '审图云线'
  if (type === 'ARROW') return '指示箭头'
  if (type === 'TEXT') return '文本批注'
  return '矩形框选'
}

const buildCloudPath = (x: number, y: number, w: number, h: number): string => {
  const left = Math.min(x, x + w)
  const top = Math.min(y, y + h)
  const bw = Math.max(12, Math.abs(w))
  const bh = Math.max(12, Math.abs(h))
  const chord = Math.max(14, Math.min(26, Math.min(bw, bh) / 2.2))

  const parts: string[] = [`M ${left.toFixed(1)} ${top.toFixed(1)}`]
  const addEdge = (x1: number, y1: number, x2: number, y2: number) => {
    const edgeLen = Math.hypot(x2 - x1, y2 - y1)
    const count = Math.max(2, Math.round(edgeLen / chord))
    const step = edgeLen / count
    const r = step * 0.62
    for (let i = 1; i <= count; i += 1) {
      const t = i / count
      const nx = x1 + (x2 - x1) * t
      const ny = y1 + (y2 - y1) * t
      parts.push(`A ${r.toFixed(1)} ${r.toFixed(1)} 0 0 1 ${nx.toFixed(1)} ${ny.toFixed(1)}`)
    }
  }

  addEdge(left, top, left + bw, top)
  addEdge(left + bw, top, left + bw, top + bh)
  addEdge(left + bw, top + bh, left, top + bh)
  addEdge(left, top + bh, left, top)
  parts.push('Z')
  return parts.join(' ')
}

const buildArrowShape = (x1: number, y1: number, x2: number, y2: number) => {
  const dx = x2 - x1
  const dy = y2 - y1
  const len = Math.hypot(dx, dy)
  if (len < 4) {
    return { valid: false, shaftX2: x2, shaftY2: y2, headPoints: '', midX: x1, midY: y1 }
  }
  const ux = dx / len
  const uy = dy / len
  const px = -uy
  const py = ux
  const headLen = Math.min(18, Math.max(11, len * 0.25))
  const halfW = headLen * 0.45
  const notch = headLen * 0.78

  const baseX = x2 - ux * headLen
  const baseY = y2 - uy * headLen
  const notchX = x2 - ux * notch
  const notchY = y2 - uy * notch

  const p1x = baseX + px * halfW
  const p1y = baseY + py * halfW
  const p2x = baseX - px * halfW
  const p2y = baseY - py * halfW

  return {
    valid: true,
    shaftX2: notchX,
    shaftY2: notchY,
    headPoints: `${x2.toFixed(1)},${y2.toFixed(1)} ${p1x.toFixed(1)},${p1y.toFixed(1)} ${notchX.toFixed(1)},${notchY.toFixed(1)} ${p2x.toFixed(1)},${p2y.toFixed(1)}`,
    midX: (x1 + x2) / 2,
    midY: (y1 + y2) / 2
  }
}

const getAnnotationTagPos = (anno: any) => {
  const sw = svgSize.value.width
  const sh = svgSize.value.height
  const ax = (anno.coord_x || 0) * sw
  const ay = (anno.coord_y || 0) * sh
  const aw = (anno.width || 0) * sw
  const ah = (anno.height || 0) * sh

  let anchorX = ax
  let anchorY = ay
  if (anno.annotation_type === 'RECT' || anno.annotation_type === 'CLOUD') {
    anchorX = Math.min(ax, ax + aw)
    anchorY = Math.min(ay, ay + ah)
  }

  const content = anno.content || ''
  const label = `[${anno.status === 'RESOLVED' ? '已整改' : '待改'}] ${content.slice(0, 14)}${content.length > 14 ? '...' : ''}`
  const width = Math.min(240, Math.max(96, label.length * 11 + 22))
  const x = Math.max(8, Math.min(sw - width - 28, anchorX))
  const preferredY = anno.annotation_type === 'ARROW' ? anchorY - 26 : anchorY - 24
  const y = preferredY < 6 ? Math.min(sh - 28, anchorY + 6) : preferredY
  return { x, y, width, label }
}

const getTextCalloutLayout = (anno: any) => {
  const sw = svgSize.value.width
  const sh = svgSize.value.height
  const px = Math.max(10, Math.min(sw - 10, (anno.coord_x || 0) * sw))
  const py = Math.max(10, Math.min(sh - 10, (anno.coord_y || 0) * sh))
  const prefix = anno.status === 'RESOLVED' ? '[已整改] ' : '[待改] '
  const raw = prefix + (anno.content || '')
  const display = raw.length > 20 ? `${raw.slice(0, 20)}...` : raw
  const cardW = Math.min(260, Math.max(118, display.length * 11 + 26))
  const cardH = 28
  const boxX = px + 12 + cardW + 24 <= sw ? px + 12 : Math.max(8, px - 12 - cardW)
  const boxY = Math.max(6, Math.min(sh - cardH - 6, py - cardH / 2))
  return { px, py, boxX, boxY, cardW, cardH, display }
}

const getSelectedPopoverStyle = () => {
  const anno = selectedAnnotation.value
  if (!anno) return {}
  const sw = svgSize.value.width
  const sh = svgSize.value.height
  const popW = 290
  const popH = 190
  let targetX = (anno.coord_x || 0) * sw
  let targetY = (anno.coord_y || 0) * sh
  if (anno.annotation_type === 'RECT' || anno.annotation_type === 'CLOUD') {
    const aw = (anno.width || 0) * sw
    const ah = (anno.height || 0) * sh
    targetX = Math.min(targetX, targetX + aw)
    targetY = Math.max(targetY, targetY + ah) + 8
  } else if (anno.annotation_type === 'ARROW') {
    targetY += 14
  } else {
    targetY += 20
  }
  const left = Math.max(12, Math.min(sw - popW - 12, targetX))
  let top = targetY
  if (top + popH > sh - 10) {
    top = Math.max(12, (anno.coord_y || 0) * sh - popH - 12)
  }
  return {
    left: `${Math.round(left)}px`,
    top: `${Math.round(top)}px`,
    width: `${popW}px`
  }
}

const isDrawing = ref(false)
const drawStartX = ref(0)
const drawStartY = ref(0)
const drawCurrentX = ref(0)
const drawCurrentY = ref(0)

const resolvePreviewIds = (target: any): { docId: number | null; revId: number | null } => {
  if (!target) return { docId: null, revId: null }
  // 版本链抽屉传入 { ...doc, ...rev } 时，target.document_id 为图文档主档 ID，target.id 为选中的版本 ID
  if (target.document_id) {
    return {
      docId: Number(target.document_id),
      revId: target.id ? Number(target.id) : null
    }
  }
  // 主表格 / 审批弹窗 / 深层链接传入序列化 Document 时，target.id 为主档 ID，版本 ID 在 current_revision_id
  return {
    docId: target.id ? Number(target.id) : null,
    revId: target.current_revision_id
      ? Number(target.current_revision_id)
      : (target.current_revision?.id ? Number(target.current_revision.id) : null)
  }
}

const fetchAnnotations = async () => {
  if (!currentPreviewDoc.value) return
  const { docId, revId } = resolvePreviewIds(currentPreviewDoc.value)
  if (!docId || !revId) {
    annotations.value = []
    return
  }
  try {
    const res: any = await api.get(`/documents/${docId}/annotations`, {
      params: { doc_revision_id: revId }
    })
    annotations.value = res || []
  } catch (e) {
    // ignore
  }
}

const toggleMarkupMode = async () => {
  selectedAnnotation.value = null
  if (markupMode.value) {
    await nextTick()
    syncSvgSize()
    await fetchAnnotations()
    ElMessage.info('已进入审图标注模式，可直接在图面上划选标记或单击放置文本批注')
  }
}

const onCanvasMouseDown = (e: MouseEvent) => {
  selectedAnnotation.value = null
  if (!markupMode.value || !canEditAnnotations.value) return
  syncSvgSize()
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  drawStartX.value = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  drawStartY.value = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height))
  drawCurrentX.value = drawStartX.value
  drawCurrentY.value = drawStartY.value
  isDrawing.value = true
}

const onCanvasMouseMove = (e: MouseEvent) => {
  if (!isDrawing.value) return
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  drawCurrentX.value = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
  drawCurrentY.value = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height))
}

const onCanvasMouseUp = () => {
  if (!isDrawing.value) return
  isDrawing.value = false
  const dx = drawCurrentX.value - drawStartX.value
  const dy = drawCurrentY.value - drawStartY.value
  if (activeTool.value === 'ARROW') {
    if (Math.hypot(dx, dy) < 0.015) return
  } else if (activeTool.value !== 'TEXT') {
    if (Math.abs(dx) < 0.02 && Math.abs(dy) < 0.02) return
  }

  newAnnoContent.value = ''
  newAnnoDialogVisible.value = true
}

const submitNewAnnotation = async () => {
  if (!newAnnoContent.value.trim()) {
    ElMessage.warning('请输入批注意见内容')
    return
  }
  const { docId, revId } = resolvePreviewIds(currentPreviewDoc.value)
  if (!docId || !revId) {
    ElMessage.error('未识别到当前图纸版本，请关闭后重新打开查图')
    return
  }

  let x = Math.min(drawStartX.value, drawCurrentX.value)
  let y = Math.min(drawStartY.value, drawCurrentY.value)
  let w = Math.abs(drawCurrentX.value - drawStartX.value)
  let h = Math.abs(drawCurrentY.value - drawStartY.value)

  if (activeTool.value === 'ARROW') {
    x = drawStartX.value
    y = drawStartY.value
    w = drawCurrentX.value - drawStartX.value
    h = drawCurrentY.value - drawStartY.value
  } else if (activeTool.value === 'TEXT') {
    x = drawStartX.value
    y = drawStartY.value
    w = 0
    h = 0
  }

  try {
    await api.post(`/documents/${docId}/annotations`, {
      doc_revision_id: revId,
      annotation_type: activeTool.value,
      coord_x: x,
      coord_y: y,
      width: w,
      height: h,
      content: newAnnoContent.value,
      color: activeColor.value,
      status: 'OPEN'
    })
    ElMessage.success('审图批注已成功登记并留痕！')
    newAnnoDialogVisible.value = false
    await fetchAnnotations()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.response?.data?.msg || e.message || '保存批注失败')
  }
}

const selectAnnotation = (anno: any) => {
  selectedAnnotation.value = anno
}

const resolveAnnotation = async (anno: any) => {
  try {
    await api.put(`/documents/annotations/${anno.id}`, {
      status: 'RESOLVED'
    })
    ElMessage.success('已标记该项审图意见为整改闭环！')
    anno.status = 'RESOLVED'
    if (selectedAnnotation.value?.id === anno.id) {
      selectedAnnotation.value = { ...anno, status: 'RESOLVED' }
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.response?.data?.msg || e.message || '操作失败')
  }
}

const deleteAnnotation = async (anno: any) => {
  try {
    await api.delete(`/documents/annotations/${anno.id}`)
    ElMessage.success('批注已删除')
    if (selectedAnnotation.value?.id === anno.id) {
      selectedAnnotation.value = null
    }
    await fetchAnnotations()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.response?.data?.msg || e.message || '删除失败')
  }
}

const confirmDeleteAnnotation = async (anno: any) => {
  try {
    await ElMessageBox.confirm(
      '确定要删除这条审图标注吗？删除后不可恢复。',
      '删除审图标注',
      {
        type: 'warning',
        confirmButtonText: '确定删除',
        cancelButtonText: '取消'
      }
    )
    await deleteAnnotation(anno)
  } catch {
    // 用户取消删除
  }
}

// 阶段 2.3: 多版本比对与装配爆炸图 BOM 透视 (委托子组件)
const compareAndAssemblyRef = ref<InstanceType<typeof DocCompareAndAssemblyModals> | null>(null)

const openCompareDialog = (doc: any) => {
  compareAndAssemblyRef.value?.openCompareDialog(doc)
}

const openAssemblyDrawer = (doc: any) => {
  compareAndAssemblyRef.value?.openAssemblyDrawer(doc)
}

const documents = ref<any[]>([])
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

const currentStageTab = ref('ALL')

const searchForm = ref({
  keyword: '',
  doc_type: '',
  security_level: '',
  temp_status: '',
  project_no: ''
})

const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return token ? { Authorization: 'Bearer ' + token } : {}
})

const formData = ref<any>({
  id: null,
  doc_code: '',
  doc_name: '',
  doc_type: '2D_CAD',
  drawing_stage: 'STANDARD',
  temp_status: 'ACTIVE',
  project_no: '',
  customer_name: '',
  security_level: 'INTERNAL',
  cad_software: 'CAXA',
  cad_drawing_type: 'PART_DRAWING',
  notes: '',
  file_name: '',
  file_path: '',
  file_size: 0,
  file_ext: '',
  file_hash: '',
  preview_url: '',
  companion_3d_url: '',
  revision: 'A',
  lifecycle_state: 'DRAFT'
})

const formRules = {
  doc_code: [{ required: true, message: '请输入图文档编码', trigger: 'blur' }],
  doc_name: [{ required: true, message: '请输入文档名称', trigger: 'blur' }],
  cad_software: [{ required: true, message: '请选择CAD设计软件', trigger: 'change' }]
}

// 阶段二期深化: 三阶段生命周期与非标进主物料建档 (委托子组件)
const stageLifecycleRef = ref<InstanceType<typeof DocStageLifecycleModals> | null>(null)

const handleShelve = (row: any) => stageLifecycleRef.value?.handleShelve(row)
const openReactivateDialog = (row: any) => stageLifecycleRef.value?.openReactivateDialog(row)
const openCloneDialog = (row: any) => stageLifecycleRef.value?.openCloneDialog(row)
const openPromoteDialog = (row: any) => stageLifecycleRef.value?.openPromoteDialog(row)
const openCreateMaterialDialog = (row: any) => stageLifecycleRef.value?.openCreateMaterialDialog(row)

// 快速生成非标作业号辅助方法
const fetchNextTaskNo = async (isPart: boolean) => {
  try {
    const res: any = await api.get('/documents/next-task-no', { params: { is_part: isPart } })
    return res?.task_no || ''
  } catch (e) {
    ElMessage.error('获取非标作业号失败')
    return ''
  }
}

const handleQuickGenProjectNo = async (command: string) => {
  const code = await fetchNextTaskNo(command === 'PART')
  if (code) {
    formData.value.project_no = code
    ElMessage.success(`已生成${command === 'PART' ? '特殊配件' : '特殊整机'}非标作业号: ${code}`)
  }
}

// 预览与受控盖章/会签栏相关
const previewDialogVisible = ref(false)
const isPreviewFullscreen = ref(false)
const currentPreviewDoc = ref<any>(null)
const showStamp = ref(true)
const showSignBlock = ref(true)
const isSignBlockCollapsed = ref(false)

// 会签审批流、受控发放、改版派生与版本链抽屉 (委托子组件)
const workflowModalsRef = ref<InstanceType<typeof DocWorkflowAndRevisionModals> | null>(null)

const openApprovalDialog = (row: any, targetRevId?: number) => workflowModalsRef.value?.openApprovalDialog(row, targetRevId)
const openDistributeDialog = (row: any, targetRevId?: number) => workflowModalsRef.value?.openDistributeDialog(row, targetRevId)
const openReviseDialog = (row: any) => workflowModalsRef.value?.openReviseDialog(row)
const openRevisionsDrawer = (row: any) => workflowModalsRef.value?.openRevisionsDrawer(row)

const onDocumentDistributed = (payload: { docId: number; distributeDepts: string[]; signRecords?: any }) => {
  if (currentPreviewDoc.value && resolvePreviewIds(currentPreviewDoc.value).docId === payload.docId) {
    currentPreviewDoc.value.distribute_depts = payload.distributeDepts
    if (payload.signRecords) {
      currentPreviewDoc.value.sign_records = payload.signRecords
    }
  }
}

const fetchDocuments = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/documents', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        doc_type: searchForm.value.doc_type || undefined,
        security_level: searchForm.value.security_level || undefined,
        drawing_stage: currentStageTab.value !== 'ALL' ? currentStageTab.value : undefined,
        temp_status: searchForm.value.temp_status || undefined,
        project_no: searchForm.value.project_no || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    documents.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e: any) {
    ElMessage.error('加载图文档列表失败')
  } finally {
    loading.value = false
  }
}

const handleStageTabChange = () => {
  pagination.value.page = 1
  fetchDocuments()
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.doc_type = ''
  searchForm.value.security_level = ''
  searchForm.value.temp_status = ''
  searchForm.value.project_no = ''
  pagination.value.page = 1
  fetchDocuments()
}

const getCADTagType = (soft: string) => {
  if (soft === 'CAXA') return 'primary'
  if (soft === 'SOLIDWORKS') return 'success'
  if (soft === 'AUTOCAD') return 'warning'
  return 'info'
}

const getStateTag = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: 'success',
    DRAFT: 'warning',
    IN_REVIEW: 'danger',
    OBSOLETE: 'info'
  }
  return map[state] || 'info'
}

const getStateName = (state: string) => {
  const map: Record<string, string> = {
    RELEASED: '已发布生效',
    DRAFT: '设计草稿',
    IN_REVIEW: '会签审批中',
    OBSOLETE: '已废弃'
  }
  return map[state] || state || '草稿'
}

const getSecurityTag = (sec: string) => {
  const map: Record<string, string> = {
    PUBLIC: 'success',
    INTERNAL: 'primary',
    CONFIDENTIAL: 'danger'
  }
  return map[sec] || 'info'
}

const getSecurityName = (sec: string) => {
  const map: Record<string, string> = {
    PUBLIC: '内部公开',
    INTERNAL: '内部受控',
    CONFIDENTIAL: '核心商密'
  }
  return map[sec] || sec
}

const formatFileSize = (bytes: number) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i]
}

const formatTime = (timeStr: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
}

const PREVIEW_2D_EXT_LIST = ['.pdf', '.png', '.jpg', '.jpeg', '.svg', '.webp', '.gif']
const MODEL_3D_EXT_LIST = ['.glb', '.gltf', '.stl']

const extractPathExt = (urlOrPath?: string) => {
  if (!urlOrPath) return ''
  const clean = urlOrPath.split('?')[0].trim().toLowerCase()
  const dotIdx = clean.lastIndexOf('.')
  return dotIdx >= 0 ? clean.slice(dotIdx) : ''
}

const isIframePreviewable = (url?: string) => {
  const ext = extractPathExt(url)
  return PREVIEW_2D_EXT_LIST.includes(ext)
}

const isDirectWeb3DFormat = (ext?: string) => {
  if (!ext) return false
  return MODEL_3D_EXT_LIST.includes(ext.toLowerCase())
}

const isImageFile = (ext?: string) => {
  if (!ext) return false
  return ['.png', '.jpg', '.jpeg', '.svg', '.webp', '.gif'].includes(ext.toLowerCase())
}

const getCadGuideTitle = (doc: any) => {
  if (!doc?.file_path) return '该图文档尚未挂载物理图纸与预览件'
  if (is3DFormat(doc?.file_ext) || doc?.companion_3d_url) {
    return '当前三维模型尚未配置二维 PDF 平面图'
  }
  return 'CAD 专有图样需配套轻量化 PDF 预览'
}

const getCadGuideSubTitle = (doc: any) => {
  if (!doc?.file_path) {
    return `图文档 [${doc?.doc_code || ''} ${doc?.doc_name || ''}] (Rev ${doc?.revision || 'A'}) 暂无物理源文件，点击下方按钮可直接补传伴生 PDF 预览件或 3D 模型并持久保存！`
  }
  if (is3DFormat(doc?.file_ext) || doc?.companion_3d_url) {
    return `当前主文件为 [${doc?.file_name}]，可点击“打开 3D 数字视窗”交互查看三维结构；如需二维平面工程图线上查阅与审图标注，请点击下方补传伴生 PDF 预览件！`
  }
  return `当前文件为 ${doc?.cad_software || 'CAD'} 格式 [${doc?.file_name}]。因浏览器原生渲染限制，请在 CAD 软件中导出同名轻量化 3D 模型 (.glb/.stl) 或 PDF 补传，即可在此处免插件高清查图！`
}

// 获取带身份鉴权与密级校验的安全文件访问 URL (支持在线查图与文件下载)
const getSecureFileUrl = (urlOrPath?: string, isDownload = false) => {
  if (!urlOrPath) return ''
  const filename = urlOrPath.split('/').pop()?.split('?')[0]
  if (!filename) return ''
  const token = localStorage.getItem('token') || ''
  const disposition = isDownload ? 'attachment' : 'inline'
  return `/api/v1/documents/file/${filename}?token=${token}&disposition=${disposition}`
}

// 下载处理 (全链路安全鉴权 + 核心商密 CONFIDENTIAL 密级卡控拦截)
const handleDownload = async (row: any) => {
  const filePath = row?.file_path || row?.preview_url
  if (!filePath) {
    ElMessage.warning('当前图档未上传物理图纸文件')
    return
  }
  const filename = filePath.split('/').pop()?.split('?')[0]
  if (!filename) return

  try {
    const res: any = await api.get(`/documents/file/${filename}`, {
      params: { disposition: 'attachment' },
      responseType: 'blob'
    })
    const blob = new Blob([res])
    const downloadUrl = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = downloadUrl
    link.download = row.file_name || filename
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    window.URL.revokeObjectURL(downloadUrl)
    ElMessage.success('图纸文件安全校验通过，已成功下载')
  } catch (e: any) {
    if (e.response?.data instanceof Blob) {
      const reader = new FileReader()
      reader.onload = () => {
        try {
          const errObj = JSON.parse(reader.result as string)
          ElMessage.error(errObj.detail || '下载被拦截：无密级下载权限')
        } catch {
          ElMessage.error('该图纸为核心商密 (CONFIDENTIAL) 级文件，您的账号权限受控，禁止直接下载！')
        }
      }
      reader.readAsText(e.response.data)
    } else {
      ElMessage.error(e.response?.data?.detail || e.message || '该图纸为核心商密 (CONFIDENTIAL) 级文件，您的账号权限受控，禁止直接下载！')
    }
  }
}

// 上传处理
const handleUploadSuccess = (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || '文件上传被拦截')
    return
  }
  const data = res?.data || res
  formData.value.file_name = data.file_name
  formData.value.file_path = data.file_path
  formData.value.file_size = data.file_size
  formData.value.file_ext = data.file_ext
  formData.value.file_hash = data.file_hash
  formData.value.cad_software = data.cad_software || formData.value.cad_software
  formData.value.cad_drawing_type = data.cad_drawing_type || formData.value.cad_drawing_type
  if (!formData.value.doc_code && data.suggested_doc_code) {
    formData.value.doc_code = data.suggested_doc_code
  }
  const extLower = (data.file_ext || '').toLowerCase()
  if (MODEL_3D_EXT_LIST.includes(extLower)) {
    formData.value.companion_3d_url = data.companion_3d_url || data.file_path
  } else if (extLower === '.pdf' || data.is_previewable) {
    formData.value.preview_url = data.preview_url || data.file_path
  }
  ElMessage.success('图纸文件入库规范校验通过，上传就绪！')
}

const handlePreviewUploadSuccess = (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || 'PDF 预览件上传失败')
    return
  }
  const data = res?.data || res
  const extLower = (data.file_ext || '').toLowerCase()
  if (!['.pdf', '.png', '.jpg', '.jpeg', '.svg', '.webp'].includes(extLower)) {
    ElMessage.warning('伴生预览件仅支持 PDF 或图片格式，请勿在此处上传 3D 模型或 CAD 源文件')
    return
  }
  formData.value.preview_url = data.preview_url || data.file_path
  // 若主源文件尚未挂载，直接以该 PDF/图片作为主图纸
  if (!formData.value.file_path) {
    formData.value.file_name = data.file_name
    formData.value.file_path = data.file_path
    formData.value.file_size = data.file_size
    formData.value.file_ext = data.file_ext
    formData.value.file_hash = data.file_hash
    formData.value.cad_software = extLower === '.pdf' ? 'PDF' : 'IMAGE'
    if (!formData.value.doc_code && data.suggested_doc_code) {
      formData.value.doc_code = data.suggested_doc_code
    }
  }
  ElMessage.success('轻量化 PDF 预览件已关联就绪！')
}

const handleUploadError = (err: any) => {
  ElMessage.error(err.message || '文件上传失败，请检查网络或后端服务')
}

const supplementUploading = ref(false)

const handleSupplementCompanionUpload = async (options: any, kind: '2d' | '3d') => {
  const file: File | undefined = options?.file
  if (!file || !currentPreviewDoc.value) {
    options?.onError?.(new Error('缺少待上传文件或当前图文档上下文'))
    return
  }
  const { docId, revId } = resolvePreviewIds(currentPreviewDoc.value)
  if (!docId || !revId) {
    ElMessage.error('未识别到图文档主档或版本 ID，请关闭重开后再试')
    options?.onError?.(new Error('Missing docId or revId'))
    return
  }
  const ext = extractPathExt(file.name)
  const allowedExts = kind === '3d' ? MODEL_3D_EXT_LIST : ['.pdf', '.png', '.jpg', '.jpeg', '.svg', '.webp']
  if (!allowedExts.includes(ext)) {
    const msg = kind === '3d'
      ? '伴生 3D 模型仅支持 .glb, .gltf, .stl 格式'
      : '伴生二维预览件仅支持 .pdf, .png, .jpg, .jpeg, .svg, .webp 格式'
    ElMessage.warning(msg)
    options?.onError?.(new Error(msg))
    return
  }

  supplementUploading.value = true
  try {
    const fd = new FormData()
    fd.append('file', file)
    const endpoint = kind === '3d'
      ? `/documents/${docId}/revisions/${revId}/companion-3d`
      : `/documents/${docId}/revisions/${revId}/companion-preview`
    const res: any = await api.post(endpoint, fd)

    // 仅在后端确认落库后同步更新前端当前预览状态与列表行
    currentPreviewDoc.value = {
      ...currentPreviewDoc.value,
      preview_url: res?.preview_url ?? currentPreviewDoc.value.preview_url,
      companion_3d_url: res?.companion_3d_url ?? currentPreviewDoc.value.companion_3d_url,
      file_name: res?.file_name ?? currentPreviewDoc.value.file_name,
      file_path: res?.file_path ?? currentPreviewDoc.value.file_path,
      file_size: res?.file_size ?? currentPreviewDoc.value.file_size,
      file_ext: res?.file_ext ?? currentPreviewDoc.value.file_ext,
      file_hash: res?.file_hash ?? currentPreviewDoc.value.file_hash
    }

    if (res?.document && res?.is_current !== false) {
      const idx = documents.value.findIndex((item: any) => item.id === docId)
      if (idx >= 0) {
        documents.value[idx] = res.document
      }
    }
    await fetchDocuments()

    ElMessage.success(
      kind === '3d'
        ? '伴生 3D 模型补传并保存成功！可直接点击“打开 3D 数字视窗”查看'
        : '伴生 PDF 预览件补传并保存成功，已自动加载！'
    )
    options?.onSuccess?.(res)
  } catch (e: any) {
    const errMsg = e?.response?.data?.detail || e?.response?.data?.msg || e?.message || '更新预览件失败'
    ElMessage.error(errMsg)
    options?.onError?.(e)
  } finally {
    supplementUploading.value = false
  }
}

// 打开在线查图看板
const openPreviewDialog = async (row: any) => {
  currentPreviewDoc.value = { ...row }
  annotations.value = []
  selectedAnnotation.value = null
  isDrawing.value = false
  showStamp.value = true
  showSignBlock.value = true
  isSignBlockCollapsed.value = false
  previewDialogVisible.value = true
  await nextTick()
  syncSvgSize()

  // 若图纸已有发布/审批，拉取最新 sign_records 确保签署数据完整
  const { docId, revId } = resolvePreviewIds(row)
  if (docId && revId && (row.lifecycle_state === 'RELEASED' || row.lifecycle_state === 'IN_REVIEW')) {
    try {
      const statusRes: any = await api.get(`/documents/${docId}/revisions/${revId}/approval-status`)
      if (statusRes?.sign_records) {
        currentPreviewDoc.value.sign_records = statusRes.sign_records
      }
      if (statusRes?.distribute_depts) {
        currentPreviewDoc.value.distribute_depts = statusRes.distribute_depts
      }
    } catch (e) {
      // ignore
    }
  }
  await fetchAnnotations()
}

const togglePreviewFullscreen = () => {
  isPreviewFullscreen.value = !isPreviewFullscreen.value
}

const openInNewTab = (url: string) => {
  if (!url) return
  if (currentPreviewDoc.value && !isIframePreviewable(currentPreviewDoc.value.preview_url) && !isImageFile(currentPreviewDoc.value.file_ext)) {
    ElMessage.info('CAD 专有图样需先补传伴生 PDF 预览件后方可在浏览器独立标签页查图')
    return
  }
  const secureUrl = getSecureFileUrl(url, false)
  if (secureUrl) {
    window.open(secureUrl, '_blank')
  }
}

// 新建与编辑
const openAddDialog = () => {
  isEdit.value = false
  formData.value = {
    id: null,
    doc_code: '',
    doc_name: '',
    doc_type: '2D_CAD',
    drawing_stage: currentStageTab.value !== 'ALL' ? currentStageTab.value : 'STANDARD',
    temp_status: 'ACTIVE',
    project_no: '',
    customer_name: '',
    cad_software: 'CAXA',
    cad_drawing_type: 'PART_DRAWING',
    security_level: 'INTERNAL',
    notes: '',
    file_name: '',
    file_path: '',
    file_size: 0,
    file_ext: '',
    file_hash: '',
    preview_url: '',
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
      // 智能兜底：若用户仅上传了 PDF 预览件而未传 CAD 源实体文件，以该 PDF 自动填充主文件挂载
      if (!formData.value.file_path && formData.value.preview_url) {
        formData.value.file_path = formData.value.preview_url
        if (!formData.value.file_name) {
          formData.value.file_name = formData.value.doc_name ? `${formData.value.doc_name}.pdf` : '工程图纸.pdf'
        }
        formData.value.file_ext = '.pdf'
      }

      saving.value = true
      try {
        if (isEdit.value) {
          await api.put(`/documents/${formData.value.id}`, formData.value)
          ElMessage.success('图文档主档更新成功')
        } else {
          await api.post('/documents', formData.value)
          ElMessage.success('新建图文档主档及初始版本 Rev A 成功')
        }
        dialogVisible.value = false
        fetchDocuments()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '操作失败')
      } finally {
        saving.value = false
      }
    }
  })
}

// 快速发布
const handleQuickRelease = (row: any) => {
  ElMessageBox.confirm(
    `确认发布图文档 [${row.doc_code}] 的当前版本 [Rev ${row.revision || 'A'}] 吗？\n发布后该图纸文件与工程属性将物理锁定不可原地修改！`,
    '图文档发布确认 (Freeze on Release)',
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
      await api.post(`/documents/${row.id}/revisions/${revId}/release`, {})
      ElMessage.success(`图文档版本 [Rev ${row.revision || 'A'}] 已成功发布生效并锁定！`)
      fetchDocuments()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '发布失败')
    }
  })
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要软删除图文档 "${row.doc_name} (${row.doc_code})" 及其全部历史版本吗？`, '删除提示', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/documents/${row.id}`)
      ElMessage.success('删除成功')
      fetchDocuments()
    } catch (e: any) {
      ElMessage.error('删除失败: ' + (e.response?.data?.detail || e.message))
    }
  })
}

// 钉钉待办/工作通知深层链接直达解析与弹窗自动唤起
const checkRouteParams = async () => {
  const docId = route.query.doc_id ? Number(route.query.doc_id) : null
  const revId = route.query.rev_id ? Number(route.query.rev_id) : null
  const tab = (route.query.tab as string) || ''
  if (!docId) return

  try {
    const res: any = await api.get(`/documents/${docId}`)
    if (!res || !res.id) return

    let targetDoc = {
      ...res,
      document_id: res.id,
      current_revision_id: revId || res.current_revision_id
    }
    if (revId && Array.isArray(res.revisions)) {
      const matchRev = res.revisions.find((r: any) => r.id === revId)
      if (matchRev) {
        targetDoc = {
          ...targetDoc,
          ...matchRev,
          id: res.id,
          document_id: res.id,
          current_revision_id: matchRev.id
        }
      }
    }

    // 表格同步过滤定位，确保用户关闭弹窗后背景表格第一行依然是此图纸
    if (res.doc_code) {
      searchForm.value.keyword = res.doc_code
      currentStageTab.value = 'ALL'
    }

    if (tab === 'distribute') {
      await openDistributeDialog(targetDoc, revId || undefined)
    } else if (tab === 'preview') {
      await openPreviewDialog(targetDoc)
    } else if (tab === 'approval') {
      await openApprovalDialog(targetDoc, revId || undefined)
    } else {
      // 智能识别：若图纸在会签中或草稿待审，自动唤起审批会签弹窗
      if (targetDoc.lifecycle_state === 'IN_REVIEW' || targetDoc.lifecycle_state === 'DRAFT') {
        await openApprovalDialog(targetDoc, revId || undefined)
      } else {
        // 检查是否有关联的发放待办
        const targetRevId = revId || targetDoc.current_revision_id
        if (targetRevId) {
          try {
            const statusRes: any = await api.get(`/documents/${targetDoc.id}/revisions/${targetRevId}/approval-status`)
            if (statusRes?.can_distribute) {
              await openDistributeDialog(targetDoc, targetRevId)
              return
            }
          } catch (e) {
            // ignore
          }
        }
        // 默认打开审批会签看板
        await openApprovalDialog(targetDoc, revId || undefined)
      }
    }
  } catch (e) {
    console.warn('钉钉待办/消息深层路由直达解析失败:', e)
  }
}

onMounted(async () => {
  if (route.query.doc_id) {
    await checkRouteParams()
  }
  if (route.query.action === 'distribute') {
    const targetJob = (route.query.project_no as string) || (route.query.job_no as string) || ''
    openTechDistributeDialog(targetJob)
  }
  await fetchDocuments()
})

// 监听路由参数变化（支持在图文档界面连续点击不同钉钉通知/待办时无刷新切换）
watch(
  () => [route.query.doc_id, route.query.rev_id, route.query.tab],
  ([newDocId]) => {
    if (newDocId) {
      checkRouteParams()
    }
  }
)

watch(
  [previewDialogVisible, markupMode, isPreviewFullscreen],
  async () => {
    await nextTick()
    syncSvgSize()
    if (previewContainerRef.value && typeof ResizeObserver !== 'undefined') {
      if (!previewResizeObserver) {
        previewResizeObserver = new ResizeObserver(() => {
          syncSvgSize()
        })
      }
      previewResizeObserver.disconnect()
      previewResizeObserver.observe(previewContainerRef.value)
    }
  }
)
</script>

<style scoped>
/* 阶段 2.3: Visual PLM 与审图标注样式 */
.markup-toolbar-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 12px;
  background-color: #f4f6f8;
  border-bottom: 1px solid #e4e7ed;
}

.tool-group {
  display: flex;
  align-items: center;
  gap: 6px;
}

.tool-label {
  font-size: 12px;
  color: #606266;
  font-weight: 600;
}

.tool-tip {
  font-size: 12px;
  flex: 1;
}

.annotation-overlay-svg {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 10;
  cursor: crosshair;
}

.annotation-group {
  cursor: pointer;
}

.annotation-group:hover rect,
.annotation-group:hover path,
.annotation-group.is-selected rect,
.annotation-group.is-selected path {
  stroke-width: 3;
}

.annotation-group.is-selected {
  filter: drop-shadow(0 0 5px rgba(64, 158, 255, 0.55));
}

.anno-quick-del {
  cursor: pointer;
  opacity: 0.85;
  transition: opacity 0.15s, transform 0.15s;
}

.annotation-group:hover .anno-quick-del,
.annotation-group.is-selected .anno-quick-del {
  opacity: 1;
}

.anno-text-tag {
  pointer-events: none;
}

.anno-popover-card {
  position: absolute;
  z-index: 20;
  background: rgba(255, 255, 255, 0.98);
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  box-shadow: 0 10px 28px rgba(15, 23, 42, 0.22);
  padding: 12px;
  cursor: default;
}

.anno-popover-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 8px;
}

.anno-popover-tags {
  display: flex;
  align-items: center;
  gap: 6px;
}

.anno-popover-content {
  font-size: 13px;
  line-height: 1.55;
  color: #1e293b;
  word-break: break-word;
  margin-bottom: 8px;
  max-height: 84px;
  overflow-y: auto;
}

.anno-popover-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #64748b;
  padding-bottom: 8px;
  border-bottom: 1px solid #f1f5f9;
  margin-bottom: 8px;
}

.anno-popover-actions {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.anno-list-box {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.anno-card {
  border-left: 4px solid #f56c6c;
}

.anno-card.is-resolved {
  border-left: 4px solid #67c23a;
  opacity: 0.8;
}

.anno-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.anno-author {
  font-size: 11px;
  color: #909399;
}

.anno-content {
  font-size: 13px;
  color: #303133;
  margin-bottom: 8px;
}

.anno-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}

.document-page {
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

.file-link-box {
  display: flex;
  align-items: center;
  gap: 4px;
}

.file-link {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
}

.file-link:hover {
  text-decoration: underline;
}

.pagination-box {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.compact-uploader :deep(.el-upload-dragger) {
  padding: 16px 10px;
}

.compact-uploader .el-icon--upload {
  font-size: 32px;
  margin-bottom: 4px;
}

.preview-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #f5f7fa;
  padding: 10px 16px;
  border-radius: 6px;
  margin-bottom: 12px;
}

.preview-container {
  position: relative;
  min-height: 72vh;
  background: #2b2b2b;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  transition: all 0.2s ease-in-out;
}

.preview-container.is-fullscreen {
  min-height: calc(100vh - 125px);
  height: calc(100vh - 125px);
  border-radius: 0;
}

/* 高保真红色双圈工程受控章叠加层 */
.controlled-stamp-overlay {
  position: absolute;
  top: 24px;
  right: 32px;
  pointer-events: none;
  z-index: 25;
  transform: rotate(-12deg);
  filter: drop-shadow(0 2px 8px rgba(207, 19, 34, 0.35));
  user-select: none;
}

/* 电子会签签署栏与受控分发凭证浮层 */
.sign-block-overlay {
  position: absolute;
  bottom: 16px;
  right: 16px;
  z-index: 30;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  box-shadow: 0 4px 18px rgba(0, 0, 0, 0.2);
  min-width: 440px;
  max-width: 620px;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  pointer-events: auto;
}

.sign-block-overlay.is-collapsed {
  min-width: 280px;
}

.sign-block-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f8f9fb;
  border-bottom: 1px solid #ebeef5;
  border-top-left-radius: 8px;
  border-top-right-radius: 8px;
}

.sign-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.sign-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sign-block-body {
  padding: 10px 12px;
}

.sign-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
}

.sign-table td {
  border: 1px solid #e4e7ed;
  padding: 6px 8px;
  vertical-align: middle;
}

.st-label {
  width: 72px;
  background: #f5f7fa;
  color: #606266;
  font-weight: 600;
  text-align: center;
}

.st-val {
  color: #303133;
}

.st-time {
  color: #909399;
  margin-left: 6px;
  font-size: 11px;
}

.reviewers-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px;
}

.reviewer-item {
  display: inline-flex;
  align-items: center;
  gap: 2px;
}

.distribute-depts-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
}

.pdf-viewer-box {
  width: 100%;
  height: 75vh;
  transition: all 0.2s ease-in-out;
}

.pdf-viewer-box.is-fullscreen {
  height: calc(100vh - 125px);
}

.pdf-frame {
  width: 100%;
  height: 100%;
  border: none;
}

:deep(.drawing-preview-dialog.is-fullscreen .el-dialog__body) {
  padding: 8px 14px 14px;
}

.image-viewer-box {
  width: 100%;
  height: 72vh;
  display: flex;
  align-items: center;
  justify-content: center;
}

.cad-guide-box {
  background: #fff;
  width: 100%;
  height: 72vh;
  display: flex;
  align-items: center;
  justify-content: center;
}

.uploaded-badge {
  margin-top: 6px;
}

.stage-nav-bar {
  margin-bottom: 14px;
}

.stage-nav-bar :deep(.el-radio-button__inner) {
  padding: 10px 22px;
  font-size: 14px;
}

/* 手机端适配（≤767px）：搜索区纵向堆叠、阶段页签横向滚动、卡片列表 */
@media (max-width: 767px) {
  .stage-nav-bar {
    overflow-x: auto;
    -webkit-overflow-scrolling: touch;
  }

  .stage-nav-bar :deep(.el-radio-group) {
    display: inline-flex;
    flex-wrap: nowrap;
  }

  .stage-nav-bar :deep(.el-radio-button__inner) {
    padding: 8px 12px;
    font-size: 13px;
    white-space: nowrap;
  }

  .search-card :deep(.el-form--inline .el-form-item) {
    display: block;
    width: 100%;
    margin-right: 0;
  }

  .search-card :deep(.el-form-item__content) {
    width: 100%;
  }

  .search-card :deep(.el-input),
  .search-card :deep(.el-select) {
    width: 100% !important;
  }

  .search-card :deep(.el-form-item .el-button) {
    margin-bottom: 8px;
  }

  .table-card :deep(.el-card__header) {
    padding: 10px 12px;
  }

  .table-header-box {
    flex-wrap: wrap;
    gap: 6px;
  }

  .mobile-doc-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
  }

  .mobile-doc-card {
    border: 1px solid #e4e7ed;
    border-radius: 8px;
    padding: 12px;
    background: #fff;
  }

  .mdc-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }

  .mdc-code {
    font-weight: 700;
    color: #409eff;
    font-size: 14px;
    word-break: break-all;
  }

  .mdc-name {
    margin-top: 6px;
    font-size: 14px;
    line-height: 1.4;
    color: #303133;
  }

  .mdc-meta {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
  }

  .mdc-proj {
    font-family: monospace;
    font-weight: 700;
    color: #e6a23c;
    font-size: 12px;
  }

  .mdc-file {
    margin-top: 8px;
    font-size: 12px;
    color: #606266;
    word-break: break-all;
  }

  .mdc-time {
    margin-top: 6px;
    font-size: 12px;
    color: #909399;
  }

  .mdc-actions {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    margin-top: 10px;
  }

  .mdc-actions .el-button {
    margin-left: 0;
  }
}
</style>
