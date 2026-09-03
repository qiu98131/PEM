<template>
  <div class="form-designer-page">
    <!-- 顶部主操作栏 -->
    <div class="designer-header">
      <div class="header-left">
        <el-button
          link
          icon="Back"
          @click="handleBack"
        >
          返回
        </el-button>
        <el-divider direction="vertical" />
        <div
          class="title-container"
          :title="currentForm.form_name || '未命名表单'"
        >
          <el-icon class="title-icon">
            <EditPen />
          </el-icon>
          <span class="form-title-text">{{ currentForm.form_name || '新建表单设计' }}</span>
          <el-tag
            size="small"
            :type="currentForm.status === 'PUBLISHED' ? 'success' : 'warning'"
            effect="plain"
            style="margin-left: 8px; flex-shrink: 0;"
          >
            {{ currentForm.status === 'PUBLISHED' ? '已发布' : '草稿' }}
          </el-tag>
        </div>
      </div>

      <div class="header-actions">
        <!-- 载入预置制造模板下拉 -->
        <el-dropdown @command="handleLoadPreset">
          <el-button
            type="info"
            plain
            icon="FolderOpened"
          >
            载入模板 <el-icon class="el-icon--right">
              <ArrowDown />
            </el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item
                v-for="tpl in presetTemplates"
                :key="tpl.key"
                :command="tpl"
              >
                <el-icon><Document /></el-icon>
                <span>{{ tpl.form_name }}</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-button
          icon="Delete"
          @click="handleClearCanvas"
        >
          清空
        </el-button>
        <el-button
          icon="View"
          type="primary"
          plain
          @click="openPreview"
        >
          实时预览
        </el-button>

        <!-- 工具与代码导出下拉 -->
        <el-dropdown @command="handleToolCommand">
          <el-button icon="Tools">
            代码与Schema <el-icon class="el-icon--right">
              <ArrowDown />
            </el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="json">
                <el-icon><DocumentCopy /></el-icon>
                <span>导入 / 导出 JSON Schema</span>
              </el-dropdown-item>
              <el-dropdown-item command="vue">
                <el-icon><Cpu /></el-icon>
                <span>导出标准 Vue 3 SFC 源码</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>

        <el-divider direction="vertical" />

        <el-button
          icon="Check"
          type="primary"
          :loading="saving"
          @click="handleSaveForm(false)"
        >
          保存设计
        </el-button>
        <el-button
          icon="Promotion"
          type="warning"
          :loading="saving"
          @click="handleSaveForm(true)"
        >
          发布表单
        </el-button>
      </div>
    </div>

    <!-- 三栏主体工作区 -->
    <div class="designer-body">
      <!-- 1. 左侧组件库面板 -->
      <div class="palette-aside">
        <el-scrollbar>
          <div class="palette-group">
            <div class="group-title">
              <el-icon><Edit /></el-icon> 基础表单组件
            </div>
            <div class="components-grid">
              <div
                v-for="item in basicComponents"
                :key="item.type"
                class="component-btn"
                draggable="true"
                @dragstart="handlePaletteDragStart($event, item)"
                @dragend="handlePaletteDragEnd"
                @click="handleAddComponent(item)"
              >
                <el-icon><component :is="item.icon" /></el-icon>
                <span>{{ item.label }}</span>
              </div>
            </div>
          </div>

          <div class="palette-group">
            <div class="group-title highlight-group">
              <el-icon><Cpu /></el-icon> 制造/PLM 业务高级组件
            </div>
            <div class="components-grid">
              <div
                v-for="item in advancedComponents"
                :key="item.type"
                class="component-btn advanced-btn"
                draggable="true"
                @dragstart="handlePaletteDragStart($event, item)"
                @dragend="handlePaletteDragEnd"
                @click="handleAddComponent(item)"
              >
                <el-icon><component :is="item.icon" /></el-icon>
                <span>{{ item.label }}</span>
              </div>
            </div>
          </div>

          <div class="palette-group">
            <div class="group-title">
              <el-icon><Grid /></el-icon> 布局与结构组件
            </div>
            <div class="components-grid">
              <div
                v-for="item in layoutComponents"
                :key="item.type"
                class="component-btn"
                draggable="true"
                @dragstart="handlePaletteDragStart($event, item)"
                @dragend="handlePaletteDragEnd"
                @click="handleAddComponent(item)"
              >
                <el-icon><component :is="item.icon" /></el-icon>
                <span>{{ item.label }}</span>
              </div>
            </div>
          </div>
        </el-scrollbar>
      </div>

      <!-- 2. 中间画布区 (Canvas) -->
      <div class="canvas-main">
        <div class="canvas-toolbar">
          <div class="canvas-tip">
            <el-icon><Rank /></el-icon>
            <span>支持从左侧直接拖入组件到指定位置，也可在画布中自由拖拽排序；控件支持直接输入预览</span>
          </div>
          <div class="canvas-stats">
            <span>组件数：<b>{{ currentForm.form_schema?.fields?.length || 0 }}</b></span>
          </div>
        </div>

        <div class="canvas-scroll-container">
          <el-scrollbar class="canvas-scrollbar">
            <div
              class="canvas-content-card"
              @dragover.prevent="handleCanvasDragOver"
              @drop.prevent="handleCanvasDrop"
            >
              <!-- 空画布状态提示 -->
              <div
                v-if="!currentForm.form_schema?.fields || currentForm.form_schema.fields.length === 0"
                class="empty-canvas"
              >
                <el-empty description="当前画布暂无组件，请从左侧拖拽或点击添加，也可一键载入预置模板">
                  <div class="empty-actions">
                    <el-button
                      type="primary"
                      icon="FolderOpened"
                      @click="handleLoadPreset(presetTemplates[0])"
                    >
                      一键载入《PLM 非标研发申请单》
                    </el-button>
                    <el-button
                      type="success"
                      icon="FolderOpened"
                      @click="handleLoadPreset(presetTemplates[2])"
                    >
                      一键载入《70MPa 打压质检单》
                    </el-button>
                  </div>
                </el-empty>
              </div>

              <!-- 渲染画布字段列表 -->
              <el-form
                v-else
                :label-position="currentForm.form_schema?.formConfig?.labelPosition || 'right'"
                :label-width="(currentForm.form_schema?.formConfig?.labelWidth || 120) + 'px'"
                :size="currentForm.form_schema?.formConfig?.size || 'default'"
                class="canvas-form"
              >
                <el-row :gutter="currentForm.form_schema?.formConfig?.gutter || 20">
                  <template
                    v-for="(field, index) in currentForm.form_schema.fields"
                    :key="field.id || index"
                  >
                    <el-col
                      :span="field.span || (field.type === 'divider' || field.type === 'sub_table' || field.type === 'file_upload' ? 24 : 12)"
                      class="canvas-field-col"
                      :class="{
                        'active-col': activeField?.id === field.id,
                        'drag-source-col': isDragging && dragSourceType === 'canvas' && draggedCanvasIndex === index,
                        'drop-target-before': dropTargetIndex === index && dropPosition === 'before',
                        'drop-target-after': dropTargetIndex === index && dropPosition === 'after'
                      }"
                      draggable="true"
                      @dragstart="handleFieldDragStart($event, index, field)"
                      @dragend="handleFieldDragEnd"
                      @dragover="handleFieldDragOver($event, index)"
                      @dragleave="handleFieldDragLeave($event, index)"
                      @drop="handleFieldDrop($event, index)"
                      @click.stop="handleSelectField(field)"
                    >
                      <!-- 顶部插入指示线 -->
                      <div
                        v-if="dropTargetIndex === index && dropPosition === 'before'"
                        class="drop-indicator-line top"
                      />

                      <!-- 左上角组件类型/栅格徽标 -->
                      <div
                        v-if="activeField?.id === field.id"
                        class="field-type-badge"
                      >
                        {{ getFieldBadgeLabel(field) }}
                      </div>

                      <!-- 组件卡片内容（设计态直接可编辑/录入交互） -->
                      <div
                        class="field-cover"
                        :class="{ 'subtable-box': field.type === 'sub_table' }"
                      >
                        <!-- 1) 分区标题/分割线 -->
                        <el-divider
                          v-if="field.type === 'divider'"
                          content-position="left"
                        >
                          <span style="font-weight: 600; color: #303133;">{{ field.label }}</span>
                        </el-divider>

                        <!-- 2) 动态明细子表组件 -->
                        <div v-else-if="field.type === 'sub_table'">
                          <div class="subtable-title-row">
                            <span style="font-weight: 600; color: #409eff;">
                              <el-icon><Tickets /></el-icon> {{ field.label }} (动态明细表)
                            </span>
                            <el-tag
                              size="small"
                              type="info"
                            >
                              {{ (field.columns || []).length }} 列
                            </el-tag>
                          </div>
                          <el-table
                            :data="[{}]"
                            border
                            size="small"
                            style="width: 100%;"
                          >
                            <el-table-column
                              type="index"
                              label="序号"
                              width="55"
                              align="center"
                            />
                            <el-table-column
                              v-for="col in field.columns || []"
                              :key="col.field"
                              :label="col.title"
                              :min-width="col.width || '120px'"
                            >
                              <template #default>
                                <el-input
                                  size="small"
                                  :placeholder="'录入 ' + col.title"
                                  @focus="handleSelectField(field)"
                                />
                              </template>
                            </el-table-column>
                          </el-table>
                        </div>

                        <!-- 3) 常规表单控件（设计态可直接输入体验） -->
                        <el-form-item
                          v-else
                          :label="field.label"
                          :required="field.required"
                        >
                          <!-- 单行文本 -->
                          <el-input
                            v-if="field.type === 'input'"
                            v-model="field.defaultValue"
                            :placeholder="field.placeholder || '请输入' + field.label"
                            clearable
                            @focus="handleSelectField(field)"
                          />

                          <!-- 多行文本 -->
                          <el-input
                            v-else-if="field.type === 'textarea'"
                            v-model="field.defaultValue"
                            type="textarea"
                            :rows="field.rows || 2"
                            :placeholder="field.placeholder || '请输入' + field.label"
                            @focus="handleSelectField(field)"
                          />

                          <!-- 数字输入 -->
                          <el-input-number
                            v-else-if="field.type === 'number'"
                            v-model="field.defaultValue"
                            :min="field.min"
                            :max="field.max"
                            :step="field.step || 1"
                            style="width: 100%"
                            @focus="handleSelectField(field)"
                          />

                          <!-- 下拉选择 / 数据字典选择 -->
                          <el-select
                            v-else-if="field.type === 'select' || field.type === 'dictionary_select'"
                            v-model="field.defaultValue"
                            :placeholder="field.placeholder || '请选择' + field.label"
                            clearable
                            style="width: 100%"
                            @focus="handleSelectField(field)"
                          >
                            <el-option
                              v-for="opt in field.options || []"
                              :key="opt.value"
                              :label="opt.label"
                              :value="opt.value"
                            />
                          </el-select>

                          <!-- 单选框组 -->
                          <el-radio-group
                            v-else-if="field.type === 'radio'"
                            v-model="field.defaultValue"
                            @change="handleSelectField(field)"
                          >
                            <el-radio
                              v-for="opt in field.options || []"
                              :key="opt.value"
                              :label="opt.value"
                            >
                              {{ opt.label }}
                            </el-radio>
                          </el-radio-group>

                          <!-- 复选框组 -->
                          <el-checkbox-group
                            v-else-if="field.type === 'checkbox'"
                            v-model="field.defaultValue"
                            @change="handleSelectField(field)"
                          >
                            <el-checkbox
                              v-for="opt in field.options || []"
                              :key="opt.value"
                              :label="opt.value"
                            >
                              {{ opt.label }}
                            </el-checkbox>
                          </el-checkbox-group>

                          <!-- 日期选择 -->
                          <el-date-picker
                            v-else-if="field.type === 'date_picker'"
                            v-model="field.defaultValue"
                            type="date"
                            :placeholder="field.placeholder || '请选择日期'"
                            value-format="YYYY-MM-DD"
                            style="width: 100%"
                            @focus="handleSelectField(field)"
                          />

                          <!-- 时间选择 -->
                          <el-time-picker
                            v-else-if="field.type === 'time_picker'"
                            v-model="field.defaultValue"
                            :placeholder="field.placeholder || '请选择时间'"
                            value-format="HH:mm:ss"
                            style="width: 100%"
                            @focus="handleSelectField(field)"
                          />

                          <!-- 开关控件 -->
                          <el-switch
                            v-else-if="field.type === 'switch'"
                            v-model="field.defaultValue"
                            @change="handleSelectField(field)"
                          />

                          <!-- 评分组件 -->
                          <el-rate
                            v-else-if="field.type === 'rate'"
                            v-model="field.defaultValue"
                            @change="handleSelectField(field)"
                          />

                          <!-- 滑块组件 -->
                          <el-slider
                            v-else-if="field.type === 'slider'"
                            v-model="field.defaultValue"
                            :min="field.min || 0"
                            :max="field.max || 100"
                            @change="handleSelectField(field)"
                          />

                          <!-- 企业员工选择 -->
                          <div
                            v-else-if="field.type === 'user_select'"
                            class="user-select-input-group"
                          >
                            <el-input
                              v-model="field.defaultValue"
                              :placeholder="field.placeholder || '点击右侧按钮选择员工'"
                              @focus="handleSelectField(field)"
                            >
                              <template #append>
                                <el-button
                                  icon="User"
                                  @click.stop="handleSelectField(field)"
                                >
                                  选员工
                                </el-button>
                              </template>
                            </el-input>
                          </div>

                          <!-- 部门架构选择 -->
                          <div v-else-if="field.type === 'organize_select'">
                            <el-input
                              v-model="field.defaultValue"
                              :placeholder="field.placeholder || '请选择所属部门架构'"
                              @focus="handleSelectField(field)"
                            >
                              <template #append>
                                <el-button
                                  icon="OfficeBuilding"
                                  @click.stop="handleSelectField(field)"
                                >
                                  选部门
                                </el-button>
                              </template>
                            </el-input>
                          </div>

                          <!-- PLM 物料选择 -->
                          <div v-else-if="field.type === 'material_select'">
                            <el-input
                              v-model="field.defaultValue"
                              :placeholder="field.placeholder || '请选择 PLM 物料/图号'"
                              @focus="handleSelectField(field)"
                            >
                              <template #append>
                                <el-button
                                  icon="Box"
                                  @click.stop="handleSelectField(field)"
                                >
                                  选物料
                                </el-button>
                              </template>
                            </el-input>
                          </div>

                          <!-- 图纸附件上传 -->
                          <div
                            v-else-if="field.type === 'file_upload'"
                            class="file-upload-preview"
                          >
                            <el-button
                              size="small"
                              icon="Upload"
                              type="primary"
                              plain
                              @click.stop="handleSelectField(field)"
                            >
                              上传图纸/附件
                            </el-button>
                            <span style="margin-left: 8px; color: #909399; font-size: 12px;">
                              支持格式：{{ field.accept || '.pdf, .dwg, .step, .zip' }}
                            </span>
                          </div>

                          <el-input
                            v-else
                            v-model="field.defaultValue"
                            placeholder="自定义输入组件"
                            @focus="handleSelectField(field)"
                          />
                        </el-form-item>
                      </div>

                      <!-- 底部插入指示线 -->
                      <div
                        v-if="dropTargetIndex === index && dropPosition === 'after'"
                        class="drop-indicator-line bottom"
                      />

                      <!-- 选中操作悬浮框（JNPF 风格：拖动手柄 + 复制 + 删除 + 上下移） -->
                      <div
                        v-if="activeField?.id === field.id"
                        class="field-actions"
                      >
                        <div
                          class="drag-handle-btn"
                          title="按住拖拽调整位置"
                        >
                          <el-icon><Rank /></el-icon>
                        </div>
                        <el-button
                          circle
                          size="small"
                          icon="Top"
                          :disabled="index === 0"
                          title="上移"
                          @click.stop="moveField(index, -1)"
                        />
                        <el-button
                          circle
                          size="small"
                          icon="Bottom"
                          :disabled="index === currentForm.form_schema.fields.length - 1"
                          title="下移"
                          @click.stop="moveField(index, 1)"
                        />
                        <el-button
                          circle
                          size="small"
                          icon="CopyDocument"
                          title="复制"
                          @click.stop="copyField(field, index)"
                        />
                        <el-button
                          circle
                          size="small"
                          type="danger"
                          icon="Delete"
                          title="删除"
                          @click.stop="deleteField(index)"
                        />
                      </div>
                    </el-col>
                  </template>
                </el-row>
              </el-form>
            </div>
          </el-scrollbar>
        </div>
      </div>

      <!-- 3. 右侧属性配置面板 -->
      <div class="property-aside">
        <el-tabs
          v-model="propertyTab"
          class="property-tabs"
          stretch
        >
          <!-- Tab 1: 组件属性 -->
          <el-tab-pane
            label="组件属性"
            name="field"
          >
            <el-scrollbar>
              <div
                v-if="!activeField"
                class="no-field-tip"
              >
                <el-empty
                  description="请在画布中选中一个组件以配置属性"
                  :image-size="80"
                />
              </div>
              <div
                v-else
                class="property-form-wrapper"
              >
                <el-form
                  label-position="top"
                  size="small"
                  class="prop-form"
                >
                  <el-form-item label="组件类型">
                    <el-tag type="info">
                      {{ activeField.type }}
                    </el-tag>
                  </el-form-item>

                  <el-form-item
                    v-if="activeField.type !== 'divider'"
                    label="字段名称 (Field Key)"
                    required
                  >
                    <el-input
                      v-model="activeField.field"
                      placeholder="英文驼峰或蛇形，如 maxPressure"
                    />
                  </el-form-item>

                  <el-form-item
                    label="显示标签 (Label)"
                    required
                  >
                    <el-input
                      v-model="activeField.label"
                      placeholder="如：最高试验压力(MPa)"
                    />
                  </el-form-item>

                  <el-form-item
                    v-if="['input', 'textarea', 'select', 'date_picker', 'dictionary_select'].includes(activeField.type)"
                    label="占位提示 (Placeholder)"
                  >
                    <el-input
                      v-model="activeField.placeholder"
                      placeholder="请输入占位提示文本"
                    />
                  </el-form-item>

                  <el-form-item
                    v-if="activeField.type !== 'divider' && activeField.type !== 'sub_table'"
                    label="默认值 (Default Value)"
                  >
                    <el-input
                      v-if="activeField.type === 'input' || activeField.type === 'textarea'"
                      v-model="activeField.defaultValue"
                    />
                    <el-input-number
                      v-else-if="activeField.type === 'number'"
                      v-model="activeField.defaultValue"
                      style="width: 100%"
                    />
                    <el-switch
                      v-else-if="activeField.type === 'switch'"
                      v-model="activeField.defaultValue"
                    />
                    <el-input
                      v-else
                      v-model="activeField.defaultValue"
                    />
                  </el-form-item>

                  <el-form-item label="栅格跨度占比 (Span: 1-24)">
                    <el-slider
                      v-model="activeField.span"
                      :min="4"
                      :max="24"
                      :step="2"
                      :marks="{ 8: '8', 12: '1/2', 16: '16', 24: '整行' }"
                    />
                  </el-form-item>

                  <el-divider />

                  <!-- 校验规则 -->
                  <div class="prop-section-title">
                    校验与状态
                  </div>
                  <el-form-item
                    v-if="activeField.type !== 'divider'"
                    label="是否必填 (Required)"
                  >
                    <el-switch v-model="activeField.required" />
                  </el-form-item>

                  <el-form-item
                    v-if="activeField.type === 'input'"
                    label="正则表达式校验"
                  >
                    <el-input
                      v-model="activeField.regex"
                      placeholder="如：^1[3-9]\d{9}$ (手机号)"
                    />
                  </el-form-item>

                  <!-- 专有属性：下拉/单选/多选选项 -->
                  <template v-if="['select', 'radio', 'checkbox'].includes(activeField.type)">
                    <el-divider />
                    <div class="prop-section-title">
                      选项数据配置
                      <el-button
                        type="primary"
                        link
                        size="small"
                        @click="addOptionItem(activeField)"
                      >
                        + 添加选项
                      </el-button>
                    </div>
                    <div class="options-list">
                      <div
                        v-for="(opt, oIdx) in activeField.options || []"
                        :key="oIdx"
                        class="option-item-row"
                      >
                        <el-input
                          v-model="opt.label"
                          placeholder="标签(中文)"
                          style="width: 48%;"
                        />
                        <el-input
                          v-model="opt.value"
                          placeholder="值(编码)"
                          style="width: 44%;"
                        />
                        <el-button
                          type="danger"
                          link
                          icon="Delete"
                          @click="removeOptionItem(activeField, oIdx)"
                        />
                      </div>
                    </div>
                  </template>

                  <!-- 专有属性：数据字典绑定 -->
                  <template v-if="activeField.type === 'dictionary_select'">
                    <el-divider />
                    <div class="prop-section-title">
                      数据字典绑定
                    </div>
                    <el-form-item label="绑定字典类型编码">
                      <el-select
                        v-model="activeField.dictCode"
                        placeholder="请选择系统预置字典"
                        style="width: 100%"
                      >
                        <el-option
                          label="物料分类属性 (plm_material_category)"
                          value="plm_material_category"
                        />
                        <el-option
                          label="计量单位字典 (sys_unit)"
                          value="sys_unit"
                        />
                        <el-option
                          label="工单优先级 (erp_work_order_priority)"
                          value="erp_work_order_priority"
                        />
                        <el-option
                          label="打压质检判定 (mes_qc_result)"
                          value="mes_qc_result"
                        />
                        <el-option
                          label="性别字典 (sys_user_gender)"
                          value="sys_user_gender"
                        />
                      </el-select>
                    </el-form-item>
                  </template>

                  <!-- 专有属性：数字输入框 -->
                  <template v-if="activeField.type === 'number'">
                    <el-divider />
                    <div class="prop-section-title">
                      数值范围与精度
                    </div>
                    <el-row :gutter="10">
                      <el-col :span="12">
                        <el-form-item label="最小值 (Min)">
                          <el-input-number
                            v-model="activeField.min"
                            style="width: 100%"
                          />
                        </el-form-item>
                      </el-col>
                      <el-col :span="12">
                        <el-form-item label="最大值 (Max)">
                          <el-input-number
                            v-model="activeField.max"
                            style="width: 100%"
                          />
                        </el-form-item>
                      </el-col>
                      <el-col :span="12">
                        <el-form-item label="步长 (Step)">
                          <el-input-number
                            v-model="activeField.step"
                            :min="0.01"
                            style="width: 100%"
                          />
                        </el-form-item>
                      </el-col>
                      <el-col :span="12">
                        <el-form-item label="小数位数 (Precision)">
                          <el-input-number
                            v-model="activeField.precision"
                            :min="0"
                            :max="4"
                            style="width: 100%"
                          />
                        </el-form-item>
                      </el-col>
                    </el-row>
                  </template>

                  <!-- 专有属性：子表格列配置 -->
                  <template v-if="activeField.type === 'sub_table'">
                    <el-divider />
                    <div class="prop-section-title">
                      明细子表列管理
                      <el-button
                        type="primary"
                        link
                        size="small"
                        @click="addSubTableCol(activeField)"
                      >
                        + 添加列
                      </el-button>
                    </div>
                    <div class="subtable-cols-list">
                      <div
                        v-for="(col, cIdx) in activeField.columns || []"
                        :key="cIdx"
                        class="subtable-col-item"
                      >
                        <div class="col-item-header">
                          <span style="font-weight: 600;">列 {{ cIdx + 1 }}: {{ col.title || '未命名' }}</span>
                          <el-button
                            type="danger"
                            link
                            icon="Delete"
                            size="small"
                            @click="removeSubTableCol(activeField, cIdx)"
                          />
                        </div>
                        <el-row :gutter="8">
                          <el-col :span="12">
                            <el-input
                              v-model="col.title"
                              placeholder="列标题 (如: 零件名称)"
                            />
                          </el-col>
                          <el-col :span="12">
                            <el-input
                              v-model="col.field"
                              placeholder="字段标识 (如: partName)"
                            />
                          </el-col>
                          <el-col
                            :span="12"
                            style="margin-top: 6px;"
                          >
                            <el-select
                              v-model="col.type"
                              placeholder="控件类型"
                              style="width: 100%"
                            >
                              <el-option
                                label="单行输入"
                                value="input"
                              />
                              <el-option
                                label="数字输入"
                                value="number"
                              />
                              <el-option
                                label="下拉选择"
                                value="select"
                              />
                              <el-option
                                label="日期选择"
                                value="date"
                              />
                            </el-select>
                          </el-col>
                          <el-col
                            :span="12"
                            style="margin-top: 6px;"
                          >
                            <el-input
                              v-model="col.width"
                              placeholder="列宽 (如 160px)"
                            />
                          </el-col>
                        </el-row>
                      </div>
                    </div>
                  </template>
                </el-form>
              </div>
            </el-scrollbar>
          </el-tab-pane>

          <!-- Tab 2: 表单全局属性 -->
          <el-tab-pane
            label="表单属性"
            name="form"
          >
            <el-scrollbar>
              <div class="property-form-wrapper">
                <el-form
                  label-position="top"
                  size="small"
                  class="prop-form"
                >
                  <el-form-item
                    label="表单名称 (Form Name)"
                    required
                  >
                    <el-input
                      v-model="currentForm.form_name"
                      placeholder="如：PLM 研发非标设计申请单"
                    />
                  </el-form-item>

                  <el-form-item
                    label="表单唯一编码 (Form Code)"
                    required
                  >
                    <el-input
                      v-model="currentForm.form_code"
                      placeholder="如：FORM_PLM_RD_APPLY"
                    />
                  </el-form-item>

                  <el-form-item
                    label="所属子系统/分类"
                    required
                  >
                    <el-select
                      v-model="currentForm.category"
                      style="width: 100%"
                    >
                      <el-option
                        label="PLM 研发工程"
                        value="PLM"
                      />
                      <el-option
                        label="ERP 计划采购"
                        value="ERP"
                      />
                      <el-option
                        label="MES 车间质检"
                        value="MES"
                      />
                      <el-option
                        label="BASE 平台底座"
                        value="BASE"
                      />
                    </el-select>
                  </el-form-item>

                  <el-form-item label="版本号">
                    <el-input
                      v-model="currentForm.version"
                      placeholder="如：V1.0"
                    />
                  </el-form-item>

                  <el-form-item label="表单描述与填报说明">
                    <el-input
                      v-model="currentForm.description"
                      type="textarea"
                      :rows="3"
                      placeholder="详细说明表单业务用途..."
                    />
                  </el-form-item>

                  <el-divider />
                  <div class="prop-section-title">
                    排版与显示风格
                  </div>

                  <el-form-item label="标签对齐方式">
                    <el-radio-group v-model="currentForm.form_schema.formConfig.labelPosition">
                      <el-radio-button label="right">
                        靠右对齐
                      </el-radio-button>
                      <el-radio-button label="left">
                        靠左对齐
                      </el-radio-button>
                      <el-radio-button label="top">
                        顶部对齐
                      </el-radio-button>
                    </el-radio-group>
                  </el-form-item>

                  <el-form-item label="标签宽度 (px)">
                    <el-input-number
                      v-model="currentForm.form_schema.formConfig.labelWidth"
                      :min="80"
                      :max="240"
                      :step="10"
                    />
                  </el-form-item>

                  <el-form-item label="组件尺寸 (Size)">
                    <el-radio-group v-model="currentForm.form_schema.formConfig.size">
                      <el-radio-button label="small">
                        紧凑
                      </el-radio-button>
                      <el-radio-button label="default">
                        标准
                      </el-radio-button>
                      <el-radio-button label="large">
                        大号
                      </el-radio-button>
                    </el-radio-group>
                  </el-form-item>

                  <el-form-item label="栅格列间距 (Gutter)">
                    <el-input-number
                      v-model="currentForm.form_schema.formConfig.gutter"
                      :min="0"
                      :max="40"
                      :step="4"
                    />
                  </el-form-item>
                </el-form>
              </div>
            </el-scrollbar>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- 实时交互预览弹窗 -->
    <el-dialog
      v-model="previewVisible"
      :title="'动态表单渲染预览 — ' + (currentForm.form_name || '未命名')"
      width="900px"
      top="5vh"
      destroy-on-close
      append-to-body
    >
      <div class="preview-dialog-body">
        <DynamicForm
          ref="previewFormRef"
          v-model="previewData"
          :schema="currentForm.form_schema"
        />

        <el-divider content-position="left">
          实时绑定的 JSON 数据
        </el-divider>
        <div class="json-code-box">
          <pre><code>{{ JSON.stringify(previewData, null, 2) }}</code></pre>
        </div>
      </div>
      <template #footer>
        <el-button @click="previewVisible = false">
          关闭预览
        </el-button>
        <el-button
          type="info"
          @click="handleResetPreview"
        >
          重置表单
        </el-button>
        <el-button
          type="primary"
          @click="handleTestSubmit"
        >
          校验并提交测试
        </el-button>
      </template>
    </el-dialog>

    <!-- JSON Schema 导入/导出弹窗 -->
    <el-dialog
      v-model="jsonModalVisible"
      title="JSON Schema 导入 / 导出"
      width="780px"
      append-to-body
    >
      <el-input
        v-model="jsonSchemaText"
        type="textarea"
        :rows="16"
        placeholder="在此粘贴或修改 JSON Schema 配置..."
        style="font-family: monospace;"
      />
      <template #footer>
        <el-button @click="jsonModalVisible = false">
          取消
        </el-button>
        <el-button
          type="info"
          @click="copyJsonSchema"
        >
          复制 JSON
        </el-button>
        <el-button
          type="primary"
          @click="applyJsonSchema"
        >
          应用并载入画布
        </el-button>
      </template>
    </el-dialog>

    <!-- Vue 3 SFC 代码导出弹窗 -->
    <el-dialog
      v-model="codeExportVisible"
      title="导出标准 Vue 3 (TypeScript) + Element Plus SFC 源码"
      width="860px"
      top="5vh"
      append-to-body
    >
      <div class="code-export-tip">
        该代码可直接复制到 <code>src/views/</code> 目录下作为独立的 Vue 3 业务单文件组件运行。
      </div>
      <el-input
        v-model="generatedVueCode"
        type="textarea"
        :rows="18"
        readonly
        style="font-family: monospace;"
      />
      <template #footer>
        <el-button @click="codeExportVisible = false">
          关闭
        </el-button>
        <el-button
          type="info"
          icon="DocumentCopy"
          @click="copyVueCode"
        >
          复制代码
        </el-button>
        <el-button
          type="primary"
          icon="Download"
          @click="downloadVueCode"
        >
          下载 .vue 文件
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import DynamicForm from '@/components/DynamicForm.vue'
import { PRESET_FORM_TEMPLATES } from './presetTemplates'

