import { createRouter, createWebHistory, type RouteRecordRaw } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { hasPermission, hasRole } from '@/directives/permission'
import MainLayout from '@/components/MainLayout.vue'
import { ElMessage } from 'element-plus'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    public?: boolean
    permissions?: string | string[]
    roles?: string | string[]
  }
}

const routes: RouteRecordRaw[] = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '系统登录', public: true }
  },
  {
    path: '/public/qr/:token',
    name: 'PublicEquipmentQR',
    component: () => import('@/views/plm/PublicEquipmentView.vue'),
    meta: { title: '试压设备出厂溯源与维保健康档案', public: true }
  },
  {
    path: '/',
    component: MainLayout,
    children: [
      {
        path: '',
        alias: ['dashboard', '/dashboard'],
        name: 'Dashboard',
        component: () => import('@/views/DashboardView.vue'),
        meta: { title: '制造运营看板', permissions: ['dashboard:view'] }
      },
      {
        path: '403',
        name: 'Forbidden',
        component: () => import('@/views/Error403View.vue'),
        meta: { title: '无权访问 (403)' }
      },
      {
        path: 'help',
        name: 'HelpCenter',
        component: () => import('@/views/HelpCenterView.vue'),
        meta: { title: '帮助中心与操作手册' }
      },
      {
        path: 'organize',
        name: 'Organize',
        component: () => import('@/views/base/OrganizeView.vue'),
        meta: {
          title: '组织与用户管理',
          permissions: ['system:organize:menu', 'system:user:view', 'system:organize:view']
        }
      },
      {
        path: 'role-permission',
        name: 'RolePermission',
        component: () => import('@/views/base/RolePermissionView.vue'),
        meta: {
          title: '角色与权限管理',
          permissions: ['system:role:menu', 'system:role:view', 'system:permission:view']
        }
      },
      {
        path: 'dictionaries',
        name: 'Dictionaries',
        component: () => import('@/views/base/DictionaryView.vue'),
        meta: {
          title: '数据字典管理',
          permissions: ['system:dictionary:menu', 'system:dictionary:view']
        }
      },
      {
        path: 'codegen',
        name: 'Codegen',
        component: () => import('@/views/base/GeneratorView.vue'),
        meta: {
          title: '代码生成器',
          permissions: ['system:codegen:menu', 'system:codegen:view']
        }
      },
      {
        path: 'form-designer',
        name: 'FormDesigner',
        component: () => import('@/views/base/FormDesigner/index.vue'),
        meta: {
          title: '动态表单设计器',
          permissions: ['system:form:menu', 'system:form:view']
        }
      },
      {
        path: 'form-designer/edit',
        name: 'FormDesignerEdit',
        component: () => import('@/views/base/FormDesigner/designer.vue'),
        meta: {
          title: '可视化表单设计',
          permissions: ['system:form:menu', 'system:form:view', 'system:form:edit']
        }
      },
      {
        path: 'workflow',
        name: 'Workflow',
        component: () => import('@/views/base/Workflow/index.vue'),
        meta: {
          title: '工作流引擎',
          permissions: ['workflow:process:menu', 'workflow:process:view']
        }
      },
      {
        path: 'workflow/edit',
        name: 'WorkflowEdit',
        component: () => import('@/views/base/Workflow/designer.vue'),
        meta: {
          title: '可视化流程设计',
          permissions: ['workflow:process:menu', 'workflow:process:view', 'workflow:process:edit']
        }
      },
      {
        path: 'workflow/tasks',
        name: 'WorkflowTasks',
        component: () => import('@/views/base/Workflow/taskCenter.vue'),
        meta: {
          title: '流程审批工作台',
          permissions: ['workflow:task:menu', 'workflow:task:view']
        }
      },
      {
        path: 'logs',
        name: 'Logs',
        component: () => import('@/views/base/LogView.vue'),
        meta: {
          title: '系统操作日志',
          permissions: ['system:log:menu', 'system:log:view']
        }
      },
      {
        path: 'messages',
        name: 'Messages',
        component: () => import('@/views/base/MessageView.vue'),
        meta: {
          title: '消息通知中心',
          permissions: ['system:message:menu', 'system:message:view']
        }
      },
      {
        path: 'feedbacks',
        name: 'Feedbacks',
        component: () => import('@/views/base/FeedbackView.vue'),
        meta: {
          title: '问题反馈与建议',
          permissions: ['system:feedback:menu', 'system:feedback:view']
        }
      },
      {
        path: 'datacenter',
        alias: ['/data-center', 'data-center'],
        name: 'DataCenter',
        component: () => import('@/views/datacenter/DataCenterView.vue'),
        meta: {
          title: '数据中心',
          permissions: ['system:datacenter:menu', 'system:datacenter:view']
        }
      },
      {
        path: 'materials',
        name: 'Materials',
        component: () => import('@/views/plm/MaterialListView.vue'),
        meta: {
          title: 'PLM 主物料字典',
          permissions: ['plm:item:menu', 'plm:item:view']
        }
      },
      {
        path: 'documents',
        name: 'Documents',
        component: () => import('@/views/plm/DocumentView.vue'),
        meta: {
          title: 'PLM 图文档管理',
          permissions: ['plm:doc:menu', 'plm:doc:view']
        }
      },
      {
        path: 'bom-designer',
        name: 'BOMDesigner',
        component: () => import('@/views/plm/BOMDesignerView.vue'),
        meta: {
          title: '多级 BOM 设计器',
          permissions: ['plm:bom:menu', 'plm:bom:view']
        }
      },
      {
        path: 'routings',
        name: 'Routings',
        component: () => import('@/views/plm/RoutingView.vue'),
        meta: {
          title: 'CAPP 工艺路线与工时',
          permissions: ['plm:routing:menu', 'plm:routing:view']
        }
      },
      {
        path: 'ecn',
        name: 'ECN',
        component: () => import('@/views/plm/ECNListView.vue'),
        meta: {
          title: 'PLM 工程变更管理',
          permissions: ['plm:ecn:menu', 'plm:ecn:view']
        }
      },
      {
        path: 'equipments',
        name: 'EquipmentAssets',
        component: () => import('@/views/plm/EquipmentAssetView.vue'),
        meta: {
          title: '出厂机台与一机一码',
          permissions: ['plm:equip:menu', 'plm:bom:view', 'plm:item:view', 'mes:pressure:view']
        }
      },
      {
        path: 'plm/tech-notice',
        alias: ['/plm/tech-notices', 'tech-notices', 'tech-notice'],
        name: 'TechNotice',
        component: () => import('@/views/plm/TechNoticeView.vue'),
        meta: {
          title: '技术通知与长周期采购',
          permissions: ['plm:tech_notice:menu', 'plm:tech_notice:view']
        }
      },
      { path: 'boms', redirect: '/bom-designer' },
      {
        path: 'projects',
        name: 'Projects',
        component: () => import('@/views/ProjectListView.vue'),
        meta: {
          title: 'ERP 项目与订单',
          permissions: ['erp:project:menu', 'erp:project:view']
        }
      },
      {
        path: 'partners',
        name: 'Partners',
        component: () => import('@/views/erp/PartnerView.vue'),
        meta: {
          title: 'ERP 业务伙伴与仓库主档',
          permissions: ['erp:partner:menu', 'erp:partner:view', 'erp:stock:view']
        }
      },
      {
        path: 'erp/sales',
        alias: ['/sales', 'sales'],
        name: 'SalesManagement',
        component: () => import('@/views/erp/SalesManagementView.vue'),
        meta: {
          title: '销售管理工作台',
          permissions: ['erp:order:view', 'erp:project:view']
        }
      },
      {
        path: 'erp/order',
        name: 'SalesOrder',
        component: () => import('@/views/erp/OrderView.vue'),
        meta: {
          title: '非标销售订单',
          permissions: ['erp:order:menu', 'erp:order:view']
        }
      },
      {
        path: 'erp/job-chain/:jobNo?',
        name: 'JobChain',
        component: () => import('@/views/erp/JobChainView.vue'),
        meta: {
          title: '作业号全链视图',
          permissions: ['erp:job:menu', 'erp:job:view']
        }
      },
      {
        path: 'erp/mps',
        name: 'MpsBoard',
        component: () => import('@/views/erp/MpsBoardView.vue'),
        meta: {
          title: '主生产计划 (MPS)',
          permissions: ['erp:mps:menu', 'erp:mps:view']
        }
      },
      {
        path: 'erp/mrp',
        name: 'MrpRun',
        component: () => import('@/views/erp/MrpRunView.vue'),
        meta: {
          title: '物料需求计划 (MRP)',
          permissions: ['erp:mrp:menu', 'erp:mrp:view']
        }
      },
      {
        path: 'erp/purchase',
        name: 'PurchaseManagement',
        component: () => import('@/views/erp/PurchaseView.vue'),
        meta: {
          title: '采购管理与价格库',
          permissions: ['erp:purchase:menu', 'erp:purchase:view']
        }
      },
      {
        path: 'erp/receipt',
        name: 'PurchaseReceipt',
        component: () => import('@/views/erp/ReceiptView.vue'),
        meta: {
          title: '收货质检与处置',
          permissions: ['erp:receipt:menu', 'erp:purchase:view']
        }
      },
      {
        path: 'erp/subcontract',
        name: 'SubcontractManagement',
        component: () => import('@/views/erp/SubcontractView.vue'),
        meta: {
          title: '工序外协与委外',
          permissions: ['erp:subcontract:menu', 'erp:subcontract:view']
        }
      },
      {
        path: 'erp/cost',
        name: 'CostManagement',
        component: () => import('@/views/erp/CostView.vue'),
        meta: {
          title: '制造成本与作业损益',
          permissions: ['erp:cost:menu', 'erp:cost:view']
        }
      },
      {
        path: 'erp/stock',
        alias: ['/erp/stock', 'stock', 'erp/stocks'],
        name: 'StockManagement',
        component: () => import('@/views/erp/StockView.vue'),
        meta: {
          title: '库存凭证与预警',
          permissions: ['erp:stock:menu', 'erp:stock:view']
        }
      },
      {
        path: 'erp/vehicles',
        alias: ['/vehicles', 'vehicles'],
        name: 'VehicleManagement',
        component: () => import('@/views/erp/VehicleManagementView.vue'),
        meta: {
          title: '车辆与派车管理',
          permissions: ['erp:vehicle:menu', 'erp:vehicle:view']
        }
      },
      {
        path: 'work-orders',
        name: 'WorkOrders',
        component: () => import('@/views/WorkOrderView.vue'),
        meta: {
          title: 'MES 车间工单',
          permissions: ['mes:order:menu', 'mes:order:view']
        }
      },
      {
        path: 'mes/dispatch',
        name: 'MesDispatchCenter',
        component: () => import('@/views/mes/DispatchCenterView.vue'),
        meta: {
          title: '工单派工与齐套控制台',
          permissions: ['mes:dispatch:menu', 'mes:dispatch:view']
        }
      },
      {
        path: 'mes/work-centers',
        name: 'MesWorkCenters',
        component: () => import('@/views/mes/WorkCenterView.vue'),
        meta: {
          title: '工作中心与工位建模',
          permissions: ['mes:work_center:menu', 'mes:work_center:view']
        }
      },
      {
        path: 'mes/station',
        name: 'TouchStation',
        component: () => import('@/views/mes/TouchStationView.vue'),
        meta: {
          title: '工位触屏作业终端',
          permissions: ['mes:station:menu', 'mes:station:view']
        }
      },
      {
        path: 'mes/andon',
        name: 'AndonBoard',
        component: () => import('@/views/mes/AndonBoardView.vue'),
        meta: {
          title: '现场安灯监控看板',
          permissions: ['mes:andon:menu', 'mes:andon:view']
        }
      },
      {
        path: 'mes/genealogy',
        name: 'AsBuiltGenealogy',
        component: () => import('@/views/mes/AsBuiltGenealogyView.vue'),
        meta: {
          title: '装配谱系与质量追溯',
          permissions: ['mes:genealogy:menu', 'mes:genealogy:view']
        }
      },
      {
        path: 'mes/cockpit',
        name: 'MesCockpit',
        component: () => import('@/views/mes/MesCockpitView.vue'),
        meta: {
          title: '车间数字化运营驾驶舱',
          permissions: ['mes:cockpit:menu', 'mes:cockpit:view']
        }
      },
      {
        path: 'pressure-test',
        name: 'PressureTest',

        component: () => import('@/views/PressureTestView.vue'),
        meta: {
          title: 'PLC 打压曲线与测试',
          permissions: ['mes:pressure:menu', 'mes:pressure:view']
        }
      },
      { path: 'pressure-tests', redirect: '/pressure-test' },
      {
        path: 'mobile-report',
        name: 'MobileReport',
        component: () => import('@/views/MobileReportView.vue'),
        meta: {
          title: '移动扫码报工',
          permissions: ['mes:report:menu', 'mes:report:create', 'mes:order:view']
        }
      },
      { path: 'mobile/report', redirect: '/mobile-report' },
      {
        path: 'asm/dashboard',
        name: 'AsmDashboard',
        component: () => import('@/views/asm/AsmDashboardView.vue'),
        meta: {
          title: '售后与运维驾驶舱',
          permissions: ['asm:dashboard:menu', 'asm:dashboard:view']
        }
      },
      {
        path: 'asm/installations',
        name: 'AsmInstallations',
        component: () => import('@/views/asm/InstallationSatView.vue'),
        meta: {
          title: '现场安调与终验收',
          permissions: ['asm:install:menu', 'asm:install:view']
        }
      },
      {
        path: 'asm/tickets',
        name: 'AsmTickets',
        component: () => import('@/views/asm/ServiceTicketView.vue'),
        meta: {
          title: '售后报修工单',
          permissions: ['asm:ticket:menu', 'asm:ticket:view']
        }
      },
      {
        path: 'asm/remote',
        name: 'AsmRemoteOps',
        component: () => import('@/views/asm/RemoteOpsConsoleView.vue'),
        meta: {
          title: '设备远程监控台',
          permissions: ['asm:remote:menu', 'asm:remote:view']
        }
      },
      {
        path: 'settings',
        name: 'Settings',
        component: () => import('@/views/SettingsView.vue'),
        meta: {
          title: '基础平台与钉钉设置',
          permissions: ['system:settings:menu', 'system:dingtalk:manage']
        }
      }
    ]
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/'
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()

  // 1. 钉钉客户端内免登静默初始化
  if (!authStore.user && authStore.isDingTalk) {
    try {
      await authStore.initAuth()
    } catch (e) {
      console.warn('钉钉免登环境初始化异常:', e)
    }
  }

  // 2. 公开免登路由直接处理
  if (to.meta.public) {
    if (authStore.user && to.path === '/login') {
      next('/')
    } else {
      next()
    }
    return
  }

  // 3. 未登录跳转登录页
  if (!authStore.user || !authStore.token) {
    next({ path: '/login', query: { redirect: to.fullPath } })
    return
  }

  // 4. 权限数据懒加载（已登录但本地权限集合为空时自动拉取）
  if (authStore.user?.id && (!authStore.permissions || authStore.permissions.length === 0)) {
    try {
      await authStore.fetchUserPermissions(authStore.user.id)
    } catch (e) {
      console.warn('异步拉取用户权限失败:', e)
    }
  }

  // 5. 校验用户角色要求
  if (to.meta.roles) {
    const hasRequiredRole = hasRole(to.meta.roles)
    if (!hasRequiredRole) {
      ElMessage.warning('抱歉，您当前的角色无权访问此功能页面')
      next({ path: '/403', query: { from: to.fullPath } })
      return
    }
  }

  // 6. 校验权限点要求
  if (to.meta.permissions) {
    const hasRequiredPerm = hasPermission(to.meta.permissions)
    if (!hasRequiredPerm) {
      ElMessage.warning('抱歉，您没有访问该功能模块的权限')
      next({ path: '/403', query: { from: to.fullPath } })
      return
    }
  }

  // 7. 鉴权通过
  next()
})

router.afterEach((to) => {
  const pageTitle = to.meta.title
  if (pageTitle) {
    document.title = `${pageTitle} - 制造管理系统`
  } else {
    document.title = '制造管理系统 (PLM+ERP+MES)'
  }
})

export default router
