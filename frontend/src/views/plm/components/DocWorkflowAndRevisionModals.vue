<template>
  <div>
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
          <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
            <el-tag
              size="small"
              :type="currentApprovalDoc?.lifecycle_state === 'IN_REVIEW' ? 'warning' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? 'success' : 'info')"
            >
              {{ currentApprovalDoc?.lifecycle_state === 'IN_REVIEW' ? '会签审批中' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '已发布生效' : currentApprovalDoc?.lifecycle_state) }}
            </el-tag>
            <el-tag
              v-if="approvalStatusData?.fast_track || currentApprovalDoc?.sign_records?.fast_track"
              size="small"
              type="warning"
              effect="dark"
            >
              ⚡ 小改快审通道
            </el-tag>
            <span style="font-weight: 600; color: #303133; font-size: 14px;">{{ currentApprovalDoc?.doc_code }}</span>
            <span style="color: #606266; font-size: 13px;">{{ currentApprovalDoc?.doc_name }}</span>
          </div>
          <el-button
            type="primary"
            link
            :icon="View"
            @click="emit('preview', currentApprovalDoc)"
          >
            在线审查图纸 / 查看受控签署
          </el-button>
        </div>

        <el-alert
          v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT' && !approvalFastTrack"
          title="发起审批后，图纸将进入《PLM 图文档会签与发布审批流》（工艺与标准化审查 → 技术部主管批准），审核通过后自动发布生效并锁定。"
          type="info"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />
        <el-alert
          v-else-if="currentApprovalDoc?.lifecycle_state === 'DRAFT' && approvalFastTrack"
          title="⚡ 小改快审通道（试制/临时非标图轻微勘误专属）：跳过多人会签，直达技术部主管单级审批；批准后可自动按原车间重发新版，大幅缩短车间等待时间！"
          type="success"
          show-icon
          :closable="false"
          style="margin-bottom: 16px;"
        />

        <div v-if="currentApprovalDoc?.lifecycle_state === 'DRAFT'">
          <el-form label-width="115px">
            <el-form-item label="审批通道">
              <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
                <el-radio-group
                  v-model="approvalFastTrack"
                  size="small"
                  @change="onApprovalChannelChange"
                >
                  <el-radio-button :label="false">
                    标准会签审批流
                  </el-radio-button>
                  <el-radio-button
                    :label="true"
                    :disabled="!isFastTrackStageAllowed(currentApprovalDoc)"
                  >
                    ⚡ 小改快审通道
                  </el-radio-button>
                </el-radio-group>
                <span
                  v-if="!isFastTrackStageAllowed(currentApprovalDoc)"
                  style="font-size: 12px; color: #f56c6c;"
                >
                  定型图纸禁止走快审，仅试制与临时非标图可用
                </span>
              </div>
            </el-form-item>

            <el-form-item
              v-if="!approvalFastTrack"
              label="会签审查人员"
            >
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

            <template v-if="approvalFastTrack">
              <el-form-item label="批准自动重发">
                <el-switch
                  v-model="approvalAutoRedistribute"
                  active-text="主管批准后自动重发通知车间"
                  inactive-text="批准后手动选择发放"
                />
              </el-form-item>
              <el-form-item
                v-if="approvalAutoRedistribute"
                label="重发目标车间"
              >
                <el-select
                  v-model="approvalRedistributeDepts"
                  multiple
                  filterable
                  placeholder="默认继承上一版发放车间；若留空且历史无发放记录则需批准后手动发放"
                  style="width: 100%;"
                >
                  <el-option
                    v-for="dept in departmentOptions"
                    :key="dept.id || dept.name"
                    :label="dept.name"
                    :value="dept.name"
                  />
                </el-select>
              </el-form-item>
            </template>

            <el-form-item :label="approvalFastTrack ? '勘误/小改说明' : '送审设计说明'">
              <el-input
                v-model="approvalSubmitNotes"
                type="textarea"
                rows="3"
                :placeholder="approvalFastTrack ? '请简述本次轻微勘误点（如：倒角由C0.5改为C1、文字笔误修正等），主管审核后将推送给车间' : '填写本次图纸设计编制说明或改版要点，提请工艺与主管会签'"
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
              :title="approvalStatusData?.can_distribute
                ? '本图纸已通过技术部主管终审批准！当前待发起人执行车间受控发放。'
                : (approvalStatusData && !approvalStatusData.has_workflow
                  ? '本图纸为存量导入或直接发布生效归档版本（未发起线上会签审批流程）。'
                  : '本图纸已完成工艺会签、主管终审与车间受控发放，全流程归档生效！')"
              :type="approvalStatusData?.can_distribute ? 'warning' : (approvalStatusData && !approvalStatusData.has_workflow ? 'info' : 'success')"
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
                :type="approvalStatusData?.instance?.status === 'PASSED'
                  ? 'success'
                  : (approvalStatusData?.instance?.status === 'REJECTED'
                    ? 'danger'
                    : (currentApprovalDoc?.lifecycle_state === 'RELEASED' && !approvalStatusData?.instance ? 'success' : 'warning'))"
              >
                {{ approvalStatusData?.instance?.status === 'PASSED'
                  ? '流程已归档生效'
                  : (approvalStatusData?.instance?.status === 'REJECTED'
                    ? '流程已驳回'
                    : (currentApprovalDoc?.lifecycle_state === 'RELEASED' && !approvalStatusData?.instance
                      ? '存量/直接发布归档'
                      : (approvalStatusData?.instance?.current_node_name || '流转中'))) }}
              </el-tag>
            </div>
            <el-timeline>
              <el-timeline-item
                :timestamp="approvalStatusData?.instance ? '发起编制送审' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '图档归档生效' : '发起编制送审')"
                placement="top"
                type="success"
              >
                <el-card
                  shadow="never"
                  style="padding: 6px 10px;"
                >
                  <div style="display: flex; justify-content: space-between;">
                    <span>
                      {{ approvalStatusData?.instance ? '发起编制人：' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '建档/编制人：' : '发起编制人：') }}
                      <strong>{{ approvalStatusData?.instance?.initiator_name || currentApprovalDoc?.created_by || '-' }}</strong>
                    </span>
                    <el-tag
                      size="small"
                      type="success"
                    >
                      {{ approvalStatusData?.instance ? '已发起' : (currentApprovalDoc?.lifecycle_state === 'RELEASED' ? '已归档生效' : '已发起') }}
                    </el-tag>
                  </div>
                  <div style="color: #909399; font-size: 12px; margin-top: 4px;">
                    {{ approvalStatusData?.instance
                      ? `送审时间：${approvalStatusData.instance.start_time || '-'}`
                      : `生效/归档时间：${formatTime(currentApprovalDoc?.effective_date || currentApprovalDoc?.created_at)}` }}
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
              :title="approvalStatusData?.fast_track && approvalStatusData?.auto_redistribute && approvalStatusData?.redistribute_depts?.length
                ? `⚡ 本单为【小改快审通道】：您点击【核准批准并发布】后，图纸将立即生效并自动重发通知 [${approvalStatusData.redistribute_depts.join('、')}]，无需二次发放。`
                : '💡 您当前处于【技术部主管终审批准】节点。点击【核准批准并发布】后，系统将自动加盖受控签章并转由发起人进行车间受控发放。'"
              :type="approvalStatusData?.fast_track ? 'success' : 'warning'"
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
          :type="approvalFastTrack ? 'warning' : 'primary'"
          :loading="approvalSubmitting"
          @click="submitApprovalFlow"
        >
          {{ approvalFastTrack ? '⚡ 立即提交主管快审' : '立即发起送审' }}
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
            @click="emit('preview', currentApprovalDoc)"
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
      width="680px"
      destroy-on-close
    >
      <el-alert
        v-if="!reviseForm.is_fast_track"
        title="改版派生新图纸版本，原已发布版本不受影响保持可追溯。上传新图纸后可发起会签审批并发布生效。"
        type="info"
        show-icon
        :closable="false"
        style="margin-bottom: 14px;"
      />
      <el-alert
        v-else
        title="⚡ 小改快审模式（试制/临时非标图勘误专属）：派生小版次（如 A.1），跳过多人会签直达技术主管审批，批准后可自动按原发放车间重发更新！"
        type="success"
        show-icon
        :closable="false"
        style="margin-bottom: 14px;"
      />
      <el-form
        ref="reviseFormRef"
        :model="reviseForm"
        :rules="reviseRules"
        label-width="120px"
      >
        <el-form-item label="改版审批通道">
          <div style="display: flex; align-items: center; gap: 10px; flex-wrap: wrap;">
            <el-radio-group
              v-model="reviseForm.is_fast_track"
              size="small"
              @change="onReviseChannelChange"
            >
              <el-radio-button :label="false">
                标准改版派生
              </el-radio-button>
              <el-radio-button
                :label="true"
                :disabled="!isFastTrackStageAllowed(currentReviseDoc)"
              >
                ⚡ 小改快审通道（轻微勘误）
              </el-radio-button>
            </el-radio-group>
            <el-tag
              v-if="!isFastTrackStageAllowed(currentReviseDoc)"
              size="small"
              type="danger"
              effect="plain"
            >
              定型图纸为量产受控图，禁止走小改快审，请走标准会签或 ECN
            </el-tag>
          </div>
        </el-form-item>

        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item
              label="新工程版本号"
              prop="new_revision"
            >
              <el-input
                v-model="reviseForm.new_revision"
                :placeholder="reviseForm.is_fast_track ? '建议小版次: A.1, A.2' : '如: B, C, V2.0'"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item
              :label="reviseForm.is_fast_track ? '勘误通知编号' : '图框更改文件号'"
              prop="change_order_no"
            >
              <el-input
                v-model="reviseForm.change_order_no"
                :placeholder="reviseForm.is_fast_track ? '如: ERRATA-2026...' : '如: 2026 设 08'"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item
          :label="reviseForm.is_fast_track ? '轻微勘误说明' : '改版说明'"
          prop="notes"
        >
          <el-input
            v-model="reviseForm.notes"
            type="textarea"
            :placeholder="reviseForm.is_fast_track ? '请简述本次轻微勘误内容（如：尺寸标注笔误修正、倒角由C0.5改为C1等）' : '请详细记录本次图纸改版的原因与设计修正要点'"
          />
        </el-form-item>

        <div
          v-if="reviseForm.is_fast_track"
          class="fast-track-box"
        >
          <el-row :gutter="12">
            <el-col :span="12">
              <el-form-item label="直达主管快审">
                <el-switch
                  v-model="reviseForm.auto_submit_approval"
                  active-text="派生后立即送审"
                  inactive-text="仅派生草稿"
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item
                v-if="reviseForm.auto_submit_approval"
                label="批准自动重发"
              >
                <el-switch
                  v-model="reviseForm.auto_redistribute"
                  active-text="按原车间自动重发"
                  inactive-text="批准后手动发放"
                />
              </el-form-item>
            </el-col>
          </el-row>
          <el-row
            v-if="reviseForm.auto_submit_approval"
            :gutter="12"
          >
            <el-col :span="12">
              <el-form-item label="技术主管快审人">
                <el-select
                  v-model="reviseForm.approver_id"
                  filterable
                  clearable
                  placeholder="默认由技术主管/管理员审批"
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
            </el-col>
            <el-col :span="12">
              <el-form-item
                v-if="reviseForm.auto_redistribute"
                label="自动重发车间"
              >
                <el-select
                  v-model="reviseForm.redistribute_depts"
                  multiple
                  filterable
                  collapse-tags
                  placeholder="默认继承上一版发放车间"
                  style="width: 100%;"
                >
                  <el-option
                    v-for="dept in departmentOptions"
                    :key="dept.id || dept.name"
                    :label="dept.name"
                    :value="dept.name"
                  />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>
        </div>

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
          {{ reviseForm.is_fast_track && reviseForm.auto_submit_approval ? '⚡ 派生并直达主管快审' : '确认派生新版本' }}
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
                    @click="emit('open-3d', rev)"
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
                    @click="openApprovalDialog({
                      ...activeHistoryDoc,
                      ...rev,
                      document_id: activeHistoryDoc?.id || rev.document_id,
                      id: rev.id,
                      current_revision_id: rev.id,
                      revision_id: rev.id
                    }, rev.id)"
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
                    @click="emit('download', rev)"
                  >
                    {{ rev.file_name }} ({{ formatFileSize(rev.file_size) }})
                  </a>
                  <span v-else>-</span>
                </div>
                <div class="meta-item">
                  <span class="label">创建人员:</span> {{ rev.created_by || '-' }}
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
import { ref, computed } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Tickets, Bell, View, Share, UploadFilled, Box } from '@element-plus/icons-vue'
import api from '@/api'

