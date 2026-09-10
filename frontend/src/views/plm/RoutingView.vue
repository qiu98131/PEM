<template>
  <div class="routing-container">
    <!-- 1. 顶部控制栏与母件选择器 -->
    <el-card
      shadow="never"
      class="header-card"
    >
      <div class="header-content">
        <div class="left-selector">
          <div class="selector-item">
            <span class="selector-label">选择加工/装配母件：</span>
            <el-select
              v-model="selectedMaterialId"
              placeholder="请选择母件物料"
              filterable
              style="width: 320px;"
              @change="handleMaterialChange"
            >
              <el-option
                v-for="mat in materialList"
                :key="mat.id"
                :label="`${mat.code} - ${mat.name}`"
                :value="mat.id"
              >
                <div style="display: flex; justify-content: space-between; align-items: center;">
                  <span><b>{{ mat.code }}</b> {{ mat.name }}</span>
                  <el-tag
                    size="small"
                    :type="getCategoryTagType(mat.category)"
                  >
                    {{ getCategoryName(mat.category) }}
                  </el-tag>
                </div>
              </el-option>
            </el-select>
          </div>

          <div
            v-if="routingVersions.length > 0"
            class="selector-item"
          >
            <span class="selector-label">工艺版本：</span>
            <el-select
              v-model="currentRoutingId"
              placeholder="选择工艺路线版本"
              style="width: 240px;"
              @change="handleRoutingChange"
            >
              <el-option
                v-for="rt in routingVersions"
                :key="rt.id"
                :label="`${rt.version} - ${rt.routing_code}`"
                :value="rt.id"
              >
                <div style="display: flex; justify-content: space-between; align-items: center; width: 100%;">
                  <span><b>{{ rt.version }}</b> ({{ rt.routing_code }})</span>
                  <div>
                    <el-tag
                      v-if="rt.is_current_effective"
                      type="success"
                      size="small"
                      effect="dark"
                      style="margin-right: 5px;"
                    >
                      当前生效
                    </el-tag>
                    <el-tag
                      size="small"
                      :type="getStatusTagType(rt.status)"
                    >
                      {{ getStatusName(rt.status) }}
                    </el-tag>
                  </div>
                </div>
              </el-option>
            </el-select>
          </div>
        </div>

        <div class="right-actions">
          <el-button
            type="warning"
            plain
            icon="Operation"
            @click="openOpMasterDrawer"
          >
            标准工序库维护
          </el-button>

          <el-button
            v-permission="'plm:routing:edit'"
            type="primary"
            icon="Plus"
            :disabled="!selectedMaterialId"
            @click="openCreateRoutingDialog"
          >
            新建工艺路线
          </el-button>

          <template v-if="currentRouting">
            <el-button
              v-permission="'plm:routing:view'"
              type="success"
              plain
              icon="Finished"
              :disabled="!currentRouting.bom_id"
              @click="openAllocationCheckDrawer"
            >
              MBOM工位分配核算
            </el-button>

            <el-button
              v-if="currentRouting.status === 'DRAFT'"
              v-permission="'plm:routing:approve'"
              type="success"
              icon="Check"
              @click="handleReleaseRouting"
            >
              发布生效
            </el-button>

            <el-button
              v-if="currentRouting.status === 'RELEASED'"
              v-permission="'plm:routing:edit'"
              type="warning"
              plain
              icon="RefreshRight"
              @click="openReviseDialog"
            >
              改版升版 (Revise)
            </el-button>
          </template>
        </div>
      </div>
    </el-card>

    <!-- 2. 工艺概览与工时定额 KPI 统计卡片 -->
    <div
      v-if="currentRouting"
      class="kpi-row"
    >
      <div class="kpi-card info">
        <div class="kpi-num">
          {{ currentRouting.version }}
        </div>
        <div class="kpi-label">
          当前版本与状态
        </div>
        <div class="kpi-sub">
          <el-tag
            v-if="currentRouting.is_current_effective"
            type="success"
            size="small"
            effect="dark"
          >
            ★ 生产基准工艺
          </el-tag>
          <el-tag
            size="small"
            :type="getStatusTagType(currentRouting.status)"
          >
            {{ getStatusName(currentRouting.status) }}
          </el-tag>
        </div>
      </div>

      <div class="kpi-card primary">
        <div class="kpi-num">
          {{ currentRouting.bom_version ? `${currentRouting.bom_type || 'MBOM'} ${currentRouting.bom_version}` : '未绑定' }}
        </div>
        <div class="kpi-label">
          关联制造装配 BOM
        </div>
        <div class="kpi-sub">
          {{ currentRouting.bom_id ? `BOM单据编号 #${currentRouting.bom_id}` : '未关联装配BOM' }}
        </div>
      </div>

      <div class="kpi-card warning">
        <div class="kpi-num">
          {{ currentRouting.total_setup_time }} <small style="font-size: 14px;">h</small>
        </div>
        <div class="kpi-label">
          批次准备工时 (Setup Time)
        </div>
        <div class="kpi-sub">
          折合 {{ Math.round(currentRouting.total_setup_time * 60) }} 分钟 / 生产批
        </div>
      </div>

      <div class="kpi-card success">
        <div class="kpi-num">
          {{ currentRouting.total_run_time }} <small style="font-size: 14px;">h</small>
        </div>
        <div class="kpi-label">
          单件总工时 (Run Time)
        </div>
        <div class="kpi-sub">
          折合 {{ Math.round(currentRouting.total_run_time * 60) }} 分钟 / 件
        </div>
      </div>

      <div class="kpi-card highlight">
        <div class="kpi-num">
          {{ currentRouting.steps.length }}
        </div>
        <div class="kpi-label">
          工序作业工步数
        </div>
        <div class="kpi-sub">
          质检卡控门禁 {{ qualityGateCount }} 道
        </div>
      </div>
    </div>

    <!-- 3. 工艺流水线 Pipeline 步骤视图 -->
    <el-card
      v-if="currentRouting"
      shadow="never"
      class="section-card"
    >
      <template #header>
        <div class="card-header-flex">
          <div class="header-title">
            <el-icon><Operation /></el-icon>
            <span>工序作业流水线 (Process Pipeline)</span>
          </div>
          <div>
            <el-button
              v-permission="'plm:routing:edit'"
              type="primary"
              size="small"
              icon="Plus"
              :disabled="currentRouting.status === 'RELEASED'"
              @click="openAddStepDialog"
            >
              添加工序工步
            </el-button>
          </div>
        </div>
      </template>

      <!-- 步骤流程横向展示 -->
      <div
        v-if="currentRouting.steps.length > 0"
        class="pipeline-scroll"
      >
        <div
          v-for="(step, idx) in currentRouting.steps"
          :key="step.id"
          class="pipeline-node"
          :class="{ 'qc-node': step.is_quality_gate }"
        >
          <div class="node-header">
            <span class="step-badge">OP {{ step.step_no }}</span>
            <el-tag
              v-if="step.is_quality_gate"
              type="danger"
              size="small"
              effect="dark"
            >
              QC门禁
            </el-tag>
            <el-tag
              v-else
              size="small"
              type="info"
            >
              普通工步
            </el-tag>
          </div>
          <div class="node-title">
            {{ step.op_name }}
          </div>
          <div class="node-code">
            {{ step.op_code }}
          </div>
          <div class="node-meta">
            <span>中心: {{ step.work_center || '未指定' }}</span>
            <span>单件: <b>{{ step.run_time }}h</b> ({{ Math.round(step.run_time * 60) }}m)</span>
          </div>
          <div class="node-alloc">
            <el-icon><Box /></el-icon>
            <span>装配零部件: {{ step.materials.length }} 项</span>
          </div>
          <div
            v-if="idx < currentRouting.steps.length - 1"
            class="arrow-right"
          >
            ➔
          </div>
        </div>
      </div>
      <el-empty
        v-else
        description="该工艺路线尚未录入任何工序工步，请点击右上角【添加工序工步】"
        :image-size="70"
      />
    </el-card>

    <!-- 4. 工序明细参数与工位物料分配明细表格 -->
    <el-card
      v-if="currentRouting"
      shadow="never"
      class="section-card"
      style="margin-top: 16px;"
    >
      <template #header>
        <div class="card-header-flex">
          <div class="header-title">
            <el-icon><List /></el-icon>
            <span>工序工时定额明细与工位物料指派 (Component Allocation)</span>
          </div>
          <div class="header-notes">
            <span>工艺总说明：{{ currentRouting.notes || '暂无特别备注' }}</span>
          </div>
        </div>
      </template>

      <el-table
        :data="currentRouting.steps"
        border
        stripe
        style="width: 100%"
        row-key="id"
      >
        <el-table-column
          prop="step_no"
          label="工序号"
          width="90"
          align="center"
          sortable
        >
          <template #default="{ row }">
            <b style="color: #409eff; font-size: 15px;">OP {{ row.step_no }}</b>
          </template>
        </el-table-column>

        <el-table-column
          prop="op_code"
          label="工序编码"
          width="130"
          align="center"
        >
          <template #default="{ row }">
            <code>{{ row.op_code }}</code>
          </template>
        </el-table-column>

        <el-table-column
          prop="op_name"
          label="工步作业名称"
          min-width="160"
        >
          <template #default="{ row }">
            <b>{{ row.op_name }}</b>
          </template>
        </el-table-column>

        <el-table-column
          prop="work_center"
          label="工作中心/设备组"
          width="140"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
            >
              {{ row.work_center || '通用工作台' }}
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="工时定额 (小时)"
          width="180"
          align="center"
        >
          <template #default="{ row }">
            <div style="font-size: 12px; line-height: 1.5;">
              <div>准备: <b>{{ row.setup_time }}h</b> ({{ Math.round(row.setup_time * 60) }}分)</div>
              <div>单件: <b style="color: #67c23a;">{{ row.run_time }}h</b> ({{ Math.round(row.run_time * 60) }}分)</div>
            </div>
          </template>
        </el-table-column>

        <el-table-column
          prop="is_quality_gate"
          label="质检卡控"
          width="100"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.is_quality_gate"
              type="danger"
              effect="dark"
              size="small"
            >
              必检门禁
            </el-tag>
            <span
              v-else
              style="color: #c0c4cc;"
            >-</span>
          </template>
        </el-table-column>

        <el-table-column
          label="工位物料消耗 (已分配零部件)"
          min-width="260"
        >
          <template #default="{ row }">
            <div
              v-if="row.materials && row.materials.length > 0"
              class="allocated-tags"
            >
              <el-tag
                v-for="m in row.materials"
                :key="m.id"
                size="small"
                :type="m.is_wear_part ? 'danger' : 'primary'"
                effect="plain"
                class="mat-tag"
                :title="m.notes || '无特殊安装说明'"
              >
                {{ m.child_material_code }} x {{ m.allocated_qty }}{{ m.unit }}
                <span
                  v-if="m.is_wear_part"
                  style="color: #f56c6c; font-weight: bold;"
                >(易损)</span>
              </el-tag>
            </div>
            <span
              v-else
              style="color: #909399; font-size: 12px; font-style: italic;"
            >
              暂未指派MBOM消耗（如纯机加或试压工序）
            </span>
          </template>
        </el-table-column>

        <el-table-column
          prop="description"
          label="工艺作业技术要求"
          min-width="180"
          show-overflow-tooltip
        />

        <el-table-column
          label="操作"
          width="220"
          fixed="right"
          align="center"
        >
          <template #default="{ row }">
            <el-button
              v-permission="'plm:routing:edit'"
              type="primary"
              link
              size="small"
              icon="Connection"
              :disabled="!currentRouting.bom_id || currentRouting.status === 'RELEASED'"
              @click="openAssignMaterialDialog(row)"
            >
              工位配料
            </el-button>

            <el-button
              v-permission="'plm:routing:edit'"
              type="primary"
              link
              size="small"
              icon="Edit"
              :disabled="currentRouting.status === 'RELEASED'"
              @click="openEditStepDialog(row)"
            >
              编辑
            </el-button>

            <el-popconfirm
              title="确定删除此工序步骤及其物料分配吗？"
              @confirm="handleDeleteStep(row.id)"
            >
              <template #reference>
                <el-button
                  v-permission="'plm:routing:edit'"
                  type="danger"
                  link
                  size="small"
                  icon="Delete"
                  :disabled="currentRouting.status === 'RELEASED'"
                >
                  删除
                </el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 5. 无选中态空状态展示 -->
    <el-card
      v-if="!currentRouting && selectedMaterialId"
      shadow="never"
      class="section-card"
      style="margin-top: 16px;"
    >
      <el-empty description="该母件物料尚未建立任何工艺路线记录">
        <el-button
          v-permission="'plm:routing:edit'"
          type="primary"
          icon="Plus"
          @click="openCreateRoutingDialog"
        >
          立即新建初始工艺路线 (V1.0)
        </el-button>
      </el-empty>
    </el-card>

    <!-- ======================== 对话框区域 ======================== -->

    <!-- A. 新建工艺路线对话框 -->
    <el-dialog
      v-model="createRoutingVisible"
      title="新建 CAPP 工艺路线 (初始草稿)"
      width="560px"
      destroy-on-close
    >
      <el-form
        ref="createFormRef"
        :model="createForm"
        :rules="createRules"
        label-width="120px"
      >
        <el-form-item
          label="工艺路线编码"
          prop="routing_code"
        >
          <el-input
            v-model="createForm.routing_code"
            placeholder="如 RT-CP-JT75-120-35-V1.0"
          />
        </el-form-item>

        <el-form-item
          label="工艺路线名称"
          prop="routing_name"
        >
          <el-input
            v-model="createForm.routing_name"
            placeholder="如 JT75-120/35高压往复泵总装与试压工艺"
          />
        </el-form-item>

        <el-form-item
          label="工艺版本号"
          prop="version"
        >
          <el-input
            v-model="createForm.version"
            placeholder="默认 V1.0"
          />
        </el-form-item>

        <el-form-item
          label="绑定制造MBOM"
          prop="bom_id"
        >
          <el-select
            v-model="createForm.bom_id"
            placeholder="请选择装配制造BOM (可选)"
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="b in candidateBoms"
              :key="b.id"
              :label="`${b.bom_type} ${b.version} (${b.status})`"
              :value="b.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="编制总指导说明"
          prop="notes"
        >
          <el-input
            v-model="createForm.notes"
            type="textarea"
            :rows="3"
            placeholder="填写本工艺编制背景、执行车间与通用技术要求"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="createRoutingVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitLoading"
          @click="submitCreateRouting"
        >
          确定创建
        </el-button>
      </template>
    </el-dialog>

    <!-- B. 添加 / 编辑工步对话框 -->
    <el-dialog
      v-model="stepDialogVisible"
      :title="isEditStep ? '编辑工序步骤与定额工时' : '添加工步至工艺路线'"
      width="600px"
      destroy-on-close
    >
      <el-form
        ref="stepFormRef"
        :model="stepForm"
        :rules="stepRules"
        label-width="130px"
      >
        <el-form-item
          v-if="!isEditStep"
          label="标准工序库选择"
        >
          <div style="display: flex; gap: 8px; width: 100%;">
            <el-select
              v-model="selectedOpId"
              placeholder="选择已有标准工序快速填报"
              clearable
              filterable
              style="flex: 1;"
              @change="handleOpMasterSelect"
            >
              <el-option
                v-for="op in opMasterList"
                :key="op.id"
                :label="`${op.op_code} - ${op.op_name} (${op.work_center || '通用'})`"
                :value="op.id"
              />
            </el-select>
            <el-button
              type="primary"
              plain
              icon="Plus"
              @click="openOpFormDialog(null, true)"
            >
              新增工序
            </el-button>
          </div>
        </el-form-item>

        <el-form-item
          label="工序步骤序号"
          prop="step_no"
        >
          <el-input-number
            v-model="stepForm.step_no"
            :min="1"
            :step="10"
          />
          <span style="margin-left: 10px; color: #909399; font-size: 12px;">建议按 10, 20, 30... 递增留出插入余量</span>
        </el-form-item>

        <el-form-item
          label="工序编码"
          prop="op_code"
        >
          <el-input
            v-model="stepForm.op_code"
            placeholder="如 OP-10-CUT, OP-20-CNC, OP-50-ASSY"
          />
        </el-form-item>

        <el-form-item
          label="工步作业名称"
          prop="op_name"
        >
          <el-input
            v-model="stepForm.op_name"
            placeholder="如 泵体精密机加 / 高压管路总装"
          />
        </el-form-item>

        <el-form-item
          label="工作中心/设备组"
          prop="work_center"
        >
          <el-select
            v-model="stepForm.work_center"
            filterable
            allow-create
            default-first-option
            placeholder="选择或输入工作中心/设备组"
            style="width: 100%;"
          >
            <el-option
              v-for="wc in workCenterDictOptions"
              :key="wc.value"
              :label="wc.label"
              :value="wc.value"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="准备工时 (小时)"
          prop="setup_time"
        >
          <div style="display: flex; align-items: center; gap: 10px;">
            <el-input-number
              v-model="stepForm.setup_time"
              :min="0"
              :precision="2"
              :step="0.5"
            />
            <span style="color: #909399; font-size: 12px;">约 {{ Math.round((stepForm.setup_time || 0) * 60) }} 分钟</span>
          </div>
        </el-form-item>

        <el-form-item
          label="单件加工工时 (h)"
          prop="run_time"
        >
          <div style="display: flex; align-items: center; gap: 10px;">
            <el-input-number
              v-model="stepForm.run_time"
              :min="0"
              :precision="2"
              :step="0.5"
            />
            <span style="color: #909399; font-size: 12px;">约 {{ Math.round((stepForm.run_time || 0) * 60) }} 分钟 / 件</span>
          </div>
        </el-form-item>

        <el-form-item
          label="质量卡控门禁点"
          prop="is_quality_gate"
        >
          <el-switch
            v-model="stepForm.is_quality_gate"
            active-text="必须质检放行"
            inactive-text="常规工步"
          />
        </el-form-item>

        <el-form-item
          label="作业指导说明"
          prop="description"
        >
          <el-input
            v-model="stepForm.description"
            type="textarea"
            :rows="3"
            placeholder="填写本工序的公差要求、作业方法或安全注意事项"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="stepDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitLoading"
          @click="submitStepForm"
        >
          确定保存
        </el-button>
      </template>
    </el-dialog>

    <!-- C. 工位装配物料分配抽屉 (Component Allocation) -->
    <el-dialog
      v-model="assignDialogVisible"
      :title="`OP ${currentAssignStep?.step_no} [${currentAssignStep?.op_name}] - MBOM 装配物料分配`"
      width="800px"
      destroy-on-close
    >
      <div style="margin-bottom: 12px; color: #606266; font-size: 13px;">
        说明：请在下方列表中为当前工序指派装配时消耗的零部件与定额数量，分配数量不可超过 MBOM 总用量。
      </div>

      <el-table
        :data="allocatableBomItems"
        border
        stripe
        style="width: 100%"
        max-height="450"
      >
        <el-table-column
          prop="code"
          label="物料编码"
          width="160"
        >
          <template #default="{ row }">
            <b>{{ row.code }}</b>
          </template>
        </el-table-column>

        <el-table-column
          prop="name"
          label="零部件名称"
          min-width="140"
          show-overflow-tooltip
        />

        <el-table-column
          prop="is_wear_part"
          label="属性"
          width="90"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.is_wear_part"
              type="danger"
              size="small"
            >
              易损件
            </el-tag>
            <el-tag
              v-else
              type="info"
              size="small"
            >
              长效件
            </el-tag>
          </template>
        </el-table-column>

        <el-table-column
          label="MBOM总定额"
          width="110"
          align="center"
        >
          <template #default="{ row }">
            <span>{{ row.max_qty }} {{ row.unit }}</span>
          </template>
        </el-table-column>

        <el-table-column
          label="本工步分配装配数量"
          width="160"
          align="center"
        >
          <template #default="{ row }">
            <el-input-number
              v-model="row.allocated_qty"
              :min="0"
              :max="row.max_qty"
              :precision="1"
              :step="1"
              size="small"
              style="width: 130px;"
            />
          </template>
        </el-table-column>

        <el-table-column
          label="装配注意事项 / 紧固力矩"
          min-width="160"
        >
          <template #default="{ row }">
            <el-input
              v-model="row.notes"
              placeholder="如 120N·m 预紧 / 涂577胶"
              size="small"
            />
          </template>
        </el-table-column>
      </el-table>

      <template #footer>
        <el-button @click="assignDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="submitLoading"
          @click="submitAssignMaterials"
        >
          保存工位配料
        </el-button>
      </template>
    </el-dialog>

    <!-- D. MBOM 工位分配完整度检查抽屉 (Allocation Rate Dashboard) -->
    <el-drawer
      v-model="checkDrawerVisible"
      title="MBOM 工位物料分配完整度分析"
      size="750px"
      destroy-on-close
    >
      <div
        v-if="allocationResult"
        class="check-container"
      >
        <!-- 统计面板 -->
        <div class="check-summary-row">
          <el-progress
            type="circle"
            :percentage="allocationResult.allocation_rate"
            :color="allocationResult.allocation_rate === 100 ? '#67c23a' : '#e6a23c'"
            :width="90"
          />
          <div class="check-kpis">
            <div class="chk-item">
              <span class="chk-num">{{ allocationResult.total_bom_items }}</span>
              <span class="chk-lbl">MBOM 子项总数</span>
            </div>
            <div class="chk-item success">
              <span class="chk-num">{{ allocationResult.fully_allocated_items }}</span>
              <span class="chk-lbl">已 100% 满配</span>
            </div>
            <div class="chk-item warning">
              <span class="chk-num">{{ allocationResult.partially_allocated_items }}</span>
              <span class="chk-lbl">部分分配</span>
            </div>
            <div class="chk-item danger">
              <span class="chk-num">{{ allocationResult.unallocated_items }}</span>
              <span class="chk-lbl">尚未分配工步</span>
            </div>
          </div>
        </div>

        <el-divider>子项工步分布明细</el-divider>

        <el-table
          :data="allocationResult.items"
          border
          stripe
          style="width: 100%"
        >
          <el-table-column
            prop="material_code"
            label="物料编码"
            width="150"
          />
          <el-table-column
            prop="material_name"
            label="物料名称"
            min-width="120"
            show-overflow-tooltip
          />
          <el-table-column
            label="定额/已配/余量"
            width="150"
            align="center"
          >
            <template #default="{ row }">
              <span>{{ row.mbom_qty }} / <b>{{ row.allocated_qty }}</b> / 
                <span :style="{ color: row.remaining_qty > 0 ? '#f56c6c' : '#67c23a' }">
                  {{ row.remaining_qty }}
                </span>
              </span>
            </template>
          </el-table-column>
          <el-table-column
            label="装配工步分布"
            min-width="180"
          >
            <template #default="{ row }">
              <div v-if="row.assigned_steps && row.assigned_steps.length > 0">
                <el-tag
                  v-for="st in row.assigned_steps"
                  :key="st.step_id"
                  size="small"
                  type="success"
                  style="margin-right: 4px; margin-bottom: 4px;"
                >
                  OP{{ st.step_no }}: {{ st.allocated_qty }}件
                </el-tag>
              </div>
              <el-tag
                v-else
                type="danger"
                size="small"
              >
                未分配工位
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>

    <!-- E. 改版升版对话框 (Revise) -->
    <el-dialog
      v-model="reviseDialogVisible"
      title="工艺路线改版升级 (Revise)"
      width="480px"
      destroy-on-close
    >
      <el-form
        ref="reviseFormRef"
        :model="reviseForm"
        :rules="reviseRules"
        label-width="110px"
      >
        <el-form-item label="当前版本">
          <el-tag type="info">
            {{ currentRouting?.version }}
          </el-tag>
        </el-form-item>

        <el-form-item
          label="新工艺版本"
          prop="new_version"
        >
          <el-input
            v-model="reviseForm.new_version"
            placeholder="如 V1.1, V2.0"
          />
        </el-form-item>

        <el-form-item
          label="改版说明"
          prop="notes"
        >
          <el-input
            v-model="reviseForm.notes"
            type="textarea"
            :rows="3"
            placeholder="填写本次工艺改版的原因、修改的工序或工时调整背景"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="reviseDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="warning"
          :loading="submitLoading"
          @click="submitReviseRouting"
        >
          确认改版派生
        </el-button>
      </template>
    </el-dialog>

    <!-- 8. 标准工序库维护抽屉 -->
    <el-drawer
      v-model="opDrawerVisible"
      title="标准工序库主档维护 (Standard Operations)"
      size="840px"
      direction="rtl"
      destroy-on-close
    >
      <div class="op-drawer-container">
        <!-- 抽屉顶部搜索与操作栏 -->
        <div style="display: flex; gap: 10px; margin-bottom: 16px; flex-wrap: wrap; align-items: center;">
          <el-input
            v-model="opQuery.keyword"
            placeholder="工序编码 / 工序名称"
            clearable
            style="width: 220px;"
            @keyup.enter="fetchOpTableData"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-select
            v-model="opQuery.work_center"
            placeholder="所属工作中心"
            clearable
            filterable
            style="width: 170px;"
            @change="fetchOpTableData"
          >
            <el-option
              v-for="wc in workCenterDictOptions"
              :key="wc.value"
              :label="wc.label"
              :value="wc.value"
            />
          </el-select>
          <el-button
            type="primary"
            icon="Search"
            @click="fetchOpTableData"
          >
            查询
          </el-button>
          <el-button
            icon="Refresh"
            @click="resetOpQuery"
          >
            重置
          </el-button>
          <div style="flex: 1;" />
          <el-button
            type="success"
            icon="Plus"
            @click="openOpFormDialog(null, false)"
          >
            新增标准工序
          </el-button>
        </div>

        <!-- 工序表格 -->
        <el-table
          v-loading="opTableLoading"
          :data="opTableData"
          border
          stripe
          style="width: 100%;"
          height="calc(100vh - 220px)"
        >
          <el-table-column
            prop="sort_order"
            label="排序"
            width="65"
            align="center"
          />
          <el-table-column
            prop="op_code"
            label="工序编码"
            width="135"
          >
            <template #default="{ row }">
              <el-tag
                effect="plain"
                type="primary"
                style="font-family: monospace; font-weight: bold;"
              >
                {{ row.op_code }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="op_name"
            label="工序名称"
            min-width="140"
            show-overflow-tooltip
          />
          <el-table-column
            prop="work_center"
            label="工作中心"
            width="130"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                type="info"
              >
                {{ row.work_center || '通用车间' }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="standard_hours"
            label="额定工时"
            width="95"
            align="right"
          >
            <template #default="{ row }">
              <span style="font-weight: 500;">{{ row.standard_hours ?? 1.0 }} h</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="is_quality_check_point"
            label="质检卡口"
            width="95"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                v-if="row.is_quality_check_point"
                size="small"
                type="danger"
                effect="dark"
              >
                质检卡口
              </el-tag>
              <el-tag
                v-else
                size="small"
                type="info"
              >
                常规
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="status"
            label="状态"
            width="80"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                v-if="row.status === 1"
                type="success"
                size="small"
              >
                启用
              </el-tag>
              <el-tag
                v-else
                type="warning"
                size="small"
              >
                停用
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            label="操作"
            width="120"
            fixed="right"
            align="center"
          >
            <template #default="{ row }">
              <el-button
                link
                type="primary"
                size="small"
                @click="openOpFormDialog(row, false)"
              >
                编辑
              </el-button>
              <el-button
                link
                type="danger"
                size="small"
                @click="handleDeleteOp(row)"
              >
                删除
              </el-button>
            </template>
          </el-table-column>
        </el-table>

        <!-- 分页 -->
        <div style="display: flex; justify-content: flex-end; margin-top: 15px;">
          <el-pagination
            v-model:current-page="opQuery.page"
            v-model:page-size="opQuery.size"
            :total="opTableTotal"
            :page-sizes="[10, 20, 50]"
            layout="total, prev, pager, next, sizes"
            @current-change="fetchOpTableData"
            @size-change="fetchOpTableData"
          />
        </div>
      </div>
    </el-drawer>

    <!-- 9. 新建/编辑标准工序对话框 -->
    <el-dialog
      v-model="opFormVisible"
      :title="opFormTitle"
      width="580px"
      append-to-body
      destroy-on-close
    >
      <el-form
        ref="opFormRef"
        :model="opFormData"
        :rules="opFormRules"
        label-width="110px"
      >
        <el-form-item
          label="工序编码"
          prop="op_code"
        >
          <el-input
            v-model="opFormData.op_code"
            :disabled="!!opFormData.id"
            placeholder="如 OP-10-CUT, OP-20-CNC, OP-70-TEST"
          />
        </el-form-item>
        <el-form-item
          label="工序名称"
          prop="op_name"
        >
          <el-input
            v-model="opFormData.op_name"
            placeholder="如 阀体数控车削加工, 密封面超精研磨"
          />
        </el-form-item>
        <el-form-item
          label="工作中心"
          prop="work_center"
        >
          <el-select
            v-model="opFormData.work_center"
            filterable
            allow-create
            default-first-option
            placeholder="选择或输入工作中心"
            style="width: 100%;"
          >
            <el-option
              v-for="wc in workCenterDictOptions"
              :key="wc.value"
              :label="wc.label"
              :value="wc.value"
            >
              <div style="display: flex; justify-content: space-between; align-items: center;">
                <span>{{ wc.label }}</span>
                <el-tag
                  size="small"
                  :type="(wc.css_tag as any) || 'info'"
                >
                  {{ wc.notes || '车间工段' }}
                </el-tag>
              </div>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item
          label="标准工时(h)"
          prop="standard_hours"
        >
          <el-input-number
            v-model="opFormData.standard_hours"
            :min="0.1"
            :max="999"
            :step="0.5"
            :precision="1"
          />
          <span style="margin-left: 10px; color: #909399; font-size: 12px;">单件定额基准工时</span>
        </el-form-item>
        <el-form-item
          label="质检卡口"
          prop="is_quality_check_point"
        >
          <el-switch
            v-model="opFormData.is_quality_check_point"
            active-text="是 (关键质检控制点/须品检签核)"
            inactive-text="否 (常规报工工序)"
          />
        </el-form-item>
        <el-form-item
          label="排序权重"
          prop="sort_order"
        >
          <el-input-number
            v-model="opFormData.sort_order"
            :min="1"
            :step="10"
          />
          <span style="margin-left: 10px; color: #909399; font-size: 12px;">建议以 10, 20, 30... 排序</span>
        </el-form-item>
        <el-form-item
          label="工序状态"
          prop="status"
        >
          <el-radio-group v-model="opFormData.status">
            <el-radio :value="1">
              启用
            </el-radio>
            <el-radio :value="0">
              停用
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          label="作业要领说明"
          prop="notes"
        >
          <el-input
            v-model="opFormData.notes"
            type="textarea"
            :rows="3"
            placeholder="填写本工序的加工标准、工艺要领、夹具刀具或装配注意事项"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="opFormVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="opFormSubmitting"
          @click="submitOpForm"
        >
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import api from '@/api'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useDictionary } from '@/composables/useDictionary'

// 加载工作中心字典选项
const { options: workCenterDictOptions } = useDictionary('mes_work_center')

// 数据状态
const materialList = ref<any[]>([])
const selectedMaterialId = ref<number | null>(null)
const routingVersions = ref<any[]>([])
const currentRoutingId = ref<number | null>(null)
const currentRouting = ref<any | null>(null)
const opMasterList = ref<any[]>([])
const candidateBoms = ref<any[]>([])

const submitLoading = ref(false)

// 对话框显隐
const createRoutingVisible = ref(false)
const stepDialogVisible = ref(false)
const isEditStep = ref(false)
const assignDialogVisible = ref(false)
const checkDrawerVisible = ref(false)
const reviseDialogVisible = ref(false)

// 标准工序库抽屉与管理状态
const opDrawerVisible = ref(false)
const opTableLoading = ref(false)
const opTableData = ref<any[]>([])
const opTableTotal = ref(0)
const opQuery = ref({
  keyword: '',
  work_center: '',
  page: 1,
  size: 20
})

const opFormVisible = ref(false)
const opFormSubmitting = ref(false)
const opFormTitle = ref('新增标准工序')
const isQuickAddFromStep = ref(false)
const opFormRef = ref<any>(null)
const opFormData = ref({
  id: null as number | null,
  op_code: '',
  op_name: '',
  work_center: '总装车间',
  standard_hours: 1.0,
  is_quality_check_point: false,
  sort_order: 10,
  status: 1,
  notes: ''
})

const opFormRules = {
  op_code: [{ required: true, message: '请输入工序编码', trigger: 'blur' }],
  op_name: [{ required: true, message: '请输入工序名称', trigger: 'blur' }],
  work_center: [{ required: true, message: '请选择或输入所属工作中心', trigger: 'change' }]
}

// 当前正在配料的工步
const currentAssignStep = ref<any | null>(null)
const allocatableBomItems = ref<any[]>([])
const allocationResult = ref<any | null>(null)

// 表单对象
const createForm = ref({
  routing_code: '',
  routing_name: '',
  version: 'V1.0',
  bom_id: null as number | null,
  notes: ''
})

const createRules = {
  routing_code: [{ required: true, message: '请输入工艺路线单据编码', trigger: 'blur' }],
  routing_name: [{ required: true, message: '请输入工艺路线名称', trigger: 'blur' }],
  version: [{ required: true, message: '请输入版本号', trigger: 'blur' }]
}

const selectedOpId = ref<number | null>(null)
const stepForm = ref({
  id: 0,
  step_no: 10,
  operation_id: null as number | null,
  op_code: '',
  op_name: '',
  work_center: '',
  setup_time: 0.0,
  run_time: 0.5,
  is_quality_gate: false,
  description: ''
})

const stepRules = {
  step_no: [{ required: true, message: '请输入工序号', trigger: 'blur' }],
  op_code: [{ required: true, message: '请输入工序编码', trigger: 'blur' }],
  op_name: [{ required: true, message: '请输入工序名称', trigger: 'blur' }]
}

const reviseForm = ref({
  new_version: 'V1.1',
  notes: ''
})

const reviseRules = {
  new_version: [{ required: true, message: '请输入新工艺版本号', trigger: 'blur' }]
}

// 统计
const qualityGateCount = computed(() => {
  if (!currentRouting.value?.steps) return 0
  return currentRouting.value.steps.filter((s: any) => s.is_quality_gate).length
})

// 标签样式辅助
const getCategoryName = (c: string) => {
  const map: Record<string, string> = { CP: '成品', BJ: '部件', LJ: '自制件', WG: '外购件', BZ: '标准件' }
  return map[c] || c
}

const getCategoryTagType = (c: string) => {
  const map: Record<string, string> = { CP: 'primary', BJ: 'warning', LJ: 'success', WG: 'info', BZ: 'info' }
  return map[c] || 'info'
}

const getStatusName = (s: string) => {
  const map: Record<string, string> = { DRAFT: '草稿', IN_REVIEW: '审核中', RELEASED: '已发布生效', OBSOLETE: '已作废' }
  return map[s] || s
}

const getStatusTagType = (s: string) => {
  const map: Record<string, string> = { DRAFT: 'info', IN_REVIEW: 'warning', RELEASED: 'success', OBSOLETE: 'danger' }
  return map[s] || 'info'
}

// 加载母件列表
const fetchMaterials = async () => {
  try {
    const res: any = await api.get('/materials', { params: { page: 1, size: 100 } })
    const all = res.items || []
    // 过滤出自制件、部件与成品 (LJ, BJ, CP)
    materialList.value = all.filter((m: any) => ['CP', 'BJ', 'LJ'].includes(m.category))
    if (materialList.value.length > 0 && !selectedMaterialId.value) {
      selectedMaterialId.value = materialList.value[0].id
      await handleMaterialChange(selectedMaterialId.value!)
    }
  } catch (err: any) {
    ElMessage.error(err.message || '加载母件物料列表失败')
  }
}

// 加载标准工序库下拉
const fetchOpMasters = async () => {
  try {
    const res: any = await api.get('/work-orders/operations/options')
    opMasterList.value = Array.isArray(res) ? res : (res?.items || [])
  } catch (err) {
    console.warn('加载工序库选项异常，尝试回退全量接口', err)
    try {
      const fallbackRes: any = await api.get('/work-orders/operations', { params: { size: 100 } })
      opMasterList.value = fallbackRes?.items || []
    } catch {
      opMasterList.value = []
    }
  }
}

// 打开标准工序库维护抽屉
const openOpMasterDrawer = async () => {
  opDrawerVisible.value = true
  await fetchOpTableData()
}

// 查询标准工序表格数据
const fetchOpTableData = async () => {
  opTableLoading.value = true
  try {
    const params: any = {
      page: opQuery.value.page,
      size: opQuery.value.size
    }
    if (opQuery.value.keyword.trim()) params.keyword = opQuery.value.keyword.trim()
    if (opQuery.value.work_center.trim()) params.work_center = opQuery.value.work_center.trim()

    const res: any = await api.get('/work-orders/operations', { params })
    opTableData.value = res?.items || []
    opTableTotal.value = res?.total || 0
  } catch (err: any) {
    ElMessage.error(err.message || '获取标准工序列表失败')
  } finally {
    opTableLoading.value = false
  }
}

// 重置查询
const resetOpQuery = async () => {
  opQuery.value.keyword = ''
  opQuery.value.work_center = ''
  opQuery.value.page = 1
  await fetchOpTableData()
}

// 打开新建/编辑工序表单对话框
const openOpFormDialog = (row: any = null, fromStep = false) => {
  isQuickAddFromStep.value = fromStep
  if (row) {
    opFormTitle.value = `编辑标准工序 - ${row.op_code}`
    opFormData.value = {
      id: row.id,
      op_code: row.op_code,
      op_name: row.op_name,
      work_center: row.work_center || '总装车间',
      standard_hours: row.standard_hours ?? 1.0,
      is_quality_check_point: !!row.is_quality_check_point,
      sort_order: row.sort_order ?? 10,
      status: row.status ?? 1,
      notes: row.notes || ''
    }
  } else {
    opFormTitle.value = '新增标准工序'
    opFormData.value = {
      id: null,
      op_code: '',
      op_name: '',
      work_center: '总装车间',
      standard_hours: 1.0,
      is_quality_check_point: false,
      sort_order: (opTableData.value.length + 1) * 10,
      status: 1,
      notes: ''
    }
  }
  opFormVisible.value = true
}

// 提交工序表单
const submitOpForm = async () => {
  if (!opFormRef.value) return
  await opFormRef.value.validate(async (valid: boolean) => {
    if (!valid) return
    opFormSubmitting.value = true
    try {
      let savedOp: any = null
      if (opFormData.value.id) {
        // 更新
        const res: any = await api.put(`/work-orders/operations/${opFormData.value.id}`, {
          op_name: opFormData.value.op_name,
          work_center: opFormData.value.work_center,
          standard_hours: opFormData.value.standard_hours,
          is_quality_check_point: opFormData.value.is_quality_check_point,
          sort_order: opFormData.value.sort_order,
          status: opFormData.value.status,
          notes: opFormData.value.notes
        })
        savedOp = res
        ElMessage.success('标准工序更新成功')
      } else {
        // 创建
        const res: any = await api.post('/work-orders/operations', {
          op_code: opFormData.value.op_code,
          op_name: opFormData.value.op_name,
          work_center: opFormData.value.work_center,
          standard_hours: opFormData.value.standard_hours,
          is_quality_check_point: opFormData.value.is_quality_check_point,
          sort_order: opFormData.value.sort_order,
          status: opFormData.value.status,
          notes: opFormData.value.notes
        })
        savedOp = res
        ElMessage.success('标准工序新建成功')
      }

      opFormVisible.value = false
      // 刷新工序下拉
      await fetchOpMasters()
      // 如果抽屉开着，刷新表格
      if (opDrawerVisible.value) {
        await fetchOpTableData()
      }
      // 如果是从工步弹窗发起的快速新建，自动选中并回填
      if (isQuickAddFromStep.value && savedOp) {
        selectedOpId.value = savedOp.id
        handleOpMasterSelect(savedOp.id)
      }
    } catch (err: any) {
      ElMessage.error(err.message || '保存工序主档失败')
    } finally {
      opFormSubmitting.value = false
    }
  })
}

// 删除工序
const handleDeleteOp = (row: any) => {
  ElMessageBox.confirm(
    `确定要软删除标准工序【${row.op_code} - ${row.op_name}】吗？删除后新工艺路线将无法直接引用，但不影响已建工单历史。`,
    '删除工序确认',
    {
      confirmButtonText: '确认删除',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.delete(`/work-orders/operations/${row.id}`)
      ElMessage.success('工序已成功删除')
      await fetchOpTableData()
      await fetchOpMasters()
    } catch (err: any) {
      ElMessage.error(err.message || '删除工序失败')
    }
  }).catch(() => {})
}


