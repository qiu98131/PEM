<template>
  <div class="touch-station-container">
    <!-- 顶部工业信息栏 -->
    <header class="station-header">
      <div class="header-left">
        <div class="system-badge">
          <el-icon><Monitor /></el-icon>
          <span>MES 工位触屏作业终端</span>
        </div>
        <div class="station-select-box">
          <span class="label">当前工位:</span>
          <el-select
            v-model="selectedStationId"
            placeholder="请选择工作中心/工位机"
            class="station-select"
            size="large"
            @change="handleStationChange"
          >
            <el-option
              v-for="st in stationList"
              :key="st.id"
              :label="`${st.center_code} - ${st.center_name}`"
              :value="st.id"
            />
          </el-select>
        </div>
      </div>

      <div class="header-right">
        <!-- 工位运行状态指示灯 -->
        <div
          class="status-indicator"
          :class="stationStatusClass"
        >
          <span class="status-dot" />
          <span class="status-text">{{ stationStatusLabel }}</span>
        </div>

        <!-- 现场安灯呼叫大按钮 -->
        <el-button
          type="danger"
          size="large"
          class="andon-call-btn"
          @click="openAndonDialog"
        >
          <el-icon><WarningFilled /></el-icon>
          <span>现场安灯呼叫</span>
        </el-button>
      </div>
    </header>

    <!-- 条码扫码与在制任务检索条 -->
    <section class="scan-bar-section">
      <div class="scan-input-wrapper">
        <el-icon class="scan-icon">
          <Aim />
        </el-icon>
        <el-input
          v-model="scanBarcode"
          placeholder="请扫码枪扫描流转卡条码 (TRV-...) 或工单号 (WO-...) 快速过站"
          size="large"
          clearable
          class="large-scan-input"
          @keyup.enter="handleScanBarcode"
        >
          <template #append>
            <el-button
              type="primary"
              size="large"
              @click="handleScanBarcode"
            >
              检索并进站
            </el-button>
          </template>
        </el-input>
      </div>
      <div class="scan-shortcuts">
        <el-button
          size="large"
          @click="fetchStationContext"
        >
          <el-icon><Refresh /></el-icon> 刷新台账
        </el-button>
      </div>
    </section>

    <!-- 主体作业区 -->
    <div class="station-body">
      <!-- 若无在制任务提示 -->
      <div
        v-if="!activeTraveler"
        class="empty-traveler-card"
      >
        <el-empty description="当前工位暂无在制作业流转卡，请扫描电子流转卡条码进站开工">
          <template #extra>
            <div
              v-if="queuedTravelers.length > 0"
              class="queued-hint"
            >
              <span class="hint-title">工位待开工排队队列 ({{ queuedTravelers.length }} 张):</span>
              <div class="queued-badges">
                <el-tag
                  v-for="q in queuedTravelers"
                  :key="q.id"
                  size="large"
                  class="queued-tag"
                  @click="selectQueuedTraveler(q)"
                >
                  {{ q.traveler_no }} ({{ q.material_code }})
                </el-tag>
              </div>
            </div>
          </template>
        </el-empty>
      </div>

      <!-- 核心在制作业看板 -->
      <div
        v-else
        class="active-job-layout"
      >
        <!-- 左侧：流转卡主件信息与工单谱系 -->
        <div class="job-info-card">
          <div class="card-title-bar">
            <span class="title-text">
              <el-icon><Document /></el-icon>
              当前在制流转卡
            </span>
            <el-tag
              size="large"
              type="success"
              effect="dark"
            >
              {{ activeTraveler.status }}
            </el-tag>
          </div>

          <div class="info-grid">
            <div class="info-item">
              <span class="k">流转卡号:</span>
              <span class="v strong text-primary">{{ activeTraveler.traveler_no }}</span>
            </div>
            <div class="info-item">
              <span class="k">非标作业号:</span>
              <span class="v badge-job">{{ activeTraveler.job_no || 'T26012' }}</span>
            </div>
            <div class="info-item">
              <span class="k">产品编码:</span>
              <span class="v strong">{{ activeTraveler.material_code }}</span>
            </div>
            <div class="info-item">
              <span class="k">产品名称:</span>
              <span class="v">{{ activeTraveler.material_name }}</span>
            </div>
            <div class="info-item">
              <span class="k">制造序列号(SN):</span>
              <span class="v strong text-success">{{ activeTraveler.serial_no || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="k">工程图号:</span>
              <span class="v">{{ activeTraveler.drawing_no || '-' }}</span>
            </div>
            <div class="info-item">
              <span class="k">派工投产数:</span>
              <span class="v qty-highlight">{{ activeTraveler.planned_qty }} 件</span>
            </div>
            <div class="info-item">
              <span class="k">齐套状态:</span>
              <el-tag
                size="small"
                :type="activeTraveler.kitting_status === 'READY' ? 'success' : 'warning'"
              >
                {{ activeTraveler.kitting_status === 'READY' ? '100% 齐套' : '缺料放行' }}
              </el-tag>
            </div>
          </div>

          <!-- 工步流程条 -->
          <div class="bop-steps-preview">
            <div class="bop-title">
              冻结 BOP 工序执行链:
            </div>
            <div class="bop-step-chips">
              <div
                v-for="op in activeTravelerExecutions"
                :key="op.id"
                class="bop-step-chip"
                :class="{
                  'active-chip': op.sequence === activeTraveler.current_operation_seq,
                  'done-chip': op.status === 'COMPLETED'
                }"
              >
                <span class="seq">{{ op.sequence }}</span>
                <span class="name">{{ op.operation_name }}</span>
                <el-tag
                  v-if="op.is_quality_gate"
                  size="small"
                  type="danger"
                  effect="plain"
                  class="gate-tag"
                >
                  门禁
                </el-tag>
                <el-icon v-if="op.status === 'COMPLETED'">
                  <Check />
                </el-icon>
              </div>
            </div>
          </div>
        </div>

        <!-- 右侧：当前工位待办工序与触摸作业动作区 -->
        <div class="operation-action-card">
          <div class="op-header">
            <div class="op-num">
              工序 {{ currentOperation?.sequence || activeTraveler.current_operation_seq }}:
              <span class="op-title">{{ currentOperation?.operation_name || '工步作业' }}</span>
            </div>
            <div class="op-time-tag">
              标准定额工时: <strong>{{ currentOperation?.standard_labor_hours || 1.0 }} 小时</strong>
            </div>
          </div>

          <!-- 工序当前执行状态 -->
          <div
            class="op-status-strip"
            :class="`op-status-${currentOperation?.status || 'PENDING'}`"
          >
            <span class="strip-label">工步状态:</span>
            <span class="strip-val">{{ getOpStatusLabel(currentOperation?.status) }}</span>
            <span
              v-if="currentOperation?.clock_in_time"
              class="clock-in-hint"
            >
              打卡时间: {{ formatDateTime(currentOperation.clock_in_time) }}
            </span>
          </div>

          <!-- 触控大按钮操作矩阵 -->
          <div class="action-btn-grid">
            <!-- 1. 开工打卡 -->
            <button
              class="touch-action-btn btn-clockin"
              :disabled="currentOperation?.status === 'IN_PROGRESS' || currentOperation?.status === 'COMPLETED'"
              @click="handleClockIn"
            >
              <el-icon class="touch-icon">
                <VideoPlay />
              </el-icon>
              <span class="btn-main-text">工序开工打卡</span>
              <span class="btn-sub-text">工位机开始计时核算工时</span>
            </button>

            <!-- 2. 查看 EWI 电子作业指导书 -->
            <button
              class="touch-action-btn btn-ewi"
              @click="openEwiModal"
            >
              <el-icon class="touch-icon">
                <Reading />
              </el-icon>
              <span class="btn-main-text">EWI 作业指导书</span>
              <span class="btn-sub-text">免插件秒级查 3D 模型与 PDF 图纸</span>
            </button>

            <!-- 3. 完工报工过站 -->
            <button
              class="touch-action-btn btn-report"
              :disabled="currentOperation?.status !== 'IN_PROGRESS'"
              @click="openReportDialog"
            >
              <el-icon class="touch-icon">
                <CircleCheck />
              </el-icon>
              <span class="btn-main-text">完工报工过站</span>
              <span class="btn-sub-text">录入良品/废品并推进下一道工序</span>
            </button>

            <!-- 4. 质量门禁检验签署 -->
            <button
              class="touch-action-btn btn-gate"
              :class="{ 'gate-alert-active': currentOperation?.is_quality_gate && !currentOperation?.quality_inspected }"
              @click="openGateInspectModal"
            >
              <el-icon class="touch-icon">
                <DocumentChecked />
              </el-icon>
              <span class="btn-main-text">质量门禁签署</span>
              <span class="btn-sub-text">{{ currentOperation?.quality_inspected ? '已检验放行' : (currentOperation?.is_quality_gate ? '关键工序需质检签署' : '常规质量抽检录入') }}</span>
            </button>

            <!-- 5. 整机装配扫码上件 -->
            <button
              class="touch-action-btn btn-assemble"
              @click="openStationAssembleModal"
            >
              <el-icon class="touch-icon">
                <Connection />
              </el-icon>
              <span class="btn-main-text">装配扫码上件</span>
              <span class="btn-sub-text">扫关键件电机/阀芯序列号防重装</span>
            </button>
          </div>

          <!-- 现场活动安灯警报提示栏 (若存在报警) -->
          <div
            v-if="stationActiveAndons.length > 0"
            class="station-andon-alert-card"
          >
            <div class="alert-head">
              <el-icon class="blink">
                <Warning />
              </el-icon>
              <span>现场活动安灯警报 ({{ stationActiveAndons.length }} 件未消警):</span>
            </div>
            <div
              v-for="an in stationActiveAndons"
              :key="an.id"
              class="andon-item-row"
              :class="`andon-row-${an.severity}`"
            >
              <div class="row-left">
                <el-tag
                  size="small"
                  :type="an.severity === 'CRITICAL' ? 'danger' : 'warning'"
                >
                  {{ an.severity === 'CRITICAL' ? '严重停线' : '工序异常' }}
                </el-tag>
                <span class="an-title">{{ an.title }}</span>
                <span class="an-type">[{{ getAndonTypeLabel(an.event_type) }}]</span>
              </div>
              <div class="row-right">
                <span class="an-status">{{ an.status === 'TRIGGERED' ? '待接单' : '处置中' }}</span>
                <el-button
                  v-if="an.status === 'TRIGGERED'"
                  size="small"
                  type="warning"
                  @click="handleRespondAndon(an)"
                >
                  到场接单
                </el-button>
                <el-button
                  v-if="an.status === 'RESPONDED'"
                  size="small"
                  type="success"
                  @click="openResolveDialog(an)"
                >
                  排除消警
                </el-button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== EWI 电子作业指导与伴生 3D/PDF 图纸弹窗 ==================== -->
    <el-dialog
      v-model="ewiDialogVisible"
      title="EWI 电子作业指导书 (Electronic Work Instruction)"
      width="90%"
      top="4vh"
      destroy-on-close
      class="ewi-fullscreen-dialog"
    >
      <div
        v-if="ewiData"
        class="ewi-content-body"
      >
        <div class="ewi-header-meta">
          <div class="meta-item">
            <span class="k">工序编码:</span>
            <span class="v strong">{{ ewiData.operation_no }} - {{ ewiData.operation_name }}</span>
          </div>
          <div class="meta-item">
            <span class="k">标准加工定额:</span>
            <span class="v">{{ ewiData.standard_labor_hours }} 小时</span>
          </div>
          <div class="meta-item">
            <span class="k">工程图号:</span>
            <span class="v strong">{{ ewiData.drawing_code || '受控中' }}</span>
          </div>
          <div class="meta-item actions">
            <el-button
              v-if="ewiData.model_3d_url"
              type="primary"
              size="default"
              @click="open3DViewer"
            >
              <el-icon><Box /></el-icon> 查阅伴生 3D 轻量模型 (.glb/.stl)
            </el-button>
            <el-button
              v-if="ewiData.drawing_url"
              type="success"
              size="default"
              @click="openPdfDrawing"
            >
              <el-icon><Document /></el-icon> 预览 2D PDF 工程图
            </el-button>
          </div>
        </div>

        <div class="ewi-panels">
          <div class="ewi-guide-panel">
            <div class="panel-sec-title">
              工步操作要求与技术公差说明:
            </div>
            <div class="guide-text-box">
              {{ ewiData.description || '按车间受控图纸尺寸加工，注意保持工装机夹清洁' }}
            </div>
          </div>

          <!-- 2D PDF 或 3D 快速嵌入查图区域 -->
          <div class="ewi-embed-preview">
            <div class="panel-sec-title">
              图纸与三维实体轻量查图窗:
            </div>
            <div
              v-if="embeddedPdfUrl"
              class="pdf-container"
            >
              <iframe
                :src="embeddedPdfUrl"
                class="pdf-iframe"
              />
            </div>
            <div
              v-else-if="ewiData.model_3d_url"
              class="model-hint-container"
            >
              <el-icon class="icon-3d">
                <Box />
              </el-icon>
              <p>当前零部件已配置 SolidWorks / AutoCAD 伴生 3D 轻量化模型 ({{ getExt(ewiData.model_3d_url) }})</p>
              <el-button
                type="primary"
                size="large"
                @click="open3DViewer"
              >
                点击呼出 3D 数字样机互动视界
              </el-button>
            </div>
            <div
              v-else
              class="empty-drawing"
            >
              <el-empty description="当前物料暂未上传伴生 3D 模型或 PDF 工程图，可联系研发工艺员上传" />
            </div>
          </div>
        </div>
      </div>
      <template #footer>
        <el-button
          size="large"
          @click="ewiDialogVisible = false"
        >
          关闭查图
        </el-button>
      </template>
    </el-dialog>

    <!-- 3D 数字样机查看器组件 -->
    <ThreeDViewerDialog
      v-model="threeDVisible"
      :doc-code="ewiData?.drawing_code || ewiData?.material_code || '3D-MODEL'"
      :doc-name="ewiData?.material_name || '工件三维模型'"
      :model-url="current3DModelUrl"
      :file-ext="current3DExt"
    />

    <!-- ==================== 完工报工过站大弹窗 ==================== -->
    <el-dialog
      v-model="reportDialogVisible"
      title="工序完工报工与过站确认"
      width="560px"
      top="15vh"
      destroy-on-close
    >
      <el-form
        label-position="top"
        class="touch-form"
      >
        <el-form-item label="良品产出数量 (件):">
          <el-input-number
            v-model="reportForm.good_qty"
            :min="0"
            :max="activeTraveler?.planned_qty || 9999"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="报废/不良品数量 (件):">
          <el-input-number
            v-model="reportForm.defect_qty"
            :min="0"
            :max="activeTraveler?.planned_qty || 9999"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="实际工时合计 (小时):">
          <el-input-number
            v-model="reportForm.actual_hours"
            :min="0.1"
            :step="0.5"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="报工说明/公差实测记录:">
          <el-input
            v-model="reportForm.notes"
            type="textarea"
            :rows="3"
            placeholder="如：粗精车各尺寸达标，已送至下一道装配工位"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          size="large"
          @click="reportDialogVisible = false"
        >
          取消
        </el-button>
        <el-button
          size="large"
          type="primary"
          :loading="reporting"
          @click="submitReport"
        >
          确认过站报工
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 现场安灯呼叫弹窗 ==================== -->
    <el-dialog
      v-model="andonDialogVisible"
      title="现场安灯 (Andon) 异常呼叫"
      width="600px"
      top="10vh"
      destroy-on-close
    >
      <el-form
        label-position="top"
        class="touch-form"
      >
        <el-form-item label="异常类别:">
          <el-radio-group
            v-model="andonForm.event_type"
            size="large"
            class="andon-type-group"
          >
            <el-radio-button label="MATERIAL">
              缺料预警
            </el-radio-button>
            <el-radio-button label="EQUIPMENT">
              设备故障
            </el-radio-button>
            <el-radio-button label="QUALITY">
              质量异常
            </el-radio-button>
            <el-radio-button label="TECHNICAL">
              工艺疑问
            </el-radio-button>
            <el-radio-button label="SAFETY">
              安全风险
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="严重紧急程度:">
          <el-radio-group
            v-model="andonForm.severity"
            size="large"
          >
            <el-radio-button label="NORMAL">
              普通异常 (暂不影响机台)
            </el-radio-button>
            <el-radio-button label="URGENT">
              紧急受阻 (亟待到场)
            </el-radio-button>
            <el-radio-button label="CRITICAL">
              严重停线 (机台全停)
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="异常简要标题:">
          <el-input
            v-model="andonForm.title"
            size="large"
            placeholder="如：主轴变频器报警停机、缺少M12高压双头螺栓"
          />
        </el-form-item>
        <el-form-item label="现场详细情况说明:">
          <el-input
            v-model="andonForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入具体现场状况，以便班组长携带备件或工艺人员携带图纸到场"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          size="large"
          @click="andonDialogVisible = false"
        >
          取消
        </el-button>
        <el-button
          size="large"
          type="danger"
          :loading="triggeringAndon"
          @click="submitAndon"
        >
          立即发出安灯报警
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 安灯排除消警弹窗 ==================== -->
    <el-dialog
      v-model="resolveDialogVisible"
      title="安灯故障排除与消警恢复"
      width="540px"
      top="15vh"
      destroy-on-close
    >
      <el-form label-position="top">
        <el-form-item label="停机影响工时 (分钟):">
          <el-input-number
            v-model="resolveForm.downtime_minutes"
            :min="0"
            :step="5"
            size="large"
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item label="根因分析与排除处置对策:">
          <el-input
            v-model="resolveForm.solution"
            type="textarea"
            :rows="4"
            placeholder="请详细说明故障原因以及具体的修复处置过程 (如：更换密封圈、补调图纸公差)"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          size="large"
          @click="resolveDialogVisible = false"
        >
          取消
        </el-button>
        <el-button
          size="large"
          type="success"
          :loading="resolving"
          @click="submitResolve"
        >
          确认消警并恢复生产
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 现场工位质量门禁签署弹窗 ==================== -->
    <el-dialog
      v-model="gateDialogVisible"
      title="工序质量门禁检验签署与合格放行"
      width="580px"
      top="10vh"
      destroy-on-close
    >
      <el-alert
        v-if="currentOperation?.is_quality_gate && !currentOperation?.quality_inspected"
        type="error"
        :closable="false"
        show-icon
        style="margin-bottom: 12px"
      >
        当前工序包含关键质量门禁 (Quality Gate)，必须检验合格签字后方可放行完工过站！
      </el-alert>
      <el-form
        label-position="top"
        class="touch-form"
      >
        <el-form-item label="检验阶段:">
          <el-radio-group
            v-model="gateForm.inspection_type"
            size="large"
          >
            <el-radio-button label="FIRST_PIECE">
              首件检验
            </el-radio-button>
            <el-radio-button label="IN_PROCESS">
              过程巡检
            </el-radio-button>
            <el-radio-button label="FINAL">
              门禁终检
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="检验判定结论:">
          <el-radio-group
            v-model="gateForm.check_result"
            size="large"
          >
            <el-radio-button label="PASS">
              合格放行
            </el-radio-button>
            <el-radio-button label="FAIL">
              不合格拦截
            </el-radio-button>
            <el-radio-button label="CONCESSION">
              特采让步
            </el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="关键公差实测记录 (如 外径:45.012, 粗糙度:Ra0.4):">
          <el-input
            v-model="gateFormMeasuredRaw"
            type="textarea"
            :rows="3"
            placeholder="请输入实测公差键值对"
          />
        </el-form-item>
        <el-form-item label="质检工程师签署说明:">
          <el-input
            v-model="gateForm.notes"
            type="textarea"
            :rows="2"
            placeholder="如实测尺寸达标，同意放行过站"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          size="large"
          @click="gateDialogVisible = false"
        >
          取消
        </el-button>
        <el-button
          size="large"
          type="primary"
          :loading="submittingGate"
          @click="submitGateInspect"
        >
          确认签署放行
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 现场整机装配扫码上件弹窗 ==================== -->
    <el-dialog
      v-model="stationAssembleDialogVisible"
      title="工位整机装配扫码上件 (关键件谱系绑定)"
      width="560px"
      top="12vh"
      destroy-on-close
    >
      <el-form
        label-position="top"
        class="touch-form"
      >
        <el-form-item label="零部件物料编码:">
          <el-input
            v-model="stationAssembleForm.component_code"
            size="large"
            placeholder="扫码枪扫描零部件物料码 (如 MTR-55KW-01)"
          />
        </el-form-item>
        <el-form-item label="原材料/外购进厂批次号 (Lot No):">
          <el-input
            v-model="stationAssembleForm.lot_no"
            size="large"
            placeholder="扫描或输入生产批号 (选填)"
          />
        </el-form-item>
        <el-form-item label="关键受压件唯一序列号 (SN，必防重装混料):">
          <el-input
            v-model="stationAssembleForm.component_serial_no"
            size="large"
            placeholder="扫描关键件机身唯一出厂条码"
          />
        </el-form-item>
        <el-form-item label="装配说明备忘:">
          <el-input
            v-model="stationAssembleForm.notes"
            type="textarea"
            :rows="2"
            placeholder="如预紧力矩、润滑油脂批号等"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button
          size="large"
          @click="stationAssembleDialogVisible = false"
        >
          取消
        </el-button>
        <el-button
          size="large"
          type="success"
          :loading="submittingStationAssemble"
          @click="submitStationAssemble"
        >
          确认扫码装配
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Monitor, WarningFilled, Aim, Refresh, Document, Check,
  VideoPlay, Reading, CircleCheck, Warning, Box,
  DocumentChecked, Connection
} from '@element-plus/icons-vue'
import api from '@/api/http'
import ThreeDViewerDialog from '@/components/ThreeDViewerDialog.vue'