const route = useRoute()
const router = useRouter()

const saving = ref(false)
const propertyTab = ref('field')
const activeField = ref<any>(null)

// 预置制造行业模板
const presetTemplates = ref(PRESET_FORM_TEMPLATES)

// 当前正在设计的表单模型
const currentForm = reactive<any>({
  id: null,
  form_code: 'FORM_CUSTOM_' + Date.now().toString().slice(-6),
  form_name: '自定义非标业务表单',
  category: 'PLM',
  description: '通过可视化设计器生成的工业业务表单',
  version: 'V1.0',
  status: 'DRAFT',
  form_type: 'DYNAMIC',
  icon: 'Document',
  form_schema: {
    formConfig: {
      labelPosition: 'right',
      labelWidth: 130,
      size: 'default',
      gutter: 20
    },
    fields: []
  }
})

// 组件库定义
const basicComponents = [
  { type: 'input', label: '单行文本', icon: 'Edit', span: 12 },
  { type: 'textarea', label: '多行文本', icon: 'Document', span: 24, rows: 3 },
  { type: 'number', label: '数字输入', icon: 'Histogram', span: 12, min: 0, max: 1000, step: 1 },
  { type: 'select', label: '下拉选择', icon: 'ArrowDown', span: 12, options: [{ label: '选项一', value: 'OPT_1' }, { label: '选项二', value: 'OPT_2' }] },
  { type: 'radio', label: '单选框组', icon: 'CircleCheck', span: 12, options: [{ label: '是', value: 'YES' }, { label: '否', value: 'NO' }] },
  { type: 'checkbox', label: '复选框组', icon: 'Check', span: 12, options: [{ label: '项目A', value: 'A' }, { label: '项目B', value: 'B' }] },
  { type: 'date_picker', label: '日期选择', icon: 'Calendar', span: 12, dateType: 'date', format: 'YYYY-MM-DD' },
  { type: 'time_picker', label: '时间选择', icon: 'Clock', span: 12 },
  { type: 'switch', label: '开关控件', icon: 'Switch', span: 12, defaultValue: false },
  { type: 'rate', label: '评分组件', icon: 'Star', span: 12, defaultValue: 5 },
  { type: 'slider', label: '滑块组件', icon: 'Operation', span: 12, defaultValue: 50 }
]

