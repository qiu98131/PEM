import base00OverviewAndLogin from './base/00-overview-and-login.md?raw'
import base01OrganizeAndUsers from './base/01-organize-and-users.md?raw'
import base02RolesAndPermissions from './base/02-roles-and-permissions.md?raw'
import base03WorkflowTasks from './base/03-workflow-tasks.md?raw'
import base04WorkflowDesigner from './base/04-workflow-designer.md?raw'
import base05Dictionaries from './base/05-dictionaries.md?raw'
import base06FormDesigner from './base/06-form-designer.md?raw'
import base07MessagesAndLogs from './base/07-messages-and-logs.md?raw'
import base08SettingsDatacenterCodegen from './base/08-settings-datacenter-codegen.md?raw'
import base09AdminPlaybooksAndFaq from './base/09-admin-playbooks-and-faq.md?raw'

import plm00QuickStart from './plm/00-quick-start.md?raw'
import plm01CodingAndRules from './plm/01-coding-and-rules.md?raw'
import plm02Materials from './plm/02-materials.md?raw'
import plm03DocumentsAndCad from './plm/03-documents-and-cad.md?raw'
import plm04BomDesigner from './plm/04-bom-designer.md?raw'
import plm05Routings from './plm/05-routings.md?raw'
import plm06Ecn from './plm/06-ecn.md?raw'
import plm07TechNotice from './plm/07-tech-notice.md?raw'
import plm08Equipments from './plm/08-equipments.md?raw'
import plm09WorkflowsAndFaq from './plm/09-workflows-and-faq.md?raw'

export interface HelpChapter {
  id: string
  moduleId: string
  moduleName: string
  order: number
  title: string
  shortTitle: string
  summary: string
  audience: string[]
  icon: string
  targetRoute?: string
  targetRouteLabel?: string
  tags: string[]
  markdown: string
}

export interface HelpModule {
  id: string
  name: string
  shortName: string
  description: string
  icon: string
  ready: boolean
  hotKeywords: string[]
  plannedTopics: string[]
  chapters: HelpChapter[]
}

