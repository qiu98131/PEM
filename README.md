# 制造管理系统（PLM+ERP+MES）

面向压力检测设备制造企业定制开发的一体化协同管理平台，按"平台底座 + 业务模块"理念建设（参照 JNPF 风格）。技术栈为 **Python FastAPI + Vue 3 + Element Plus + 钉钉开放平台**，内网部署。

当前进度：一期基础平台主体功能已完成（认证与钉钉免登、组织/岗位/角色/权限、用户管理、数据中心、钉钉通讯录同步与消息推送），PLM / ERP / MES 核心业务模块基础功能已搭建，数据库正处于 SQLite → PostgreSQL 16 迁移阶段。

---

## 技术栈

| 端 | 技术 |
| --- | --- |
| 后端 | Python 3.11+（当前环境 3.14）、FastAPI、SQLAlchemy 2.x、Pydantic v2、Uvicorn |
| 认证 | JWT（python-jose，HS256）+ bcrypt 密码哈希 + 钉钉免登 |
| 前端 | Vue 3、Vite 5、Element Plus、Pinia、Vue Router、Axios、ECharts、dingtalk-jsapi |
| 数据库 | SQLite（开发）→ PostgreSQL 16（目标，迁移中） |
| 集成 | 钉钉开放平台（免登、通讯录同步、工作通知） |

---

## 功能模块

### 1. 基础平台（系统管理）

- 账号登录与钉钉免登（JWT 令牌，自动获取员工姓名、部门、工号）
- 多级组织架构、岗位、角色管理（组织带钉钉部门 ID 映射）
- 菜单 + 按钮级权限树、角色授权、按部门的数据权限范围
- 用户管理（分页查询、启停用、重置密码）
- 钉钉通讯录同步（异步任务）、工作通知消息推送

### 2. 数据中心（JNPF 风格）

- 基础数据类型、组件映射、标准字段管理
- 数据源管理与连接测试、数据表元数据维护（建表/改表/查数）
- 数据集定义与执行、数据服务 API 发布与在线调用

### 3. PLM 研发工程

- 物料主数据字典（自制件/外购件/外协件/整机、压力等级、规格参数、图纸关联）
- 多级 BOM 树形设计器（层级展开、位号管理、单台用量计算与装配说明）

### 4. ERP 计划与供应链

- 非标项目制订单管理（项目进度追踪、交付日期倒计时、合同金额）

### 5. MES 车间执行

- 生产工单派工与流转（下料 → CNC 机加 → 焊接 → 总装 → PLC 电气 → 联调 → 打压）
- 移动端扫码报工（适配手机与车间 PDA，工人一键扫码提交工时与报废数）

### 6. 打压检测中心

- 采集打压时间-压力曲线（升压、保压、泄压）
- 自动判定合格/不合格，一键生成《出厂压力标定合格证书》

---

## 目录结构

```
PLM/
├── AGENTS.md                  # AI 协作规则（全员与各成员 AI 必读）
├── README.md
├── 制造管理系统（PLM+ERP+MES）总体架构与建设方案V1.0.docx
├── backend/
│   ├── main.py                # FastAPI 应用入口（注册全部 /api/v1 路由）
│   ├── requirements.txt
│   ├── .env.example           # 环境变量模板（复制为 .env 后填写）
│   ├── init_data.py           # 种子数据初始化（JNPF 风格组织树等）
│   ├── migrate_to_pg.py       # SQLite → PostgreSQL 迁移脚本
│   ├── app/
│   │   ├── core/              # 配置、数据库会话、JWT 与密码安全
│   │   ├── api/v1/            # 路由层（11 个模块，见下表）
│   │   ├── models/            # SQLAlchemy 模型
│   │   ├── schemas/           # Pydantic 请求/响应模型
│   │   └── services/          # 业务逻辑（钉钉、组织、权限、数据中心）
│   └── venv/                  # Python 虚拟环境（不入库）
├── frontend/
│   └── src/
│       ├── views/             # 页面：登录/工作台/物料/BOM/项目/工单/打压/移动报工/设置
│       │   ├── base/          # 组织管理、角色权限
│       │   └── datacenter/    # 数据中心
│       ├── components/        # 主布局、用户选择弹窗
│       ├── directives/        # v-permission 按钮权限指令
│       ├── router/ stores/ api/
├── start_all.bat              # 一键启动前后端
├── start_backend.bat / start_frontend.bat
├── start_cpolar.bat           # 钉钉本地调试用内网穿透
└── tools/                     # cpolar 等本地工具（按 .gitignore 规则不入库）
```

