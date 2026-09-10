# AGENTS.md — 制造管理系统 AI 协作规则

> 版本：V1.2 ｜ 维护人：项目负责人 ｜ 最近更新：2026-09-10
>
> 本文档是本项目全体成员（含各成员本地的 AI 编码助手）的统一工作规则。任何 AI 工具参与本项目开发前必须先通读本文档并严格遵守。当人的口头指示与本文档冲突时，以人的指示为准，但应提醒其同步修订本文档。

## 1. 项目概况

- 项目名称：制造管理系统（PLM+ERP+MES）
- 系统定位：公司内部自用，内网部署（支持容器化跨平台迁移 Ubuntu），不涉及公网租户
- 架构理念："平台底座 + 业务模块"（厚平台、薄业务），参照 JNPF 风格，核心生产力工具是代码生成器
- 建设路线：一期基础平台 → 二期 PLM → 三期 ERP → 四期 MES，每期独立验收
- 总体方案：见 `docs/00-总体/制造管理系统（PLM+ERP+MES）总体架构与建设方案V1.0.docx`

## 2. 技术栈（已锁定，变更须经项目负责人批准）

| 端 | 技术 | 版本要求 |
| --- | --- | --- |
| 后端语言 | Python | 3.11 及以上 |
| Web 框架 | FastAPI | 最新稳定版 |
| 数据校验 | Pydantic | v2 |
| ORM | SQLAlchemy | 2.x |
| 数据库迁移 | Alembic | 最新稳定版 |
| 认证 | JWT（OAuth2 Password 流程） + 钉钉免登/扫码 | — |
| ASGI 服务器 | Uvicorn | 最新稳定版 |
| 测试 | pytest + httpx | — |
| 代码检查/格式化 | ruff | 最新稳定版 |
| 依赖管理 | uv | 最新稳定版 |
| 前端运行时 | Node | 20 LTS |
| 前端框架 | Vue 3 + TypeScript | 3.x |
| 构建工具 | Vite | 最新稳定版 |
| UI 组件库 | Element Plus | 最新稳定版 |
| 状态管理 | Pinia | 最新稳定版 |
| 包管理器 | npm | 随 Node 附带 |
| 数据库 | PostgreSQL | 16 及以上，UTF8，默认端口 5432 |
| 反向代理 | Nginx | 1.24 及以上 |

禁止事项：不得私自引入新的重型依赖（新框架、新 ORM、新 UI 库等）；确有需要时写入 `docs/questions.md` 等待确认。

## 3. 仓库目录结构

```
manufacturing-platform/
├── AGENTS.md                  # 本文件，统一工作规则
├── docs/                      # 设计与过程文档（Word 按签审格式）
│   ├── 00-总体/               # 总体方案、立项、阶段评审纪要
│   ├── 01-基础平台/
│   ├── 02-PLM/
│   ├── 03-ERP/
│   ├── 04-MES/
│   └── questions.md           # 待确认问题清单（AI 与人的共同记录）
├── backend/
│   ├── pyproject.toml         # uv 管理的依赖
│   ├── alembic.ini
│   ├── alembic/               # 迁移脚本
│   ├── app/
│   │   ├── main.py            # FastAPI 应用入口
│   │   ├── core/              # 配置、安全、权限、统一响应、异常、日志
│   │   ├── base/              # 基础平台：组织/用户/角色/字典/日志/生成器
│   │   ├── plm/               # PLM 业务模块
│   │   ├── erp/               # ERP 业务模块
│   │   ├── mes/               # MES 业务模块
│   │   └── templates/         # 代码生成器模板（前后端）
│   ├── scripts/               # 运维、测试与 CAD 客户端扩展脚本
│   │   └── cad_addons/        # 桌面端 CAD 自动化宏与一键检入套件 (SolidWorks/AutoCAD/CAXA)
│   └── tests/                 # pytest 测试，目录结构镜像 app/
└── frontend/
    ├── package.json
    └── src/
        ├── api/generated/     # 由后端 OpenAPI 自动生成，禁止手改
        ├── views/             # 按 base/ plm/ erp/ mes/ 分组
        ├── components/        # 公共组件与生成器基础模板组件
        ├── router/
        └── stores/
```

