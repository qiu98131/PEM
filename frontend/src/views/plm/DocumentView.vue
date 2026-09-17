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
            placeholder="搜索图文档编码、名称、图号"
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
          </div>
          <el-tag
            type="info"
            effect="plain"
          >
            CAD入库规范校验 · 伴生PDF轻量预览 · 会签工作流直连 · 版本发布锁定
          </el-tag>
        </div>
      </template>

      <el-table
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
                v-if="row.preview_url"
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
                v-if="formData.preview_url"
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

    <!-- 图纸受控发放向导弹窗 -->
    <el-dialog
      v-model="distributeDialogVisible"
      :title="`图纸受控发放 — [${currentDistributeDoc?.doc_code}] ${currentDistributeDoc?.doc_name} (Rev ${currentDistributeDoc?.revision})`"
      width="680px"
      destroy-on-close
    >
      <div v-loading="distributeLoading">
        <el-alert
          title="受控发放规则：图纸经会签与技术主管批准发布后，由发起人勾选受控发放的目标生产车间与质保职能部门。确认后将固化受控印章编号并向各部门负责人推送钉钉协同待办/通知，严禁非受控外发或使用作废旧版！"
          type="success"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <!-- 签审完成链条看板卡片 -->
        <el-card
          shadow="never"
          style="margin-bottom: 16px; background: #fbfdff; border: 1px solid #e4e7ed;"
        >
          <div style="font-weight: 600; font-size: 14px; margin-bottom: 10px; color: #303133; display: flex; justify-content: space-between;">
            <span><el-icon><Tickets /></el-icon> 签审归档快照</span>
            <el-tag
              type="danger"
              effect="plain"
              size="small"
            >
              受控编号: {{ currentDistributeDoc?.sign_records?.stamp?.stamp_no || ('CTRL-' + currentDistributeDoc?.doc_code) }}
            </el-tag>
          </div>
          <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; font-size: 13px;">
            <div>
              <span style="color: #909399;">编制人员：</span>
              <strong>{{ currentDistributeDoc?.sign_records?.designer?.name || currentDistributeDoc?.created_by || '设计员' }}</strong>
            </div>
            <div>
              <span style="color: #909399;">会签审查：</span>
              <strong>{{ (currentDistributeDoc?.sign_records?.reviewers || []).map((r: any) => r.name).join('、') || '工艺会签组' }}</strong>
            </div>
            <div>
              <span style="color: #909399;">终审批准：</span>
              <strong>{{ currentDistributeDoc?.sign_records?.approver?.name || '技术主管' }}</strong>
            </div>
          </div>
        </el-card>

        <el-form label-width="120px">
          <el-form-item
            label="受控发放部门"
            required
          >
            <div style="width: 100%;">
              <div style="margin-bottom: 8px; display: flex; gap: 8px;">
                <el-button
                  size="small"
                  type="primary"
                  plain
                  @click="selectAllWorkshops"
                >
                  全选生产车间
                </el-button>
                <el-button
                  size="small"
                  type="success"
                  plain
                  @click="selectAllQualityAndDepts"
                >
                  全选质保与职能
                </el-button>
                <el-button
                  size="small"
                  @click="clearDistributeDepts"
                >
                  清空
                </el-button>
              </div>

              <!-- 分组复选框 -->
              <el-checkbox-group
                v-model="distributeDepts"
                style="display: flex; flex-wrap: wrap; gap: 12px 16px;"
              >
                <el-checkbox
                  v-for="dept in departmentOptions"
                  :key="dept.id || dept.name"
                  :label="dept.name"
                >
                  <span style="font-weight: 500;">{{ dept.name }}</span>
                  <small
                    v-if="dept.manager_name"
                    style="color: #909399; margin-left: 4px;"
                  >({{ dept.manager_name }})</small>
                </el-checkbox>
              </el-checkbox-group>

              <div
                v-if="!distributeDepts.length"
                style="color: #f56c6c; font-size: 12px; margin-top: 6px;"
              >
                * 请至少勾选一个图纸受控发放目标部门
              </div>
            </div>
          </el-form-item>

          <el-form-item label="受控通知附言">
            <el-input
              v-model="distributeNotes"
              type="textarea"
              :rows="2"
              placeholder="填写给各车间负责人的工程受控图纸下发说明（选填）"
            />
          </el-form-item>

          <el-form-item label="协同推送渠道">
            <div style="display: flex; align-items: center; gap: 16px;">
              <el-tag type="primary">
                <el-icon><Bell /></el-icon> 钉钉工作通知 (ActionCard 深层直达)
              </el-tag>
              <el-tag type="success">
                <el-icon><Tickets /></el-icon> 制造中心受控台账登记
              </el-tag>
            </div>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <el-button @click="distributeDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="distributing"
          :disabled="!distributeDepts.length"
          @click="submitDistribute"
        >
          确认受控发放并推送通知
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
            v-if="currentPreviewDoc?.preview_url || isImageFile(currentPreviewDoc?.file_ext)"
            size="small"
            type="success"
            plain
            @click="openInNewTab(currentPreviewDoc?.preview_url || currentPreviewDoc?.file_path)"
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
            v-if="currentPreviewDoc?.lifecycle_state === 'RELEASED' || currentPreviewDoc?.lifecycle_state === 'OBSOLETE'"
            style="color:#e6a23c;"
          >
            🔒 本版本已发布锁定，历史批注为只读归档模式
          </span>
          <span
            v-else
            style="color:#409eff;"
          >
            💡 鼠标在图面拖拽即可划定批注范围并录入审查意见
          </span>
        </div>

        <el-button
          size="small"
          type="primary"
          link
          @click="annotationDrawerVisible = true"
        >
          <el-icon><Tickets /></el-icon> 批注清单 ({{ annotations.length }})
        </el-button>
      </div>

      <!-- 预览主体 -->
      <div
        :class="['preview-container', { 'is-fullscreen': isPreviewFullscreen }]"
        @mousedown="onCanvasMouseDown"
        @mousemove="onCanvasMouseMove"
        @mouseup="onCanvasMouseUp"
      >
        <!-- 审图标注 SVG 矢量叠加层 -->
        <svg
          v-if="markupMode"
          class="annotation-overlay-svg"
        >
          <!-- 既有批注渲染 -->
          <g
            v-for="anno in annotations"
            :key="anno.id"
            class="annotation-group"
            @click.stop="selectAnnotation(anno)"
          >
            <!-- 矩形 -->
            <rect
              v-if="anno.annotation_type === 'RECT'"
              :x="`${anno.coord_x * 100}%`"
              :y="`${anno.coord_y * 100}%`"
              :width="`${anno.width * 100}%`"
              :height="`${anno.height * 100}%`"
              :stroke="anno.color"
              stroke-width="2"
              fill="rgba(245, 108, 108, 0.1)"
              stroke-dasharray="4"
            />
            <!-- 云线 -->
            <rect
              v-else-if="anno.annotation_type === 'CLOUD'"
              :x="`${anno.coord_x * 100}%`"
              :y="`${anno.coord_y * 100}%`"
              :width="`${anno.width * 100}%`"
              :height="`${anno.height * 100}%`"
              :stroke="anno.color"
              stroke-width="2.5"
              fill="rgba(230, 162, 60, 0.12)"
              rx="10"
              ry="10"
              stroke-dasharray="6,3"
            />
            <!-- 箭头与指示线 -->
            <g v-else-if="anno.annotation_type === 'ARROW'">
              <line
                :x1="`${anno.coord_x * 100}%`"
                :y1="`${anno.coord_y * 100}%`"
                :x2="`${(anno.coord_x + anno.width) * 100}%`"
                :y2="`${(anno.coord_y + anno.height) * 100}%`"
                :stroke="anno.color"
                stroke-width="2.5"
              />
              <circle
                :cx="`${(anno.coord_x + anno.width) * 100}%`"
                :cy="`${(anno.coord_y + anno.height) * 100}%`"
                r="4"
                :fill="anno.color"
              />
            </g>
            <!-- 文本 -->
            <text
              :x="`${anno.coord_x * 100}%`"
              :y="`${(anno.coord_y * 100) - 1}%`"
              :fill="anno.color"
              font-size="12"
              font-weight="bold"
              class="anno-text-tag"
            >
              [{{ anno.status === 'RESOLVED' ? '已整改' : '待改' }}] {{ anno.content.substring(0, 15) }}
            </text>
          </g>

          <!-- 正在绘制的动态矩形 -->
          <rect
            v-if="isDrawing"
            :x="`${Math.min(drawStartX, drawCurrentX) * 100}%`"
            :y="`${Math.min(drawStartY, drawCurrentY) * 100}%`"
            :width="`${Math.abs(drawCurrentX - drawStartX) * 100}%`"
            :height="`${Math.abs(drawCurrentY - drawStartY) * 100}%`"
            :stroke="activeColor"
            stroke-width="2"
            fill="rgba(64, 158, 255, 0.15)"
            stroke-dasharray="3,3"
          />
        </svg>
        <!-- 1. 若有 PDF 预览件，嵌入原生 PDF 高清交互 (全鉴权安全流) -->
        <div
          v-if="currentPreviewDoc?.preview_url"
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

        <!-- 3. 若为 CAD 专有格式 (EXB / SLDPRT) 且尚未上传伴生 PDF -->
        <div
          v-else
          class="cad-guide-box"
        >
          <el-result
            icon="info"
            :title="is3DFormat(currentPreviewDoc?.file_ext) ? 'CAD 三维模型需配套轻量化 3D 或 PDF 查图' : 'CAD 专有图样需配套轻量化 PDF 预览'"
            :sub-title="`当前文件为 ${currentPreviewDoc?.cad_software || 'CAD'} 格式 [${currentPreviewDoc?.file_name}]。因浏览器原生渲染限制，请在 CAD 软件中导出同名轻量化 3D 模型 (.glb/.stl) 或 PDF 补传，即可在此处免插件高清查图！`"
          >
            <template #extra>
              <div style="display: flex; gap: 12px; justify-content: center; flex-wrap: wrap;">
                <el-upload
                  v-if="is3DFormat(currentPreviewDoc?.file_ext)"
                  action="/api/v1/documents/upload"
                  :headers="uploadHeaders"
                  :show-file-list="false"
                  :on-success="handleSupplementPreviewSuccess"
                >
                  <el-button type="success">
                    <el-icon><Box /></el-icon> 补传伴生 3D 模型 (.glb/.stl)
                  </el-button>
                </el-upload>
                <el-upload
                  action="/api/v1/documents/upload"
                  :headers="uploadHeaders"
                  :show-file-list="false"
                  :on-success="handleSupplementPreviewSuccess"
                >
                  <el-button :type="is3DFormat(currentPreviewDoc?.file_ext) ? 'default' : 'success'">
                    <el-icon><UploadFilled /></el-icon> 补传伴生 PDF 预览件
                  </el-button>
                </el-upload>
                <el-button
                  v-if="currentPreviewDoc?.companion_3d_url || is3DFormat(currentPreviewDoc?.file_ext)"
                  type="warning"
                  plain
                  @click="openThreeDViewer(currentPreviewDoc)"
                >
                  <el-icon><Box /></el-icon> 打开 3D 数字视窗
                </el-button>
                <el-button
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

    <!-- 工作流会签审批弹窗 -->
    <el-dialog
      v-model="approvalDialogVisible"
      :title="currentApprovalDoc?.lifecycle_state === 'RELEASED'
        ? `图文档审批历程与流转记录 — [${currentApprovalDoc?.doc_code}] ${currentApprovalDoc?.doc_name} (Rev ${currentApprovalDoc?.revision})`
        : `图文档会签审批 — [${currentApprovalDoc?.doc_code}] ${currentApprovalDoc?.doc_name} (Rev ${currentApprovalDoc?.revision})`"
      width="680px"
      destroy-on-close
    >
      <div v-loading="approvalLoading">
        <!-- 快捷查图看板入口与图样基础信息 -->
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px; background: #f8f9fb; padding: 10px 14px; border-radius: 6px; border: 1px solid #ebeef5;">
          <div style="display: flex; align-items: center; gap: 8px;">
            <el-tag
              size="small"
              :type="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW' ? 'warning' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? 'success' : 'info')"
            >
              {{ currentApprovalDoc?.lifecycle_state === 'IN_REVIEW' ? '会签审批中' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '已发布生效' : currentApprovalDoc?.lifecycle_state) }}
            </el-tag>
            <span style="font-weight: 600; color: #303133; font-size: 14px;">{{ currentApprovalDoc?.doc_code }}</span>
            <span style="color: #606266; font-size: 13px;">{{ currentApprovalDoc?.doc_name }}</span>
          </div>
          <el-button
            type="primary"
            link
            :icon="View"
            @click="openPreviewDialog(currentApprovalDoc)"
          >
            在线审查图纸 / 查看受控签署
          </el-button>
        </div>

        <el-alert
          v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'"
          title="发起审批后，图纸将进入《PLM 图文档会签与发布审批流》（工艺与标准化审查 → 技术部主管批准），审核通过后自动发布生效并锁定。"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <div v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'">
          <el-form label-width="110px">
            <el-form-item label="会签审查人员">
              <el-select
                v-model="approvalReviewerIds"
                multiple
                filterable
                collapse-tags
                collapse-tags-tooltip
                placeholder="请选择工艺与标准化会签人员（可多选，并行会签）"
                style="width: 100%;"
              >
                <el-option
                  v-for="u in candidateUsers"
                  :key="u.id"
                  :label="`${u.name} (${u.role_name || u.dept_name || '工程师'})`"
                  :value="u.id"
                />
              </el-select>
              <div style="font-size: 12px; color: #909399; margin-top: 4px;">
                💡 选定多人时将同时派发钉钉待办，需全员签署通过后才流转终审；若未选择则默认由工艺标准化角色代办。
              </div>
            </el-form-item>

            <el-form-item label="技术部终审人">
              <el-select
                v-model="approvalApproverId"
                filterable
                clearable
                placeholder="请选择技术部主管/总工终审批准人（选填）"
                style="width: 100%;"
              >
                <el-option
                  v-for="u in candidateUsers"
                  :key="u.id"
                  :label="`${u.name} (${u.role_name || u.dept_name || '技术主管'})`"
                  :value="u.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="送审设计说明">
              <el-input
                v-model="approvalSubmitNotes"
                type="textarea"
                rows="3"
                placeholder="填写本次图纸设计编制说明或改版要点，提请工艺与主管会签"
              />
            </el-form-item>
          </el-form>
        </div>

        <div v-else-if="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW' || currentApprovalDoc?.lifecycle_state === 'RELEASED'">
          <!-- 归档/发放状态卡片 (已发布状态专属) -->
          <div
            v-if="currentApprovalDoc?.lifecycle_state === 'RELEASED'"
            style="margin-bottom: 16px;"
          >
            <el-alert
              :title="approvalStatusData?.can_distribute ? '本图纸已通过技术部主管终审批准！当前待发起人执行车间受控发放。' : '本图纸已完成工艺会签、主管终审与车间受控发放，全流程归档生效！'"
              :type="approvalStatusData?.can_distribute ? 'warning' : 'success'"
              show-icon
              :closable="false"
            />
            <div style="display: flex; flex-wrap: wrap; gap: 16px; margin-top: 10px; background: #fafafa; padding: 10px 14px; border-radius: 6px; border: 1px solid #ebeef5; font-size: 13px;">
              <div>
                <span style="color: #909399;">受控编号：</span>
                <el-tag
                  size="small"
                  type="danger"
                  effect="plain"
                  style="font-weight: 700;"
                >
                  {{ currentApprovalDoc?.sign_records?.stamp?.stamp_no || approvalStatusData?.sign_records?.stamp?.stamp_no || ('CTRL-' + currentApprovalDoc?.doc_code) }}
                </el-tag>
              </div>
              <div>
                <span style="color: #909399;">生效时间：</span>
                <strong>{{ formatTime(currentApprovalDoc?.effective_date || approvalStatusData?.instance?.end_time) }}</strong>
              </div>
              <div>
                <span style="color: #909399;">受控发放车间：</span>
                <el-tag
                  v-for="d in (currentApprovalDoc?.distribute_depts || approvalStatusData?.distribute_depts || [])"
                  :key="d"
                  size="small"
                  type="success"
                  style="margin-right: 4px;"
                >
                  {{ d }}
                </el-tag>
                <span
                  v-if="!(currentApprovalDoc?.distribute_depts?.length || approvalStatusData?.distribute_depts?.length)"
                  style="color: #e6a23c;"
                >待发放</span>
              </div>
            </div>
          </div>

          <div class="workflow-steps-box">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 14px;">
              <span style="font-weight: 600; color: #303133;">
                {{ currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '全流程审批流转时序记录' : '当前审批流转进度' }}
              </span>
              <el-tag
                size="small"
                :type="approvalStatusData?.instance?.status === 'PASSED' ? 'success' : (approvalStatusData?.instance?.status === 'REJECTED' ? 'danger' : 'warning')"
              >
                {{ approvalStatusData?.instance?.status === 'PASSED' ? '流程已归档生效' : (approvalStatusData?.instance?.status === 'REJECTED' ? '流程已驳回' : (approvalStatusData?.instance?.current_node_name || '流转中')) }}
              </el-tag>
            </div>
            <el-timeline>
              <el-timeline-item
                timestamp="发起编制送审"
                placement="top"
                type="success"
              >
                <el-card
                  shadow="never"
                  style="padding: 6px 10px;"
                >
                  <div style="display: flex; justify-content: space-between;">
                    <span>发起编制人：<strong>{{ approvalStatusData?.instance?.initiator_name || currentApprovalDoc?.created_by || authStore.user?.name || '-' }}</strong></span>
                    <el-tag
                      size="small"
                      type="success"
                    >
                      已发起
                    </el-tag>
                  </div>
                  <div style="color: #909399; font-size: 12px; margin-top: 4px;">
                    送审时间：{{ approvalStatusData?.instance?.start_time }}
                  </div>
                </el-card>
              </el-timeline-item>
              <el-timeline-item
                v-for="task in approvalStatusData?.tasks || []"
                :key="task.id"
                :timestamp="task.node_name"
                placement="top"
                :type="task.status === 'AGREED' ? 'success' : (task.status === 'REJECTED' ? 'danger' : 'primary')"
              >
                <el-card
                  shadow="never"
                  style="padding: 6px 10px;"
                >
                  <div style="display: flex; justify-content: space-between;">
                    <span>处理人：<strong>{{ task.assignee_name }}</strong></span>
                    <el-tag
                      size="small"
                      :type="task.status === 'AGREED' ? 'success' : (task.status === 'REJECTED' ? 'danger' : 'warning')"
                    >
                      {{ task.status === 'AGREED' ? (task.node_id === 'node_distribute' ? '已发放' : '已同意') : (task.status === 'REJECTED' ? '已驳回' : '待审批') }}
                    </el-tag>
                  </div>
                  <div
                    v-if="task.comment"
                    style="margin-top: 4px; color: #606266; font-size: 13px;"
                  >
                    处理意见：{{ task.comment }}
                  </div>
                  <div
                    v-if="task.finish_time"
                    style="margin-top: 4px; color: #909399; font-size: 12px;"
                  >
                    完成时间：{{ task.finish_time }}
                  </div>
                </el-card>
              </el-timeline-item>
            </el-timeline>
          </div>

          <div v-if="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW'">
            <el-divider content-position="left">
              会签审批动作
            </el-divider>
            <el-alert
              v-if="approvalStatusData?.instance?.current_node_id === 'node_approve_lead'"
              title="💡 您当前处于【技术部主管终审批准】节点。点击【核准批准并发布】后，系统将自动加盖受控签章并转由发起人进行车间受控发放。"
              type="warning"
              show-icon
              :closable="false"
              style="margin-bottom: 12px;"
            />
            <el-form label-width="100px">
              <el-form-item label="审批意见">
                <el-input
                  v-model="approvalComment"
                  type="textarea"
                  placeholder="填写本次审查意见"
                />
              </el-form-item>
            </el-form>
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="approvalDialogVisible = false">
          {{ currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '关闭' : '取消' }}
        </el-button>
        <el-button
          v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'"
          type="primary"
          :loading="approvalSubmitting"
          @click="submitApprovalFlow"
        >
          立即发起送审
        </el-button>
        <template v-else-if="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW'">
          <el-button
            type="danger"
            plain
            :loading="approvalSubmitting"
            @click="executeApproveFlow('REJECT')"
          >
            驳回并退回草稿
          </el-button>
          <el-button
            type="success"
            :loading="approvalSubmitting"
            @click="executeApproveFlow('PASS')"
          >
            {{ approvalStatusData?.instance?.current_node_id === 'node_approve_lead' ? '核准批准并发布' : '会签同意并推进' }}
          </el-button>
        </template>
        <template v-else-if="currentApprovalDoc?.lifecycle_state === 'RELEASED'">
          <el-button
            type="primary"
            plain
            @click="openPreviewDialog(currentApprovalDoc)"
          >
            <el-icon><View /></el-icon> 查看受控图样与签章
          </el-button>
          <el-button
            v-if="approvalStatusData?.can_distribute"
            type="success"
            @click="approvalDialogVisible = false; openDistributeDialog(currentApprovalDoc)"
          >
            <el-icon><Share /></el-icon> 去受控发放
          </el-button>
        </template>
      </template>
    </el-dialog>

    <!-- 图文档改版派生弹窗 -->
    <el-dialog
      v-model="reviseDialogVisible"
      :title="`图文档改版派生 — [${currentReviseDoc?.doc_code}]`"
      width="640px"
      destroy-on-close
    >
      <el-alert
        title="改版派生新图纸版本，原已发布版本不受影响保持可追溯。上传新图纸后可发起会签审批并发布生效。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form
        ref="reviseFormRef"
        :model="reviseForm"
        :rules="reviseRules"
        label-width="115px"
      >
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="新工程版本号"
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
              label="图框更改文件号"
              prop="change_order_no"
            >
              <el-input
                v-model="reviseForm.change_order_no"
                placeholder="如: 2026 设 08"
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
            placeholder="请详细记录本次图纸改版的原因与设计修正要点"
          />
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="新CAD源文件">
              <el-upload
                class="compact-uploader"
                drag
                action="/api/v1/documents/upload"
                :headers="uploadHeaders"
                :show-file-list="false"
                :on-success="handleReviseUploadSuccess"
                :on-error="handleUploadError"
              >
                <el-icon class="el-icon--upload">
                  <UploadFilled />
                </el-icon>
                <div class="el-upload__text">
                  点击或拖拽上传新版 CAD
                </div>
              </el-upload>
              <div
                v-if="reviseForm.file_name"
                class="uploaded-badge"
              >
                <el-tag
                  type="warning"
                  size="default"
                >
                  {{ reviseForm.file_name }} ({{ formatFileSize(reviseForm.file_size) }})
                </el-tag>
              </div>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="新版PDF预览件">
              <el-upload
                class="compact-uploader"
                drag
                action="/api/v1/documents/upload"
                :headers="uploadHeaders"
                :show-file-list="false"
                :on-success="handleRevisePreviewUploadSuccess"
                :on-error="handleUploadError"
              >
                <el-icon
                  class="el-icon--upload"
                  style="color: #67c23a;"
                >
                  <View />
                </el-icon>
                <div class="el-upload__text">
                  拖拽上传新版 PDF 预览件
                </div>
              </el-upload>
              <div
                v-if="reviseForm.preview_url"
                class="uploaded-badge"
              >
                <el-tag
                  type="success"
                  size="default"
                >
                  新版 PDF 已就绪
                </el-tag>
              </div>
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

    <!-- 图文档全生命周期版本链抽屉 -->
    <el-drawer
      v-model="revisionsDrawerVisible"
      :title="`图文档版本链 — [${activeHistoryDoc?.doc_code}] ${activeHistoryDoc?.doc_name}`"
      size="660px"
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
                <div>
                  <el-button
                    v-if="rev.companion_3d_url || is3DFormat(rev.file_ext)"
                    size="small"
                    type="success"
                    plain
                    style="margin-right: 6px;"
                    @click="openThreeDViewer(rev)"
                  >
                    <el-icon><Box /></el-icon> 3D
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    plain
                    @click="openPreviewDrawerRev(rev)"
                  >
                    <el-icon><View /></el-icon> 查阅
                  </el-button>
                  <el-button
                    v-if="rev.flow_instance_id || rev.lifecycle_state !== 'DRAFT'"
                    size="small"
                    type="info"
                    plain
                    @click="openApprovalDialog(activeHistoryDoc, rev.id)"
                  >
                    <el-icon><Tickets /></el-icon> 流程
                  </el-button>
                </div>
              </div>

              <div class="rev-meta-grid">
                <div class="meta-item">
                  <span class="label">更改文件号:</span>
                  <el-tag
                    v-if="rev.change_order_no"
                    size="small"
                    type="primary"
                    effect="plain"
                    style="font-weight: 700;"
                  >
                    {{ rev.change_order_no }}
                  </el-tag>
                  <span v-else>-</span>
                </div>
                <div class="meta-item">
                  <span class="label">挂载文件:</span>
                  <a
                    v-if="rev.file_path"
                    href="javascript:void(0)"
                    class="file-link"
                    @click="handleDownload(rev)"
                  >
                    {{ rev.file_name }} ({{ formatFileSize(rev.file_size) }})
                  </a>
                  <span v-else>-</span>
                </div>
                <div class="meta-item">
                  <span class="label">创建人员:</span> {{ rev.created_by || authStore.user?.name || '-' }}
                </div>
              </div>

              <div
                v-if="rev.file_hash"
                style="margin-top: 6px; font-size: 11px; color: #909399; font-family: monospace;"
              >
                SHA256: {{ rev.file_hash }}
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
            <el-tag
              size="small"
              :type="anno.status === 'RESOLVED' ? 'success' : 'danger'"
            >
              {{ anno.status === 'RESOLVED' ? '已整改闭环' : '待处理意见' }}
            </el-tag>
            <span class="anno-author">{{ anno.created_by }} · {{ formatTime(anno.created_at) }}</span>
          </div>
          <div class="anno-content">
            {{ anno.content }}
          </div>
          <div class="anno-footer">
            <el-button
              v-if="anno.status !== 'RESOLVED' && currentPreviewDoc?.lifecycle_state !== 'RELEASED'"
              type="success"
              link
              size="small"
              @click="resolveAnnotation(anno)"
            >
              <el-icon><Check /></el-icon> 标记为已整改闭环
            </el-button>
            <el-button
              v-if="currentPreviewDoc?.lifecycle_state !== 'RELEASED'"
              type="danger"
              link
              size="small"
              @click="deleteAnnotation(anno)"
            >
              <el-icon><Delete /></el-icon> 移除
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
            {{ activeTool }}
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
            <!-- 底层基准 -->
            <iframe
              v-if="compareData.base_version.preview_url"
              :src="getSecureFileUrl(compareData.base_version.preview_url)"
              class="overlay-base-frame"
              frameborder="0"
            />
            <!-- 顶层对比版通过 opacity 叠放 -->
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

    <!-- 阶段 2.3+ : Three.js 3D 数字样机在线查看弹窗 -->
    <ThreeDViewerDialog
      v-model="threeDDialogVisible"
      :doc-code="threeDDocCode"
      :doc-name="threeDDocName"
      :model-url="threeDModelUrl"
      :file-ext="threeDFileExt"
    />

    <!-- 阶段二期深化: 临时图纸再次来单【唤醒再启用】弹窗 -->
    <el-dialog
      v-model="reactivateDialogVisible"
      :title="`非标图纸再次来单【唤醒再启用】 — [${currentReactivateDoc?.doc_code}]`"
      width="520px"
      destroy-on-close
    >
      <el-alert
        title="唤醒说明：该非标图纸将从【封存休眠】恢复为【执行生效中】，重新开放用于车间生产与投料流转。"
        type="success"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="110px">
        <el-form-item label="新非标作业号">
          <el-input
            v-model="reactivateForm.project_no"
            placeholder="如: T26012(整机) 或 P26012(配件)"
            clearable
            @input="reactivateForm.project_no = (reactivateForm.project_no || '').toUpperCase()"
          >
            <template #append>
              <el-dropdown @command="handleQuickGenReactivateProjectNo">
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
            规则：(T|P) + 年份 + 三位流水（如 T26012、P26012）
          </div>
        </el-form-item>
        <el-form-item label="订货客户名称">
          <el-input
            v-model="reactivateForm.customer_name"
            placeholder="如: 中石化管道分公司"
          />
        </el-form-item>
        <el-form-item label="再启用说明">
          <el-input
            v-model="reactivateForm.notes"
            type="textarea"
            :rows="2"
            placeholder="填写本次同类非标来单复用说明"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reactivateDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitReactivate"
        >
          确认唤醒再启用
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 以图改图派生新临时图弹窗 -->
    <el-dialog
      v-model="cloneDialogVisible"
      :title="`以图改图【派生新非标临时图】 — 基准: [${currentCloneDoc?.doc_code}]`"
      width="580px"
      destroy-on-close
    >
      <el-alert
        title="以图改图机制：基于既有非标图直接派生新非标作业专用的独立主档与首版草稿 (Rev A)，继承原 CAD 与 3D 几何特征以加速改型设计。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="115px">
        <el-form-item
          label="新图文档编码"
          required
        >
          <el-input
            v-model="cloneForm.new_doc_code"
            placeholder="如: JT75.1-NB02"
          />
        </el-form-item>
        <el-form-item label="新图纸名称">
          <el-input
            v-model="cloneForm.new_doc_name"
            placeholder="如: 机身75非标耐蚀接头"
          />
        </el-form-item>
        <el-form-item
          label="目标非标作业号"
          required
        >
          <el-input
            v-model="cloneForm.target_project_no"
            placeholder="如: T26012(整机) 或 P26012(配件)"
            clearable
            @input="cloneForm.target_project_no = (cloneForm.target_project_no || '').toUpperCase()"
          >
            <template #append>
              <el-dropdown @command="handleQuickGenCloneProjectNo">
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
            规则：(T|P) + 年份 + 三位流水（如 T26012、P26012）
          </div>
        </el-form-item>
        <el-form-item label="目标客户全称">
          <el-input
            v-model="cloneForm.target_customer_name"
            placeholder="如: 中国航发商发"
          />
        </el-form-item>
        <el-form-item label="改图设计说明">
          <el-input
            v-model="cloneForm.notes"
            type="textarea"
            :rows="2"
            placeholder="简述本次非标改动内容与工程要求"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="cloneDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitClone"
        >
          确认派生新临时图
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 试制图纸转定型弹窗 -->
    <el-dialog
      v-model="promoteDialogVisible"
      :title="`试制图纸验证合格【申请转定型量产】 — [${currentPromoteDoc?.doc_code}]`"
      width="540px"
      destroy-on-close
    >
      <el-alert
        title="试制转定型：样机通过水压/气密试验验证合格后，将试制图晋升为定型图 (STANDARD)，并自动关联同编码物料主档。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="110px">
        <el-form-item label="定型图纸编码">
          <el-input
            v-model="promoteForm.new_doc_code"
            placeholder="若沿用原试制编码则无需修改"
          />
        </el-form-item>
        <el-form-item
          label="试验验收说明"
          required
        >
          <el-input
            v-model="promoteForm.notes"
            type="textarea"
            :rows="3"
            placeholder="如: 经70MPa保压30min水压试验合格，尺寸公差合格，正式转定型量产"
          />
        </el-form-item>
        <el-form-item label="自动关联物料">
          <el-switch
            v-model="promoteForm.auto_link_material"
            active-text="若存在同编码物料自动挂载受控图档"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="promoteDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          @click="submitPromote"
        >
          确认转为定型图
        </el-button>
      </template>
    </el-dialog>

    <!-- 阶段二期深化: 非标临时图纸进主物料成本建档弹窗 -->
    <el-dialog
      v-model="createMaterialDialogVisible"
      :title="`非标作业图纸【进主物料档案库 (成本核算建档)】 — [${currentMatDoc?.doc_code}]`"
      width="600px"
      destroy-on-close
    >
      <el-alert
        title="成本核算规范：非标图纸对应物料建档至主物料库 (mm_plm_item)，用于生产领料与车间成本归集。零部件自动组装 {作业号}-{零件码}[M]，成台自动组装 {作业号}-{成品码}[-{台号}]。"
        type="warning"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="125px">
        <el-form-item label="当前非标作业号">
          <el-tag
            size="large"
            type="warning"
            effect="dark"
            style="font-family: monospace; font-weight: 700;"
          >
            {{ currentMatDoc?.project_no || '未绑定作业号' }}
          </el-tag>
          <span
            v-if="currentMatDoc?.customer_name"
            style="margin-left: 10px; color: #606266; font-size: 13px;"
          >
            客户: {{ currentMatDoc.customer_name }}
          </span>
        </el-form-item>
        <el-form-item label="图纸/原始代号">
          <span style="font-weight: 600; color: #303133;">{{ currentMatDoc?.doc_code }}</span>
          <span style="margin-left: 8px; color: #909399;">({{ currentMatDoc?.doc_name }})</span>
        </el-form-item>
        <el-form-item
          label="物料形态类型"
          required
        >
          <el-radio-group
            v-model="createMatForm.material_kind"
            @change="updateMatPreviewCode"
          >
            <el-radio-button label="PART">
              零件 / 零部件 (LS/LJ)
            </el-radio-button>
            <el-radio-button label="PRODUCT">
              成台整机 / 成品 (CP)
            </el-radio-button>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          v-if="createMatForm.material_kind === 'PART'"
          label="毛坯/坯料 [M]"
        >
          <el-checkbox
            v-model="createMatForm.is_blank"
            @change="updateMatPreviewCode"
          >
            这是毛坯/坯料（物料编码末尾追加 M，如 {{ currentMatDoc?.project_no || 'T26012' }}-{{ currentMatDoc?.doc_code }}M）
          </el-checkbox>
        </el-form-item>

        <el-form-item
          v-if="createMatForm.material_kind === 'PRODUCT'"
          label="成台台号序号"
        >
          <el-input
            v-model="createMatForm.unit_no"
            placeholder="如: 02 (标识第2台产品，可选)"
            style="width: 220px;"
            clearable
            @input="updateMatPreviewCode"
          />
          <div style="font-size: 11px; color: #909399; margin-top: 2px;">
            留空则为主成台；若填 02 则编码组装为 {{ currentMatDoc?.project_no || 'T26012' }}-{{ currentMatDoc?.doc_code }}-02
          </div>
        </el-form-item>

        <el-form-item label="合成主物料编码">
          <el-input
            v-model="createMatForm.preview_code"
            placeholder="生成物料编码"
            style="font-family: monospace; font-weight: bold; color: #409eff;"
          />
          >
          <el-input
            v-model="createMatForm.unit_no"
            placeholder="如: 02 (标识第2台产品，可选)"
            style="width: 220px;"
            clearable
            @input="updateMatPreviewCode"
          />
          <div style="font-size: 11px; color: #909399; margin-top: 2px;">
            留空则为主成台；若填 02 则编码组装为 {{ currentMatDoc?.project_no || 'T26012' }}-{{ currentMatDoc?.doc_code }}-02
          </div>
        </el-form-item>

        <el-form-item label="合成主物料编码">
          <el-input
            v-model="createMatForm.preview_code"
            placeholder="生成物料编码"
            style="font-family: monospace; font-weight: bold; color: #409eff;"
          />
          <div style="font-size: 12px; color: #67c23a; margin-top: 4px;">
            ✔ 符合企业非标主数据编码规范，确认后将在物料主库中建档并与本图纸受控关联
          </div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createMaterialDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="success"
          :loading="createMatSubmitting"
          @click="submitCreateMaterial"
        >
          确认进主物料建档
        </el-button>
      </template>
    </el-dialog>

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
import { ref, computed, onMounted, watch } from 'vue'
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
  Bell
} from '@element-plus/icons-vue'
import api from '@/api'
import ThreeDViewerDialog from '@/components/ThreeDViewerDialog.vue'

