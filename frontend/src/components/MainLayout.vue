<template>
  <div class="jnpf-layout">
    <el-container class="layout-container">
      <!-- 1. 左侧经典工业导航侧边栏 (PC端常驻，移动端转为抽屉菜单) -->
      <el-aside
        v-if="!isMobile"
        :width="isCollapse ? '64px' : '230px'"
        class="layout-aside"
      >
        <div
          class="brand-logo"
          :class="{ 'collapsed': isCollapse }"
        >
          <div class="logo-icon">
            <el-icon><Operation /></el-icon>
          </div>
          <span
            v-show="!isCollapse"
            class="logo-text"
          >制造管理系统</span>
        </div>

        <el-scrollbar class="menu-scrollbar">
          <el-menu
            :default-active="activeMenu"
            :collapse="isCollapse"
            :collapse-transition="false"
            router
            class="jnpf-menu"
            background-color="#001529"
            text-color="#c0c4cc"
            active-text-color="#409eff"
          >
            <template
              v-for="item in displayMenus"
              :key="item.path || item.id"
            >
              <!-- 一级目录节点 (含子菜单) -->
              <el-sub-menu
                v-if="item.children && item.children.length > 0"
                :index="item.path || String(item.id)"
              >
                <template #title>
                  <el-icon><component :is="resolveIcon(item.icon)" /></el-icon>
                  <span>{{ item.name }}</span>
                </template>

                <template
                  v-for="sub in item.children"
                  :key="sub.path || sub.id"
                >
                  <!-- 二级内部目录节点 (如: 销售管理 / 生产调度) -->
                  <el-sub-menu
                    v-if="sub.children && sub.children.length > 0"
                    :index="sub.path || String(sub.id)"
                  >
                    <template #title>
                      <el-icon><component :is="resolveIcon(sub.icon)" /></el-icon>
                      <span>{{ sub.name }}</span>
                    </template>
                    <el-menu-item
                      v-for="grand in sub.children"
                      :key="grand.path || grand.id"
                      :index="grand.path"
                    >
                      <el-icon><component :is="resolveIcon(grand.icon)" /></el-icon>
                      <template #title>
                        {{ grand.name }}
                      </template>
                    </el-menu-item>
                  </el-sub-menu>

                  <!-- 二级普通菜单项 -->
                  <el-menu-item
                    v-else
                    :index="sub.path"
                  >
                    <el-icon><component :is="resolveIcon(sub.icon)" /></el-icon>
                    <template #title>
                      {{ sub.name }}
                    </template>
                  </el-menu-item>
                </template>
              </el-sub-menu>

              <!-- 单级菜单节点 -->
              <el-menu-item
                v-else
                :index="item.path || '/'"
              >
                <el-icon><component :is="resolveIcon(item.icon)" /></el-icon>
                <template #title>
                  {{ item.name }}
                </template>
              </el-menu-item>
            </template>
          </el-menu>
        </el-scrollbar>

        <div
          class="aside-footer"
          @click="toggleCollapse"
        >
          <el-icon><component :is="isCollapse ? 'Expand' : 'Fold'" /></el-icon>
          <span
            v-show="!isCollapse"
            class="collapse-text"
          >收起侧边栏</span>
        </div>
      </el-aside>

      <!-- 2. 右侧主体容器 -->
      <el-container class="main-container">
        <!-- 顶栏 Header -->
        <el-header
          height="52px"
          class="layout-header"
        >
          <div class="header-left">
            <el-button
              link
              class="collapse-btn"
              @click="isMobile ? (mobileMenuVisible = !mobileMenuVisible) : toggleCollapse()"
            >
              <el-icon :size="20">
                <component :is="isMobile ? 'Menu' : (isCollapse ? 'Expand' : 'Fold')" />
              </el-icon>
            </el-button>
            <el-breadcrumb
              v-if="!isMobile"
              separator="/"
              class="header-breadcrumb"
            >
              <el-breadcrumb-item :to="{ path: '/' }">
                平台底座
              </el-breadcrumb-item>
              <el-breadcrumb-item>{{ currentRouteTitle }}</el-breadcrumb-item>
            </el-breadcrumb>
            <span
              v-else
              class="mobile-page-title"
            >{{ currentRouteTitle }}</span>
          </div>

          <div class="header-right">
            <!-- 钉钉状态徽章 -->
            <el-tag
              v-if="!isMobile"
              :type="authStore.isDingTalk ? 'success' : 'info'"
              effect="light"
              class="dingtalk-badge"
              round
            >
              <span
                class="status-dot"
                :class="{ 'online': authStore.isDingTalk }"
              />
              {{ authStore.isDingTalk ? '钉钉免登在线' : '外部浏览器访问' }}
            </el-tag>

            <!-- 在线帮助中心与操作手册快捷入口 -->
            <el-button
              v-if="!isMobile"
              type="primary"
              plain
              round
              size="small"
              class="help-entry-btn"
              title="系统帮助与操作手册"
              @click="openHelpCenter"
            >
              <el-icon><QuestionFilled /></el-icon>
              <span>帮助手册</span>
            </el-button>
            <el-button
              v-else
              circle
              class="msg-bell-btn"
              title="帮助手册"
              @click="openHelpCenter"
            >
              <el-icon :size="16">
                <QuestionFilled />
              </el-icon>
            </el-button>

            <!-- 问题反馈与公开反馈池快捷入口 -->
            <el-button
              v-if="!isMobile"
              type="warning"
              plain
              round
              size="small"
              class="help-entry-btn"
              title="提报系统使用问题或查看公开反馈池"
              @click="openFeedbackDialog()"
            >
              <el-icon><ChatDotSquare /></el-icon>
              <span>问题反馈</span>
            </el-button>
            <el-button
              v-else
              circle
              class="msg-bell-btn"
              title="问题反馈"
              @click="openFeedbackDialog()"
            >
              <el-icon :size="16">
                <ChatDotSquare />
              </el-icon>
            </el-button>

            <!-- 消息通知中心快捷入口与未读红点 -->
            <el-badge
              :value="unreadMsgCount"
              :max="99"
              :hidden="unreadMsgCount === 0"
              class="msg-bell-badge"
            >
              <el-button
                circle
                class="msg-bell-btn"
                title="消息通知中心"
                @click="router.push('/messages')"
              >
                <el-icon :size="16">
                  <Bell />
                </el-icon>
              </el-button>
            </el-badge>

            <!-- 数据库标识 -->
            <el-tag
              v-if="!isMobile"
              type="warning"
              effect="plain"
              class="db-badge"
              round
            >
              🐘 PostgreSQL 16
            </el-tag>

            <!-- 用户信息下拉菜单 -->
            <el-dropdown
              trigger="click"
              @command="handleUserCommand"
            >
              <div class="user-profile">
                <el-avatar
                  :size="30"
                  :src="authStore.user?.avatar"
                >
                  {{ authStore.user?.name ? authStore.user.name.charAt(0) : 'U' }}
                </el-avatar>
                <div
                  v-if="!isMobile"
                  class="user-meta"
                >
                  <span class="user-name">{{ authStore.user?.name || '工程师' }}</span>
                  <span class="user-dept">{{ authStore.user?.department || '技术研发中心' }}</span>
                </div>
                <el-icon class="dropdown-icon">
                  <ArrowDown />
                </el-icon>
              </div>

              <template #dropdown>
                <el-dropdown-menu>
                  <el-dropdown-item disabled>
                    <el-icon><User /></el-icon>工号: {{ authStore.user?.username || 'admin' }}
                  </el-dropdown-item>
                  <el-dropdown-item disabled>
                    <el-icon><OfficeBuilding /></el-icon>角色: {{ authStore.user?.role || 'ADMIN' }}
                  </el-dropdown-item>
                  <el-dropdown-item
                    divided
                    command="organize"
                  >
                    <el-icon><OfficeBuilding /></el-icon>组织与用户管理
                  </el-dropdown-item>
                  <el-dropdown-item command="role-permission">
                    <el-icon><Lock /></el-icon>角色与权限管理
                  </el-dropdown-item>
                  <el-dropdown-item command="settings">
                    <el-icon><Setting /></el-icon>系统设置
                  </el-dropdown-item>
                  <el-dropdown-item command="help">
                    <el-icon><QuestionFilled /></el-icon>帮助与操作手册
                  </el-dropdown-item>
                  <el-dropdown-item command="feedback">
                    <el-icon><ChatDotSquare /></el-icon>问题反馈与建议
                  </el-dropdown-item>
                  <el-dropdown-item
                    command="logout"
                    style="color: #f56c6c;"
                  >
                    <el-icon><SwitchButton /></el-icon>退出登录
                  </el-dropdown-item>
                </el-dropdown-menu>
              </template>
            </el-dropdown>
          </div>
        </el-header>

        <!-- 3. JNPF 多标签导航栏 (仅 PC 端显示) -->
        <div
          v-if="!isMobile"
          class="tags-view-container"
        >
          <el-scrollbar class="tags-scrollbar">
            <div class="tags-wrapper">
              <el-tag
                v-for="tag in visitedViews"
                :key="tag.path"
                :closable="visitedViews.length > 1"
                :effect="tag.path === route.path ? 'dark' : 'plain'"
                :type="tag.path === route.path ? 'primary' : 'info'"
                class="tag-item"
                @click="router.push(tag.path)"
                @close.stop="closeTag(tag)"
              >
                {{ tag.title }}
              </el-tag>
            </div>
          </el-scrollbar>
        </div>

        <!-- 4. 主内容视口 Main Content -->
        <el-main
          class="layout-main"
          :class="{ 'is-mobile-main': isMobile }"
        >
          <router-view v-slot="{ Component }">
            <transition
              name="fade-transform"
              mode="out-in"
            >
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>

    <!-- 5. 手机端抽屉式左侧导航栏 -->
    <el-drawer
      v-if="isMobile"
      v-model="mobileMenuVisible"
      direction="ltr"
      size="260px"
      :with-header="false"
      class="mobile-nav-drawer"
    >
      <div class="mobile-drawer-wrap">
        <div class="brand-logo">
          <div class="logo-icon">
            <el-icon><Operation /></el-icon>
          </div>
          <span class="logo-text">制造管理系统</span>
        </div>
        <el-scrollbar class="menu-scrollbar">
          <el-menu
            :default-active="activeMenu"
            router
            class="jnpf-menu"
            background-color="#001529"
            text-color="#c0c4cc"
            active-text-color="#409eff"
            @select="mobileMenuVisible = false"
          >
            <template
              v-for="item in displayMenus"
              :key="'m-' + (item.path || item.id)"
            >
              <el-sub-menu
                v-if="item.children && item.children.length > 0"
                :index="item.path || String(item.id)"
              >
                <template #title>
                  <el-icon><component :is="resolveIcon(item.icon)" /></el-icon>
                  <span>{{ item.name }}</span>
                </template>
                <template
                  v-for="sub in item.children"
                  :key="'ms-' + (sub.path || sub.id)"
                >
                  <el-sub-menu
                    v-if="sub.children && sub.children.length > 0"
                    :index="sub.path || String(sub.id)"
                  >
                    <template #title>
                      <el-icon><component :is="resolveIcon(sub.icon)" /></el-icon>
                      <span>{{ sub.name }}</span>
                    </template>
                    <el-menu-item
                      v-for="grand in sub.children"
                      :key="'mg-' + (grand.path || grand.id)"
                      :index="grand.path"
                    >
                      <el-icon><component :is="resolveIcon(grand.icon)" /></el-icon>
                      <template #title>
                        {{ grand.name }}
                      </template>
                    </el-menu-item>
                  </el-sub-menu>
                  <el-menu-item
                    v-else
                    :index="sub.path"
                  >
                    <el-icon><component :is="resolveIcon(sub.icon)" /></el-icon>
                    <template #title>
                      {{ sub.name }}
                    </template>
                  </el-menu-item>
                </template>
              </el-sub-menu>
              <el-menu-item
                v-else
                :index="item.path || '/'"
              >
                <el-icon><component :is="resolveIcon(item.icon)" /></el-icon>
                <template #title>
                  {{ item.name }}
                </template>
              </el-menu-item>
            </template>
          </el-menu>
        </el-scrollbar>
      </div>
    </el-drawer>

    <!-- 6. 手机端底部固定导航栏 (对标钉钉氚云移动端 TabBar) -->
    <nav
      v-if="isMobile"
      class="mobile-tabbar"
    >
      <div
        v-for="tab in mobileTabItems"
        :key="tab.path"
        class="tabbar-item"
        :class="{ active: isTabActive(tab.path) }"
        @click="router.push(tab.path)"
      >
        <el-badge
          v-if="tab.path === '/messages' && unreadMsgCount > 0"
          :value="unreadMsgCount"
          :max="99"
        >
          <el-icon :size="20">
            <component :is="tab.icon" />
          </el-icon>
        </el-badge>
        <el-icon
          v-else
          :size="20"
        >
          <component :is="tab.icon" />
        </el-icon>
        <span class="tabbar-label">{{ tab.label }}</span>
      </div>
    </nav>

    <!-- 7. 全局系统问题反馈快捷弹窗 (随处Ctrl+V截图并附带报错上下文) -->
    <FeedbackDialog
      v-model="feedbackDialogVisible"
      :default-title="feedbackDefaultTitle"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import api from '@/api'