export const BASE_CHAPTERS: HelpChapter[] = [
  {
    id: 'base-overview',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 0,
    title: '第 0 章：基础平台总览、登录鉴权与工作台认识',
    shortTitle: '平台总览与登录',
    summary: '11 大菜单全景、钉钉免登/扫码与密码登录、PC/手机双端布局、工作台看板与 403 求助。',
    audience: ['全体员工', '新入职员工', '系统管理员'],
    icon: 'Compass',
    targetRoute: '/',
    targetRouteLabel: '返回工作台',
    tags: ['登录', '钉钉免登', '初始密码', '工作台', '403'],
    markdown: base00OverviewAndLogin
  },
  {
    id: 'base-organize',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 1,
    title: '第 1 章：组织架构、员工档案与岗位管理',
    shortTitle: '组织、员工与岗位',
    summary: '多级组织机构树、员工建档与钉钉 UserID 绑定、账号启停、重置密码及岗位字典维护。',
    audience: ['系统管理员', '人事专员', '部门文员'],
    icon: 'OfficeBuilding',
    targetRoute: '/organize',
    targetRouteLabel: '打开组织与用户管理',
    tags: ['组织架构', '新增员工', '重置密码', '123456', '钉钉UserID'],
    markdown: base01OrganizeAndUsers
  },
  {
    id: 'base-roles',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 2,
    title: '第 2 章：角色体系、RBAC 权限树与数据范围',
    shortTitle: '角色与 RBAC 权限',
    summary: '7 大内置角色、菜单/按钮权限树配置（含防级联全选避坑）、批量加成员与生产权限收口。',
    audience: ['系统管理员', '信息安全员', 'IT 运维'],
    icon: 'Lock',
    targetRoute: '/role-permission',
    targetRouteLabel: '打开角色与权限管理',
    tags: ['权限分配', 'RBAC', '数据范围', 'ADMIN', 'DEV_OPEN_ALL_PERMISSIONS'],
    markdown: base02RolesAndPermissions
  },
  {
    id: 'base-workflow-tasks',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 3,
    title: '第 3 章：流程审批工作台（待办、已办、发起与撤回）',
    shortTitle: '流程审批工作台',
    summary: '待办审批办理、同意/驳回/转办/撤回操作、钉钉官方待办联动与全系统审批入口分流表。',
    audience: ['全体员工', '审批负责人', '部门主管'],
    icon: 'List',
    targetRoute: '/workflow/tasks',
    targetRouteLabel: '打开流程审批工作台',
    tags: ['审批工作台', '待办审批', '转办', '撤回', '钉钉待办'],
    markdown: base03WorkflowTasks
  },
  {
    id: 'base-workflow-designer',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 4,
    title: '第 4 章：工作流引擎与可视化流程设计器',
    shortTitle: '工作流引擎与设计',
    summary: '流程列表上线/复制、5 套工业预置模板、7 种节点画布建模、分支条件设置与在途实例保护红线。',
    audience: ['系统管理员', '流程配置员', '业务骨干'],
    icon: 'Operation',
    targetRoute: '/workflow',
    targetRouteLabel: '打开工作流引擎',
    tags: ['流程设计', '预置模板', '条件分支', '在途保护', '发起申请'],
    markdown: base04WorkflowDesigner
  },
  {
    id: 'base-dictionaries',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 5,
    title: '第 5 章：数据字典管理与系统编码体系',
    shortTitle: '数据字典管理',
    summary: '字典分类树与数据项维护、Tag 样式预览及 11 本核心/PLM 编码强依赖字典速查。',
    audience: ['系统管理员', '标准化人员', '研发工艺配置员'],
    icon: 'Notebook',
    targetRoute: '/dictionaries',
    targetRouteLabel: '打开数据字典管理',
    tags: ['数据字典', 'plm_standard_material', 'plm_part_family', 'sys_unit'],
    markdown: base05Dictionaries
  },
  {
    id: 'base-form-designer',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 6,
    title: '第 6 章：动态表单设计器与在线数据收集',
    shortTitle: '动态表单设计器',
    summary: '4 套制造行业表单模板、18 种拖拽控件、JSON/Vue3 源码导出、填报测试、台账与工作流联动。',
    audience: ['业务配置员', '研发/工艺人员', 'IT 开发'],
    icon: 'DocumentChecked',
    targetRoute: '/form-designer',
    targetRouteLabel: '打开动态表单设计器',
    tags: ['动态表单', '子表', 'JSON Schema', 'Vue3导出', '收集数据'],
    markdown: base06FormDesigner
  },
  {
    id: 'base-messages-logs',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 7,
    title: '第 7 章：消息通知中心与系统操作审计日志',
    shortTitle: '消息中心与操作日志',
    summary: '站内收件箱与未读红点、全员公告与钉钉 action_card 双推、今日审计看板与入参脱敏排查。',
    audience: ['全体员工', '系统管理员', '安全审计员'],
    icon: 'Bell',
    targetRoute: '/messages',
    targetRouteLabel: '打开消息通知中心',
    tags: ['消息通知', '未读红点', '钉钉工作通知', '操作日志', '登录日志'],
    markdown: base07MessagesAndLogs
  },
  {
    id: 'base-admin-tools',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 8,
    title: '第 8 章：平台与钉钉设置、数据中心与代码生成器（管理员进阶）',
    shortTitle: '钉钉设置 / 数据中心 / 生成器',
    summary: '钉钉 4 项凭证与 .env 核心参数、PostgreSQL 表浏览与回收站安全红线、4 步代码生成与保护标记。',
    audience: ['系统管理员', 'IT 运维工程师', '开发人员'],
    icon: 'Setting',
    targetRoute: '/settings',
    targetRouteLabel: '打开平台与钉钉设置',
    tags: ['钉钉配置', 'AppSecret', '数据中心', '代码生成器', 'CUSTOM-BEGIN'],
    markdown: base08SettingsDatacenterCodegen
  },
  {
    id: 'base-faq',
    moduleId: 'base',
    moduleName: '基础平台底座',
    order: 9,
    title: '第 9 章：管理员高频场景串烧 & 基础平台报错 FAQ',
    shortTitle: '运维场景与报错 FAQ',
    summary: '新员工入职、离职/调岗降权、表单+流程上线、生产上线 7 项核查清单，以及 10001~10056 FAQ。',
    audience: ['系统管理员', 'IT 运维', '部门负责人'],
    icon: 'QuestionFilled',
    tags: ['FAQ', '10049', '10051', '10053', '上线核查', '入职离职'],
    markdown: base09AdminPlaybooksAndFaq
  }
]

