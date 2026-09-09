<template>
  <div class="ecn-page">
    <!-- 顶部检索与统计栏 -->
    <el-card
      shadow="never"
      class="search-card"
    >
      <el-form
        :inline="true"
        :model="searchForm"
        class="search-form"
      >
        <el-form-item label="单号/机型/主题">
          <el-input
            v-model="searchForm.keyword"
            placeholder="搜索 ECN 单号、产品型号、主题、申请人"
            clearable
            style="width: 260px;"
            @keyup.enter="fetchECNs"
          />
        </el-form-item>
        <el-form-item label="变更类型">
          <el-select
            v-model="searchForm.change_type"
            placeholder="全部类型"
            clearable
            style="width: 130px;"
          >
            <el-option
              label="设计改版 (DESIGN)"
              value="DESIGN"
            />
            <el-option
              label="工艺变更 (PROCESS)"
              value="PROCESS"
            />
            <el-option
              label="质量纠错 (QUALITY)"
              value="QUALITY"
            />
            <el-option
              label="降本优化 (COST)"
              value="COST"
            />
            <el-option
              label="替代料变更 (SUBSTITUTE)"
              value="SUBSTITUTE"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="紧急度">
          <el-select
            v-model="searchForm.urgency_level"
            placeholder="全部"
            clearable
            style="width: 110px;"
          >
            <el-option
              label="普通 (NORMAL)"
              value="NORMAL"
            />
            <el-option
              label="紧急 (URGENT)"
              value="URGENT"
            />
            <el-option
              label="特急 (CRITICAL)"
              value="CRITICAL"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="流程阶段">
          <el-select
            v-model="searchForm.status"
            placeholder="全部阶段"
            clearable
            style="width: 140px;"
          >
            <el-option
              label="1. 申请编制 (Draft)"
              value="DRAFT"
            />
            <el-option
              label="2. 协同会签 (In Review)"
              value="IN_REVIEW"
            />
            <el-option
              label="3. 改版执行 (Executing)"
              value="EXECUTING"
            />
            <el-option
              label="4. 生效闭环 (Effective)"
              value="EFFECTIVE"
            />
            <el-option
              label="已驳回 (Rejected)"
              value="REJECTED"
            />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            @click="fetchECNs"
          >
            <el-icon><Search /></el-icon> 查询
          </el-button>
          <el-button @click="handleReset">
            <el-icon><Refresh /></el-icon> 重置
          </el-button>
          <el-button
            v-permission="['plm:ecn:create']"
            type="success"
            @click="openAddDialog"
          >
            <el-icon><Plus /></el-icon> 发起工程变更单 (ECN)
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <!-- ECN 数字化列表看板 -->
    <el-card
      shadow="never"
      class="table-card"
    >
      <template #header>
        <div class="table-header-box">
          <div class="title">
            <el-icon><Tickets /></el-icon>
            <span>工程变更管理 (ECN / Engineering Change Notice)</span>
            <el-tag
              type="success"
              size="small"
              effect="plain"
              style="margin-left: 10px;"
            >
              数字化闭环 · 全程无纸化治理
            </el-tag>
          </div>
          <div class="header-tags">
            <el-tag
              type="info"
              size="small"
            >
              钉钉协同自动触达
            </el-tag>
            <el-tag
              type="primary"
              size="small"
              style="margin-left: 8px;"
            >
              图框更改号全链穿透
            </el-tag>
          </div>
        </div>
      </template>

      <el-table
        v-loading="loading"
        :data="ecnList"
        stripe
        border
        style="width: 100%;"
      >
        <el-table-column
          prop="ecn_no"
          label="ECN 单号"
          min-width="150"
          sortable
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              style="font-weight: 700; font-family: monospace;"
              @click="openWorkflowDrawer(row)"
            >
              {{ row.ecn_no }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column
          prop="product_model"
          label="适用机型 / 产品型号"
          min-width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span style="font-weight: 600; color: #303133;">{{ row.product_model || '通用零部件 / 跨机型' }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="title"
          label="变更主题"
          min-width="200"
          show-overflow-tooltip
        />
        <el-table-column
          prop="status"
          label="流程阶段"
          width="135"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getStatusTag(row.status)"
              effect="dark"
            >
              {{ getStatusName(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="urgency_level"
          label="紧急度"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getUrgencyTag(row.urgency_level)"
              effect="plain"
            >
              {{ getUrgencyName(row.urgency_level) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="change_type"
          label="变更类型"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag effect="light">
              {{ getTypeName(row.change_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          label="受影响对象"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-badge
              :value="row.affected_items ? row.affected_items.length : 0"
              type="primary"
            >
              <el-button
                link
                type="primary"
                size="small"
                @click="openWorkflowDrawer(row)"
              >
                {{ (row.affected_items && row.affected_items.length) || 0 }} 项对象
              </el-button>
            </el-badge>
          </template>
        </el-table-column>
        <el-table-column
          prop="applicant_name"
          label="发起人"
          width="95"
          align="center"
        />
        <el-table-column
          prop="reviewer_name"
          label="技术审核人"
          width="105"
          align="center"
        >
          <template #default="{ row }">
            {{ row.audit_signer || row.reviewer_name || '-' }}
          </template>
        </el-table-column>
        <el-table-column
          prop="created_at"
          label="发起时间"
          width="155"
          align="center"
        >
          <template #default="{ row }">
            {{ formatTime(row.apply_time || row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column
          label="操作"
          width="230"
          align="center"
          fixed="right"
        >
          <template #default="{ row }">
            <el-button
              link
              type="primary"
              size="small"
              @click="openWorkflowDrawer(row)"
            >
              <el-icon><Operation /></el-icon> 闭环工作台
            </el-button>
            <el-button
              v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
              v-permission="['plm:ecn:approve']"
              link
              type="success"
              size="small"
              @click="handleSubmitECN(row)"
            >
              <el-icon><Promotion /></el-icon> 提交会签
            </el-button>
            <el-button
              v-if="row.status === 'IN_REVIEW'"
              v-permission="['plm:ecn:approve']"
              link
              type="danger"
              size="small"
              @click="openReviewDialog(row)"
            >
              <el-icon><Stamp /></el-icon> 审核签批
            </el-button>
            <el-button
              v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
              v-permission="['plm:ecn:edit']"
              link
              type="primary"
              size="small"
              @click="openEditDialog(row)"
            >
              编辑
            </el-button>
            <el-button
              v-if="row.status === 'DRAFT' || row.status === 'REJECTED'"
              v-permission="['plm:ecn:delete']"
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
          @current-change="fetchECNs"
          @size-change="fetchECNs"
        />
      </div>
    </el-card>

    <!-- 发起/编辑工程变更单 (ECN) 弹窗 -->
    <el-dialog
      v-model="dialogVisible"
      :title="isEdit ? `编辑工程变更单 [${formData.ecn_no}]` : '发起工程变更申请 (Engineering Change Notice)'"
      width="960px"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="110px"
      >
        <el-row :gutter="16">
          <el-col :span="14">
            <el-form-item
              label="变更主题"
              prop="title"
            >
              <el-input
                v-model="formData.title"
                placeholder="简要概括本次工程变更的核心目的与工程意图"
              />
            </el-form-item>
          </el-col>
          <el-col :span="10">
            <el-form-item
              label="ECN 单号"
              prop="ecn_no"
            >
              <el-input
                v-model="formData.ecn_no"
                placeholder="自动生成或输入变更编号"
                :disabled="isEdit"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="适用产品型号"
              prop="product_model"
            >
              <el-input
                v-model="formData.product_model"
                placeholder="如 CZS.0 车载式箱体、3DY750.0"
              />
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item
              label="变更类型"
              prop="change_type"
            >
              <el-select
                v-model="formData.change_type"
                style="width: 100%;"
              >
                <el-option
                  label="设计改版 (DESIGN)"
                  value="DESIGN"
                />
                <el-option
                  label="工艺变更 (PROCESS)"
                  value="PROCESS"
                />
                <el-option
                  label="质量纠错 (QUALITY)"
                  value="QUALITY"
                />
                <el-option
                  label="降本优化 (COST)"
                  value="COST"
                />
                <el-option
                  label="替代料变更 (SUBSTITUTE)"
                  value="SUBSTITUTE"
                />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="6">
            <el-form-item
              label="紧急程度"
              prop="urgency_level"
            >
              <el-select
                v-model="formData.urgency_level"
                style="width: 100%;"
              >
                <el-option
                  label="普通 (NORMAL)"
                  value="NORMAL"
                />
                <el-option
                  label="紧急 (URGENT)"
                  value="URGENT"
                />
                <el-option
                  label="特急 (CRITICAL)"
                  value="CRITICAL"
                />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="编制部门"
              prop="initiator_dept"
            >
              <el-tree-select
                v-model="formData.initiator_dept"
                :data="orgTreeData"
                node-key="name"
                value-key="name"
                :props="{ label: 'name', value: 'name', children: 'children' }"
                check-strictly
                filterable
                clearable
                placeholder="请选择编制部门"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="要求完成时间">
              <el-date-picker
                v-model="formData.change_finish_time"
                type="date"
                placeholder="完成日期"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="16">
          <el-col :span="24">
            <el-form-item
              label="协同分发部门"
              prop="distribution_depts"
            >
              <div style="width: 100%;">
                <el-tree-select
                  v-model="selectedDistributionDepts"
                  :data="orgTreeData"
                  node-key="name"
                  value-key="name"
                  :props="{ label: 'name', value: 'name', children: 'children' }"
                  multiple
                  show-checkbox
                  check-strictly
                  filterable
                  clearable
                  placeholder="请在组织树中勾选分发部门(可多选)"
                  style="width: 100%;"
                  @change="onDistributionDeptsChange"
                />
                <div style="margin-top: 6px; font-size: 12px; color: #909399; display: flex; align-items: center; gap: 6px; flex-wrap: wrap;">
                  <span>快捷添加常用部门:</span>
                  <el-button
                    v-for="dept in quickDeptList"
                    :key="dept"
                    link
                    :type="selectedDistributionDepts.includes(dept) ? 'success' : 'primary'"
                    size="small"
                    @click="toggleQuickDept(dept)"
                  >
                    {{ selectedDistributionDepts.includes(dept) ? `✓ ${dept}` : `+ ${dept}` }}
                  </el-button>
                </div>
              </div>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item
          label="变更原因说明"
          prop="change_reason"
        >
          <el-input
            v-model="formData.change_reason"
            type="textarea"
            :rows="2"
            placeholder="详细阐述变更技术背景、现场干涉、质量分析或结构改进原因"
          />
        </el-form-item>

        <el-divider content-position="left">
          受影响对象数字化矩阵 (Affected Objects Matrix: 关联改版零件 / 图文档 / 装配BOM)
        </el-divider>

        <div style="margin-bottom: 10px; display: flex; gap: 10px;">
          <el-button
            type="primary"
            size="small"
            plain
            @click="openCandidateSelector('MATERIAL')"
          >
            <el-icon><Plus /></el-icon> 关联受影响零件 (Material)
          </el-button>
          <el-button
            type="success"
            size="small"
            plain
            @click="openCandidateSelector('DOCUMENT')"
          >
            <el-icon><Plus /></el-icon> 关联工程图文档 (Document)
          </el-button>
          <el-button
            type="warning"
            size="small"
            plain
            @click="openCandidateSelector('BOM')"
          >
            <el-icon><Plus /></el-icon> 关联装配 BOM
          </el-button>
        </div>

        <el-table
          :data="formData.affected_items"
          border
          stripe
          size="small"
          style="width: 100%;"
        >
          <el-table-column
            prop="sort_order"
            label="序号"
            width="55"
            align="center"
          >
            <template #default="{ $index }">
              {{ $index + 1 }}
            </template>
          </el-table-column>
          <el-table-column
            prop="object_type"
            label="类型"
            width="85"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="getObjectTag(row.object_type)"
              >
                {{ getObjectName(row.object_type) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="object_code"
            label="对象代号"
            width="130"
            show-overflow-tooltip
          />
          <el-table-column
            prop="object_name"
            label="名称及规格"
            width="140"
            show-overflow-tooltip
          />
          <el-table-column
            prop="before_content"
            label="变更前说明/原状态"
            min-width="140"
          >
            <template #default="{ row }">
              <el-input
                v-model="row.before_content"
                size="small"
                placeholder="如 原图作废 / Φ25X350"
              />
            </template>
          </el-table-column>
          <el-table-column
            prop="change_mark"
            label="标记"
            width="65"
            align="center"
          >
            <template #default="{ row }">
              <el-input
                v-model="row.change_mark"
                size="small"
                placeholder="a"
              />
            </template>
          </el-table-column>
          <el-table-column
            prop="change_places"
            label="处数"
            width="65"
            align="center"
          >
            <template #default="{ row }">
              <el-input
                v-model="row.change_places"
                size="small"
                placeholder="1"
              />
            </template>
          </el-table-column>
          <el-table-column
            prop="after_content"
            label="变更后说明/目标要求"
            min-width="150"
          >
            <template #default="{ row }">
              <el-input
                v-model="row.after_content"
                size="small"
                placeholder="如 执行新版图纸 / Φ25X500"
              />
            </template>
          </el-table-column>
          <el-table-column
            prop="disposition_req"
            label="处置方案(Disposition)"
            width="130"
          >
            <template #default="{ row }">
              <el-select
                v-model="row.disposition_req"
                size="small"
                placeholder="在制品处置"
              >
                <el-option
                  label="用完为止 (Use-up)"
                  value="用完为止"
                />
                <el-option
                  label="立即报废 (Scrap)"
                  value="报废"
                />
                <el-option
                  label="返工改造 (Rework)"
                  value="返工修改"
                />
                <el-option
                  label="限制使用 (Restrict)"
                  value="限制使用"
                />
              </el-select>
            </template>
          </el-table-column>
          <el-table-column
            label="操作"
            width="55"
            align="center"
          >
            <template #default="{ $index }">
              <el-button
                link
                type="danger"
                size="small"
                @click="formData.affected_items.splice($index, 1)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <el-form-item
          label="技术实施说明"
          prop="notes"
          style="margin-top: 14px;"
        >
          <el-input
            v-model="formData.notes"
            placeholder="对生产切换节点、旧版技术资料归档销毁的具体技术要求"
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
          保存 ECN 草稿
        </el-button>
      </template>
    </el-dialog>

    <!-- 关联受影响候选对象选择弹窗 -->
    <el-dialog
      v-model="candidateDialogVisible"
      :title="`选择受影响的 [${getObjectName(currentSelectType)}] 对象`"
      width="680px"
      destroy-on-close
    >
      <div style="margin-bottom: 12px; display: flex; gap: 10px;">
        <el-input
          v-model="candidateKeyword"
          placeholder="搜索对象代号、编码、名称"
          clearable
          style="width: 300px;"
          @keyup.enter="fetchCandidateObjects"
        />
        <el-button
          type="primary"
          @click="fetchCandidateObjects"
        >
          <el-icon><Search /></el-icon> 搜索
        </el-button>
      </div>

      <el-table
        v-loading="candidateLoading"
        :data="candidateList"
        border
        stripe
        height="320px"
        @selection-change="handleCandidateSelectionChange"
      >
        <el-table-column
          type="selection"
          width="45"
          align="center"
        />
        <el-table-column
          prop="object_code"
          label="对象编码/代号"
          min-width="140"
        />
        <el-table-column
          prop="object_name"
          label="名称及规格"
          min-width="160"
          show-overflow-tooltip
        />
        <el-table-column
          prop="current_revision"
          label="现行版本"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="success"
            >
              {{ row.current_revision || 'A' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="lifecycle_state"
          label="状态"
          width="95"
          align="center"
        >
          <template #default="{ row }">
            <el-tag size="small">
              {{ row.lifecycle_state }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="candidateDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="confirmCandidateSelection"
        >
          确认加入受影响清单
        </el-button>
      </template>
    </el-dialog>

    <!-- 审核签批弹窗 (钉钉协同集成) -->
    <el-dialog
      v-model="reviewDialogVisible"
      :title="`技术负责人签审 — [${currentReviewECN?.ecn_no}]`"
      width="540px"
      destroy-on-close
    >
      <el-alert
        title="技术审核：审核通过后将通过【钉钉工作通知】通知责任设计员，并授权进入新版本派生改版阶段。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />
      <el-form label-width="90px">
        <el-form-item label="审核结论">
          <el-radio-group v-model="reviewForm.approved">
            <el-radio :label="true">
              批准通过 (授权改版派生)
            </el-radio>
            <el-radio :label="false">
              驳回修改
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          label="签批意见"
          required
        >
          <el-input
            v-model="reviewForm.review_opinion"
            type="textarea"
            :rows="3"
            placeholder="填写技术签审意见、实施注意事项及技术指令"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="reviewDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="reviewing"
          @click="submitReview"
        >
          提交签审结论
        </el-button>
      </template>
    </el-dialog>

    <!-- ECN 数字化闭环工作台抽屉 (Digital Change Workbench) -->
    <el-drawer
      v-model="workflowDrawerVisible"
      :title="`工程变更全生命周期工作台 (ECN Workbench) — [${activeECN?.ecn_no}]`"
      size="760px"
      destroy-on-close
    >
      <div
        v-if="activeECN"
        class="workflow-drawer-content"
      >
        <!-- 现代化四步闭环步骤条 -->
        <el-steps
          :active="getStepIndex(activeECN.status)"
          finish-status="success"
          align-center
          class="ecn-steps"
        >
          <el-step
            title="1. 申请编制"
            description="拟定变更方案/影响矩阵"
          />
          <el-step
            title="2. 跨部门会签"
            description="协同签审/钉钉推送"
          />
          <el-step
            title="3. 派生改版"
            description="实体派生/单号自动回写"
          />
          <el-step
            title="4. 生效闭环"
            description="新版激活/旧版作废"
          />
        </el-steps>

        <!-- 基础信息面板 -->
        <el-card
          shadow="never"
          class="section-card"
        >
          <template #header>
            <div class="card-header-flex">
              <div class="card-title">
                <el-icon><Document /></el-icon> 变更概要
              </div>
              <el-tag
                :type="getStatusTag(activeECN.status)"
                effect="dark"
              >
                {{ getStatusName(activeECN.status) }}
              </el-tag>
            </div>
          </template>
          <div class="meta-grid">
            <div class="meta-item">
              <span class="label">ECN 单号:</span> <strong style="color: #409eff;">{{ activeECN.ecn_no }}</strong>
            </div>
            <div class="meta-item">
              <span class="label">适用机型:</span> {{ activeECN.product_model || '通用设计' }}
            </div>
            <div class="meta-item">
              <span class="label">变更类型:</span> {{ getTypeName(activeECN.change_type) }}
            </div>
            <div class="meta-item">
              <span class="label">紧急程度:</span> {{ getUrgencyName(activeECN.urgency_level) }}
            </div>
            <div class="meta-item">
              <span class="label">发起人员:</span> {{ activeECN.applicant_name }}
            </div>
            <div class="meta-item">
              <span class="label">审核人员:</span> {{ activeECN.audit_signer || activeECN.reviewer_name || '待审核' }}
            </div>
            <div class="meta-item">
              <span class="label">协同分发:</span> {{ activeECN.distribution_depts }}
            </div>
            <div class="meta-item">
              <span class="label">完成时限:</span> {{ formatTime(activeECN.change_finish_time) }}
            </div>
          </div>
          <div class="reason-box">
            <span class="label">变更原因:</span> {{ activeECN.change_reason }}
          </div>
          <div
            v-if="activeECN.review_opinion"
            class="reason-box review-box"
          >
            <span class="label">签批意见:</span> {{ activeECN.review_opinion }} ({{ formatTime(activeECN.review_time) }})
          </div>
        </el-card>

        <!-- 跨部门电子签名与审计轨迹 (Digital Sign-off Audit Trail) -->
        <el-card
          shadow="never"
          class="section-card"
        >
          <template #header>
            <div class="card-title">
              <el-icon><Stamp /></el-icon> 跨部门协同电子签审审计轨迹 (Digital Sign-off)
            </div>
          </template>
          <div class="signer-bar">
            <div class="signer-item">
              <div class="role-title">
                设计编制
              </div>
              <div class="signer-name">
                {{ activeECN.applicant_name || '—' }}
              </div>
              <div class="sign-status">
                已提交
              </div>
            </div>
            <div
              class="signer-item"
              @click="handleDigitalSign('craft')"
            >
              <div class="role-title">
                工艺会签
              </div>
              <div
                class="signer-name"
                :class="{ 'active-sign': !activeECN.craft_signer }"
              >
                {{ activeECN.craft_signer || '+ 签名办理' }}
              </div>
              <div
                class="sign-status"
                :style="{ color: activeECN.craft_signer ? '#67c23a' : '#909399' }"
              >
                {{ activeECN.craft_signer ? '已会签' : '待处理' }}
              </div>
            </div>
            <div
              class="signer-item"
              @click="handleDigitalSign('quota')"
            >
              <div class="role-title">
                定额核算
              </div>
              <div
                class="signer-name"
                :class="{ 'active-sign': !activeECN.quota_signer }"
              >
                {{ activeECN.quota_signer || '+ 签名办理' }}
              </div>
              <div
                class="sign-status"
                :style="{ color: activeECN.quota_signer ? '#67c23a' : '#909399' }"
              >
                {{ activeECN.quota_signer ? '已核算' : '待处理' }}
              </div>
            </div>
            <div
              class="signer-item"
              @click="handleDigitalSign('standard')"
            >
              <div class="role-title">
                标准化审查
              </div>
              <div
                class="signer-name"
                :class="{ 'active-sign': !activeECN.standard_signer }"
              >
                {{ activeECN.standard_signer || '+ 签名办理' }}
              </div>
              <div
                class="sign-status"
                :style="{ color: activeECN.standard_signer ? '#67c23a' : '#909399' }"
              >
                {{ activeECN.standard_signer ? '已审查' : '待处理' }}
              </div>
            </div>
            <div class="signer-item">
              <div class="role-title">
                技术部审核
              </div>
              <div class="signer-name">
                {{ activeECN.audit_signer || activeECN.reviewer_name || '待审核' }}
              </div>
              <div
                class="sign-status"
                :style="{ color: activeECN.review_time ? '#67c23a' : '#909399' }"
              >
                {{ activeECN.review_time ? '已批准' : '待审批' }}
              </div>
            </div>
            <div
              class="signer-item"
              @click="handleDigitalSign('approve')"
            >
              <div class="role-title">
                总工审定
              </div>
              <div
                class="signer-name"
                :class="{ 'active-sign': !activeECN.approve_signer }"
              >
                {{ activeECN.approve_signer || '+ 签名办理' }}
              </div>
              <div
                class="sign-status"
                :style="{ color: activeECN.approve_signer ? '#67c23a' : '#909399' }"
              >
                {{ activeECN.approve_signer ? '已审定' : '待处理' }}
              </div>
            </div>
          </div>
        </el-card>

        <!-- 受影响对象数字化改版执行清单 -->
        <el-card
          shadow="never"
          class="section-card"
        >
          <template #header>
            <div class="card-header-flex">
              <div class="card-title">
                <el-icon><Finished /></el-icon> 受影响对象版本演进与执行清单
              </div>
              <div style="display: flex; gap: 8px; align-items: center;">
                <el-button
                  type="danger"
                  plain
                  size="small"
                  @click="openImpactDrawer"
                >
                  <el-icon><DataAnalysis /></el-icon> 在制在途库存影响反查 (Impact)
                </el-button>
                <el-tag
                  size="small"
                  type="primary"
                >
                  {{ activeECN.affected_items ? activeECN.affected_items.length : 0 }} 项受控实体
                </el-tag>
              </div>
            </div>
          </template>

          <el-table
            :data="activeECN.affected_items"
            border
            stripe
            size="small"
          >
            <el-table-column
              prop="sort_order"
              label="序号"
              width="50"
              align="center"
            />
            <el-table-column
              prop="object_type"
              label="类型"
              width="85"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="getObjectTag(row.object_type)"
                >
                  {{ getObjectName(row.object_type) }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="object_code"
              label="对象代号"
              width="125"
              show-overflow-tooltip
            />
            <el-table-column
              prop="object_name"
              label="名称及规格"
              min-width="120"
              show-overflow-tooltip
            />
            <el-table-column
              label="版本演进"
              width="115"
              align="center"
            >
              <template #default="{ row }">
                <span>{{ row.before_revision || 'A' }}</span>
                <span style="margin: 0 4px; color: #409eff;">➔</span>
                <span style="font-weight: 700; color: #67c23a;">{{ row.after_revision || 'B' }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="disposition_req"
              label="处置方案"
              width="95"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  effect="plain"
                >
                  {{ row.disposition_req || '用完为止' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="变更红线"
              width="105"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  v-if="row.object_type === 'BOM'"
                  type="warning"
                  link
                  size="small"
                  @click="openRedlineDialog(row)"
                >
                  <el-icon><EditPen /></el-icon> 红线比对
                </el-button>
                <span
                  v-else
                  style="color: #c0c4cc; font-size: 12px;"
                >—</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="execution_status"
              label="执行状态"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  size="small"
                  :type="row.execution_status === 'COMPLETED' ? 'success' : 'warning'"
                >
                  {{ row.execution_status === 'COMPLETED' ? '已改版' : '待改版' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              v-if="activeECN.status === 'EXECUTING'"
              label="改版执行"
              width="135"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  v-if="row.execution_status !== 'COMPLETED'"
                  :type="row.object_type === 'BOM' ? 'success' : 'primary'"
                  size="small"
                  @click="handleAutoRevise(row)"
                >
                  {{ row.object_type === 'BOM' ? '应用红线落地' : '一键派生' }}
                </el-button>
                <span
                  v-else
                  style="color: #67c23a; font-size: 12px; font-weight: 600;"
                >已回写单号</span>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 第四步: 终验生效触发面板 -->
        <el-card
          v-if="activeECN.status === 'EXECUTING'"
          shadow="never"
          class="section-card effective-action-card"
        >
          <div class="effective-action-box">
            <div class="info">
              <div class="action-title">
                第四步: 终验通过并确认变更生效 (Release & Close)
              </div>
              <div class="action-desc">
                执行生效后，系统将自动批量将本单关联的新版图纸/物料/BOM 激活发布（RELEASED）并锁定，旧版底图批量置为作废失效（OBSOLETE）；同时通过钉钉工作通知向制造、生计、质保等部门实时广播生效公告！
              </div>
            </div>
            <el-button
              type="success"
              size="large"
              :loading="makingEffective"
              @click="handleMakeEffective"
            >
              <el-icon><CircleCheckFilled /></el-icon> 确认变更正式生效闭环
            </el-button>
          </div>
        </el-card>

        <!-- 终验生效归档面板 -->
        <el-card
          v-if="activeECN.status === 'EFFECTIVE'"
          shadow="never"
          class="section-card success-closed-card"
        >
          <el-result
            icon="success"
            title="工程变更已正式生效闭环"
            :sub-title="`生效归档时间: ${formatTime(activeECN.effective_time)}。新版实体已锁定并在全厂生效，旧版底图已废止，更改文件号已完成全链路数字化追溯！`"
          />
        </el-card>
      </div>
    </el-drawer>

    <!-- 阶段 2.2: BOM 变更红线比对与编辑对话框 (Redline BOM) -->
    <el-dialog
      v-model="redlineDialogVisible"
      :title="`BOM 变更红线比对与定义 (Redline BOM) — [${activeRedlineBOM?.object_code}]`"
      width="1000px"
      destroy-on-close
    >
      <el-alert
        title="Redline BOM 变更说明：支持录入【新增(ADD)】、【删除(DELETE)】、【修改用量/位号(MODIFY)】与【替换替代(REPLACE)】。执行改版时将精准应用红线差异自动生成新版实物 BOM！"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 16px;"
      />

      <!-- 快速录入/编辑表单 -->
      <el-card
        shadow="never"
        style="margin-bottom: 16px; background-color: #fafafa;"
      >
        <template #header>
          <div style="font-weight: 600; font-size: 13px; display: flex; align-items: center; gap: 6px;">
            <el-icon><Plus /></el-icon> 登记单条 BOM 差异红线
          </div>
        </template>
        <el-form
          :inline="true"
          :model="redlineForm"
          size="small"
        >
          <el-form-item
            label="红线动作"
            required
          >
            <el-select
              v-model="redlineForm.action"
              style="width: 130px;"
              @change="onRedlineActionChange"
            >
              <el-option
                label="新增子件 (ADD)"
                value="ADD"
              />
              <el-option
                label="移除子件 (DELETE)"
                value="DELETE"
              />
              <el-option
                label="修改用量 (MODIFY)"
                value="MODIFY"
              />
              <el-option
                label="替换替代 (REPLACE)"
                value="REPLACE"
              />
            </el-select>
          </el-form-item>

          <!-- 若为修改/删除/替换，支持从现有子项快速选，或直接选物料 -->
          <el-form-item
            :label="redlineForm.action === 'ADD' ? '新增零件' : '目标零件'"
            required
          >
            <el-select
              v-model="redlineForm.child_material_id"
              filterable
              placeholder="搜索或选择零件"
              style="width: 220px;"
              @change="onChildMaterialSelect"
            >
              <el-option
                v-for="m in materialCandidates"
                :key="m.id"
                :label="`${m.code} - ${m.name}`"
                :value="m.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item
            v-if="redlineForm.action === 'REPLACE'"
            label="替换为新料"
            required
          >
            <el-select
              v-model="redlineForm.replace_material_id"
              filterable
              placeholder="选择替代物料"
              style="width: 220px;"
            >
              <el-option
                v-for="m in materialCandidates"
                :key="m.id"
                :label="`${m.code} - ${m.name}`"
                :value="m.id"
              />
            </el-select>
          </el-form-item>

          <el-form-item
            v-if="redlineForm.action !== 'ADD'"
            label="原单台用量"
          >
            <el-input-number
              v-model="redlineForm.before_qty"
              :min="0"
              :precision="2"
              :step="1"
              style="width: 110px;"
            />
          </el-form-item>

          <el-form-item
            v-if="redlineForm.action !== 'DELETE'"
            label="变更后用量"
            required
          >
            <el-input-number
              v-model="redlineForm.after_qty"
              :min="0"
              :precision="2"
              :step="1"
              style="width: 110px;"
            />
          </el-form-item>

          <el-form-item label="装配位号">
            <el-input
              v-model="redlineForm.position_no"
              placeholder="如 POS-01"
              style="width: 120px;"
            />
          </el-form-item>

          <el-form-item label="在制处置">
            <el-select
              v-model="redlineForm.disposition_req"
              style="width: 110px;"
            >
              <el-option
                label="用完为止"
                value="用完为止"
              />
              <el-option
                label="立即报废"
                value="报废"
              />
              <el-option
                label="在制返工"
                value="返工"
              />
              <el-option
                label="立即切换"
                value="立即切换"
              />
            </el-select>
          </el-form-item>

          <el-form-item label="工艺要点">
            <el-input
              v-model="redlineForm.process_notes"
              placeholder="装配工艺与技术要求"
              style="width: 220px;"
            />
          </el-form-item>

          <el-form-item>
            <el-button
              type="primary"
              @click="addRedlineToDraft"
            >
              + 添加到红线清单
            </el-button>
          </el-form-item>
        </el-form>
      </el-card>

      <!-- 红线明细比对表格 -->
      <el-table
        :data="redlineList"
        border
        stripe
        size="small"
        style="width: 100%;"
      >
        <el-table-column
          label="动作"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              :type="getRedlineActionTag(row.action)"
              effect="dark"
              size="small"
            >
              {{ getRedlineActionName(row.action) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="child_material_code"
          label="零件编码"
          width="140"
          show-overflow-tooltip
        />
        <el-table-column
          prop="child_material_name"
          label="零件名称"
          min-width="130"
          show-overflow-tooltip
        />
        <el-table-column
          label="替换替代物料 (针对 REPLACE)"
          min-width="160"
          show-overflow-tooltip
        >
          <template #default="{ row }">
            <span
              v-if="row.action === 'REPLACE'"
              style="color: #8e44ad; font-weight: 600;"
            >
              ➔ {{ row.replace_material_code }} {{ row.replace_material_name }}
            </span>
            <span
              v-else
              style="color: #c0c4cc;"
            >—</span>
          </template>
        </el-table-column>
        <el-table-column
          label="用量比对 (Redline Diff)"
          width="150"
          align="center"
        >
          <template #default="{ row }">
            <span
              v-if="row.action === 'DELETE'"
              style="color: #f56c6c; text-decoration: line-through; font-weight: 700;"
            >
              - {{ row.before_qty }} {{ row.unit }}
            </span>
            <span
              v-else-if="row.action === 'ADD'"
              style="color: #67c23a; font-weight: 700;"
            >
              + {{ row.after_qty }} {{ row.unit }}
            </span>
            <span
              v-else
              style="font-weight: 600;"
            >
              <span style="color: #909399;">{{ row.before_qty }}</span>
              <span style="margin: 0 4px; color: #409eff;">➔</span>
              <span style="color: #e6a23c;">{{ row.after_qty }} {{ row.unit }}</span>
            </span>
          </template>
        </el-table-column>
        <el-table-column
          prop="position_no"
          label="位号"
          width="100"
          show-overflow-tooltip
        />
        <el-table-column
          prop="disposition_req"
          label="在制处置要求"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              effect="plain"
            >
              {{ row.disposition_req || '用完为止' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="process_notes"
          label="工艺要求"
          min-width="140"
          show-overflow-tooltip
        />
        <el-table-column
          label="操作"
          width="80"
          align="center"
        >
          <template #default="{ $index }">
            <el-button
              type="danger"
              link
              size="small"
              @click="removeRedlineFromDraft($index)"
            >
              移除
            </el-button>
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="color: #909399; font-size: 13px;">
            当前已配置 {{ redlineList.length }} 项差异红线
          </span>
          <div>
            <el-button @click="redlineDialogVisible = false">
              取消
            </el-button>
            <el-button
              type="primary"
              :loading="savingRedlines"
              @click="saveRedlines"
            >
              保存红线明细
            </el-button>
            <el-button
              v-if="activeECN?.status === 'EXECUTING' && activeRedlineBOM?.execution_status !== 'COMPLETED'"
              type="success"
              :loading="applyingRedline"
              @click="applyRedlineToBOMDirect"
            >
              <el-icon><Check /></el-icon> 立即应用红线生成新版 BOM
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>

    <!-- 阶段 2.2: 在制在途库存影响反查透视台 (Impact Analysis Drawer) -->
    <el-drawer
      v-model="impactDrawerVisible"
      :title="`在制在途库存影响反查透视台 (Impact Analysis) — [${activeECN?.ecn_no}]`"
      size="900px"
      destroy-on-close
    >
      <div
        v-loading="loadingImpact"
        class="impact-content"
      >
        <!-- 4 块核心量化 KPI 卡片 -->
        <div class="impact-kpi-grid">
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-label">
              <el-icon><Box /></el-icon> 受波及关键零件数
            </div>
            <div class="kpi-value">
              {{ impactData?.total_affected_materials || 0 }} 种
            </div>
          </el-card>
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-label">
              <el-icon><Tickets /></el-icon> 仓库实物在库库存
            </div>
            <div class="kpi-value text-primary">
              {{ impactData?.total_stock_qty || 0 }} 件
            </div>
          </el-card>
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-label">
              <el-icon><Tools /></el-icon> 车间未完工在制总量
            </div>
            <div
              class="kpi-value"
              :class="impactData?.total_wip_qty > 0 ? 'text-danger' : ''"
            >
              {{ impactData?.total_wip_qty || 0 }} 件
            </div>
          </el-card>
          <el-card
            shadow="never"
            class="kpi-card"
          >
            <div class="kpi-label">
              <el-icon><Histogram /></el-icon> 关联车间排产工单
            </div>
            <div
              class="kpi-value"
              :class="impactData?.total_wip_orders > 0 ? 'text-warning' : ''"
            >
              {{ impactData?.total_wip_orders || 0 }} 张
            </div>
          </el-card>
        </div>

        <el-alert
          v-if="impactData?.has_critical_wip_risk"
          title="【在制品预警】反查引擎检测到车间存在关联在制工单！建议对在制品下发返工令或停工核实，避免错装报废！"
          type="warning"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />
        <el-alert
          v-else
          title="反查完成：车间无关联在制工单，可按在库库存消耗情况平滑切换新版本。"
          type="success"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <!-- 穿透表格 -->
        <el-table
          :data="impactData?.items || []"
          border
          stripe
          style="width: 100%;"
        >
          <el-table-column type="expand">
            <template #default="{ row }">
              <div style="padding: 10px 16px; background-color: #fbfbfc;">
                <div style="font-weight: 600; margin-bottom: 8px; font-size: 13px; color: #303133;">
                  📋 该物料穿透的车间在制工单清单 ({{ row.work_orders.length }} 张工单):
                </div>
                <el-table
                  v-if="row.work_orders.length > 0"
                  :data="row.work_orders"
                  border
                  size="small"
                >
                  <el-table-column
                    prop="order_no"
                    label="工单编号"
                    width="160"
                  />
                  <el-table-column
                    prop="project_name"
                    label="所属项目"
                    min-width="140"
                    show-overflow-tooltip
                  />
                  <el-table-column
                    prop="plan_qty"
                    label="计划生产"
                    width="90"
                    align="right"
                  />
                  <el-table-column
                    prop="completed_qty"
                    label="已完工"
                    width="80"
                    align="right"
                  />
                  <el-table-column
                    prop="wip_qty"
                    label="当前在制"
                    width="90"
                    align="right"
                  >
                    <template #default="{ row: wo }">
                      <strong style="color: #f56c6c;">{{ wo.wip_qty }}</strong>
                    </template>
                  </el-table-column>
                  <el-table-column
                    prop="current_step"
                    label="当前工序"
                    width="100"
                  />
                  <el-table-column
                    prop="manager_name"
                    label="车间负责人"
                    width="100"
                  />
                  <el-table-column
                    prop="status"
                    label="状态"
                    width="90"
                    align="center"
                  >
                    <template #default="{ row: wo }">
                      <el-tag
                        size="small"
                        type="primary"
                      >
                        {{ wo.status }}
                      </el-tag>
                    </template>
                  </el-table-column>
                </el-table>
                <div
                  v-else
                  style="color: #909399; font-size: 12px;"
                >
                  暂无在制工单
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column
            prop="material_code"
            label="物料编码"
            width="140"
            show-overflow-tooltip
          />
          <el-table-column
            prop="material_name"
            label="物料名称及规格"
            min-width="140"
            show-overflow-tooltip
          >
            <template #default="{ row }">
              <span>{{ row.material_name }}</span>
              <span
                v-if="row.spec"
                style="color: #909399; font-size: 12px; margin-left: 4px;"
              >({{ row.spec }})</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="change_role"
            label="变更角色"
            width="120"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                :type="getImpactRoleTag(row.action)"
              >
                {{ row.change_role }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="stock_qty"
            label="在库库存"
            width="95"
            align="right"
          >
            <template #default="{ row }">
              <strong>{{ row.stock_qty }}</strong>
            </template>
          </el-table-column>
          <el-table-column
            prop="wip_qty"
            label="车间在制"
            width="95"
            align="right"
          >
            <template #default="{ row }">
              <strong :style="{ color: row.wip_qty > 0 ? '#f56c6c' : '#67c23a' }">{{ row.wip_qty }}</strong>
            </template>
          </el-table-column>
          <el-table-column
            label="智能处置建议"
            width="120"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                effect="dark"
                :type="getDispositionTag(row.recommend_disposition)"
              >
                {{ getDispositionName(row.recommend_disposition) }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="disposition_reason"
            label="建议原因分析"
            min-width="200"
            show-overflow-tooltip
          />
        </el-table>
      </div>

      <template #footer>
        <div style="display: flex; justify-content: space-between;">
          <el-button
            type="success"
            plain
            @click="applyRecommendedDispositions"
          >
            <el-icon><Check /></el-icon> 一键采纳推荐处置并回填到更改单明细
          </el-button>
          <el-button @click="impactDrawerVisible = false">
            关闭
          </el-button>
        </div>
      </template>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Search,
  Refresh,
  Plus,
  Tickets,
  Operation,
  Promotion,
  Stamp,
  CircleCheckFilled,
  Document,
  Finished,
  DataAnalysis,
  EditPen,
  Delete,
  WarningFilled,
  InfoFilled,
  Box,
  Tools
} from '@element-plus/icons-vue'
import api from '@/api'

const ecnList = ref<any[]>([])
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
  change_type: '',
  urgency_level: '',
  status: ''
})

const formData = ref<any>({
  id: null,
  ecn_no: '',
  initiator_dept: '技术部',
  distribution_depts: '质保部、制造部、采购部、总装车间、仓储部',
  product_model: '',
  change_finish_time: null,
  title: '',
  change_type: 'DESIGN',
  change_reason: '',
  urgency_level: 'NORMAL',
  notes: '',
  affected_items: []
})

const formRules = {
  title: [{ required: true, message: '请输入变更主题', trigger: 'blur' }],
  change_reason: [{ required: true, message: '请输入变更原因说明', trigger: 'blur' }]
}

// 组织架构树与部门选择
const orgTreeData = ref<any[]>([])
const selectedDistributionDepts = ref<string[]>([])
const quickDeptList = ['质保部', '生计部', '总装车间', '金工车间', '综合车间', '物保部', '技术部']

const fetchOrgTree = async () => {
  try {
    const res: any = await api.get('/organizes/tree')
    orgTreeData.value = Array.isArray(res) ? res : (res?.data || [])
  } catch (e) {
    console.error('获取组织架构树失败:', e)
    orgTreeData.value = []
  }
}

const onDistributionDeptsChange = (val: string[]) => {
  formData.value.distribution_depts = (val || []).join('、')
}

const toggleQuickDept = (dept: string) => {
  const idx = selectedDistributionDepts.value.indexOf(dept)
  if (idx >= 0) {
    selectedDistributionDepts.value.splice(idx, 1)
  } else {
    selectedDistributionDepts.value.push(dept)
  }
  formData.value.distribution_depts = selectedDistributionDepts.value.join('、')
}

const removeDistributionDept = (index: number) => {
  selectedDistributionDepts.value.splice(index, 1)
  formData.value.distribution_depts = selectedDistributionDepts.value.join('、')
}

// 候选对象选择器
const candidateDialogVisible = ref(false)
const candidateLoading = ref(false)
const currentSelectType = ref('MATERIAL')
const candidateKeyword = ref('')
const candidateList = ref<any[]>([])
const selectedCandidates = ref<any[]>([])

// 审核弹窗
const reviewDialogVisible = ref(false)
const reviewing = ref(false)
const currentReviewECN = ref<any>(null)
const reviewForm = ref({
  approved: true,
  review_opinion: ''
})

// 阶段 2.2: Redline BOM 变更红线比对状态与逻辑
const redlineDialogVisible = ref(false)
const activeRedlineBOM = ref<any>(null)
const redlineList = ref<any[]>([])
const savingRedlines = ref(false)
const applyingRedline = ref(false)
const materialCandidates = ref<any[]>([])

const redlineForm = ref({
  action: 'MODIFY',
  child_material_id: null as any,
  replace_material_id: null as any,
  before_qty: 1.0,
  after_qty: 1.0,
  unit: '件',
  position_no: '',
  disposition_req: '用完为止',
  process_notes: ''
})

const onRedlineActionChange = () => {
  if (redlineForm.value.action === 'ADD') {
    redlineForm.value.before_qty = 0.0
    if (redlineForm.value.after_qty === 0) redlineForm.value.after_qty = 1.0
  } else if (redlineForm.value.action === 'DELETE') {
    redlineForm.value.after_qty = 0.0
  }
}

const onChildMaterialSelect = (matId: number) => {
  const m = materialCandidates.value.find((x: any) => x.id === matId)
  if (m && m.unit) {
    redlineForm.value.unit = m.unit
  }
}

const fetchMaterialsForRedline = async () => {
  if (materialCandidates.value.length > 0) return
  try {
    const res: any = await api.get('/materials', { params: { size: 1000 } })
    materialCandidates.value = res?.items || []
  } catch (e) {
    // ignore
  }
}

const openRedlineDialog = async (row: any) => {
  activeRedlineBOM.value = row
  redlineList.value = []
  redlineDialogVisible.value = true
  await fetchMaterialsForRedline()

  try {
    const res: any = await api.get(`/ecn/${activeECN.value.id}/redlines`, {
      params: { affected_item_id: row.id }
    })
    redlineList.value = res || []
  } catch (e) {
    ElMessage.error('加载 BOM 红线明细失败')
  }
}

const getRedlineActionTag = (action: string) => {
  const map: Record<string, string> = {
    ADD: 'success',
    DELETE: 'danger',
    MODIFY: 'warning',
    REPLACE: 'primary'
  }
  return (map[action] || 'info') as any
}

const getRedlineActionName = (action: string) => {
  const map: Record<string, string> = {
    ADD: '新增 (+)',
    DELETE: '删除 (-)',
    MODIFY: '改量 (Δ)',
    REPLACE: '替换 (⇄)'
  }
  return map[action] || action
}

const addRedlineToDraft = () => {
  if (!redlineForm.value.child_material_id) {
    ElMessage.warning('请选择目标零件物料')
    return
  }
  if (redlineForm.value.action === 'REPLACE' && !redlineForm.value.replace_material_id) {
    ElMessage.warning('请选择替换后的新物料')
    return
  }

  const childMat = materialCandidates.value.find((x: any) => x.id === redlineForm.value.child_material_id)
  const replaceMat = materialCandidates.value.find((x: any) => x.id === redlineForm.value.replace_material_id)

  redlineList.value.push({
    action: redlineForm.value.action,
    bom_id: activeRedlineBOM.value.object_id,
    affected_item_id: activeRedlineBOM.value.id,
    child_material_id: redlineForm.value.child_material_id,
    child_material_code: childMat?.code || '',
    child_material_name: childMat?.name || '',
    replace_material_id: redlineForm.value.replace_material_id,
    replace_material_code: replaceMat?.code || '',
    replace_material_name: replaceMat?.name || '',
    before_qty: redlineForm.value.before_qty,
    after_qty: redlineForm.value.after_qty,
    unit: redlineForm.value.unit || '件',
    position_no: redlineForm.value.position_no,
    process_notes: redlineForm.value.process_notes,
    disposition_req: redlineForm.value.disposition_req
  })

  // 重置
  redlineForm.value.position_no = ''
  redlineForm.value.process_notes = ''
  ElMessage.success('已加入红线清单！')
}

const removeRedlineFromDraft = (index: number) => {
  redlineList.value.splice(index, 1)
}

const saveRedlines = async () => {
  savingRedlines.value = true
  try {
    await api.post(`/ecn/${activeECN.value.id}/redlines`, {
      affected_item_id: activeRedlineBOM.value.id,
      bom_id: activeRedlineBOM.value.object_id,
      items: redlineList.value
    })
    ElMessage.success('BOM 变更红线明细已成功保存！')
    redlineDialogVisible.value = false
    refreshActiveECN()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '保存红线失败')
  } finally {
    savingRedlines.value = false
  }
}

const applyRedlineToBOMDirect = async () => {
  applyingRedline.value = true
  try {
    await api.post(`/ecn/${activeECN.value.id}/apply-redline`, {
      affected_item_id: activeRedlineBOM.value.id,
      target_revision: activeRedlineBOM.value.after_revision
    })
    ElMessage.success('已成功应用变更红线并派生新版 BOM！')
    redlineDialogVisible.value = false
    refreshActiveECN()
    fetchECNs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '执行红线落地失败')
  } finally {
    applyingRedline.value = false
  }
}

// 阶段 2.2: 在制在途库存影响反查 Impact Analysis 状态与逻辑
const impactDrawerVisible = ref(false)
const loadingImpact = ref(false)
const impactData = ref<any>(null)

const openImpactDrawer = async () => {
  impactDrawerVisible.value = true
  loadingImpact.value = true
  try {
    const res: any = await api.get(`/ecn/${activeECN.value.id}/impact-analysis`)
    impactData.value = res
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '执行影响反查失败')
  } finally {
    loadingImpact.value = false
  }
}

const getImpactRoleTag = (action: string) => {
  const map: Record<string, string> = {
    DELETE: 'danger',
    REPLACE: 'warning',
    MODIFY: 'info',
    ADD: 'success'
  }
  return (map[action] || 'info') as any
}

const getDispositionTag = (disp: string) => {
  const map: Record<string, string> = {
    USE_UP: 'success',
    REWORK: 'danger',
    CUT_OFF: 'primary',
    SCRAP: 'warning'
  }
  return (map[disp] || 'info') as any
}

const getDispositionName = (disp: string) => {
  const map: Record<string, string> = {
    USE_UP: '自然消耗 (用完为止)',
    REWORK: '在制返工 (停工核实)',
    CUT_OFF: '立即切换 (无缝上线)',
    SCRAP: '报废处置'
  }
  return map[disp] || disp
}

const applyRecommendedDispositions = async () => {
  if (!impactData.value || !activeECN.value) return
  try {
    // 更新受影响对象的 disposition_req
    const map: Record<number, string> = {}
    impactData.value.items.forEach((item: any) => {
      const dispName = item.recommend_disposition === 'USE_UP' ? '用完为止' : (item.recommend_disposition === 'REWORK' ? '返工' : '立即切换')
      map[item.material_id] = dispName
    })

    const updatedAffected = activeECN.value.affected_items.map((aff: any) => {
      if (map[aff.object_id]) {
        aff.disposition_req = map[aff.object_id]
      }
      return aff
    })

    await api.put(`/ecn/${activeECN.value.id}`, {
      affected_items: updatedAffected
    })
    ElMessage.success('已采纳系统推荐策略，成功回填至受影响对象！')
    refreshActiveECN()
    impactDrawerVisible.value = false
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '回填处置建议失败')
  }
}

// 流程工作台抽屉
const workflowDrawerVisible = ref(false)
const activeECN = ref<any>(null)
const makingEffective = ref(false)

const fetchECNs = async () => {
  loading.value = true
  try {
    const res: any = await api.get('/ecn', {
      params: {
        keyword: searchForm.value.keyword || undefined,
        change_type: searchForm.value.change_type || undefined,
        urgency_level: searchForm.value.urgency_level || undefined,
        status: searchForm.value.status || undefined,
        page: pagination.value.page,
        size: pagination.value.size
      }
    })
    ecnList.value = res?.items || []
    pagination.value.total = res?.total || 0
  } catch (e) {
    ElMessage.error('加载工程变更列表失败')
  } finally {
    loading.value = false
  }
}

const handleReset = () => {
  searchForm.value.keyword = ''
  searchForm.value.change_type = ''
  searchForm.value.urgency_level = ''
  searchForm.value.status = ''
  pagination.value.page = 1
  fetchECNs()
}

const getStatusTag = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: 'info',
    IN_REVIEW: 'primary',
    EXECUTING: 'warning',
    EFFECTIVE: 'success',
    REJECTED: 'danger'
  }
  return map[status] || 'info'
}

const getStatusName = (status: string) => {
  const map: Record<string, string> = {
    DRAFT: '1. 申请编制',
    IN_REVIEW: '2. 协同会签中',
    EXECUTING: '3. 改版执行中',
    EFFECTIVE: '4. 已生效闭环',
    REJECTED: '已驳回'
  }
  return map[status] || status
}

const getUrgencyTag = (u: string) => {
  const map: Record<string, string> = {
    NORMAL: 'info',
    URGENT: 'warning',
    CRITICAL: 'danger'
  }
  return map[u] || 'info'
}

const getUrgencyName = (u: string) => {
  const map: Record<string, string> = {
    NORMAL: '普通',
    URGENT: '紧急',
    CRITICAL: '特急'
  }
  return map[u] || u
}

const getTypeName = (t: string) => {
  const map: Record<string, string> = {
    DESIGN: '设计改版',
    PROCESS: '工艺变更',
    QUALITY: '质量纠错',
    COST: '降本优化',
    SUBSTITUTE: '替代料变更'
  }
  return map[t] || t
}

const getObjectTag = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: 'primary',
    DOCUMENT: 'success',
    BOM: 'warning'
  }
  return map[type] || 'info'
}

const getObjectName = (type: string) => {
  const map: Record<string, string> = {
    MATERIAL: '零件/物料',
    DOCUMENT: '工程图样',
    BOM: '装配 BOM'
  }
  return map[type] || type
}

const getStepIndex = (status: string) => {
  switch (status) {
    case 'DRAFT': return 0
    case 'IN_REVIEW': return 1
    case 'EXECUTING': return 2
    case 'EFFECTIVE': return 4
    default: return 0
  }
}

const formatTime = (timeStr?: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
}

const openAddDialog = async () => {
  isEdit.value = false
  let defaultNo = ''
  try {
    const res: any = await api.get('/ecn/generate-no')
    defaultNo = res?.ecn_no || ''
  } catch (e) {
    // ignore
  }

  fetchOrgTree()
  selectedDistributionDepts.value = ['质保部', '生计部', '总装车间', '金工车间', '物保部']
  formData.value = {
    id: null,
    ecn_no: defaultNo,
    initiator_dept: '技术部',
    distribution_depts: selectedDistributionDepts.value.join('、'),
    product_model: '',
    change_finish_time: null,
    title: '',
    change_type: 'DESIGN',
    change_reason: '',
    urgency_level: 'NORMAL',
    notes: '',
    affected_items: []
  }
  dialogVisible.value = true
}

const openEditDialog = (row: any) => {
  isEdit.value = true
  fetchOrgTree()
  formData.value = JSON.parse(JSON.stringify(row))
  if (row.distribution_depts) {
    selectedDistributionDepts.value = row.distribution_depts.split(/[,、，\s]+/).filter(Boolean)
  } else {
    selectedDistributionDepts.value = []
  }
  dialogVisible.value = true
}

const openCandidateSelector = (type: string) => {
  currentSelectType.value = type
  candidateKeyword.value = ''
  candidateDialogVisible.value = true
  fetchCandidateObjects()
}

const fetchCandidateObjects = async () => {
  candidateLoading.value = true
  try {
    const res: any = await api.get('/ecn/candidates', {
      params: {
        object_type: currentSelectType.value,
        keyword: candidateKeyword.value || undefined
      }
    })
    candidateList.value = res || []
  } catch (e) {
    ElMessage.error('加载候选对象失败')
  } finally {
    candidateLoading.value = false
  }
}

const handleCandidateSelectionChange = (selection: any[]) => {
  selectedCandidates.value = selection
}

const confirmCandidateSelection = () => {
  for (const cand of selectedCandidates.value) {
    const exists = formData.value.affected_items.some(
      (item: any) => item.object_type === cand.object_type && item.object_id === cand.object_id
    )
    if (!exists) {
      const curRev = cand.current_revision || 'A'
      let nextRev = 'B'
      if (curRev.startsWith('V')) {
        const vNum = parseFloat(curRev.replace('V', '')) || 1.0
        nextRev = `V${(vNum + 1.0).toFixed(1)}`
      } else if (curRev.length === 1 && curRev >= 'A' && curRev < 'Z') {
        nextRev = String.fromCharCode(curRev.charCodeAt(0) + 1)
      }

      formData.value.affected_items.push({
        object_type: cand.object_type,
        object_id: cand.object_id,
        object_code: cand.object_code,
        object_name: cand.object_name,
        sort_order: formData.value.affected_items.length + 1,
        before_content: `基准版本 ${curRev} 作废`,
        change_mark: '——',
        change_places: '1',
        after_content: `升级执行新版本 ${nextRev}`,
        change_item_reason: '设计优化',
        disposition_req: '用完为止',
        before_revision: curRev,
        before_revision_id: cand.current_revision_id,
        after_revision: nextRev,
        change_action: 'REVISE_UPGRADE',
        execution_status: 'PENDING',
        change_desc: ''
      })
    }
  }
  candidateDialogVisible.value = false
  ElMessage.success(`已添加 ${selectedCandidates.value.length} 个受影响对象`)
}

const submitForm = async () => {
  if (!formRef.value) return
  await formRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    if (formData.value.affected_items.length === 0) {
      ElMessage.warning('请至少添加一个受影响的图样或零部件！')
      return
    }

    formData.value.distribution_depts = selectedDistributionDepts.value.join('、')
    saving.value = true
    try {
      if (isEdit.value) {
        await api.put(`/ecn/${formData.value.id}`, formData.value)
        ElMessage.success('工程变更单更新成功')
      } else {
        await api.post('/ecn', formData.value)
        ElMessage.success('工程变更申请发起成功！')
      }
      dialogVisible.value = false
      fetchECNs()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.msg || '保存失败')
    } finally {
      saving.value = false
    }
  })
}

const handleSubmitECN = async (row: any) => {
  try {
    await ElMessageBox.confirm(
      `确定提交工程变更单 [${row.ecn_no}] 进入跨部门协同会签吗？系统将通过【钉钉工作通知】自动触达各签审责任人。`,
      '提交会签审批',
      { confirmButtonText: '确定提交', cancelButtonText: '取消', type: 'warning' }
    )
    await api.post(`/ecn/${row.id}/submit`)
    ElMessage.success(`工程变更单 [${row.ecn_no}] 已成功送审！钉钉待办已下发。`)
    fetchECNs()
  } catch (e) {
    // cancel
  }
}

const openReviewDialog = (row: any) => {
  currentReviewECN.value = row
  reviewForm.value = {
    approved: true,
    review_opinion: '经技术审查，方案可行，同意执行新版本派生改版。'
  }
  reviewDialogVisible.value = true
}

const submitReview = async () => {
  if (!reviewForm.value.review_opinion.trim()) {
    ElMessage.warning('请填写签批意见')
    return
  }

  reviewing.value = true
  try {
    await api.post(`/ecn/${currentReviewECN.value.id}/review`, reviewForm.value)
    ElMessage.success('签审结论已记录，已通过钉钉推送通知设计员！')
    reviewDialogVisible.value = false
    fetchECNs()
    if (workflowDrawerVisible.value && activeECN.value?.id === currentReviewECN.value.id) {
      refreshActiveECN()
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '签审操作失败')
  } finally {
    reviewing.value = false
  }
}

const openWorkflowDrawer = async (row: any) => {
  activeECN.value = row
  workflowDrawerVisible.value = true
  refreshActiveECN()
}

const refreshActiveECN = async () => {
  if (!activeECN.value) return
  try {
    const res: any = await api.get(`/ecn/${activeECN.value.id}`)
    activeECN.value = res
  } catch (e) {
    // ignore
  }
}

const handleAutoRevise = async (item: any) => {
  try {
    const res: any = await api.post(`/ecn/${activeECN.value.id}/affected-items/${item.id}/auto-revise`)
    ElMessage.success(res?.msg || '已成功派生新版本草稿并自动回写变更单号！')
    refreshActiveECN()
    fetchECNs()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.msg || '派生失败')
  }
}

const handleMakeEffective = async () => {
  try {
    await ElMessageBox.confirm(
      `确定对工程变更单 [${activeECN.value.ecn_no}] 执行终验生效吗？\n\n生效后：\n1. 新版本图纸与零部件将激活为 RELEASED 锁定生效；\n2. 旧版底图将批量自动标记为作废（OBSOLETE）；\n3. 钉钉将向制造、生计、车间等协同部门广播生效公告！`,
      '终验生效确认',
      { confirmButtonText: '确认生效闭环', cancelButtonText: '取消', type: 'warning' }
    )
    makingEffective.value = true
    await api.post(`/ecn/${activeECN.value.id}/make-effective`)
    ElMessage.success(`工程变更单 [${activeECN.value.ecn_no}] 已正式生效闭环！`)
    refreshActiveECN()
    fetchECNs()
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error(e.response?.data?.msg || '操作失败')
    }
  } finally {
    makingEffective.value = false
  }
}

const handleDigitalSign = async (role: string) => {
  const roleNameMap: Record<string, string> = {
    craft: '工艺审查',
    quota: '定额核算',
    standard: '标准化审查',
    approve: '总工程师审定'
  }
  try {
    const { value } = await ElMessageBox.prompt(
      `确认以当前账号身份进行【${roleNameMap[role] || role}】电子签名，可输入签批意见：`,
      '跨部门协同电子会签',
      {
        confirmButtonText: '签署确认',
        cancelButtonText: '取消',
        inputPlaceholder: '审核通过，同意执行 (可选)'
      }
    )
    await api.post(`/ecn/${activeECN.value.id}/sign`, {
      role,
      signer_name: '', // 后端若为空将自动取当前登录用户
      opinion: value || '审核通过，同意执行'
    })
    ElMessage.success(`已完成【${roleNameMap[role]}】电子签名认证！`)
    refreshActiveECN()
    fetchECNs()
  } catch (e) {
    // cancel
  }
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定删除草稿工程变更单 [${row.ecn_no}] 吗？`, '警告', {
      type: 'warning'
    })
    await api.delete(`/ecn/${row.id}`)
    ElMessage.success('删除成功')
    fetchECNs()
  } catch (e) {
    // cancel
  }
}

onMounted(() => {
  fetchECNs()
  fetchOrgTree()
})
</script>

<style scoped>
/* 阶段 2.2: KPI 卡片与影响分析样式 */
.impact-content {
  padding: 8px 0;
}

.impact-kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-bottom: 16px;
}

.kpi-card {
  border-radius: 6px;
}

.kpi-label {
  font-size: 12px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.kpi-value {
  font-size: 20px;
  font-weight: 700;
  color: #303133;
}

.text-primary {
  color: #409eff;
}

.text-danger {
  color: #f56c6c;
}

.text-warning {
  color: #e6a23c;
}

.ecn-page {
  padding: 16px;
}

.search-card {
  margin-bottom: 16px;
}

.table-header-box {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.table-header-box .title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 700;
  font-size: 15px;
}

.pagination-box {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.ecn-steps {
  margin: 10px 0 24px 0;
}

.section-card {
  margin-bottom: 16px;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  font-size: 14px;
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
  font-size: 13px;
}

.meta-item .label {
  color: #909399;
  margin-right: 6px;
}

.reason-box {
  margin-top: 12px;
  padding: 10px 14px;
  background: #f8f9fa;
  border-radius: 4px;
  font-size: 13px;
  line-height: 1.6;
}

.reason-box .label {
  font-weight: 600;
  color: #606266;
  margin-right: 6px;
}

.review-box {
  background: #ecf5ff;
  border-left: 4px solid #409eff;
}

.signer-bar {
  display: flex;
  justify-content: space-between;
  background: #fbfbfb;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 12px;
  gap: 8px;
}

.signer-item {
  flex: 1;
  text-align: center;
  border-right: 1px dashed #e4e7ed;
  cursor: pointer;
  padding: 4px;
  transition: all 0.2s;
}

.signer-item:hover {
  background: #f0f7ff;
  border-radius: 4px;
}

.signer-item:last-child {
  border-right: none;
}

.role-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.signer-name {
  font-size: 14px;
  font-weight: 700;
  color: #303133;
}

.signer-name.active-sign {
  color: #409eff;
  font-size: 13px;
}

.sign-status {
  font-size: 11px;
  margin-top: 4px;
}

.effective-action-card {
  background: #f0f9eb;
  border: 1px solid #c2e7b0;
}

.effective-action-box {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.action-title {
  font-size: 15px;
  font-weight: 700;
  color: #67c23a;
  margin-bottom: 6px;
}

.action-desc {
  font-size: 12px;
  color: #606266;
  max-width: 480px;
  line-height: 1.5;
}
</style>