const route = useRoute()
const router = useRouter()

// ==================== 成套技术资料受控发放与车间工单联动 ====================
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

const openTechDistributeDialog = async (targetJobNo?: string) => {
  const initJobNo = targetJobNo || searchForm.value.project_no || (route.query.project_no as string) || (route.query.job_no as string) || ''
  techDistForm.value.job_no = initJobNo
  techDistForm.value.dist_no = ''
  techDistForm.value.title = initJobNo ? `【${initJobNo}】成套技术资料生产制造受控发放包` : ''
  techDistForm.value.target_depts = ['机加车间', '装配车间', '生计部', '物保部', '质保部']
  techDistForm.value.remark = ''
  techDistForm.value.auto_generate_work_orders = true
  techPackageData.value = null
  allPackageDocs.value = []
  selectedPackageDocs.value = []

  techDistributeDialogVisible.value = true

  if (initJobNo) {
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

    // 组装扁平明细列表
    const combined: any[] = []
    ;(res.mechanical_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '机械' }))
    ;(res.electrical_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '电气自动化' }))
    ;(res.general_docs || []).forEach((d: any) => combined.push({ ...d, group_type: '综合图样' }))
    allPackageDocs.value = combined

    // 获取建议发放单号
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

    // 默认全选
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
    await fetchDocuments()

    ElMessageBox.confirm(
      `受控发放成功！已正式下发 ${payload.items.length} 份图样至 [${payload.target_depts.join(', ')}]，` +
      `已自动驱动生成 ${res?.work_orders_count || 0} 笔车间加工/装配工单。
是否立即前往查看作业号全价值链全景视图？`,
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

const openDistHistoryDrawer = async () => {
  distHistoryDrawerVisible.value = true
  distHistoryJobNo.value = searchForm.value.project_no || ''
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

const isDrawing = ref(false)
const drawStartX = ref(0)
const drawStartY = ref(0)
const drawCurrentX = ref(0)
const drawCurrentY = ref(0)

const fetchAnnotations = async () => {
  if (!currentPreviewDoc.value) return
  try {
    const res: any = await api.get(`/documents/${currentPreviewDoc.value.document_id || currentPreviewDoc.value.id}/annotations`, {
      params: { doc_revision_id: currentPreviewDoc.value.id || currentPreviewDoc.value.current_revision_id }
    })
    annotations.value = res || []
  } catch (e) {
    // ignore
  }
}

const toggleMarkupMode = async () => {
  if (markupMode.value) {
    await fetchAnnotations()
    ElMessage.info('已进入审图标注模式，可直接在图面上划选标记并批注意见')
  }
}

const onCanvasMouseDown = (e: MouseEvent) => {
  if (!markupMode.value) return
  if (currentPreviewDoc.value?.lifecycle_state === 'RELEASED' || currentPreviewDoc.value?.lifecycle_state === 'OBSOLETE') {
    return
  }
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  drawStartX.value = (e.clientX - rect.left) / rect.width
  drawStartY.value = (e.clientY - rect.top) / rect.height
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
  const w = Math.abs(drawCurrentX.value - drawStartX.value)
  const h = Math.abs(drawCurrentY.value - drawStartY.value)
  if (w < 0.02 && h < 0.02) return // 拖拽过小忽略

  newAnnoContent.value = ''
  newAnnoDialogVisible.value = true
}

const submitNewAnnotation = async () => {
  if (!newAnnoContent.value.trim()) {
    ElMessage.warning('请输入批注意见内容')
    return
  }
  const x = Math.min(drawStartX.value, drawCurrentX.value)
  const y = Math.min(drawStartY.value, drawCurrentY.value)
  const w = Math.abs(drawCurrentX.value - drawStartX.value)
  const h = Math.abs(drawCurrentY.value - drawStartY.value)

  try {
    const docId = currentPreviewDoc.value.document_id || currentPreviewDoc.value.id
    const revId = currentPreviewDoc.value.id || currentPreviewDoc.value.current_revision_id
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
    ElMessage.error(e.response?.data?.msg || '保存批注失败')
  }
}

const selectAnnotation = (anno: any) => {
  ElMessage.info(`【批注】${anno.content} (作者: ${anno.created_by})`)
}

const resolveAnnotation = async (anno: any) => {
  try {
    await api.put(`/documents/annotations/${anno.id}`, {
      status: 'RESOLVED'
    })
    ElMessage.success('已标记该项审图意见为整改闭环！')
    anno.status = 'RESOLVED'
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '操作失败')
  }
}

const deleteAnnotation = async (anno: any) => {
  try {
    await api.delete(`/documents/annotations/${anno.id}`)
    ElMessage.success('批注已删除')
    await fetchAnnotations()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '删除失败')
  }
}

