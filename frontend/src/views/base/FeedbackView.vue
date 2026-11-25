<template>
  <div class="feedback-board-page">
    <!-- 顶部汇总看板与主操作 -->
    <div class="fb-header-row">
      <div>
        <h2 class="fb-page-title">
          系统问题反馈与公开反馈池
        </h2>
        <p class="fb-page-sub">
          遇到界面报错、权限卡点或操作建议可随时反馈；公开池全员可见，看到相同问题请点击 <b>+1 我也遇到</b>。
        </p>
      </div>
      <div class="fb-header-actions">
        <el-button
          v-if="isDeptStatsVisible"
          type="warning"
          plain
          icon="DataAnalysis"
          @click="openDeptStatsDrawer"
        >
          分部门统计
        </el-button>
        <el-button
          icon="Refresh"
          @click="refreshAll"
        >
          刷新
        </el-button>
        <el-button
          type="primary"
          icon="Plus"
          @click="openNewFeedbackDialog"
        >
          我要提报问题
        </el-button>
      </div>
    </div>

    <!-- 汇总统计卡片 -->
    <div class="fb-kpi-grid">
      <div
        class="kpi-card"
        :class="{ active: scope === 'all' && !filters.status }"
        @click="quickSwitch('all', '')"
      >
        <div class="kpi-num">
          {{ summary.total }}
        </div>
        <div class="kpi-label">
          公开反馈总数
        </div>
      </div>
      <div
        class="kpi-card is-warning"
        :class="{ active: filters.status === 'OPEN' }"
        @click="quickSwitch('all', 'OPEN')"
      >
        <div class="kpi-num">
          {{ summary.open_count }}
        </div>
        <div class="kpi-label">
          待受理
        </div>
      </div>
      <div
        class="kpi-card is-primary"
        :class="{ active: filters.status === 'IN_PROGRESS' }"
        @click="quickSwitch('all', 'IN_PROGRESS')"
      >
        <div class="kpi-num">
          {{ summary.in_progress_count }}
        </div>
        <div class="kpi-label">
          处理中
        </div>
      </div>
      <div
        class="kpi-card is-danger"
        :class="{ active: filters.severity === 'BLOCKER' }"
        @click="quickFilterBlocker"
      >
        <div class="kpi-num">
          {{ summary.blocker_open_count }}
        </div>
        <div class="kpi-label">
          阻断级待办
        </div>
      </div>
      <div
        class="kpi-card is-success"
        :class="{ active: filters.status === 'RESOLVED' }"
        @click="quickSwitch('all', 'RESOLVED')"
      >
        <div class="kpi-num">
          {{ summary.resolved_count }}
        </div>
        <div class="kpi-label">
          已修复待确认
        </div>
      </div>
      <div
        class="kpi-card"
        :class="{ active: scope === 'mine' }"
        @click="quickSwitch('mine', '')"
      >
        <div class="kpi-num">
          {{ summary.my_submitted_count }}
        </div>
        <div class="kpi-label">
          我提报的
        </div>
      </div>
    </div>

    <!-- 主内容卡片 -->
    <el-card
      shadow="never"
      class="fb-main-card"
    >
      <el-tabs
        v-model="scope"
        class="fb-tabs"
        @tab-change="handleScopeChange"
      >
        <el-tab-pane
          label="公开反馈池"
          name="all"
        />
        <el-tab-pane
          :label="`常见问题置顶 (${summary.pinned_count})`"
          name="pinned"
        />
        <el-tab-pane
          label="待处理问题"
          name="todo"
        />
        <el-tab-pane
          :label="`我提报的 (${summary.my_submitted_count})`"
          name="mine"
        />
        <el-tab-pane
          label="我点赞 (+1)"
          name="upvoted"
        />
      </el-tabs>

      <!-- 多维检索筛选条 -->
      <div class="fb-filter-bar">
        <el-input
          v-model="filters.keyword"
          placeholder="搜索单号 (FB-...) / 标题 / 现象 / 提报人..."
          prefix-icon="Search"
          clearable
          style="width: 260px"
          @keyup.enter="handleSearch"
          @clear="handleSearch"
        />
        <el-select
          v-model="filters.module_code"
          placeholder="所属模块"
          clearable
          style="width: 145px"
          @change="handleSearch"
        >
          <el-option
            v-for="m in FEEDBACK_MODULE_OPTIONS"
            :key="m.value"
            :label="m.label"
            :value="m.value"
          />
        </el-select>
        <el-select
          v-model="filters.category"
          placeholder="问题分类"
          clearable
          style="width: 145px"
          @change="handleSearch"
        >
          <el-option
            v-for="c in FEEDBACK_CATEGORY_OPTIONS"
            :key="c.value"
            :label="c.label"
            :value="c.value"
          />
        </el-select>
        <el-select
          v-model="filters.severity"
          placeholder="严重程度"
          clearable
          style="width: 135px"
          @change="handleSearch"
        >
          <el-option
            v-for="s in FEEDBACK_SEVERITY_OPTIONS"
            :key="s.value"
            :label="s.label"
            :value="s.value"
          />
        </el-select>
        <el-select
          v-model="filters.status"
          placeholder="处理状态"
          clearable
          style="width: 135px"
          @change="handleSearch"
        >
          <el-option
            v-for="st in FEEDBACK_STATUS_OPTIONS"
            :key="st.value"
            :label="st.label"
            :value="st.value"
          />
        </el-select>
        <el-select
          v-model="sortBy"
          style="width: 135px"
          @change="handleSearch"
        >
          <el-option
            label="最新提报优先"
            value="latest"
          />
          <el-option
            label="最多 +1 热度"
            value="hot"
          />
          <el-option
            label="最近动态更新"
            value="updated"
          />
        </el-select>
        <el-button
          type="primary"
          @click="handleSearch"
        >
          筛选
        </el-button>
        <el-button @click="resetFilters">
          重置
        </el-button>
        <el-tag
          v-if="filters.reporter_dept"
          closable
          type="primary"
          effect="light"
          @close="clearDeptFilter"
        >
          部门：{{ filters.reporter_dept }}
        </el-tag>
      </div>

      <!-- 公开反馈池工单卡片列表 -->
      <div
        v-loading="loading"
        class="fb-list-wrap"
      >
        <el-empty
          v-if="!loading && items.length === 0"
          description="当前筛选条件下暂无系统问题反馈"
        >
          <el-button
            type="primary"
            @click="openNewFeedbackDialog"
          >
            我要提报一条反馈
          </el-button>
        </el-empty>

        <div
          v-for="item in items"
          :key="item.id"
          class="fb-card"
          :class="{ 'is-pinned': item.is_pinned, 'is-blocker': item.severity === 'BLOCKER' && item.status !== 'CLOSED' }"
          @click="openDetail(item.id)"
        >
          <!-- 左侧 +1 投票列 -->
          <div
            class="fb-vote-col"
            :class="{ 'is-voted': item.has_upvoted }"
            title="我也有这个问题 (+1)"
            @click.stop="handleUpvote(item)"
          >
            <el-icon :size="16">
              <CaretTop />
            </el-icon>
            <span class="vote-num">{{ item.upvote_count }}</span>
            <span class="vote-text">{{ item.has_upvoted ? '已+1' : '+1同问' }}</span>
          </div>

          <!-- 右侧内容主体 -->
          <div class="fb-card-main">
            <div class="fb-card-top">
              <div class="fb-card-tags">
                <el-tag
                  v-if="item.is_pinned"
                  size="small"
                  type="danger"
                  effect="dark"
                >
                  置顶 FAQ
                </el-tag>
                <el-tag
                  size="small"
                  effect="plain"
                  type="info"
                >
                  {{ item.feedback_no }}
                </el-tag>
                <el-tag
                  size="small"
                  :type="getSeverityMeta(item.severity).tagType"
                >
                  {{ getSeverityMeta(item.severity).label }}
                </el-tag>
                <el-tag
                  size="small"
                  effect="light"
                >
                  {{ getModuleLabel(item.module_code) }}
                </el-tag>
                <el-tag
                  size="small"
                  type="info"
                  effect="light"
                >
                  {{ getCategoryLabel(item.category) }}
                </el-tag>
                <el-tag
                  v-if="item.is_mine"
                  size="small"
                  type="success"
                  effect="plain"
                >
                  我提报的
                </el-tag>
              </div>
              <el-tag
                size="small"
                :type="getStatusMeta(item.status).tagType"
                effect="dark"
              >
                {{ getStatusMeta(item.status).label }}
              </el-tag>
            </div>

            <div class="fb-card-title">
              {{ item.title }}
            </div>
            <div class="fb-card-desc">
              {{ item.description }}
            </div>

            <div class="fb-card-meta">
              <span>提报人：<b>{{ item.reporter_name }}</b><template v-if="item.reporter_dept"> ({{ item.reporter_dept }})</template></span>
              <span v-if="item.assignee_name">处理人：<b>{{ item.assignee_name }}</b></span>
              <span v-if="item.page_path">路由：<code>{{ item.page_path }}</code></span>
              <span v-if="item.attachments && item.attachments.length > 0">🖼️ {{ item.attachments.length }} 张截图</span>
              <span>💬 {{ item.comment_count }} 条记录</span>
              <span>{{ item.created_at }}</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 分页 -->
      <div class="fb-pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="size"
          :total="total"
          :page-sizes="[10, 20, 50]"
          layout="total, sizes, prev, pager, next"
          @current-change="fetchList"
          @size-change="handleSearch"
        />
      </div>
    </el-card>

    <!-- 详情与讨论/管理员处置抽屉 -->
    <el-drawer
      v-model="drawerVisible"
      :title="detail ? `${detail.feedback_no} · ${detail.title}` : '反馈详情'"
      :size="isMobile ? '96%' : '740px'"
      destroy-on-close
      @closed="handleDrawerClosed"
    >
      <div
        v-loading="detailLoading"
        class="fb-drawer-body"
      >
        <template v-if="detail">
          <!-- 状态与标签头部 -->
          <div class="drawer-badges-row">
            <el-tag
              v-if="detail.is_pinned"
              type="danger"
              effect="dark"
            >
              置顶 FAQ
            </el-tag>
            <el-tag
              :type="getStatusMeta(detail.status).tagType"
              effect="dark"
            >
              {{ getStatusMeta(detail.status).label }}
            </el-tag>
            <el-tag :type="getSeverityMeta(detail.severity).tagType">
              {{ getSeverityMeta(detail.severity).label }}
            </el-tag>
            <el-tag>{{ getModuleLabel(detail.module_code) }}</el-tag>
            <el-tag type="info">
              {{ getCategoryLabel(detail.category) }}
            </el-tag>
            <div style="flex: 1" />
            <el-button
              size="small"
              :type="detail.has_upvoted ? 'primary' : 'default'"
              @click="handleUpvoteDetail"
            >
              <el-icon><CaretTop /></el-icon>
              <span>{{ detail.has_upvoted ? '已+1 我也遇到' : '+1 我也遇到' }} ({{ detail.upvote_count }})</span>
            </el-button>
          </div>

          <div class="drawer-meta-grid">
            <div>提报人：<b>{{ detail.reporter_name }}</b> {{ detail.reporter_dept ? `(${detail.reporter_dept})` : '' }}</div>
            <div>提报时间：{{ detail.created_at }}</div>
            <div>当前指派：<b>{{ detail.assignee_name || '暂未指派' }}</b></div>
            <div>所在页面：{{ detail.page_title || '-' }} (<code>{{ detail.page_path || '-' }}</code>)</div>
          </div>

          <!-- 问题描述 -->
          <div class="drawer-section">
            <div class="section-title">
              详细现象与复现步骤
            </div>
            <div class="detail-desc-box">
              {{ detail.description }}
            </div>
          </div>

          <!-- 截图展示 -->
          <div
            v-if="detail.attachments && detail.attachments.length > 0"
            class="drawer-section"
          >
            <div class="section-title">
              问题截图 ({{ detail.attachments.length }})
            </div>
            <div class="detail-img-grid">
              <div
                v-for="(att, idx) in detail.attachments"
                :key="att.filename"
                class="detail-img-wrap"
              >
                <el-image
                  v-if="imageObjectUrls[att.url]"
                  :src="imageObjectUrls[att.url]"
                  :preview-src-list="detailPreviewUrls"
                  :initial-index="idx"
                  fit="cover"
                  preview-teleported
                  class="detail-img"
                />
                <div
                  v-else
                  class="detail-img-loading"
                >
                  图片加载中...
                </div>
              </div>
            </div>
          </div>

          <!-- 处理结论高亮提示 -->
          <el-alert
            v-if="detail.resolution_note"
            :type="detail.status === 'REJECTED' ? 'error' : 'success'"
            :closable="false"
            show-icon
            class="drawer-resolution-alert"
          >
            <template #title>
              处理结论 / 解决方案
            </template>
            <div style="white-space: pre-wrap;">
              {{ detail.resolution_note }}
            </div>
          </el-alert>

          <!-- 提报人 / 管理员确认闭环栏 -->
          <div
            v-if="detail.is_mine || canManage"
            class="drawer-confirm-bar"
          >
            <el-button
              v-if="detail.status === 'RESOLVED'"
              type="success"
              @click="handleConfirm('CLOSE')"
            >
              确认已解决并关闭
            </el-button>
            <el-button
              v-else-if="detail.status === 'OPEN' || detail.status === 'IN_PROGRESS'"
              type="success"
              plain
              @click="handleConfirm('CLOSE')"
            >
              问题已自行解决，关闭工单
            </el-button>
            <el-button
              v-if="detail.status === 'RESOLVED' || detail.status === 'CLOSED' || detail.status === 'REJECTED'"
              type="warning"
              plain
              @click="handleConfirm('REOPEN')"
            >
              未解决，重新打开
            </el-button>
          </div>

          <!-- 采集到的上下文与最近接口报错 -->
          <el-collapse
            v-if="detail.context_json"
            class="drawer-context-collapse"
          >
            <el-collapse-item
              title="查看自动采集的终端环境与最近接口报错快照"
              name="ctx"
            >
              <div class="ctx-kv-row">
                <span>接入方式：{{ detail.context_json.client_mode || '-' }}</span>
                <span>移动端：{{ detail.context_json.is_mobile ? '是' : '否' }}</span>
                <span>分辨率：{{ detail.context_json.viewport || '-' }}</span>
                <span>角色：{{ detail.context_json.user_role || '-' }}</span>
              </div>
              <el-table
                v-if="Array.isArray(detail.context_json.recent_errors) && detail.context_json.recent_errors.length > 0"
                :data="detail.context_json.recent_errors"
                size="small"
                border
                style="margin-top: 8px"
              >
                <el-table-column
                  prop="time"
                  label="时间"
                  width="145"
                />
                <el-table-column
                  prop="method"
                  label="方法"
                  width="70"
                />
                <el-table-column
                  prop="url"
                  label="接口路径"
                  min-width="180"
                  show-overflow-tooltip
                />
                <el-table-column
                  prop="code"
                  label="错误码"
                  width="75"
                />
                <el-table-column
                  prop="msg"
                  label="错误信息"
                  min-width="180"
                  show-overflow-tooltip
                />
              </el-table>
              <div
                v-else
                class="ctx-empty-err"
              >
                提报时未附带接口报错日志
              </div>
            </el-collapse-item>
          </el-collapse>

          <!-- 管理员专属处置面板 -->
          <div
            v-if="canManage"
            class="drawer-admin-panel"
          >
            <div class="admin-panel-head">
              <span>管理员处置面板</span>
              <el-button
                type="danger"
                link
                @click="handleDeleteDetail"
              >
                软删除此反馈
              </el-button>
            </div>
            <div class="admin-grid">
              <div class="admin-field">
                <label>处理状态</label>
                <el-select
                  v-model="manageForm.status"
                  style="width: 100%"
                >
                  <el-option
                    v-for="st in FEEDBACK_STATUS_OPTIONS"
                    :key="st.value"
                    :label="st.label"
                    :value="st.value"
                  />
                </el-select>
              </div>
              <div class="admin-field">
                <label>指派处理人</label>
                <el-select
                  v-model="manageForm.assignee_id"
                  filterable
                  clearable
                  placeholder="请选择处理人"
                  style="width: 100%"
                >
                  <el-option
                    label="未指派"
                    :value="0"
                  />
                  <el-option
                    v-for="u in assignees"
                    :key="u.id"
                    :label="`${u.name} (${u.username})`"
                    :value="u.id"
                  />
                </el-select>
              </div>
              <div class="admin-field">
                <label>严重程度</label>
                <el-select
                  v-model="manageForm.severity"
                  style="width: 100%"
                >
                  <el-option
                    v-for="s in FEEDBACK_SEVERITY_OPTIONS"
                    :key="s.value"
                    :label="s.label"
                    :value="s.value"
                  />
                </el-select>
              </div>
              <div class="admin-field">
                <label>置顶为常见问题 (FAQ)</label>
                <div>
                  <el-switch
                    v-model="manageForm.is_pinned"
                    active-text="置顶"
                    inactive-text="普通"
                  />
                </div>
              </div>
            </div>
            <div class="admin-note-row">
              <el-input
                v-model="manageForm.resolution_note"
                type="textarea"
                :rows="2"
                placeholder="填写排查原因、修复版本说明或驳回原因（标记为不采纳/重复时必填）"
              />
              <el-button
                type="primary"
                :loading="managing"
                @click="handleSaveManage"
              >
                保存处置更新并通知提报人
              </el-button>
            </div>
          </div>

          <!-- 讨论与流转时间线 -->
          <div class="drawer-section">
            <div class="section-title">
              讨论与流转记录 ({{ detail.comments.length }})
            </div>

            <div
              v-if="detail.comments.length === 0"
              class="comments-empty"
            >
              暂无补充说明或回复，欢迎在下方发表评论或 Ctrl+V 补充截图
            </div>

            <div
              v-for="c in detail.comments"
              :key="c.id"
              class="comment-item"
              :class="{ 'is-system': c.comment_type !== 'COMMENT' }"
            >
              <div class="comment-head">
                <div class="comment-author-wrap">
                  <b>{{ c.author_name }}</b>
                  <el-tag
                    v-if="c.author_role === 'ADMIN'"
                    size="small"
                    type="danger"
                    effect="light"
                  >
                    管理员
                  </el-tag>
                  <el-tag
                    v-else-if="c.author_role === 'REPORTER'"
                    size="small"
                    type="success"
                    effect="light"
                  >
                    提报人
                  </el-tag>
                  <el-tag
                    v-if="c.comment_type !== 'COMMENT'"
                    size="small"
                    type="info"
                    effect="plain"
                  >
                    状态变更
                  </el-tag>
                </div>
                <span class="comment-time">{{ c.created_at }}</span>
              </div>
              <div class="comment-content">
                {{ c.content }}
              </div>
              <div
                v-if="c.attachments && c.attachments.length > 0"
                class="comment-img-row"
              >
                <div
                  v-for="(att, idx) in c.attachments"
                  :key="att.filename"
                  class="comment-img-wrap"
                >
                  <el-image
                    v-if="imageObjectUrls[att.url]"
                    :src="imageObjectUrls[att.url]"
                    :preview-src-list="getCommentPreviewList(c)"
                    :initial-index="idx"
                    fit="cover"
                    preview-teleported
                    class="comment-img"
                  />
                </div>
              </div>
            </div>

            <!-- 发表评论与 Ctrl+V 贴图区 -->
            <div
              class="comment-composer"
              @paste="handleCommentPaste"
            >
              <el-input
                v-model="commentText"
                type="textarea"
                :rows="3"
                maxlength="3000"
                show-word-limit
                placeholder="补充操作步骤、排查进展或回复同事（支持 Ctrl+V 直接粘贴截图）..."
              />
              <div
                v-if="commentAttachments.length > 0"
                class="comment-upload-thumbs"
              >
                <div
                  v-for="(att, idx) in commentAttachments"
                  :key="att.filename"
                  class="fb-thumb-mini"
                >
                  <el-image
                    v-if="imageObjectUrls[att.url]"
                    :src="imageObjectUrls[att.url]"
                    fit="cover"
                    class="mini-img"
                  />
                  <el-button
                    circle
                    size="small"
                    type="danger"
                    class="mini-del"
                    @click="removeCommentAttachment(idx)"
                  >
                    <el-icon><Close /></el-icon>
                  </el-button>
                </div>
              </div>
              <div class="composer-actions">
                <el-upload
                  action="#"
                  :show-file-list="false"
                  :http-request="handleCommentUpload"
                  :before-upload="handleBeforeCommentUpload"
                  accept="image/png,image/jpeg,image/webp,image/gif"
                  multiple
                >
                  <el-button
                    size="small"
                    plain
                    :loading="commentUploading"
                    :disabled="commentAttachments.length >= MAX_FEEDBACK_ATTACHMENTS"
                  >
                    <el-icon><Picture /></el-icon>
                    <span>添加截图 ({{ commentAttachments.length }}/{{ MAX_FEEDBACK_ATTACHMENTS }})</span>
                  </el-button>
                </el-upload>
                <el-button
                  type="primary"
                  size="small"
                  :loading="commentSubmitting"
                  @click="handleSubmitComment"
                >
                  发表回复
                </el-button>
              </div>
            </div>
          </div>
        </template>
      </div>
    </el-drawer>

    <!-- 仅管理员可见：分部门问题反馈统计抽屉（默认不向普通员工展示） -->
    <el-drawer
      v-if="isDeptStatsVisible"
      v-model="deptStatsVisible"
      title="分部门问题反馈统计（仅管理员可见）"
      :size="isMobile ? '98%' : '920px'"
      destroy-on-close
      @closed="handleDeptDrawerClosed"
    >
      <div
        v-loading="deptStatsLoading"
        class="dept-stats-body"
      >
        <div class="dept-filter-bar">
          <el-select
            v-model="deptQuery.year"
            placeholder="统计年度"
            clearable
            style="width: 130px"
            @change="handleDeptYearChange"
          >
            <el-option
              v-for="yr in deptStats.available_years"
              :key="yr"
              :label="`${yr} 年度`"
              :value="yr"
            />
          </el-select>
          <el-date-picker
            v-model="deptDateRange"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 240px"
            clearable
            @change="handleDeptDateRangeChange"
          />
          <el-select
            v-model="deptQuery.module_code"
            placeholder="所属模块"
            clearable
            style="width: 145px"
            @change="fetchDeptStats"
          >
            <el-option
              v-for="m in FEEDBACK_MODULE_OPTIONS"
              :key="m.value"
              :label="m.label"
              :value="m.value"
            />
          </el-select>
          <el-button
            type="primary"
            @click="fetchDeptStats"
          >
            统计
          </el-button>
          <div style="flex: 1" />
          <el-button
            type="success"
            plain
            :loading="deptExporting"
            @click="handleExportDeptStatsCsv"
          >
            导出统计 CSV
          </el-button>
        </div>

        <div class="dept-kpi-grid">
          <div class="dept-kpi-box">
            <div class="dept-kpi-val">
              {{ deptStats.total_departments }}
            </div>
            <div class="dept-kpi-lbl">
              涉及部门数
            </div>
          </div>
          <div class="dept-kpi-box">
            <div class="dept-kpi-val">
              {{ deptStats.total_feedbacks }}
            </div>
            <div class="dept-kpi-lbl">
              周期总提报数
            </div>
          </div>
          <div class="dept-kpi-box is-primary">
            <div class="dept-kpi-val">
              {{ deptStats.valid_feedbacks }}
            </div>
            <div class="dept-kpi-lbl">
              有效反馈数（剔除不采纳）
            </div>
          </div>
          <div class="dept-kpi-box">
            <div class="dept-kpi-val">
              {{ deptStats.active_reporters_total }}
            </div>
            <div class="dept-kpi-lbl">
              参与提报员工数
            </div>
          </div>
          <div class="dept-kpi-box is-success">
            <div class="dept-kpi-val">
              {{ deptStats.total_upvotes }}
            </div>
            <div class="dept-kpi-lbl">
              获同事 +1 总赞数
            </div>
          </div>
        </div>

        <div
          v-if="deptStats.items.length > 0"
          class="dept-chart-card"
        >
          <div class="section-title">
            各部门问题反馈对比（按有效反馈数排序）
          </div>
          <div
            ref="deptChartRef"
            class="dept-chart-box"
          />
        </div>

        <el-table
          :data="deptStats.items"
          border
          stripe
          size="small"
          empty-text="当前统计周期内暂无反馈数据"
        >
          <el-table-column
            prop="rank"
            label="排名"
            width="62"
            align="center"
          />
          <el-table-column
            label="所属部门"
            min-width="150"
          >
            <template #default="{ row }">
              <div class="dept-name-cell">
                <b>{{ row.dept_name }}</b>
                <span
                  v-if="row.parent_dept_name"
                  class="dept-parent-sub"
                >
                  {{ row.parent_dept_name }}
                </span>
              </div>
            </template>
          </el-table-column>
          <el-table-column
            prop="valid_count"
            label="有效反馈数"
            width="95"
            align="center"
          >
            <template #default="{ row }">
              <el-tag
                size="small"
                type="primary"
                effect="dark"
              >
                {{ row.valid_count }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column
            prop="total_count"
            label="总提报"
            width="72"
            align="center"
          />
          <el-table-column
            label="有效占比"
            width="82"
            align="center"
          >
            <template #default="{ row }">
              {{ row.share_pct }}%
            </template>
          </el-table-column>
          <el-table-column
            label="Bug / 阻断"
            width="95"
            align="center"
          >
            <template #default="{ row }">
              {{ row.bug_count }} / <span style="color: #f56c6c;">{{ row.blocker_count }}</span>
            </template>
          </el-table-column>
          <el-table-column
            prop="suggestion_count"
            label="建议/体验"
            width="86"
            align="center"
          />
          <el-table-column
            prop="resolved_or_closed_count"
            label="已闭环"
            width="72"
            align="center"
          />
          <el-table-column
            prop="total_upvotes"
            label="获 +1 赞"
            width="78"
            align="center"
          />
          <el-table-column
            prop="active_reporters_count"
            label="参与人数"
            width="80"
            align="center"
          />
          <el-table-column
            prop="last_submitted_at"
            label="最近提报"
            width="150"
          />
          <el-table-column
            label="操作"
            width="92"
            fixed="right"
            align="center"
          >
            <template #default="{ row }">
              <el-button
                link
                type="primary"
                size="small"
                @click="filterListByDept(row.dept_name)"
              >
                查看明细
              </el-button>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-drawer>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage, ElMessageBox, type UploadRequestOptions } from 'element-plus'