// 切换母件物料
const handleMaterialChange = async (matId: number) => {
  try {
    const res: any = await api.get('/routings', { params: { material_id: matId, page: 1, size: 50 } })
    routingVersions.value = res.items || []

    // 查当前物料的 BOM 清单
    const bomRes: any = await api.get('/boms', { params: { material_id: matId } })
    candidateBoms.value = (bomRes.items || []).filter((b: any) => b.bom_type === 'MBOM' || b.bom_type === 'EBOM')

    if (routingVersions.value.length > 0) {
      // 优先选中生效版，否则取最新一个
      const active = routingVersions.value.find((r: any) => r.is_current_effective)
      currentRoutingId.value = active ? active.id : routingVersions.value[0].id
      await loadRoutingDetail(currentRoutingId.value!)
    } else {
      currentRoutingId.value = null
      currentRouting.value = null
    }
  } catch (err: any) {
    ElMessage.error(err.message || '获取工艺路线列表失败')
  }
}

// 切换工艺路线版本
const handleRoutingChange = async (rtId: number) => {
  await loadRoutingDetail(rtId)
}

// 加载工艺路线详情
const loadRoutingDetail = async (rtId: number) => {
  try {
    const res: any = await api.get(`/routings/${rtId}`)
    currentRouting.value = res
  } catch (err: any) {
    ElMessage.error(err.message || '加载工艺路线明细失败')
  }
}