const emit = defineEmits<{
  (e: 'refresh'): void
  (e: 'preview', doc: any): void
  (e: 'open-3d', rev: any): void
  (e: 'download', rev: any): void
  (e: 'distributed', payload: { docId: number; distributeDepts: string[]; signRecords?: any }): void
}>()

const uploadHeaders = computed(() => {
  const token = localStorage.getItem('token')
  return token ? { Authorization: 'Bearer ' + token } : {}
})

// 审批流相关
const approvalDialogVisible = ref(false)
const approvalLoading = ref(false)
const approvalSubmitting = ref(false)
const currentApprovalDoc = ref<any>(null)
const approvalSubmitNotes = ref('')
const approvalComment = ref('会签审查合格，准予发布')
const approvalStatusData = ref<any>(null)
const approvalReviewerIds = ref<number[]>([])
const approvalApproverId = ref<number | null>(null)
const approvalFastTrack = ref(false)
const approvalAutoRedistribute = ref(true)
const approvalRedistributeDepts = ref<string[]>([])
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
  companion_3d_url: '',
  is_fast_track: false,
  auto_submit_approval: true,
  approver_id: null as number | null,
  auto_redistribute: true,
  redistribute_depts: [] as string[]
})

const isFastTrackStageAllowed = (doc: any) => {
  const stage = (doc?.drawing_stage || '').toUpperCase()
  return stage === 'TEMPORARY' || stage === 'PROTOTYPE'
}