import { CaretTop, Close, Picture } from '@element-plus/icons-vue'
import * as echarts from 'echarts'
import type { FeedbackAttachmentItem } from '@/api/openapi-client'
import { hasPermission } from '@/directives/permission'
import { useMobile } from '@/composables/useMobile'
import {
  extractClipboardImageFiles,
  FEEDBACK_CATEGORY_OPTIONS,
  FEEDBACK_MODULE_OPTIONS,
  FEEDBACK_SEVERITY_OPTIONS,
  FEEDBACK_STATUS_OPTIONS,
  feedbackApi,
  getCategoryLabel,
  getModuleLabel,
  getSeverityMeta,
  getStatusMeta,
  loadFeedbackImageUrl,
  MAX_FEEDBACK_ATTACHMENTS,
  revokeFeedbackImageUrls,
  validateLocalImageFile,
  type FeedbackAssignee,
  type FeedbackCategory,
  type FeedbackCommentItem,
  type FeedbackDeptStatsResult,
  type FeedbackDetail,
  type FeedbackItem,
  type FeedbackModuleCode,
  type FeedbackSeverity,
  type FeedbackStatus,
  type FeedbackSummary,
} from '@/api/feedback'

const route = useRoute()
const { isMobile } = useMobile()

const canManage = computed(() => hasPermission('system:feedback:handle'))
const isDeptStatsVisible = computed(() => Boolean(summary.value.can_view_dept_stats))