// ==================== 响应式数据 ====================
const selectedStationId = ref<number | null>(null)
const stationList = ref<any[]>([])
const stationContext = ref<any>(null)
const scanBarcode = ref('')
let timer: any = null

// 在制流转卡与当前工序
const activeTraveler = computed(() => stationContext.value?.active_traveler || null)
const currentOperation = computed(() => stationContext.value?.current_operation || null)
const queuedTravelers = computed(() => stationContext.value?.queued_travelers || [])
const stationActiveAndons = computed(() => stationContext.value?.active_andons || [])
const activeTravelerExecutions = ref<any[]>([])

// 工位状态指示
const stationStatusLabel = computed(() => {
  const st = stationContext.value?.status
  if (st === 'FAULT') return '机台故障停机'
  if (st === 'ALARM') return '安灯异常报警'
  return '工位运行正常'
})

const stationStatusClass = computed(() => {
  const st = stationContext.value?.status
  if (st === 'FAULT') return 'status-fault'
  if (st === 'ALARM') return 'status-alarm'
  return 'status-running'
})

// ==================== EWI 电子作业指导 ====================
const ewiDialogVisible = ref(false)
const ewiData = ref<any>(null)
const embeddedPdfUrl = ref<string | null>(null)

// 3D 样机查看器
const threeDVisible = ref(false)
const current3DModelUrl = ref('')
const current3DExt = ref('')