// 阶段 2.3: 多版本并排工程比对 (Drawing Version Diff) 状态与逻辑
const compareDialogVisible = ref(false)
const compareDoc = ref<any>(null)
const docRevisionsList = ref<any[]>([])
const selectedBaseRevId = ref<number | null>(null)
const selectedCompareRevId = ref<number | null>(null)
const compareMode = ref('SIDE')
const overlayOpacity = ref(50)
const compareData = ref<any>(null)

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
  } catch (e) {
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

// 阶段 2.3: 装配爆炸图透视与 BOM 树联动 (Assembly Perspective)
const assemblyDrawerVisible = ref(false)
const activeAssemblyDoc = ref<any>(null)
const assemblyBOMItems = ref<any[]>([])

const openAssemblyDrawer = async (doc: any) => {
  activeAssemblyDoc.value = doc
  assemblyDrawerVisible.value = true
  // 模拟装配图配套结构位号
  assemblyBOMItems.value = [
    { position_no: 'POS-01', code: 'JT-VALVE-BODY', name: '高压阀体母体', qty: 1.0, stock: 12 },
    { position_no: 'POS-02', code: 'JT-SEAL-O-RING', name: '全氟醚高压密封圈', qty: 4.0, stock: 45 },
    { position_no: 'POS-03', code: 'JT-PLUNGER-70M', name: '陶瓷高压柱塞芯', qty: 3.0, stock: 8 },
    { position_no: 'POS-04', code: 'JT-BOLT-M16', name: '12.9级高强紧固螺栓', qty: 12.0, stock: 150 }
  ]
}

const onSelectBOMItem = (row: any) => {
  if (row) {
    ElMessage.info(`选中装配位号 [${row.position_no}] 零件: ${row.name} (在库结存 ${row.stock} 件)`)
  }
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

// 阶段二期深化: 临时图纸休眠/再启用/派生/转定型状态
const reactivateDialogVisible = ref(false)
const currentReactivateDoc = ref<any>(null)
const reactivateForm = ref({
  project_no: '',
  customer_name: '',
  notes: '同类非标订货再次启用'
})

const cloneDialogVisible = ref(false)
const currentCloneDoc = ref<any>(null)
const cloneForm = ref({
  target_project_no: '',
  target_customer_name: '',
  new_doc_code: '',
  new_doc_name: '',
  notes: ''
})

const promoteDialogVisible = ref(false)
const currentPromoteDoc = ref<any>(null)
const promoteForm = ref({
  new_doc_code: '',
  notes: '样机试验验收合格，正式转定型量产图纸',
  auto_link_material: true
})

// 封存休眠
const handleShelve = (row: any) => {
  ElMessageBox.prompt('请输入项目交付结项封存休眠原因：', `非标图纸封存休眠 [${row.doc_code}]`, {
    confirmButtonText: '确定封存',
    cancelButtonText: '取消',
    inputValue: '项目产品已按单验收交付，图纸封存休眠备用',
    inputPattern: /\S+/,
    inputErrorMessage: '原因不能为空'
  }).then(async ({ value }) => {
    try {
      await api.post(`/documents/${row.id}/shelve`, { reason: value })
      ElMessage.success(`图纸 [${row.doc_code}] 已成功封存休眠，已暂停车间生产投料调用！`)
      fetchDocuments()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '封存操作失败')
    }
  }).catch(() => {})
}

// 唤醒再启用
const openReactivateDialog = (row: any) => {
  currentReactivateDoc.value = row
  reactivateForm.value = {
    project_no: '',
    customer_name: row.customer_name || '',
    notes: '同类非标订货再次启用'
  }
  reactivateDialogVisible.value = true
}

const submitReactivate = async () => {
  if (!currentReactivateDoc.value) return
  try {
    await api.post(`/documents/${currentReactivateDoc.value.id}/reactivate`, {
      project_no: reactivateForm.value.project_no || undefined,
      customer_name: reactivateForm.value.customer_name || undefined,
      notes: reactivateForm.value.notes
    })
    ElMessage.success(`非标图纸 [${currentReactivateDoc.value.doc_code}] 已成功唤醒并重新启用！`)
    reactivateDialogVisible.value = false
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '再启用失败')
  }
}