export const PLM_CHAPTERS: HelpChapter[] = [
  {
    id: 'plm-quick-start',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 0,
    title: '第 0 章：快速入门 — 登录、界面认识与 5 分钟上手',
    shortTitle: '快速入门与登录',
    summary: '钉钉扫码/免登/账号登录、页面布局、岗位权限说明与审批去哪办。',
    audience: ['全体新员工', '研发设计', '工艺', '车间/质检'],
    icon: 'Compass',
    targetRoute: '/',
    targetRouteLabel: '返回工作台',
    tags: ['登录', '钉钉', '权限', '审批入口'],
    markdown: plm00QuickStart
  },
  {
    id: 'plm-coding',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 1,
    title: '第 1 章：核心业务规则与编码红线（防踩坑必读）',
    shortTitle: '编码规则与红线',
    summary: '非标作业号 (T|P)YYNNN、进主物料规则、5类物料校验、CAD 文件名红线与图纸三阶段。',
    audience: ['研发工程师', '工艺工程师', '标准化', '图文档管理员'],
    icon: 'WarningFilled',
    tags: ['T26012', 'P26012', '编码', '20010', '三阶段'],
    markdown: plm01CodingAndRules
  },
  {
    id: 'plm-materials',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 2,
    title: '第 2 章：主物料与版本字典操作手册',
    shortTitle: '主物料与版本字典',
    summary: '建料查重、编码助手（WG/BZ/部件族）、发布锁定、改版派生、BOM 反查与出入库过账。',
    audience: ['研发工程师', '工艺', '标准化', '库管'],
    icon: 'Document',
    targetRoute: '/materials',
    targetRouteLabel: '打开主物料字典',
    tags: ['编码助手', 'WG', 'BZ', '改版', '库存过账'],
    markdown: plm02Materials
  },
  {
    id: 'plm-documents',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 3,
    title: '第 3 章：图文档管理、3D 数字样机与 SolidWorks 插件',
    shortTitle: '图文档 / 3D / CAD 插件',
    summary: '传图建档、红章查图与标注、钉钉待办会签、成套发放转工单、3D 爆炸剖切与 SW 一键检入。',
    audience: ['机械/电气设计', '图文档管理员', '技术主管', '车间/质检'],
    icon: 'Files',
    targetRoute: '/documents',
    targetRouteLabel: '打开图文档管理',
    tags: ['SolidWorks', '3D 视界', '受控发放', '审图标注', '借阅'],
    markdown: plm03DocumentsAndCad
  },
  {
    id: 'plm-bom',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 4,
    title: '第 4 章：多级 BOM 树与谱系操作手册',
    shortTitle: '多级 BOM 树与谱系',
    summary: '搭装配树、平铺定额汇总、EBOM 转 MBOM 与四色对齐、150% 超级选配、Excel 逆向导入。',
    audience: ['研发工程师', '工艺工程师'],
    icon: 'Share',
    targetRoute: '/bom-designer',
    targetRouteLabel: '打开 BOM 设计器',
    tags: ['EBOM', 'MBOM', '150% 选配', '逆向导入', 'SBOM'],
    markdown: plm04BomDesigner
  },
  {
    id: 'plm-routings',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 5,
    title: '第 5 章：CAPP 工艺路线与工时操作手册',
    shortTitle: 'CAPP 工艺路线与工时',
    summary: '标准工序库维护、工艺路线绑定 MBOM、准备/单件工时、质量门禁、工位配料与 100% 核算。',
    audience: ['工艺工程师', '生产技术员'],
    icon: 'Connection',
    targetRoute: '/routings',
    targetRouteLabel: '打开 CAPP 工艺路线',
    tags: ['标准工序库', '工时定额', '工位配料', '质检门禁'],
    markdown: plm05Routings
  },
  {
    id: 'plm-ecn',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 6,
    title: '第 6 章：工程变更管理 (ECN) 操作手册',
    shortTitle: '工程变更管理 (ECN)',
    summary: 'ECN 发起、草稿影响反查、跨部门电子签名、BOM 红线保存与落地、一键派生与生效闭环。',
    audience: ['研发工程师', '工艺', '标准化', '技术主管'],
    icon: 'Tickets',
    targetRoute: '/ecn',
    targetRouteLabel: '打开工程变更管理',
    tags: ['ECN', '红线', '影响反查', '电子会签'],
    markdown: plm06Ecn
  },
  {
    id: 'plm-tech-notice',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 7,
    title: '第 7 章：技术通知与长周期采购操作手册',
    shortTitle: '技术通知与长周期采购',
    summary: '非标急购件提前提报（作业号+J-XX）、常用急购件模板、主管审批与物保部钉钉采购待办。',
    audience: ['机械/自动化设计', '技术主管', '物保采购'],
    icon: 'Promotion',
    targetRoute: '/plm/tech-notice',
    targetRouteLabel: '打开技术通知单',
    tags: ['长周期采购', '急购件', '钉钉待办', '422'],
    markdown: plm07TechNotice
  },
  {
    id: 'plm-equipments',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 8,
    title: '第 8 章：出厂机台与一机一码操作手册',
    shortTitle: '出厂机台与一机一码',
    summary: '登记出厂台账、打印金属铭牌与防伪二维码、运行工时填报、易损件维保雷达与免登录扫码。',
    audience: ['装配/调试', '质保部', '售后服务', '图文档/BOM 管理员'],
    icon: 'Monitor',
    targetRoute: '/equipments',
    targetRouteLabel: '打开出厂机台台账',
    tags: ['一机一码', '出厂铭牌', '维保雷达', '服务包'],
    markdown: plm08Equipments
  },
  {
    id: 'plm-faq',
    moduleId: 'plm',
    moduleName: 'PLM 研发工程',
    order: 9,
    title: '第 9 章：典型业务串烧演练 & 常见报错 FAQ',
    shortTitle: '业务串烧与报错 FAQ',
    summary: '标准定型上线/非标订单 T26012/ECN 改版三大串烧演练，以及 20001~422 错误码快速排障。',
    audience: ['全体 PLM 操作员'],
    icon: 'QuestionFilled',
    tags: ['FAQ', '20005', '20010', '20012', '全流程'],
    markdown: plm09WorkflowsAndFaq
  }
]