// ==================== 报工弹窗 ====================
const reportDialogVisible = ref(false)
const reporting = ref(false)
const reportForm = ref({
  good_qty: 1,
  defect_qty: 0,
  actual_hours: 1.0,
  notes: '',
})

// ==================== 安灯呼叫与处置 ====================
const andonDialogVisible = ref(false)
const triggeringAndon = ref(false)
const andonForm = ref({
  event_type: 'EQUIPMENT',
  severity: 'URGENT',
  title: '',
  description: '',
})

const resolveDialogVisible = ref(false)
const resolving = ref(false)
const resolvingEventId = ref<number | null>(null)
const resolveForm = ref({
  downtime_minutes: 0,
  solution: '',
})

// ==================== 质量门禁签署与整机装配 ====================
const gateDialogVisible = ref(false)
const submittingGate = ref(false)
const gateFormMeasuredRaw = ref('bore_diameter: 45.012, roughness: Ra0.4')
const gateForm = ref({
  inspection_type: 'FINAL',
  check_result: 'PASS',
  notes: '尺寸与公差合格，同意过站',
})

const openGateInspectModal = () => {
  if (!currentOperation.value) {
    ElMessage.warning('当前工位暂无在制工步')
    return
  }
  gateDialogVisible.value = true
}

const submitGateInspect = async () => {
  if (!activeTraveler.value || !currentOperation.value) return
  submittingGate.value = true
  try {
    const measuredData: Record<string, any> = {}
    if (gateFormMeasuredRaw.value) {
      gateFormMeasuredRaw.value.split(',').forEach(part => {
        const [k, v] = part.split(':')
        if (k && v) measuredData[k.trim()] = v.trim()
      })
    }
    await api.post('/mes/quality/inspect', {
      traveler_id: activeTraveler.value.id,
      operation_execution_id: currentOperation.value.id,
      inspection_type: gateForm.value.inspection_type,
      check_result: gateForm.value.check_result,
      measured_data: measuredData,
      notes: gateForm.value.notes,
    })
    ElMessage.success('质量门禁签署成功！工序已放行')
    gateDialogVisible.value = false
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '质量门禁签署失败')
  } finally {
    submittingGate.value = false
  }
}

