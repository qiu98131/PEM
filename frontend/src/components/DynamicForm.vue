<template>
  <div class="dynamic-form-renderer">
    <el-form
      ref="formRef"
      :model="formData"
      :rules="formRules"
      :label-position="isMobile ? 'top' : (schema?.formConfig?.labelPosition || 'right')"
      :label-width="labelWidthStr"
      :size="schema?.formConfig?.size || 'default'"
      :disabled="disabled || schema?.formConfig?.disabled"
      class="dynamic-form-el"
    >
      <el-row :gutter="schema?.formConfig?.gutter ?? 20">
        <template
          v-for="(field, index) in schema?.fields || []"
          :key="field.id || index"
        >
          <!-- 1. 分割线与分区标题 -->
          <el-col
            v-if="field.type === 'divider'"
            :span="field.span || 24"
            class="field-col-divider"
          >
            <el-divider content-position="left">
              <span class="section-title">
                <el-icon
                  v-if="field.icon"
                  style="margin-right: 6px; vertical-align: middle;"
                ><component :is="field.icon" /></el-icon>
                {{ field.label }}
              </span>
            </el-divider>
          </el-col>

          <!-- 2. 动态明细子表 (SubTable) -->
          <el-col
            v-else-if="field.type === 'sub_table'"
            :span="field.span || 24"
            class="field-col-subtable"
          >
            <div class="subtable-wrapper">
              <div class="subtable-header">
                <span class="subtable-title">
                  <el-icon style="margin-right: 4px; color: #409eff;"><Tickets /></el-icon>
                  {{ field.label }}
                </span>
                <el-button
                  v-if="!readonly && !disabled"
                  type="primary"
                  size="small"
                  icon="Plus"
                  @click="addSubTableRow(field)"
                >
                  添加明细行
                </el-button>
              </div>

              <el-table
                :data="formData[field.field] || []"
                border
                stripe
                size="small"
                class="subtable-table"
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
                  :prop="col.field"
                  :label="col.title"
                  :min-width="col.width || '150px'"
                >
                  <template #header>
                    <span :class="{ 'required-col': col.required }">{{ col.title }}</span>
                  </template>
                  <template #default="{ row, $index }">
                    <template v-if="readonly">
                      <span>{{ row[col.field] ?? '-' }}</span>
                    </template>
                    <template v-else>
                      <!-- 子表行内控件渲染 -->
                      <el-input
                        v-if="col.type === 'input' || !col.type"
                        v-model="row[col.field]"
                        size="small"
                        :placeholder="'请输入' + col.title"
                      />
                      <el-input-number
                        v-else-if="col.type === 'number'"
                        v-model="row[col.field]"
                        size="small"
                        controls-position="right"
                        style="width: 100%"
                      />
                      <el-select
                        v-else-if="col.type === 'select'"
                        v-model="row[col.field]"
                        size="small"
                        style="width: 100%"
                        placeholder="请选择"
                      >
                        <el-option
                          v-for="opt in col.options || []"
                          :key="opt.value"
                          :label="opt.label"
                          :value="opt.value"
                        />
                      </el-select>
                      <el-date-picker
                        v-else-if="col.type === 'date'"
                        v-model="row[col.field]"
                        type="date"
                        size="small"
                        value-format="YYYY-MM-DD"
                        style="width: 100%"
                      />
                    </template>
                  </template>
                </el-table-column>

                <el-table-column
                  v-if="!readonly && !disabled"
                  label="操作"
                  width="80"
                  align="center"
                  fixed="right"
                >
                  <template #default="{ $index }">
                    <el-button
                      type="danger"
                      link
                      icon="Delete"
                      size="small"
                      @click="removeSubTableRow(field, $index)"
                    >
                      删除
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-col>

          <!-- 3. 常规表单控件渲染 -->
          <el-col
            v-else
            :key="field.id || field.field"
            :span="isMobile ? 24 : (field.span || 12)"
            class="field-col-item"
          >
            <el-form-item
              :label="field.label"
              :prop="field.field"
              :rules="getFieldRules(field)"
            >
              <!-- 1) 单行文本 -->
              <el-input
                v-if="field.type === 'input'"
                v-model="formData[field.field]"
                :placeholder="field.placeholder || '请输入' + field.label"
                :disabled="field.disabled || disabled"
                :readonly="readonly"
                :maxlength="field.maxlength"
                :show-word-limit="!!field.maxlength"
                clearable
              />

              <!-- 2) 多行文本 -->
              <el-input
                v-else-if="field.type === 'textarea'"
                v-model="formData[field.field]"
                type="textarea"
                :rows="field.rows || 3"
                :placeholder="field.placeholder || '请输入' + field.label"
                :disabled="field.disabled || disabled"
                :readonly="readonly"
                :maxlength="field.maxlength"
                :show-word-limit="!!field.maxlength"
              />

              <!-- 3) 数字输入框 -->
              <el-input-number
                v-else-if="field.type === 'number'"
                v-model="formData[field.field]"
                :min="field.min"
                :max="field.max"
                :step="field.step || 1"
                :precision="field.precision"
                :disabled="field.disabled || disabled"
                controls-position="right"
                style="width: 100%"
              />

              <!-- 4) 下拉选择 -->
              <el-select
                v-else-if="field.type === 'select'"
                v-model="formData[field.field]"
                :placeholder="field.placeholder || '请选择' + field.label"
                :disabled="field.disabled || disabled"
                :multiple="field.multiple"
                clearable
                style="width: 100%"
              >
                <el-option
                  v-for="opt in field.options || []"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>

              <!-- 5) 单选框组 -->
              <el-radio-group
                v-else-if="field.type === 'radio'"
                v-model="formData[field.field]"
                :disabled="field.disabled || disabled"
              >
                <el-radio
                  v-for="opt in field.options || []"
                  :key="opt.value"
                  :label="opt.value"
                >
                  {{ opt.label }}
                </el-radio>
              </el-radio-group>

              <!-- 6) 复选框组 -->
              <el-checkbox-group
                v-else-if="field.type === 'checkbox'"
                v-model="formData[field.field]"
                :disabled="field.disabled || disabled"
              >
                <el-checkbox
                  v-for="opt in field.options || []"
                  :key="opt.value"
                  :label="opt.value"
                >
                  {{ opt.label }}
                </el-checkbox>
              </el-checkbox-group>

              <!-- 7) 日期选择 -->
              <el-date-picker
                v-else-if="field.type === 'date_picker'"
                v-model="formData[field.field]"
                :type="field.dateType || 'date'"
                :format="field.format || 'YYYY-MM-DD'"
                :value-format="field.format || 'YYYY-MM-DD'"
                :placeholder="field.placeholder || '请选择日期'"
                :disabled="field.disabled || disabled"
                style="width: 100%"
              />

              <!-- 8) 时间选择 -->
              <el-time-picker
                v-else-if="field.type === 'time_picker'"
                v-model="formData[field.field]"
                :placeholder="field.placeholder || '请选择时间'"
                :disabled="field.disabled || disabled"
                style="width: 100%"
              />

              <!-- 9) 开关 -->
              <el-switch
                v-else-if="field.type === 'switch'"
                v-model="formData[field.field]"
                :disabled="field.disabled || disabled"
                :active-text="field.activeText"
                :inactive-text="field.inactiveText"
              />

              <!-- 10) 评分 / 滑块 / 颜色 -->
              <el-rate
                v-else-if="field.type === 'rate'"
                v-model="formData[field.field]"
                :disabled="field.disabled || disabled"
              />
              <el-slider
                v-else-if="field.type === 'slider'"
                v-model="formData[field.field]"
                :min="field.min || 0"
                :max="field.max || 100"
                :disabled="field.disabled || disabled"
              />
              <el-color-picker
                v-else-if="field.type === 'color_picker'"
                v-model="formData[field.field]"
                :disabled="field.disabled || disabled"
              />

              <!-- 11) 制造高级组件：数据字典选择器 -->
              <el-select
                v-else-if="field.type === 'dictionary_select'"
                v-model="formData[field.field]"
                :placeholder="field.placeholder || '请选择' + field.label"
                :disabled="field.disabled || disabled"
                clearable
                style="width: 100%"
                :loading="dictLoadingMap[field.dictCode]"
              >
                <el-option
                  v-for="opt in dictOptionsMap[field.dictCode] || field.options || []"
                  :key="opt.value"
                  :label="opt.label"
                  :value="opt.value"
                />
              </el-select>

              <!-- 12) 制造高级组件：员工选择器 -->
              <div
                v-else-if="field.type === 'user_select'"
                class="user-select-input-group"
              >
                <el-input
                  v-model="formData[field.field]"
                  :placeholder="field.placeholder || '点击右侧按钮选择员工'"
                  readonly
                  style="width: 100%"
                >
                  <template #append>
                    <el-button
                      icon="User"
                      @click="openUserSelect(field.field)"
                    >
                      选择员工
                    </el-button>
                  </template>
                </el-input>
              </div>

              <!-- 13) 制造高级组件：部门/组织架构选择器 -->
              <el-tree-select
                v-else-if="field.type === 'organize_select'"
                v-model="formData[field.field]"
                :data="deptTreeData"
                :props="{ label: 'name', value: 'name', children: 'children' }"
                check-strictly
                :placeholder="field.placeholder || '请选择所属部门'"
                :disabled="field.disabled || disabled"
                clearable
                style="width: 100%"
              />

              <!-- 14) 制造高级组件：PLM 物料选择器 -->
              <div
                v-else-if="field.type === 'material_select'"
                class="material-select-group"
              >
                <el-input
                  v-model="formData[field.field]"
                  :placeholder="field.placeholder || '请选择 PLM 物料/图号'"
                  readonly
                >
                  <template #append>
                    <el-button
                      icon="Box"
                      @click="openMaterialSelect(field.field)"
                    >
                      选物料
                    </el-button>
                  </template>
                </el-input>
              </div>

              <!-- 15) 制造高级组件：图纸/附件上传 -->
              <div
                v-else-if="field.type === 'file_upload'"
                class="file-upload-block"
              >
                <el-upload
                  action="#"
                  :auto-upload="false"
                  :on-change="(file) => handleFileChange(field.field, file)"
                  :accept="field.accept || '.pdf,.dwg,.step,.zip,.png,.jpg'"
                  :disabled="disabled || readonly"
                  multiple
                >
                  <el-button
                    type="primary"
                    plain
                    size="small"
                    icon="Upload"
                  >
                    选择图纸/附件
                  </el-button>
                  <template #tip>
                    <div class="el-upload__tip">
                      支持格式：{{ field.accept || '.pdf, .dwg, .step, .zip, .png, .jpg' }}
                    </div>
                  </template>
                </el-upload>
              </div>

              <!-- 默认兜底 -->
              <el-input
                v-else
                v-model="formData[field.field]"
                :placeholder="field.placeholder"
              />
            </el-form-item>
          </el-col>
        </template>
      </el-row>
    </el-form>

    <!-- 员工选择弹窗 -->
    <UserSelectDialog
      ref="userSelectDialogRef"
      v-model="userSelectVisible"
      :multiple="false"
      @confirm="handleUserSelectConfirm"
    />

    <!-- PLM 物料选择简易弹窗 -->
    <el-dialog
      v-model="materialSelectVisible"
      title="选择 PLM 物料档案"
      width="780px"
      append-to-body
    >
      <div style="margin-bottom: 12px; display: flex; gap: 8px;">
        <el-input
          v-model="materialSearchKey"
          placeholder="搜索物料编码 / 名称 / 图号"
          clearable
          style="width: 280px"
        />
        <el-button
          type="primary"
          icon="Search"
          @click="fetchMaterials"
        >
          查询
        </el-button>
      </div>
      <el-table
        :data="filteredMaterials"
        border
        stripe
        height="320"
        highlight-current-row
        @current-change="handleCurrentMaterialChange"
      >
        <el-table-column
          prop="code"
          label="物料编码"
          width="160"
        />
        <el-table-column
          prop="name"
          label="物料名称"
          min-width="180"
        />
        <el-table-column
          prop="drawing_no"
          label="图号"
          width="140"
        />
        <el-table-column
          prop="unit"
          label="单位"
          width="70"
          align="center"
        />
      </el-table>
      <template #footer>
        <el-button @click="materialSelectVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :disabled="!selectedMaterialRow"
          @click="confirmMaterialSelect"
        >
          确定选择
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'
import UserSelectDialog from '@/components/UserSelectDialog.vue'
import { useMobile } from '@/composables/useMobile'