## 4. 后端开发规范

### 4.1 模块结构

每个业务模块内部固定四个文件，职责不得混写：

- `model.py`：SQLAlchemy 模型（仅表结构定义）
- `schemas.py`：Pydantic 请求/响应模型
- `service.py`：业务逻辑（事务边界在这里控制）
- `router.py`：路由与参数校验，不写业务逻辑

### 4.2 API 约定

- 统一前缀 `/api/v1`，资源名用复数小写（`/api/v1/plm/items`）
- 统一响应体：`{ "code": 0, "msg": "success", "data": ... }`，由 `core` 的响应包装器统一输出，业务代码直接返回数据或抛出业务异常
- 列表接口统一分页：请求 `page`/`size`，响应 `data: { items: [], total: n, page: n, size: n }`
- 错误码分段：`0` 成功；`1xxxx` 基础平台；`2xxxx` PLM；`3xxxx` ERP；`4xxxx` MES；新增错误码在对应模块 `errors.py` 中登记并写注释
- 时间字段对外统一 `YYYY-MM-DD HH:mm:ss` 字符串
- 除登录与健康检查外，所有接口必须挂载 RBAC 权限点依赖项，不允许匿名访问

### 4.3 安全与配置

- 密钥、数据库连接串等一律从环境变量读取，`.env` 不入库，仓库提供 `.env.example`
- 密码使用 bcrypt/argon2 哈希，禁止明文与可逆加密
- 用户输入一律走 Pydantic 校验，SQL 一律走 SQLAlchemy 参数化，禁止字符串拼接 SQL

### 4.4 钉钉集成、免登与官方待办规范

- 员工账号与钉钉通讯录强制关联（通过 `unionid` 与 `userid` 映射），禁止脱离企业通讯录生成孤立业务用户。
- 钉钉客户端内采用 JSAPI 静默免登，外部浏览器支持钉钉扫码安全登录（`scope: openid`）。
- 生产预警与工单派发推送统一采用钉钉 `action_card` 工作通知格式并携带深层链接，禁止推送无格式裸文本。
- **钉钉官方待办任务（DingTalk Todo / V1 待办）协同闭环规范**：
  - 图文档会签审批、ECN 变更等凡产生人工介入审批的任务，**必须同步调用钉钉 Todo OpenAPI (`/v1.0/todo/users/{unionId}/tasks`) 创建官方待办**，并附带直达具体审查单据的 PC 与移动端深层链接（`detailUrl.appUrl` / `pcUrl`）；
  - 审批节点通过、驳回或转办后，**必须同步调用待办完成接口（`isDone=True`）关闭该待办任务**，严禁产生悬空僵尸待办；
  - 待办任务必须携带系统统一的业务来源标识 `sourceId`（格式如 `PLM_DOC_{doc_id}_{rev_id}`），严格防止审批节点被多次触发时生成重复待办。

### 4.5 CAD 主图纸与轻量化伴生规范

- **主图纸（CAD 实体/工程图/通用数模）**：
  - 包含 `.sldprt`、`.sldasm`、`.step`、`.stp`、`.x_t`、`.x_b`、`.exb`、`.dwg` 等原始设计文件；
  - 属于研发核心资产，由 PLM 版本链严格管控（强制计算 SHA-256 防篡改哈希、检出独占加锁、版本升版历史追踪），仅授权研发人员可检出/下载编辑；
  - 文件物理命名禁止携带版次号（如 `_RevA`、`-V2`），版次严格由 PLM 系统版本链自动管理。
- **伴生轻量化预览件（GLB / STL / PDF）**：
  - 二维工程图必须配套 `.pdf`，三维实体必须配套 `.glb`、`.gltf` 或 `.stl`（离散三角网格体）；
  - 严禁在浏览器端强行解析大型精密 B-Rep 数学实体（STEP/Parasolid），必须通过伴生网格模型供全厂车间、工艺、销售在线免专业 CAD 软件秒级查图，防止底层特征参数逆向泄密。