const stationAssembleDialogVisible = ref(false)
const submittingStationAssemble = ref(false)
const stationAssembleForm = ref({
  component_code: '',
  lot_no: '',
  component_serial_no: '',
  assembled_qty: 1.0,
  notes: '',
})

const openStationAssembleModal = () => {
  if (!activeTraveler.value) {
    ElMessage.warning('当前工位暂无在制流转卡，请先扫描进站')
    return
  }
  stationAssembleForm.value.component_code = ''
  stationAssembleForm.value.lot_no = ''
  stationAssembleForm.value.component_serial_no = ''
  stationAssembleForm.value.notes = ''
  stationAssembleDialogVisible.value = true
}

const submitStationAssemble = async () => {
  if (!activeTraveler.value) return
  if (!stationAssembleForm.value.component_code.trim()) {
    ElMessage.warning('请输入或扫描零部件物料编码')
    return
  }
  submittingStationAssemble.value = true
  try {
    await api.post('/mes/genealogy/assemble', {
      traveler_id: activeTraveler.value.id,
      operation_execution_id: currentOperation.value?.id || null,
      component_code: stationAssembleForm.value.component_code.trim(),
      lot_no: stationAssembleForm.value.lot_no.trim() || null,
      component_serial_no: stationAssembleForm.value.component_serial_no.trim() || null,
      assembled_qty: stationAssembleForm.value.assembled_qty,
      notes: stationAssembleForm.value.notes,
    })
    ElMessage.success('零部件装配绑定成功！已加入出厂谱系档案')
    stationAssembleDialogVisible.value = false
  } catch (err: any) {
    ElMessage.error(err.message || '装配绑定失败')
  } finally {
    submittingStationAssemble.value = false
  }
}