const computeNextRevision = (currRev: string, fastTrack: boolean) => {
  const clean = (currRev || 'A').trim()
  if (fastTrack) {
    const dotMatch = clean.match(/^(.+)\.(\d+)$/)
    if (dotMatch) {
      return `${dotMatch[1]}.${Number(dotMatch[2]) + 1}`
    }
    return `${clean}.1`
  }
  if (clean.length === 1 && clean >= 'A' && clean < 'Z') {
    return String.fromCharCode(clean.charCodeAt(0) + 1)
  }
  const majorChar = clean.match(/^([A-Z])\.\d+$/)
  if (majorChar && majorChar[1] < 'Z') {
    return String.fromCharCode(majorChar[1].charCodeAt(0) + 1)
  }
  return `${clean}.1`
}

const reviseRules = {
  new_revision: [{ required: true, message: '请输入新版本号', trigger: 'blur' }]
}

// 版本链历史抽屉
const revisionsDrawerVisible = ref(false)
const revisionsLoading = ref(false)
const activeHistoryDoc = ref<any>(null)
const historyRevisions = ref<any[]>([])

const resolveDocAndRevIds = (row: any, targetRevId?: number): { docId: number | null; revId: number | null } => {
  if (!row) return { docId: null, revId: targetRevId ? Number(targetRevId) : null }
  // 当入参来自版本链抽屉 ({ ...activeHistoryDoc, ...rev }) 时，document_id 才是主档 ID，rev.id 为版本 ID
  const isRevisionMerged = Boolean(row.document_id)
  const docId = isRevisionMerged
    ? Number(row.document_id)
    : (row.id ? Number(row.id) : null)
  const revId = targetRevId
    ? Number(targetRevId)
    : isRevisionMerged
      ? (row.revision_id || row.id || row.current_revision_id ? Number(row.revision_id || row.id || row.current_revision_id) : null)
      : (row.current_revision_id
        ? Number(row.current_revision_id)
        : (row.current_revision?.id ? Number(row.current_revision.id) : null))
  return { docId, revId }
}

