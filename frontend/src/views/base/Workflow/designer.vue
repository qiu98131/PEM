<template>
  <div class="jnpf-workflow-designer">
    <!-- 1. 顶部主导航栏 (JNPF 风格) -->
    <div class="jnpf-header">
      <div class="header-left">
        <el-button
          icon="ArrowLeft"
          circle
          title="返回列表"
          @click="handleBack"
        />
        <div class="flow-brand-info">
          <span class="jnpf-logo-badge">JNPF</span>
          <span
            class="flow-name-input"
            :title="currentProcess.process_name"
          >
            {{ currentProcess.process_name || '自定义流程' }}
          </span>
          <el-tag
            size="small"
            type="primary"
            effect="plain"
            class="version-tag"
          >
            ● 流程版本{{ currentProcess.version || 'V2.0' }}
          </el-tag>
          <el-tag
            size="small"
            :type="currentProcess.status === 'PUBLISHED' ? 'success' : 'info'"
            style="margin-left: 6px;"
          >
            {{ currentProcess.status === 'PUBLISHED' ? '已发布' : '草稿' }}
          </el-tag>
        </div>
      </div>

      <!-- 中间主模式切换 Tabs -->
      <div class="header-center-tabs">
        <div
          class="center-tab-btn"
          :class="{ active: currentMode === 'designer' }"
          @click="currentMode = 'designer'"
        >
          流程建模
        </div>
        <div
          class="center-tab-btn"
          :class="{ active: currentMode === 'settings' }"
          @click="currentMode = 'settings'"
        >
          流程设置
        </div>
      </div>

      <!-- 右侧操作按钮组 -->
      <div class="header-right-actions">
        <!-- 载入预置模板下拉 -->
        <el-dropdown
          trigger="click"
          @command="handleLoadPreset"
        >
          <el-button
            size="default"
            icon="FolderOpened"
          >
            载入工业模板 <el-icon class="el-icon--right">
              <ArrowDown />
            </el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                v-for="(tpl, idx) in presetTemplates"
                :key="tpl.process_code"
                :command="tpl"
              >
                <el-icon><Cpu v-if="idx===0" /><Share v-else-if="idx===1" /><WarningFilled v-else /></el-icon>
                {{ tpl.process_name }} ({{ tpl.category }})
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-button
          size="default"
          icon="Delete"
          @click="handleClearCanvas"
        >
          清空画布
        </el-button>
        <el-button
          size="default"
          icon="Document"
          :loading="saving"
          @click="handleSave(false)"
        >
          保存
        </el-button>
        <el-button
          size="default"
          type="primary"
          icon="Promotion"
          :loading="saving"
          @click="handleSave(true)"
        >
          发布
        </el-button>
        <el-button
          size="default"
          @click="handleBack"
        >
          关闭
        </el-button>
      </div>
    </div>

    <!-- 2. 流程建模主视口 (Flow Modeling Canvas) -->
    <div
      v-show="currentMode === 'designer'"
      class="jnpf-body"
    >
      <!-- 左上角浮动节点工具栏 (JNPF Floating Palette) -->
      <div class="floating-palette-bar">
        <div
          class="palette-tool-item"
          :class="{ active: currentTool === 'select' }"
          title="选择模式 (移动与框选)"
          @click="currentTool = 'select'"
        >
          <el-icon><Pointer /></el-icon>
        </div>
        <div
          class="palette-tool-item"
          :class="{ active: currentTool === 'pan' }"
          title="抓手模式 (拖动画布)"
          @click="currentTool = 'pan'"
        >
          <el-icon><Rank /></el-icon>
        </div>
        <div class="palette-divider" />

        <!-- 节点快速创建按钮 -->
        <div
          class="palette-tool-item node-tool start-tool"
          title="添加发起节点"
          @click="createNodeAtCenter('START')"
        >
          <el-icon><VideoPlay /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool approver-tool"
          title="添加审批节点"
          @click="createNodeAtCenter('APPROVER')"
        >
          <el-icon><UserFilled /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool handler-tool"
          title="添加办理节点"
          @click="createNodeAtCenter('HANDLER')"
        >
          <el-icon><Avatar /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool subflow-tool"
          title="添加子流程节点"
          @click="createNodeAtCenter('SUBFLOW')"
        >
          <el-icon><Share /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool decision-tool"
          title="添加决策判定节点"
          @click="createNodeAtCenter('DECISION')"
        >
          <el-icon><Filter /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool notifier-tool"
          title="添加抄送节点"
          @click="createNodeAtCenter('NOTIFIER')"
        >
          <el-icon><Message /></el-icon>
        </div>
        <div
          class="palette-tool-item node-tool end-tool"
          title="添加结束节点"
          @click="createNodeAtCenter('END')"
        >
          <el-icon><CircleCheckFilled /></el-icon>
        </div>
        <div class="palette-divider" />

        <!-- 连线/划线工具 -->
        <div
          class="palette-tool-item line-tool"
          :class="{ active: currentTool === 'link' }"
          title="划线模式 (点击开启后拖拽任意蓝色节点连线)"
          @click="toggleLinkMode"
        >
          <el-icon><Connection /></el-icon>
        </div>
      </div>

      <!-- 顶部居中画布缩放与辅助控制条 (Floating Canvas Controls) -->
      <div class="canvas-top-controls">
        <div
          class="ctrl-btn"
          title="撤销 (Ctrl+Z)"
          @click="handleUndo"
        >
          <el-icon><Back /></el-icon>
        </div>
        <div
          class="ctrl-btn"
          title="重做 (Ctrl+Y)"
          @click="handleRedo"
        >
          <el-icon><Right /></el-icon>
        </div>
        <div class="ctrl-divider" />
        <div
          class="ctrl-btn"
          title="自动横向排版 (自左向右)"
          @click="autoLayoutHoriz"
        >
          <el-icon><Histogram /></el-icon>
        </div>
        <div
          class="ctrl-btn"
          title="自动纵向排版 (自上向下，连线自适应竖直)"
          @click="autoLayoutVert"
        >
          <el-icon><Sort /></el-icon>
        </div>
        <div class="ctrl-divider" />
        <div class="zoom-dropdown">
          <span>{{ Math.round(zoomScale * 100) }}%</span>
        </div>
        <div
          class="ctrl-btn"
          title="缩小"
          @click="zoomScale = Math.max(0.4, zoomScale - 0.1)"
        >
          <el-icon><ZoomOut /></el-icon>
        </div>
        <div
          class="ctrl-btn"
          title="放大"
          @click="zoomScale = Math.min(2.0, zoomScale + 0.1)"
        >
          <el-icon><ZoomIn /></el-icon>
        </div>
        <div
          class="ctrl-btn"
          title="自适应画布居中"
          @click="resetViewport"
        >
          <el-icon><Aim /></el-icon>
        </div>
        <div class="ctrl-divider" />
        <div
          class="ctrl-btn"
          :class="{ active: showGrid }"
          title="切换点阵网格"
          @click="showGrid = !showGrid"
        >
          <el-icon><Grid /></el-icon>
        </div>
      </div>

      <!-- 2D 点阵自由画布 (Interactive 2D Dot Grid Canvas) -->
      <div
        ref="canvasContainerRef"
        class="canvas-container"
        :class="{
          'panning-cursor': isPanning || currentTool === 'pan',
          'linking-cursor': currentTool === 'link',
          'dot-grid': showGrid,
          'is-linking-canvas': linkingState.isLinking || currentTool === 'link'
        }"
        @mousedown="handleCanvasMouseDown"
        @mousemove="handleCanvasMouseMove"
        @mouseup="handleCanvasMouseUp"
        @wheel.prevent="handleCanvasWheel"
        @click="handleCanvasClick"
      >
        <div
          class="canvas-transform-layer"
          :style="{
            transform: `translate(${panOffset.x}px, ${panOffset.y}px) scale(${zoomScale})`,
            transformOrigin: '0 0'
          }"
        >
          <!-- 1. SVG 纯连线图层 (SVG Lines Layer) -->
          <svg class="lines-svg-layer">
            <defs>
              <!-- 普通灰色箭头 -->
              <marker
                id="arrow"
                viewBox="0 0 10 10"
                refX="7"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path
                  d="M 0 1.5 L 8 5 L 0 8.5 z"
                  fill="#8c939d"
                />
              </marker>
              <!-- 激活/悬停高亮蓝色箭头 -->
              <marker
                id="arrow-active"
                viewBox="0 0 10 10"
                refX="7"
                refY="5"
                markerWidth="6"
                markerHeight="6"
                orient="auto-start-reverse"
              >
                <path
                  d="M 0 1.5 L 8 5 L 0 8.5 z"
                  fill="#409eff"
                />
              </marker>
            </defs>

            <!-- 渲染所有已建立的连线 -->
            <g
              v-for="line in graphData.lines"
              :key="line.id"
              class="line-group"
              @mouseenter="hoveredLineId = line.id"
              @mouseleave="hoveredLineId = null"
            >
              <!-- 透明加宽热区 (24px 宽，点击或移至附近立即选中连线) -->
              <path
                fill="none"
                :d="calculateSmartPath(line)"
                class="connection-line-hitarea"
                @click.stop="handleSelectLine(line)"
              />

              <!-- 实际可视连线路径 (fill="none" 绝无黑色背景填充) -->
              <path
                fill="none"
                :d="calculateSmartPath(line)"
                :class="['connection-line', { 'active-line': activeLine?.id === line.id || hoveredLineId === line.id }]"
                :marker-end="(activeLine?.id === line.id || hoveredLineId === line.id) ? 'url(#arrow-active)' : 'url(#arrow)'"
                @click.stop="handleSelectLine(line)"
              />
            </g>

            <!-- 正在拖拽绘制中的动态连线预览 -->
            <path
              v-if="linkingState.isLinking"
              fill="none"
              :d="linkingState.previewPath"
              class="connection-line-preview"
              marker-end="url(#arrow-active)"
            />
          </svg>

          <!-- 2. HTML 连线浮动操作与两端绿色控制点 (选中连线时两端出现绿点，可移动绿点吸附到新节点，按删除键删除) -->
          <div class="lines-html-overlay-layer">
            <!-- 所有连线的标签与悬浮操作条 -->
            <div
              v-for="line in graphData.lines"
              :key="line.id"
              class="line-floating-badge"
              :class="{
                'is-active': activeLine?.id === line.id,
                'is-hovered': hoveredLineId === line.id,
                'has-label': !!line.label
              }"
              :style="{
                left: calculateLineCenter(line).x + 'px',
                top: calculateLineCenter(line).y + 'px'
              }"
              @mouseenter="hoveredLineId = line.id"
              @mouseleave="hoveredLineId = null"
              @click.stop="handleSelectLine(line)"
            >
              <!-- 连线说明标签 -->
              <span
                v-if="line.label"
                class="badge-label"
                :title="line.label"
              >
                {{ line.label }}
              </span>

              <!-- 仅在 Hover 或 选中 时，才展示删除 ✕ 按钮 -->
              <template v-if="activeLine?.id === line.id || hoveredLineId === line.id">
                <span
                  v-if="!line.label"
                  class="badge-label-empty"
                >连线</span>
                <div
                  class="badge-btn delete-btn"
                  title="删除此连线 (或按 Delete 键)"
                  @click.stop="handleDeleteLineDirect(line)"
                >
                  <el-icon><Close /></el-icon>
                </div>
              </template>
            </div>

            <!-- 当连线被选中时：连线两端出现 2 个绿色控制端点（区别于小蓝点），可按住拖动重新吸附 -->
            <template v-if="activeLine">
              <!-- 起点端绿色吸附控制点 -->
              <div
                class="green-handle-dot start-handle"
                :style="{
                  left: getPortCoordinates(activeLine.from, getEffectivePorts(activeLine).fromPort).x + 'px',
                  top: getPortCoordinates(activeLine.from, getEffectivePorts(activeLine).fromPort).y + 'px'
                }"
                title="起点端点 (按住拖拽可吸附至新源节点)"
                @mousedown.stop="handleGreenHandleMouseDown($event, activeLine, 'start')"
              />

              <!-- 终点端绿色吸附控制点 (带箭头端) -->
              <div
                class="green-handle-dot end-handle"
                :style="{
                  left: getPortCoordinates(activeLine.to, getEffectivePorts(activeLine).toPort).x + 'px',
                  top: getPortCoordinates(activeLine.to, getEffectivePorts(activeLine).toPort).y + 'px'
                }"
                title="终点端点 (按住拖拽可吸附至新目标节点)"
                @mousedown.stop="handleGreenHandleMouseDown($event, activeLine, 'end')"
              />
            </template>
          </div>

          <!-- 3. HTML 节点图层 (Nodes Layer) -->
          <div class="nodes-layer">
            <div
              v-for="node in graphData.nodes"
              :key="node.id"
              class="jnpf-node-card"
              :class="[
                `node-${node.type.toLowerCase()}`,
                { 'active-node': activeNode?.id === node.id }
              ]"
              :style="{ left: node.x + 'px', top: node.y + 'px' }"
              @mousedown.stop="handleNodeMouseDown($event, node)"
              @mouseup.stop="handleNodeMouseUp($event, node)"
              @click.stop="handleSelectNode(node)"
            >
              <!-- 节点头部 -->
              <div class="node-header-bar">
                <el-icon class="node-icon">
                  <component :is="getNodeIcon(node.type)" />
                </el-icon>
                <span class="node-title">{{ node.name }}</span>
              </div>

              <!-- 节点内容摘要 -->
              <div class="node-body-content">
                <span class="node-assignee-text">{{ getNodeSubtitle(node) }}</span>
              </div>

              <!-- 4 个智能连接锚点 (小蓝点仅在卡片选中、鼠标悬停、或全局处于划线模式时才出现) -->
              <div
                class="port-dot port-top"
                title="顶部连接点 (点击/按住拖拽连线)"
                @mousedown.stop="handlePortMouseDown($event, node, 'top')"
                @mouseup.stop="handlePortMouseUp($event, node, 'top')"
              />
              <div
                class="port-dot port-right"
                title="右侧连接点 (点击/按住拖拽连线)"
                @mousedown.stop="handlePortMouseDown($event, node, 'right')"
                @mouseup.stop="handlePortMouseUp($event, node, 'right')"
              />
              <div
                class="port-dot port-bottom"
                title="底部连接点 (纵向流转按住拖拽连线)"
                @mousedown.stop="handlePortMouseDown($event, node, 'bottom')"
                @mouseup.stop="handlePortMouseUp($event, node, 'bottom')"
              />
              <div
                class="port-dot port-left"
                title="左侧连接点 (点击/按住拖拽连线)"
                @mousedown.stop="handlePortMouseDown($event, node, 'left')"
                @mouseup.stop="handlePortMouseUp($event, node, 'left')"
              />

              <!-- 选中节点时的 JNPF 经典悬浮快捷操作菜单 -->
              <div
                v-if="activeNode?.id === node.id && showQuickMenu"
                class="node-context-menu"
                @click.stop
              >
                <div
                  class="menu-item"
                  @click="quickAppendNode('APPROVER')"
                >
                  <el-icon class="color-blue">
                    <UserFilled />
                  </el-icon> 审批节点
                </div>
                <div
                  class="menu-item"
                  @click="quickAppendNode('HANDLER')"
                >
                  <el-icon class="color-orange">
                    <Avatar />
                  </el-icon> 办理节点
                </div>
                <div
                  class="menu-item"
                  @click="quickAppendNode('DECISION')"
                >
                  <el-icon class="color-pink">
                    <Filter />
                  </el-icon> 决策判定
                </div>
                <div
                  class="menu-item"
                  @click="quickAppendNode('NOTIFIER')"
                >
                  <el-icon class="color-green">
                    <Message />
                  </el-icon> 抄送节点
                </div>
                <div
                  class="menu-item"
                  @click="quickAppendNode('END')"
                >
                  <el-icon class="color-gray">
                    <CircleCheckFilled />
                  </el-icon> 流程结束
                </div>
                <div class="menu-divider" />
                <div
                  class="menu-item"
                  @click="startLinkingFromNode(node, 'bottom')"
                >
                  <el-icon><Connection /></el-icon> 从此处划线
                </div>
                <div
                  class="menu-item"
                  @click="handleDuplicateNode(node)"
                >
                  <el-icon><CopyDocument /></el-icon> 复制节点
                </div>
                <div
                  class="menu-item text-danger"
                  @click="handleDeleteNode(node)"
                >
                  <el-icon><Delete /></el-icon> 删除节点
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧 JNPF 6 大属性配置面板 (Right Property Drawer) -->
      <div class="jnpf-property-panel">
        <div
          v-if="activeNode"
          class="property-panel-header"
        >
          <div class="panel-node-title">
            <el-input
              v-model="activeNode.name"
              size="small"
              class="node-name-input"
              placeholder="节点名称"
            />
          </div>
          <div class="panel-node-code">
            编码: {{ activeNode.id }}
          </div>
        </div>

        <el-tabs
          v-model="propertyTab"
          class="jnpf-property-tabs"
        >
          <!-- Tab 1: 基础信息 -->
          <el-tab-pane
            label="基础信息"
            name="basic"
          >
            <el-scrollbar>
              <div
                v-if="activeNode"
                class="tab-pane-container"
              >
                <!-- 审批人设置 -->
                <div
                  v-if="activeNode.type === 'APPROVER' || activeNode.type === 'HANDLER'"
                  class="property-section"
                >
                  <div class="section-heading">
                    审批人指派规则
                  </div>
                  <el-form
                    label-position="top"
                    size="small"
                  >
                    <el-form-item>
                      <el-radio-group
                        v-model="activeNode.properties.approverType"
                        class="vertical-radio-group"
                      >
                        <el-radio label="INITIATOR">
                          发起者本人
                        </el-radio>
                        <el-radio label="USER">
                          指定企业在册成员
                        </el-radio>
                        <el-radio label="ROLE">
                          指定系统业务角色
                        </el-radio>
                        <el-radio label="LEADER">
                          上级责任人 (直属部门主管)
                        </el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <!-- 指定成员 -->
                    <el-form-item
                      v-if="activeNode.properties.approverType === 'USER'"
                      label="已选审批员工"
                    >
                      <div class="approver-tags-box">
                        <el-tag
                          v-for="u in activeNode.properties.selectedUsers || []"
                          :key="u.id"
                          closable
                          size="small"
                          @close="removeApproverUser(u.id)"
                        >
                          {{ u.name }}
                        </el-tag>
                        <el-button
                          size="small"
                          type="primary"
                          plain
                          icon="Plus"
                          @click="userSelectVisible = true"
                        >
                          选择员工
                        </el-button>
                      </div>
                    </el-form-item>

                    <!-- 指定业务角色 -->
                    <el-form-item
                      v-if="activeNode.properties.approverType === 'ROLE'"
                      label="选择目标角色"
                    >
                      <el-select
                        v-model="activeNode.properties.roleCode"
                        style="width: 100%;"
                      >
                        <el-option
                          label="超级管理员 (ADMIN)"
                          value="ADMIN"
                        />
                        <el-option
                          label="研发责任工程师 (ENGINEER)"
                          value="ENGINEER"
                        />
                        <el-option
                          label="车间班组长/操作工 (OPERATOR)"
                          value="OPERATOR"
                        />
                        <el-option
                          label="质量检验工程师 (QC)"
                          value="QC"
                        />
                        <el-option
                          label="生产计划与销售主管 (SALES)"
                          value="SALES"
                        />
                      </el-select>
                    </el-form-item>

                    <!-- 审批方式 -->
                    <el-form-item label="审批方式">
                      <el-radio-group
                        v-model="activeNode.properties.approvalMode"
                        class="vertical-radio-group"
                      >
                        <el-radio label="ANY">
                          或签 (一名审批人同意或拒绝即可)
                        </el-radio>
                        <el-radio label="ALL">
                          会签 (所有审批人同意，流程通过)
                        </el-radio>
                        <el-radio label="SEQ">
                          依次审批 (按指定人员顺序依次审批)
                        </el-radio>
                      </el-radio-group>
                    </el-form-item>

                    <!-- 审批意见与签名 -->
                    <el-form-item label="审批意见与签批控制">
                      <div class="checkbox-col">
                        <el-checkbox v-model="activeNode.properties.enableComment">
                          启用审批意见输入
                        </el-checkbox>
                        <el-checkbox v-model="activeNode.properties.commentRequired">
                          审批意见设为必填
                        </el-checkbox>
                        <el-checkbox v-model="activeNode.properties.enableSignature">
                          启用电子手写签名
                        </el-checkbox>
                      </div>
                    </el-form-item>
                  </el-form>
                </div>

                <!-- 决策节点条件设置 -->
                <div
                  v-else-if="activeNode.type === 'DECISION'"
                  class="property-section"
                >
                  <div class="section-heading">
                    决策判定说明
                  </div>
                  <div style="font-size: 12px; color: #606266;">
                    决策节点根据连线上的条件规则进行智能分流。请在画布中点击由该节点引出的连线即可配置具体判定表达式。
                  </div>
                </div>

                <!-- 发起节点设置 -->
                <div
                  v-else-if="activeNode.type === 'START'"
                  class="property-section"
                >
                  <div class="section-heading">
                    发起权限
                  </div>
                  <el-radio-group
                    v-model="activeNode.properties.initiatorType"
                    size="small"
                  >
                    <el-radio label="ALL">
                      全员在册员工
                    </el-radio>
                    <el-radio label="ROLE">
                      指定角色权限
                    </el-radio>
                  </el-radio-group>
                </div>

                <!-- 抄送设置 -->
                <div class="property-section">
                  <div class="section-heading">
                    抄送设置 (通知)
                  </div>
                  <el-button
                    size="small"
                    type="primary"
                    plain
                    icon="Plus"
                    @click="userSelectVisible = true"
                  >
                    + 添加抄送人
                  </el-button>
                </div>
              </div>

              <!-- 连线属性设置 (当选中连线时) -->
              <div
                v-else-if="activeLine"
                class="tab-pane-container"
              >
                <div class="property-section">
                  <div class="section-heading">
                    连线流转与方向配置
                  </div>
                  <el-form
                    label-position="top"
                    size="small"
                  >
                    <el-form-item label="连线说明文本 (如：试验压力≥70MPa)">
                      <el-input
                        v-model="activeLine.label"
                        placeholder="输入连线标签"
                      />
                    </el-form-item>

                    <el-form-item label="连线端口方向 (自动或指定)">
                      <div style="display: flex; gap: 8px;">
                        <el-select
                          v-model="activeLine.fromPort"
                          placeholder="起点端口"
                          style="width: 50%;"
                        >
                          <el-option
                            label="自动最佳"
                            value="auto"
                          />
                          <el-option
                            label="底部 (纵向)"
                            value="bottom"
                          />
                          <el-option
                            label="右侧 (横向)"
                            value="right"
                          />
                          <el-option
                            label="顶部"
                            value="top"
                          />
                          <el-option
                            label="左侧"
                            value="left"
                          />
                        </el-select>
                        <el-select
                          v-model="activeLine.toPort"
                          placeholder="终点端口"
                          style="width: 50%;"
                        >
                          <el-option
                            label="自动最佳"
                            value="auto"
                          />
                          <el-option
                            label="顶部 (纵向)"
                            value="top"
                          />
                          <el-option
                            label="左侧 (横向)"
                            value="left"
                          />
                          <el-option
                            label="底部"
                            value="bottom"
                          />
                          <el-option
                            label="右侧"
                            value="right"
                          />
                        </el-select>
                      </div>
                    </el-form-item>

                    <el-form-item label="是否为默认兜底分支">
                      <el-switch
                        v-model="activeLine.isDefault"
                        active-text="默认分支 (未命中其他规则时走此流向)"
                      />
                    </el-form-item>

                    <template v-if="!activeLine.isDefault">
                      <div class="cond-rules-wrapper">
                        <div class="cond-head">
                          <span>字段逻辑判定规则</span>
                          <el-button
                            type="primary"
                            link
                            size="small"
                            icon="Plus"
                            @click="addLineCondition"
                          >
                            增加条件
                          </el-button>
                        </div>
                        <div
                          v-for="(cond, cIdx) in activeLine.conditions || []"
                          :key="cIdx"
                          class="cond-item-row"
                        >
                          <el-select
                            v-model="cond.field"
                            placeholder="表单字段"
                            style="width: 38%;"
                          >
                            <el-option
                              v-for="f in boundFormFields"
                              :key="f.field"
                              :label="f.label + ' (' + f.field + ')'"
                              :value="f.field"
                            />
                          </el-select>
                          <el-select
                            v-model="cond.operator"
                            placeholder="操作符"
                            style="width: 28%;"
                          >
                            <el-option
                              label="≥"
                              value=">="
                            />
                            <el-option
                              label="≤"
                              value="<="
                            />
                            <el-option
                              label=">"
                              value=">"
                            />
                            <el-option
                              label="<"
                              value="<"
                            />
                            <el-option
                              label="="
                              value="=="
                            />
                            <el-option
                              label="≠"
                              value="!="
                            />
                            <el-option
                              label="包含"
                              value="contains"
                            />
                          </el-select>
                          <el-input
                            v-model="cond.value"
                            placeholder="目标值"
                            style="width: 28%;"
                          />
                          <el-button
                            icon="Close"
                            circle
                            size="small"
                            type="danger"
                            link
                            @click="removeLineCondition(cIdx)"
                          />
                        </div>
                      </div>
                    </template>
                  </el-form>

                  <div style="margin-top: 16px; display: flex; gap: 8px;">
                    <el-button
                      type="danger"
                      plain
                      size="small"
                      icon="Delete"
                      @click="handleDeleteLineDirect(activeLine)"
                    >
                      删除此连线 (按Delete键)
                    </el-button>
                  </div>
                </div>
              </div>

              <div
                v-else
                class="no-selection-tip"
              >
                <el-empty
                  description="点击画布中的节点或连线进行属性配置"
                  :image-size="60"
                />
              </div>
            </el-scrollbar>
          </el-tab-pane>

          <!-- Tab 2: 高级设置 -->
          <el-tab-pane
            label="高级设置"
            name="advanced"
          >
            <el-scrollbar>
              <div
                v-if="activeNode"
                class="tab-pane-container"
              >
                <el-form
                  label-position="top"
                  size="small"
                >
                  <el-form-item label="审批操作权限">
                    <div class="checkbox-col">
                      <el-checkbox v-model="activeNode.properties.allowTransfer">
                        允许转办给他人
                      </el-checkbox>
                      <el-checkbox v-model="activeNode.properties.allowReject">
                        允许驳回流程
                      </el-checkbox>
                      <el-checkbox v-model="activeNode.properties.allowCancel">
                        允许发起人撤销
                      </el-checkbox>
                    </div>
                  </el-form-item>
                </el-form>
              </div>
            </el-scrollbar>
          </el-tab-pane>

          <!-- Tab 3: 表单权限 -->
          <el-tab-pane
            label="表单权限"
            name="formPerm"
          >
            <el-scrollbar>
              <div
                v-if="activeNode"
                class="tab-pane-container"
              >
                <div v-if="boundFormFields.length > 0">
                  <el-table
                    :data="boundFormFields"
                    size="small"
                    border
                  >
                    <el-table-column
                      prop="label"
                      label="字段名称"
                      min-width="100"
                      show-overflow-tooltip
                    />
                    <el-table-column
                      label="权限"
                      width="160"
                      align="center"
                    >
                      <template #default="{ row }">
                        <el-radio-group
                          :model-value="activeNode.properties.fieldPermissions?.[row.field] || 'READONLY'"
                          size="small"
                          @update:model-value="setFieldPerm(row.field, $event)"
                        >
                          <el-radio-button label="READONLY">
                            只读
                          </el-radio-button>
                          <el-radio-button label="EDIT">
                            编辑
                          </el-radio-button>
                          <el-radio-button label="HIDDEN">
                            隐藏
                          </el-radio-button>
                        </el-radio-group>
                      </template>
                    </el-table-column>
                  </el-table>
                </div>
                <el-empty
                  v-else
                  description="未关联动态表单设计"
                  :image-size="50"
                />
              </div>
            </el-scrollbar>
          </el-tab-pane>

          <!-- Tab 4: 流程通知 -->
          <el-tab-pane
            label="流程通知"
            name="notice"
          >
            <el-scrollbar>
              <div
                v-if="activeNode"
                class="tab-pane-container"
              >
                <el-form
                  label-position="top"
                  size="small"
                >
                  <el-form-item label="待办到达通知渠道">
                    <div class="checkbox-col">
                      <el-checkbox
                        v-model="activeNode.properties.noticeStation"
                        :checked="true"
                      >
                        系统站内信提醒
                      </el-checkbox>
                      <el-checkbox
                        v-model="activeNode.properties.noticeDingTalk"
                        :checked="true"
                      >
                        钉钉工作通知 (action_card 卡片双推)
                      </el-checkbox>
                    </div>
                  </el-form-item>
                </el-form>
              </div>
            </el-scrollbar>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- 3. 流程全局设置视口 (Flow Global Settings) -->
    <div
      v-show="currentMode === 'settings'"
      class="jnpf-settings-view"
    >
      <el-card
        shadow="never"
        class="settings-card"
      >
        <template #header>
          <span style="font-weight: 600;">流程基础与全局配置</span>
        </template>
        <el-form
          label-position="top"
          size="default"
          style="max-width: 680px;"
        >
          <el-form-item
            label="流程唯一编码"
            required
          >
            <el-input
              v-model="currentProcess.process_code"
              placeholder="如 FLOW_PLM_RD_APPLY"
            />
          </el-form-item>
          <el-form-item
            label="流程名称"
            required
          >
            <el-input
              v-model="currentProcess.process_name"
              placeholder="请输入流程名称"
            />
          </el-form-item>
          <el-form-item label="所属子系统/业务分类">
            <el-select
              v-model="currentProcess.category"
              style="width: 100%;"
            >
              <el-option
                label="PLM 研发工程"
                value="PLM"
              />
              <el-option
                label="MES 车间制造与质检"
                value="MES"
              />
              <el-option
                label="ERP 计划与项目"
                value="ERP"
              />
              <el-option
                label="基础平台底座 (BASE)"
                value="BASE"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="关联动态业务表单">
            <el-select
              v-model="currentProcess.form_code"
              placeholder="选择关联的动态表单设计"
              style="width: 100%;"
              clearable
              @change="handleFormSelectChange"
            >
              <el-option
                v-for="f in formDesignList"
                :key="f.form_code"
                :label="f.form_name + ' (' + f.form_code + ')'"
                :value="f.form_code"
              />
            </el-select>
          </el-form-item>
          <el-form-item label="流程版本号">
            <el-input
              v-model="currentProcess.version"
              placeholder="V2.0"
            />
          </el-form-item>
          <el-form-item label="流程功能说明">
            <el-input
              v-model="currentProcess.description"
              type="textarea"
              :rows="4"
              placeholder="填写流程审批流转业务说明与指导..."
            />
          </el-form-item>
        </el-form>
      </el-card>
    </div>

    <!-- 企业员工多选/单选弹窗 -->
    <UserSelectDialog
      v-model="userSelectVisible"
      :multiple="true"
      title="选择审批员工"
      @confirm="handleUserSelectConfirm"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import UserSelectDialog from '@/components/UserSelectDialog.vue'