export const HELP_MODULES: HelpModule[] = [
  {
    id: 'base',
    name: '基础平台底座',
    shortName: '基础平台',
    description: '涵盖登录鉴权与工作台、组织架构与员工档案、角色与 RBAC 权限、工作流引擎与审批工作台、数据字典、动态表单、消息日志及钉钉与运维工具。',
    icon: 'Management',
    ready: true,
    hotKeywords: ['重置密码', '权限分配', '审批工作台', '钉钉配置', '数据字典', '10049'],
    plannedTopics: [],
    chapters: BASE_CHAPTERS
  },
  {
    id: 'plm',
    name: 'PLM 研发工程',
    shortName: 'PLM 研发工程',
    description: '涵盖主物料编码、图文档与 3D/SolidWorks 插件、多级 BOM、CAPP 工艺路线、ECN 工程变更、技术通知单与出厂一机一码。',
    icon: 'Box',
    ready: true,
    hotKeywords: ['非标作业号', 'SolidWorks', 'BOM 选配', 'ECN 红线', '20005', '维保雷达'],
    plannedTopics: [],
    chapters: PLM_CHAPTERS
  },
  {
    id: 'erp',
    name: 'ERP 计划与销售',
    shortName: 'ERP 供应链',
    description: '非标销售订单、项目立项、作业号全链追踪、MPS/MRP 排产与运算、采购收货质检、委外、仓储与成本损益。',
    icon: 'Tickets',
    ready: false,
    hotKeywords: [],
    plannedTopics: [
      '非标销售订单立项与作业号下达',
      '作业号全链视图 8 阶段追踪指南',
      'MPS 主生产计划与 MRP 净需求运算',
      '采购到货质检、工序外协与仓库盘点',
      '单作业号制造成本与毛利损益核算'
    ],
    chapters: []
  },
  {
    id: 'mes',
    name: 'MES 车间与质检',
    shortName: 'MES 车间执行',
    description: '工单派工与齐套检查、工位触屏作业终端、移动扫码报工、现场安灯呼叫、质量门禁、装配谱系与 PLC 试压。',
    icon: 'TrendCharts',
    ready: false,
    hotKeywords: [],
    plannedTopics: [
      '工单派工与齐套控制台操作',
      '工位触屏终端开工报工与无纸化查图',
      '现场安灯呼叫（缺料/设备/质量）与升级处理',
      '质量门禁放行与 As-Built 装配谱系扫码绑定',
      'PLC 打压试验曲线采集与合格证出具'
    ],
    chapters: []
  }
]

export const ALL_HELP_CHAPTERS: HelpChapter[] = HELP_MODULES.flatMap((m) => m.chapters)

export const ROUTE_TO_HELP_DOC_MAP: Record<string, string> = {
  '/': 'base-overview',
  '/dashboard': 'base-overview',
  '/403': 'base-overview',
  '/organize': 'base-organize',
  '/role-permission': 'base-roles',
  '/workflow/tasks': 'base-workflow-tasks',
  '/workflow': 'base-workflow-designer',
  '/workflow/edit': 'base-workflow-designer',
  '/dictionaries': 'base-dictionaries',
  '/form-designer': 'base-form-designer',
  '/form-designer/edit': 'base-form-designer',
  '/messages': 'base-messages-logs',
  '/logs': 'base-messages-logs',
  '/settings': 'base-admin-tools',
  '/datacenter': 'base-admin-tools',
  '/data-center': 'base-admin-tools',
  '/codegen': 'base-admin-tools',
  '/materials': 'plm-materials',
  '/documents': 'plm-documents',
  '/bom-designer': 'plm-bom',
  '/routings': 'plm-routings',
  '/ecn': 'plm-ecn',
  '/plm/tech-notice': 'plm-tech-notice',
  '/plm/tech-notices': 'plm-tech-notice',
  '/equipments': 'plm-equipments'
}

export const HOT_SEARCH_KEYWORDS: string[] = [
  '重置密码',
  '权限分配',
  '审批工作台',
  '非标作业号',
  'SolidWorks',
  'ECN 红线'
]