const is3DFormat = (ext?: string) => {
  if (!ext) return false
  const lower = ext.toLowerCase()
  return ['.sldprt', '.sldasm', '.step', '.stp', '.x_t', '.x_b', '.stl', '.glb', '.gltf'].includes(lower)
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

const formatFileSize = (bytes: number) => {
  if (!bytes) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return (bytes / Math.pow(k, i)).toFixed(2) + ' ' + sizes[i]
}

const formatTime = (timeStr?: string) => {
  if (!timeStr) return '-'
  return timeStr.replace('T', ' ').substring(0, 19)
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
  const extLower = (data.file_ext || '').toLowerCase()
  const is3DModel = ['.glb', '.gltf', '.stl'].includes(extLower)
  if (is3DModel) {
    reviseForm.value.companion_3d_url = data.companion_3d_url || data.file_path
  } else if (extLower === '.pdf' || data.is_previewable) {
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
  const extLower = (data.file_ext || '').toLowerCase()
  if (!['.pdf', '.png', '.jpg', '.jpeg', '.svg', '.webp'].includes(extLower)) {
    ElMessage.warning('伴生预览件仅支持 PDF 或图片格式，请勿在此处上传 3D 模型或 CAD 源文件')
    return
  }
  reviseForm.value.preview_url = data.preview_url || data.file_path
  if (!reviseForm.value.file_path) {
    reviseForm.value.file_name = data.file_name
    reviseForm.value.file_path = data.file_path
    reviseForm.value.file_size = data.file_size
    reviseForm.value.file_ext = data.file_ext
    reviseForm.value.file_hash = data.file_hash
  }
  ElMessage.success('新版 PDF 预览件已挂载就绪')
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

const openApprovalDialog = async (row: any, targetRevId?: number) => {
  const { docId, revId } = resolveDocAndRevIds(row, targetRevId)
  currentApprovalDoc.value = {
    ...row,
    ...(docId ? { document_id: docId } : {}),
    ...(revId ? { current_revision_id: revId, revision_id: revId } : {})
  }
  approvalStatusData.value = null
  approvalDialogVisible.value = true
  approvalSubmitNotes.value = ''
  approvalReviewerIds.value = []
  approvalApproverId.value = null
  approvalFastTrack.value = false
  approvalAutoRedistribute.value = true
  approvalRedistributeDepts.value = Array.isArray(row?.distribute_depts) ? [...row.distribute_depts] : []
  approvalComment.value = '会签审查合格，准予发布'

  if (row.lifecycle_state === 'DRAFT') {
    loadCandidateUsers()
    loadDistributionDepartments()
  }

  if ((row.lifecycle_state === 'IN_REVIEW' || row.lifecycle_state === 'RELEASED') && docId && revId) {
    approvalLoading.value = true
    try {
      const res: any = await api.get(`/documents/${docId}/revisions/${revId}/approval-status`)
      approvalStatusData.value = res
      if (res?.instance?.current_node_id === 'node_approve_lead') {
        approvalComment.value = '经审核符合技术与工艺要求，核准批准并发布'
      } else if (res?.instance?.current_node_id === 'node_review_craft') {
        approvalComment.value = '会签审查合格，准予推进'
      }
    } catch (e: any) {
      ElMessage.error(e?.response?.data?.detail || e?.response?.data?.msg || e?.message || '获取审批流状态失败')
    } finally {
      approvalLoading.value = false
    }
  }
}

const onApprovalChannelChange = (fastTrack: boolean) => {
  if (fastTrack) {
    loadCandidateUsers()
    loadDistributionDepartments()
    approvalReviewerIds.value = []
    approvalAutoRedistribute.value = true
  }
}

const submitApprovalFlow = async () => {
  if (!currentApprovalDoc.value) return
  const { docId, revId } = resolveDocAndRevIds(currentApprovalDoc.value)
  if (!docId || !revId) {
    ElMessage.error('未找到有效的图文档或版本ID')
    return
  }
  if (approvalFastTrack.value && !isFastTrackStageAllowed(currentApprovalDoc.value)) {
    ElMessage.warning('定型图纸禁止走小改快审通道，仅试制与临时非标图支持快审！')
    return
  }
  approvalSubmitting.value = true
  try {
    await api.post(`/documents/${docId}/revisions/${revId}/submit-approval`, {
      notes: approvalSubmitNotes.value,
      reviewer_ids: approvalFastTrack.value
        ? undefined
        : (approvalReviewerIds.value.length ? approvalReviewerIds.value : undefined),
      approver_id: approvalApproverId.value || undefined,
      fast_track: approvalFastTrack.value,
      auto_redistribute: approvalFastTrack.value ? approvalAutoRedistribute.value : true,
      redistribute_depts: approvalFastTrack.value && approvalAutoRedistribute.value && approvalRedistributeDepts.value.length
        ? approvalRedistributeDepts.value
        : undefined
    })
    ElMessage.success(
      approvalFastTrack.value
        ? '⚡ 已进入小改快审通道，直达技术部主管审批！'
        : '已成功发起《PLM 图文档会签与发布审批流》！'
    )
    approvalDialogVisible.value = false
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '发起审批失败')
  } finally {
    approvalSubmitting.value = false
  }
}

const executeApproveFlow = async (action: 'PASS' | 'REJECT') => {
  if (!currentApprovalDoc.value) return
  const doc = currentApprovalDoc.value
  const { docId, revId } = resolveDocAndRevIds(doc)
  if (!docId || !revId) return
  approvalSubmitting.value = true
  try {
    const res: any = await api.post(`/documents/${docId}/revisions/${revId}/approve-flow`, null, {
      params: {
        action,
        comment: approvalComment.value
      }
    })
    const flowData = res?.data || res
    ElMessage.success(flowData?.msg || res?.msg || '审批操作成功！')
    approvalDialogVisible.value = false
    emit('refresh')

    if (
      action === 'PASS' &&
      !flowData?.auto_distributed &&
      (flowData?.can_distribute || flowData?.status === 'PASSED' || flowData?.current_node_name?.includes('受控发放'))
    ) {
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
    ElMessage.error(e.response?.data?.detail || e.message || '审批操作失败')
  } finally {
    approvalSubmitting.value = false
  }
}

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
  const { docId, revId } = resolveDocAndRevIds(row, targetRevId)
  currentDistributeDoc.value = {
    ...row,
    ...(docId ? { document_id: docId } : {}),
    ...(revId ? { current_revision_id: revId, revision_id: revId } : {})
  }
  distributeDepts.value = row.distribute_depts && row.distribute_depts.length ? [...row.distribute_depts] : ['下料车间', '金工车间', '总装车间', '质保部']
  distributeNotes.value = '请各车间遵照最新受控工程图样安排生产与检验'
  distributeDialogVisible.value = true
  distributeLoading.value = true
  try {
    await loadDistributionDepartments()
    if (docId && revId) {
      const statusRes: any = await api.get(`/documents/${docId}/revisions/${revId}/approval-status`)
      if (statusRes?.sign_records) {
        currentDistributeDoc.value.sign_records = statusRes.sign_records
      }
    }
  } catch {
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
  const { docId, revId } = resolveDocAndRevIds(currentDistributeDoc.value)
  if (!docId || !revId) return
  distributing.value = true
  try {
    const res: any = await api.post(`/documents/${docId}/revisions/${revId}/distribute`, {
      distribute_depts: distributeDepts.value,
      notes: distributeNotes.value
    })
    ElMessage.success(res?.msg || '图纸已成功受控发放至指定部门！')
    distributeDialogVisible.value = false
    emit('distributed', {
      docId,
      distributeDepts: distributeDepts.value,
      signRecords: res?.data?.sign_records
    })
    emit('refresh')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || e.message || '受控发放失败')
  } finally {
    distributing.value = false
  }
}

const onReviseChannelChange = (fastTrack: boolean) => {
  const row = currentReviseDoc.value
  const currRev = row?.revision || 'A'
  reviseForm.value.new_revision = computeNextRevision(currRev, fastTrack)
  const randSuffix = Math.floor(1000 + Math.random() * 9000)
  const year = new Date().getFullYear()
  reviseForm.value.change_order_no = fastTrack ? `ERRATA-${year}-${randSuffix}` : `ECO-${year}-${randSuffix}`
  if (fastTrack) {
    reviseForm.value.notes = `基于版本 Rev ${currRev} 轻微勘误（小改快审）`
    loadCandidateUsers()
    loadDistributionDepartments()
  } else {
    reviseForm.value.notes = `基于图纸版本 Rev ${currRev} 派生新版本`
  }
}

const openReviseDialog = (row: any) => {
  currentReviseDoc.value = row
  const currRev = row.revision || 'A'
  const nextRev = computeNextRevision(currRev, false)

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
    companion_3d_url: row.companion_3d_url || '',
    is_fast_track: false,
    auto_submit_approval: true,
    approver_id: null,
    auto_redistribute: true,
    redistribute_depts: Array.isArray(row?.distribute_depts) ? [...row.distribute_depts] : []
  }
  reviseDialogVisible.value = true
}

const submitRevise = async () => {
  if (!reviseFormRef.value) return
  await reviseFormRef.value.validate(async (valid: boolean) => {
    if (valid && currentReviseDoc.value) {
      if (reviseForm.value.is_fast_track && !isFastTrackStageAllowed(currentReviseDoc.value)) {
        ElMessage.warning('定型图纸禁止走小改快审通道，仅试制与临时非标图可用！')
        return
      }
      if (!reviseForm.value.file_path && reviseForm.value.preview_url) {
        reviseForm.value.file_path = reviseForm.value.preview_url
        if (!reviseForm.value.file_name) {
          reviseForm.value.file_name = '新版图纸.pdf'
        }
        reviseForm.value.file_ext = '.pdf'
      }

      revising.value = true
      try {
        const { docId } = resolveDocAndRevIds(currentReviseDoc.value)
        if (!docId) {
          ElMessage.error('未识别到图文档主档ID')
          return
        }
        const payload = {
          ...reviseForm.value,
          approver_id: reviseForm.value.approver_id || undefined,
          redistribute_depts: reviseForm.value.is_fast_track && reviseForm.value.auto_redistribute && reviseForm.value.redistribute_depts.length
            ? reviseForm.value.redistribute_depts
            : undefined
        }
        const res: any = await api.post(`/documents/${docId}/revise`, payload)
        ElMessage.success(
          res?.fast_track_submitted
            ? `⚡ 已派生小版本 [Rev ${reviseForm.value.new_revision}] 并直达技术主管快审！`
            : `成功派生新图纸版本 [Rev ${reviseForm.value.new_revision}]！`
        )
        reviseDialogVisible.value = false
        emit('refresh')
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || e.message || '改版派生失败')
      } finally {
        revising.value = false
      }
    }
  })
}