const loading = ref(false)
const scope = ref('all')
const sortBy = ref('latest')
const page = ref(1)
const size = ref(20)
const total = ref(0)
const items = ref<FeedbackItem[]>([])

const filters = reactive<{
  keyword: string
  module_code?: string
  category?: string
  severity?: string
  status?: string
  reporter_dept?: string
}>({
  keyword: '',
  module_code: undefined,
  category: undefined,
  severity: undefined,
  status: undefined,
  reporter_dept: undefined,
})

const summary = ref<FeedbackSummary>({
  total: 0,
  open_count: 0,
  in_progress_count: 0,
  resolved_count: 0,
  closed_count: 0,
  blocker_open_count: 0,
  my_submitted_count: 0,
  pinned_count: 0,
  by_module: {},
  can_view_dept_stats: false,
})

const deptStatsVisible = ref(false)
const deptStatsLoading = ref(false)
const deptExporting = ref(false)
const deptDateRange = ref<[string, string] | null>(null)
const deptQuery = reactive<{
  year?: number
  module_code?: string
}>({
  year: new Date().getFullYear(),
  module_code: undefined,
})
const deptStats = ref<FeedbackDeptStatsResult>({
  total_departments: 0,
  total_feedbacks: 0,
  valid_feedbacks: 0,
  active_reporters_total: 0,
  total_upvotes: 0,
  available_years: [new Date().getFullYear()],
  items: [],
})
const deptChartRef = ref<HTMLElement | null>(null)
let deptChart: echarts.ECharts | null = null