// 打开新建对话框
const openCreateRoutingDialog = () => {
  const mat = materialList.value.find((m) => m.id === selectedMaterialId.value)
  const defaultCode = mat ? `RT-${mat.category}-${mat.code}-V1.0` : `RT-V1.0`
  const defaultName = mat ? `${mat.name}装配制造工艺路线` : '新产品工艺路线'
  
  createForm.value = {
    routing_code: defaultCode,
    routing_name: defaultName,
    version: 'V1.0',
    bom_id: candidateBoms.value.length > 0 ? candidateBoms.value[0].id : null,
    notes: ''
  }
  createRoutingVisible.value = true
}

// 提交创建工艺路线
const submitCreateRouting = async () => {
  if (!createForm.value.routing_code || !createForm.value.routing_name) {
    ElMessage.warning('请补全必要字段')
    return
  }
  submitLoading.value = true
  try {
    const payload = {
      material_id: selectedMaterialId.value,
      bom_id: createForm.value.bom_id,
      routing_code: createForm.value.routing_code,
      routing_name: createForm.value.routing_name,
      version: createForm.value.version,
      notes: createForm.value.notes
    }
    const res: any = await api.post('/routings', payload)
    ElMessage.success('工艺路线创建成功')
    createRoutingVisible.value = false
    await handleMaterialChange(selectedMaterialId.value!)
    currentRoutingId.value = res.id
    await loadRoutingDetail(res.id)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '创建失败')
  } finally {
    submitLoading.value = false
  }
}