import { useAuthStore } from '@/stores/auth'
import { useMobile } from '@/composables/useMobile'
import { ElMessage, ElMessageBox } from 'element-plus'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'
import { ROUTE_TO_HELP_DOC_MAP } from '@/content/help/registry'
import FeedbackDialog from '@/components/FeedbackDialog.vue'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const { isMobile } = useMobile()
const mobileMenuVisible = ref(false)

const mobileTabItems = [
  { label: '工作台', path: '/', icon: 'DataBoard' },
  { label: '图文档', path: '/documents', icon: 'Files' },
  { label: '待办审批', path: '/workflow/tasks', icon: 'List' },
  { label: '车辆管理', path: '/erp/vehicles', icon: 'Van' },
  { label: '扫码报工', path: '/mobile-report', icon: 'Cellphone' },
  { label: '消息', path: '/messages', icon: 'Bell' }
]

const isTabActive = (path: string) => {
  if (path === '/') return route.path === '/' || route.path === '/dashboard'
  return route.path.startsWith(path)
}

const resolveIcon = (iconName?: string) => {
  if (iconName && (ElementPlusIconsVue as any)[iconName]) {
    return (ElementPlusIconsVue as any)[iconName]
  }
  return ElementPlusIconsVue.Menu
}

// 静态兜底菜单（当用户尚未加载权限或离线缓存缺失时安全兜底）
const defaultMenuTree = [
  {
    id: 'dash',
    name: '生产控制工作台',
    type: 'MENU',
    path: '/',
    icon: 'DataBoard',
    children: []
  },
  {
    id: 'base',
    name: '系统底座管理',
    type: 'DIR',
    path: 'base',
    icon: 'Management',
    children: [
      { id: 'org', name: '组织与用户管理', type: 'MENU', path: '/organize', icon: 'OfficeBuilding' },
      { id: 'role', name: '角色与权限管理', type: 'MENU', path: '/role-permission', icon: 'Lock' },
      { id: 'dict', name: '数据字典管理', type: 'MENU', path: '/dictionaries', icon: 'Notebook' },
      { id: 'gen', name: '代码生成器', type: 'MENU', path: '/codegen', icon: 'Cpu' },
      { id: 'form', name: '动态表单设计器', type: 'MENU', path: '/form-designer', icon: 'DocumentChecked' },
      { id: 'flow', name: '工作流引擎', type: 'MENU', path: '/workflow', icon: 'Operation' },
      { id: 'flow-tasks', name: '流程审批工作台', type: 'MENU', path: '/workflow/tasks', icon: 'List' },
      { id: 'log', name: '系统操作日志', type: 'MENU', path: '/logs', icon: 'DocumentCopy' },
      { id: 'msg', name: '消息通知中心', type: 'MENU', path: '/messages', icon: 'Bell' },
      { id: 'fb', name: '问题反馈与建议', type: 'MENU', path: '/feedbacks', icon: 'ChatDotSquare' },
      { id: 'dc', name: '数据中心', type: 'MENU', path: '/datacenter', icon: 'Coin' },
      { id: 'set', name: '平台与钉钉设置', type: 'MENU', path: '/settings', icon: 'Setting' }
    ]
  },
  {
    id: 'plm',
    name: 'PLM 研发工程',
    type: 'DIR',
    path: 'plm',
    icon: 'Box',
    children: [
      { id: 'mat', name: '主物料与版本字典', type: 'MENU', path: '/materials', icon: 'Document' },
      { id: 'doc', name: '图文档一等对象管理', type: 'MENU', path: '/documents', icon: 'Files' },
      { id: 'bom', name: '多级 BOM 树与谱系', type: 'MENU', path: '/bom-designer', icon: 'Share' },
      { id: 'routing', name: 'CAPP 工艺路线与工时', type: 'MENU', path: '/routings', icon: 'Connection' },
      { id: 'ecn', name: '工程变更管理', type: 'MENU', path: '/ecn', icon: 'Tickets' },
      { id: 'equip', name: '出厂机台与一机一码', type: 'MENU', path: '/equipments', icon: 'Monitor' },
      { id: 'tech-notice', name: '技术通知与长周期采购', type: 'MENU', path: '/plm/tech-notice', icon: 'Promotion' }
    ]
  },
  {
    id: 'erp',
    name: 'ERP 计划与销售',
    type: 'DIR',
    path: 'erp',
    icon: 'Tickets',
    children: [
      {
        id: 'erp-sales',
        name: '销售管理',
        type: 'DIR',
        path: 'erp-sales',
        icon: 'TrendCharts',
        children: [
          { id: 'sales-portal', name: '销售管理工作台', type: 'MENU', path: '/erp/sales', icon: 'DataBoard' },
          { id: 'sales-order', name: '非标销售订单', type: 'MENU', path: '/erp/order', icon: 'Document' },
          { id: 'proj', name: '项目立项台账', type: 'MENU', path: '/projects', icon: 'Folder' },
          { id: 'job-chain', name: '作业号全链视图', type: 'MENU', path: '/erp/job-chain', icon: 'Share' },
          { id: 'partner', name: '业务伙伴与客户主档', type: 'MENU', path: '/partners', icon: 'OfficeBuilding' }
        ]
      },
      {
        id: 'erp-plan',
        name: '计划与制造调度',
        type: 'DIR',
        path: 'erp-plan',
        icon: 'Calendar',
        children: [
          { id: 'mps', name: '主生产计划 (MPS)', type: 'MENU', path: '/erp/mps', icon: 'Calendar' },
          { id: 'mrp', name: '物料需求计划 (MRP)', type: 'MENU', path: '/erp/mrp', icon: 'Cpu' }
        ]
      },
      {
        id: 'erp-scm',
        name: '采购与仓储供应链',
        type: 'DIR',
        path: 'erp-scm',
        icon: 'Goods',
        children: [
          { id: 'pur', name: '采购管理与价格库', type: 'MENU', path: '/erp/purchase', icon: 'Goods' },
          { id: 'rcpt', name: '收货质检与处置', type: 'MENU', path: '/erp/receipt', icon: 'Checked' },
          { id: 'sub', name: '工序外协与委外', type: 'MENU', path: '/erp/subcontract', icon: 'Share' },
          { id: 'stock', name: '仓库与库存管理', type: 'MENU', path: '/erp/stock', icon: 'Box' },
          { id: 'wh', name: '仓库与储位主档', type: 'MENU', path: '/partners?tab=warehouse', icon: 'OfficeBuilding' },
          { id: 'ship', name: '包装发运与交付', type: 'MENU', path: '/erp/shipping', icon: 'Van' },
          { id: 'veh', name: '车辆与派车管理', type: 'MENU', path: '/erp/vehicles', icon: 'Van' }
        ]
      },
      {
        id: 'erp-cost',
        name: '成本核算与财务',
        type: 'DIR',
        path: 'erp-cost',
        icon: 'Money',
        children: [
          { id: 'cost', name: '制造成本与作业损益', type: 'MENU', path: '/erp/cost', icon: 'Money' }
        ]
      }
    ]
  },
  {
    id: 'mes',
    name: 'MES 车间与质检',
    type: 'DIR',
    path: 'mes',
    icon: 'TrendCharts',
    children: [
      { id: 'mes-cockpit', name: '车间数字化运营驾驶舱', type: 'MENU', path: '/mes/cockpit', icon: 'DataAnalysis' },
      { id: 'mes-dispatch', name: '工单派工与齐套控制台', type: 'MENU', path: '/mes/dispatch', icon: 'SetUp' },
      { id: 'mes-work-center', name: '工作中心与工位建模', type: 'MENU', path: '/mes/work-centers', icon: 'OfficeBuilding' },
      { id: 'mes-station', name: '工位触屏作业终端', type: 'MENU', path: '/mes/station', icon: 'Monitor' },
      { id: 'mes-andon', name: '现场安灯监控看板', type: 'MENU', path: '/mes/andon', icon: 'Warning' },
      { id: 'mes-genealogy', name: '装配谱系与质量追溯', type: 'MENU', path: '/mes/genealogy', icon: 'Share' },
      { id: 'wo-list', name: '生产工单管理', type: 'MENU', path: '/work-orders', icon: 'Tickets' },
      { id: 'scan', name: '工位移动扫码报工', type: 'MENU', path: '/mobile-report', icon: 'Cellphone' },
      { id: 'ptest', name: 'PLC 打压曲线与测试', type: 'MENU', path: '/pressure-test', icon: 'Compass' }
    ]
  },
  {
    id: 'asm',
    name: '售后与远程运维',
    type: 'DIR',
    path: 'asm',
    icon: 'Service',
    children: [
      { id: 'asm-dashboard', name: '售后与运维驾驶舱', type: 'MENU', path: '/asm/dashboard', icon: 'DataAnalysis' },
      { id: 'asm-install', name: '现场安调与终验收', type: 'MENU', path: '/asm/installations', icon: 'Checked' },
      { id: 'asm-tickets', name: '售后报修工单', type: 'MENU', path: '/asm/tickets', icon: 'Headset' },
      { id: 'asm-remote', name: '设备远程监控台', type: 'MENU', path: '/asm/remote', icon: 'Monitor' }
    ]
  }
]


