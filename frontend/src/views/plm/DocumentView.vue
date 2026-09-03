<template>
  <div class="document-page">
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
            style="width: 220px;"
            @keyup.enter="fetchDocuments"
          />
        </el-form-item>
        <el-form-item label="文档类型">
          <el-select
            v-model="searchForm.doc_type"
            placeholder="全部类型"
            clearable
            style="width: 160px;"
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
            style="width: 140px;"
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
                @click="handleDownload(row)"
              >
                {{ row.file_name || 'CAD源文件' }}
              </a>
              <span
                v-if="row.file_size"
                style="font-size: 11px; color: #909399; margin-left: 4px;"
              >
                ({{ formatFileSize(row.file_size) }})
              </span>
              <el-tag
                v-if="row.preview_url"
                size="small"
                type="success"
                effect="plain"
                style="margin-left: 6px;"
              >
                PDF已就绪
              </el-tag>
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
          width="320"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <!-- 在线查图预览 -->
            <el-button
              link
              type="primary"
              size="small"
              @click="openPreviewDialog(row)"
            >
              <el-icon><View /></el-icon> 在线查图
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
                  <small style="color: #909399;">.exb, .dwg, .sldprt, .step</small>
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

          <!-- 独立标签页全屏查看 -->
          <el-button
            v-if="currentPreviewDoc?.preview_url || currentPreviewDoc?.file_path"
            size="small"
            type="success"
            plain
            @click="openInNewTab(currentPreviewDoc?.preview_url || currentPreviewDoc?.file_path)"
          >
            <el-icon><TopRight /></el-icon> 独立新标签查图
          </el-button>

          <el-button
            size="small"
            type="primary"
            plain
            @click="handleDownload(currentPreviewDoc)"
          >
            <el-icon><Download /></el-icon> 下载源文件
          </el-button>
        </div>
      </div>

      <!-- 预览主体 -->
      <div :class="['preview-container', { 'is-fullscreen': isPreviewFullscreen }]">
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
            title="CAD 专有图样需配套轻量化 PDF 预览"
            :sub-title="`当前文件为 ${currentPreviewDoc?.cad_software || 'CAD'} 格式 [${currentPreviewDoc?.file_name}]。因绿盾加密与浏览器原生渲染限制，请在 CAD 软件中导出同名 PDF 补传，即可一键在此处免插件高清查图！`"
          >
            <template #extra>
              <div style="display: flex; gap: 12px; justify-content: center;">
                <el-upload
                  action="/api/v1/documents/upload"
                  :headers="uploadHeaders"
                  :show-file-list="false"
                  :on-success="handleSupplementPreviewSuccess"
                >
                  <el-button type="success">
                    <el-icon><UploadFilled /></el-icon> 立即补传伴生 PDF 预览件
                  </el-button>
                </el-upload>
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
      </div>
    </el-dialog>

    <!-- 工作流会签审批弹窗 -->
    <el-dialog
      v-model="approvalDialogVisible"
      :title="`图文档会签审批 — [${currentApprovalDoc?.doc_code}] ${currentApprovalDoc?.doc_name} (Rev ${currentApprovalDoc?.revision})`"
      width="640px"
      destroy-on-close
    >
      <div v-loading="approvalLoading">
        <el-alert
          v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'"
          title="发起审批后，图纸将进入《PLM 图文档会签与发布审批流》（工艺与标准化审查 → 技术部主管批准），审核通过后自动发布生效并锁定。"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <div v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'">
          <el-form label-width="100px">
            <el-form-item label="送审说明">
              <el-input
                v-model="approvalSubmitNotes"
                type="textarea"
                rows="3"
                placeholder="填写本次图纸设计或改版送审说明，提请工艺与主管会签"
              />
            </el-form-item>
          </el-form>
        </div>

        <div v-else-if="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW'">
          <div class="workflow-steps-box">
            <div style="font-weight: 600; margin-bottom: 14px; color: #303133;">
              当前审批进度：{{ approvalStatusData?.instance?.current_node_name || '流转中' }}
            </div>
            <el-timeline>
              <el-timeline-item
                timestamp="发起送审"
                placement="top"
                type="success"
              >
                <el-card
                  shadow="never"
                  style="padding: 6px 10px;"
                >
                  <div>发起人：{{ approvalStatusData?.instance?.initiator_name || '张工' }}</div>
                  <div style="color: #909399; font-size: 12px;">
                    时间：{{ approvalStatusData?.instance?.start_time }}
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
                    <span>处理人：{{ task.assignee_name }}</span>
                    <el-tag
                      size="small"
                      :type="task.status === 'AGREED' ? 'success' : (task.status === 'REJECTED' ? 'danger' : 'warning')"
                    >
                      {{ task.status === 'AGREED' ? '已同意' : (task.status === 'REJECTED' ? '已驳回' : '待审批') }}
                    </el-tag>
                  </div>
                  <div
                    v-if="task.comment"
                    style="margin-top: 4px; color: #606266; font-size: 13px;"
                  >
                    签批意见：{{ task.comment }}
                  </div>
                </el-card>
              </el-timeline-item>
            </el-timeline>
          </div>

          <el-divider content-position="left">
            会签审批动作
          </el-divider>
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

      <template #footer>
        <el-button @click="approvalDialogVisible = false">
          取消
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
            会签同意并推进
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
                    size="small"
                    type="primary"
                    plain
                    @click="openPreviewDrawerRev(rev)"
                  >
                    <el-icon><View /></el-icon> 查阅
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
                  <span class="label">创建人员:</span> {{ rev.created_by || '张工' }}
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
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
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
  TopRight
} from '@element-plus/icons-vue'
import api from '@/api'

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