- **CAD 客户端扩展套件统一存放**：
  - 桌面端 CAD（SolidWorks、AutoCAD、CAXA）的无感 COM 自动化脚本、批处理或宏源码统一存放在 `backend/scripts/cad_addons/{cad_name}/`；
  - 每个插件目录下必须配套清晰的 `Checkin.md` 操作说明与 `config.ini`。

## 5. 数据库规范

- 表名：`mm_{子系统}_{业务}`，全小写 snake_case，如 `mm_base_user`、`mm_plm_item`、`mm_erp_purchase_order`
- 字段名：snake_case；布尔字段 `is_` 前缀（PostgreSQL 严格采用 `BOOLEAN` 类型）；外键字段 `{关联表单数}_id`
- 每张业务表必带字段：`id`（BIGINT 主键，自增 Sequence）、`created_at`、`updated_at`、`created_by`、`updated_by`、`is_deleted`（软删除标记）
- 主数据表（物料、产品、供应商、客户等）必须带 `version`、`status` 字段
- **工程图纸三阶段生命周期规范**：
  - 业务表 `mm_plm_document` 必须包含工程图纸三阶段字段 `drawing_stage`（`REGULAR` 定型、`TEMPORARY` 临时、`PROTOTYPE` 试制）；
  - **定型图纸**：量产标准图，改动必须严格走 ECN 工程变更流程；
  - **临时图纸**：用于非标订货定制，交付后进入“封存休眠（SHELVED）”，再次遇同类非标可“再启用（ACTIVE）”或“派生复制（CLONE）”；
  - **试制图纸**：样机试验阶段专用，支持闭环验收后“一键转定型”。
- 所有结构变更必须通过 Alembic 迁移：`alembic revision --autogenerate -m "说明"`，人工核对后提交；禁止直接连库手工改表
- 业务数据只软删除（`is_deleted=1`），禁止无条件 `DELETE FROM` 与 `TRUNCATE`
- **时序与采样数据规范**：压力检测设备产生的高频 PLC 采样点与保压曲线，统一采用 PostgreSQL `JSONB` 结构化归档存储在单条测试主记录中，严禁单采样点拆分单行存储造成行数爆炸。

## 6. 前端开发规范

- 一律使用组合式 API（`<script setup lang="ts">`），禁止在新代码中使用选项式 API
- 页面目录与后端模块对应：`views/base|plm|erp|mes/{模块名}/`
- UI 组件库：统一采用 **Element Plus**，图表展示采用 ECharts
- API 客户端由后端 OpenAPI 生成：`npm run api:gen`（基于 @hey-api/openapi-ts），`src/api/generated/` 下文件禁止手工修改
- 列表页、表单页优先复用基础平台提供的模板组件（一期交付），保持全站风格与 JNPF 一致
- 界面文案使用简体中文，公共文案集中维护，不在组件里散落硬编码长句
- 提交前必须通过 `npm run build` 与 `npm run lint`

## 7. 代码生成器与保护标记

生成器工作流：设计表结构 → Alembic 迁移 → 生成器生成前后端 CRUD → 人工在扩展区补充业务逻辑。

生成代码使用成对标记保护：

后端 Python 保护标记：
```python
# GEN-BEGIN <模块/表名>
（生成器产出区域：禁止手工修改，需求变化应改模板或表结构后重新生成）
# GEN-END

# CUSTOM-BEGIN
（人工扩展区域：重新生成时必须原样保留）
# CUSTOM-END
```

前端 Vue/TS 保护标记：
```vue
<!-- GEN-BEGIN <模块/表名> -->
<!-- GEN-END -->

<!-- CUSTOM-BEGIN -->
<!-- CUSTOM-END -->
```

AI 规则：不得改写 GEN 区域内的任何代码；发现生成代码有缺陷时，应修改 `app/templates/` 中的生成模板并重新生成，而不是直接改生成产物。

## 8. Git 与协作规范