const displayMenus = computed(() => {
  if (authStore.menus && authStore.menus.length > 0) {
    return authStore.menus
  }
  return defaultMenuTree
})

const feedbackDialogVisible = ref(false)
const feedbackDefaultTitle = ref('')

const openFeedbackDialog = (defaultTitle = '') => {
  feedbackDefaultTitle.value = defaultTitle
  feedbackDialogVisible.value = true
}

const handleOpenFeedbackEvent = (event: Event) => {
  const detail = (event as CustomEvent<{ defaultTitle?: string }>).detail
  openFeedbackDialog(detail?.defaultTitle || '')
}

onMounted(async () => {
  window.addEventListener('open-feedback-dialog', handleOpenFeedbackEvent)
  const uid = authStore.user?.id || JSON.parse(localStorage.getItem('user') || '{}')?.id
  if (uid) {
    await authStore.fetchUserPermissions(uid)
  }
  fetchUnreadCount()
})

onBeforeUnmount(() => {
  window.removeEventListener('open-feedback-dialog', handleOpenFeedbackEvent)
})

const isCollapse = ref(false)
const unreadMsgCount = ref(0)
const visitedViews = ref<{ title: string; path: string }[]>([
  { title: '工作台', path: '/' }
])

const fetchUnreadCount = async () => {
  try {
    const res = await api.get('/messages/my/unread-count')
    if (res && res.unread_count !== undefined) {
      unreadMsgCount.value = res.unread_count
    }
  } catch (e) {}
}