import { PRESET_FLOW_TEMPLATES } from './presetFlows'

const route = useRoute()
const router = useRouter()

const saving = ref(false)
const currentMode = ref<'designer' | 'settings'>('designer')
const currentTool = ref<'select' | 'pan' | 'link'>('select')
const showGrid = ref(true)
const zoomScale = ref(1.0)
const panOffset = reactive({ x: 100, y: 80 })

const propertyTab = ref('basic')
const activeNode = ref<any>(null)
const activeLine = ref<any>(null)
const hoveredLineId = ref<string | null>(null)
const showQuickMenu = ref(false)
const userSelectVisible = ref(false)

const canvasContainerRef = ref<HTMLElement | null>(null)
const presetTemplates = ref(PRESET_FLOW_TEMPLATES)
const formDesignList = ref<any[]>([])

// 拓扑图核心数据结构 (JNPF Graph Data)
const graphData = reactive<any>({
  type: 'GRAPH',
  nodes: [],
  lines: []
})

// 当前流程模型元数据
const currentProcess = reactive<any>({
  id: null,
  process_code: 'FLOW_CUSTOM_' + Date.now().toString().slice(-4),
  process_name: '自定义审批流',
  category: 'PLM',
  form_id: null,
  form_code: null,
  form_name: null,
  description: '',
  version: 'V2.0',
  status: 'DRAFT',
  icon: 'Operation'
})

