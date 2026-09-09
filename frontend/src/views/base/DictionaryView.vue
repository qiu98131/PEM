<template>
  <div class="dictionary-view-container">
    <!-- 顶部统计概览卡片 -->
    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-icon bg-blue">
          <el-icon><Notebook /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            字典分类与类型
          </div>
          <div class="stat-value">
            {{ totalTypes }} <span class="stat-unit">类</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-green">
          <el-icon><Collection /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            当前字典数据项
          </div>
          <div class="stat-value">
            {{ pagination.total }} <span class="stat-unit">条</span>
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-purple">
          <el-icon><Select /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            当前选定字典
          </div>
          <div class="stat-value selected-type-name">
            {{ selectedType ? selectedType.name : '全部字典项' }}
          </div>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-icon bg-orange">
          <el-icon><Connection /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-title">
            全系统复用状态
          </div>
          <div class="stat-value">
            在线动态注入
          </div>
        </div>
      </div>
    </div>

    <!-- 主体双栏区域 -->
    <div class="main-layout-body">
      <!-- 左侧：字典类型树 -->
      <div class="left-tree-panel">
        <div class="panel-header">
          <div class="panel-title">
            <el-icon><List /></el-icon>
            <span>字典分类体系</span>
          </div>
          <div class="panel-actions">
            <el-tooltip
              content="新建字典类型/分类"
              placement="top"
            >
              <el-button
                type="primary"
                link
                icon="Plus"
                @click="handleCreateType"
              />
            </el-tooltip>
            <el-tooltip
              content="刷新分类树"
              placement="top"
            >
              <el-button
                type="primary"
                link
                icon="Refresh"
                @click="fetchTypeTree"
              />
            </el-tooltip>
          </div>
        </div>

        <div class="tree-search-bar">
          <el-input
            v-model="treeFilterText"
            placeholder="搜索字典分类/名称/编码..."
            prefix-icon="Search"
            clearable
            size="default"
          />
        </div>

        <div
          v-loading="treeLoading"
          class="tree-content"
        >
          <el-tree
            ref="typeTreeRef"
            :data="typeTreeData"
            :props="treeProps"
            :filter-node-method="filterTreeNode"
            node-key="id"
            highlight-current
            default-expand-all
            :expand-on-click-node="false"
            @node-click="handleNodeClick"
          >
            <template #default="{ node, data }">
              <div
                class="custom-tree-node"
                :class="{ 'is-active': selectedType && selectedType.id === data.id }"
              >
                <span class="node-label">
                  <el-icon
                    v-if="data.parent_id === null"
                    class="node-icon"
                  ><FolderOpened /></el-icon>
                  <el-icon
                    v-else
                    class="node-icon"
                  ><Document /></el-icon>
                  <span class="text">{{ data.name }}</span>
                  <span class="node-code">({{ data.code }})</span>
                </span>
                <span
                  v-if="data.item_count > 0"
                  class="node-badge"
                >{{ data.item_count }}</span>
                <span
                  class="node-actions"
                  @click.stop
                >
                  <el-dropdown
                    trigger="click"
                    @command="(cmd: string) => handleTypeCommand(cmd, data)"
                  >
                    <el-icon class="more-icon"><MoreFilled /></el-icon>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item
                          command="create_sub"
                          icon="Plus"
                        >添加子分类/类型</el-dropdown-item>
                        <el-dropdown-item
                          command="edit"
                          icon="Edit"
                        >编辑字典类型</el-dropdown-item>
                        <el-dropdown-item
                          command="delete"
                          icon="Delete"
                          divided
                          class="danger-item"
                        >删除类型</el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </span>
              </div>
            </template>
          </el-tree>
        </div>
      </div>

      <!-- 右侧：字典数据项明细表格 -->
      <div class="right-table-panel">
        <div class="table-header-card">
          <div class="filter-row">
            <el-input
              v-model="queryParams.keyword"
              placeholder="搜索字典项名称(Label) / 存储值(Value)..."
              prefix-icon="Search"
              clearable
              style="width: 320px"
              @keyup.enter="handleSearch"
            />
            <el-select
              v-model="queryParams.status"
              placeholder="项状态"
              clearable
              style="width: 140px"
              @change="handleSearch"
            >
              <el-option
                label="全部状态"
                :value="undefined"
              />
              <el-option
                label="启用"
                :value="1"
              />
              <el-option
                label="停用"
                :value="0"
              />
            </el-select>
            <el-button
              type="primary"
              icon="Search"
              @click="handleSearch"
            >
              查询
            </el-button>
            <el-button
              icon="Refresh"
              @click="resetQuery"
            >
              重置
            </el-button>
          </div>

          <div class="action-row">
            <div
              v-if="selectedType"
              class="current-type-tag"
            >
              <span class="label">当前字典:</span>
              <el-tag
                type="primary"
                size="large"
                effect="plain"
              >
                <strong>{{ selectedType.name }}</strong>
                <span class="code-suffix">[{{ selectedType.code }}]</span>
              </el-tag>
              <el-button
                type="info"
                link
                size="small"
                @click="clearSelectedType"
              >
                查看全部项
              </el-button>
            </div>
            <div class="spacer" />
            <el-button
              type="primary"
              icon="Plus"
              @click="handleCreateData"
            >
              新增字典数据项
            </el-button>
          </div>
        </div>

        <!-- 数据表格 -->
        <div class="table-content-card">
          <el-table
            v-loading="tableLoading"
            :data="tableData"
            row-key="id"
            stripe
            border
            style="width: 100%"
          >
            <el-table-column
              prop="sort_order"
              label="排序"
              width="80"
              align="center"
            />
            <el-table-column
              prop="label"
              label="字典项名称 (Label)"
              min-width="160"
            >
              <template #default="{ row }">
                <span class="item-label">{{ row.label }}</span>
                <el-tag
                  v-if="row.is_default"
                  size="small"
                  type="success"
                  effect="dark"
                  class="default-badge"
                >
                  默认
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="value"
              label="字典项键值 (Value)"
              min-width="160"
            >
              <template #default="{ row }">
                <code class="item-value-code">{{ row.value }}</code>
              </template>
            </el-table-column>
            <el-table-column
              prop="type_name"
              label="所属字典类型"
              min-width="150"
            >
              <template #default="{ row }">
                <span class="text-secondary">{{ row.type_name || row.type_code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              label="Tag 样式预览"
              width="140"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.css_tag || 'primary'"
                  effect="light"
                >
                  {{ row.label }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="status"
              label="状态"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-switch
                  :model-value="row.status === 1"
                  active-color="#13ce66"
                  inactive-color="#ff4949"
                  @change="(val: boolean) => handleToggleDataStatus(row, val)"
                />
              </template>
            </el-table-column>
            <el-table-column
              prop="notes"
              label="备注说明"
              min-width="160"
              show-overflow-tooltip
            />
            <el-table-column
              label="操作"
              width="160"
              fixed="right"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  icon="Edit"
                  @click="handleEditData(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  icon="Delete"
                  @click="handleDeleteData(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <!-- 分页栏 -->
          <div class="pagination-footer">
            <el-pagination
              v-model:current-page="pagination.page"
              v-model:page-size="pagination.size"
              :total="pagination.total"
              :page-sizes="[10, 20, 50, 100]"
              layout="total, sizes, prev, pager, next, jumper"
              @size-change="fetchDataPage"
              @current-change="fetchDataPage"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- ==================== 字典分类/类型 弹窗 ==================== -->
    <el-dialog
      v-model="typeDialogVisible"
      :title="isEditType ? '编辑字典类型/分类' : '新建字典类型/分类'"
      width="560px"
      append-to-body
      destroy-on-close
    >
      <el-form
        ref="typeFormRef"
        :model="typeForm"
        :rules="typeFormRules"
        label-width="110px"
      >
        <el-form-item
          label="上级分类"
          prop="parent_id"
        >
          <el-tree-select
            v-model="typeForm.parent_id"
            :data="typeTreeData"
            :props="treeProps"
            node-key="id"
            placeholder="根目录 (不选则为一级分类)"
            check-strictly
            clearable
            style="width: 100%"
          />
        </el-form-item>
        <el-form-item
          label="类型名称"
          prop="name"
        >
          <el-input
            v-model="typeForm.name"
            placeholder="如：物料来源类型、计量单位"
          />
        </el-form-item>
        <el-form-item
          label="唯一编码"
          prop="code"
        >
          <el-input
            v-model="typeForm.code"
            placeholder="如：plm_material_type, sys_unit"
            :disabled="isEditType && isSystemCode(typeForm.code)"
          />
          <div class="form-tip">
            建议使用全小写下划线命名，业务前端将通过该编码调取选项。
          </div>
        </el-form-item>
        <el-form-item
          label="层级模式"
          prop="is_tree"
        >
          <el-radio-group v-model="typeForm.is_tree">
            <el-radio :label="false">
              普通平铺字典
            </el-radio>
            <el-radio :label="true">
              树形多级字典
            </el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item
          label="排序序号"
          prop="sort_order"
        >
          <el-input-number
            v-model="typeForm.sort_order"
            :min="0"
            :max="9999"
          />
        </el-form-item>
        <el-form-item
          label="启用状态"
          prop="status"
        >
          <el-switch
            v-model="typeForm.status"
            :active-value="1"
            :inactive-value="0"
          />
        </el-form-item>
        <el-form-item
          label="备注说明"
          prop="notes"
        >
          <el-input
            v-model="typeForm.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入该字典在业务系统中的用途说明..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="typeDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingType"
          @click="submitTypeForm"
        >
          确认保存
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 字典数据项 弹窗 ==================== -->
    <el-dialog
      v-model="dataDialogVisible"
      :title="isEditData ? '编辑字典数据项' : '新建字典数据项'"
      width="580px"
      append-to-body
      destroy-on-close
    >
      <el-form
        ref="dataFormRef"
        :model="dataForm"
        :rules="dataFormRules"
        label-width="120px"
      >
        <el-form-item
          label="所属字典类型"
          prop="type_id"
        >
          <el-select
            v-model="dataForm.type_id"
            placeholder="请选择字典分类/类型"
            style="width: 100%"
            filterable
          >
            <el-option
              v-for="item in flatTypeList"
              :key="item.id"
              :label="`${item.name} (${item.code})`"
              :value="item.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item
          label="字典项文本"
          prop="label"
        >
          <el-input
            v-model="dataForm.label"
            placeholder="页面呈现名称，如：原材料、合格、特急"
          />
        </el-form-item>
        <el-form-item
          label="字典项键值"
          prop="value"
        >
          <el-input
            v-model="dataForm.value"
            placeholder="后台实际存储值，如：RAW_MATERIAL, PASS"
          />
        </el-form-item>
        <el-form-item
          label="Tag 标签样式"
          prop="css_tag"
        >
          <el-select
            v-model="dataForm.css_tag"
            placeholder="选择颜色"
            style="width: 100%"
          >
            <el-option
              label="默认蓝色 (primary)"
              value="primary"
            >
              <el-tag type="primary">
                primary
              </el-tag>
            </el-option>
            <el-option
              label="成功绿色 (success)"
              value="success"
            >
              <el-tag type="success">
                success
              </el-tag>
            </el-option>
            <el-option
              label="警告黄色 (warning)"
              value="warning"
            >
              <el-tag type="warning">
                warning
              </el-tag>
            </el-option>
            <el-option
              label="危险红色 (danger)"
              value="danger"
            >
              <el-tag type="danger">
                danger
              </el-tag>
            </el-option>
            <el-option
              label="中性灰色 (info)"
              value="info"
            >
              <el-tag type="info">
                info
              </el-tag>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item
          label="默认选中项"
          prop="is_default"
        >
          <el-switch v-model="dataForm.is_default" />
          <span
            class="form-tip-inline"
            style="margin-left: 10px; color: #909399; font-size: 13px;"
          >若开启，下拉框加载时自动作为默认选项</span>
        </el-form-item>
        <el-form-item
          label="排序序号"
          prop="sort_order"
        >
          <el-input-number
            v-model="dataForm.sort_order"
            :min="0"
            :max="9999"
          />
        </el-form-item>
        <el-form-item
          label="启用状态"
          prop="status"
        >
          <el-switch
            v-model="dataForm.status"
            :active-value="1"
            :inactive-value="0"
          />
        </el-form-item>
        <el-form-item
          label="备注说明"
          prop="notes"
        >
          <el-input
            v-model="dataForm.notes"
            type="textarea"
            :rows="3"
            placeholder="请输入字典项说明..."
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dataDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingData"
          @click="submitDataForm"
        >
          确认保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import api from '@/api'

// ==================== 状态定义 ====================
const treeLoading = ref(false)
const tableLoading = ref(false)
const savingType = ref(false)
const savingData = ref(false)

const treeFilterText = ref('')
const typeTreeRef = ref<any>(null)
const typeTreeData = ref<any[]>([])
const selectedType = ref<any>(null)

const tableData = ref<any[]>([])
const queryParams = reactive({
  keyword: '',
  status: undefined as number | undefined
})

const pagination = reactive({
  page: 1,
  size: 20,
  total: 0
})

const treeProps = {
  children: 'children',
  label: 'name'
}

// 统计总类型数
const totalTypes = computed(() => {
  let count = 0
  const traverse = (nodes: any[]) => {
    for (const n of nodes) {
      count++
      if (n.children && n.children.length > 0) traverse(n.children)
    }
  }
  traverse(typeTreeData.value)
  return count
})

// 平铺字典类型列表（供下拉选择所属类型）
const flatTypeList = computed(() => {
  const list: any[] = []
  const traverse = (nodes: any[]) => {
    for (const n of nodes) {
      list.push(n)
      if (n.children && n.children.length > 0) traverse(n.children)
    }
  }
  traverse(typeTreeData.value)
  return list
})

// ==================== 字典类型弹窗 ====================
const typeDialogVisible = ref(false)
const isEditType = ref(false)
const typeFormRef = ref<FormInstance>()
const typeForm = reactive({
  id: 0,
  parent_id: null as number | null,
  name: '',
  code: '',
  is_tree: false,
  sort_order: 0,
  status: 1,
  notes: ''
})

const typeFormRules: FormRules = {
  name: [{ required: true, message: '请输入字典类型名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入字典类型唯一编码', trigger: 'blur' }]
}

// ==================== 字典数据项弹窗 ====================
const dataDialogVisible = ref(false)
const isEditData = ref(false)
const dataFormRef = ref<FormInstance>()
const dataForm = reactive({
  id: 0,
  type_id: null as number | null,
  label: '',
  value: '',
  css_tag: 'primary',
  sort_order: 0,
  status: 1,
  is_default: false,
  notes: ''
})

const dataFormRules: FormRules = {
  type_id: [{ required: true, message: '请选择所属字典类型', trigger: 'change' }],
  label: [{ required: true, message: '请输入字典项文本', trigger: 'blur' }],
  value: [{ required: true, message: '请输入字典项键值', trigger: 'blur' }]
}

const isSystemCode = (code: string) => {
  return ['sys_gender', 'org_category', 'position_category', 'plm_material_type', 'sys_unit'].includes(code)
}

// ==================== 数据交互 ====================
watch(treeFilterText, (val) => {
  typeTreeRef.value?.filter(val)
})

const filterTreeNode = (value: string, data: any) => {
  if (!value) return true
  const v = value.toLowerCase()
  return (data.name && data.name.toLowerCase().includes(v)) || (data.code && data.code.toLowerCase().includes(v))
}

const fetchTypeTree = async () => {
  treeLoading.value = true
  try {
    const res = await api.get('/dictionaries/types/tree')
    typeTreeData.value = res || []
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取字典分类失败')
  } finally {
    treeLoading.value = false
  }
}

const fetchDataPage = async () => {
  tableLoading.value = true
  try {
    const params: any = {
      page: pagination.page,
      size: pagination.size
    }
    if (selectedType.value) {
      params.type_id = selectedType.value.id
    }
    if (queryParams.keyword) {
      params.keyword = queryParams.keyword.trim()
    }
    if (queryParams.status !== undefined) {
      params.status = queryParams.status
    }

    const res = await api.get('/dictionaries/data', { params })
    tableData.value = res.items || []
    pagination.total = res.total || 0
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '获取字典项明细失败')
  } finally {
    tableLoading.value = false
  }
}

const handleNodeClick = (node: any) => {
  selectedType.value = node
  pagination.page = 1
  fetchDataPage()
}

const clearSelectedType = () => {
  selectedType.value = null
  pagination.page = 1
  fetchDataPage()
}

const handleSearch = () => {
  pagination.page = 1
  fetchDataPage()
}

const resetQuery = () => {
  queryParams.keyword = ''
  queryParams.status = undefined
  pagination.page = 1
  fetchDataPage()
}

// ==================== 字典类型 CRUD ====================
const handleCreateType = () => {
  isEditType.value = false
  typeForm.id = 0
  typeForm.parent_id = selectedType.value ? selectedType.value.id : null
  typeForm.name = ''
  typeForm.code = ''
  typeForm.is_tree = false
  typeForm.sort_order = 0
  typeForm.status = 1
  typeForm.notes = ''
  typeDialogVisible.value = true
}

const handleTypeCommand = (cmd: string, data: any) => {
  if (cmd === 'create_sub') {
    isEditType.value = false
    typeForm.id = 0
    typeForm.parent_id = data.id
    typeForm.name = ''
    typeForm.code = ''
    typeForm.is_tree = false
    typeForm.sort_order = 0
    typeForm.status = 1
    typeForm.notes = ''
    typeDialogVisible.value = true
  } else if (cmd === 'edit') {
    isEditType.value = true
    typeForm.id = data.id
    typeForm.parent_id = data.parent_id
    typeForm.name = data.name
    typeForm.code = data.code
    typeForm.is_tree = data.is_tree
    typeForm.sort_order = data.sort_order
    typeForm.status = data.status
    typeForm.notes = data.notes || ''
    typeDialogVisible.value = true
  } else if (cmd === 'delete') {
    handleDeleteType(data)
  }
}

const submitTypeForm = async () => {
  typeFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    savingType.value = true
    try {
      if (isEditType.value) {
        await api.put(`/dictionaries/types/${typeForm.id}`, typeForm)
        ElMessage.success('字典类型修改成功！')
      } else {
        await api.post('/dictionaries/types', typeForm)
        ElMessage.success('字典类型创建成功！')
      }
      typeDialogVisible.value = false
      await fetchTypeTree()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || e.message || '操作失败')
    } finally {
      savingType.value = false
    }
  })
}