const advancedComponents = [
  { type: 'dictionary_select', label: '数据字典选择', icon: 'Notebook', span: 12, dictCode: 'plm_material_category' },
  { type: 'user_select', label: '企业员工选择', icon: 'User', span: 12 },
  { type: 'organize_select', label: '部门架构选择', icon: 'OfficeBuilding', span: 12 },
  { type: 'material_select', label: 'PLM 物料选择', icon: 'Box', span: 12 },
  { type: 'file_upload', label: '图纸附件上传', icon: 'Upload', span: 24, accept: '.pdf,.dwg,.step,.zip,.png,.jpg' },
  {
    type: 'sub_table',
    label: '动态明细子表',
    icon: 'Tickets',
    span: 24,
    columns: [
      { field: 'col1', title: '明细名称', type: 'input', required: true, width: '180px' },
      { field: 'col2', title: '数量', type: 'number', required: true, width: '120px' },
      { field: 'col3', title: '规格说明', type: 'input', width: '200px' }
    ]
  }
]

const layoutComponents = [
  { type: 'divider', label: '分区标题/分割线', icon: 'Minus', span: 24 }
]

// 拖拽相关状态
const isDragging = ref(false)
const dragSourceType = ref<'palette' | 'canvas' | null>(null)
const draggedPaletteItem = ref<any>(null)
const draggedCanvasIndex = ref<number | null>(null)
const dropTargetIndex = ref<number | null>(null)
const dropPosition = ref<'before' | 'after' | null>(null)