const { isMobile } = useMobile()

const props = defineProps({
  schema: {
    type: Object,
    default: () => ({ formConfig: {}, fields: [] })
  },
  modelValue: {
    type: Object,
    default: () => ({})
  },
  readonly: {
    type: Boolean,
    default: false
  },
  disabled: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['update:modelValue', 'change'])

const formRef = ref<FormInstance>()
const formData = ref<Record<string, any>>({})

// 标签宽度计算
const labelWidthStr = computed(() => {
  if (isMobile.value) return 'auto'
  const width = props.schema?.formConfig?.labelWidth
  if (!width) return '120px'
  return typeof width === 'number' ? `${width}px` : width
})

// 字段校验规则
const formRules = computed<FormRules>(() => {
  const rules: FormRules = {}
  const fields = props.schema?.fields || []
  for (const field of fields) {
    if (!field.field) continue
    const fieldRuleList: any[] = []
    if (field.required) {
      fieldRuleList.push({
        required: true,
        message: `${field.label || field.field} 不能为空`,
        trigger: ['blur', 'change']
      })
    }
    if (field.regex) {
      try {
        const reg = new RegExp(field.regex)
        fieldRuleList.push({
          pattern: reg,
          message: field.regexMessage || `${field.label} 格式不正确`,
          trigger: ['blur', 'change']
        })
      } catch (e) {
        console.warn('Invalid regex:', field.regex)
      }
    }
    if (fieldRuleList.length > 0) {
      rules[field.field] = fieldRuleList
    }
  }
  return rules
})

const getFieldRules = (field: any) => {
  const list: any[] = []
  if (field.required) {
    list.push({
      required: true,
      message: `${field.label || field.field} 为必填项`,
      trigger: ['blur', 'change']
    })
  }
  return list
}

// 字典与外部数据缓存
const dictOptionsMap = ref<Record<string, any[]>>({})
const dictLoadingMap = ref<Record<string, boolean>>({})
const deptTreeData = ref<any[]>([])

// 员工选择
const userSelectVisible = ref(false)
const userSelectDialogRef = ref()
const currentUserSelectField = ref('')

const openUserSelect = (fieldName: string) => {
  currentUserSelectField.value = fieldName
  userSelectVisible.value = true
  userSelectDialogRef.value?.open()
}

const handleUserSelectConfirm = (selectedUsers: any[]) => {
  if (selectedUsers && selectedUsers.length > 0) {
    const names = selectedUsers.map((u: any) => u.name).join(', ')
    formData.value[currentUserSelectField.value] = names
  }
  userSelectVisible.value = false
}

// 物料选择
const materialSelectVisible = ref(false)
const currentMaterialSelectField = ref('')
const materialList = ref<any[]>([])
const materialSearchKey = ref('')
const selectedMaterialRow = ref<any>(null)

const fetchMaterials = async () => {
  try {
    const res: any = await api.get('/materials?size=50')
    materialList.value = res?.items || []
  } catch (e) {
    console.error('获取物料列表失败:', e)
  }
}

const filteredMaterials = computed(() => {
  if (!materialSearchKey.value) return materialList.value
  const kw = materialSearchKey.value.toLowerCase()
  return materialList.value.filter((m: any) => 
    (m.code && m.code.toLowerCase().includes(kw)) ||
    (m.name && m.name.toLowerCase().includes(kw)) ||
    (m.drawing_no && m.drawing_no.toLowerCase().includes(kw))
  )
})

const openMaterialSelect = (fieldName: string) => {
  currentMaterialSelectField.value = fieldName
  materialSelectVisible.value = true
  fetchMaterials()
}

const handleCurrentMaterialChange = (row: any) => {
  selectedMaterialRow.value = row
}

const confirmMaterialSelect = () => {
  if (selectedMaterialRow.value) {
    formData.value[currentMaterialSelectField.value] = `${selectedMaterialRow.value.name} (${selectedMaterialRow.value.code})`
  }
  materialSelectVisible.value = false
}

// 动态子表操作
const addSubTableRow = (field: any) => {
  if (!formData.value[field.field]) {
    formData.value[field.field] = []
  }
  const newRow: Record<string, any> = {}
  for (const col of field.columns || []) {
    newRow[col.field] = col.defaultValue !== undefined ? col.defaultValue : ''
  }
  formData.value[field.field].push(newRow)
}

const removeSubTableRow = (field: any, index: number) => {
  if (formData.value[field.field]) {
    formData.value[field.field].splice(index, 1)
  }
}

// 文件上传 Mock
const handleFileChange = (fieldName: string, file: any) => {
  if (!formData.value[fieldName]) {
    formData.value[fieldName] = []
  }
  if (Array.isArray(formData.value[fieldName])) {
    formData.value[fieldName].push(file.name)
  } else {
    formData.value[fieldName] = file.name
  }
}

// 加载部门架构树
const loadOrganizeTree = async () => {
  try {
    const res: any = await api.get('/organizes/tree')
    deptTreeData.value = res || []
  } catch (e) {
    console.error('加载部门树失败:', e)
  }
}

// 同步初始化表单默认值
const initFormData = () => {
  const initialData: Record<string, any> = { ...(props.modelValue || {}) }
  const fields = props.schema?.fields || []
  for (const field of fields) {
    if (!field.field) continue
    if (initialData[field.field] === undefined) {
      if (field.defaultValue !== undefined) {
        initialData[field.field] = JSON.parse(JSON.stringify(field.defaultValue))
      } else if (field.type === 'checkbox' || field.type === 'sub_table') {
        initialData[field.field] = []
      } else if (field.type === 'switch') {
        initialData[field.field] = false
      } else {
        initialData[field.field] = ''
      }
    }
  }
  formData.value = initialData
}

watch(
  () => props.modelValue,
  (val) => {
    if (val && Object.keys(val).length > 0) {
      if (JSON.stringify(val) !== JSON.stringify(formData.value)) {
        formData.value = { ...val }
      }
    }
  },
  { deep: true }
)

watch(
  () => props.schema,
  () => {
    initFormData()
  },
  { deep: true, immediate: true }
)

watch(
  formData,
  (val) => {
    emit('update:modelValue', val)
    emit('change', val)
  },
  { deep: true }
)

onMounted(() => {
  loadOrganizeTree()
})

// 暴露外部可调用方法
const validate = () => {
  return formRef.value?.validate()
}

const resetFields = () => {
  formRef.value?.resetFields()
  initFormData()
}

const getFormData = () => {
  return JSON.parse(JSON.stringify(formData.value))
}

defineExpose({
  validate,
  resetFields,
  getFormData,
  formRef
})
</script>

<style scoped>
.dynamic-form-renderer {
  width: 100%;
}

.field-col-divider {
  margin-top: 8px;
  margin-bottom: 4px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.subtable-wrapper {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
  margin-bottom: 16px;
}

.subtable-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.subtable-title {
  font-size: 13px;
  font-weight: 600;
  color: #475669;
  display: flex;
  align-items: center;
}

.required-col::before {
  content: '* ';
  color: #f56c6c;
}

.user-select-input-group,
.material-select-group {
  width: 100%;
}

.file-upload-block {
  width: 100%;
}

.el-upload__tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