const drawerVisible = ref(false)
const detailLoading = ref(false)
const detail = ref<FeedbackDetail | null>(null)
const assignees = ref<FeedbackAssignee[]>([])
const imageObjectUrls = reactive<Record<string, string>>({})

const managing = ref(false)
const manageForm = reactive<{
  status: FeedbackStatus
  assignee_id: number | undefined
  is_pinned: boolean
  severity: FeedbackSeverity
  category: FeedbackCategory
  module_code: FeedbackModuleCode
  resolution_note: string
}>({
  status: 'OPEN',
  assignee_id: undefined,
  is_pinned: false,
  severity: 'MAJOR',
  category: 'BUG',
  module_code: 'BASE',
  resolution_note: '',
})

const commentText = ref('')
const commentAttachments = ref<FeedbackAttachmentItem[]>([])
const commentUploading = ref(false)
const commentSubmitting = ref(false)

const detailPreviewUrls = computed(() =>
  (detail.value?.attachments || []).map((a) => imageObjectUrls[a.url]).filter((u): u is string => Boolean(u))
)

const getCommentPreviewList = (c: FeedbackCommentItem): string[] =>
  (c.attachments || []).map((a) => imageObjectUrls[a.url]).filter((u): u is string => Boolean(u))

const preloadAttachments = async (attList?: FeedbackAttachmentItem[]) => {
  if (!attList || attList.length === 0) return
  await Promise.all(
    attList.map(async (att) => {
      if (att.url && !imageObjectUrls[att.url]) {
        try {
          imageObjectUrls[att.url] = await loadFeedbackImageUrl(att.url)
        } catch {
          // 忽略个别历史附件加载异常
        }
      }
    })
  )
}