// 根据模板定义生成新的字段
const createNewFieldFromItem = (item: any) => {
  const timestamp = Date.now().toString().slice(-4) + Math.floor(Math.random() * 100).toString()
  const newField: any = {
    ...JSON.parse(JSON.stringify(item)),
    id: `f_${item.type}_${timestamp}`,
    field: item.type === 'divider' ? undefined : `field_${timestamp}`,
    label: item.label
  }
  return newField
}

// 获取组件类型和栅格徽标
const getFieldBadgeLabel = (field: any) => {
  const span = field.span || (field.type === 'divider' || field.type === 'sub_table' || field.type === 'file_upload' ? 24 : 12)
  return `${field.label || field.type} [${span}/24 栅格]`
}

// 1. 左侧组件库拖拽开始与结束
const handlePaletteDragStart = (e: DragEvent, item: any) => {
  isDragging.value = true
  dragSourceType.value = 'palette'
  draggedPaletteItem.value = item
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'copy'
    e.dataTransfer.setData('text/plain', JSON.stringify(item))
  }
}

const handlePaletteDragEnd = () => {
  isDragging.value = false
  dragSourceType.value = null
  draggedPaletteItem.value = null
  dropTargetIndex.value = null
  dropPosition.value = null
}

// 2. 画布内组件拖拽开始与结束
const handleFieldDragStart = (e: DragEvent, index: number, field: any) => {
  isDragging.value = true
  dragSourceType.value = 'canvas'
  draggedCanvasIndex.value = index
  if (e.dataTransfer) {
    e.dataTransfer.effectAllowed = 'move'
    e.dataTransfer.setData('text/plain', String(index))
  }
}