// 工序库选择时自动回填
const handleOpMasterSelect = (opId: number) => {
  const op = opMasterList.value.find((o) => o.id === opId)
  if (op) {
    stepForm.value.op_code = op.op_code
    stepForm.value.op_name = op.op_name
    stepForm.value.work_center = op.work_center || ''
    stepForm.value.run_time = op.standard_hours || 0.5
    stepForm.value.is_quality_gate = op.is_quality_check_point || false
  }
}

// 打开添加工步对话框
const openAddStepDialog = () => {
  isEditStep.value = false
  selectedOpId.value = null
  const steps = currentRouting.value?.steps || []
  const maxStep = steps.length > 0 ? Math.max(...steps.map((s: any) => s.step_no)) : 0
  stepForm.value = {
    id: 0,
    step_no: maxStep + 10,
    operation_id: null,
    op_code: `OP-${maxStep + 10}`,
    op_name: '',
    work_center: '',
    setup_time: 0.0,
    run_time: 0.5,
    is_quality_gate: false,
    description: ''
  }
  stepDialogVisible.value = true
}

// 打开编辑工步对话框
const openEditStepDialog = (row: any) => {
  isEditStep.value = true
  stepForm.value = {
    id: row.id,
    step_no: row.step_no,
    operation_id: row.operation_id,
    op_code: row.op_code,
    op_name: row.op_name,
    work_center: row.work_center || '',
    setup_time: row.setup_time,
    run_time: row.run_time,
    is_quality_gate: row.is_quality_gate,
    description: row.description || ''
  }
  stepDialogVisible.value = true
}

