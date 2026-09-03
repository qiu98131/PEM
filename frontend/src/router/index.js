import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import MainLayout from '@/components/MainLayout.vue'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/LoginView.vue'),
    meta: { title: '系统登录', public: true }
  },
  {
    path: '/',
    component: MainLayout,
    children: [
      { path: '', name: 'Dashboard', component: () => import('@/views/DashboardView.vue'), meta: { title: '制造运营看板' } },
      { path: 'organize', name: 'Organize', component: () => import('@/views/base/OrganizeView.vue'), meta: { title: '组织与用户管理' } },
      { path: 'role-permission', name: 'RolePermission', component: () => import('@/views/base/RolePermissionView.vue'), meta: { title: '角色与权限管理' } },
      { path: 'dictionaries', name: 'Dictionaries', component: () => import('@/views/base/DictionaryView.vue'), meta: { title: '数据字典管理' } },
      { path: 'codegen', name: 'Codegen', component: () => import('@/views/base/GeneratorView.vue'), meta: { title: '代码生成器' } },
      { path: 'form-designer', name: 'FormDesigner', component: () => import('@/views/base/FormDesigner/index.vue'), meta: { title: '动态表单设计器' } },
      { path: 'form-designer/edit', name: 'FormDesignerEdit', component: () => import('@/views/base/FormDesigner/designer.vue'), meta: { title: '可视化表单设计' } },
      { path: 'workflow', name: 'Workflow', component: () => import('@/views/base/Workflow/index.vue'), meta: { title: '工作流引擎' } },
      { path: 'workflow/edit', name: 'WorkflowEdit', component: () => import('@/views/base/Workflow/designer.vue'), meta: { title: '可视化流程设计' } },
      { path: 'workflow/tasks', name: 'WorkflowTasks', component: () => import('@/views/base/Workflow/taskCenter.vue'), meta: { title: '流程审批工作台' } },
      { path: 'logs', name: 'Logs', component: () => import('@/views/base/LogView.vue'), meta: { title: '系统操作日志' } },
      { path: 'messages', name: 'Messages', component: () => import('@/views/base/MessageView.vue'), meta: { title: '消息通知中心' } },
      { path: 'datacenter', alias: ['/data-center', 'data-center'], name: 'DataCenter', component: () => import('@/views/datacenter/DataCenterView.vue'), meta: { title: '数据中心' } },
      { path: 'materials', name: 'Materials', component: () => import('@/views/MaterialListView.vue'), meta: { title: 'PLM 主物料字典' } },
      { path: 'documents', name: 'Documents', component: () => import('@/views/plm/DocumentView.vue'), meta: { title: 'PLM 图文档管理' } },
      { path: 'bom-designer', name: 'BOMDesigner', component: () => import('@/views/BOMDesignerView.vue'), meta: { title: '多级 BOM 设计器' } },
      { path: 'ecn', name: 'ECN', component: () => import('@/views/plm/ECNListView.vue'), meta: { title: 'PLM 工程变更管理' } },
      { path: 'boms', redirect: '/bom-designer' },
      { path: 'projects', name: 'Projects', component: () => import('@/views/ProjectListView.vue'), meta: { title: 'ERP 项目与订单' } },
      { path: 'partners', name: 'Partners', component: () => import('@/views/erp/PartnerView.vue'), meta: { title: 'ERP 业务伙伴与仓库主档' } },
      { path: 'work-orders', name: 'WorkOrders', component: () => import('@/views/WorkOrderView.vue'), meta: { title: 'MES 车间工单' } },
      { path: 'pressure-test', name: 'PressureTest', component: () => import('@/views/PressureTestView.vue'), meta: { title: 'PLC 打压曲线与测试' } },
      { path: 'pressure-tests', redirect: '/pressure-test' },
      { path: 'mobile-report', name: 'MobileReport', component: () => import('@/views/MobileReportView.vue'), meta: { title: '移动扫码报工' } },
      { path: 'mobile/report', redirect: '/mobile-report' },
      { path: 'settings', name: 'Settings', component: () => import('@/views/SettingsView.vue'), meta: { title: '基础平台与钉钉设置' } }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const authStore = useAuthStore()
  
  if (!authStore.user && authStore.isDingTalk) {
    await authStore.initAuth()
  }

  if (to.meta.public) {
    if (authStore.user && to.path === '/login') {
      next('/')
    } else {
      next()
    }
  } else {
    if (!authStore.user) {
      next({ path: '/login', query: { redirect: to.fullPath } })
    } else {
      next()
    }
  }
})

export default router