const handleFieldDragEnd = () => {
  isDragging.value = false
  dragSourceType.value = null
  draggedCanvasIndex.value = null
  dropTargetIndex.value = null
  dropPosition.value = null
}

// 3. 画布内组件悬停判断插入位置（before / after）
const handleFieldDragOver = (e: DragEvent, index: number) => {
  e.preventDefault()
  if (e.dataTransfer) {
    e.dataTransfer.dropEffect = dragSourceType.value === 'palette' ? 'copy' : 'move'
  }

  const rect = (e.currentTarget as HTMLElement).getBoundingClientRect()
  const offsetY = e.clientY - rect.top
  const isBefore = offsetY < rect.height / 2

  dropTargetIndex.value = index
  dropPosition.value = isBefore ? 'before' : 'after'
}

const handleFieldDragLeave = (e: DragEvent, index: number) => {
  const currentTarget = e.currentTarget as HTMLElement
  const relatedTarget = e.relatedTarget as Node
  if (!currentTarget.contains(relatedTarget)) {
    if (dropTargetIndex.value === index) {
      dropTargetIndex.value = null
      dropPosition.value = null
    }
  }
}

// 4. 释放拖拽放置组件
const handleFieldDrop = (e: DragEvent, index: number) => {
  e.preventDefault()
  e.stopPropagation()

  if (!currentForm.form_schema.fields) {
    currentForm.form_schema.fields = []
  }
  const fields = currentForm.form_schema.fields

  let insertIndex = dropPosition.value === 'before' ? index : index + 1

  if (dragSourceType.value === 'palette' && draggedPaletteItem.value) {
    // 从组件库拖入新组件到指定位置
    const newField = createNewFieldFromItem(draggedPaletteItem.value)
    fields.splice(insertIndex, 0, newField)
    handleSelectField(newField)
    ElMessage.success(`已插入组件：${newField.label}`)
  } else if (dragSourceType.value === 'canvas' && draggedCanvasIndex.value !== null) {
    // 在画布内调整顺序
    const fromIndex = draggedCanvasIndex.value
    if (fromIndex !== index) {
      const [moved] = fields.splice(fromIndex, 1)
      if (fromIndex < insertIndex) {
        insertIndex--
      }
      fields.splice(insertIndex, 0, moved)
      handleSelectField(moved)
      ElMessage.success('已调整组件排版顺序')
    }
  }

  handleFieldDragEnd()
}