const toggleCollapse = () => {
  isCollapse.value = !isCollapse.value
}

const activeMenu = computed(() => route.path)

const currentRouteTitle = computed(() => {
  const titles: Record<string, string> = {
    '/': '工作台与生产看板',
    '/organize': '组织与用户管理',
    '/role-permission': '角色与权限管理',
    '/dictionaries': '数据字典管理',
    '/codegen': '代码生成器',
    '/logs': '系统操作日志',
    '/messages': '消息通知中心',
    '/feedbacks': '问题反馈与建议',
    '/datacenter': '数据中心 (PostgreSQL)',
    '/materials': '主物料与图号字典',
    '/bom-designer': '多级 BOM 树设计器',
    '/work-orders': '生产工单管理',
    '/mes/cockpit': '车间数字化运营驾驶舱',
    '/mes/dispatch': '工单派工与齐套控制台',
    '/mes/work-centers': '工作中心与工位建模',
    '/mes/station': '工位触屏作业终端',
    '/mes/andon': '现场安灯监控看板',
    '/mes/genealogy': '装配谱系与质量追溯',
    '/mobile-report': '移动扫码报工',
    '/pressure-test': 'PLC 打压曲线与测试',
    '/equipments': '出厂机台与一机一码追溯',
    '/erp/stock': '仓库与库存管理',
    '/erp/vehicles': '车辆与派车管理',
    '/partners': '业务伙伴与仓库储位主档',
    '/asm/dashboard': '售后与运维驾驶舱',
    '/asm/installations': '现场安调与终验收',
    '/asm/tickets': '售后报修工单',
    '/asm/remote': '设备远程监控台',
    '/settings': '基础平台与钉钉设置',
    '/help': '帮助中心与操作手册'

  }
  return titles[route.path] || (route.meta?.title as string) || '业务页面'
})