// 画布交互状态 (平移、拖拽节点、连线)
const isPanning = ref(false)
const panStart = reactive({ x: 0, y: 0 })

const draggingNode = ref<any>(null)
const dragNodeStart = reactive({ x: 0, y: 0, nodeX: 0, nodeY: 0 })

const linkingState = reactive<any>({
  isLinking: false,
  fromNode: null,
  fromPort: 'bottom',
  toNode: null,
  toPort: 'top',
  editingLine: null,
  editingHandle: null, // 'start' | 'end'
  currentMouseX: 0,
  currentMouseY: 0,
  previewPath: ''
})

// 历史操作记录 (Undo / Redo)
const undoStack = ref<string[]>([])
const redoStack = ref<string[]>([])

const recordHistory = () => {
  const state = JSON.stringify(graphData)
  undoStack.value.push(state)
  if (undoStack.value.length > 30) undoStack.value.shift()
  redoStack.value = []
}

const handleUndo = () => {
  if (undoStack.value.length === 0) return
  const current = JSON.stringify(graphData)
  redoStack.value.push(current)
  const prev = JSON.parse(undoStack.value.pop()!)
  graphData.nodes = prev.nodes
  graphData.lines = prev.lines
  activeNode.value = null
  activeLine.value = null
  ElMessage.info('已撤销上一步操作')
}