// 以图改图派生新临时图
const openCloneDialog = (row: any) => {
  currentCloneDoc.value = row
  cloneForm.value = {
    target_project_no: '',
    target_customer_name: '',
    new_doc_code: `${row.doc_code}-01`,
    new_doc_name: `${row.doc_name} (非标改制)`,
    notes: `以图纸 [${row.doc_code}] 为基线改制派生`
  }
  cloneDialogVisible.value = true
}

const submitClone = async () => {
  if (!currentCloneDoc.value) return
  if (!cloneForm.value.target_project_no) {
    ElMessage.warning('请输入目标非标作业号')
    return
  }
  if (!cloneForm.value.new_doc_code) {
    ElMessage.warning('请输入新图纸编码')
    return
  }
  try {
    await api.post(`/documents/${currentCloneDoc.value.id}/clone-project`, {
      target_project_no: cloneForm.value.target_project_no,
      target_customer_name: cloneForm.value.target_customer_name,
      new_doc_code: cloneForm.value.new_doc_code,
      new_doc_name: cloneForm.value.new_doc_name,
      notes: cloneForm.value.notes
    })
    ElMessage.success(`成功从 [${currentCloneDoc.value.doc_code}] 派生新非标临时图 [${cloneForm.value.new_doc_code}]！`)
    cloneDialogVisible.value = false
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '派生失败')
  }
}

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

