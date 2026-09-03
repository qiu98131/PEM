<template>
  <div class="organize-page">
    <!-- 顶部概览指标统计卡片 -->
    <div class="stat-grid">
      <div class="stat-card">
        <div class="stat-icon org-bg">
          <el-icon><OfficeBuilding /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            组织与部门数
          </div>
          <div class="stat-val">
            {{ syncStats.total_orgs || 0 }} <span class="stat-sub">个层级</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon user-bg">
          <el-icon><User /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            企业员工总数
          </div>
          <div class="stat-val">
            {{ syncStats.total_users || 0 }} <span class="stat-sub">人</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon pos-bg">
          <el-icon><Suitcase /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            岗位字典数
          </div>
          <div class="stat-val">
            {{ syncStats.total_positions || 0 }} <span class="stat-sub">类</span>
          </div>
        </div>
      </div>

      <div class="stat-card">
        <div class="stat-icon dd-bg">
          <el-icon><Connection /></el-icon>
        </div>
        <div class="stat-info">
          <div class="stat-label">
            钉钉通讯录绑定率
          </div>
          <div class="stat-val dd-val">
            {{ syncStats.user_sync_rate || 0 }}% <span class="stat-sub">({{ syncStats.dd_synced_users || 0 }}/{{ syncStats.total_users || 0 }}人)</span>
          </div>
        </div>
      </div>
    </div>

    <!-- 主体 JNPF 经典双栏布局 -->
    <div class="main-split-container">
      <!-- 左侧：多级组织架构树 -->
      <div class="tree-aside">
        <div class="tree-header">
          <div class="tree-title">
            <el-icon><Grid /></el-icon>
            <span>组织机构</span>
          </div>
          <div class="tree-actions">
            <el-tooltip
              content="新增根组织/公司"
              placement="top"
            >
              <el-button
                type="primary"
                link
                size="small"
                @click="handleCreateOrg(null)"
              >
                <el-icon><Plus /></el-icon>
              </el-button>
            </el-tooltip>
            <el-tooltip
              content="刷新树"
              placement="top"
            >
              <el-button
                type="primary"
                link
                size="small"
                @click="fetchOrgTree"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </el-tooltip>
          </div>
        </div>

        <div class="tree-search">
          <el-input
            v-model="filterTreeText"
            placeholder="搜索部门/公司名称"
            prefix-icon="Search"
            clearable
            size="small"
          />
        </div>

        <div class="tree-content">
          <el-scrollbar>
            <el-tree
              ref="orgTreeRef"
              :data="orgTreeData"
              :props="{ label: 'name', children: 'children' }"
              node-key="id"
              default-expand-all
              highlight-current
              :filter-node-method="filterNode"
              class="jnpf-org-tree"
              @node-click="handleOrgNodeClick"
            >
              <template #default="{ node, data }">
                <div class="custom-tree-node">
                  <div class="node-left">
                    <span class="node-icon">
                      <el-icon v-if="data.category === 'COMPANY'"><OfficeBuilding /></el-icon>
                      <el-icon v-else-if="data.category === 'WORKSHOP'"><Box /></el-icon>
                      <el-icon v-else><Folder /></el-icon>
                    </span>
                    <span
                      class="node-label"
                      :class="{ 'is-company': data.category === 'COMPANY' }"
                    >
                      {{ data.name }}
                    </span>
                    <span
                      v-if="data.user_count > 0"
                      class="node-badge"
                    >{{ data.user_count }}</span>
                  </div>

                  <div
                    class="node-hover-tools"
                    @click.stop
                  >
                    <el-dropdown
                      trigger="click"
                      @command="(cmd: string) => handleOrgAction(cmd, data)"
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
                          <el-dropdown-item command="add_sub">
                            <el-icon><Plus /></el-icon>添加子部门
                          </el-dropdown-item>
                          <el-dropdown-item command="edit">
                            <el-icon><Edit /></el-icon>编辑部门
                          </el-dropdown-item>
                          <el-dropdown-item
                            command="delete"
                            style="color: #f56c6c;"
                          >
                            <el-icon><Delete /></el-icon>删除部门
                          </el-dropdown-item>
                        </el-dropdown-menu>
                      </template>
                    </el-dropdown>
                  </div>
                </div>
              </template>
            </el-tree>
          </el-scrollbar>
        </div>

        <div
          class="tree-footer"
          @click="clearOrgFilter"
        >
          <el-icon><Compass /></el-icon>
          <span>查看全部组织员工 ({{ syncStats.total_users || 0 }})</span>
        </div>
      </div>

      <!-- 右侧：多功能业务选项卡 Tabs -->
      <div class="tabs-main">
        <el-tabs
          v-model="activeTab"
          class="jnpf-tabs"
        >
          <!-- Tab 1: 员工与用户管理 -->
          <el-tab-pane
            label="👥 员工与用户管理"
            name="users"
          >
            <!-- 筛选与搜索工具条 -->
            <div class="toolbar-box">
              <div class="filter-row">
                <el-input
                  v-model="userQuery.keyword"
                  placeholder="搜索工号 / 姓名 / 手机 / 角色 / 钉钉ID"
                  prefix-icon="Search"
                  clearable
                  style="width: 260px;"
                  @keyup.enter="fetchUsers"
                  @clear="fetchUsers"
                />

                <el-select
                  v-model="userQuery.position_id"
                  placeholder="所属岗位"
                  clearable
                  filterable
                  style="width: 160px;"
                  @change="fetchUsers"
                >
                  <el-option
                    v-for="p in positionsList"
                    :key="p.id"
                    :label="p.name"
                    :value="p.id"
                  />
                </el-select>

                <el-select
                  v-model="userQuery.role_id"
                  placeholder="系统角色"
                  clearable
                  filterable
                  style="width: 160px;"
                  @change="fetchUsers"
                >
                  <el-option
                    v-for="r in rolesList"
                    :key="r.id"
                    :label="r.name"
                    :value="r.id"
                  />
                </el-select>

                <el-select
                  v-model="userQuery.is_active"
                  placeholder="状态"
                  clearable
                  style="width: 110px;"
                  @change="fetchUsers"
                >
                  <el-option
                    label="启用"
                    :value="true"
                  />
                  <el-option
                    label="停用"
                    :value="false"
                  />
                </el-select>

                <el-button
                  type="primary"
                  @click="fetchUsers"
                >
                  <el-icon><Search /></el-icon> 查询
                </el-button>
                <el-button @click="resetUserQuery">
                  <el-icon><Refresh /></el-icon> 重置
                </el-button>
              </div>

              <div class="action-row">
                <el-button
                  v-permission="['system:user:add']"
                  type="primary"
                  @click="handleCreateUser"
                >
                  <el-icon><Plus /></el-icon> 新增员工
                </el-button>
                <el-button
                  v-permission="['system:user:add']"
                  type="success"
                  :loading="syncing"
                  @click="triggerDingTalkSync(false)"
                >
                  <el-icon><Connection /></el-icon> 从钉钉同步通讯录
                </el-button>
                <el-tag
                  v-if="selectedOrg"
                  type="info"
                  closable
                  class="current-org-tag"
                  @close="clearOrgFilter"
                >
                  当前组织: <b>{{ selectedOrg.name }}</b>
                </el-tag>
              </div>
            </div>

            <!-- 员工表格 -->
            <el-table
              v-loading="loadingUsers"
              :data="usersList"
              border
              stripe
              style="width: 100%;"
              class="jnpf-table"
            >
              <el-table-column
                label="员工姓名"
                min-width="160"
              >
                <template #default="{ row }">
                  <div class="user-cell">
                    <el-avatar
                      :size="32"
                      :src="row.avatar"
                      class="user-avatar"
                    >
                      {{ row.name ? row.name.charAt(0) : 'U' }}
                    </el-avatar>
                    <div class="user-info-text">
                      <span class="user-real-name">{{ row.name }}</span>
                      <span class="user-sub-id">{{ row.username }}</span>
                    </div>
                  </div>
                </template>
              </el-table-column>

              <el-table-column
                prop="organize_name"
                label="所属部门 / 组织"
                min-width="170"
              >
                <template #default="{ row }">
                  <el-tag
                    size="small"
                    effect="plain"
                    type="primary"
                  >
                    <el-icon style="margin-right: 3px;">
                      <Folder />
                    </el-icon>
                    {{ row.organize_name || '未分配' }}
                  </el-tag>
                </template>
              </el-table-column>

              <el-table-column
                prop="position_name"
                label="岗位职级"
                min-width="150"
              >
                <template #default="{ row }">
                  <span style="font-weight: 500; color: #606266;">{{ row.position_name || '-' }}</span>
                </template>
              </el-table-column>

              <el-table-column
                label="系统角色"
                min-width="140"
              >
                <template #default="{ row }">
                  <el-tag
                    v-for="r in row.role_names"
                    :key="r"
                    :type="getRoleTagType(r)"
                    size="small"
                    style="margin-right: 4px;"
                  >
                    {{ r }}
                  </el-tag>
                </template>
              </el-table-column>

              <el-table-column
                label="联系方式"
                min-width="160"
              >
                <template #default="{ row }">
                  <div style="font-size: 12px; line-height: 1.4;">
                    <div><el-icon><Phone /></el-icon> {{ row.mobile || '-' }}</div>
                    <div
                      v-if="row.email"
                      style="color: #909399;"
                    >
                      <el-icon><Message /></el-icon> {{ row.email }}
                    </div>
                  </div>
                </template>
              </el-table-column>

              <el-table-column
                label="钉钉关联"
                min-width="150"
              >
                <template #default="{ row }">
                  <div
                    v-if="row.dingtalk_userid"
                    class="dd-bound-badge"
                  >
                    <span class="dd-dot" />
                    <span class="dd-uid">{{ row.dingtalk_userid }}</span>
                  </div>
                  <span
                    v-else
                    style="color: #c0c4cc; font-size: 12px;"
                  >未关联</span>
                </template>
              </el-table-column>

              <el-table-column
                label="账号状态"
                width="100"
                align="center"
              >
                <template #default="{ row }">
                  <el-switch
                    v-model="row.is_active"
                    :active-value="true"
                    :inactive-value="false"
                    @change="(val: boolean) => handleToggleUserStatus(row, val)"
                  />
                </template>
              </el-table-column>

              <el-table-column
                label="操作"
                width="180"
                fixed="right"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    v-permission="['system:user:edit']"
                    type="primary"
                    link
                    size="small"
                    @click="handleEditUser(row)"
                  >
                    <el-icon><Edit /></el-icon> 编辑
                  </el-button>
                  <el-button
                    v-permission="['system:user:edit']"
                    type="warning"
                    link
                    size="small"
                    @click="handleResetPassword(row)"
                  >
                    <el-icon><Key /></el-icon> 重置密码
                  </el-button>
                  <el-button
                    v-permission="['system:user:delete']"
                    type="danger"
                    link
                    size="small"
                    @click="handleDeleteUser(row)"
                  >
                    <el-icon><Delete /></el-icon> 删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <!-- 分页 -->
            <div class="pagination-bar">
              <el-pagination
                v-model:current-page="userQuery.page"
                v-model:page-size="userQuery.size"
                :page-sizes="[10, 20, 50, 100]"
                layout="total, sizes, prev, pager, next, jumper"
                :total="userTotal"
                @size-change="fetchUsers"
                @current-change="fetchUsers"
              />
            </div>
          </el-tab-pane>

          <!-- Tab 2: 部门与组织架构 -->
          <el-tab-pane
            label="🏢 部门架构管理"
            name="departments"
          >
            <div class="tab-toolbar">
              <el-button
                type="primary"
                @click="handleCreateOrg(null)"
              >
                <el-icon><Plus /></el-icon> 新增顶级公司/部门
              </el-button>
              <el-button @click="fetchOrgTree">
                <el-icon><Refresh /></el-icon> 刷新列表
              </el-button>
            </div>

            <el-table
              :data="orgTreeData"
              row-key="id"
              border
              default-expand-all
              style="width: 100%;"
            >
              <el-table-column
                prop="name"
                label="组织/部门名称"
                min-width="220"
              />
              <el-table-column
                prop="code"
                label="组织编码"
                width="160"
              />
              <el-table-column
                prop="category"
                label="类型"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag :type="row.category === 'COMPANY' ? 'danger' : (row.category === 'WORKSHOP' ? 'warning' : 'primary')">
                    {{ row.category === 'COMPANY' ? '公司/总部' : (row.category === 'WORKSHOP' ? '车间班组' : '职能部门') }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="manager_name"
                label="负责人"
                width="130"
              />
              <el-table-column
                prop="dingtalk_dept_id"
                label="钉钉部门ID"
                width="140"
              >
                <template #default="{ row }">
                  <span style="font-family: monospace; color: #67c23a;">{{ row.dingtalk_dept_id || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="user_count"
                label="员工人数"
                width="100"
                align="center"
              >
                <template #default="{ row }">
                  <el-badge
                    :value="row.user_count"
                    class="item-badge"
                    type="primary"
                  />
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="220"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="handleCreateOrg(row.id)"
                  >
                    <el-icon><Plus /></el-icon> 添加子级
                  </el-button>
                  <el-button
                    type="warning"
                    link
                    size="small"
                    @click="handleEditOrg(row)"
                  >
                    <el-icon><Edit /></el-icon> 编辑
                  </el-button>
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="handleDeleteOrg(row)"
                  >
                    <el-icon><Delete /></el-icon> 删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- Tab 3: 岗位职级管理 -->
          <el-tab-pane
            label="💼 岗位字典管理"
            name="positions"
          >
            <div class="tab-toolbar">
              <el-button
                type="primary"
                @click="handleCreatePos"
              >
                <el-icon><Plus /></el-icon> 新增岗位
              </el-button>
              <el-button @click="fetchPositions">
                <el-icon><Refresh /></el-icon> 刷新
              </el-button>
            </div>

            <el-table
              :data="positionsList"
              border
              stripe
              style="width: 100%;"
            >
              <el-table-column
                prop="id"
                label="ID"
                width="70"
                align="center"
              />
              <el-table-column
                prop="name"
                label="岗位名称"
                min-width="180"
              >
                <template #default="{ row }">
                  <span style="font-weight: 600;">{{ row.name }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="code"
                label="岗位编码"
                width="160"
              />
              <el-table-column
                prop="organize_name"
                label="所属组织"
                min-width="160"
              />
              <el-table-column
                prop="category"
                label="分类"
                width="120"
                align="center"
              >
                <template #default="{ row }">
                  <el-tag effect="plain">
                    {{ row.category || '技术类' }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="user_count"
                label="任职人数"
                width="100"
                align="center"
              />
              <el-table-column
                label="操作"
                width="160"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="handleEditPos(row)"
                  >
                    <el-icon><Edit /></el-icon> 编辑
                  </el-button>
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="handleDeletePos(row)"
                  >
                    <el-icon><Delete /></el-icon> 删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- Tab 4: 角色与权限 -->
          <el-tab-pane
            label="🛡️ 系统角色体系"
            name="roles"
          >
            <div class="tab-toolbar">
              <el-button
                type="primary"
                @click="handleCreateRole"
              >
                <el-icon><Plus /></el-icon> 新增角色
              </el-button>
              <el-button @click="fetchRoles">
                <el-icon><Refresh /></el-icon> 刷新
              </el-button>
            </div>

            <el-table
              :data="rolesList"
              border
              stripe
              style="width: 100%;"
            >
              <el-table-column
                prop="id"
                label="ID"
                width="70"
                align="center"
              />
              <el-table-column
                prop="name"
                label="角色名称"
                width="160"
              >
                <template #default="{ row }">
                  <el-tag
                    :type="getRoleTagType(row.code)"
                    effect="dark"
                  >
                    {{ row.name }}
                  </el-tag>
                </template>
              </el-table-column>
              <el-table-column
                prop="code"
                label="角色代码"
                width="140"
              />
              <el-table-column
                prop="description"
                label="角色权限描述"
                min-width="260"
              />
              <el-table-column
                prop="user_count"
                label="关联用户数"
                width="110"
                align="center"
              />
              <el-table-column
                label="操作"
                width="160"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    type="primary"
                    link
                    size="small"
                    @click="handleEditRole(row)"
                  >
                    <el-icon><Edit /></el-icon> 编辑
                  </el-button>
                  <el-button
                    type="danger"
                    link
                    size="small"
                    @click="handleDeleteRole(row)"
                  >
                    <el-icon><Delete /></el-icon> 删除
                  </el-button>
                </template>
              </el-table-column>
            </el-table>
          </el-tab-pane>

          <!-- Tab 5: 钉钉通讯录同步中心 -->
          <el-tab-pane
            label="📱 钉钉通讯录同步中心"
            name="dingtalk_sync"
          >
            <div class="dd-sync-container">
              <el-card
                shadow="never"
                class="sync-card"
              >
                <template #header>
                  <div class="card-header">
                    <span>⚡ 钉钉企业通讯录全量/增量双向同步</span>
                    <el-tag type="success">
                      官方 TopAPI v2
                    </el-tag>
                  </div>
                </template>

                <div class="sync-intro">
                  <p>系统已与钉钉开放平台通讯录深度对接：</p>
                  <ul>
                    <li><b>部门树同步</b>：自动递归拉取钉钉部门架构，建立公司/部门多级层级结构并映射 <code>dingtalk_dept_id</code>。</li>
                    <li><b>员工档案同步</b>：拉取钉钉员工工号、手机号、邮箱、头像并绑定钉钉 <code>userid/unionid</code>。</li>
                    <li><b>免登无缝打通</b>：同步后员工在钉钉 App 内即可免输入密码静默登录进入制造系统。</li>
                  </ul>
                </div>

                <div class="sync-action-box">
                  <el-button
                    type="primary"
                    size="large"
                    :loading="syncing"
                    @click="triggerDingTalkSync(false)"
                  >
                    <el-icon><Connection /></el-icon> 立即从钉钉执行全量同步
                  </el-button>

                  <el-button
                    type="success"
                    size="large"
                    plain
                    :loading="syncing"
                    @click="triggerDingTalkSync(true)"
                  >
                    <el-icon><VideoPlay /></el-icon> 运行工业仿真通讯录同步演示
                  </el-button>
                </div>
              </el-card>

              <!-- 同步历史结果卡片 -->
              <el-card
                v-if="lastSyncResult"
                shadow="never"
                class="sync-card"
                style="margin-top: 16px;"
              >
                <template #header>
                  <div class="card-header">
                    <span>📋 最近一次同步明细与诊断</span>
                    <el-tag :type="lastSyncResult.success ? 'success' : 'danger'">
                      {{ lastSyncResult.success ? '同步成功' : '同步异常' }}
                    </el-tag>
                  </div>
                </template>

                <el-descriptions
                  :column="3"
                  border
                >
                  <el-descriptions-item label="拉取部门总数">
                    {{ lastSyncResult.dept_total }} 个
                  </el-descriptions-item>
                  <el-descriptions-item label="新增部门">
                    {{ lastSyncResult.dept_added }} 个
                  </el-descriptions-item>
                  <el-descriptions-item label="更新部门">
                    {{ lastSyncResult.dept_updated }} 个
                  </el-descriptions-item>
                  <el-descriptions-item label="拉取员工总数">
                    {{ lastSyncResult.user_total }} 人
                  </el-descriptions-item>
                  <el-descriptions-item label="新增员工">
                    {{ lastSyncResult.user_added }} 人
                  </el-descriptions-item>
                  <el-descriptions-item label="更新员工">
                    {{ lastSyncResult.user_updated }} 人
                  </el-descriptions-item>
                </el-descriptions>

                <div
                  v-if="lastSyncResult.details && lastSyncResult.details.length > 0"
                  class="sync-logs"
                >
                  <div class="log-title">
                    详细日志:
                  </div>
                  <div
                    v-for="(log, idx) in lastSyncResult.details"
                    :key="idx"
                    class="log-item"
                  >
                    • {{ log }}
                  </div>
                </div>
              </el-card>
            </div>
          </el-tab-pane>
        </el-tabs>
      </div>
    </div>

    <!-- 弹窗 1: 新增/编辑员工 Drawer 抽屉 -->
    <el-drawer
      v-model="userDrawerVisible"
      :title="isEditUser ? '编辑员工档案' : '新增员工档案'"
      size="560px"
      direction="rtl"
    >
      <el-form
        ref="userFormRef"
        :model="userForm"
        label-width="110px"
        :rules="userFormRules"
      >
        <el-form-item
          label="工号 / 登录名"
          prop="username"
        >
          <el-input
            v-model="userForm.username"
            :disabled="isEditUser"
            placeholder="如 admin, E001"
          />
        </el-form-item>

        <el-form-item
          label="真实姓名"
          prop="name"
        >
          <el-input
            v-model="userForm.name"
            placeholder="请输入员工姓名"
          />
        </el-form-item>

        <el-form-item
          label="所属组织/部门"
          prop="organize_id"
        >
          <el-tree-select
            v-model="userForm.organize_id"
            :data="orgTreeData"
            :props="{ label: 'name', value: 'id', children: 'children' }"
            placeholder="请选择所属部门"
            check-strictly
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item
          label="所属岗位"
          prop="position_id"
        >
          <el-select
            v-model="userForm.position_id"
            placeholder="请选择岗位"
            clearable
            style="width: 100%;"
          >
            <el-option
              v-for="p in positionsList"
              :key="p.id"
              :label="`${p.name} (${p.category})`"
              :value="p.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="系统角色"
          prop="role_ids"
        >
          <el-select
            v-model="userForm.role_ids"
            multiple
            placeholder="请选择角色"
            style="width: 100%;"
          >
            <el-option
              v-for="r in rolesList"
              :key="r.id"
              :label="r.name"
              :value="r.id"
            />
          </el-select>
        </el-form-item>

        <el-form-item
          label="手机号码"
          prop="mobile"
        >
          <el-input
            v-model="userForm.mobile"
            placeholder="用于钉钉通讯录匹配与验证"
          />
        </el-form-item>

        <el-form-item
          label="电子邮箱"
          prop="email"
        >
          <el-input
            v-model="userForm.email"
            placeholder="如 user@company.com"
          />
        </el-form-item>

        <el-form-item label="性别">
          <el-radio-group v-model="userForm.gender">
            <el-radio :label="1">
              男
            </el-radio>
            <el-radio :label="2">
              女
            </el-radio>
          </el-radio-group>
        </el-form-item>

        <el-form-item
          label="钉钉 UserID"
          prop="dingtalk_userid"
        >
          <el-input
            v-model="userForm.dingtalk_userid"
            placeholder="钉钉员工唯一标识 (免登必填)"
          />
        </el-form-item>

        <el-form-item
          v-if="!isEditUser"
          label="初始登录密码"
          prop="password"
        >
          <el-input
            v-model="userForm.password"
            placeholder="留空默认为 123456"
            type="password"
            show-password
          />
        </el-form-item>

        <el-form-item label="账号状态">
          <el-switch
            v-model="userForm.is_active"
            active-text="启用"
            inactive-text="停用"
          />
        </el-form-item>

        <el-form-item label="备注说明">
          <el-input
            v-model="userForm.notes"
            type="textarea"
            :rows="2"
            placeholder="工作职责或说明"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <div style="flex: auto">
          <el-button @click="userDrawerVisible = false">
            取消
          </el-button>
          <el-button
            type="primary"
            :loading="savingUser"
            @click="submitUserForm"
          >
            保存员工
          </el-button>
        </div>
      </template>
    </el-drawer>

    <!-- 弹窗 2: 新增/编辑组织 Dialog -->
    <el-dialog
      v-model="orgDialogVisible"
      :title="isEditOrg ? '编辑组织/部门' : '新增组织/部门'"
      width="520px"
    >
      <el-form
        ref="orgFormRef"
        :model="orgForm"
        label-width="110px"
        :rules="orgFormRules"
      >
        <el-form-item label="上级组织">
          <el-tree-select
            v-model="orgForm.parent_id"
            :data="orgTreeData"
            :props="{ label: 'name', value: 'id', children: 'children' }"
            placeholder="不选则为顶级公司"
            check-strictly
            clearable
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item
          label="组织名称"
          prop="name"
        >
          <el-input
            v-model="orgForm.name"
            placeholder="如 技术研发中心"
          />
        </el-form-item>

        <el-form-item
          label="组织编码"
          prop="code"
        >
          <el-input
            v-model="orgForm.code"
            placeholder="如 DEPT_RD"
          />
        </el-form-item>

        <el-form-item
          label="组织类型"
          prop="category"
        >
          <el-select
            v-model="orgForm.category"
            style="width: 100%;"
          >
            <el-option
              label="公司 / 集团总部"
              value="COMPANY"
            />
            <el-option
              label="职能部门"
              value="DEPARTMENT"
            />
            <el-option
              label="生产车间 / 班组"
              value="WORKSHOP"
            />
          </el-select>
        </el-form-item>

        <el-form-item label="负责人姓名">
          <el-input
            v-model="orgForm.manager_name"
            placeholder="如 张工"
          />
        </el-form-item>

        <el-form-item label="钉钉部门ID">
          <el-input
            v-model="orgForm.dingtalk_dept_id"
            placeholder="钉钉后台对应部门ID"
          />
        </el-form-item>

        <el-form-item label="排序号">
          <el-input-number
            v-model="orgForm.sort_order"
            :min="0"
            :max="999"
          />
        </el-form-item>

        <el-form-item label="备注说明">
          <el-input
            v-model="orgForm.notes"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="orgDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingOrg"
          @click="submitOrgForm"
        >
          确定保存
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 3: 新增/编辑岗位 Dialog -->
    <el-dialog
      v-model="posDialogVisible"
      :title="isEditPos ? '编辑岗位' : '新增岗位'"
      width="480px"
    >
      <el-form
        :model="posForm"
        label-width="100px"
      >
        <el-form-item
          label="岗位名称"
          required
        >
          <el-input
            v-model="posForm.name"
            placeholder="如 PLC电气工程师"
          />
        </el-form-item>
        <el-form-item
          label="岗位编码"
          required
        >
          <el-input
            v-model="posForm.code"
            placeholder="如 POS_PLC_ENG"
          />
        </el-form-item>
        <el-form-item label="所属部门">
          <el-tree-select
            v-model="posForm.organize_id"
            :data="orgTreeData"
            :props="{ label: 'name', value: 'id', children: 'children' }"
            check-strictly
            clearable
            style="width: 100%;"
          />
        </el-form-item>
        <el-form-item label="岗位分类">
          <el-select
            v-model="posForm.category"
            style="width: 100%;"
          >
            <el-option
              label="高管类"
              value="高管类"
            />
            <el-option
              label="技术类"
              value="技术类"
            />
            <el-option
              label="生产类"
              value="生产类"
            />
            <el-option
              label="质检类"
              value="质检类"
            />
            <el-option
              label="销售类"
              value="销售类"
            />
            <el-option
              label="职能类"
              value="职能类"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="排序号">
          <el-input-number
            v-model="posForm.sort_order"
            :min="0"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="posDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          :loading="savingPos"
          @click="submitPosForm"
        >
          保存岗位
        </el-button>
      </template>
    </el-dialog>

    <!-- 弹窗 4: 新增/编辑角色 Dialog -->
    <el-dialog
      v-model="roleDialogVisible"
      :title="isEditRole ? '编辑角色' : '新增角色'"
      width="480px"
    >
      <el-form
        ref="roleFormRef"
        :model="roleForm"
        label-width="100px"
      >
        <el-form-item
          label="角色名称"
          required
        >
          <el-input
            v-model="roleForm.name"
            placeholder="如 车间操作工"
          />
        </el-form-item>
        <el-form-item
          label="角色代码"
          required
        >
          <el-input
            v-model="roleForm.code"
            placeholder="如 OPERATOR"
          />
        </el-form-item>
        <el-form-item label="权限描述">
          <el-input
            v-model="roleForm.description"
            type="textarea"
            :rows="3"
            placeholder="描述该角色所具备的菜单与业务权限"
          />
        </el-form-item>
        <el-form-item label="排序号">
          <el-input-number
            v-model="roleForm.sort_order"
            :min="0"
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
          保存角色
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

// 活跃 Tab
const activeTab = ref('users')

// 统计数据
const syncStats = ref<any>({})

// 组织架构树数据
const orgTreeData = ref<any[]>([])
const filterTreeText = ref('')
const orgTreeRef = ref()
const selectedOrg = ref<any>(null)

// 岗位与角色列表缓存
const positionsList = ref<any[]>([])
const rolesList = ref<any[]>([])

// 员工列表与查询
const loadingUsers = ref(false)
const usersList = ref<any[]>([])
const userTotal = ref(0)
const userQuery = reactive({
  page: 1,
  size: 20,
  keyword: '',
  organize_id: null as number | null,
  position_id: null as number | null,
  role_id: null as number | null,
  role_code: '',
  is_active: null as boolean | null
})

// 钉钉同步状态
const syncing = ref(false)
const lastSyncResult = ref<any>(null)

// ==================== 抽屉/弹窗表单状态 ====================
// 员工表单
const userDrawerVisible = ref(false)
const isEditUser = ref(false)
const savingUser = ref(false)
const userFormRef = ref()
const userForm = reactive({
  id: 0,
  username: '',
  name: '',
  organize_id: null as number | null,
  position_id: null as number | null,
  role_ids: [] as number[],
  mobile: '',
  email: '',
  gender: 1,
  dingtalk_userid: '',
  password: '',
  is_active: true,
  notes: ''
})
const userFormRules = {
  username: [{ required: true, message: '请输入工号或登录账号', trigger: 'blur' }],
  name: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }]
}

// 组织表单
const orgDialogVisible = ref(false)
const isEditOrg = ref(false)
const savingOrg = ref(false)
const orgFormRef = ref()
const orgForm = reactive({
  id: 0,
  parent_id: null as number | null,
  name: '',
  code: '',
  category: 'DEPARTMENT',
  manager_name: '',
  dingtalk_dept_id: '',
  sort_order: 0,
  notes: ''
})
const orgFormRules = {
  name: [{ required: true, message: '请输入组织名称', trigger: 'blur' }],
  code: [{ required: true, message: '请输入组织编码', trigger: 'blur' }]
}

// 岗位表单
const posDialogVisible = ref(false)
const isEditPos = ref(false)
const savingPos = ref(false)
const posForm = reactive({
  id: 0,
  name: '',
  code: '',
  organize_id: null as number | null,
  category: '技术类',
  sort_order: 0
})

// 角色表单
const roleDialogVisible = ref(false)
const isEditRole = ref(false)
const savingRole = ref(false)
const roleFormRef = ref()
const roleForm = reactive({
  id: 0,
  name: '',
  code: '',
  description: '',
  sort_order: 0
})

// ==================== 数据获取逻辑 ====================
const fetchStats = async () => {
  try {
    const res = await api.get('/dingtalk/sync-stats')
    syncStats.value = res || {}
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

const fetchPositions = async () => {
  try {
    const res = await api.get('/organizes/positions/list')
    positionsList.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const fetchRoles = async () => {
  try {
    const res = await api.get('/organizes/roles/list')
    rolesList.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const fetchUsers = async () => {
  loadingUsers.value = true
  try {
    const params: any = {
      page: userQuery.page,
      size: userQuery.size
    }
    if (userQuery.organize_id) params.organize_id = userQuery.organize_id
    if (userQuery.position_id) params.position_id = userQuery.position_id
    if (userQuery.role_id) params.role_id = userQuery.role_id
    if (userQuery.role_code) params.role_code = userQuery.role_code
    if (userQuery.keyword) params.keyword = userQuery.keyword.trim()
    if (userQuery.is_active !== null) params.is_active = userQuery.is_active

    const res = await api.get('/users', { params })
    if (res) {
      usersList.value = res.items || []
      userTotal.value = res.total || 0
    }
  } catch (e) {
    console.error(e)
  } finally {
    loadingUsers.value = false
  }
}

// 树过滤与点击
watch(filterTreeText, (val) => {
  orgTreeRef.value?.filter(val)
})

const filterNode = (value: string, data: any) => {
  if (!value) return true
  return data.name.includes(value)
}

const handleOrgNodeClick = (data: any) => {
  selectedOrg.value = data
  userQuery.organize_id = data.id
  userQuery.page = 1
  fetchUsers()
}

const clearOrgFilter = () => {
  selectedOrg.value = null
  userQuery.organize_id = null
  userQuery.page = 1
  fetchUsers()
}

const resetUserQuery = () => {
  userQuery.keyword = ''
  userQuery.position_id = null
  userQuery.role_id = null
  userQuery.role_code = ''
  userQuery.is_active = null
  userQuery.page = 1
  fetchUsers()
}

const getRoleTagType = (role: string) => {
  const map: Record<string, string> = {
    ADMIN: 'danger',
    ENGINEER: 'primary',
    OPERATOR: 'success',
    QC: 'warning',
    SALES: 'info'
  }
  return map[role] || 'info'
}

// ==================== 钉钉通讯录同步 ====================
const triggerDingTalkSync = async (forceMock: boolean = false) => {
  syncing.value = true
  try {
    const res = await api.post('/dingtalk/sync-contacts', { force_mock: forceMock })
    lastSyncResult.value = res
    ElMessage.success(res.message || '钉钉通讯录同步完成！')
    // 重新拉取全部数据
    await Promise.all([fetchStats(), fetchOrgTree(), fetchPositions(), fetchRoles(), fetchUsers()])
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '通讯录同步失败')
  } finally {
    syncing.value = false
  }
}

// ==================== 用户 CRUD ====================
const handleCreateUser = async () => {
  if (rolesList.value.length === 0) await fetchRoles()
  if (positionsList.value.length === 0) await fetchPositions()
  if (orgTreeData.value.length === 0) await fetchOrgTree()

  isEditUser.value = false
  userForm.id = 0
  userForm.username = ''
  userForm.name = ''
  userForm.organize_id = selectedOrg.value ? selectedOrg.value.id : null
  userForm.position_id = null
  userForm.role_ids = []
  userForm.mobile = ''
  userForm.email = ''
  userForm.gender = 1
  userForm.dingtalk_userid = ''
  userForm.password = ''
  userForm.is_active = true
  userForm.notes = ''
  userDrawerVisible.value = true
}

const handleEditUser = async (row: any) => {
  if (rolesList.value.length === 0) await fetchRoles()
  if (positionsList.value.length === 0) await fetchPositions()
  if (orgTreeData.value.length === 0) await fetchOrgTree()

  isEditUser.value = true
  userForm.id = row.id
  userForm.username = row.username || ''
  userForm.name = row.name || ''
  userForm.organize_id = row.organize_id || null
  userForm.position_id = row.position_id || null

  // 智能回填角色 ID
  let roleIds = row.role_ids ? [...row.role_ids] : []
  if (roleIds.length === 0 && row.role) {
    const matched = rolesList.value.find(r => r.code === row.role || r.name === row.role)
    if (matched) roleIds.push(matched.id)
  }
  userForm.role_ids = roleIds

  userForm.mobile = row.mobile || ''
  userForm.email = row.email || ''
  userForm.gender = row.gender || 1
  userForm.dingtalk_userid = row.dingtalk_userid || ''
  userForm.password = ''
  userForm.is_active = row.is_active !== undefined ? row.is_active : true
  userForm.notes = row.notes || ''
  userDrawerVisible.value = true
}

const submitUserForm = async () => {
  userFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    savingUser.value = true
    try {
      const payload: any = {
        name: userForm.name ? userForm.name.trim() : '',
        organize_id: userForm.organize_id || null,
        position_id: userForm.position_id || null,
        role_ids: userForm.role_ids || [],
        mobile: userForm.mobile ? userForm.mobile.trim() : null,
        email: userForm.email ? userForm.email.trim() : null,
        gender: userForm.gender,
        dingtalk_userid: userForm.dingtalk_userid ? userForm.dingtalk_userid.trim() : null,
        is_active: userForm.is_active,
        notes: userForm.notes ? userForm.notes.trim() : null
      }
      if (userForm.password && userForm.password.trim()) {
        payload.password = userForm.password.trim()
      }

      if (isEditUser.value) {
        await api.put(`/users/${userForm.id}`, payload)
        ElMessage.success('员工档案修改成功！')
      } else {
        payload.username = userForm.username.trim()
        await api.post('/users', payload)
        ElMessage.success('员工档案创建成功！')
      }
      userDrawerVisible.value = false
      await Promise.all([fetchUsers(), fetchStats()])
    } catch (e: any) {
      console.error('保存员工异常:', e)
      ElMessage.error(e.response?.data?.detail || e.message || '员工档案保存失败')
    } finally {
      savingUser.value = false
    }
  })
}

const handleToggleUserStatus = async (row: any, val: boolean) => {
  try {
    await api.put(`/users/${row.id}/status`, { is_active: val })
    ElMessage.success(`员工 [${row.name}] 已${val ? '启用' : '停用'}`)
  } catch (e: any) {
    row.is_active = !val
    ElMessage.error('状态更新失败')
  }
}

const handleResetPassword = (row: any) => {
  ElMessageBox.prompt(`请输入员工 [${row.name}] 的新登录密码:`, '重置密码', {
    confirmButtonText: '确定重置',
    cancelButtonText: '取消',
    inputValue: '123456'
  }).then(async ({ value }) => {
    try {
      await api.post(`/users/${row.id}/reset-password`, { new_password: value })
      ElMessage.success(`已重置 [${row.name}] 的密码为: ${value}`)
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '重置密码失败')
    }
  })
}

const handleDeleteUser = (row: any) => {
  ElMessageBox.confirm(`确定要删除员工 [${row.name}] 吗？`, '删除确认', {
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/users/${row.id}`)
      ElMessage.success('员工已成功删除')
      fetchUsers()
      fetchStats()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

// ==================== 组织 CRUD ====================
const handleCreateOrg = (parentId: number | null = null) => {
  isEditOrg.value = false
  orgForm.id = 0
  orgForm.parent_id = parentId
  orgForm.name = ''
  orgForm.code = ''
  orgForm.category = parentId ? 'DEPARTMENT' : 'COMPANY'
  orgForm.manager_name = ''
  orgForm.dingtalk_dept_id = ''
  orgForm.sort_order = 0
  orgForm.notes = ''
  orgDialogVisible.value = true
}

const handleEditOrg = (row: any) => {
  isEditOrg.value = true
  orgForm.id = row.id
  orgForm.parent_id = row.parent_id
  orgForm.name = row.name
  orgForm.code = row.code
  orgForm.category = row.category || 'DEPARTMENT'
  orgForm.manager_name = row.manager_name || ''
  orgForm.dingtalk_dept_id = row.dingtalk_dept_id || ''
  orgForm.sort_order = row.sort_order || 0
  orgForm.notes = row.notes || ''
  orgDialogVisible.value = true
}

const handleOrgAction = (cmd: string, data: any) => {
  if (cmd === 'add_sub') {
    handleCreateOrg(data.id)
  } else if (cmd === 'edit') {
    handleEditOrg(data)
  } else if (cmd === 'delete') {
    handleDeleteOrg(data)
  }
}

const submitOrgForm = async () => {
  orgFormRef.value?.validate(async (valid: boolean) => {
    if (!valid) return
    savingOrg.value = true
    try {
      if (isEditOrg.value) {
        await api.put(`/organizes/${orgForm.id}`, orgForm)
        ElMessage.success('组织信息已更新')
      } else {
        await api.post('/organizes', orgForm)
        ElMessage.success('组织节点已创建')
      }
      orgDialogVisible.value = false
      fetchOrgTree()
      fetchStats()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '保存组织失败')
    } finally {
      savingOrg.value = false
    }
  })
}

const handleDeleteOrg = (row: any) => {
  ElMessageBox.confirm(`确定要删除组织 [${row.name}] 吗？`, '删除警告', {
    type: 'warning'
  }).then(async () => {
    try {
      await api.delete(`/organizes/${row.id}`)
      ElMessage.success('组织已删除')
      fetchOrgTree()
      fetchStats()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

// ==================== 岗位 CRUD ====================
const handleCreatePos = () => {
  isEditPos.value = false
  posForm.id = 0
  posForm.name = ''
  posForm.code = ''
  posForm.organize_id = selectedOrg.value ? selectedOrg.value.id : null
  posForm.category = '技术类'
  posForm.sort_order = 0
  posDialogVisible.value = true
}

const handleEditPos = (row: any) => {
  isEditPos.value = true
  posForm.id = row.id
  posForm.name = row.name
  posForm.code = row.code
  posForm.organize_id = row.organize_id
  posForm.category = row.category || '技术类'
  posForm.sort_order = row.sort_order || 0
  posDialogVisible.value = true
}

const submitPosForm = async () => {
  if (!posForm.name || !posForm.code) {
    ElMessage.warning('请填写岗位名称与编码')
    return
  }
  savingPos.value = true
  try {
    if (isEditPos.value) {
      await api.put(`/organizes/positions/${posForm.id}`, posForm)
      ElMessage.success('岗位更新成功')
    } else {
      await api.post('/organizes/positions', posForm)
      ElMessage.success('岗位创建成功')
    }
    posDialogVisible.value = false
    fetchPositions()
    fetchStats()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存岗位失败')
  } finally {
    savingPos.value = false
  }
}

const handleDeletePos = (row: any) => {
  ElMessageBox.confirm(`确定要删除岗位 [${row.name}] 吗？`, '警告', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/organizes/positions/${row.id}`)
      ElMessage.success('岗位已删除')
      fetchPositions()
      fetchStats()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

// ==================== 角色 CRUD ====================
const handleCreateRole = () => {
  isEditRole.value = false
  roleForm.id = 0
  roleForm.name = ''
  roleForm.code = ''
  roleForm.description = ''
  roleDialogVisible.value = true
}

const handleEditRole = (row: any) => {
  isEditRole.value = true
  roleForm.id = row.id
  roleForm.name = row.name
  roleForm.code = row.code
  roleForm.description = row.description || ''
  roleDialogVisible.value = true
}

const submitRoleForm = async () => {
  if (!roleForm.name || !roleForm.code) {
    ElMessage.warning('请填写角色名称与代码')
    return
  }
  savingRole.value = true
  try {
    if (isEditRole.value) {
      await api.put(`/organizes/roles/${roleForm.id}`, roleForm)
      ElMessage.success('角色更新成功')
    } else {
      await api.post('/organizes/roles', roleForm)
      ElMessage.success('角色创建成功')
    }
    roleDialogVisible.value = false
    fetchRoles()
    fetchStats()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存角色失败')
  } finally {
    savingRole.value = false
  }
}

const handleDeleteRole = (row: any) => {
  ElMessageBox.confirm(`确定要删除角色 [${row.name}] 吗？`, '警告', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/organizes/roles/${row.id}`)
      ElMessage.success('角色已删除')
      fetchRoles()
      fetchStats()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

onMounted(() => {
  fetchStats()
  fetchOrgTree()
  fetchPositions()
  fetchRoles()
  fetchUsers()
})
</script>

<style scoped>
.organize-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

/* 顶部概览指标 */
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

.org-bg { background: linear-gradient(135deg, #1890ff, #36cfc9); }
.user-bg { background: linear-gradient(135deg, #722ed1, #9254de); }
.pos-bg { background: linear-gradient(135deg, #fa8c16, #ffc069); }
.dd-bg { background: linear-gradient(135deg, #0089ff, #00c1de); }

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

.dd-val {
  color: #0089ff;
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

.tree-aside {
  width: 270px;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  flex-shrink: 0;
}

.tree-header {
  height: 46px;
  padding: 0 14px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 1px solid #f0f0f0;
}

.tree-title {
  font-size: 14px;
  font-weight: 600;
  color: #262626;
  display: flex;
  align-items: center;
  gap: 6px;
}

.tree-search {
  padding: 10px 12px;
  border-bottom: 1px solid #f0f0f0;
}

.tree-content {
  flex: 1;
  padding: 8px 4px;
  overflow: hidden;
}

.custom-tree-node {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  padding-right: 6px;
}

.node-left {
  display: flex;
  align-items: center;
  gap: 6px;
  overflow: hidden;
}

.node-icon {
  font-size: 14px;
  color: #1890ff;
  display: flex;
  align-items: center;
}

.node-label {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-label.is-company {
  font-weight: 600;
  color: #1890ff;
}

.node-badge {
  font-size: 11px;
  background: #f0f5ff;
  color: #1890ff;
  padding: 1px 6px;
  border-radius: 10px;
  font-weight: 600;
}

.node-hover-tools {
  opacity: 0;
  transition: opacity 0.2s;
}

.custom-tree-node:hover .node-hover-tools {
  opacity: 1;
}

.more-btn {
  color: #8c8c8c;
  padding: 2px 4px;
}

.tree-footer {
  height: 38px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: #1890ff;
  cursor: pointer;
  background: #fafafa;
  gap: 6px;
  transition: background 0.2s;
}

.tree-footer:hover {
  background: #f0f5ff;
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

.toolbar-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-bottom: 14px;
  background: #fafafa;
  padding: 12px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}

.filter-row, .action-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.current-org-tag {
  margin-left: auto;
}

.tab-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 10px;
}

.user-avatar {
  background: #1890ff;
  color: #fff;
  font-weight: 600;
  flex-shrink: 0;
}

.user-info-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.user-real-name {
  font-weight: 600;
  color: #262626;
  font-size: 13px;
}

.user-sub-id {
  font-size: 11px;
  color: #8c8c8c;
}

.dd-bound-badge {
  display: flex;
  align-items: center;
  gap: 5px;
}

.dd-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #52c41a;
}

.dd-uid {
  font-family: monospace;
  font-size: 12px;
  color: #52c41a;
}

.pagination-bar {
  display: flex;
  justify-content: flex-end;
  margin-top: 14px;
}

/* 钉钉同步中心 */
.dd-sync-container {
  max-width: 860px;
}

.sync-card {
  border-radius: 8px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.sync-intro {
  font-size: 13px;
  color: #595959;
  line-height: 1.8;
}

.sync-intro ul {
  padding-left: 20px;
  margin-top: 8px;
}

.sync-action-box {
  margin-top: 20px;
  display: flex;
  gap: 16px;
}

.sync-logs {
  margin-top: 14px;
  background: #f5f5f5;
  padding: 12px;
  border-radius: 6px;
  font-family: monospace;
  font-size: 12px;
  color: #595959;
  max-height: 200px;
  overflow-y: auto;
}

.log-title {
  font-weight: 600;
  margin-bottom: 6px;
  color: #262626;
}

.log-item {
  margin-bottom: 3px;
}
</style>