// ==================== 业务方法 ====================
const fetchStationList = async () => {
  try {
    const res = await api.get('/mes/work-centers', { params: { size: 100 } })
    stationList.value = res.items || []
    if (stationList.value.length > 0 && !selectedStationId.value) {
      // 优先读取本地缓存工位
      const cached = localStorage.getItem('mes_active_station_id')
      if (cached && stationList.value.some(s => s.id === Number(cached))) {
        selectedStationId.value = Number(cached)
      } else {
        selectedStationId.value = stationList.value[0].id
      }
      fetchStationContext()
    }
  } catch (err: any) {
    ElMessage.error(err.message || '获取工作中心列表失败')
  }
}

const handleStationChange = (val: number) => {
  localStorage.setItem('mes_active_station_id', String(val))
  fetchStationContext()
}

const fetchStationContext = async () => {
  if (!selectedStationId.value) return
  try {
    const res = await api.get(`/mes/stations/${selectedStationId.value}/context`)
    stationContext.value = res
    if (activeTraveler.value) {
      // 抓取该流转卡的全部工步明细
      const d = await api.get(`/mes/travelers/${activeTraveler.value.id}`)
      activeTravelerExecutions.value = d.executions || []
    } else {
      activeTravelerExecutions.value = []
    }
  } catch (err: any) {
    ElMessage.error(err.message || '获取工位台账上下文失败')
  }
}