const handleQuickGenReactivateProjectNo = async (command: string) => {
  const code = await fetchNextTaskNo(command === 'PART')
  if (code) {
    reactivateForm.value.project_no = code
    ElMessage.success(`已生成新非标作业号: ${code}`)
  }
}

const handleQuickGenCloneProjectNo = async (command: string) => {
  const code = await fetchNextTaskNo(command === 'PART')
  if (code) {
    cloneForm.value.target_project_no = code
    ElMessage.success(`已生成目标非标作业号: ${code}`)
  }
}

// 非标图纸进主物料成本核算建档
const createMaterialDialogVisible = ref(false)
const createMatSubmitting = ref(false)
const currentMatDoc = ref<any>(null)
const createMatForm = ref({
  material_kind: 'PART',
  is_blank: false,
  unit_no: '',
  preview_code: ''
})

const updateMatPreviewCode = () => {
  if (!currentMatDoc.value) return
  const taskNo = (currentMatDoc.value.project_no || 'T26012').trim().toUpperCase()
  const docCode = (currentMatDoc.value.doc_code || '').trim().toUpperCase()

  if (createMatForm.value.material_kind === 'PRODUCT') {
    if (createMatForm.value.unit_no && createMatForm.value.unit_no.trim()) {
      const unit = createMatForm.value.unit_no.trim().padStart(2, '0')
      createMatForm.value.preview_code = `${taskNo}-${docCode}-${unit}`
    } else {
      createMatForm.value.preview_code = `${taskNo}-${docCode}`
    }
  } else {
    const blankSuffix = createMatForm.value.is_blank ? 'M' : ''
    createMatForm.value.preview_code = `${taskNo}-${docCode}${blankSuffix}`
  }
}