const handleRedo = () => {
  if (redoStack.value.length === 0) return
  const current = JSON.stringify(graphData)
  undoStack.value.push(current)
  const next = JSON.parse(redoStack.value.pop()!)
  graphData.nodes = next.nodes
  graphData.lines = next.lines
  activeNode.value = null
  activeLine.value = null
  ElMessage.info('已恢复操作')
}

// 快捷键监听 (Delete 键删除选中的连线或节点)
const handleGlobalKeyDown = (e: KeyboardEvent) => {
  const target = e.target as HTMLElement
  if (target && (target.tagName === 'INPUT' || target.tagName === 'TEXTAREA')) {
    return
  }

  if (e.key === 'Delete' || e.key === 'Backspace') {
    if (activeLine.value) {
      e.preventDefault()
      handleDeleteLineDirect(activeLine.value)
    } else if (activeNode.value && activeNode.value.type !== 'START') {
      e.preventDefault()
      handleDeleteNode(activeNode.value)
    }
  }
}

// 关联表单的字段列表
const boundFormFields = computed(() => {
  const form = formDesignList.value.find(f => f.form_code === currentProcess.form_code)
  if (form && form.form_schema && form.form_schema.fields) {
    return form.form_schema.fields.filter((f: any) => f.type !== 'divider')
  }
  return [
    { field: 'projectCode', label: '项目编号' },
    { field: 'projectName', label: '项目名称' },
    { field: 'trialPressure', label: '试验压力(MPa)' },
    { field: 'leadEngineer', label: '责任工程师' },
    { field: 'applyReason', label: '申请说明' }
  ]
})

// 节点图标与类型辅助
const getNodeIcon = (type: string) => {
  const map: Record<string, string> = {
    START: 'VideoPlay',
    APPROVER: 'UserFilled',
    HANDLER: 'Avatar',
    SUBFLOW: 'Share',
    DECISION: 'Filter',
    NOTIFIER: 'Message',
    END: 'CircleCheckFilled'
  }
  return map[type] || 'Operation'
}

const getNodeSubtitle = (node: any) => {
  if (node.type === 'START') return '全体成员可发起'
  if (node.type === 'END') return '流程结束归档'
  if (node.type === 'DECISION') return '条件规则判定分流'
  const p = node.properties || {}
  const mode = p.approvalMode === 'ALL' ? '会签' : '或签'
  if (p.approverType === 'INITIATOR') return `发起者本人 (${mode})`
  if (p.approverType === 'ROLE') return `角色: ${p.roleCode || '未指定'} (${mode})`
  if (p.approverType === 'USER') return `指定 ${p.selectedUsers?.length || 0} 位员工 (${mode})`
  if (p.approverType === 'LEADER') return `直属部门主管 (${mode})`
  return `人工审批 (${mode})`
}

// ==================== 智能端口判定与连线路径计算 ====================
const getEffectivePorts = (line: any) => {
  const fromNode = graphData.nodes.find((n: any) => n.id === line.from)
  const toNode = graphData.nodes.find((n: any) => n.id === line.to)
  if (!fromNode || !toNode) {
    return { fromPort: line.fromPort || 'bottom', toPort: line.toPort || 'top' }
  }

  // 用户手动指定了具体端口
  const manualFrom = line.fromPort && line.fromPort !== 'auto'
  const manualTo = line.toPort && line.toPort !== 'auto'
  if (manualFrom && manualTo) {
    return { fromPort: line.fromPort, toPort: line.toPort }
  }

  const dx = toNode.x - fromNode.x
  const dy = toNode.y - fromNode.y

  let fromPort = line.fromPort || 'bottom'
  let toPort = line.toPort || 'top'

  // 1. 纵向向下排列 (dy > 30 且主要为纵向) -> 竖直连接
  if (dy > 30 && Math.abs(dy) >= Math.abs(dx) * 0.5) {
    fromPort = 'bottom'
    toPort = 'top'
  }
  // 2. 纵向向上排列
  else if (dy < -30 && Math.abs(dy) >= Math.abs(dx) * 0.5) {
    fromPort = 'top'
    toPort = 'bottom'
  }
  // 3. 横向向右排列
  else if (dx > 30) {
    fromPort = 'right'
    toPort = 'left'
  }
  // 4. 横向向左排列
  else {
    fromPort = 'left'
    toPort = 'right'
  }

  return { fromPort, toPort }
}