const handleScanBarcode = async () => {
  if (!scanBarcode.value.trim()) return
  const code = scanBarcode.value.trim()
  try {
    // 若扫描的是流转卡号 TRV-
    const res = await api.get('/mes/travelers', { params: { keyword: code, size: 1 } })
    const list = res.items || []
    if (list.length > 0) {
      ElMessage.success(`扫码识别成功！流转卡 [${list[0].traveler_no}] 已进站`)
      // 刷新当前工位
      fetchStationContext()
    } else {
      ElMessage.warning(`未找到匹配条码 [${code}] 的流转卡单据`)
    }
  } catch (err: any) {
    ElMessage.error(err.message || '扫码检索失败')
  } finally {
    scanBarcode.value = ''
  }
}

const selectQueuedTraveler = (q: any) => {
  ElMessageBox.confirm(`确认将排队卡 [${q.traveler_no}] 切转为当前正在加工作业卡？`, '工位切卡确认', {
    confirmButtonText: '立即切入',
    cancelButtonText: '取消',
    type: 'info'
  }).then(async () => {
    fetchStationContext()
  })
}

// 开工打卡
const handleClockIn = async () => {
  if (!currentOperation.value) {
    ElMessage.warning('当前暂无待打卡工序')
    return
  }
  try {
    await api.post(`/mes/operations/${currentOperation.value.id}/clock-in`, {
      work_center_id: selectedStationId.value
    })
    ElMessage.success('工序开工打卡成功！计时器已启动')
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '开工打卡失败')
  }
}

// 打开 EWI 弹窗
const openEwiModal = async () => {
  if (!currentOperation.value) {
    ElMessage.warning('当前无正在作业的工序')
    return
  }
  try {
    const res = await api.get(`/mes/stations/ewi/${currentOperation.value.id}`)
    ewiData.value = res
    embeddedPdfUrl.value = res.drawing_url || null
    ewiDialogVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '获取 EWI 电子作业指导书失败')
  }
}

const openPdfDrawing = () => {
  if (!ewiData.value?.drawing_url) {
    ElMessage.warning('当前工件未上传 PDF 工程图纸')
    return
  }
  window.open(ewiData.value.drawing_url, '_blank')
}

const open3DViewer = () => {
  if (!ewiData.value?.model_3d_url) {
    ElMessage.warning('当前物料未上传伴生 3D GLB/STL 模型')
    return
  }
  current3DModelUrl.value = ewiData.value.model_3d_url
  current3DExt.value = getExt(ewiData.value.model_3d_url)
  threeDVisible.value = true
}

// 完工报工过站
const openReportDialog = () => {
  if (!currentOperation.value) return
  reportForm.value.good_qty = activeTraveler.value?.planned_qty || 1
  reportForm.value.defect_qty = 0
  reportForm.value.actual_hours = currentOperation.value.standard_labor_hours || 1.0
  reportForm.value.notes = ''
  reportDialogVisible.value = true
}

const submitReport = async () => {
  if (!currentOperation.value) return
  reporting.value = true
  try {
    await api.post(`/mes/operations/${currentOperation.value.id}/report`, {
      good_qty: reportForm.value.good_qty,
      defect_qty: reportForm.value.defect_qty,
      runtime_hours: reportForm.value.actual_hours,
      notes: reportForm.value.notes
    })
    ElMessage.success('工序完工报工成功！已推进至下一道工步')
    reportDialogVisible.value = false
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '报工过站失败')
  } finally {
    reporting.value = false
  }
}

// 发起安灯呼叫
const openAndonDialog = () => {
  if (!selectedStationId.value) {
    ElMessage.warning('请先选定当前工位')
    return
  }
  andonForm.value.title = ''
  andonForm.value.description = ''
  andonDialogVisible.value = true
}

const submitAndon = async () => {
  if (!andonForm.value.title.trim()) {
    ElMessage.warning('请输入异常简要标题')
    return
  }
  triggeringAndon.value = true
  try {
    const res = await api.post('/mes/andon/trigger', {
      work_center_id: selectedStationId.value,
      traveler_id: activeTraveler.value?.id || null,
      operation_execution_id: currentOperation.value?.id || null,
      event_type: andonForm.value.event_type,
      severity: andonForm.value.severity,
      title: andonForm.value.title,
      description: andonForm.value.description,
    })
    ElMessage.success(res.msg || '安灯报警已发出！')
    andonDialogVisible.value = false
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '安灯呼叫失败')
  } finally {
    triggeringAndon.value = false
  }
}

// 接单响应
const handleRespondAndon = async (an: any) => {
  try {
    await api.post(`/mes/andon/${an.id}/respond`, { notes: '工位机责任人到场签到排查' })
    ElMessage.success('接单响应成功，正在排查处置')
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '接单响应失败')
  }
}

// 打开排除消警弹窗
const openResolveDialog = (an: any) => {
  resolvingEventId.value = an.id
  resolveForm.value.downtime_minutes = 15
  resolveForm.value.solution = ''
  resolveDialogVisible.value = true
}