const openCreateMaterialDialog = (row: any) => {
  currentMatDoc.value = row
  const isProd = row.cad_drawing_type === 'ASSEMBLY_DRAWING' || row.doc_type === '3D_MODEL'
  createMatForm.value = {
    material_kind: isProd ? 'PRODUCT' : 'PART',
    is_blank: false,
    unit_no: '',
    preview_code: ''
  }
  updateMatPreviewCode()
  createMaterialDialogVisible.value = true
}

const submitCreateMaterial = async () => {
  if (!currentMatDoc.value) return
  createMatSubmitting.value = true
  try {
    const res: any = await api.post(`/documents/${currentMatDoc.value.id}/create-material`, {
      is_product: createMatForm.value.material_kind === 'PRODUCT',
      is_blank: createMatForm.value.is_blank,
      unit_no: createMatForm.value.unit_no || undefined,
      custom_code: createMatForm.value.preview_code || undefined
    })
    ElMessage.success(res?.msg || '非标主物料建档成功！已成功建立成本归集通道')
    createMaterialDialogVisible.value = false
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '进主物料建档失败')
  } finally {
    createMatSubmitting.value = false
  }
}

// 试制转定型
const openPromoteDialog = (row: any) => {
  currentPromoteDoc.value = row
  promoteForm.value = {
    new_doc_code: row.doc_code,
    notes: '样机试验验收合格，正式转定型量产图纸',
    auto_link_material: true
  }
  promoteDialogVisible.value = true
}

const submitPromote = async () => {
  if (!currentPromoteDoc.value) return
  try {
    await api.post(`/documents/${currentPromoteDoc.value.id}/promote`, {
      new_doc_code: promoteForm.value.new_doc_code,
      notes: promoteForm.value.notes,
      auto_link_material: promoteForm.value.auto_link_material
    })
    ElMessage.success(`试制图纸 [${currentPromoteDoc.value.doc_code}] 已成功转为定型量产图纸！`)
    promoteDialogVisible.value = false
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || e.response?.data?.detail || '转定型失败')
  }
}