---

## 快速启动

### 环境要求

- Python 3.11 及以上（仓库内虚拟环境为 3.14）
- Node 20 LTS
- PostgreSQL 16（可选，完成迁移后使用）

### 后端

```bat
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
rem 编辑 .env：填写钉钉凭证与数据库连接串

python init_data.py
rem 启动开发服务（热重载）
.\venv\Scripts\python.exe -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

- 后端服务：`http://localhost:8000`
- Swagger 接口文档：`http://localhost:8000/docs`（Redoc：`/redoc`）

### 前端

```bat
cd frontend
npm install
npm run dev
```

- 页面地址：`http://localhost:3000`（`/api` 已代理至后端 8000 端口）

### 一键启动

双击根目录 **`start_all.bat`**，同时拉起前后端服务。

### 迁移到 PostgreSQL（可选）

```bat
pip install psycopg2-binary
python migrate_to_pg.py
rem 脚本自动创建 plm_system 库、建表并将 SQLite 数据迁移过去
rem 完成后将 .env 中 DATABASE_URL 改为 postgresql://user:pass@host:5432/plm_system
```

---

## API 模块一览

全部挂载于 `/api/v1` 前缀，接口明细见 Swagger 文档：

| 前缀 | 模块 | 说明 |
| --- | --- | --- |
| `/auth` | 认证与免登 | 账号登录、钉钉免登、用户权限查询 |
| `/organizes` | 组织与岗位 | 组织树、组织/岗位/角色增删改查 |
| `/users` | 用户与员工 | 分页查询、增删改、启停用、重置密码 |
| `/permissions` | 角色与权限 | 权限树、角色授权、数据范围、成员管理 |
| `/data-center` | 数据中心 | 数据类型/组件映射/标准字段/数据源/数据集/数据服务 |
| `/materials` | 物料主数据（PLM） | 物料字典增删改查 |
| `/boms` | 多级 BOM（PLM） | BOM 头管理与树形结构 |
| `/projects` | 项目与生产订单（ERP） | 项目订单管理 |
| `/work-orders` | 生产工单与报工（MES） | 工单、派工、报工 |
| `/pressure-tests` | 打压测试 | 试验记录与合格证书 |
| `/dingtalk` | 钉钉集成 | 配置、连通测试、通讯录同步、工作通知 |

## 数据表概览

- 系统管理：`users`、`mm_base_organize`、`mm_base_position`、`mm_base_role`、`mm_base_user_role`、`mm_base_permission`、`mm_base_role_permission`、`mm_base_role_dept`
- 数据中心：`mm_base_data_type`、`mm_base_widget_mapping`、`mm_base_standard_field`、`mm_base_data_source`、`mm_base_dataset`、`mm_base_data_service`
- 业务数据：`materials`、`bom_headers`、`bom_items`、`projects`、`work_orders`、`work_reports`、`pressure_test_records`

表结构当前由 `Base.metadata.create_all` 自动创建（后续将切换为 Alembic 迁移管理，见"待办事项"）。

---

## 钉钉内部应用配置

1. 打开 [钉钉开发者后台 (open-dev.dingtalk.com)](https://open-dev.dingtalk.com/)，创建企业内部应用。
2. 将获取的 `AppKey`、`AppSecret`、`AgentId`、`CorpId` 填入 `backend/.env` 或前端【钉钉集成设置】页面。
3. 在钉钉开发者后台配置微应用首页地址：
   - 本地调试：运行 `start_cpolar.bat` 用内网穿透映射本地 `http://localhost:3000`；
   - 生产环境：填写内网服务器域名 / IP 地址。

---

## 开发约定与待办事项

团队协作与 AI 辅助开发规则统一见 **`AGENTS.md`**（分支与提交规范、表命名、软删除、交付自检等），建设路线与总体设计见总体方案文档。

对照 AGENTS.md 的工程化待办：

1. 引入 **Alembic** 管理表结构变更，替代 `create_all` 自动建表；
2. 业务接口挂载 **RBAC 权限点依赖项**，统一响应体 `{code, msg, data}` 与 `page/size` 分页；
3. 表名统一为 `mm_{子系统}_{业务}` 规范；物理删除改为软删除（`is_deleted`）；
4. 补充 `tests/` 与 `ruff` 配置、前端 `lint` 脚本；`psycopg2`（或 asyncpg）补入 `requirements.txt`；
5. 前端逐步迁移 TypeScript，UI 组件库统一收敛到 Element Plus。