// 5. 拖拽到画布空白区域
const handleCanvasDragOver = (e: DragEvent) => {
  e.preventDefault()
  if (e.dataTransfer) {
    e.dataTransfer.dropEffect = dragSourceType.value === 'palette' ? 'copy' : 'move'
  }
}

const handleCanvasDrop = (e: DragEvent) => {
  e.preventDefault()
  if (!currentForm.form_schema.fields) {
    currentForm.form_schema.fields = []
  }
  const fields = currentForm.form_schema.fields

  if (dragSourceType.value === 'palette' && draggedPaletteItem.value) {
    const newField = createNewFieldFromItem(draggedPaletteItem.value)
    fields.push(newField)
    handleSelectField(newField)
    ElMessage.success(`已添加组件：${newField.label}`)
  }
  handleFieldDragEnd()
}

// 添加组件到画布（点击备选方式）
const handleAddComponent = (item: any) => {
  const newField = createNewFieldFromItem(item)
  if (!currentForm.form_schema.fields) {
    currentForm.form_schema.fields = []
  }
  currentForm.form_schema.fields.push(newField)
  handleSelectField(newField)
  ElMessage.success(`已添加组件：${item.label}`)
}

// 选中字段进行属性配置
const handleSelectField = (field: any) => {
  activeField.value = field
  propertyTab.value = 'field'
}

// 移动排序
const moveField = (index: number, step: number) => {
  const targetIdx = index + step
  const fields = currentForm.form_schema.fields
  if (targetIdx < 0 || targetIdx >= fields.length) return
  const temp = fields[index]
  fields[index] = fields[targetIdx]
  fields[targetIdx] = temp
}

// 复制组件
const copyField = (field: any, index: number) => {
  const timestamp = Date.now().toString().slice(-4)
  const cloned = JSON.parse(JSON.stringify(field))
  cloned.id = `f_${field.type}_${timestamp}`
  if (cloned.field) cloned.field = `${cloned.field}_copy`
  cloned.label = `${cloned.label} (副本)`
  currentForm.form_schema.fields.splice(index + 1, 0, cloned)
  handleSelectField(cloned)
  ElMessage.success('已复制组件')
}

// 删除组件
const deleteField = (index: number) => {
  currentForm.form_schema.fields.splice(index, 1)
  activeField.value = null
  ElMessage.info('已移除组件')
}

// 载入制造预置模板
const handleLoadPreset = (tpl: any) => {
  ElMessageBox.confirm(
    `载入《${tpl.form_name}》将覆盖当前画布内容，是否继续？`,
    '载入预置工业模板',
    { confirmButtonText: '确定载入', cancelButtonText: '取消', type: 'info' }
  ).then(() => {
    currentForm.form_code = tpl.form_code + '_' + Date.now().toString().slice(-4)
    currentForm.form_name = tpl.form_name
    currentForm.category = tpl.category
    currentForm.description = tpl.description
    currentForm.version = tpl.version
    currentForm.form_schema = JSON.parse(JSON.stringify(tpl.form_schema))
    activeField.value = null
    ElMessage.success(`成功载入《${tpl.form_name}》模板！`)
  }).catch(() => {})
}

// 清空画布
const handleClearCanvas = () => {
  ElMessageBox.confirm('确定要清空画布中的全部组件吗？', '清空确认', {
    confirmButtonText: '清空',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    currentForm.form_schema.fields = []
    activeField.value = null
    ElMessage.success('画布已清空')
  }).catch(() => {})
}

// 属性配置辅助操作
const addOptionItem = (field: any) => {
  if (!field.options) field.options = []
  const count = field.options.length + 1
  field.options.push({ label: `选项${count}`, value: `OPT_${count}` })
}

const removeOptionItem = (field: any, index: number) => {
  field.options.splice(index, 1)
}

const addSubTableCol = (field: any) => {
  if (!field.columns) field.columns = []
  const count = field.columns.length + 1
  field.columns.push({ field: `col_${count}`, title: `列 ${count}`, type: 'input', width: '160px' })
}

const removeSubTableCol = (field: any, index: number) => {
  field.columns.splice(index, 1)
}

// ================= 实时预览 =================
const previewVisible = ref(false)
const previewData = ref<Record<string, any>>({})
const previewFormRef = ref()

const openPreview = () => {
  previewData.value = {}
  previewVisible.value = true
}

const handleResetPreview = () => {
  previewFormRef.value?.resetFields()
  ElMessage.info('表单已重置')
}

const handleTestSubmit = async () => {
  try {
    await previewFormRef.value?.validate()
    const result = previewFormRef.value?.getFormData()
    ElMessageBox.alert(
      `<pre style="max-height: 260px; overflow: auto; background: #f4f6f8; padding: 8px; border-radius: 4px;"><code>${JSON.stringify(result, null, 2)}</code></pre>`,
      '表单校验通过！提交数据结构如下：',
      { dangerouslyUseHTMLString: true }
    )
  } catch (err) {
    ElMessage.error('表单校验未通过，请按提示修正必填项！')
  }
}

// ================= 辅助工具菜单分发 =================
const handleToolCommand = (cmd: string) => {
  if (cmd === 'json') {
    openJsonModal()
  } else if (cmd === 'vue') {
    openCodeExportModal()
  }
}

// ================= JSON 导入导出 =================
const jsonModalVisible = ref(false)
const jsonSchemaText = ref('')

const openJsonModal = () => {
  jsonSchemaText.value = JSON.stringify(currentForm.form_schema, null, 2)
  jsonModalVisible.value = true
}

const copyJsonSchema = () => {
  navigator.clipboard.writeText(jsonSchemaText.value)
  ElMessage.success('JSON Schema 已成功复制到剪贴板！')
}

const applyJsonSchema = () => {
  try {
    const parsed = JSON.parse(jsonSchemaText.value)
    if (!parsed || !parsed.fields) {
      throw new Error('格式不符合规范，缺少 fields 数组')
    }
    currentForm.form_schema = parsed
    activeField.value = null
    jsonModalVisible.value = false
    ElMessage.success('JSON Schema 已成功应用到设计器！')
  } catch (e: any) {
    ElMessage.error('JSON 解析失败: ' + e.message)
  }
}

