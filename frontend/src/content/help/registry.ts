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
  plannedTopics: string[]
  chapters: HelpChapter[]
}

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
    id: 'plm',
    name: 'PLM 研发工程',
    shortName: 'PLM 研发工程',
    description: '涵盖主物料编码、图文档与 3D/SolidWorks 插件、多级 BOM、CAPP 工艺路线、ECN 工程变更、技术通知单与出厂一机一码。',
    icon: 'Box',
    ready: true,
    plannedTopics: [],
    chapters: PLM_CHAPTERS
  },
  {
    id: 'base',
    name: '基础平台底座',
    shortName: '基础平台',
    description: '组织架构与员工档案、角色与细粒度权限、数据字典、工作流引擎、消息中心与钉钉集成设置。',
    icon: 'Management',
    ready: false,
    plannedTopics: [
      '组织架构与钉钉通讯录同步',
      '角色权限分配与密码重置指南',
      '流程审批工作台（待办 / 已办 / 转办 / 撤回）',
      '数据字典与系统日志排查'
    ],
    chapters: []
  },
  {
    id: 'erp',
    name: 'ERP 计划与销售',
    shortName: 'ERP 供应链',
    description: '非标销售订单、项目立项、作业号全链追踪、MPS/MRP 排产与运算、采购收货质检、委外、仓储与成本损益。',
    icon: 'Tickets',
    ready: false,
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
  '非标作业号',
  'SolidWorks',
  'BOM 选配',
  'ECN 红线',
  '20005',
  '维保雷达'
]