const getPortCoordinates = (nodeId: string, port: string = 'bottom') => {
  const node = graphData.nodes.find((n: any) => n.id === nodeId)
  if (!node) return { x: 0, y: 0 }
  const width = 180
  const height = 64
  if (port === 'left') return { x: node.x, y: node.y + height / 2 }
  if (port === 'right') return { x: node.x + width, y: node.y + height / 2 }
  if (port === 'top') return { x: node.x + width / 2, y: node.y }
  return { x: node.x + width / 2, y: node.y + height }
}

// 智能自适应贝塞尔/直线路径计算 (支持纵向竖直/横向平滑连线)
const calculateSmartPath = (line: any) => {
  const { fromPort, toPort } = getEffectivePorts(line)
  const start = getPortCoordinates(line.from, fromPort)
  const end = getPortCoordinates(line.to, toPort)

  // 纵向上下连接 (Bottom -> Top)
  if (fromPort === 'bottom' && toPort === 'top') {
    const dy = Math.abs(end.y - start.y) * 0.5
    return `M ${start.x} ${start.y} C ${start.x} ${start.y + dy}, ${end.x} ${end.y - dy}, ${end.x} ${end.y}`
  }
  // 纵向反向连接 (Top -> Bottom)
  if (fromPort === 'top' && toPort === 'bottom') {
    const dy = Math.abs(end.y - start.y) * 0.5
    return `M ${start.x} ${start.y} C ${start.x} ${start.y - dy}, ${end.x} ${end.y + dy}, ${end.x} ${end.y}`
  }
  // 横向连接 (Right -> Left)
  if (fromPort === 'right' && toPort === 'left') {
    const dx = Math.abs(end.x - start.x) * 0.5
    return `M ${start.x} ${start.y} C ${start.x + dx} ${start.y}, ${end.x - dx} ${end.y}, ${end.x} ${end.y}`
  }
  // 横向反向连接 (Left -> Right)
  if (fromPort === 'left' && toPort === 'right') {
    const dx = Math.abs(end.x - start.x) * 0.5
    return `M ${start.x} ${start.y} C ${start.x - dx} ${start.y}, ${end.x + dx} ${end.y}, ${end.x} ${end.y}`
  }

  // 混合弯折端口
  const dx = Math.abs(end.x - start.x) * 0.5
  const dy = Math.abs(end.y - start.y) * 0.5
  return `M ${start.x} ${start.y} C ${start.x + (fromPort === 'right' ? dx : -dx)} ${start.y + (fromPort === 'bottom' ? dy : -dy)}, ${end.x + (toPort === 'left' ? -dx : dx)} ${end.y + (toPort === 'top' ? -dy : dy)}, ${end.x} ${end.y}`
}

const calculateLineCenter = (line: any) => {
  const { fromPort, toPort } = getEffectivePorts(line)
  const start = getPortCoordinates(line.from, fromPort)
  const end = getPortCoordinates(line.to, toPort)
  return { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 }
}

// ==================== 节点与连线操作 ====================
const handleSelectNode = (node: any) => {
  activeLine.value = null
  activeNode.value = node
  showQuickMenu.value = true
  propertyTab.value = 'basic'
}

const handleSelectLine = (line: any) => {
  activeNode.value = null
  showQuickMenu.value = false
  activeLine.value = line
  propertyTab.value = 'basic'
}

const handleCanvasClick = () => {
  activeNode.value = null
  activeLine.value = null
  showQuickMenu.value = false
}

// 在画布中心创建新节点
const createNodeAtCenter = (type: string) => {
  recordHistory()
  const timestamp = Date.now().toString().slice(-4)
  const nodeNames: Record<string, string> = {
    START: '流程发起',
    APPROVER: '审批节点',
    HANDLER: '办理节点',
    SUBFLOW: '子流程',
    DECISION: '决策判定',
    NOTIFIER: '抄送节点',
    END: '流程结束'
  }
  const newNode = {
    id: `Activity_${timestamp}`,
    name: nodeNames[type] || '新建节点',
    type,
    x: Math.round((-panOffset.x + 400) / zoomScale.value),
    y: Math.round((-panOffset.y + 240) / zoomScale.value),
    properties: {
      approverType: 'ROLE',
      roleCode: 'ENGINEER',
      approvalMode: 'ANY',
      enableComment: true,
      commentRequired: false,
      enableSignature: false,
      fieldPermissions: {}
    }
  }
  graphData.nodes.push(newNode)
  handleSelectNode(newNode)
  ElMessage.success(`已添加【${newNode.name}】`)
}

// 快速从当前节点悬浮菜单派生新节点并自动连线 (统一简洁派生)
const quickAppendNode = (type: string) => {
  if (!activeNode.value) return
  recordHistory()
  const timestamp = Date.now().toString().slice(-4)
  const nodeNames: Record<string, string> = {
    APPROVER: '审批节点',
    HANDLER: '办理节点',
    SUBFLOW: '子流程',
    DECISION: '决策判定',
    NOTIFIER: '抄送节点',
    END: '流程结束'
  }

  const newNode = {
    id: `Activity_${timestamp}`,
    name: nodeNames[type] || '新建节点',
    type,
    x: activeNode.value.x,
    y: activeNode.value.y + 130,
    properties: {
      approverType: 'ROLE',
      roleCode: 'ENGINEER',
      approvalMode: 'ANY',
      enableComment: true,
      fieldPermissions: {}
    }
  }
  graphData.nodes.push(newNode)

  // 建立连线 (底部到顶部竖直连线)
  graphData.lines.push({
    id: `line_${timestamp}`,
    from: activeNode.value.id,
    fromPort: 'bottom',
    to: newNode.id,
    toPort: 'top',
    label: ''
  })

  handleSelectNode(newNode)
  ElMessage.success(`已派生并连接【${newNode.name}】`)
}

// 复制节点
const handleDuplicateNode = (node: any) => {
  recordHistory()
  const timestamp = Date.now().toString().slice(-4)
  const cloned = JSON.parse(JSON.stringify(node))
  cloned.id = `Activity_${timestamp}`
  cloned.name = `${cloned.name} (副本)`
  cloned.x += 40
  cloned.y += 40
  graphData.nodes.push(cloned)
  handleSelectNode(cloned)
  ElMessage.success('已复制节点')
}

// 删除节点
const handleDeleteNode = (node: any) => {
  recordHistory()
  graphData.nodes = graphData.nodes.filter((n: any) => n.id !== node.id)
  graphData.lines = graphData.lines.filter((l: any) => l.from !== node.id && l.to !== node.id)
  activeNode.value = null
  showQuickMenu.value = false
  ElMessage.info('节点及关联连线已删除')
}

// 直接删除连线
const handleDeleteLineDirect = (line: any) => {
  recordHistory()
  graphData.lines = graphData.lines.filter((l: any) => l.id !== line.id)
  if (activeLine.value?.id === line.id) {
    activeLine.value = null
  }
  ElMessage.success('连线已成功删除')
}

// 连线条件规则增删
const addLineCondition = () => {
  if (!activeLine.value.conditions) activeLine.value.conditions = []
  activeLine.value.conditions.push({ field: 'trialPressure', operator: '>=', value: '70' })
}

const removeLineCondition = (idx: number) => {
  activeLine.value.conditions.splice(idx, 1)
}

// 切换连线工具
const toggleLinkMode = () => {
  currentTool.value = currentTool.value === 'link' ? 'select' : 'link'
  if (currentTool.value === 'link') {
    ElMessage.info('已开启划线模式：按住节点四周任意蓝色圆点并拖向目标节点')
  }
}

// 从指定节点开启连线
const startLinkingFromNode = (node: any, port: string = 'bottom') => {
  currentTool.value = 'link'
  showQuickMenu.value = false
  const start = getPortCoordinates(node.id, port)
  linkingState.isLinking = true
  linkingState.fromNode = node
  linkingState.fromPort = port
  linkingState.editingLine = null
  linkingState.currentMouseX = start.x
  linkingState.currentMouseY = start.y
  linkingState.previewPath = `M ${start.x} ${start.y} L ${start.x} ${start.y}`

  window.addEventListener('mousemove', handleLinkingMouseMove)
  window.addEventListener('mouseup', handleLinkingMouseUp)
}