// ================= Vue 3 SFC 代码导出 =================
const codeExportVisible = ref(false)
const generatedVueCode = ref('')

const generateVueSfcCode = () => {
  const schema = currentForm.form_schema
  const fields = schema?.fields || []
  const formCfg = schema?.formConfig || {}

  let templateHtml = `<template>\n  <div class="custom-form-page">\n    <el-card shadow="never">\n      <template #header>\n        <div class="card-header">\n          <span class="header-title">${currentForm.form_name || '业务表单'}</span>\n        </div>\n      </template>\n\n      <el-form\n        ref="formRef"\n        :model="formData"\n        :rules="formRules"\n        label-position="${formCfg.labelPosition || 'right'}"\n        label-width="${formCfg.labelWidth || 130}px"\n        size="${formCfg.size || 'default'}"\n      >\n        <el-row :gutter="${formCfg.gutter || 20}">\n`

  for (const f of fields) {
    if (f.type === 'divider') {
      templateHtml += `          <!-- 分区标题 -->\n          <el-col :span="${f.span || 24}">\n            <el-divider content-position="left">\n              <span style="font-weight: 600;">${f.label}</span>\n            </el-divider>\n          </el-col>\n\n`
    } else if (f.type === 'sub_table') {
      templateHtml += `          <!-- 动态明细子表 -->\n          <el-col :span="${f.span || 24}">\n            <div class="subtable-container">\n              <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">\n                <span style="font-weight: 600; color: #409eff;">${f.label}</span>\n                <el-button type="primary" size="small" icon="Plus" @click="addSubRow_${f.field}">添加行</el-button>\n              </div>\n              <el-table :data="formData.${f.field}" border size="small">\n`
      for (const col of f.columns || []) {
        templateHtml += `                <el-table-column prop="${col.field}" label="${col.title}">\n                  <template #default="{ row }">\n                    <el-input v-model="row.${col.field}" size="small" />\n                  </template>\n                </el-table-column>\n`
      }
      templateHtml += `                <el-table-column label="操作" width="80" align="center">\n                  <template #default="{ $index }">\n                    <el-button type="danger" link size="small" @click="formData.${f.field}.splice($index, 1)">删除</el-button>\n                  </template>\n                </el-table-column>\n              </el-table>\n            </div>\n          </el-col>\n\n`
    } else {
      templateHtml += `          <!-- 字段: ${f.label} -->\n          <el-col :span="${f.span || 12}">\n            <el-form-item label="${f.label}" prop="${f.field}">\n`
      if (f.type === 'input') {
        templateHtml += `              <el-input v-model="formData.${f.field}" placeholder="${f.placeholder || '请输入' + f.label}" clearable />\n`
      } else if (f.type === 'textarea') {
        templateHtml += `              <el-input v-model="formData.${f.field}" type="textarea" :rows="${f.rows || 3}" placeholder="${f.placeholder || ''}" />\n`
      } else if (f.type === 'number') {
        templateHtml += `              <el-input-number v-model="formData.${f.field}" :min="${f.min ?? 0}" :max="${f.max ?? 9999}" controls-position="right" style="width: 100%;" />\n`
      } else if (f.type === 'select') {
        templateHtml += `              <el-select v-model="formData.${f.field}" placeholder="${f.placeholder || '请选择'}" style="width: 100%;">\n`
        for (const opt of f.options || []) {
          templateHtml += `                <el-option label="${opt.label}" value="${opt.value}" />\n`
        }
        templateHtml += `              </el-select>\n`
      } else if (f.type === 'switch') {
        templateHtml += `              <el-switch v-model="formData.${f.field}" />\n`
      } else if (f.type === 'date_picker') {
        templateHtml += `              <el-date-picker v-model="formData.${f.field}" type="date" value-format="YYYY-MM-DD" placeholder="请选择日期" style="width: 100%;" />\n`
      } else {
        templateHtml += `              <el-input v-model="formData.${f.field}" placeholder="${f.placeholder || ''}" />\n`
      }
      templateHtml += `            </el-form-item>\n          </el-col>\n\n`
    }
  }

  templateHtml += `        </el-row>\n\n        <div style="text-align: center; margin-top: 24px;">\n          <el-button type="primary" size="large" @click="handleSubmit">提交保存</el-button>\n          <el-button size="large" @click="handleReset">重置</el-button>\n        </div>\n      </el-form>\n    </el-card>\n  </div>\n</template>\n\n`

  let scriptCode = `<script setup lang="ts">\nimport { ref, reactive } from 'vue'\nimport { ElMessage } from 'element-plus'\nimport type { FormInstance, FormRules } from 'element-plus'\n\nconst formRef = ref<FormInstance>()\n\nconst formData = reactive<Record<string, any>>({\n`
  for (const f of fields) {
    if (!f.field) continue
    if (f.defaultValue !== undefined) {
      scriptCode += `  ${f.field}: ${JSON.stringify(f.defaultValue)},\n`
    } else if (f.type === 'sub_table' || f.type === 'checkbox') {
      scriptCode += `  ${f.field}: [],\n`
    } else if (f.type === 'switch') {
      scriptCode += `  ${f.field}: false,\n`
    } else {
      scriptCode += `  ${f.field}: '',\n`
    }
  }
  scriptCode += `})\n\nconst formRules = reactive<FormRules>({\n`
  for (const f of fields) {
    if (f.required && f.field) {
      scriptCode += `  ${f.field}: [{ required: true, message: '${f.label} 不能为空', trigger: ['blur', 'change'] }],\n`
    }
  }
  scriptCode += `})\n\nconst handleSubmit = async () => {\n  await formRef.value?.validate()\n  ElMessage.success('提交成功！')\n  console.log('Form Submit Data:', formData)\n}\n\nconst handleReset = () => {\n  formRef.value?.resetFields()\n}\n<\/script>\n\n<style scoped>\n.custom-form-page {\n  padding: 16px;\n}\n.card-header {\n  font-weight: 600;\n  font-size: 16px;\n}\n.subtable-container {\n  background: #f8fafc;\n  border: 1px solid #e2e8f0;\n  border-radius: 6px;\n  padding: 12px;\n  margin-bottom: 16px;\n}\n</style>\n`

  return templateHtml + scriptCode
}

const openCodeExportModal = () => {
  generatedVueCode.value = generateVueSfcCode()
  codeExportVisible.value = true
}

const copyVueCode = () => {
  navigator.clipboard.writeText(generatedVueCode.value)
  ElMessage.success('Vue 3 SFC 源码已成功复制！')
}