// 提交工步
const submitStepForm = async () => {
  submitLoading.value = true
  try {
    if (isEditStep.value) {
      await api.put(`/routings/${currentRoutingId.value}/steps/${stepForm.value.id}`, stepForm.value)
      ElMessage.success('工步参数已更新')
    } else {
      await api.post(`/routings/${currentRoutingId.value}/steps`, stepForm.value)
      ElMessage.success('工序步骤已添加')
    }
    stepDialogVisible.value = false
    await loadRoutingDetail(currentRoutingId.value!)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '操作失败')
  } finally {
    submitLoading.value = false
  }
}

// 删除工步
const handleDeleteStep = async (stepId: number) => {
  try {
    await api.delete(`/routings/${currentRoutingId.value}/steps/${stepId}`)
    ElMessage.success('工序步骤已删除')
    await loadRoutingDetail(currentRoutingId.value!)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '删除失败')
  }
}

// 打开工位物料配料抽屉
const openAssignMaterialDialog = async (step: any) => {
  currentAssignStep.value = step
  try {
    // 查绑定的 MBOM 明细
    const bomRes: any = await api.get(`/boms/${currentRouting.value.bom_id}`)
    const bomItems = bomRes.items || []

    // 提取当前工步已经分配好的数量映射
    const existingMap = new Map()
    for (const sm of step.materials || []) {
      existingMap.set(sm.bom_item_id, { qty: sm.allocated_qty, notes: sm.notes })
    }

    allocatableBomItems.value = bomItems.map((bi: any) => {
      const exist = existingMap.get(bi.id)
      return {
        bom_item_id: bi.id,
        code: bi.child_code || bi.child_material?.code,
        name: bi.child_name || bi.child_material?.name,
        is_wear_part: bi.is_wear_part,
        unit: bi.unit || '件',
        max_qty: bi.quantity,
        allocated_qty: exist ? exist.qty : 0,
        notes: exist ? exist.notes : ''
      }
    })

    assignDialogVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '加载MBOM零部件失败')
  }
}