const handleDeleteType = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除字典类型 [${row.name}] 吗？删除后下属数据项也将被清理。`, '删除确认', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消'
    })
    await api.delete(`/dictionaries/types/${row.id}`)
    ElMessage.success('字典类型已删除')
    if (selectedType.value && selectedType.value.id === row.id) {
      selectedType.value = null
    }
    await fetchTypeTree()
    fetchDataPage()
  } catch (e) {
    // Cancelled
  }
}

// ==================== 字典项 CRUD ====================
const handleCreateData = () => {
  isEditData.value = false
  dataForm.id = 0
  dataForm.type_id = selectedType.value ? selectedType.value.id : (flatTypeList.value[0]?.id || null)
  dataForm.label = ''
  dataForm.value = ''
  dataForm.css_tag = 'primary'
  dataForm.sort_order = tableData.value.length + 1
  dataForm.status = 1
  dataForm.is_default = false
  dataForm.notes = ''
  dataDialogVisible.value = true
}

const handleEditData = (row: any) => {
  isEditData.value = true
  dataForm.id = row.id
  dataForm.type_id = row.type_id
  dataForm.label = row.label
  dataForm.value = row.value
  dataForm.css_tag = row.css_tag || 'primary'
  dataForm.sort_order = row.sort_order
  dataForm.status = row.status
  dataForm.is_default = Boolean(row.is_default)
  dataForm.notes = row.notes || ''
  dataDialogVisible.value = true
}

const submitDataForm = async () => {
  dataFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    savingData.value = true
    try {
      if (isEditData.value) {
        await api.put(`/dictionaries/data/${dataForm.id}`, dataForm)
        ElMessage.success('字典数据项更新成功！')
      } else {
        await api.post('/dictionaries/data', dataForm)
        ElMessage.success('字典数据项创建成功！')
      }
      dataDialogVisible.value = false
      fetchDataPage()
      fetchTypeTree()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || e.message || '操作失败')
    } finally {
      savingData.value = false
    }
  })
}

const handleToggleDataStatus = async (row: any, val: boolean) => {
  try {
    const statusVal = val ? 1 : 0
    await api.put(`/dictionaries/data/${row.id}`, { status: statusVal })
    row.status = statusVal
    ElMessage.success(`字典项 [${row.label}] 已${val ? '启用' : '停用'}`)
  } catch (e: any) {
    ElMessage.error('状态切换失败')
  }
}

const handleDeleteData = async (row: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除字典数据项 [${row.label}] 吗？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消'
    })
    await api.delete(`/dictionaries/data/${row.id}`)
    ElMessage.success('字典数据项已删除')
    fetchDataPage()
    fetchTypeTree()
  } catch (e) {
    // Cancelled
  }
}

onMounted(() => {
  fetchTypeTree()
  fetchDataPage()
})
</script>

<style scoped>
.dictionary-view-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  height: 100%;
}

/* 顶部指标卡片 */
.stats-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
}

.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  border: 1px solid #ebeef5;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  color: #fff;
}

.bg-blue { background: linear-gradient(135deg, #1890ff, #36cfc9); }
.bg-green { background: linear-gradient(135deg, #52c41a, #95de64); }
.bg-purple { background: linear-gradient(135deg, #722ed1, #b37feb); }
.bg-orange { background: linear-gradient(135deg, #fa8c16, #ffd666); }

.stat-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.stat-title {
  font-size: 13px;
  color: #8c8c8c;
}

.stat-value {
  font-size: 22px;
  font-weight: 700;
  color: #262626;
}

.stat-unit {
  font-size: 13px;
  font-weight: normal;
  color: #8c8c8c;
  margin-left: 4px;
}

.selected-type-name {
  font-size: 16px;
  color: #1890ff;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  max-width: 180px;
}

/* 主体双栏布局 */
.main-layout-body {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 16px;
  flex: 1;
  min-height: 600px;
}

/* 左侧树面板 */
.left-tree-panel {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.panel-header {
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.panel-title {
  font-size: 15px;
  font-weight: 600;
  color: #262626;
  display: flex;
  align-items: center;
  gap: 8px;
}

.panel-actions {
  display: flex;
  gap: 6px;
}

.tree-search-bar {
  padding: 12px 14px;
  border-bottom: 1px solid #f5f5f5;
}

.tree-content {
  flex: 1;
  padding: 8px 10px;
  overflow-y: auto;
}

.custom-tree-node {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  padding-right: 8px;
}

.node-label {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-icon {
  font-size: 14px;
  color: #1890ff;
}

.node-code {
  font-size: 12px;
  color: #8c8c8c;
}

.node-badge {
  background: #f0f5ff;
  color: #2f54eb;
  padding: 1px 6px;
  border-radius: 10px;
  font-size: 11px;
  margin-right: 4px;
}

.node-actions .more-icon {
  color: #bfbfbf;
  cursor: pointer;
}

.node-actions .more-icon:hover {
  color: #1890ff;
}

.danger-item {
  color: #ff4d4f;
}

/* 右侧表格面板 */
.right-table-panel {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.table-header-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.filter-row {
  display: flex;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
}

.action-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-top: 1px dashed #f0f0f0;
  padding-top: 12px;
}

.current-type-tag {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}

.code-suffix {
  margin-left: 6px;
  font-size: 12px;
  color: #595959;
}

.spacer {
  flex: 1;
}

.table-content-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  padding: 16px;
  flex: 1;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
}

.item-label {
  font-weight: 500;
  color: #262626;
}

.item-value-code {
  background: #f5f5f5;
  padding: 2px 6px;
  border-radius: 4px;
  font-family: monospace;
  font-size: 12px;
  color: #d4380d;
}

.default-badge {
  margin-left: 6px;
}

.text-secondary {
  color: #8c8c8c;
  font-size: 13px;
}

.pagination-footer {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.form-tip {
  font-size: 12px;
  color: #8c8c8c;
  line-height: 1.4;
  margin-top: 4px;
}
</style>