// ==================== 选中连线两端绿色控制点拖动吸附交互 ====================
const handleGreenHandleMouseDown = (e: MouseEvent, line: any, handleType: 'start' | 'end') => {
  e.stopPropagation()
  if (e.button !== 0) return

  if (handleType === 'end') {
    // 拖动终点重新吸附
    const fromNode = graphData.nodes.find((n: any) => n.id === line.from)
    if (!fromNode) return
    linkingState.isLinking = true
    linkingState.fromNode = fromNode
    linkingState.fromPort = line.fromPort || 'bottom'
    linkingState.editingLine = line
    linkingState.editingHandle = 'end'

    const start = getPortCoordinates(line.from, linkingState.fromPort)
    linkingState.currentMouseX = start.x
    linkingState.currentMouseY = start.y
    linkingState.previewPath = `M ${start.x} ${start.y} L ${start.x} ${start.y}`

    window.addEventListener('mousemove', handleLinkingMouseMove)
    window.addEventListener('mouseup', handleLinkingMouseUp)
  } else {
    // 拖动起点重新吸附
    const toNode = graphData.nodes.find((n: any) => n.id === line.to)
    if (!toNode) return
    linkingState.isLinking = true
    linkingState.toNode = toNode
    linkingState.toPort = line.toPort || 'top'
    linkingState.editingLine = line
    linkingState.editingHandle = 'start'

    const targetPos = getPortCoordinates(line.to, linkingState.toPort)
    linkingState.currentMouseX = targetPos.x
    linkingState.currentMouseY = targetPos.y
    linkingState.previewPath = `M ${targetPos.x} ${targetPos.y} L ${targetPos.x} ${targetPos.y}`

    window.addEventListener('mousemove', handleLinkingMouseMove)
    window.addEventListener('mouseup', handleLinkingMouseUp)
  }
}

// ==================== 锚点连线交互 (Port Drag & Snap) ====================
const handlePortMouseDown = (e: MouseEvent, node: any, port: string) => {
  e.stopPropagation()
  linkingState.isLinking = true
  linkingState.fromNode = node
  linkingState.fromPort = port
  linkingState.editingLine = null
  const start = getPortCoordinates(node.id, port)
  linkingState.currentMouseX = start.x
  linkingState.currentMouseY = start.y
  linkingState.previewPath = `M ${start.x} ${start.y} L ${start.x} ${start.y}`

  window.addEventListener('mousemove', handleLinkingMouseMove)
  window.addEventListener('mouseup', handleLinkingMouseUp)
}

const handleLinkingMouseMove = (e: MouseEvent) => {
  if (!linkingState.isLinking) return
  const rect = canvasContainerRef.value?.getBoundingClientRect()
  if (!rect) return
  const mouseCanvasX = (e.clientX - rect.left - panOffset.x) / zoomScale.value
  const mouseCanvasY = (e.clientY - rect.top - panOffset.y) / zoomScale.value

  if (linkingState.editingHandle === 'start' && linkingState.toNode) {
    const end = getPortCoordinates(linkingState.toNode.id, linkingState.toPort)
    const dx = Math.abs(end.x - mouseCanvasX) * 0.5
    const dy = Math.abs(end.y - mouseCanvasY) * 0.5
    linkingState.previewPath = `M ${mouseCanvasX} ${mouseCanvasY} C ${mouseCanvasX + dx} ${mouseCanvasY + dy}, ${end.x - dx} ${end.y - dy}, ${end.x} ${end.y}`
  } else if (linkingState.fromNode) {
    const start = getPortCoordinates(linkingState.fromNode.id, linkingState.fromPort)
    const dx = Math.abs(mouseCanvasX - start.x) * 0.5
    const dy = Math.abs(mouseCanvasY - start.y) * 0.5
    if (linkingState.fromPort === 'bottom' || linkingState.fromPort === 'top') {
      linkingState.previewPath = `M ${start.x} ${start.y} C ${start.x} ${start.y + dy}, ${mouseCanvasX} ${mouseCanvasY - dy}, ${mouseCanvasX} ${mouseCanvasY}`
    } else {
      linkingState.previewPath = `M ${start.x} ${start.y} C ${start.x + dx} ${start.y}, ${mouseCanvasX - dx} ${mouseCanvasY}, ${mouseCanvasX} ${mouseCanvasY}`
    }
  }
}

const handleLinkingMouseUp = () => {
  window.removeEventListener('mousemove', handleLinkingMouseMove)
  window.removeEventListener('mouseup', handleLinkingMouseUp)
  setTimeout(() => {
    linkingState.isLinking = false
    linkingState.fromNode = null
    linkingState.toNode = null
    linkingState.editingLine = null
    linkingState.editingHandle = null
  }, 50)
}

const handlePortMouseUp = (e: MouseEvent, targetNode: any, port: string) => {
  e.stopPropagation()
  draggingNode.value = null
  if (!linkingState.isLinking) return

  // 1. 如果正在修改已有连线的终点 (Editing Line End)
  if (linkingState.editingLine && linkingState.editingHandle === 'end') {
    if (linkingState.editingLine.from !== targetNode.id) {
      recordHistory()
      linkingState.editingLine.to = targetNode.id
      linkingState.editingLine.toPort = port || 'top'
      activeLine.value = linkingState.editingLine
      ElMessage.success(`连线终点已吸附至【${targetNode.name}】`)
    }
    linkingState.isLinking = false
    linkingState.editingLine = null
    linkingState.fromNode = null
    return
  }

  // 2. 如果正在修改已有连线的起点 (Editing Line Start)
  if (linkingState.editingLine && linkingState.editingHandle === 'start') {
    if (linkingState.editingLine.to !== targetNode.id) {
      recordHistory()
      linkingState.editingLine.from = targetNode.id
      linkingState.editingLine.fromPort = port || 'bottom'
      activeLine.value = linkingState.editingLine
      ElMessage.success(`连线起点已吸附至【${targetNode.name}】`)
    }
    linkingState.isLinking = false
    linkingState.editingLine = null
    linkingState.toNode = null
    return
  }

  // 3. 正常创建新连线
  if (!linkingState.fromNode) return
  if (linkingState.fromNode.id === targetNode.id) {
    linkingState.isLinking = false
    linkingState.fromNode = null
    return
  }

  recordHistory()
  const timestamp = Date.now().toString().slice(-4)
  const existing = graphData.lines.find(
    (l: any) => l.from === linkingState.fromNode.id && l.to === targetNode.id
  )
  if (existing) {
    existing.fromPort = linkingState.fromPort || 'bottom'
    existing.toPort = port || 'top'
    activeLine.value = existing
    ElMessage.info('已更新连线端口')
  } else {
    const newLine = {
      id: `line_${timestamp}`,
      from: linkingState.fromNode.id,
      fromPort: linkingState.fromPort || 'bottom',
      to: targetNode.id,
      toPort: port || 'top',
      label: ''
    }
    graphData.lines.push(newLine)
    activeLine.value = newLine
    ElMessage.success(`已连接【${targetNode.name}】`)
  }
  linkingState.isLinking = false
  linkingState.fromNode = null
}

const handleNodeMouseUp = (e: MouseEvent, targetNode: any) => {
  draggingNode.value = null
  if (!linkingState.isLinking) return
  const autoPorts = getEffectivePorts({
    from: linkingState.fromNode ? linkingState.fromNode.id : targetNode.id,
    to: targetNode.id,
    fromPort: linkingState.fromPort
  })
  handlePortMouseUp(e, targetNode, autoPorts.toPort)
}

// ==================== 画布与节点拖拽移动 ====================
const handleNodeMouseDown = (e: MouseEvent, node: any) => {
  if (currentTool.value === 'pan' || e.button !== 0) return
  e.stopPropagation()
  draggingNode.value = node
  dragNodeStart.x = e.clientX
  dragNodeStart.y = e.clientY
  dragNodeStart.nodeX = node.x
  dragNodeStart.nodeY = node.y

  window.addEventListener('mousemove', handleGlobalNodeMouseMove)
  window.addEventListener('mouseup', handleGlobalNodeMouseUp)
}

const handleGlobalNodeMouseMove = (e: MouseEvent) => {
  if (!draggingNode.value) return
  const dx = (e.clientX - dragNodeStart.x) / zoomScale.value
  const dy = (e.clientY - dragNodeStart.y) / zoomScale.value
  draggingNode.value.x = Math.round(dragNodeStart.nodeX + dx)
  draggingNode.value.y = Math.round(dragNodeStart.nodeY + dy)
}

const handleGlobalNodeMouseUp = () => {
  if (draggingNode.value) {
    recordHistory()
    draggingNode.value = null
  }
  window.removeEventListener('mousemove', handleGlobalNodeMouseMove)
  window.removeEventListener('mouseup', handleGlobalNodeMouseUp)
}

const handleCanvasMouseDown = (e: MouseEvent) => {
  if (e.target === canvasContainerRef.value || currentTool.value === 'pan' || e.button === 1) {
    isPanning.value = true
    panStart.x = e.clientX - panOffset.x
    panStart.y = e.clientY - panOffset.y

    window.addEventListener('mousemove', handleGlobalCanvasMouseMove)
    window.addEventListener('mouseup', handleGlobalCanvasMouseUp)
  }
}

const handleGlobalCanvasMouseMove = (e: MouseEvent) => {
  if (isPanning.value) {
    panOffset.x = e.clientX - panStart.x
    panOffset.y = e.clientY - panStart.y
  }
}

const handleGlobalCanvasMouseUp = () => {
  isPanning.value = false
  draggingNode.value = null
  window.removeEventListener('mousemove', handleGlobalCanvasMouseMove)
  window.removeEventListener('mouseup', handleGlobalCanvasMouseUp)
}

const handleCanvasMouseMove = (e: MouseEvent) => {
  // 保持事件兼容
}

const handleCanvasMouseUp = () => {
  isPanning.value = false
  draggingNode.value = null
}

const handleCanvasWheel = (e: WheelEvent) => {
  const delta = e.deltaY < 0 ? 0.08 : -0.08
  zoomScale.value = Math.min(2.0, Math.max(0.4, zoomScale.value + delta))
}

