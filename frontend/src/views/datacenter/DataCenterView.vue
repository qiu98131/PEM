<template>
  <div class="datacenter-page">
    <!-- 主体 JNPF 经典双栏布局 -->
    <div class="datacenter-container">
      <!-- 左侧：数据中心二级功能导航树 (宽度 230px) -->
      <div class="datacenter-nav">
        <div class="nav-header">
          <el-icon :size="18">
            <Coin />
          </el-icon>
          <span>数据中心 (Data Center)</span>
        </div>

        <el-scrollbar class="nav-menu-scroll">
          <el-menu
            :default-active="activeNav"
            :default-openeds="['basic']"
            class="datacenter-menu"
            @select="handleNavSelect"
          >
            <el-sub-menu index="basic">
              <template #title>
                <el-icon><Setting /></el-icon>
                <span>基础设置</span>
              </template>
              <el-menu-item index="base-types">
                <el-icon><Tickets /></el-icon>
                <span>基准数据类型</span>
              </el-menu-item>
              <el-menu-item index="widget-mappings">
                <el-icon><Grid /></el-icon>
                <span>控件映射</span>
              </el-menu-item>
              <el-menu-item index="database-mgmt">
                <el-icon><Platform /></el-icon>
                <span>数据库管理</span>
              </el-menu-item>
              <el-menu-item index="standard-fields">
                <el-icon><Document /></el-icon>
                <span>基准字段管理</span>
              </el-menu-item>
            </el-sub-menu>

            <el-menu-item index="connections">
              <el-icon><Connection /></el-icon>
              <span>数据连接</span>
            </el-menu-item>

            <el-menu-item index="modeling">
              <el-icon><DataAnalysis /></el-icon>
              <span>数据建模</span>
            </el-menu-item>

            <el-menu-item index="datasets">
              <el-icon><Files /></el-icon>
              <span>数据集</span>
            </el-menu-item>

            <el-menu-item index="services">
              <el-icon><Share /></el-icon>
              <span>数据服务</span>
            </el-menu-item>
          </el-menu>
        </el-scrollbar>
      </div>

      <!-- 右侧：各子系统工作台 -->
      <div class="datacenter-content">
        <!-- ==================== 1. 基准数据类型 (Base Types - 100% 复刻 JNPF 截图) ==================== -->
        <div
          v-if="activeNav === 'base-types'"
          class="pane-wrapper"
        >
          <el-alert
            title="基准数据类型是平台统一定义的数据类型，实现与各类数据库类型互认互通。"
            type="warning"
            show-icon
            :closable="false"
            class="jnpf-banner-tip"
          />

          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="handleCreateDataType"
              >
                <el-icon><Plus /></el-icon> 新建
              </el-button>
            </div>
            <div class="right-tools">
              <el-tooltip
                content="刷新"
                placement="top"
              >
                <el-button
                  circle
                  size="small"
                  @click="fetchDataTypes"
                >
                  <el-icon><Refresh /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </div>

          <el-table
            v-loading="loadingDataTypes"
            :data="dataTypesList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="65"
              align="center"
            />
            <el-table-column
              prop="code"
              label="基准数据类型"
              width="180"
            >
              <template #default="{ row }">
                <span class="type-code-tag">{{ row.code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="name"
              label="描述"
              min-width="180"
            />
            <el-table-column
              prop="pg_type"
              label="PostgreSQL 物理类型"
              width="220"
            >
              <template #default="{ row }">
                <el-tag
                  type="info"
                  size="small"
                  effect="plain"
                >
                  {{ row.pg_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="is_system"
              label="类型"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.is_system ? 'primary' : 'success'"
                  size="small"
                >
                  {{ row.is_system ? '系统' : '自定义' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="140"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="handleEditDataType(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  :disabled="row.is_system"
                  @click="handleDeleteDataType(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- ==================== 2. 控件映射 (Widget Mappings) ==================== -->
        <div
          v-else-if="activeNav === 'widget-mappings'"
          class="pane-wrapper"
        >
          <el-alert
            title="配置基准数据类型在代码生成与低代码表单中默认绑定的前端 UI 控件组件。"
            type="info"
            show-icon
            :closable="false"
            class="jnpf-banner-tip"
          />

          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="handleCreateWidgetMapping"
              >
                <el-icon><Plus /></el-icon> 新增控件映射
              </el-button>
            </div>
            <div class="right-tools">
              <el-button
                circle
                size="small"
                @click="fetchWidgetMappings"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingWidget"
            :data="widgetMappingsList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="65"
              align="center"
            />
            <el-table-column
              prop="data_type_code"
              label="基准数据类型"
              width="160"
            >
              <template #default="{ row }">
                <span class="type-code-tag">{{ row.data_type_code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="widget_name"
              label="控件名称"
              min-width="180"
            />
            <el-table-column
              prop="widget_type"
              label="推荐组件 (Component)"
              width="180"
            >
              <template #default="{ row }">
                <el-tag
                  type="success"
                  size="small"
                  effect="plain"
                >
                  {{ row.widget_type }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="is_default"
              label="默认绑定"
              width="110"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.is_default ? 'primary' : 'info'"
                  size="small"
                >
                  {{ row.is_default ? '是' : '否' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="140"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="handleEditWidgetMapping(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  @click="handleDeleteWidgetMapping(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- ==================== 3. 数据库管理 (Database Management) ==================== -->
        <div
          v-else-if="activeNav === 'database-mgmt'"
          class="pane-wrapper"
        >
          <div class="db-info-grid">
            <div class="db-header-card">
              <div class="db-logo-box">
                <div class="pg-badge">
                  🐘
                </div>
                <div>
                  <div class="db-name">
                    {{ dbInfo.current_database }}
                  </div>
                  <div class="db-sub">
                    {{ dbInfo.version }}
                  </div>
                </div>
              </div>
              <el-tag
                type="success"
                size="large"
                effect="dark"
              >
                {{ dbInfo.status }}
              </el-tag>
            </div>

            <div class="db-meta-grid">
              <div class="meta-item">
                <span class="meta-label">数据库引擎:</span>
                <span class="meta-val">{{ dbInfo.db_type }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-label">当前连接用户:</span>
                <span class="meta-val">{{ dbInfo.current_user }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-label">服务端编码:</span>
                <span class="meta-val">{{ dbInfo.encoding }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-label">字符排序规则:</span>
                <span class="meta-val">{{ dbInfo.collate }}</span>
              </div>
              <div class="meta-item">
                <span class="meta-label">物理表总数:</span>
                <span
                  class="meta-val"
                  style="color: #1890ff; font-weight: 700;"
                >{{ dbInfo.total_tables }} 张</span>
              </div>
              <div class="meta-item">
                <span class="meta-label">当前数据库容量:</span>
                <span
                  class="meta-val"
                  style="color: #52c41a; font-weight: 700;"
                >{{ dbInfo.database_size }}</span>
              </div>
            </div>

            <div class="db-action-box">
              <el-button
                type="primary"
                :loading="loadingDbInfo"
                @click="fetchDbInfo"
              >
                <el-icon><Refresh /></el-icon> 实时探测与刷新数据库状态
              </el-button>
            </div>
          </div>
        </div>

        <!-- ==================== 4. 基准标准字段管理 (Standard Fields) ==================== -->
        <div
          v-else-if="activeNav === 'standard-fields'"
          class="pane-wrapper"
        >
          <el-alert
            title="平台基准标准字段：在线建表时可一键引入规范的审计字段（id, created_at, updated_at, is_deleted 等）。"
            type="info"
            show-icon
            :closable="false"
            class="jnpf-banner-tip"
          />

          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="handleCreateStandardField"
              >
                <el-icon><Plus /></el-icon> 新增基准字段
              </el-button>
            </div>
            <div class="right-tools">
              <el-button
                circle
                size="small"
                @click="fetchStandardFields"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingStandard"
            :data="standardFieldsList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="65"
              align="center"
            />
            <el-table-column
              prop="field_name"
              label="字段名称"
              width="160"
            >
              <template #default="{ row }">
                <span class="type-code-tag">{{ row.field_name }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="field_comment"
              label="字段说明"
              min-width="160"
            />
            <el-table-column
              prop="data_type_code"
              label="基准类型"
              width="130"
            >
              <template #default="{ row }">
                <el-tag
                  type="warning"
                  size="small"
                >
                  {{ row.data_type_code }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="is_primary"
              label="主键"
              width="80"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  v-if="row.is_primary"
                  type="danger"
                  size="small"
                >
                  PK
                </el-tag>
                <span v-else>-</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="is_nullable"
              label="允许空"
              width="90"
              align="center"
            >
              <template #default="{ row }">
                <span :style="{ color: row.is_nullable ? '#52c41a' : '#f5222d' }">
                  {{ row.is_nullable ? 'YES' : 'NO' }}
                </span>
              </template>
            </el-table-column>
            <el-table-column
              prop="default_value"
              label="默认值"
              width="160"
            />
            <el-table-column
              prop="is_system"
              label="类型"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.is_system ? 'primary' : 'success'"
                  size="small"
                >
                  {{ row.is_system ? '系统规范' : '自定义' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="130"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="handleEditStandardField(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  :disabled="row.is_system"
                  @click="handleDeleteStandardField(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- ==================== 5. 数据连接 (Data Connections) ==================== -->
        <div
          v-else-if="activeNav === 'connections'"
          class="pane-wrapper"
        >
          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="handleCreateDataSource"
              >
                <el-icon><Plus /></el-icon> 新建数据连接
              </el-button>
            </div>
            <div class="right-tools">
              <el-button
                circle
                size="small"
                @click="fetchDataSources"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <div class="ds-cards-grid">
            <div
              v-for="ds in dataSourcesList"
              :key="ds.id"
              class="ds-card"
            >
              <div class="ds-header">
                <div class="ds-title-box">
                  <div class="ds-icon">
                    🐘
                  </div>
                  <div>
                    <div class="ds-name">
                      {{ ds.name }}
                    </div>
                    <div class="ds-code">
                      {{ ds.code }}
                    </div>
                  </div>
                </div>
                <el-tag
                  v-if="ds.is_default"
                  type="success"
                  size="small"
                  effect="dark"
                >
                  默认主库
                </el-tag>
                <el-tag
                  v-else
                  type="info"
                  size="small"
                >
                  外部数据源
                </el-tag>
              </div>

              <div class="ds-body">
                <div class="ds-info-row">
                  <span class="ds-label">类型:</span>
                  <span class="ds-val">PostgreSQL</span>
                </div>
                <div class="ds-info-row">
                  <span class="ds-label">主机:</span>
                  <span class="ds-val">{{ ds.host }}:{{ ds.port }}</span>
                </div>
                <div class="ds-info-row">
                  <span class="ds-label">数据库:</span>
                  <span class="ds-val">{{ ds.database_name }}</span>
                </div>
                <div class="ds-info-row">
                  <span class="ds-label">用户名:</span>
                  <span class="ds-val">{{ ds.username }}</span>
                </div>
              </div>

              <div class="ds-footer">
                <el-button
                  type="primary"
                  size="small"
                  link
                  @click="testDataSourceConn(ds)"
                >
                  <el-icon><Connection /></el-icon> 测试连接
                </el-button>
                <el-button
                  type="primary"
                  size="small"
                  link
                  @click="handleEditDataSource(ds)"
                >
                  编辑
                </el-button>
                <el-button
                  v-if="!ds.is_default"
                  type="danger"
                  size="small"
                  link
                  @click="handleDeleteDataSource(ds)"
                >
                  删除
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- ==================== 6. 数据建模 (Data Modeling - 100% 复刻 JNPF 截图 1 与 截图 2) ==================== -->
        <div
          v-else-if="activeNav === 'modeling'"
          class="pane-wrapper"
        >
          <!-- 6.1 列表视图 (截图 1) -->
          <div
            v-if="modelingMode === 'list'"
            class="modeling-list-view"
          >
            <div class="jnpf-search-header">
              <div class="search-form-row">
                <div class="search-item">
                  <span class="search-label">关键词</span>
                  <el-input
                    v-model="tableKeyword"
                    placeholder="请输入关键词"
                    clearable
                    style="width: 220px;"
                    size="small"
                    @keyup.enter="fetchTables"
                    @clear="fetchTables"
                  />
                </div>

                <div class="search-item">
                  <span class="search-label">数据连接</span>
                  <el-select
                    v-model="selectedConn"
                    size="small"
                    style="width: 200px;"
                  >
                    <el-option
                      label="默认数据库 (PostgreSQL)"
                      value="default"
                    />
                  </el-select>
                </div>

                <el-button
                  type="primary"
                  size="small"
                  @click="fetchTables"
                >
                  <el-icon><Search /></el-icon> 查询
                </el-button>
                <el-button
                  size="small"
                  @click="resetTableSearch"
                >
                  重置
                </el-button>
              </div>

              <div class="action-btn-row">
                <el-button
                  v-permission="['datacenter:table:create']"
                  type="primary"
                  size="small"
                  @click="openCreateTableView"
                >
                  <el-icon><Plus /></el-icon> 新建
                </el-button>
                <el-button
                  size="small"
                  @click="handleImportTable"
                >
                  <el-icon><Upload /></el-icon> 导入
                </el-button>

                <div class="right-icon-tools">
                  <el-button
                    circle
                    size="small"
                    @click="fetchTables"
                  >
                    <el-icon><Refresh /></el-icon>
                  </el-button>
                </div>
              </div>
            </div>

            <el-table
              v-loading="loadingTables"
              :data="tablesList"
              border
              stripe
              style="width: 100%;"
            >
              <el-table-column
                type="expand"
                width="40"
              >
                <template #default="{ row }">
                  <div class="table-expand-preview">
                    <span class="expand-label">物理表名: <b>{{ row.table_name }}</b> ｜ 说明: {{ row.comment || '无' }} ｜ 大小: {{ row.size_str }}</span>
                    <el-button
                      size="small"
                      link
                      type="primary"
                      @click="viewTableData(row)"
                    >
                      点击实时浏览物理数据 ({{ row.rows_count }} 条)
                    </el-button>
                  </div>
                </template>
              </el-table-column>
              <el-table-column
                type="index"
                label="序号"
                width="65"
                align="center"
              />
              <el-table-column
                prop="table_name"
                label="表名"
                min-width="220"
              >
                <template #default="{ row }">
                  <span class="table-name-highlight">{{ row.table_name }}</span>
                </template>
              </el-table-column>
              <el-table-column
                prop="comment"
                label="说明"
                min-width="260"
              >
                <template #default="{ row }">
                  <span class="table-comment-text">{{ row.comment || '-' }}</span>
                </template>
              </el-table-column>
              <el-table-column
                label="操作"
                width="220"
                align="center"
              >
                <template #default="{ row }">
                  <el-button
                    v-permission="['datacenter:table:edit']"
                    type="primary"
                    link
                    size="small"
                    @click="openEditTableView(row)"
                  >
                    编辑
                  </el-button>
                  <el-button
                    v-permission="['datacenter:table:delete']"
                    type="danger"
                    link
                    size="small"
                    @click="handleDeleteTable(row)"
                  >
                    删除
                  </el-button>
                  <el-dropdown
                    trigger="click"
                    @command="(cmd: string) => handleTableMoreCmd(cmd, row)"
                  >
                    <el-button
                      type="primary"
                      link
                      size="small"
                      style="margin-left: 8px;"
                    >
                      更多 <el-icon class="el-icon--right">
                        <ArrowDown />
                      </el-icon>
                    </el-button>
                    <template #dropdown>
                      <el-dropdown-menu>
                        <el-dropdown-item command="data">
                          <el-icon><View /></el-icon> 数据浏览
                        </el-dropdown-item>
                        <el-dropdown-item command="struct">
                          <el-icon><Document /></el-icon> 查看字段元数据
                        </el-dropdown-item>
                      </el-dropdown-menu>
                    </template>
                  </el-dropdown>
                </template>
              </el-table-column>
            </el-table>
          </div>

          <!-- 6.2 在线编辑/设计表结构工作台 (截图 2 沉浸式全功能设计器) -->
          <div
            v-else-if="modelingMode === 'edit'"
            class="modeling-edit-view"
          >
            <!-- 顶部操作条 -->
            <div class="edit-view-header">
              <div class="header-left">
                <el-button
                  link
                  @click="modelingMode = 'list'"
                >
                  <el-icon :size="18">
                    <Back />
                  </el-icon>
                </el-button>
                <span class="view-title">{{ isCreateNewTable ? '新建' : '编辑' }}</span>
              </div>
              <div class="header-right">
                <el-button
                  type="primary"
                  size="small"
                  :loading="savingTable"
                  @click="submitSaveTable"
                >
                  确定
                </el-button>
                <el-button
                  size="small"
                  @click="modelingMode = 'list'"
                >
                  取消
                </el-button>
              </div>
            </div>

            <!-- 表基础信息属性栏 -->
            <div class="table-meta-bar">
              <div class="meta-field">
                <span class="required-star">*</span>
                <span class="field-label">表名称</span>
                <el-input
                  v-model="editTableForm.table_name"
                  :disabled="!isCreateNewTable"
                  placeholder="如 amc_asset_info"
                  style="width: 260px;"
                  size="small"
                />
              </div>

              <div class="meta-field">
                <span class="required-star">*</span>
                <span class="field-label">表说明</span>
                <el-input
                  v-model="editTableForm.comment"
                  placeholder="如 资产信息"
                  style="width: 320px;"
                  size="small"
                />
              </div>
            </div>

            <!-- 字段设置区域 -->
            <div class="field-setting-section">
              <div class="section-top">
                <span class="section-title">字段设置</span>
                
                <el-dropdown @command="handleQuickInsertField">
                  <el-button
                    size="small"
                    type="default"
                  >
                    常用字段 <el-icon class="el-icon--right">
                      <ArrowDown />
                    </el-icon>
                  </el-button>
                  <template #dropdown>
                    <el-dropdown-menu>
                      <el-dropdown-item command="id">
                        自然主键 (f_id / bigint)
                      </el-dropdown-item>
                      <el-dropdown-item command="created_at">
                        创建时间 (created_at / datetime)
                      </el-dropdown-item>
                      <el-dropdown-item command="updated_at">
                        更新时间 (updated_at / datetime)
                      </el-dropdown-item>
                      <el-dropdown-item command="created_by">
                        创建人 (created_by / varchar)
                      </el-dropdown-item>
                      <el-dropdown-item command="is_deleted">
                        软删除标记 (is_deleted / boolean)
                      </el-dropdown-item>
                      <el-dropdown-item command="status">
                        状态 (status / int)
                      </el-dropdown-item>
                      <el-dropdown-item command="notes">
                        备注说明 (notes / text)
                      </el-dropdown-item>
                      <el-dropdown-item
                        command="all_audit"
                        divided
                      >
                        一键引入全部标准审计字段
                      </el-dropdown-item>
                    </el-dropdown-menu>
                  </template>
                </el-dropdown>
              </div>

              <!-- 字段编辑表格 (完美复刻截图 2) -->
              <el-table
                :data="editTableForm.columns"
                border
                stripe
                style="width: 100%;"
                class="columns-edit-table"
              >
                <el-table-column
                  label="拖动"
                  width="55"
                  align="center"
                >
                  <template #default>
                    <el-icon class="drag-icon">
                      <Rank />
                    </el-icon>
                  </template>
                </el-table-column>
                <el-table-column
                  type="index"
                  label="序号"
                  width="60"
                  align="center"
                />
                <el-table-column
                  label="列名"
                  min-width="170"
                >
                  <template #default="{ row }">
                    <el-input
                      v-model="row.name"
                      size="small"
                      placeholder="如 f_asset_name"
                    />
                  </template>
                </el-table-column>
                <el-table-column
                  label="类型"
                  width="140"
                >
                  <template #default="{ row }">
                    <el-select
                      v-model="row.base_type"
                      size="small"
                      style="width: 100%;"
                    >
                      <el-option
                        label="字符串"
                        value="varchar"
                      />
                      <el-option
                        label="整型"
                        value="int"
                      />
                      <el-option
                        label="长整形"
                        value="bigint"
                      />
                      <el-option
                        label="浮点型"
                        value="float"
                      />
                      <el-option
                        label="小数类型"
                        value="decimal"
                      />
                      <el-option
                        label="日期类型"
                        value="datetime"
                      />
                      <el-option
                        label="文本"
                        value="text"
                      />
                      <el-option
                        label="布尔型"
                        value="boolean"
                      />
                      <el-option
                        label="JSON对象"
                        value="jsonb"
                      />
                    </el-select>
                  </template>
                </el-table-column>
                <el-table-column
                  label="长度"
                  width="100"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-input-number
                      v-if="row.base_type === 'varchar'"
                      v-model="row.length"
                      size="small"
                      :min="1"
                      :max="4000"
                      :controls="false"
                      style="width: 100%;"
                    />
                    <span
                      v-else
                      class="text-gray-default"
                    >默认</span>
                  </template>
                </el-table-column>
                <el-table-column
                  label="是否主键"
                  width="90"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-checkbox v-model="row.is_primary" />
                  </template>
                </el-table-column>
                <el-table-column
                  label="自增长ID"
                  width="90"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-checkbox v-model="row.is_auto_increment" />
                  </template>
                </el-table-column>
                <el-table-column
                  label="允许空"
                  width="85"
                  align="center"
                >
                  <template #default="{ row }">
                    <el-checkbox v-model="row.is_nullable" />
                  </template>
                </el-table-column>
                <el-table-column
                  label="说明"
                  min-width="200"
                >
                  <template #default="{ row }">
                    <el-input
                      v-model="row.comment"
                      size="small"
                      placeholder="如 资产名称"
                    />
                  </template>
                </el-table-column>
                <el-table-column
                  label="操作"
                  width="70"
                  align="center"
                >
                  <template #default="{ $index }">
                    <el-button
                      type="danger"
                      link
                      size="small"
                      @click="editTableForm.columns.splice($index, 1)"
                    >
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </template>
                </el-table-column>
              </el-table>

              <!-- 底部添加行按钮 -->
              <div class="add-row-bar">
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="addNewFieldRow"
                >
                  <el-icon><Plus /></el-icon> 添加行
                </el-button>
              </div>
            </div>
          </div>
        </div>

        <!-- ==================== 7. 数据集 (Datasets) ==================== -->
        <div
          v-else-if="activeNav === 'datasets'"
          class="pane-wrapper"
        >
          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="openCreateDatasetDialog"
              >
                <el-icon><Plus /></el-icon> 新建 SQL 数据集
              </el-button>
            </div>
            <div class="right-tools">
              <el-button
                circle
                size="small"
                @click="fetchDatasets"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingDatasets"
            :data="datasetsList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="65"
              align="center"
            />
            <el-table-column
              prop="name"
              label="数据集名称"
              min-width="180"
            >
              <template #default="{ row }">
                <span style="font-weight: 600;">{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="code"
              label="数据集编码"
              width="180"
            >
              <template #default="{ row }">
                <span class="type-code-tag">{{ row.code }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="data_source_name"
              label="所属数据源"
              width="160"
            />
            <el-table-column
              prop="description"
              label="说明"
              min-width="200"
            />
            <el-table-column
              label="操作"
              width="200"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="success"
                  link
                  size="small"
                  @click="debugDataset(row)"
                >
                  <el-icon><VideoPlay /></el-icon> 执行调试
                </el-button>
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="handleEditDataset(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  @click="handleDeleteDataset(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <!-- ==================== 8. 数据服务 (Data Services) ==================== -->
        <div
          v-else-if="activeNav === 'services'"
          class="pane-wrapper"
        >
          <div class="pane-toolbar">
            <div class="left-tools">
              <el-button
                type="primary"
                size="small"
                @click="openCreateServiceDialog"
              >
                <el-icon><Plus /></el-icon> 发布数据服务 API
              </el-button>
            </div>
            <div class="right-tools">
              <el-button
                circle
                size="small"
                @click="fetchDataServices"
              >
                <el-icon><Refresh /></el-icon>
              </el-button>
            </div>
          </div>

          <el-table
            v-loading="loadingServices"
            :data="dataServicesList"
            border
            stripe
            style="width: 100%;"
          >
            <el-table-column
              type="index"
              label="序号"
              width="65"
              align="center"
            />
            <el-table-column
              prop="name"
              label="接口服务名称"
              min-width="180"
            >
              <template #default="{ row }">
                <span style="font-weight: 600;">{{ row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column
              prop="path"
              label="API 访问路径"
              min-width="260"
            >
              <template #default="{ row }">
                <el-tag
                  type="info"
                  size="small"
                  class="path-tag"
                >
                  {{ row.method }} {{ row.path }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              prop="dataset_name"
              label="关联数据集"
              width="180"
            />
            <el-table-column
              prop="status"
              label="状态"
              width="100"
              align="center"
            >
              <template #default="{ row }">
                <el-tag
                  :type="row.status === 1 ? 'success' : 'danger'"
                  size="small"
                >
                  {{ row.status === 1 ? '已发布' : '已停用' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column
              label="操作"
              width="220"
              align="center"
            >
              <template #default="{ row }">
                <el-button
                  type="success"
                  link
                  size="small"
                  @click="invokeServiceOnline(row)"
                >
                  <el-icon><Promotion /></el-icon> 在线调用
                </el-button>
                <el-button
                  type="primary"
                  link
                  size="small"
                  @click="handleEditService(row)"
                >
                  编辑
                </el-button>
                <el-button
                  type="danger"
                  link
                  size="small"
                  @click="handleDeleteService(row)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </div>

    <!-- ==================== 弹窗 1: 基准数据类型 Dialog ==================== -->
    <el-dialog
      v-model="dataTypeDialogVisible"
      :title="isEditDataType ? '编辑基准数据类型' : '新建基准数据类型'"
      width="500px"
    >
      <el-form
        :model="dataTypeForm"
        label-width="130px"
      >
        <el-form-item
          label="类型标识"
          required
        >
          <el-input
            v-model="dataTypeForm.code"
            :disabled="isEditDataType"
            placeholder="如 int, varchar, jsonb"
          />
        </el-form-item>
        <el-form-item
          label="类型描述"
          required
        >
          <el-input
            v-model="dataTypeForm.name"
            placeholder="如 整型, 字符串"
          />
        </el-form-item>
        <el-form-item
          label="PostgreSQL 物理类型"
          required
        >
          <el-input
            v-model="dataTypeForm.pg_type"
            placeholder="如 INTEGER, VARCHAR, NUMERIC"
          />
        </el-form-item>
        <el-form-item label="指定长度">
          <el-switch
            v-model="dataTypeForm.length_required"
            active-text="需要"
            inactive-text="否"
          />
        </el-form-item>
        <el-form-item label="指定精度">
          <el-switch
            v-model="dataTypeForm.precision_required"
            active-text="需要"
            inactive-text="否"
          />
        </el-form-item>
        <el-form-item label="说明备注">
          <el-input
            v-model="dataTypeForm.notes"
            type="textarea"
            :rows="2"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dataTypeDialogVisible = false">
          取消
        </el-button>
        <el-button
          type="primary"
          @click="submitDataTypeForm"
        >
          确定保存
        </el-button>
      </template>
    </el-dialog>

    <!-- ==================== 弹窗 2: 查看物理表结构 Dialog ==================== -->
    <el-dialog
      v-model="tableStructDialogVisible"
      :title="`物理表结构元数据: [${currentViewingTable}]`"
      width="860px"
    >
      <el-table
        v-loading="loadingColumns"
        :data="currentTableColumns"
        border
        stripe
        height="400"
      >
        <el-table-column
          type="index"
          label="序号"
          width="55"
          align="center"
        />
        <el-table-column
          prop="name"
          label="列名"
          width="160"
        >
          <template #default="{ row }">
            <span style="font-weight: 600; font-family: monospace;">{{ row.name }}</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="comment"
          label="列注释说明"
          min-width="160"
        />
        <el-table-column
          prop="pg_type"
          label="物理类型"
          width="160"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="info"
            >
              {{ row.pg_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="base_type"
          label="映射基准类型"
          width="120"
        >
          <template #default="{ row }">
            <el-tag
              size="small"
              type="warning"
            >
              {{ row.base_type }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column
          prop="is_primary"
          label="主键"
          width="75"
          align="center"
        >
          <template #default="{ row }">
            <el-tag
              v-if="row.is_primary"
              type="danger"
              size="small"
            >
              PK
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column
          prop="is_nullable"
          label="允许空"
          width="85"
          align="center"
        >
          <template #default="{ row }">
            <span :style="{ color: row.is_nullable ? '#52c41a' : '#f5222d' }">
              {{ row.is_nullable ? 'YES' : 'NO' }}
            </span>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>

    <!-- ==================== 弹窗 3: 在线物理表数据浏览 Dialog ==================== -->
    <el-dialog
      v-model="tableDataDialogVisible"
      :title="`表数据在线实时浏览: [${currentViewingTable}]`"
      width="1000px"
      top="6vh"
    >
      <div class="data-browse-toolbar">
        <el-input
          v-model="dataBrowseKeyword"
          placeholder="在文本列中搜索"
          prefix-icon="Search"
          size="small"
          clearable
          style="width: 240px;"
          @keyup.enter="fetchCurrentTableData"
          @clear="fetchCurrentTableData"
        />
        <el-button
          type="primary"
          size="small"
          @click="fetchCurrentTableData"
        >
          <el-icon><Search /></el-icon> 过滤
        </el-button>
        <span class="total-badge">共检索到 {{ currentTableDataTotal }} 条物理数据</span>
      </div>

      <el-table
        v-loading="loadingTableData"
        :data="currentTableDataRows"
        border
        stripe
        height="440"
        style="width: 100%;"
      >
        <el-table-column
          v-for="col in currentTableDataCols"
          :key="col"
          :prop="col"
          :label="col"
          min-width="150"
          show-overflow-tooltip
        />
      </el-table>

      <div
        class="pagination-box"
        style="margin-top: 12px; display: flex; justify-content: flex-end;"
      >
        <el-pagination
          v-model:current-page="dataBrowsePage"
          v-model:page-size="dataBrowseSize"
          :page-sizes="[10, 20, 50]"
          layout="total, prev, pager, next"
          :total="currentTableDataTotal"
          small
          @size-change="fetchCurrentTableData"
          @current-change="fetchCurrentTableData"
        />
      </div>
    </el-dialog>

    <!-- ==================== 弹窗 5: SQL 数据集调试 Dialog ==================== -->
    <el-dialog
      v-model="sqlDebugDialogVisible"
      :title="`SQL 数据集调试: [${currentDataset?.name}]`"
      width="860px"
      top="6vh"
    >
      <div class="sql-debug-box">
        <div class="sql-editor-bar">
          <span class="editor-label">SQL 查询语句:</span>
          <el-button
            type="primary"
            size="small"
            :loading="executingSql"
            @click="executeDebugSql"
          >
            <el-icon><VideoPlay /></el-icon> 运行 SQL 抽取数据
          </el-button>
        </div>
        <el-input
          v-model="debugSqlScript"
          type="textarea"
          :rows="6"
          class="sql-code-area"
        />

        <div
          v-if="sqlDebugResult"
          class="sql-result-box"
        >
          <div class="result-header">
            <span>执行耗时: <b style="color: #52c41a;">{{ sqlDebugResult.cost_ms }} ms</b></span>
            <span>返回行数: <b>{{ sqlDebugResult.total }}</b> 行</span>
          </div>

          <el-table
            :data="sqlDebugResult.items"
            border
            stripe
            height="240"
            style="width: 100%;"
          >
            <el-table-column
              v-for="col in sqlDebugResult.columns"
              :key="col"
              :prop="col"
              :label="col"
              show-overflow-tooltip
            />
          </el-table>
        </div>
      </div>
    </el-dialog>

    <!-- ==================== 弹窗 6: 数据服务 API 在线调用 Dialog ==================== -->
    <el-dialog
      v-model="serviceInvokeDialogVisible"
      :title="`在线调用数据服务 API: [${currentService?.name}]`"
      width="700px"
    >
      <div class="api-invoke-box">
        <div class="api-info-bar">
          <el-tag
            size="large"
            type="success"
          >
            {{ currentService?.method }}
          </el-tag>
          <span class="api-path-text">{{ currentService?.path }}</span>
        </div>

        <div class="api-btn-row">
          <el-button
            type="primary"
            :loading="invokingApi"
            @click="executeApiInvoke"
          >
            <el-icon><Promotion /></el-icon> 发送请求
          </el-button>
        </div>

        <div
          v-if="apiInvokeResponse"
          class="api-resp-box"
        >
          <div class="resp-label">
            HTTP 响应 JSON:
          </div>
          <pre class="json-code-box">{{ JSON.stringify(apiInvokeResponse, null, 2) }}</pre>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '@/api'

// 当前导航视图
const activeNav = ref('base-types')

const handleNavSelect = (index: string) => {
  activeNav.value = index
  if (index === 'base-types') fetchDataTypes()
  else if (index === 'widget-mappings') fetchWidgetMappings()
  else if (index === 'database-mgmt') fetchDbInfo()
  else if (index === 'standard-fields') fetchStandardFields()
  else if (index === 'connections') fetchDataSources()
  else if (index === 'modeling') {
    modelingMode.value = 'list'
    fetchTables()
  }
  else if (index === 'datasets') fetchDatasets()
  else if (index === 'services') fetchDataServices()
}

// ==================== 1. 基准数据类型 ====================
const dataTypesList = ref<any[]>([])
const loadingDataTypes = ref(false)
const dataTypeDialogVisible = ref(false)
const isEditDataType = ref(false)
const dataTypeForm = reactive({
  id: 0,
  code: '',
  name: '',
  pg_type: '',
  length_required: false,
  precision_required: false,
  notes: ''
})

const fetchDataTypes = async () => {
  loadingDataTypes.value = true
  try {
    const res = await api.get('/data-center/data-types')
    dataTypesList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingDataTypes.value = false
  }
}

const handleCreateDataType = () => {
  isEditDataType.value = false
  dataTypeForm.id = 0
  dataTypeForm.code = ''
  dataTypeForm.name = ''
  dataTypeForm.pg_type = 'VARCHAR'
  dataTypeForm.length_required = false
  dataTypeForm.precision_required = false
  dataTypeForm.notes = ''
  dataTypeDialogVisible.value = true
}

const handleEditDataType = (row: any) => {
  isEditDataType.value = true
  dataTypeForm.id = row.id
  dataTypeForm.code = row.code
  dataTypeForm.name = row.name
  dataTypeForm.pg_type = row.pg_type
  dataTypeForm.length_required = row.length_required
  dataTypeForm.precision_required = row.precision_required
  dataTypeForm.notes = row.notes || ''
  dataTypeDialogVisible.value = true
}

const submitDataTypeForm = async () => {
  try {
    if (isEditDataType.value) {
      await api.put(`/data-center/data-types/${dataTypeForm.id}`, dataTypeForm)
      ElMessage.success('基准数据类型更新成功！')
    } else {
      await api.post('/data-center/data-types', dataTypeForm)
      ElMessage.success('基准数据类型创建成功！')
    }
    dataTypeDialogVisible.value = false
    fetchDataTypes()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  }
}

const handleDeleteDataType = (row: any) => {
  ElMessageBox.confirm(`确定要删除基准数据类型 [${row.name}] 吗？`, '删除确认', { type: 'warning' }).then(async () => {
    try {
      await api.delete(`/data-center/data-types/${row.id}`)
      ElMessage.success('基准数据类型已删除')
      fetchDataTypes()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

// ==================== 2. 控件映射 ====================
const widgetMappingsList = ref<any[]>([])
const loadingWidget = ref(false)

const fetchWidgetMappings = async () => {
  loadingWidget.value = true
  try {
    const res = await api.get('/data-center/widget-mappings')
    widgetMappingsList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingWidget.value = false
  }
}

const handleCreateWidgetMapping = () => {
  ElMessage.info('可根据具体表单定制新的控件绑定')
}
const handleEditWidgetMapping = (row: any) => {
  ElMessage.info(`编辑控件映射 [${row.widget_name}]`)
}
const handleDeleteWidgetMapping = async (row: any) => {
  await api.delete(`/data-center/widget-mappings/${row.id}`)
  ElMessage.success('控件映射已删除')
  fetchWidgetMappings()
}

// ==================== 3. 数据库管理 ====================
const dbInfo = ref<any>({})
const loadingDbInfo = ref(false)

const fetchDbInfo = async () => {
  loadingDbInfo.value = true
  try {
    const res = await api.get('/data-center/database-info')
    dbInfo.value = res || {}
    ElMessage.success('数据库状态已更新！')
  } catch (e) {
    console.error(e)
  } finally {
    loadingDbInfo.value = false
  }
}

// ==================== 4. 基准标准字段 ====================
const standardFieldsList = ref<any[]>([])
const loadingStandard = ref(false)

const fetchStandardFields = async () => {
  loadingStandard.value = true
  try {
    const res = await api.get('/data-center/standard-fields')
    standardFieldsList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingStandard.value = false
  }
}

const handleCreateStandardField = () => {
  ElMessage.info('可扩展企业定制标准字段')
}
const handleEditStandardField = (row: any) => {
  ElMessage.info(`查看标准字段 [${row.field_name}]`)
}
const handleDeleteStandardField = async (row: any) => {
  await api.delete(`/data-center/standard-fields/${row.id}`)
  ElMessage.success('基准字段已删除')
  fetchStandardFields()
}

// ==================== 5. 数据连接 ====================
const dataSourcesList = ref<any[]>([])

const fetchDataSources = async () => {
  try {
    const res = await api.get('/data-center/data-sources')
    dataSourcesList.value = res || []
  } catch (e) {
    console.error(e)
  }
}

const testDataSourceConn = async (ds: any) => {
  try {
    const res = await api.post('/data-center/data-sources/test', {
      host: ds.host,
      port: ds.port,
      database_name: ds.database_name,
      username: ds.username,
      password: ds.password || ''
    })
    if (res.success) {
      ElMessage.success(res.message || '连接测试成功！')
    } else {
      ElMessage.warning(res.message)
    }
  } catch (e: any) {
    ElMessage.error('连接失败: ' + (e.response?.data?.detail || e.message))
  }
}

const handleCreateDataSource = () => {
  ElMessage.info('支持添加外部 PostgreSQL 数据库数据源')
}
const handleEditDataSource = (ds: any) => {
  ElMessage.info(`编辑数据源: ${ds.name}`)
}
const handleDeleteDataSource = async (ds: any) => {
  await api.delete(`/data-center/data-sources/${ds.id}`)
  ElMessage.success('数据源已删除')
  fetchDataSources()
}

// ==================== 6. 数据建模 (复刻 JNPF 截图 1 与 截图 2) ====================
const modelingMode = ref<'list' | 'edit'>('list')
const selectedConn = ref('default')
const tablesList = ref<any[]>([])
const loadingTables = ref(false)
const tableKeyword = ref('')

const isCreateNewTable = ref(false)
const savingTable = ref(false)
const editTableForm = reactive({
  table_name: '',
  comment: '',
  columns: [] as any[]
})

const tableStructDialogVisible = ref(false)
const currentViewingTable = ref('')
const currentTableColumns = ref<any[]>([])
const loadingColumns = ref(false)

const tableDataDialogVisible = ref(false)
const currentTableDataRows = ref<any[]>([])
const currentTableDataCols = ref<string[]>([])
const currentTableDataTotal = ref(0)
const loadingTableData = ref(false)
const dataBrowsePage = ref(1)
const dataBrowseSize = ref(20)
const dataBrowseKeyword = ref('')

const fetchTables = async () => {
  loadingTables.value = true
  try {
    const res = await api.get('/data-center/tables', { params: { keyword: tableKeyword.value.trim() || undefined } })
    tablesList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingTables.value = false
  }
}

const resetTableSearch = () => {
  tableKeyword.value = ''
  selectedConn.value = 'default'
  fetchTables()
}

const handleImportTable = () => {
  ElMessage.info('支持从 SQL 脚本或外部数据库反向导入物理表模型')
}

// 打开新建表工作台 (截图 2)
const openCreateTableView = () => {
  isCreateNewTable.value = true
  editTableForm.table_name = ''
  editTableForm.comment = ''
  editTableForm.columns = [
    { name: 'f_id', comment: '自然主键', base_type: 'varchar', length: 50, is_primary: true, is_auto_increment: false, is_nullable: false },
    { name: 'f_name', comment: '名称', base_type: 'varchar', length: 255, is_primary: false, is_auto_increment: false, is_nullable: true }
  ]
  modelingMode.value = 'edit'
}

// 打开编辑表工作台 (截图 2)
const openEditTableView = async (row: any) => {
  isCreateNewTable.value = false
  editTableForm.table_name = row.table_name
  editTableForm.comment = row.comment || ''
  modelingMode.value = 'edit'

  try {
    const cols = await api.get(`/data-center/tables/${row.table_name}/columns`)
    editTableForm.columns = (cols || []).map((c: any) => ({
      name: c.name,
      comment: c.comment || '',
      base_type: c.base_type || 'varchar',
      length: c.length || (c.base_type === 'varchar' ? 255 : null),
      is_primary: c.is_primary || false,
      is_auto_increment: c.name === 'id' || c.is_primary,
      is_nullable: c.is_nullable !== undefined ? c.is_nullable : true
    }))
  } catch (e) {
    console.error(e)
  }
}

// 在编辑表格末尾添加新行
const addNewFieldRow = () => {
  editTableForm.columns.push({
    name: '',
    comment: '',
    base_type: 'varchar',
    length: 255,
    is_primary: false,
    is_auto_increment: false,
    is_nullable: true
  })
}

// 常用字段快捷注入
const handleQuickInsertField = (cmd: string) => {
  if (cmd === 'id') {
    editTableForm.columns.push({ name: 'f_id', comment: '自然主键', base_type: 'varchar', length: 50, is_primary: true, is_auto_increment: false, is_nullable: false })
  } else if (cmd === 'created_at') {
    editTableForm.columns.push({ name: 'created_at', comment: '创建时间', base_type: 'datetime', is_primary: false, is_auto_increment: false, is_nullable: false })
  } else if (cmd === 'updated_at') {
    editTableForm.columns.push({ name: 'updated_at', comment: '更新时间', base_type: 'datetime', is_primary: false, is_auto_increment: false, is_nullable: false })
  } else if (cmd === 'created_by') {
    editTableForm.columns.push({ name: 'created_by', comment: '创建人', base_type: 'varchar', length: 50, is_primary: false, is_auto_increment: false, is_nullable: true })
  } else if (cmd === 'is_deleted') {
    editTableForm.columns.push({ name: 'is_deleted', comment: '软删除标记', base_type: 'boolean', is_primary: false, is_auto_increment: false, is_nullable: false })
  } else if (cmd === 'status') {
    editTableForm.columns.push({ name: 'status', comment: '业务状态', base_type: 'int', is_primary: false, is_auto_increment: false, is_nullable: true })
  } else if (cmd === 'notes') {
    editTableForm.columns.push({ name: 'notes', comment: '备注说明', base_type: 'text', is_primary: false, is_auto_increment: false, is_nullable: true })
  } else if (cmd === 'all_audit') {
    const list = [
      { name: 'created_at', comment: '创建时间', base_type: 'datetime', is_primary: false, is_auto_increment: false, is_nullable: false },
      { name: 'updated_at', comment: '更新时间', base_type: 'datetime', is_primary: false, is_auto_increment: false, is_nullable: false },
      { name: 'created_by', comment: '创建人', base_type: 'varchar', length: 50, is_primary: false, is_auto_increment: false, is_nullable: true },
      { name: 'is_deleted', comment: '软删除标记', base_type: 'boolean', is_primary: false, is_auto_increment: false, is_nullable: false },
      { name: 'status', comment: '业务状态', base_type: 'int', is_primary: false, is_auto_increment: false, is_nullable: true }
    ]
    list.forEach(item => {
      if (!editTableForm.columns.some(c => c.name === item.name)) {
        editTableForm.columns.push(item)
      }
    })
    ElMessage.success('已引入全套企业标准审计字段！')
  }
}

// 提交保存表设计
const submitSaveTable = async () => {
  if (!editTableForm.table_name.trim()) {
    ElMessage.warning('请输入表名称')
    return
  }
  savingTable.value = true
  try {
    if (isCreateNewTable.value) {
      await api.post('/data-center/tables', {
        table_name: editTableForm.table_name.trim(),
        comment: editTableForm.comment.trim(),
        columns: editTableForm.columns.map(c => ({
          ...c,
          is_nullable: c.is_nullable
        }))
      })
      ElMessage.success(`物理数据表 [${editTableForm.table_name}] 创建成功！`)
    } else {
      await api.put(`/data-center/tables/${editTableForm.table_name.trim()}`, {
        comment: editTableForm.comment.trim(),
        columns: editTableForm.columns.map(c => ({
          ...c,
          is_nullable: c.is_nullable
        }))
      })
      ElMessage.success(`物理数据表 [${editTableForm.table_name}] 结构已更新保存！`)
    }
    modelingMode.value = 'list'
    fetchTables()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '保存失败')
  } finally {
    savingTable.value = false
  }
}

const handleDeleteTable = (row: any) => {
  ElMessageBox.confirm(`确定要删除物理数据表 [${row.table_name}] 吗？此操作将执行 DROP TABLE 且不可逆！`, '警告', {
    type: 'warning',
    confirmButtonText: '确定删除',
    confirmButtonClass: 'el-button--danger'
  }).then(async () => {
    try {
      await api.delete(`/data-center/tables/${row.table_name}`)
      ElMessage.success('物理表已删除')
      fetchTables()
    } catch (e: any) {
      ElMessage.error(e.response?.data?.detail || '删除失败')
    }
  })
}

const handleTableMoreCmd = (cmd: string, row: any) => {
  if (cmd === 'data') viewTableData(row)
  else if (cmd === 'struct') viewTableStructure(row)
}

const viewTableStructure = async (row: any) => {
  currentViewingTable.value = row.table_name
  tableStructDialogVisible.value = true
  loadingColumns.value = true
  try {
    const res = await api.get(`/data-center/tables/${row.table_name}/columns`)
    currentTableColumns.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingColumns.value = false
  }
}

const viewTableData = async (row: any) => {
  currentViewingTable.value = row.table_name
  dataBrowsePage.value = 1
  dataBrowseKeyword.value = ''
  tableDataDialogVisible.value = true
  fetchCurrentTableData()
}

const fetchCurrentTableData = async () => {
  if (!currentViewingTable.value) return
  loadingTableData.value = true
  try {
    const res = await api.get(`/data-center/tables/${currentViewingTable.value}/data`, {
      params: {
        page: dataBrowsePage.value,
        size: dataBrowseSize.value,
        keyword: dataBrowseKeyword.value.trim() || undefined
      }
    })
    currentTableDataCols.value = res.columns || []
    currentTableDataRows.value = res.items || []
    currentTableDataTotal.value = res.total || 0
  } catch (e) {
    console.error(e)
  } finally {
    loadingTableData.value = false
  }
}

// ==================== 7. 数据集 ====================
const datasetsList = ref<any[]>([])
const loadingDatasets = ref(false)
const sqlDebugDialogVisible = ref(false)
const currentDataset = ref<any>(null)
const debugSqlScript = ref('')
const executingSql = ref(false)
const sqlDebugResult = ref<any>(null)

const fetchDatasets = async () => {
  loadingDatasets.value = true
  try {
    const res = await api.get('/data-center/datasets')
    datasetsList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingDatasets.value = false
  }
}

const debugDataset = (row: any) => {
  currentDataset.value = row
  debugSqlScript.value = row.sql_script
  sqlDebugResult.value = null
  sqlDebugDialogVisible.value = true
  executeDebugSql()
}

const executeDebugSql = async () => {
  if (!debugSqlScript.value.trim()) return
  executingSql.value = true
  try {
    const res = await api.post('/data-center/datasets/execute', {
      sql_script: debugSqlScript.value
    })
    sqlDebugResult.value = res
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'SQL 执行失败')
  } finally {
    executingSql.value = false
  }
}

const openCreateDatasetDialog = () => {
  ElMessage.info('可新建自定义 SQL 数据集')
}
const handleEditDataset = (row: any) => {
  debugDataset(row)
}
const handleDeleteDataset = async (row: any) => {
  await api.delete(`/data-center/datasets/${row.id}`)
  ElMessage.success('数据集已删除')
  fetchDatasets()
}

// ==================== 8. 数据服务 ====================
const dataServicesList = ref<any[]>([])
const loadingServices = ref(false)
const serviceInvokeDialogVisible = ref(false)
const currentService = ref<any>(null)
const invokingApi = ref(false)
const apiInvokeResponse = ref<any>(null)

const fetchDataServices = async () => {
  loadingServices.value = true
  try {
    const res = await api.get('/data-center/data-services')
    dataServicesList.value = res || []
  } catch (e) {
    console.error(e)
  } finally {
    loadingServices.value = false
  }
}

const invokeServiceOnline = async (row: any) => {
  currentService.value = row
  apiInvokeResponse.value = null
  serviceInvokeDialogVisible.value = true
  executeApiInvoke()
}

const executeApiInvoke = async () => {
  if (!currentService.value) return
  invokingApi.value = true
  try {
    const res = await api.post(`/data-center/data-services/${currentService.value.id}/invoke`, {})
    apiInvokeResponse.value = res
    ElMessage.success('接口调用成功！')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || '调用失败')
  } finally {
    invokingApi.value = false
  }
}

const openCreateServiceDialog = () => {
  ElMessage.info('可一键发布数据集为 RESTful 接口')
}
const handleEditService = (row: any) => {
  invokeServiceOnline(row)
}
const handleDeleteService = async (row: any) => {
  await api.delete(`/data-center/data-services/${row.id}`)
  ElMessage.success('数据服务已删除')
  fetchDataServices()
}

onMounted(() => {
  fetchDataTypes()
})
</script>

<style scoped>
.datacenter-page {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 110px);
}

.datacenter-container {
  display: flex;
  height: 100%;
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  overflow: hidden;
}

/* 左侧导航 */
.datacenter-nav {
  width: 230px;
  border-right: 1px solid #ebeef5;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.nav-header {
  height: 48px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 600;
  font-size: 14px;
  color: #262626;
  border-bottom: 1px solid #f0f0f0;
  background: #f5f7fa;
}

.nav-menu-scroll {
  flex: 1;
}

.datacenter-menu {
  border-right: none;
  background: transparent;
}

/* 右侧内容工作台 */
.datacenter-content {
  flex: 1;
  padding: 16px 20px;
  overflow-y: auto;
  background: #fff;
}

.pane-wrapper {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.jnpf-banner-tip {
  margin-bottom: 4px;
}

.pane-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.left-tools, .right-tools {
  display: flex;
  align-items: center;
  gap: 10px;
}

.type-code-tag {
  font-family: monospace;
  font-weight: 700;
  color: #1890ff;
}

.table-name-highlight {
  font-family: monospace;
  font-weight: 600;
  color: #262626;
}

.table-comment-text {
  color: #595959;
}

.path-tag {
  font-family: monospace;
  font-size: 12px;
}

/* 数据库管理 */
.db-info-grid {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 800px;
  padding: 10px 0;
}

.db-header-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px;
  background: linear-gradient(135deg, #1890ff10, #52c41a10);
  border-radius: 8px;
  border: 1px solid #91d5ff;
}

.db-logo-box {
  display: flex;
  align-items: center;
  gap: 14px;
}

.pg-badge {
  font-size: 36px;
}

.db-name {
  font-size: 18px;
  font-weight: 700;
  color: #262626;
}

.db-sub {
  font-size: 12px;
  color: #8c8c8c;
  margin-top: 4px;
}

.db-meta-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}

.meta-item {
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  padding: 12px 16px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meta-label {
  font-size: 13px;
  color: #8c8c8c;
}

.meta-val {
  font-size: 13px;
  color: #262626;
  font-weight: 500;
}

/* 数据连接卡片 */
.ds-cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 16px;
}

.ds-card {
  background: #fff;
  border-radius: 8px;
  border: 1px solid #ebeef5;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.05);
  display: flex;
  flex-direction: column;
  transition: all 0.2s ease;
}

.ds-card:hover {
  border-color: #91d5ff;
  box-shadow: 0 2px 8px rgba(24, 144, 255, 0.15);
}

.ds-header {
  padding: 14px 16px;
  border-bottom: 1px solid #f0f0f0;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.ds-title-box {
  display: flex;
  align-items: center;
  gap: 10px;
}

.ds-icon {
  font-size: 24px;
}

.ds-name {
  font-size: 14px;
  font-weight: 600;
  color: #262626;
}

.ds-code {
  font-size: 11px;
  color: #8c8c8c;
  font-family: monospace;
}

.ds-body {
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.ds-info-row {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
}

.ds-label {
  color: #8c8c8c;
}

.ds-val {
  color: #262626;
  font-family: monospace;
}

.ds-footer {
  padding: 10px 16px;
  border-top: 1px solid #f0f0f0;
  background: #fafafa;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

/* ==================== 数据建模 (复刻 JNPF 截图 1 与 截图 2) ==================== */
.modeling-list-view {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.jnpf-search-header {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding-bottom: 6px;
}

.search-form-row {
  display: flex;
  align-items: center;
  gap: 14px;
}

.search-item {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  color: #595959;
}

.search-label {
  white-space: nowrap;
}

.action-btn-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.right-icon-tools {
  margin-left: auto;
}

.table-expand-preview {
  padding: 8px 16px;
  background: #fafafa;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.expand-label {
  font-size: 13px;
  color: #595959;
}

/* 截图 2 编辑设计器样式 */
.modeling-edit-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.edit-view-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 10px;
}

.view-title {
  font-size: 16px;
  font-weight: 600;
  color: #262626;
}

.table-meta-bar {
  display: flex;
  align-items: center;
  gap: 30px;
  background: #fafafa;
  padding: 12px 18px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
}

.meta-field {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
}

.required-star {
  color: #f5222d;
  font-weight: 700;
}

.field-label {
  color: #262626;
  font-weight: 500;
}

.field-setting-section {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.section-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #262626;
}

.drag-icon {
  color: #bfbfbf;
  cursor: grab;
}

.text-gray-default {
  color: #bfbfbf;
  font-size: 12px;
}

.add-row-bar {
  padding: 8px 0;
  display: flex;
}

/* 数据浏览 */
.data-browse-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 12px;
}

.total-badge {
  margin-left: auto;
  font-size: 12px;
  color: #8c8c8c;
}

/* SQL 调试 */
.sql-debug-box {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.sql-editor-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.editor-label {
  font-size: 13px;
  font-weight: 600;
}

.sql-code-area :deep(textarea) {
  font-family: monospace;
  background: #1e1e1e;
  color: #d4d4d4;
  font-size: 13px;
}

.sql-result-box {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: 6px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #595959;
  background: #fafafa;
  padding: 6px 10px;
  border-radius: 4px;
}

/* API 在线调用 */
.api-invoke-box {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.api-info-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #fafafa;
  padding: 10px 14px;
  border-radius: 6px;
  border: 1px solid #ebeef5;
}

.api-path-text {
  font-family: monospace;
  font-weight: 600;
  font-size: 14px;
  color: #262626;
}

.api-btn-row {
  display: flex;
  justify-content: flex-end;
}

.json-code-box {
  background: #1e1e1e;
  color: #69c0ff;
  padding: 12px;
  border-radius: 6px;
  font-size: 12px;
  font-family: monospace;
  max-height: 280px;
  overflow-y: auto;
}
</style>