const searchForm = ref({
  keyword: '',
  doc_type: '',
  security_level: ''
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
  revision: 'A',
  lifecycle_state: 'DRAFT'
})

const formRules = {
  doc_code: [{ required: true, message: '请输入图文档编码', trigger: 'blur' }],
  doc_name: [{ required: true, message: '请输入文档名称', trigger: 'blur' }],
  cad_software: [{ required: true, message: '请选择CAD设计软件', trigger: 'change' }]
}

// 预览相关
const previewDialogVisible = ref(false)
const isPreviewFullscreen = ref(false)
const currentPreviewDoc = ref<any>(null)

// 审批流相关
const approvalDialogVisible = ref(false)
const approvalLoading = ref(false)
const approvalSubmitting = ref(false)
const currentApprovalDoc = ref<any>(null)
const approvalSubmitNotes = ref('')
const approvalComment = ref('会签审查合格，准予发布')
const approvalStatusData = ref<any>(null)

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
  preview_url: ''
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

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.doc_type = ''
  searchForm.value.security_level = ''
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
    const updatePayload: any = {
      preview_url: data.file_path
    }
    if (!currentPreviewDoc.value.file_path) {
      updatePayload.file_path = data.file_path
      updatePayload.file_name = data.file_name
      updatePayload.file_size = data.file_size
      updatePayload.file_ext = data.file_ext
    }
    await api.put(`/documents/${currentPreviewDoc.value.id}`, updatePayload)
    currentPreviewDoc.value.preview_url = data.file_path
    if (!currentPreviewDoc.value.file_path) {
      currentPreviewDoc.value.file_path = data.file_path
      currentPreviewDoc.value.file_name = data.file_name
    }
    ElMessage.success('伴生 PDF 预览件补传成功，已自动加载！')
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error('更新预览件失败')
  }
}

// 打开在线查图看板
const openPreviewDialog = (row: any) => {
  currentPreviewDoc.value = { ...row }
  previewDialogVisible.value = true
}

const togglePreviewFullscreen = () => {
  isPreviewFullscreen.value = !isPreviewFullscreen.value
}

const openInNewTab = (url: string) => {
  if (!url) return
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

// 审批流弹窗与动作
const openApprovalDialog = async (row: any) => {
  currentApprovalDoc.value = row
  approvalDialogVisible.value = true
  approvalSubmitNotes.value = ''
  approvalComment.value = '会签审查合格，准予发布'

  const revId = row.current_revision_id || (row.current_revision && row.current_revision.id)
  if (row.lifecycle_state === 'IN_REVIEW' && revId) {
    approvalLoading.value = true
    try {
      const res: any = await api.get(`/documents/${row.id}/revisions/${revId}/approval-status`)
      approvalStatusData.value = res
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
      notes: approvalSubmitNotes.value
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
    fetchDocuments()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '审批操作失败')
  } finally {
    approvalSubmitting.value = false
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
    preview_url: ''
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

onMounted(() => {
  fetchDocuments()
})
</script>

<style scoped>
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
</style>