const resetViewport = () => {
  zoomScale.value = 1.0
  panOffset.x = 100
  panOffset.y = 80
}

// 自动对齐排版：横向排版 (自左向右)
const autoLayoutHoriz = () => {
  recordHistory()
  let currX = 100
  const baseY = 240
  for (const node of graphData.nodes) {
    node.x = currX
    node.y = baseY
    currX += 260
  }
  ElMessage.success('已完成横向排版 (从左向右)')
}

// 自动对齐排版：纵向排版 (自上向下)
const autoLayoutVert = () => {
  recordHistory()
  const baseX = 340
  let currY = 80
  for (const node of graphData.nodes) {
    node.x = baseX
    node.y = currY
    currY += 130
  }
  ElMessage.success('已完成纵向排版 (自上向下，连线自适应竖直)')
}

// 字段权限设置
const setFieldPerm = (field: string, perm: string) => {
  if (!activeNode.value.properties.fieldPermissions) {
    activeNode.value.properties.fieldPermissions = {}
  }
  activeNode.value.properties.fieldPermissions[field] = perm
}

// 审批人员选定
const handleUserSelectConfirm = (users: any[]) => {
  if (!activeNode.value.properties.selectedUsers) {
    activeNode.value.properties.selectedUsers = []
  }
  activeNode.value.properties.selectedUsers = users
  activeNode.value.properties.userIds = users.map(u => u.id)
  ElMessage.success(`已选定 ${users.length} 位审批员工`)
}

const removeApproverUser = (uid: number) => {
  activeNode.value.properties.selectedUsers = (activeNode.value.properties.selectedUsers || []).filter((u: any) => u.id !== uid)
  activeNode.value.properties.userIds = (activeNode.value.properties.userIds || []).filter((id: number) => id !== uid)
}

// 载入预置模板
const handleLoadPreset = (tpl: any) => {
  ElMessageBox.confirm(`载入《${tpl.process_name}》将覆盖当前拓扑图，是否继续？`, '载入工业模板', {
    confirmButtonText: '确定载入',
    cancelButtonText: '取消',
    type: 'info'
  }).then(() => {
    recordHistory()
    currentProcess.process_code = tpl.process_code + '_' + Date.now().toString().slice(-4)
    currentProcess.process_name = tpl.process_name
    currentProcess.category = tpl.category
    currentProcess.form_code = tpl.form_code
    currentProcess.form_name = tpl.form_name
    currentProcess.description = tpl.description
    currentProcess.version = tpl.version
    currentProcess.status = tpl.status

    const schema = tpl.flow_schema || {}
    graphData.nodes = JSON.parse(JSON.stringify(schema.nodes || []))
    graphData.lines = JSON.parse(JSON.stringify(schema.lines || []))
    activeNode.value = null
    activeLine.value = null
    resetViewport()
    ElMessage.success(`成功载入《${tpl.process_name}》！`)
  })
}

// 清空画布
const handleClearCanvas = () => {
  ElMessageBox.confirm('确定要清空画布中的全部节点与连线吗？', '清空确认', {
    confirmButtonText: '清空',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    recordHistory()
    graphData.nodes = [
      { id: 'node_start', name: '流程发起', type: 'START', x: 340, y: 80, properties: { initiatorType: 'ALL' } }
    ]
    graphData.lines = []
    activeNode.value = null
    activeLine.value = null
    ElMessage.info('画布已重置')
  })
}

// 关联表单切换
const handleFormSelectChange = (val: string) => {
  const form = formDesignList.value.find(f => f.form_code === val)
  if (form) {
    currentProcess.form_id = form.id
    currentProcess.form_name = form.form_name
    ElMessage.info(`已关联动态表单《${form.form_name}》`)
  }
}

// 保存与发布
const handleSave = async (publish: boolean = false) => {
  if (!currentProcess.process_name) {
    ElMessage.warning('请输入流程名称')
    return
  }
  if (graphData.nodes.length === 0) {
    ElMessage.warning('画布中暂无任何节点')
    return
  }

  saving.value = true
  try {
    const payload = {
      process_code: currentProcess.process_code,
      process_name: currentProcess.process_name,
      category: currentProcess.category || 'PLM',
      form_id: currentProcess.form_id ? String(currentProcess.form_id) : null,
      form_code: currentProcess.form_code,
      form_name: currentProcess.form_name,
      description: currentProcess.description,
      flow_schema: {
        type: 'GRAPH',
        nodes: graphData.nodes,
        lines: graphData.lines
      },
      version: currentProcess.version || 'V2.0',
      status: publish ? 'PUBLISHED' : (currentProcess.status || 'DRAFT'),
      icon: currentProcess.icon || 'Operation'
    }

    if (currentProcess.id) {
      await api.put(`/workflow/process/${currentProcess.id}`, payload)
      if (publish) await api.post(`/workflow/process/${currentProcess.id}/publish?publish=true`)
      ElMessage.success(publish ? '流程已成功保存并发布上线！' : '流程配置保存成功！')
    } else {
      const res: any = await api.post('/workflow/process', payload)
      currentProcess.id = res.id
      if (publish) await api.post(`/workflow/process/${res.id}/publish?publish=true`)
      ElMessage.success(publish ? '流程已成功创建并发布上线！' : '流程已成功创建！')
    }
    if (publish) currentProcess.status = 'PUBLISHED'
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存失败')
  } finally {
    saving.value = false
  }
}

// 加载表单库
const loadFormDesigns = async () => {
  try {
    const res: any = await api.get('/forms?size=100')
    if (res && res.items) formDesignList.value = res.items
  } catch (err) {
    console.error('加载表单异常:', err)
  }
}

// 加载流程详情
const loadProcessDetail = async (id: number | string) => {
  try {
    const res: any = await api.get(`/workflow/process/${id}`)
    if (res) {
      currentProcess.id = res.id
      currentProcess.process_code = res.process_code
      currentProcess.process_name = res.process_name
      currentProcess.category = res.category
      currentProcess.form_id = res.form_id
      currentProcess.form_code = res.form_code
      currentProcess.form_name = res.form_name
      currentProcess.description = res.description
      currentProcess.version = res.version
      currentProcess.status = res.status

      const schema = res.flow_schema || {}
      if (schema.nodes) {
        graphData.nodes = schema.nodes
        graphData.lines = schema.lines || []
      }
    }
  } catch (err) {
    console.error('加载流程详情失败:', err)
  }
}

const handleBack = () => {
  router.push('/workflow')
}

onMounted(() => {
  loadFormDesigns()
  window.addEventListener('keydown', handleGlobalKeyDown)
  const flowId = route.params.id || route.query.id
  if (flowId) {
    loadProcessDetail(flowId as string)
  } else {
    handleLoadPreset(presetTemplates.value[0])
  }
})

onUnmounted(() => {
  window.removeEventListener('keydown', handleGlobalKeyDown)
  window.removeEventListener('mousemove', handleGlobalNodeMouseMove)
  window.removeEventListener('mouseup', handleGlobalNodeMouseUp)
  window.removeEventListener('mousemove', handleGlobalCanvasMouseMove)
  window.removeEventListener('mouseup', handleGlobalCanvasMouseUp)
  window.removeEventListener('mousemove', handleLinkingMouseMove)
  window.removeEventListener('mouseup', handleLinkingMouseUp)
})
</script>

<style scoped>
.jnpf-workflow-designer {
  height: calc(100vh - 52px);
  display: flex;
  flex-direction: column;
  background: #f4f6f9;
  overflow: hidden;
  user-select: none;
  outline: none;
}