// 提交工位配料
const submitAssignMaterials = async () => {
  submitLoading.value = true
  try {
    const materialsToAssign = allocatableBomItems.value
      .filter((it) => it.allocated_qty > 0)
      .map((it) => ({
        bom_item_id: it.bom_item_id,
        allocated_qty: it.allocated_qty,
        notes: it.notes
      }))

    await api.post(
      `/routings/${currentRoutingId.value}/steps/${currentAssignStep.value.id}/materials`,
      { materials: materialsToAssign }
    )
    ElMessage.success('工位配料指派成功')
    assignDialogVisible.value = false
    await loadRoutingDetail(currentRoutingId.value!)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存配料失败')
  } finally {
    submitLoading.value = false
  }
}

// 打开分配完整度抽屉
const openAllocationCheckDrawer = async () => {
  try {
    const res: any = await api.get(`/routings/${currentRoutingId.value}/allocation-check`)
    allocationResult.value = res
    checkDrawerVisible.value = true
  } catch (err: any) {
    ElMessage.error(err.message || '核算失败')
  }
}

// 发布生效
const handleReleaseRouting = async () => {
  try {
    await ElMessageBox.confirm(
      '发布生效后，该工艺路线将作为当前唯一的生产工艺基准，所有工步参数将被物理锁定禁止修改；是否确认发布？',
      '发布确认',
      { type: 'warning' }
    )
    await api.post(`/routings/${currentRoutingId.value}/release`)
    ElMessage.success('工艺路线已发布生效！')
    await handleMaterialChange(selectedMaterialId.value!)
  } catch (err: any) {
    if (err !== 'cancel') {
      ElMessage.error(err.response?.data?.detail || err.message || '发布失败')
    }
  }
}