const fetchSummary = async () => {
  try {
    summary.value = await feedbackApi.getSummary()
  } catch {
    // 静默忽略统计异常
  }
}

const fetchList = async () => {
  loading.value = true
  try {
    const res = await feedbackApi.list({
      scope: scope.value,
      keyword: filters.keyword.trim() || undefined,
      module_code: filters.module_code || undefined,
      category: filters.category || undefined,
      severity: filters.severity || undefined,
      status: filters.status || undefined,
      reporter_dept: filters.reporter_dept || undefined,
      sort_by: sortBy.value,
      page: page.value,
      size: size.value,
    })
    items.value = res.items || []
    total.value = res.total || 0
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '获取问题反馈列表失败')
  } finally {
    loading.value = false
  }
}

const refreshAll = async () => {
  await Promise.all([fetchSummary(), fetchList()])
}

const handleSearch = () => {
  page.value = 1
  fetchList()
}

const handleScopeChange = () => {
  page.value = 1
  fetchList()
}

const resetFilters = () => {
  filters.keyword = ''
  filters.module_code = undefined
  filters.category = undefined
  filters.severity = undefined
  filters.status = undefined
  filters.reporter_dept = undefined
  sortBy.value = 'latest'
  page.value = 1
  fetchList()
}

const clearDeptFilter = () => {
  filters.reporter_dept = undefined
  page.value = 1
  fetchList()
}