// 预览与受控盖章/会签栏相关
const previewDialogVisible = ref(false)
const isPreviewFullscreen = ref(false)
const currentPreviewDoc = ref<any>(null)
const showStamp = ref(true)
const showSignBlock = ref(true)
const isSignBlockCollapsed = ref(false)

// 审批流相关 (支持多人并行会签)
const approvalDialogVisible = ref(false)
const approvalLoading = ref(false)
const approvalSubmitting = ref(false)
const currentApprovalDoc = ref<any>(null)
const approvalSubmitNotes = ref('')
const approvalComment = ref('会签审查合格，准予发布')
const approvalStatusData = ref<any>(null)
const approvalReviewerIds = ref<number[]>([])
const approvalApproverId = ref<number | null>(null)
const candidateUsers = ref<any[]>([])

// 受控发放相关
const distributeDialogVisible = ref(false)
const distributeLoading = ref(false)
const distributing = ref(false)
const currentDistributeDoc = ref<any>(null)
const distributeDepts = ref<string[]>([])
const distributeNotes = ref('请各车间遵照最新受控工程图样安排生产与检验')
const departmentOptions = ref<any[]>([])
const workCenterOptions = ref<string[]>([])

// 改版相关
const reviseDialogVisible = ref(false)
const revising = ref(false)
const currentReviseDoc = ref<any>(null)
const reviseFormRef = ref()
const reviseForm = ref({
  new_revision: 'B',
  change_order_no: '',
  notes: '',
  file_name: '',
  file_path: '',
  file_size: 0,
  file_ext: '',
  file_hash: '',
  cad_software: 'CAXA',
  preview_url: '',
  companion_3d_url: ''
})

const reviseRules = {
  new_revision: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// 版本链历史抽屉
const revisionsDrawerVisible = ref(false)
const revisionsLoading = ref(false)
const activeHistoryDoc = ref<any>(null)
const historyRevisions = ref<any[]>([])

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

const isImageFile = (ext: string) => {
  if (!ext) return false
  return ['.png', '.jpg', '.jpeg', '.svg', '.gif'].includes(ext.toLowerCase())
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
  if (data.file_ext === '.pdf' || data.preview_url) {
    formData.value.preview_url = data.preview_url || data.file_path
  }
  if (data.file_ext === '.glb' || data.file_ext === '.gltf' || data.file_ext === '.stl') {
    formData.value.companion_3d_url = data.preview_url || data.file_path
  }
  ElMessage.success('图纸文件入库规范校验通过，上传就绪！')
}

const handlePreviewUploadSuccess = (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || 'PDF 预览件上传失败')
    return
  }
  const data = res?.data || res
  formData.value.preview_url = data.file_path
  // 若主源文件尚未挂载，直接以该 PDF 作为主图纸
  if (!formData.value.file_path) {
    formData.value.file_name = data.file_name
    formData.value.file_path = data.file_path
    formData.value.file_size = data.file_size
    formData.value.file_ext = data.file_ext
    formData.value.file_hash = data.file_hash
    formData.value.cad_software = 'PDF'
    if (!formData.value.doc_code && data.suggested_doc_code) {
      formData.value.doc_code = data.suggested_doc_code
    }
  }
  ElMessage.success('轻量化 PDF 预览件已关联就绪！')
}

const handleUploadError = (err: any) => {
  ElMessage.error(err.message || '文件上传失败，请检查网络或后端服务')
}

const handleReviseUploadSuccess = (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || '新版文件上传失败')
    return
  }
  const data = res?.data || res
  reviseForm.value.file_name = data.file_name
  reviseForm.value.file_path = data.file_path
  reviseForm.value.file_size = data.file_size
  reviseForm.value.file_ext = data.file_ext
  reviseForm.value.file_hash = data.file_hash
  reviseForm.value.cad_software = data.cad_software || reviseForm.value.cad_software
  if (data.file_ext === '.pdf' || data.preview_url) {
    reviseForm.value.preview_url = data.preview_url || data.file_path
  }
  if (data.file_ext === '.glb' || data.file_ext === '.gltf' || data.file_ext === '.stl') {
    reviseForm.value.companion_3d_url = data.preview_url || data.file_path
  }
  ElMessage.success('新版图纸文件规范校验通过')
}

const handleRevisePreviewUploadSuccess = (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || '新版 PDF 上传失败')
    return
  }
  const data = res?.data || res
  reviseForm.value.preview_url = data.file_path
  if (!reviseForm.value.file_path) {
    reviseForm.value.file_name = data.file_name
    reviseForm.value.file_path = data.file_path
    reviseForm.value.file_size = data.file_size
    reviseForm.value.file_ext = data.file_ext
    reviseForm.value.file_hash = data.file_hash
  }
  ElMessage.success('新版 PDF 预览件已挂载就绪')
}

const handleSupplementPreviewSuccess = async (res: any) => {
  if (res?.code && res.code !== 0 && res.code !== 200) {
    ElMessage.error(res.msg || '补传失败')
    return
  }
  const data = res?.data || res
  if (!currentPreviewDoc.value) return
  try {
    const is3D = ['.glb', '.gltf', '.stl'].includes(data.file_ext)
    const updatePayload: any = {}
    if (is3D) {
      updatePayload.companion_3d_url = data.preview_url || data.file_path
      currentPreviewDoc.value.companion_3d_url = updatePayload.companion_3d_url
    } else {
      updatePayload.preview_url = data.file_path
      currentPreviewDoc.value.preview_url = data.file_path
    }
    if (!currentPreviewDoc.value.file_path) {
      updatePayload.file_path = data.file_path
      updatePayload.file_name = data.file_name
      updatePayload.file_size = data.file_size
      updatePayload.file_ext = data.file_ext
    }
    await api.put(`/documents/${currentPreviewDoc.value.id}`, updatePayload)
    if (!currentPreviewDoc.value.file_path) {
      currentPreviewDoc.value.file_path = data.file_path
      currentPreviewDoc.value.file_name = data.file_name
    }
    ElMessage.success(is3D ? '伴生 3D 模型补传成功！可直接点击“打开 3D 数字视窗”查看' : '伴生 PDF 预览件补传成功，已自动加载！')
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error('更新预览件失败')
  }
}