// 监听路由变化，动态加入 Tabs 与刷新未读消息数
watch(
  () => route.path,
  () => {
    mobileMenuVisible.value = false
    const title = currentRouteTitle.value
    if (!visitedViews.value.some(v => v.path === route.path)) {
      visitedViews.value.push({ title, path: route.path })
    }
    fetchUnreadCount()
  },
  { immediate: true }
)

const closeTag = (tag: { title: string; path: string }) => {
  const idx = visitedViews.value.findIndex(v => v.path === tag.path)
  if (idx !== -1) {
    visitedViews.value.splice(idx, 1)
    if (route.path === tag.path) {
      const nextTag = visitedViews.value[idx] || visitedViews.value[idx - 1]
      if (nextTag) {
        router.push(nextTag.path)
      }
    }
  }
}

const openHelpCenter = () => {
  const normalizedPath = route.path.replace(/\/+$/, '') || '/'
  const doc = ROUTE_TO_HELP_DOC_MAP[normalizedPath]
  router.push({
    path: '/help',
    query: doc ? { doc } : {}
  })
}

const handleUserCommand = (command: string) => {
  if (command === 'organize') {
    router.push('/organize')
  } else if (command === 'role-permission') {
    router.push('/role-permission')
  } else if (command === 'settings') {
    router.push('/settings')
  } else if (command === 'help') {
    openHelpCenter()
  } else if (command === 'feedback') {
    router.push('/feedbacks')
  } else if (command === 'logout') {
    ElMessageBox.confirm('确定要退出当前账号并返回登录页吗？', '安全提示', {
      confirmButtonText: '确定退出',
      cancelButtonText: '取消',
      type: 'warning'
    }).then(() => {
      authStore.logout()
      ElMessage.success('已安全退出登录')
      router.push('/login')
    })
  }
}
</script>