const submitResolve = async () => {
  if (!resolvingEventId.value || !resolveForm.value.solution.trim()) {
    ElMessage.warning('请填写故障原因与纠正处置对策')
    return
  }
  resolving.value = true
  try {
    await api.post(`/mes/andon/${resolvingEventId.value}/resolve`, {
      solution: resolveForm.value.solution,
      downtime_minutes: resolveForm.value.downtime_minutes,
    })
    ElMessage.success('安灯异常已排除恢复，机台声光报警解除')
    resolveDialogVisible.value = false
    fetchStationContext()
  } catch (err: any) {
    ElMessage.error(err.message || '排除消警失败')
  } finally {
    resolving.value = false
  }
}

// 格式化辅助
const getOpStatusLabel = (st: string) => {
  const map: Record<string, string> = {
    PENDING: '待开工',
    IN_PROGRESS: '打卡加工中',
    COMPLETED: '已完工过站',
  }
  return map[st] || st || '待开工'
}

const getAndonTypeLabel = (t: string) => {
  const map: Record<string, string> = {
    MATERIAL: '缺料',
    EQUIPMENT: '设备',
    QUALITY: '质量',
    TECHNICAL: '工艺',
    SAFETY: '安全',
  }
  return map[t] || t
}

const getExt = (url: string) => {
  if (!url) return ''
  const parts = url.split('.')
  return parts.length > 1 ? '.' + parts[parts.length - 1].toLowerCase() : ''
}

const formatDateTime = (val: string) => {
  if (!val) return '-'
  return val.replace('T', ' ').substring(0, 19)
}

onMounted(() => {
  fetchStationList()
  // 5秒自动轮询工位机台账
  timer = setInterval(fetchStationContext, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.touch-station-container {
  padding: 16px;
  background-color: #0d141e;
  min-height: calc(100vh - 84px);
  color: #e2e8f0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "PingFang SC", sans-serif;
}

/* 顶部信息栏 */
.station-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #162234;
  padding: 12px 20px;
  border-radius: 8px;
  border: 1px solid #233653;
  margin-bottom: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 24px;
}

.system-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 20px;
  font-weight: 700;
  color: #38bdf8;
}

.station-select-box {
  display: flex;
  align-items: center;
  gap: 10px;
}

.station-select-box .label {
  font-size: 15px;
  color: #94a3b8;
}

.station-select {
  width: 280px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;
}

.status-indicator {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 14px;
  border-radius: 20px;
  font-weight: 600;
  font-size: 14px;
}

.status-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
}

.status-running {
  background: rgba(34, 197, 94, 0.15);
  color: #4ade80;
  border: 1px solid #22c55e;
}
.status-running .status-dot {
  background: #22c55e;
  box-shadow: 0 0 8px #22c55e;
}

.status-alarm {
  background: rgba(234, 179, 8, 0.15);
  color: #facc15;
  border: 1px solid #eab308;
}
.status-alarm .status-dot {
  background: #eab308;
  box-shadow: 0 0 8px #eab308;
}

.status-fault {
  background: rgba(239, 68, 68, 0.2);
  color: #f87171;
  border: 1px solid #ef4444;
  animation: pulse-border 1.5s infinite;
}
.status-fault .status-dot {
  background: #ef4444;
  box-shadow: 0 0 10px #ef4444;
}

@keyframes pulse-border {
  0%, 100% { border-color: #ef4444; }
  50% { border-color: transparent; }
}

.andon-call-btn {
  font-weight: 700;
  font-size: 16px;
  padding: 12px 24px;
  background: #dc2626 !important;
  border-color: #ef4444 !important;
  box-shadow: 0 0 12px rgba(220, 38, 38, 0.4);
}

/* 扫码条 */
.scan-bar-section {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.scan-input-wrapper {
  flex: 1;
  position: relative;
}

.large-scan-input :deep(.el-input__inner) {
  height: 48px;
  font-size: 16px;
  background: #162234;
  color: #fff;
  border-color: #233653;
}

/* 作业主体 */
.empty-traveler-card {
  background: #162234;
  border: 1px dashed #334e68;
  border-radius: 8px;
  padding: 60px 20px;
  text-align: center;
}

.queued-hint {
  margin-top: 20px;
  text-align: center;
}
.hint-title {
  display: block;
  margin-bottom: 10px;
  color: #94a3b8;
  font-size: 14px;
}
.queued-badges {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
}
.queued-tag {
  cursor: pointer;
}

.active-job-layout {
  display: grid;
  grid-template-columns: 420px 1fr;
  gap: 16px;
}

.job-info-card, .operation-action-card {
  background: #162234;
  border: 1px solid #233653;
  border-radius: 8px;
  padding: 18px;
}

.card-title-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #233653;
  padding-bottom: 12px;
  margin-bottom: 14px;
}

.title-text {
  font-size: 17px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 6px;
  color: #38bdf8;
}

.info-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
}

.info-item {
  display: flex;
  font-size: 14px;
}

.info-item .k {
  width: 110px;
  color: #94a3b8;
}

.info-item .v {
  flex: 1;
  color: #f1f5f9;
}