// 打开改版对话框
const openReviseDialog = () => {
  const curVer = currentRouting.value?.version || 'V1.0'
  const nextVer = curVer.startsWith('V')
    ? `V${(parseFloat(curVer.slice(1)) + 0.1).toFixed(1)}`
    : 'V1.1'
  reviseForm.value = {
    new_version: nextVer,
    notes: `基于 ${curVer} 改版派生`
  }
  reviseDialogVisible.value = true
}

// 提交改版
const submitReviseRouting = async () => {
  submitLoading.value = true
  try {
    const res: any = await api.post(`/routings/${currentRoutingId.value}/revise`, reviseForm.value)
    ElMessage.success('改版成功！已生成新草稿版本')
    reviseDialogVisible.value = false
    await handleMaterialChange(selectedMaterialId.value!)
    currentRoutingId.value = res.id
    await loadRoutingDetail(res.id)
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '改版失败')
  } finally {
    submitLoading.value = false
  }
}

onMounted(async () => {
  await fetchMaterials()
  await fetchOpMasters()
})
</script>

<style scoped>
.routing-container {
  padding: 16px;
  background-color: #f0f2f5;
  min-height: calc(100vh - 84px);
}

.header-card {
  margin-bottom: 16px;
}

.header-content {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 16px;
}