<style scoped>
.jnpf-layout {
  width: 100vw;
  height: 100vh;
  overflow: hidden;
  background: #f0f2f5;
}

.layout-container {
  width: 100%;
  height: 100%;
}

.layout-aside {
  background-color: #001529;
  display: flex;
  flex-direction: column;
  transition: width 0.28s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 2px 0 8px rgba(0, 21, 41, 0.35);
  z-index: 10;
  overflow: hidden;
}

.brand-logo {
  height: 52px;
  display: flex;
  align-items: center;
  padding: 0 16px;
  background: #002140;
  color: #fff;
  gap: 12px;
  overflow: hidden;
  white-space: nowrap;
}

.logo-icon {
  width: 32px;
  height: 32px;
  background: #409eff;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 18px;
  color: #fff;
  flex-shrink: 0;
}

.logo-text {
  font-size: 15px;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.menu-scrollbar {
  flex: 1;
}

.jnpf-menu {
  border-right: none;
}

.jnpf-menu :deep(.el-sub-menu .el-sub-menu__title) {
  background-color: #000c17 !important;
}

.jnpf-menu :deep(.el-sub-menu .el-menu) {
  background-color: #000810 !important;
}

.jnpf-menu :deep(.el-sub-menu__title:hover),
.jnpf-menu :deep(.el-menu-item:hover) {
  background-color: rgba(24, 144, 255, 0.15) !important;
  color: #fff !important;
}

.jnpf-menu :deep(.el-menu-item.is-active) {
  background-color: #1890ff !important;
  color: #fff !important;
}

.aside-footer {
  height: 40px;
  background: #002140;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8c8c8c;
  cursor: pointer;
  gap: 8px;
  font-size: 13px;
  transition: color 0.2s;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.aside-footer:hover {
  color: #409eff;
}

.main-container {
  display: flex;
  flex-direction: column;
  overflow: hidden;
  height: 100vh;
}

.layout-header {
  background: #fff;
  border-bottom: 1px solid #e8e8e8;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.collapse-btn {
  color: #595959;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.help-entry-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-weight: 500;
}

.status-dot {
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #8c8c8c;
  margin-right: 5px;
}

.status-dot.online {
  background: #67c23a;
  box-shadow: 0 0 6px #67c23a;
}

.user-profile {
  display: flex;
  align-items: center;
  gap: 10px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 6px;
  transition: background 0.2s;
}

.user-profile:hover {
  background: #f5f7fa;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.2;
}

.user-name {
  font-size: 13px;
  font-weight: 600;
  color: #303133;
}

.user-dept {
  font-size: 11px;
  color: #909399;
}

.dropdown-icon {
  font-size: 12px;
  color: #909399;
}

.tags-view-container {
  height: 36px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  display: flex;
  align-items: center;
  padding: 0 12px;
}

.tags-wrapper {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 0;
}

.tag-item {
  cursor: pointer;
  user-select: none;
  font-size: 12px;
  height: 26px;
  line-height: 24px;
}

.layout-main {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
  background: #f0f2f5;
}

.layout-main.is-mobile-main {
  padding: 10px 10px 72px 10px;
}

.mobile-page-title {
  font-size: 15px;
  font-weight: 600;
  color: #1e293b;
  max-width: 56vw;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.mobile-drawer-wrap {
  height: 100%;
  background: #001529;
  display: flex;
  flex-direction: column;
}

:deep(.mobile-nav-drawer .el-drawer__body) {
  padding: 0;
  background: #001529;
}

.mobile-tabbar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  height: 56px;
  background: #ffffff;
  border-top: 1px solid #e2e8f0;
  box-shadow: 0 -2px 10px rgba(15, 23, 42, 0.06);
  display: flex;
  align-items: center;
  justify-content: space-around;
  z-index: 900;
  padding-bottom: env(safe-area-inset-bottom, 0px);
}

.tabbar-item {
  flex: 1;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  color: #64748b;
  font-size: 11px;
  cursor: pointer;
  user-select: none;
}

.tabbar-item.active {
  color: #1890ff;
  font-weight: 600;
}

.tabbar-label {
  line-height: 1.2;
}

.fade-transform-enter-active,
.fade-transform-leave-active {
  transition: all 0.2s ease;
}

.fade-transform-enter-from {
  opacity: 0;
  transform: translateX(-10px);
}

.fade-transform-leave-to {
  opacity: 0;
  transform: translateX(10px);
}
</style>