const openRevisionsDrawer = async (row: any) => {
  const { docId } = resolveDocAndRevIds(row)
  activeHistoryDoc.value = row
  revisionsDrawerVisible.value = true
  revisionsLoading.value = true
  try {
    if (!docId) {
      historyRevisions.value = []
      return
    }
    const res: any = await api.get(`/documents/${docId}/revisions`)
    historyRevisions.value = res || []
  } catch {
    ElMessage.error('加载版本链失败')
  } finally {
    revisionsLoading.value = false
  }
}

const openPreviewDrawerRev = (rev: any) => {
  const docId = activeHistoryDoc.value?.id || rev.document_id
  emit('preview', {
    ...activeHistoryDoc.value,
    ...rev,
    document_id: docId,
    id: rev.id,
    revision_id: rev.id,
    current_revision_id: rev.id
  })
}

defineExpose({
  openApprovalDialog,
  openDistributeDialog,
  openReviseDialog,
  openRevisionsDrawer
})
</script>

<style scoped>
.compact-uploader :deep(.el-upload-dragger) {
  padding: 16px 10px;
}

.compact-uploader .el-icon--upload {
  font-size: 32px;
  margin-bottom: 4px;
}

.uploaded-badge {
  margin-top: 6px;
}

.fast-track-box {
  background: #fdf6ec;
  border: 1px dashed #e6a23c;
  border-radius: 6px;
  padding: 12px 12px 0;
  margin-bottom: 14px;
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

.file-link {
  color: #409eff;
  text-decoration: none;
  font-weight: 500;
}

.file-link:hover {
  text-decoration: underline;
}
</style>