const quickSwitch = (nextScope: string, nextStatus: string) => {
  scope.value = nextScope
  filters.severity = undefined
  filters.status = nextStatus || undefined
  page.value = 1
  fetchList()
}

const quickFilterBlocker = () => {
  scope.value = 'todo'
  filters.status = undefined
  filters.severity = 'BLOCKER'
  page.value = 1
  fetchList()
}

const openNewFeedbackDialog = () => {
  window.dispatchEvent(new CustomEvent('open-feedback-dialog'))
}

const syncManageFormFromDetail = (d: FeedbackDetail) => {
  manageForm.status = d.status
  manageForm.assignee_id = d.assignee_id ?? 0
  manageForm.is_pinned = d.is_pinned
  manageForm.severity = d.severity
  manageForm.category = d.category
  manageForm.module_code = d.module_code
  manageForm.resolution_note = d.resolution_note || ''
}

const loadAssigneesIfNeeded = async () => {
  if (!canManage.value || assignees.value.length > 0) return
  try {
    assignees.value = await feedbackApi.listAssignees()
  } catch {
    // 非管理员无需读取候选指派人列表
  }
}

const openDetail = async (feedbackId: number) => {
  drawerVisible.value = true
  detailLoading.value = true
  try {
    const data = await feedbackApi.getDetail(feedbackId)
    detail.value = data
    syncManageFormFromDetail(data)
    await loadAssigneesIfNeeded()
    await preloadAttachments(data.attachments)
    for (const c of data.comments || []) {
      await preloadAttachments(c.attachments)
    }
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '加载反馈详情失败')
    drawerVisible.value = false
  } finally {
    detailLoading.value = false
  }
}

const handleDrawerClosed = () => {
  detail.value = null
  commentText.value = ''
  commentAttachments.value = []
}

const handleUpvote = async (item: FeedbackItem) => {
  try {
    const res = await feedbackApi.upvote(item.id)
    item.upvote_count = res.upvote_count
    item.has_upvoted = res.has_upvoted
    if (detail.value && detail.value.id === item.id) {
      detail.value.upvote_count = res.upvote_count
      detail.value.has_upvoted = res.has_upvoted
    }
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '点赞操作失败')
  }
}

const handleUpvoteDetail = async () => {
  if (!detail.value) return
  const res = await feedbackApi.upvote(detail.value.id)
  detail.value.upvote_count = res.upvote_count
  detail.value.has_upvoted = res.has_upvoted
  const matched = items.value.find((i) => i.id === detail.value?.id)
  if (matched) {
    matched.upvote_count = res.upvote_count
    matched.has_upvoted = res.has_upvoted
  }
}

const handleSaveManage = async () => {
  if (!detail.value) return
  if (manageForm.status === 'REJECTED' && !manageForm.resolution_note.trim()) {
    ElMessage.warning('标记为不采纳或重复问题时，必须填写处理结论或说明')
    return
  }
  managing.value = true
  try {
    const updated = await feedbackApi.manage(detail.value.id, {
      status: manageForm.status,
      assignee_id: manageForm.assignee_id,
      is_pinned: manageForm.is_pinned,
      severity: manageForm.severity,
      category: manageForm.category,
      module_code: manageForm.module_code,
      resolution_note: manageForm.resolution_note.trim(),
    })
    detail.value = updated
    syncManageFormFromDetail(updated)
    ElMessage.success('已保存处置结果并通知提报人')
    await refreshAll()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '保存处置结果失败')
  } finally {
    managing.value = false
  }
}

const handleConfirm = async (action: 'CLOSE' | 'REOPEN') => {
  if (!detail.value) return
  try {
    let comment: string | undefined
    if (action === 'REOPEN') {
      const promptRes = await ElMessageBox.prompt('请简要说明仍未解决的原因，系统将通知管理员重新跟进：', '重新打开反馈', {
        confirmButtonText: '确认重开',
        cancelButtonText: '取消',
        inputPlaceholder: '可选填补充原因',
      })
      comment = promptRes.value || undefined
    }
    const updated = await feedbackApi.confirm(detail.value.id, { action, comment })
    detail.value = updated
    syncManageFormFromDetail(updated)
    ElMessage.success(action === 'CLOSE' ? '已确认问题解决并关闭' : '已重新打开该反馈并通知管理员')
    await refreshAll()
  } catch (err: any) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(err?.response?.data?.detail || err?.message || '操作失败')
  }
}

const handleDeleteDetail = async () => {
  if (!detail.value) return
  try {
    await ElMessageBox.confirm(`确认删除反馈 ${detail.value.feedback_no} 吗？删除后将从公开反馈池隐藏。`, '删除确认', {
      type: 'warning',
      confirmButtonText: '确定删除',
      cancelButtonText: '取消',
    })
    await feedbackApi.remove(detail.value.id)
    ElMessage.success('反馈已删除')
    drawerVisible.value = false
    await refreshAll()
  } catch (err: any) {
    if (err === 'cancel' || err === 'close') return
    ElMessage.error(err?.response?.data?.detail || err?.message || '删除失败')
  }
}