.info-item .strong {
  font-weight: 600;
}
.text-primary { color: #38bdf8 !important; }
.text-success { color: #4ade80 !important; }

.badge-job {
  background: #0284c7;
  color: #fff;
  padding: 2px 8px;
  border-radius: 4px;
  font-weight: 600;
  display: inline-block;
}

.qty-highlight {
  font-size: 18px;
  font-weight: 700;
  color: #f59e0b;
}

.bop-steps-preview {
  margin-top: 18px;
  border-top: 1px solid #233653;
  padding-top: 12px;
}
.bop-title {
  font-size: 13px;
  color: #94a3b8;
  margin-bottom: 8px;
}
.bop-step-chips {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.bop-step-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #0f172a;
  padding: 6px 12px;
  border-radius: 6px;
  font-size: 13px;
  border: 1px solid #1e293b;
}
.bop-step-chip.active-chip {
  border-color: #38bdf8;
  background: #0c4a6e;
  font-weight: 700;
  color: #fff;
}
.bop-step-chip.done-chip {
  color: #94a3b8;
  text-decoration: line-through;
}

/* 操作动作区 */
.op-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid #233653;
  padding-bottom: 12px;
  margin-bottom: 14px;
}
.op-num {
  font-size: 20px;
  font-weight: 700;
  color: #f1f5f9;
}
.op-title {
  color: #38bdf8;
  margin-left: 8px;
}
.op-time-tag {
  font-size: 14px;
  color: #cbd5e1;
}

.op-status-strip {
  padding: 10px 16px;
  border-radius: 6px;
  margin-bottom: 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 15px;
  font-weight: 600;
}
.op-status-PENDING {
  background: #1e293b;
  color: #94a3b8;
}
.op-status-IN_PROGRESS {
  background: #064e3b;
  color: #34d399;
  border: 1px solid #059669;
}
.clock-in-hint {
  font-size: 13px;
  color: #6ee7b7;
  margin-left: auto;
}

/* 工业大触控动作按钮 */
.action-btn-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 14px;
  margin-bottom: 20px;
}

.touch-action-btn {
  height: 110px;
  border-radius: 10px;
  border: none;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: #fff;
  transition: transform 0.1s, box-shadow 0.1s;
}

.touch-action-btn:hover:not(:disabled) {
  transform: translateY(-2px);
}
.touch-action-btn:active:not(:disabled) {
  transform: translateY(1px);
}
.touch-action-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.touch-icon {
  font-size: 32px;
  margin-bottom: 6px;
}
.btn-main-text {
  font-size: 17px;
  font-weight: 700;
}
.btn-sub-text {
  font-size: 11px;
  opacity: 0.8;
  margin-top: 4px;
  text-align: center;
  padding: 0 4px;
}

.btn-clockin {
  background: linear-gradient(135deg, #0284c7, #0369a1);
  box-shadow: 0 4px 12px rgba(2, 132, 199, 0.3);
}
.btn-ewi {
  background: linear-gradient(135deg, #4f46e5, #4338ca);
  box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
}
.btn-report {
  background: linear-gradient(135deg, #059669, #047857);
  box-shadow: 0 4px 12px rgba(5, 150, 105, 0.3);
}
.btn-gate {
  background: linear-gradient(135deg, #d97706, #b45309);
  box-shadow: 0 4px 12px rgba(217, 119, 6, 0.3);
}
.btn-gate.gate-alert-active {
  background: linear-gradient(135deg, #dc2626, #b91c1c);
  animation: gate-flash 1s infinite alternate;
}
@keyframes gate-flash {
  from { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.5); }
  to { box-shadow: 0 0 0 8px rgba(220, 38, 38, 0); }
}
.btn-assemble {
  background: linear-gradient(135deg, #7c3aed, #6d28d9);
  box-shadow: 0 4px 12px rgba(124, 58, 237, 0.3);
}

.gate-tag {
  font-weight: 700;
  margin-left: 4px;
}

/* 活动安灯列表条 */
.station-andon-alert-card {
  background: rgba(220, 38, 38, 0.1);
  border: 1px solid #ef4444;
  border-radius: 8px;
  padding: 14px;
}
.alert-head {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 700;
  color: #f87171;
  margin-bottom: 10px;
}
.blink {
  animation: blink-anim 1s infinite;
}
@keyframes blink-anim {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.2; }
}

.andon-item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #1e293b;
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 8px;
}
.row-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.an-title {
  font-weight: 600;
  color: #f1f5f9;
}
.an-type {
  color: #94a3b8;
  font-size: 13px;
}
.row-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.an-status {
  font-size: 13px;
  color: #f59e0b;
}

/* EWI 弹窗 */
.ewi-fullscreen-dialog :deep(.el-dialog__body) {
  padding: 16px 24px;
}
.ewi-header-meta {
  display: flex;
  align-items: center;
  gap: 24px;
  background: #f8fafc;
  padding: 12px 18px;
  border-radius: 6px;
  margin-bottom: 16px;
}
.meta-item {
  font-size: 14px;
  color: #475569;
}
.meta-item .strong {
  font-weight: 700;
  color: #0f172a;
  margin-left: 6px;
}
.meta-item.actions {
  margin-left: auto;
  display: flex;
  gap: 12px;
}
.ewi-panels {
  display: grid;
  grid-template-columns: 360px 1fr;
  gap: 16px;
  height: 580px;
}
.ewi-guide-panel, .ewi-embed-preview {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 14px;
  display: flex;
  flex-direction: column;
}
.panel-sec-title {
  font-size: 14px;
  font-weight: 700;
  color: #1e293b;
  margin-bottom: 10px;
}
.guide-text-box {
  background: #f8fafc;
  padding: 12px;
  border-radius: 6px;
  line-height: 1.6;
  font-size: 14px;
  color: #334155;
  flex: 1;
}
.pdf-container {
  flex: 1;
  height: 100%;
}
.pdf-iframe {
  width: 100%;
  height: 100%;
  border: none;
}
.model-hint-container {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: #f8fafc;
  border-radius: 6px;
  gap: 16px;
}
.icon-3d {
  font-size: 64px;
  color: #0284c7;
}

/* 表单样式 */
.touch-form :deep(.el-form-item__label) {
  font-size: 15px;
  font-weight: 600;
}
</style>