.left-selector {
  display: flex;
  align-items: center;
  gap: 20px;
  flex-wrap: wrap;
}

.selector-item {
  display: flex;
  align-items: center;
  gap: 8px;
}

.selector-label {
  font-weight: bold;
  color: #303133;
  font-size: 14px;
}

.kpi-row {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.kpi-card {
  background: #fff;
  border-radius: 8px;
  padding: 14px 16px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.05);
  border-left: 4px solid #409eff;
}

.kpi-card.info { border-left-color: #909399; }
.kpi-card.primary { border-left-color: #409eff; }
.kpi-card.warning { border-left-color: #e6a23c; }
.kpi-card.success { border-left-color: #67c23a; }
.kpi-card.highlight { border-left-color: #8e44ad; }

.kpi-num {
  font-size: 22px;
  font-weight: bold;
  color: #303133;
}

.kpi-label {
  font-size: 13px;
  color: #606266;
  margin: 4px 0 6px 0;
}

.kpi-sub {
  font-size: 12px;
  color: #909399;
}

.section-card {
  border-radius: 6px;
}

.card-header-flex {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: bold;
  font-size: 15px;
  color: #303133;
}

.header-notes {
  font-size: 13px;
  color: #909399;
}

/* 步骤横向滚动流 */
.pipeline-scroll {
  display: flex;
  align-items: center;
  gap: 16px;
  overflow-x: auto;
  padding: 8px 4px 12px 4px;
}

.pipeline-node {
  flex: 0 0 220px;
  background: #f8fafc;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  padding: 12px;
  position: relative;
  transition: all 0.2s;
}

.pipeline-node:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64,158,255,0.15);
}

.pipeline-node.qc-node {
  border-top: 3px solid #f56c6c;
}

.node-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.step-badge {
  font-weight: bold;
  color: #409eff;
  font-size: 14px;
}

.node-title {
  font-weight: bold;
  font-size: 14px;
  color: #2c3e50;
  margin-bottom: 2px;
}

.node-code {
  font-size: 12px;
  color: #909399;
  font-family: monospace;
  margin-bottom: 8px;
}

.node-meta {
  font-size: 12px;
  color: #606266;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.node-alloc {
  margin-top: 8px;
  padding-top: 6px;
  border-top: 1px dashed #e4e7ed;
  font-size: 12px;
  color: #67c23a;
  display: flex;
  align-items: center;
  gap: 4px;
}

.arrow-right {
  position: absolute;
  right: -16px;
  top: 50%;
  transform: translateY(-50%);
  color: #c0c4cc;
  font-size: 18px;
}

.allocated-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.mat-tag {
  font-size: 12px;
}

/* 检查面板样式 */
.check-container {
  padding: 8px;
}

.check-summary-row {
  display: flex;
  align-items: center;
  gap: 30px;
  padding: 16px;
  background: #f8fafc;
  border-radius: 6px;
}

.check-kpis {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
  flex: 1;
}

.chk-item {
  display: flex;
  flex-direction: column;
}

.chk-num {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
}

.chk-lbl {
  font-size: 12px;
  color: #909399;
}

.chk-item.success .chk-num { color: #67c23a; }
.chk-item.warning .chk-num { color: #e6a23c; }
.chk-item.danger .chk-num { color: #f56c6c; }
</style>