const uploadCommentImage = async (file: File) => {
  if (commentAttachments.value.length >= MAX_FEEDBACK_ATTACHMENTS) {
    ElMessage.warning(`单条评论最多附带 ${MAX_FEEDBACK_ATTACHMENTS} 张截图`)
    return
  }
  const invalidMsg = validateLocalImageFile(file)
  if (invalidMsg) {
    ElMessage.warning(invalidMsg)
    return
  }
  commentUploading.value = true
  try {
    const uploaded = await feedbackApi.uploadImage(file)
    commentAttachments.value.push(uploaded)
    imageObjectUrls[uploaded.url] = await loadFeedbackImageUrl(uploaded.url)
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '评论截图上传失败')
  } finally {
    commentUploading.value = false
  }
}

const handleBeforeCommentUpload = (rawFile: File) => {
  const invalidMsg = validateLocalImageFile(rawFile)
  if (invalidMsg) {
    ElMessage.warning(invalidMsg)
    return false
  }
  return commentAttachments.value.length < MAX_FEEDBACK_ATTACHMENTS
}

const handleCommentUpload = async (options: UploadRequestOptions) => {
  await uploadCommentImage(options.file)
}

const handleCommentPaste = async (event: ClipboardEvent) => {
  const files = extractClipboardImageFiles(event)
  if (files.length === 0) return
  event.preventDefault()
  for (const file of files) {
    await uploadCommentImage(file)
  }
}

const removeCommentAttachment = (idx: number) => {
  commentAttachments.value.splice(idx, 1)
}

const handleSubmitComment = async () => {
  if (!detail.value) return
  const content = commentText.value.trim()
  if (!content) {
    ElMessage.warning('请先填写回复或补充说明内容')
    return
  }
  commentSubmitting.value = true
  try {
    const createdComment = await feedbackApi.addComment(detail.value.id, {
      content,
      attachments: commentAttachments.value,
    })
    detail.value.comments.push(createdComment)
    detail.value.comment_count += 1
    await preloadAttachments(createdComment.attachments)
    commentText.value = ''
    commentAttachments.value = []
    ElMessage.success('回复已发表')
    await fetchList()
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '发表评论失败')
  } finally {
    commentSubmitting.value = false
  }
}

const handleGlobalFeedbackSubmitted = () => {
  refreshAll()
}

watch(
  () => route.query.id,
  (idVal) => {
    if (typeof idVal === 'string' && /^\d+$/.test(idVal.trim())) {
      openDetail(Number(idVal.trim()))
    }
  },
  { immediate: true }
)

const buildDeptStatsParams = () => ({
  year: deptQuery.year || undefined,
  start_date: deptDateRange.value?.[0] || undefined,
  end_date: deptDateRange.value?.[1] || undefined,
  module_code: deptQuery.module_code || undefined,
})

const renderDeptChart = async () => {
  await nextTick()
  if (!deptChartRef.value) return
  if (!deptChart) {
    deptChart = echarts.init(deptChartRef.value)
  }
  const rows = deptStats.value.items.slice(0, 12)
  deptChart.setOption({
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['有效反馈数', '总提报数', '获+1赞'], top: 0 },
    grid: { left: 48, right: 20, top: 34, bottom: 36, containLabel: true },
    xAxis: {
      type: 'category',
      data: rows.map((r) => r.dept_name),
      axisLabel: { interval: 0, rotate: rows.length > 5 ? 20 : 0 },
    },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      {
        name: '有效反馈数',
        type: 'bar',
        data: rows.map((r) => r.valid_count),
        itemStyle: { color: '#409eff', borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '总提报数',
        type: 'bar',
        data: rows.map((r) => r.total_count),
        itemStyle: { color: '#94a3b8', borderRadius: [4, 4, 0, 0] },
      },
      {
        name: '获+1赞',
        type: 'line',
        data: rows.map((r) => r.total_upvotes),
        itemStyle: { color: '#67c23a' },
      },
    ],
  })
  deptChart.resize()
}

const fetchDeptStats = async () => {
  if (!isDeptStatsVisible.value) return
  deptStatsLoading.value = true
  try {
    const res = await feedbackApi.getDeptStats(buildDeptStatsParams())
    deptStats.value = res
    if (res.items.length > 0) {
      await renderDeptChart()
    } else if (deptChart) {
      deptChart.dispose()
      deptChart = null
    }
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '获取分部门统计失败')
  } finally {
    deptStatsLoading.value = false
  }
}

const openDeptStatsDrawer = () => {
  if (!isDeptStatsVisible.value) return
  deptStatsVisible.value = true
  fetchDeptStats()
}

const handleDeptYearChange = () => {
  if (deptQuery.year) {
    deptDateRange.value = null
  }
  fetchDeptStats()
}

const handleDeptDateRangeChange = () => {
  if (deptDateRange.value && deptDateRange.value.length === 2) {
    deptQuery.year = undefined
  }
  fetchDeptStats()
}

const handleDeptDrawerClosed = () => {
  if (deptChart) {
    deptChart.dispose()
    deptChart = null
  }
}

const handleExportDeptStatsCsv = async () => {
  deptExporting.value = true
  try {
    const suffix = deptQuery.year ? `${deptQuery.year}年度` : '汇总'
    await feedbackApi.exportDeptStatsCsv(buildDeptStatsParams(), `分部门问题反馈统计_${suffix}.csv`)
    ElMessage.success('已开始下载统计表格')
  } catch (err: any) {
    ElMessage.error(err?.response?.data?.detail || err?.message || '导出失败')
  } finally {
    deptExporting.value = false
  }
}

const filterListByDept = (deptName: string) => {
  deptStatsVisible.value = false
  scope.value = 'all'
  filters.reporter_dept = deptName
  page.value = 1
  fetchList()
}

onMounted(() => {
  refreshAll()
  window.addEventListener('feedback-submitted', handleGlobalFeedbackSubmitted)
})

onBeforeUnmount(() => {
  window.removeEventListener('feedback-submitted', handleGlobalFeedbackSubmitted)
  revokeFeedbackImageUrls()
  if (deptChart) {
    deptChart.dispose()
    deptChart = null
  }
})
</script>

<style scoped>
.feedback-board-page {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.fb-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
}