const downloadVueCode = () => {
  const blob = new Blob([generatedVueCode.value], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${currentForm.form_code || 'FormView'}.vue`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success('已触发 .vue 源码文件下载')
}

// ================= 保存 / 发布表单 =================
const handleSaveForm = async (publish = false) => {
  if (!currentForm.form_name) {
    ElMessage.warning('请输入表单名称')
    return
  }
  if (!currentForm.form_code) {
    ElMessage.warning('请输入表单编码')
    return
  }

  saving.value = true
  try {
    const payload = {
      form_code: currentForm.form_code,
      form_name: currentForm.form_name,
      category: currentForm.category,
      description: currentForm.description,
      form_schema: currentForm.form_schema,
      form_type: currentForm.form_type || 'DYNAMIC',
      version: currentForm.version || 'V1.0',
      status: publish ? 'PUBLISHED' : (currentForm.status || 'DRAFT'),
      icon: currentForm.icon || 'Document'
    }

    if (currentForm.id) {
      await api.put(`/forms/${currentForm.id}`, payload)
      if (publish) {
        await api.post(`/forms/${currentForm.id}/publish?publish=true`)
      }
      ElMessage.success(publish ? '表单已成功保存并发布上线！' : '表单配置保存成功！')
    } else {
      const created: any = await api.post('/forms', payload)
      currentForm.id = created.id
      if (publish) {
        await api.post(`/forms/${created.id}/publish?publish=true`)
      }
      ElMessage.success(publish ? '表单已成功创建并发布上线！' : '表单已成功创建保存！')
    }
    if (publish) currentForm.status = 'PUBLISHED'
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || err.message || '保存表单失败')
  } finally {
    saving.value = false
  }
}

// 加载表单详情
const loadFormDetail = async (id: number | string) => {
  try {
    const res: any = await api.get(`/forms/${id}`)
    if (res) {
      currentForm.id = res.id
      currentForm.form_code = res.form_code
      currentForm.form_name = res.form_name
      currentForm.category = res.category
      currentForm.description = res.description
      currentForm.version = res.version
      currentForm.status = res.status
      currentForm.form_schema = res.form_schema || { formConfig: {}, fields: [] }
    }
  } catch (err) {
    console.error('加载表单详情失败:', err)
  }
}

const handleBack = () => {
  router.push('/form-designer')
}

onMounted(() => {
  const formId = route.params.id || route.query.id
  if (formId) {
    loadFormDetail(formId as string)
  } else {
    // 默认载入第一个预置制造模板
    handleLoadPreset(presetTemplates.value[0])
  }
})
</script>

<style scoped>
.form-designer-page {
  height: calc(100vh - 52px);
  display: flex;
  flex-direction: column;
  background: #f0f2f5;
  overflow: hidden;
}

/* 顶部操作栏 */
.designer-header {
  height: 52px;
  background: #ffffff;
  border-bottom: 1px solid #dcdfe6;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 16px;
  z-index: 10;
  flex-shrink: 0;
  gap: 16px;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
  min-width: 0;
  flex-shrink: 1;
}

.title-container {
  display: flex;
  align-items: center;
  min-width: 0;
}

.title-icon {
  color: #409eff;
  margin-right: 6px;
  font-size: 18px;
  flex-shrink: 0;
}

.form-title-text {
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 280px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
  white-space: nowrap;
}

/* 三栏布局主体 */
.designer-body {
  flex: 1;
  display: flex;
  overflow: hidden;
}

/* 左侧组件库 */
.palette-aside {
  width: 250px;
  background: #ffffff;
  border-right: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.palette-group {
  padding: 12px;
}

.group-title {
  font-size: 13px;
  font-weight: 600;
  color: #606266;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  gap: 6px;
}

.highlight-group {
  color: #409eff;
}

.components-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.component-btn {
  background: #f8fafc;
  border: 1px dashed #dcdfe6;
  border-radius: 4px;
  padding: 8px 6px;
  font-size: 12px;
  color: #475669;
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: grab;
  transition: all 0.2s;
  user-select: none;
}

.component-btn:hover {
  background: #ecf5ff;
  border-color: #409eff;
  color: #409eff;
  transform: translateY(-1px);
}

.component-btn:active {
  cursor: grabbing;
}

.advanced-btn {
  background: #f0f9eb;
  border-color: #c2e7b0;
  color: #67c23a;
}

.advanced-btn:hover {
  background: #e1f3d8;
  border-color: #67c23a;
  color: #67c23a;
}

/* 中间画布 */
.canvas-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #f4f6f9;
  overflow: hidden;
}

.canvas-toolbar {
  height: 38px;
  background: #ffffff;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 16px;
  font-size: 12px;
  color: #909399;
}

.canvas-tip {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #606266;
}

.canvas-scroll-container {
  flex: 1;
  padding: 16px;
  overflow: hidden;
}

.canvas-scrollbar {
  height: 100%;
}

.canvas-content-card {
  background: #ffffff;
  border-radius: 6px;
  border: 1px solid #e4e7ed;
  min-height: calc(100% - 32px);
  padding: 24px 20px;
  box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.03);
  position: relative;
}

.empty-canvas {
  padding: 60px 0;
}

.empty-actions {
  display: flex;
  gap: 12px;
  margin-top: 16px;
}

.canvas-field-col {
  position: relative;
  margin-bottom: 16px;
  cursor: pointer;
  transition: all 0.2s;
  user-select: auto;
}

.canvas-field-col.drag-source-col {
  opacity: 0.35;
  transform: scale(0.98);
}

.drop-indicator-line {
  position: absolute;
  left: 0;
  right: 0;
  height: 3px;
  background: #409eff;
  z-index: 25;
  border-radius: 2px;
  box-shadow: 0 0 8px rgba(64, 158, 255, 0.8);
  pointer-events: none;
}

.drop-indicator-line::before {
  content: '';
  position: absolute;
  left: -5px;
  top: -3px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #409eff;
}

.drop-indicator-line.top {
  top: -6px;
}

.drop-indicator-line.bottom {
  bottom: -6px;
}

.field-type-badge {
  position: absolute;
  top: -8px;
  left: 10px;
  background: #409eff;
  color: #ffffff;
  font-size: 11px;
  line-height: 16px;
  padding: 1px 6px;
  border-radius: 3px;
  z-index: 15;
  font-weight: 500;
}

.field-cover {
  border: 1px dashed #e4e7ed;
  padding: 12px 10px 6px 10px;
  border-radius: 4px;
  background: #fff;
  transition: all 0.2s;
}

.field-cover:hover {
  border-color: #409eff;
}

.active-col .field-cover {
  border: 1px solid #409eff;
  background: #f8fbff;
  box-shadow: 0 0 6px rgba(64, 158, 255, 0.15);
}

.subtable-box {
  background: #fafbfc;
  border: 1px dashed #dcdfe6;
  border-radius: 4px;
  padding: 12px;
}

.subtable-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

/* 选中浮动工具栏 (JNPF 风格) */
.field-actions {
  position: absolute;
  right: 10px;
  bottom: -12px;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 4px;
  background: #ffffff;
  padding: 2px 6px;
  border-radius: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.18);
  border: 1px solid #dcdfe6;
}

.drag-handle-btn {
  color: #909399;
  cursor: grab;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 2px 4px;
  font-size: 14px;
  transition: color 0.2s;
}

.drag-handle-btn:hover {
  color: #409eff;
}

.drag-handle-btn:active {
  cursor: grabbing;
}

/* 右侧属性面板 */
.property-aside {
  width: 320px;
  background: #ffffff;
  border-left: 1px solid #e4e7ed;
  display: flex;
  flex-direction: column;
}

.property-tabs {
  height: 100%;
  display: flex;
  flex-direction: column;
}

:deep(.el-tabs__content) {
  flex: 1;
  overflow: hidden;
}

.property-form-wrapper {
  padding: 16px;
}

.no-field-tip {
  padding: 60px 0;
}

.prop-section-title {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 12px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.options-list, .subtable-cols-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.option-item-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.subtable-col-item {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 4px;
  padding: 8px;
}

.col-item-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
  font-size: 12px;
}

/* 弹窗样式 */
.preview-dialog-body {
  max-height: 65vh;
  overflow-y: auto;
  padding: 0 10px;
}

.json-code-box {
  background: #1e1e1e;
  color: #d4d4d4;
  padding: 12px;
  border-radius: 4px;
  max-height: 200px;
  overflow: auto;
  font-size: 12px;
}

.code-export-tip {
  font-size: 13px;
  color: #606266;
  margin-bottom: 10px;
}
</style>