/* 顶部导航栏 */
.jnpf-header {
  height: 52px;
  background: #ffffff;
  border-bottom: 1px solid #dcdfe6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 16px;
  z-index: 50;
  flex-shrink: 0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.flow-brand-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.jnpf-logo-badge {
  background: linear-gradient(135deg, #1890ff, #36cfc9);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.flow-name-input {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  max-width: 280px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.header-center-tabs {
  display: flex;
  background: #f0f2f5;
  padding: 3px;
  border-radius: 6px;
  gap: 4px;
}

.center-tab-btn {
  padding: 4px 16px;
  font-size: 13px;
  font-weight: 500;
  color: #606266;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.center-tab-btn.active {
  background: #ffffff;
  color: #409eff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
}

.header-right-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 主体工作区 */
.jnpf-body {
  flex: 1;
  display: flex;
  position: relative;
  overflow: hidden;
}

/* 左上角浮动工具栏 */
.floating-palette-bar {
  position: absolute;
  left: 20px;
  top: 20px;
  z-index: 40;
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  padding: 4px;
  gap: 4px;
}

.palette-tool-item {
  width: 32px;
  height: 32px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #606266;
  font-size: 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.palette-tool-item:hover {
  background: #ecf5ff;
  color: #409eff;
  transform: scale(1.1);
}

.palette-tool-item.active {
  background: #409eff;
  color: #ffffff;
}

.palette-divider {
  width: 1px;
  height: 20px;
  background: #e4e7ed;
  margin: 0 4px;
}

.start-tool { color: #67c23a; }
.approver-tool { color: #409eff; }
.handler-tool { color: #e6a23c; }
.subflow-tool { color: #909399; }
.decision-tool { color: #f56c6c; }
.notifier-tool { color: #67c23a; }
.end-tool { color: #909399; }
.line-tool { color: #409eff; }

/* 顶部居中画布控制器 */
.canvas-top-controls {
  position: absolute;
  left: 50%;
  transform: translateX(-50%);
  top: 20px;
  z-index: 40;
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.1);
  display: flex;
  align-items: center;
  padding: 4px 8px;
  gap: 6px;
}

.ctrl-btn {
  width: 28px;
  height: 28px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #606266;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.ctrl-btn:hover {
  background: #ecf5ff;
  color: #409eff;
}

.ctrl-btn.active {
  background: #409eff;
  color: #fff;
}

.ctrl-divider {
  width: 1px;
  height: 18px;
  background: #e4e7ed;
}

.zoom-dropdown {
  font-size: 12px;
  font-weight: 600;
  color: #303133;
  padding: 0 6px;
}

/* 2D 画布容器与点阵背景 */
.canvas-container {
  flex: 1;
  position: relative;
  overflow: hidden;
  background-color: #f7f8fa;
  cursor: default;
}

.canvas-container.dot-grid {
  background-image: radial-gradient(#dcdfe6 1.5px, transparent 1.5px);
  background-size: 20px 20px;
}

.canvas-container.panning-cursor { cursor: grab; }
.canvas-container.panning-cursor:active { cursor: grabbing; }
.canvas-container.linking-cursor { cursor: crosshair; }

.canvas-transform-layer {
  position: absolute;
  left: 0;
  top: 0;
  width: 4000px;
  height: 4000px;
}

/* SVG 连线图层 */
.lines-svg-layer {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 10;
}

.connection-line-hitarea {
  fill: none !important;
  stroke: transparent;
  stroke-width: 24px;
  pointer-events: stroke;
  cursor: pointer;
}

.connection-line {
  fill: none !important;
  stroke: #8c939d;
  stroke-width: 2.5px;
  pointer-events: stroke;
  cursor: pointer;
  transition: stroke 0.2s, stroke-width 0.2s;
}

.connection-line:hover {
  stroke: #409eff;
  stroke-width: 3.5px;
}

.connection-line.active-line {
  stroke: #409eff !important;
  stroke-width: 3.5px !important;
  filter: drop-shadow(0 0 6px rgba(64, 158, 255, 0.7));
}

.connection-line-preview {
  fill: none !important;
  stroke: #409eff;
  stroke-width: 2.5px;
  stroke-dasharray: 5, 5;
  pointer-events: none;
}

/* HTML 连线浮动操作条图层 */
.lines-html-overlay-layer {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
  z-index: 25;
}

.line-floating-badge {
  position: absolute;
  transform: translate(-50%, -50%);
  display: inline-flex;
  align-items: center;
  gap: 4px;
  background: #ffffff;
  border: 1px solid #dcdfe6;
  border-radius: 14px;
  padding: 2px 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  pointer-events: none;
  cursor: pointer;
  opacity: 0;
  transition: opacity 0.2s, transform 0.2s, border-color 0.2s, box-shadow 0.2s;
}

/* 有文本标签时优雅显示标签 */
.line-floating-badge.has-label {
  opacity: 0.95;
  pointer-events: auto;
}

/* 鼠标移至连线或选中连线时才完整浮现出操作按钮 */
.line-floating-badge.is-hovered,
.line-floating-badge.is-active {
  opacity: 1;
  pointer-events: auto;
  border-color: #409eff;
  box-shadow: 0 0 10px rgba(64, 158, 255, 0.4);
  transform: translate(-50%, -50%) scale(1.06);
}

.badge-label {
  font-size: 11px;
  color: #303133;
  font-weight: 600;
  max-width: 90px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  padding: 0 2px;
}

.badge-label-empty {
  font-size: 11px;
  color: #909399;
  padding: 0 2px;
}

.badge-btn {
  width: 18px;
  height: 18px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  cursor: pointer;
  transition: all 0.2s;
}

.delete-btn {
  color: #f56c6c;
  background: #fef0f0;
}

.delete-btn:hover {
  background: #f56c6c;
  color: #ffffff;
}

/* 连线两端出现的绿色吸附控制端点 (区别于小蓝点) */
.green-handle-dot {
  position: absolute;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: #67c23a;
  border: 3px solid #ffffff;
  box-shadow: 0 0 8px rgba(103, 194, 58, 0.8), 0 2px 6px rgba(0, 0, 0, 0.25);
  transform: translate(-50%, -50%);
  cursor: grab;
  z-index: 40;
  pointer-events: auto;
  transition: transform 0.15s, background 0.15s;
  animation: pulse-green 1.5s infinite;
}

.green-handle-dot:hover {
  transform: translate(-50%, -50%) scale(1.35);
  background: #85ce61;
  cursor: grabbing;
}

@keyframes pulse-green {
  0% { box-shadow: 0 0 0 0 rgba(103, 194, 58, 0.7); }
  70% { box-shadow: 0 0 0 8px rgba(103, 194, 58, 0); }
  100% { box-shadow: 0 0 0 0 rgba(103, 194, 58, 0); }
}

/* 节点图层 */
.nodes-layer {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
  z-index: 20;
  pointer-events: none; /* 容器穿透，防止遮挡连线！ */
}

.jnpf-node-card {
  position: absolute;
  width: 180px;
  height: 64px;
  background: #ffffff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.06);
  cursor: move;
  display: flex;
  flex-direction: column;
  transition: box-shadow 0.2s, border-color 0.2s;
  pointer-events: auto; /* 仅卡片本身接收事件 */
}

.jnpf-node-card:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.12);
  border-color: #409eff;
}

.jnpf-node-card.active-node {
  border: 2px solid #409eff;
  box-shadow: 0 0 10px rgba(64, 158, 255, 0.35);
}

.node-header-bar {
  height: 28px;
  padding: 0 10px;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #ffffff;
  border-top-left-radius: 4px;
  border-top-right-radius: 4px;
}

.node-start .node-header-bar { background: #67c23a; }
.node-approver .node-header-bar { background: #409eff; }
.node-handler .node-header-bar { background: #e6a23c; }
.node-subflow .node-header-bar { background: #909399; }
.node-decision .node-header-bar { background: #f56c6c; }
.node-notifier .node-header-bar { background: #67c23a; }
.node-end .node-header-bar { background: #909399; }

.node-title {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.node-body-content {
  flex: 1;
  padding: 6px 10px;
  font-size: 11px;
  color: #606266;
  display: flex;
  align-items: center;
}

.node-assignee-text {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 4 方向智能连接锚点 (小蓝点仅在卡片选中、鼠标悬停、或全局处于划线模式时才出现) */
.port-dot {
  position: absolute;
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: #409eff;
  border: 2px solid #ffffff;
  box-shadow: 0 0 4px rgba(0, 0, 0, 0.25);
  cursor: crosshair;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.2s, transform 0.15s, background 0.15s;
  z-index: 30;
}

/* 仅在卡片被悬停、卡片被选中、或全局处于划线模式时显示小蓝点 */
.jnpf-node-card:hover .port-dot,
.jnpf-node-card.active-node .port-dot,
.is-linking-canvas .port-dot {
  opacity: 1;
  pointer-events: auto;
}

.port-dot:hover {
  background: #67c23a; /* 悬停时变为绿色提示吸附 */
  transform: scale(1.4);
  box-shadow: 0 0 8px rgba(103, 194, 58, 0.9);
}

.port-top { top: -6px; left: calc(50% - 6px); }
.port-right { right: -6px; top: calc(50% - 6px); }
.port-bottom { bottom: -6px; left: calc(50% - 6px); }
.port-left { left: -6px; top: calc(50% - 6px); }

/* JNPF 经典节点悬浮快捷操作菜单 */
.node-context-menu {
  position: absolute;
  left: 190px;
  top: -10px;
  width: 140px;
  background: #ffffff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
  padding: 6px 0;
  z-index: 50;
}

.menu-item {
  padding: 6px 12px;
  font-size: 12px;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.menu-item:hover {
  background: #ecf5ff;
  color: #409eff;
}

.menu-item.text-danger:hover {
  background: #fef0f0;
  color: #f56c6c;
}

.menu-divider {
  height: 1px;
  background: #e4e7ed;
  margin: 4px 0;
}

.color-blue { color: #409eff; }
.color-orange { color: #e6a23c; }
.color-purple { color: #909399; }
.color-green { color: #67c23a; }
.color-pink { color: #f56c6c; }
.color-gray { color: #909399; }

/* 右侧 JNPF 6 大属性配置面板 */
.jnpf-property-panel {
  width: 380px;
  background: #ffffff;
  border-left: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
  z-index: 40;
}

.property-panel-header {
  padding: 12px 16px 8px 16px;
  border-bottom: 1px solid #ebeef5;
}

.panel-node-title {
  margin-bottom: 4px;
}

.panel-node-code {
  font-size: 11px;
  color: #909399;
  font-family: monospace;
}

.jnpf-property-tabs {
  flex: 1;
  display: flex;
  flex-direction: column;
}

:deep(.el-tabs__content) {
  flex: 1;
  overflow: hidden;
}

.tab-pane-container {
  padding: 16px;
}

.property-section {
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px dashed #e4e7ed;
}

.section-heading {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
}

.vertical-radio-group {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 8px;
}

.checkbox-col {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.approver-tags-box {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}

.cond-rules-wrapper {
  background: #f8fafc;
  border: 1px solid #e4e7ed;
  border-radius: 4px;
  padding: 10px;
}

.cond-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 8px;
}

.cond-item-row {
  display: flex;
  align-items: center;
  gap: 4px;
  margin-bottom: 6px;
}

.no-selection-tip {
  padding: 60px 0;
}

/* 流程设置视口 */
.jnpf-settings-view {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
}

.settings-card {
  border-radius: 8px;
}
</style>