.fb-page-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #1e293b;
}

.fb-page-sub {
  margin: 4px 0 0;
  font-size: 13px;
  color: #64748b;
}

.fb-header-actions {
  display: flex;
  gap: 8px;
}

.fb-kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, 1fr);
  gap: 12px;
}

@media (max-width: 1100px) {
  .fb-kpi-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (max-width: 640px) {
  .fb-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.kpi-card {
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  padding: 12px 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.kpi-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 8px rgba(64, 158, 255, 0.1);
}

.kpi-card.active {
  border-color: #409eff;
  background: #ecf5ff;
}

.kpi-num {
  font-size: 22px;
  font-weight: 700;
  color: #303133;
}

.kpi-card.is-warning .kpi-num {
  color: #e6a23c;
}

.kpi-card.is-primary .kpi-num {
  color: #409eff;
}

.kpi-card.is-danger .kpi-num {
  color: #f56c6c;
}

.kpi-card.is-success .kpi-num {
  color: #67c23a;
}

.kpi-label {
  margin-top: 2px;
  font-size: 12px;
  color: #909399;
}

.fb-main-card {
  border-radius: 8px;
}

.fb-filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 14px;
}

.fb-list-wrap {
  display: flex;
  flex-direction: column;
  gap: 10px;
  min-height: 200px;
}

.fb-card {
  display: flex;
  gap: 14px;
  padding: 14px;
  border: 1px solid #e4e7ed;
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  transition: all 0.2s;
}

.fb-card:hover {
  border-color: #409eff;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.05);
}

.fb-card.is-pinned {
  background: #fffdf6;
  border-color: #f3d19e;
}

.fb-card.is-blocker {
  border-left: 4px solid #f56c6c;
}

.fb-vote-col {
  width: 66px;
  min-width: 66px;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  background: #f8fafc;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 8px 4px;
  color: #606266;
  user-select: none;
  transition: all 0.2s;
}

.fb-vote-col:hover {
  border-color: #409eff;
  color: #409eff;
}

.fb-vote-col.is-voted {
  background: #ecf5ff;
  border-color: #409eff;
  color: #409eff;
}

.vote-num {
  font-size: 16px;
  font-weight: 700;
  line-height: 1.2;
}

.vote-text {
  font-size: 11px;
  margin-top: 2px;
}

.fb-card-main {
  flex: 1;
  min-width: 0;
}

.fb-card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}

.fb-card-tags {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.fb-card-title {
  margin-top: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
}

.fb-card-desc {
  margin-top: 4px;
  font-size: 13px;
  color: #606266;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  white-space: pre-wrap;
}

.fb-card-meta {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  font-size: 12px;
  color: #909399;
}

.fb-pagination {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}

.fb-drawer-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.drawer-badges-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.drawer-meta-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
  padding: 10px 12px;
  background: #f8fafc;
  border-radius: 6px;
  font-size: 13px;
  color: #606266;
}

.drawer-section {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.detail-desc-box {
  padding: 12px;
  background: #f9fafb;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  font-size: 13px;
  line-height: 1.65;
  color: #303133;
  white-space: pre-wrap;
}

.detail-img-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.detail-img-wrap {
  width: 112px;
  height: 112px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  overflow: hidden;
  background: #f5f7fa;
}

.detail-img {
  width: 100%;
  height: 100%;
  display: block;
}

.detail-img-loading {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  color: #909399;
}

.drawer-confirm-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
}

.ctx-kv-row {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  font-size: 12px;
  color: #606266;
}

.ctx-empty-err {
  margin-top: 6px;
  font-size: 12px;
  color: #909399;
}

.drawer-admin-panel {
  padding: 12px;
  border: 1px solid #d9ecff;
  background: #f4f9ff;
  border-radius: 8px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.admin-panel-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-weight: 600;
  font-size: 14px;
  color: #1f2937;
}

.admin-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.admin-field label {
  display: block;
  margin-bottom: 4px;
  font-size: 12px;
  color: #606266;
}

.admin-note-row {
  display: flex;
  flex-direction: column;
  gap: 8px;
  align-items: flex-end;
}

.comments-empty {
  padding: 12px;
  text-align: center;
  font-size: 13px;
  color: #909399;
  background: #fafafa;
  border-radius: 6px;
}

.comment-item {
  padding: 10px 12px;
  border: 1px solid #ebeef5;
  border-radius: 6px;
  background: #fff;
}

.comment-item.is-system {
  background: #f8fafc;
  border-style: dashed;
}

.comment-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.comment-author-wrap {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
}

.comment-time {
  font-size: 12px;
  color: #909399;
}

.comment-content {
  font-size: 13px;
  line-height: 1.6;
  color: #303133;
  white-space: pre-wrap;
}

.comment-img-row {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.comment-img-wrap {
  width: 84px;
  height: 84px;
  border: 1px solid #dcdfe6;
  border-radius: 6px;
  overflow: hidden;
}

.comment-img {
  width: 100%;
  height: 100%;
  display: block;
}

.comment-composer {
  margin-top: 6px;
  padding: 10px;
  border: 1px solid #dcdfe6;
  border-radius: 8px;
  background: #fafafa;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.comment-upload-thumbs {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.fb-thumb-mini {
  position: relative;
  width: 64px;
  height: 64px;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  overflow: hidden;
}

.mini-img {
  width: 100%;
  height: 100%;
  display: block;
}

.mini-del {
  position: absolute;
  top: 0;
  right: 0;
  transform: scale(0.7);
}

.composer-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.dept-stats-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.dept-filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.dept-kpi-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 10px;
}

@media (max-width: 768px) {
  .dept-kpi-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

.dept-kpi-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 10px 12px;
}

.dept-kpi-val {
  font-size: 20px;
  font-weight: 700;
  color: #1e293b;
}

.dept-kpi-box.is-primary .dept-kpi-val {
  color: #409eff;
}

.dept-kpi-box.is-success .dept-kpi-val {
  color: #67c23a;
}

.dept-kpi-lbl {
  margin-top: 2px;
  font-size: 12px;
  color: #64748b;
}

.dept-chart-card {
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  background: #fff;
}

.dept-chart-box {
  width: 100%;
  height: 260px;
  margin-top: 8px;
}

.dept-name-cell {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
}

.dept-parent-sub {
  font-size: 11px;
  color: #909399;
}
</style>