// 打开在线查图看板
const openPreviewDialog = async (row: any) => {
  currentPreviewDoc.value = { ...row }
  showStamp.value = true
  showSignBlock.value = true
  isSignBlockCollapsed.value = false
  previewDialogVisible.value = true

  // 若图纸已有发布/审批，拉取最新 sign_records 确保签署数据完整
  const revId = row.current_revision_id || (row.current_revision && row.current_revision.id)
  if (revId && (row.lifecycle_state === 'RELEASED' || row.lifecycle_state === 'IN_REVIEW')) {
    try {
      const statusRes: any = await api.get(`/documents/${row.id}/revisions/${revId}/approval-status`)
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
}

const togglePreviewFullscreen = () => {
  isPreviewFullscreen.value = !isPreviewFullscreen.value
}

const openInNewTab = (url: string) => {
  if (!url) return
  if (currentPreviewDoc.value && !currentPreviewDoc.value.preview_url && !isImageFile(currentPreviewDoc.value.file_ext)) {
    ElMessage.info('CAD 专有图样需先补传伴生 PDF 预览件后方可在浏览器独立标签页查图')
    return
  }
  const secureUrl = getSecureFileUrl(url, false)
  if (secureUrl) {
    window.open(secureUrl, '_blank')
  }
}

const openPreviewDrawerRev = (rev: any) => {
  currentPreviewDoc.value = {
    ...activeHistoryDoc.value,
    ...rev
  }
  previewDialogVisible.value = true
}

const loadCandidateUsers = async () => {
  if (candidateUsers.value.length) return
  try {
    const res: any = await api.get('/users/all')
    candidateUsers.value = res || []
  } catch (e) {
    console.warn('加载用户列表候选失败', e)
  }
}

// 审批流弹窗与动作 (支持多人并行会签与主管终审)
const openApprovalDialog = async (row: any, targetRevId?: number) => {
  currentApprovalDoc.value = { ...row }
  approvalDialogVisible.value = true
  approvalSubmitNotes.value = ''
  approvalReviewerIds.value = []
  approvalApproverId.value = null
  approvalComment.value = '会签审查合格，准予发布'

  if (row.lifecycle_state === 'DRAFT') {
    loadCandidateUsers()
  }

  const revId = targetRevId || row.current_revision_id || (row.current_revision && row.current_revision.id)
  if (revId) {
    currentApprovalDoc.value.current_revision_id = revId
  }
  if ((row.lifecycle_state === 'IN_REVIEW' || row.lifecycle_state === 'RELEASED') && revId) {
    approvalLoading.value = true
    try {
      const res: any = await api.get(`/documents/${row.id}/revisions/${revId}/approval-status`)
      approvalStatusData.value = res
      if (res?.instance?.current_node_id === 'node_approve_lead') {
        approvalComment.value = '经审核符合技术与工艺要求，核准批准并发布'
      } else if (res?.instance?.current_node_id === 'node_review_craft') {
        approvalComment.value = '会签审查合格，准予推进'
      }
    } catch (e: any) {
      ElMessage.error('获取审批流状态失败')
    } finally {
      approvalLoading.value = false
    }
  }
}

const submitApprovalFlow = async () => {
  if (!currentApprovalDoc.value) return
  const doc = currentApprovalDoc.value
  const revId = doc.current_revision_id || (doc.current_revision && doc.current_revision.id)
  if (!revId) {
    ElMessage.error('未找到有效版本ID')
    return
  }
  approvalSubmitting.value = true
  try {
    await api.post(`/documents/${doc.id}/revisions/${revId}/submit-approval`, {
      notes: approvalSubmitNotes.value,
      reviewer_ids: approvalReviewerIds.value.length ? approvalReviewerIds.value : undefined,
      approver_id: approvalApproverId.value || undefined
    })
    ElMessage.success('已成功发起《PLM 图文档会签与发布审批流》！')
    approvalDialogVisible.value = false
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '发起审批失败')
  } finally {
    approvalSubmitting.value = false
  }
}

const executeApproveFlow = async (action: 'PASS' | 'REJECT') => {
  if (!currentApprovalDoc.value) return
  const doc = currentApprovalDoc.value
  const revId = doc.current_revision_id || (doc.current_revision && doc.current_revision.id)
  if (!revId) return
  approvalSubmitting.value = true
  try {
    const res: any = await api.post(`/documents/${doc.id}/revisions/${revId}/approve-flow`, null, {
      params: {
        action,
        comment: approvalComment.value
      }
    })
    ElMessage.success(res?.msg || '审批操作成功！')
    approvalDialogVisible.value = false
    await fetchDocuments()

    // 若主管批准通过且需流转受控发放，提示并发起人一键进入受控发放向导
    if (action === 'PASS' && (res?.data?.status === 'PASSED' || res?.data?.current_node_name?.includes('受控发放') || res?.data?.can_distribute)) {
      ElMessageBox.confirm(
        '技术主管终审已核准批准，图纸正式生效并加盖受控签章！是否立即执行【图纸受控发放】并通知车间？',
        '图纸审批完成',
        {
          confirmButtonText: '立即受控发放',
          cancelButtonText: '稍后在列表中发放',
          type: 'success'
        }
      ).then(() => {
        openDistributeDialog(doc, revId)
      }).catch(() => {})
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '审批操作失败')
  } finally {
    approvalSubmitting.value = false
  }
}

// 受控发放相关方法
const loadDistributionDepartments = async () => {
  if (departmentOptions.value.length) return
  try {
    const res: any = await api.get('/documents/distribution-departments')
    departmentOptions.value = res?.departments || []
    workCenterOptions.value = res?.work_centers || []
  } catch (e) {
    console.warn('加载发放部门失败', e)
  }
}

const openDistributeDialog = async (row: any, targetRevId?: number) => {
  currentDistributeDoc.value = { ...row }
  distributeDepts.value = row.distribute_depts && row.distribute_depts.length ? [...row.distribute_depts] : ['下料车间', '金工车间', '总装车间', '质保部']
  distributeNotes.value = '请各车间遵照最新受控工程图样安排生产与检验'
  distributeDialogVisible.value = true
  distributeLoading.value = true
  try {
    await loadDistributionDepartments()
    const revId = targetRevId || row.current_revision_id || (row.current_revision && row.current_revision.id)
    if (revId) {
      currentDistributeDoc.value.current_revision_id = revId
      const statusRes: any = await api.get(`/documents/${row.id}/revisions/${revId}/approval-status`)
      if (statusRes?.sign_records) {
        currentDistributeDoc.value.sign_records = statusRes.sign_records
      }
    }
  } catch (e) {
    // ignore
  } finally {
    distributeLoading.value = false
  }
}

const selectAllWorkshops = () => {
  const wsNames = departmentOptions.value
    .filter(d => d.name.includes('车间') || d.category === 'WORKSHOP')
    .map(d => d.name)
  const set = new Set([...distributeDepts.value, ...wsNames])
  distributeDepts.value = Array.from(set)
}

const selectAllQualityAndDepts = () => {
  const qNames = departmentOptions.value
    .filter(d => !d.name.includes('车间') || d.category === 'DEPARTMENT')
    .map(d => d.name)
  const set = new Set([...distributeDepts.value, ...qNames])
  distributeDepts.value = Array.from(set)
}

const clearDistributeDepts = () => {
  distributeDepts.value = []
}

const submitDistribute = async () => {
  if (!currentDistributeDoc.value) return
  if (!distributeDepts.value.length) {
    ElMessage.warning('请至少勾选一个图纸受控发放目标部门')
    return
  }
  const doc = currentDistributeDoc.value
  const revId = doc.current_revision_id || (doc.current_revision && doc.current_revision.id)
  if (!revId) return
  distributing.value = true
  try {
    const res: any = await api.post(`/documents/${doc.id}/revisions/${revId}/distribute`, {
      distribute_depts: distributeDepts.value,
      notes: distributeNotes.value
    })
    ElMessage.success(res?.msg || '图纸已成功受控发放至指定部门！')
    distributeDialogVisible.value = false
    doc.distribute_depts = distributeDepts.value
    if (res?.data?.sign_records) {
      doc.sign_records = res.data.sign_records
    }
    if (currentPreviewDoc.value && currentPreviewDoc.value.id === doc.id) {
      currentPreviewDoc.value.distribute_depts = distributeDepts.value
      if (res?.data?.sign_records) {
        currentPreviewDoc.value.sign_records = res.data.sign_records
      }
    }
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '受控发放失败')
  } finally {
    distributing.value = false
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

// 改版
const openReviseDialog = (row: any) => {
  currentReviseDoc.value = row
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
    notes: `基于图纸版本 Rev ${currRev} 派生新版本`,
    file_name: '',
    file_path: '',
    file_size: 0,
    file_ext: '',
    file_hash: '',
    cad_software: row.cad_software || 'CAXA',
    preview_url: '',
    companion_3d_url: row.companion_3d_url || ''
  }
  reviseDialogVisible.value = true
}

const submitRevise = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentReviseDoc.value) {
      if (!reviseForm.value.file_path && reviseForm.value.preview_url) {
        reviseForm.value.file_path = reviseForm.value.preview_url
        if (!reviseForm.value.file_name) {
          reviseForm.value.file_name = '新版图纸.pdf'
        }
        reviseForm.value.file_ext = '.pdf'
      }

      revising.value = true
      try {
        await api.post(`/documents/${currentReviseDoc.value.id}/revise`, reviseForm.value)
        ElMessage.success(`成功派生新图纸版本 [Rev ${reviseForm.value.new_revision}]！`)
        reviseDialogVisible.value = false
        fetchDocuments()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '改版派生失败')
      } finally {
        revising.value = false
      }
    }
  })
}

// 版本链抽屉
const openRevisionsDrawer = async (row: any) => {
  activeHistoryDoc.value = row
  revisionsDrawerVisible.value = true
  revisionsLoading.value = true
  try {
    const res: any = await api.get(`/documents/${row.id}/revisions`)
    historyRevisions.value = res || []
  } catch (e: any) {
    ElMessage.error('加载版本链失败')
  } finally {
    revisionsLoading.value = false
  }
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

.annotation-group:hover rect {
  stroke-width: 3;
}

.anno-text-tag {
  text-shadow: 0 0 2px #fff;
  pointer-events: none;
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

/* 多版本并排比对样式 */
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

.compare-frame, .compare-img {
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

/* 装配透视布局 */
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

.assembly-frame, .assembly-img {
  flex: 1;
  width: 100%;
  border: none;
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

.workflow-steps-box {
  background: #f8f9fb;
  padding: 14px;
  border-radius: 6px;
  margin-bottom: 16px;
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
</style>
