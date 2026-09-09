<template>
  <div class="role-permission-page">
    <!-- 顶部指标看板 -->
    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-icon role-bg">
          <el-icon><Lock /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            系统角色总数
          </div>
          <div class="stat-val">
            {{ rolesList.length }} <span class="stat-sub">个</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon perm-bg">
          <el-icon><Key /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            系统权限资源点
          </div>
          <div class="stat-val">
            {{ totalPermPoints }} <span class="stat-sub">项(含按钮)</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon member-bg">
          <el-icon><User /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            当前角色关联成员
          </div>
          <div class="stat-val">
            {{ currentRoleDetail?.user_count || 0 }} <span class="stat-sub">人</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon scope-bg">
          <el-icon><Compass /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            当前角色数据范围
          </div>
          <div class="stat-val scope-text">
            {{ getDataScopeLabel(currentRoleDetail?.data_scope) }}
          </div>
        </div>
      </div>
    </div>

    <!-- 主体 JNPF 经典双栏布局 -->
    <div class="main-split-container">
      <!-- 左侧：角色列表导航 -->
      <div class="role-aside">
        <div class="aside-header">
          <div class="aside-title">
            <el-icon><Avatar /></el-icon>
            <span>系统角色列表</span>
          </div>
          <div class="aside-actions">
            <el-tooltip
              content="新增角色"
              placement="top"
            >
              <el-button
                type="primary"
                link
                size="small"
                @click="handleCreateRole"
              >
                <el-icon><Plus /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip
              content="刷新角色"
              placement="top"
            >
              <el-button
                type="primary"
                link
                size="small"
                @click="fetchRoles"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <div class="aside-search">
          <el-input
            v-model="searchRoleText"
            placeholder="搜索角色名称 / 编码"
            prefix-icon="Search"
            clearable
            size="small"
          />
        </div>

        <div class="role-list-scroll">
          <el-scrollbar>
            <div class="role-list">
              <div
                v-for="r in filteredRoles"
                :key="r.id"
                class="role-item-card"
                :class="{ 'active': currentRoleId === r.id }"
                @click="selectRole(r)"
              >
                <div class="role-item-main">
                  <div class="role-name-row">
                    <span class="role-name">{{ r.name }}</span>
                    <el-tag
                      :type="getRoleCategoryTag(r.category)"
                      size="small"
                      effect="plain"
                    >
                      {{ r.category || '全局角色' }}
                    </el-tag>
                  </div>
                  <div class="role-code-row">
                    <span class="role-code">{{ r.code }}</span>
                    <span class="role-user-badge">
                      <el-icon><User /></el-icon> {{ r.user_count || 0 }}人
                    </span>
                  </div>
                </div>

                <div
                  class="role-item-tools"
                  @click.stop
                >
                  <el-dropdown
                    trigger="click"
                    @command="(cmd: string) => handleRoleCommand(cmd, r)"
                  >
                    <el-button
                      link
                      size="small"
                      class="more-btn"
                    >
                      <el-icon><MoreFilled /></el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item command="edit">
                          <el-icon><Edit /></el-icon>编辑角色
                        </el-dropdown-item>
                        <el-dropdown-item
                          command="delete"
                          style="color: #f56c6c;"
                        >
                          <el-icon><Delete /></el-icon>删除角色
                        </el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </div>
              </div>
            </div>
          </el-scrollbar>
        </div>
      </div>

      <!-- 右侧：多功能业务选项卡 Tabs -->
      <div class="tabs-main">
        <el-tabs
          v-model="activeTab"
          class="jnpf-tabs"
        >
          <!-- Tab 1: 菜单与操作权限配置 -->
          <el-tab-pane
            label="🛡️ 菜单与操作权限配置"
            name="permissions"
          >
            <div class="tab-action-bar">
              <div class="current-role-badge">
                正在为角色 <b style="color: #1890ff;">{{ currentRoleDetail?.name }} ({{ currentRoleDetail?.code }})</b> 配置权限
              </div>
              <div class="btn-group">
                <el-button
                  size="small"
                  @click="expandAllPerms(true)"
                >
                  展开全部
                </el-button>
                <el-button
                  size="small"
                  @click="expandAllPerms(false)"
                >
                  折叠全部
                </el-button>
                <el-button
                  size="small"
                  @click="checkAllPerms(true)"
                >
                  全选
                </el-button>
                <el-button
                  size="small"
                  @click="checkAllPerms(false)"
                >
                  清空
                </el-button>
                <el-button
                  type="primary"
                  size="small"
                  :loading="savingPerms"
                  @click="saveRolePermissions"
                >
                  <el-icon><Check /></el-icon> 保存权限配置
                </el-button>
              </div>
            </div>

            <div class="perm-tree-container">
              <el-scrollbar>
                <el-tree
                  ref="permTreeRef"
                  :data="permTreeData"
                  show-checkbox
                  node-key="id"
                  default-expand-all
                  :props="{ label: 'name', children: 'children' }"
                  class="jnpf-perm-tree"
                >
                  <template #default="{ data }">
                    <div class="perm-node">
                      <div class="node-type-icon">
                        <el-tag
                          v-if="data.type === 'DIR'"
                          size="small"
                          type="warning"
                          effect="dark"
                        >
                          目录
                        </el-tag>
                        <el-tag
                          v-else-if="data.type === 'MENU'"
                          size="small"
                          type="primary"
                          effect="dark"
                        >
                          菜单
                        </el-tag>
                        <el-tag
                          v-else
                          size="small"
                          type="success"
                          effect="plain"
                        >
                          按钮
                        </el-tag>
                      </div>
                      <span class="perm-name">{{ data.name }}</span>
                      <span class="perm-code">[{{ data.code }}]</span>
                      <span
                        v-if="data.path"
                        class="perm-path"
                      >路径: {{ data.path }}</span>
                    </div>
                  </template>
                </el-tree>
              </el-scrollbar>
            </div>
          </el-tab-pane>

          <!-- Tab 2: 角色成员管理 -->
          <el-tab-pane
            label="👥 角色成员分配"
            name="members"
          >
            <div class="tab-action-bar">
              <div class="filter-box">
                <el-input
                  v-model="memberKeyword"
                  placeholder="搜索成员姓名 / 工号 / 手机"
                  prefix-icon="Search"
                  clearable
                  style="width: 260px;"
                  @keyup.enter="fetchRoleMembers"
                  @clear="fetchRoleMembers"
                />
                <el-button
                  type="primary"
                  size="small"
                  @click="fetchRoleMembers"
                >
                  <el-icon><Search /></el-icon> 查询
                </el-button>
              </div>
              <div class="btn-group">
                <el-button
                  type="primary"
                  size="small"
                  @click="openUserSelect"
                >
                  <el-icon><Plus /></el-icon> 添加角色成员
                </el-button>
                <el-button
                  size="small"
                  @click="fetchRoleMembers"
                >
                  <el-icon><Refresh /></el-icon> 刷新
                </el-button>
              </div>
            </div>

            <el-table
              v-loading="loadingMembers"
              :data="membersList"
              border
              stripe
              style="width: 100%;"
            >
              <el-table-column
                prop="name"
                label="姓名"
                width="140"
              >
                <template #default="{ row }">
                  <span style="font-weight: 600;">{{ row.name }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="username"
                label="工号 / 登录名"
                width="160"
              />
              <el-table-column
                prop="organize_name"
                label="所属部门"
                min-width="160"
              />
              <el-table-column
                prop="position_name"
                label="岗位"
                width="140"
              />
              <el-table-column
                prop="mobile"
                label="手机号码"
                width="140"
              />
              <el-table-column
                label="钉钉绑定"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag
                    v-if="row.dingtalk_userid"
                    type="success"
                    size="small"
                  >
                    已绑定
                  </el-tag>
                  <span
                    v-else
                    style="color: #c0c4cc; font-size: 12px;"
                  >-</span>
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="handleRemoveMember(row)"
                  >
                    <el-icon><Delete /></el-icon> 移除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <div class="pagination-bar">
              <el-pagination
                v-model:current-page="memberPage"
                v-model:page-size="memberSize"
                :page-sizes="[10, 20, 50]"
                layout="total, prev, pager, next"
                :total="memberTotal"
                @size-change="fetchRoleMembers"
                @current-change="fetchRoleMembers"
              />
            </div>
          </el-tab-pane>

          <!-- Tab 3: 数据权限范围配置 -->
          <el-tab-pane
            label="📊 数据权限范围"
            name="data_scope"
          >
            <div class="data-scope-container">
              <el-alert
                title="数据权限控制该角色员工在查看工单、物料、检测记录等业务单据时的可见数据范围。"
                type="info"
                show-icon
                :closable="false"
                style="margin-bottom: 20px;"
              />

              <el-form
                label-width="140px"
                style="max-width: 700px;"
              >
                <el-form-item label="数据范围规则">
                  <el-radio-group
                    v-model="dataScopeForm.data_scope"
                    class="scope-radio-group"
                  >
                    <el-radio label="ALL">
                      <b>全部数据权限</b>
                      <span class="radio-desc">（可查看全公司/全厂所有部门的全部单据与报表）</span>
                    </el-radio>
                    <el-radio label="DEPT_AND_CHILD">
                      <b>本部门及下属子部门</b>
                      <span class="radio-desc">（适用于部门总监、车间主任等管理职级）</span>
                    </el-radio>
                    <el-radio label="DEPT">
                      <b>仅本部门数据权限</b>
                      <span class="radio-desc">（仅可查看登录人员所在所属直属部门的数据）</span>
                    </el-radio>
                    <el-radio label="SELF">
                      <b>仅本人数据权限</b>
                      <span class="radio-desc">（仅能查看并操作本人创建、指派或报工的单据）</span>
                    </el-radio>
                    <el-radio label="CUSTOM">
                      <b>自定义部门权限</b>
                      <span class="radio-desc">（手动勾选指定可见的部门或车间范围）</span>
                    </el-radio>
                  </el-radio-group>
                </el-form-item>

                <!-- 自定义部门架构树勾选 -->
                <el-form-item
                  v-if="dataScopeForm.data_scope === 'CUSTOM'"
                  label="选择可见部门"
                >
                  <div class="custom-dept-tree-box">
                    <el-scrollbar>
                      <el-tree
                        ref="deptTreeRef"
                        :data="orgTreeData"
                        show-checkbox
                        node-key="id"
                        default-expand-all
                        :props="{ label: 'name', children: 'children' }"
                      />
                    </el-scrollbar>
                  </div>
                </el-form-item>

                <el-form-item>
                  <el-button
                    type="primary"
                    :loading="savingScope"
                    @click="saveDataScope"
                  >
                    <el-icon><Check /></el-icon> 保存数据权限配置
                  </el-button>
                </el-form-item>
              </el-form>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- 弹窗 1: 新增/编辑角色 Dialog -->
    <el-dialog
      v-model="roleDialogVisible"
      :title="isEditRole ? '编辑系统角色' : '新增系统角色'"
      width="500px"
    >
      <el-form
        ref="roleFormRef"
        :model="roleForm"
        label-width="100px"
        :rules="roleFormRules"
      >
        <el-form-item
          label="角色名称"
          prop="name"
        >
          <el-input
            v-model="roleForm.name"
            placeholder="如 研发总工程师"
          />
        </el-form-item>

        <el-form-item
          label="角色代码"
          prop="code"
        >
          <el-input
            v-model="roleForm.code"
            :disabled="isEditRole"
            placeholder="如 ENGINEER_LEAD"
          />
        </el-form-item>

        <el-form-item label="角色分类">
          <el-select
            v-model="roleForm.category"
            style="width: 100%;"
          >
            <el-option
              label="全局角色"
              value="全局角色"
            />
            <el-option
              label="业务角色"
              value="业务角色"
            />
            <el-option
              label="工位角色"
              value="工位角色"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="排序号">
          <el-input-number
            v-model="roleForm.sort_order"
            :min="0"
            :max="999"
          />
        </el-form-item>

        <el-form-item label="角色描述">
          <el-input
            v-model="roleForm.description"
            type="textarea"
            :rows="3"
            placeholder="描述该角色的职能与权限说明"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="roleDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingRole"
          @click="submitRoleForm"
        >
          确定保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 2: 企业员工穿透选择器 -->
    <UserSelectDialog
      ref="userSelectDialogRef"
      :multiple="true"
      @confirm="handleUsersSelected"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'
import UserSelectDialog from '@/components/UserSelectDialog.vue'

// 活跃 Tab
const activeTab = ref('permissions')

// 角色列表
const rolesList = ref<any[]>([])
const searchRoleText = ref('')
const currentRoleId = ref<number | null>(null)
const currentRoleDetail = ref<any>(null)

// 权限树
const permTreeData = ref<any[]>([])
const permTreeRef = ref()
const totalPermPoints = ref(0)
const savingPerms = ref(false)

// 成员管理
const membersList = ref<any[]>([])
const loadingMembers = ref(false)
const memberKeyword = ref('')
const memberPage = ref(1)
const memberSize = ref(10)
const memberTotal = ref(0)
const userSelectDialogRef = ref()

// 数据权限范围
const dataScopeForm = reactive({
  data_scope: 'ALL',
  dept_ids: [] as number[]
})
const orgTreeData = ref<any[]>([])
const deptTreeRef = ref()
const savingScope = ref(false)

// 角色表单
const roleDialogVisible = ref(false)
const isEditRole = ref(false)
const savingRole = ref(false)
const roleFormRef = ref()
const roleForm = reactive({
  id: 0,
  name: '',
  code: '',
  category: '全局角色',
  sort_order: 0,
  description: ''
})
const roleFormRules = {
  name: [{ required: true, message: '请输入角色名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入角色代码', trigger: 'blur' }]
}

// 过滤角色
const filteredRoles = computed(() => {
  if (!searchRoleText.value.trim()) return rolesList.value
  const kw = searchRoleText.value.trim().toLowerCase()
  return rolesList.value.filter(r => r.name.toLowerCase().includes(kw) || r.code.toLowerCase().includes(kw))
})

// ==================== 数据获取 ====================
const fetchRoles = async () => {
  try {
    const res = await api.get('/organizes/roles/list')
    rolesList.value = res || []
    if (rolesList.value.length > 0 && !currentRoleId.value) {
      selectRole(rolesList.value[0])
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchPermTree = async () => {
  try {
    const res = await api.get('/permissions/tree')
    permTreeData.value = res || []
    // 计算总权限点
    let count = 0
    const calcCount = (nodes: any[]) => {
      nodes.forEach(n => {
        count++
        if (n.children && n.children.length > 0) calcCount(n.children)
      })
    }
    calcCount(permTreeData.value)
    totalPermPoints.value = count
  } catch (e) {
    console.error(e)
  }
}

const fetchOrgTree = async () => {
  try {
    const res = await api.get('/organizes/tree')
    orgTreeData.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const selectRole = async (r: any) => {
  currentRoleId.value = r.id
  await fetchRoleDetail(r.id)
  if (activeTab.value === 'members') {
    fetchRoleMembers()
  }
}

const fetchRoleDetail = async (roleId: number) => {
  try {
    const res = await api.get(`/permissions/role/${roleId}`)
    currentRoleDetail.value = res
    dataScopeForm.data_scope = res.data_scope || 'ALL'
    dataScopeForm.dept_ids = res.dept_ids || []

    // 树反显已分配权限
    await nextTick()
    if (permTreeRef.value) {
      permTreeRef.value.setCheckedKeys(res.permission_ids || [])
    }
    if (deptTreeRef.value && dataScopeForm.data_scope === 'CUSTOM') {
      deptTreeRef.value.setCheckedKeys(res.dept_ids || [])
    }
  } catch (e) {
    console.error(e)
  }
}

const fetchRoleMembers = async () => {
  if (!currentRoleId.value) return
  loadingMembers.value = true
  try {
    const res = await api.get(`/permissions/role/${currentRoleId.value}/members`, {
      params: {
        page: memberPage.value,
        size: memberSize.value,
        keyword: memberKeyword.value.trim() || undefined
      }
    })
    membersList.value = res.items || []
    memberTotal.value = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loadingMembers.value = false
  }
}

// ==================== 权限操作 ====================
const saveRolePermissions = async () => {
  if (!currentRoleId.value) return
  savingPerms.value = true
  try {
    // 获取包含半选父节点和全选子节点的全部 ID
    const checkedKeys = permTreeRef.value.getCheckedKeys()
    const halfCheckedKeys = permTreeRef.value.getHalfCheckedKeys()
    const allKeys = [...checkedKeys, ...halfCheckedKeys]

    await api.post(`/permissions/role/${currentRoleId.value}/authorize`, {
      permission_ids: allKeys
    })
    ElMessage.success('角色权限配置已成功保存！')
    fetchRoleDetail(currentRoleId.value)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存权限失败')
  } finally {
    savingPerms.value = false
  }
}

const expandAllPerms = (expand: boolean) => {
  const nodes = permTreeRef.value?.store?.nodesMap
  for (let i in nodes) {
    nodes[i].expanded = expand
  }
}

const checkAllPerms = (check: boolean) => {
  if (check) {
    const allIds: number[] = []
    const getAll = (nodes: any[]) => {
      nodes.forEach(n => {
        allIds.push(n.id)
        if (n.children) getAll(n.children)
      })
    }
    getAll(permTreeData.value)
    permTreeRef.value?.setCheckedKeys(allIds)
  } else {
    permTreeRef.value?.setCheckedKeys([])
  }
}

// ==================== 成员管理 ====================
const openUserSelect = () => {
  userSelectDialogRef.value?.open()
}

const handleUsersSelected = async (users: any[]) => {
  if (!currentRoleId.value || users.length === 0) return
  try {
    const userIds = users.map(u => u.id)
    await api.post(`/permissions/role/${currentRoleId.value}/members`, { user_ids: userIds })
    ElMessage.success(`成功为该角色添加 ${users.length} 位成员！`)
    fetchRoleMembers()
    fetchRoles()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '添加成员失败')
  }
}

const handleRemoveMember = (row: any) => {
  ElMessageBox.confirm(`确定要将员工 [${row.name}] 从当前角色中移除吗？`, '操作确认', {
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/permissions/role/${currentRoleId.value}/members/${row.id}`)
      ElMessage.success('已成功移除该成员')
      fetchRoleMembers()
      fetchRoles()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '移除成员失败')
    }
  })
}

// ==================== 数据权限 ====================
const saveDataScope = async () => {
  if (!currentRoleId.value) return
  savingScope.value = true
  try {
    let deptIds: number[] = []
    if (dataScopeForm.data_scope === 'CUSTOM' && deptTreeRef.value) {
      deptIds = [...deptTreeRef.value.getCheckedKeys(), ...deptTreeRef.value.getHalfCheckedKeys()]
    }

    await api.post(`/permissions/role/${currentRoleId.value}/data-scope`, {
      data_scope: dataScopeForm.data_scope,
      dept_ids: deptIds
    })
    ElMessage.success('数据权限范围配置成功！')
    fetchRoleDetail(currentRoleId.value)
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存数据权限失败')
  } finally {
    savingScope.value = false
  }
}

// ==================== 角色 CRUD ====================
const handleCreateRole = () => {
  isEditRole.value = false
  roleForm.id = 0
  roleForm.name = ''
  roleForm.code = ''
  roleForm.category = '业务角色'
  roleForm.sort_order = 0
  roleForm.description = ''
  roleDialogVisible.value = true
}

const handleRoleCommand = (cmd: string, r: any) => {
  if (cmd === 'edit') {
    isEditRole.value = true
    roleForm.id = r.id
    roleForm.name = r.name
    roleForm.code = r.code
    roleForm.category = r.category || '全局角色'
    roleForm.sort_order = r.sort_order || 0
    roleForm.description = r.description || ''
    roleDialogVisible.value = true
  } else if (cmd === 'delete') {
    ElMessageBox.confirm(`确定要删除角色 [${r.name}] 吗？`, '警告', { type: 'warning' }).then(async () => {
      try {
        await api.delete(`/organizes/roles/${r.id}`)
        ElMessage.success('角色已删除')
        fetchRoles()
      } catch (e: any) {
        ElMessage.error(e.response?.data?.detail || '删除失败')
      }
    })
  }
}

const submitRoleForm = async () => {
  roleFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    savingRole.value = true
    try {
      if (isEditRole.value) {
        await api.put(`/organizes/roles/${roleForm.id}`, roleForm)
        ElMessage.success('角色更新成功！')
      } else {
        await api.post('/organizes/roles', roleForm)
        ElMessage.success('角色创建成功！')
      }
      roleDialogVisible.value = false
      fetchRoles()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '操作失败')
    } finally {
      savingRole.value = false
    }
  })
}

// 辅助标签
const getRoleCategoryTag = (cat: string) => {
  if (cat === '全局角色') return 'danger'
  if (cat === '业务角色') return 'primary'
  return 'warning'
}

const getDataScopeLabel = (scope: string) => {
  const map: Record<string, string> = {
    ALL: '全部数据权限',
    DEPT_AND_CHILD: '本部门及下属子部门',
    DEPT: '仅本部门数据',
    SELF: '仅本人数据',
    CUSTOM: '自定义部门'
  }
  return map[scope] || '全部数据权限'
}

onMounted(() => {
  fetchRoles()
  fetchPermTree()
  fetchOrgTree()
})
</script>

<style scoped>
.role-permission-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* 顶部指标 */
.stat-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

.stat-card {
  background: #fff;
  border-radius: 8px;
  padding: 14px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  border: 1px solid #ebeef5;
}

.stat-icon {
  width: 44px;
  height: 44px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 22px;
  color: #fff;
}

.role-bg { background: linear-gradient(135deg, #722ed1, #b37feb); }
.perm-bg { background: linear-gradient(135deg, #1890ff, #69c0ff); }
.member-bg { background: linear-gradient(135deg, #52c41a, #95de64); }
.scope-bg { background: linear-gradient(135deg, #fa8c16, #ffd591); }

.stat-info {
  display: flex;
  flex-direction: column;
}

.stat-label {
  font-size: 12px;
  color: #8c8c8c;
}

.stat-val {
  font-size: 20px;
  font-weight: 700;
  color: #262626;
  margin-top: 2px;
}

.scope-text {
  font-size: 15px;
  color: #fa8c16;
}

.stat-sub {
  font-size: 12px;
  font-weight: normal;
  color: #8c8c8c;
}

/* 主体分栏 */
.main-split-container {
  display: flex;
  gap: 14px;
  min-height: calc(100vh - 210px);
}

.role-aside {
  width: 290px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  flex-shrink: 0;
}

.aside-header {
  height: 46px;
  padding: 0 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #f0f0f0;
}

.aside-title {
  font-size: 14px;
  font-weight: 600;
  color: #262626;
  display: flex;
  align-items: center;
  gap: 6px;
}

.aside-search {
  padding: 10px 12px;
  border-bottom: 1px solid #f0f0f0;
}

.role-list-scroll {
  flex: 1;
  padding: 8px;
}

.role-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.role-item-card {
  padding: 10px 12px;
  border-radius: 6px;
  border: 1px solid #ebeef5;
  background: #fafafa;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: space-between;
  transition: all 0.2s ease;
}

.role-item-card:hover {
  border-color: #91d5ff;
  background: #e6f7ff;
}

.role-item-card.active {
  border-color: #1890ff;
  background: #e6f7ff;
  box-shadow: 0 2px 6px rgba(24, 144, 255, 0.15);
}

.role-item-main {
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex: 1;
}

.role-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.role-name {
  font-size: 13px;
  font-weight: 600;
  color: #262626;
}

.role-code-row {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 11px;
  color: #8c8c8c;
}

.role-code {
  font-family: monospace;
}

.role-user-badge {
  display: flex;
  align-items: center;
  gap: 3px;
  color: #1890ff;
}

.more-btn {
  color: #8c8c8c;
}

/* 右侧 Tabs */
.tabs-main {
  flex: 1;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.jnpf-tabs {
  padding: 12px 16px;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.jnpf-tabs :deep(.el-tabs__content) {
  flex: 1;
  padding-top: 10px;
  overflow-y: auto;
}

.tab-action-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  background: #fafafa;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}

.current-role-badge {
  font-size: 13px;
  color: #595959;
}

.btn-group, .filter-box {
  display: flex;
  align-items: center;
  gap: 8px;
}

.perm-tree-container {
  height: 480px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 10px;
}

.perm-node {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.perm-name {
  font-weight: 500;
}

.perm-code {
  font-family: monospace;
  font-size: 11px;
  color: #8c8c8c;
}

.perm-path {
  font-size: 11px;
  color: #1890ff;
  margin-left: 8px;
}

.pagination-bar {
  display: flex;
  justify-content: flex-end;
  margin-top: 12px;
}

.scope-radio-group {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.radio-desc {
  font-size: 12px;
  color: #8c8c8c;
  margin-left: 6px;
}

.custom-dept-tree-box {
  width: 100%;
  height: 240px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 8px;
}
</style>