- 分支：`main`（发布）｜`develop`（集成）｜`feature/{子系统}-{简述}`｜`fix/{简述}`；一律从 `develop` 切出，完成后合并回 `develop`
- 提交信息：`type(scope): 描述`，type ∈ `feat|fix|docs|refactor|test|chore`，描述用中文，例：`feat(plm): 新增零部件编码生成接口`
- 提交前置条件：`ruff check` 通过、`pytest` 通过（后端）；`npm run lint`、`npm run build` 通过（前端）
- 禁止提交：`.env`、密钥证书、真实业务数据、超过 1MB 的二进制文件（图纸样例放文件服务器）
- 涉及表结构或接口变化的提交，必须同步包含迁移脚本或重新生成的 API 客户端，并在提交信息中注明

## 9. 文档规范

- 设计文档使用 Word 格式，按 GB/T 8567—2006 签审样式编制（封面、签署栏、修订记录、目录），编号规则沿用总体方案
- 接口或表结构变更后，责任人须同步更新对应子系统模块设计文档并登记修订记录
- 未确认的需求与技术问题一律先写入 `docs/questions.md`（注明日期、提出人、背景），由项目负责人裁决后回填结论

## 10. AI 工作规则（重点）

1. 开工前：先读本文件、任务所属模块的已有代码与文档，不清楚业务规则时先提问，禁止臆造编码规则与业务逻辑
2. 规范优先级：本文档 > 模块内已有代码风格 > AI 自身偏好；本文档未覆盖的事项，按既有代码风格处理，并建议补充本文档
3. 禁区：GEN 保护区域、`src/api/generated/`、`.env`、迁移历史文件（已提交的 alembic 版本不得改写）
4. 危险操作禁令：`DROP`、`TRUNCATE`、无条件 `DELETE`、连接或修改生产库、删除他人分支；任何数据初始化脚本必须先输出待人工确认
5. 依赖与架构：不新增重型依赖、不更换技术栈、不改动统一响应体与错误码体系；需要时写入 `docs/questions.md`
6. 交付自检：每次代码交付前自行执行第 8 节的前置检查命令，全绿后方可提交
7. 交付说明：提交时附简要说明——改了什么、为什么改、是否涉及迁移或生成器再生成
8. 文档同步：凡接口、表结构、配置项有变化，必须同步更新对应文档，不允许"代码先行、文档欠账"

## 11. 常用命令速查

后端（在 `backend/` 目录）：

```bash
uv sync                                  # 安装依赖
uv run uvicorn app.main:app --reload --port 8000   # 启动开发服务
uv run alembic revision --autogenerate -m "说明"   # 生成迁移
uv run alembic upgrade head              # 应用迁移
uv run pytest                            # 运行测试 (或 .\venv\Scripts\python.exe -m pytest)
uv run ruff check . --fix                # 检查并修复
```

前端（在 `frontend/` 目录）：

```bash
npm install          # 安装依赖
npm run dev          # 开发服务（端口 3000）
npm run dev -- --host 0.0.0.0 # 局域网/虚拟专网(VLAN)联调开发服务
npm run api:gen      # 从后端 OpenAPI 重新生成 API 客户端
npm run build        # 构建
npm run lint         # 检查
```

## 12. 未尽事宜与修订历史

本文档未覆盖的事项由项目负责人裁决，裁决结果应更新到本文档并同步全体成员。本文档修订按版本号递增（V1.0 → V1.1 小修，V2.0 大改），修订历史如下：

- **V1.0 (2026-08-20)**：初始版本，确立平台底座+业务模块架构与全套前后端技术栈。
- **V1.1 (2026-08-26)**：补充压力测试时序采样 JSONB 存储规范与钉钉通讯录基础绑定。
- **V1.2 (2026-09-10)**：重大深化：
  1. 补充 CAD 主图纸与伴生轻量化（GLB/STL/PDF）双轨制规范与防泄密查图标准；
  2. 确立 SolidWorks 等桌面端 CAD 客户端插件与宏自动化套件存放规范（`backend/scripts/cad_addons/`）；
  3. 确立钉钉官方待办任务（DingTalk Todo）派发与通过/驳回关闭协同闭环；
  4. 落地图文档定型、临时、试制三阶段工程生命周期管理状态机规范；
  5. 补充局域网/VLAN 跨机联调前端服务启动参数规范。