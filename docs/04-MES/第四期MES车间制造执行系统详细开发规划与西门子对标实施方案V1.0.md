# 制造管理系统第四期（MES车间制造执行系统）详细开发规划与西门子对标实施方案

> **项目名称**：制造管理系统（PLM+ERP+MES）第四期 —— 车间制造执行系统（MES）  
> **设计基准**：严格对标 **西门子工业级 MES 标杆（Siemens Opcenter Execution Discrete，原 SIMATIC IT）** 与 **Opcenter Quality**  
> **建设宗旨**：厚平台、薄业务；贯通 PLM 工艺工程定义、ERP 生产计划与物料供应，打造面向高压流体与重型机械装备的车间数字化透明工厂与全生命周期质量闭环。

---

## 一、西门子 MES 系统深度对标矩阵与能力映射

西门子 **Siemens Opcenter Execution Discrete** 是离散制造（复杂装配、机加工、装备制造）领域的行业黄金标准。本期开发将在吸收其工业级核心精髓的同时，结合公司非标定制装备制造特点进行工程化落地与轻量敏捷裁剪：

| 序号 | 西门子 Opcenter Execution 核心模块 | 西门子系统工业内涵与功能 | 本系统四期 MES 对标实现方案 | 深度与裁量说明 |
| :---: | :--- | :--- | :--- | :--- |
| **1** | **Physical Plant Modeling (ISA-95)** | 工厂/车间/产线/工作中心/工位五级层次模型，工位与设备/工装能力绑定 | **车间与工作中心建模 (`mm_mes_work_center`)**：支持机加、部装、电气、总装、调试、试验等工位定义与设备工装绑定 | 严格遵循 ISA-95 标准层级结构 |
| **2** | **BOP & Kitting Readiness (工艺冻结与齐套)** | 工单下发时自动冻结 BOP 工艺快照，派工前执行前置物料、毛坯与工装齐套性硬件级校验 | **工序冻结与前置齐套校验 (`Kitting Checker`)**：自动检查配套库标准件、零件库毛坯与图纸是否就绪，未齐套禁止派工下发 | 杜绝车间盲目开工和在制品积压 |
| **3** | **Shopfloor Dispatching & Traveler** | 电子流转卡（Traveler / Routing Sheet）流转，唯一序列条码贯穿全工序 | **电子工单流转卡 (`mm_mes_traveler`)**：工单派发自动生成一机一码流转条码，支持工序流转卡打印与工位扫码过站 | 对标西门子 Traveler 电子卡 |
| **4** | **Touch Station & EWI (电子作业指导书)** | 工位触摸一体机无纸化作业，3D/2D 图纸与装配工艺指导书实时随工步联动 | **工位机触屏交互台 (`TouchStationView`)**：集成 PLM 伴生 GLB/STL 3D 数模与工程图 PDF，工人一键查图，高亮装配公差 | 防泄密伴生网格免专业 CAD 查图 |
| **5** | **Opcenter Quality (工序全面质检与NCR)** | 首检、巡检、工序完工检、SPC、缺陷代码库、NCR 不合格品处置闭环 (CAPA) | **工序质检大厅与 NCR 审理单 (`mm_mes_ncr`)**：首检/巡检录入，不合格触发审理单（返工/返修/报废/让步接收），钉钉待办会签 | 闭环管理不合格品与质量追溯 |
| **6** | **SCADA & High-frequency Testing** | 现场自动化设备（西门子 S7/Modbus）数据直采、保压试验时序曲线在线判读 | **设备与试压时序直采引擎 (`mm_mes_pressure_test`)**：强化与 PLC 通讯，PostgreSQL JSONB 归档毫秒级压力曲线，生成出厂试验报告与电子合格证 | 符合公司压力测试特种装备规范 |
| **7** | **Andon & Shopfloor Escalation** | 现场按灯呼叫（缺料、设备、技术、质量、安全），分级超时自动升级 | **现场安灯看板与多级升级 (`mm_mes_andon_event`)**：工位端一秒呼叫，超时未响应自动升级推送钉钉工作通知与待办 | 15分钟班组->30分钟车间主任->1小时技术质量部长 |
| **8** | **Genealogy & Digital Birth Certificate** | As-Built 正反向全息装配追溯谱系树，产品“数字化出生证明” | **双向装配追溯谱系大厅 (`mm_mes_genealogy`)**：输入成台编号一秒展开全零部件批次、装配工人、关键尺寸、试压曲线与合格证 | 满足军工与高可靠性行业溯源要求 |
| **9** | **OEE & Shopfloor Digital Cockpit** | OEE 综合设备效率三维分解（时间稼动率×性能稼动率×质量合格率），车间态势大屏 | **数字化车间指挥大屏与 OEE 看板 (`ShopfloorCockpitView`)**：工单执行甘特、瓶颈工序分析、机台稼动率、车间在制品 WIP 实时透视 | 管理层全局透明管控 |

---

## 二、待确认事项与设计决策（Open Questions）

> [!IMPORTANT]
> ### 1. 工位端硬件与操作终端形式
> - **方案 A（推荐，对标西门子触摸屏工位机）**：在车间关键工位（如机加中心、总装台位、试压间）配置工业平板/一体机触屏电脑，工人刷卡或扫工号牌登录，大按钮触控报工并查看 3D 图纸；同时兼顾手机端钉钉扫描条码；
> - **方案 B（轻量移动优先）**：不配置专用工位触屏硬件，全员采用车间公共扫码枪或工人们自己的手机钉钉进行扫码报工与查图。

> [!IMPORTANT]
> ### 2. 关键零部件追溯粒度控制（Genealogy 深度）
> - **方案 A（推荐，分级追溯）**：成台总成（CP）与核心高压受压零件（如泵体、阀块、缸筒）执行**单件序列号级（SN）**终身追溯；标准螺栓、密封圈等外购件执行**采购批次号级（LOT）**追溯，平衡工人扫码工作量与溯源精准度；
> - **方案 B（全量单件追溯）**：无论零部件大小全量贴单件二维码并逐个扫码装配（工位记录负荷较大）。

> [!IMPORTANT]
> ### 3. 现场安灯（Andon）响应超时升级阶梯
> 建议默认阶梯为：
> - 呼叫发起后 **15 分钟** 未响应：推送钉钉应用消息提醒**当班班组长**；
> - **30 分钟** 仍未接单处理：升级推送至**车间主任**与对应责任部门主管（如技术部、质量部）；
> - **60 分钟** 发生停线级异常：直接升级至**生产副总/运营总监**。

---

## 三、总体技术架构与数据库设计

严格遵循 `AGENTS.md` 规范：表名采用 `mm_mes_*`，BIGINT 主键自增 Sequence，软删除 `is_deleted`，高频采样采用 `JSONB`，业务异常定义于 `app/mes/errors.py`（错误码段 `4xxxx`）。

```mermaid
erDiagram
    mm_erp_work_order ||--o{ mm_mes_traveler : "派生电子流转卡"
    mm_mes_traveler ||--o{ mm_mes_operation_execution : "工序过站报工"
    mm_mes_work_center ||--o{ mm_mes_operation_execution : "工位派工"
    mm_mes_operation_execution ||--o{ mm_mes_inspection_record : "触发工序检验"
    mm_mes_inspection_record ||--o| mm_mes_ncr : "异常触发审理单"
    mm_mes_work_center ||--o{ mm_mes_andon_event : "工位安灯呼叫"
    mm_mes_operation_execution ||--o{ mm_mes_genealogy : "关键件条码装配挂接"
    mm_mes_pressure_test ||--|| mm_mes_genealogy : "试压合格证关联"
```

### 1. 核心业务数据表规划

#### (1) `mm_mes_work_center` —— 工作中心与工位主数据表
- `id` (BIGINT, 主键)
- `center_code` (VARCHAR(50), 唯一索引，如 `WC-MACH-01`, `WC-ASSY-02`, `WC-TEST-01`)
- `center_name` (VARCHAR(100), 工作中心名称，如 `数控卧加单元`, `总装液压装配区`, `超高压脉冲打压间`)
- `workshop` (VARCHAR(50), 所属车间: 机加一车间, 机加二车间, 总装集成车间)
- `work_center_type` (VARCHAR(30), 类型: MACHINING 机加, ASSEMBLY 装配, WELDING 焊接, ELECTRICAL 电气, TESTING 检测调试)
- `capacity_hours_per_day` (FLOAT, 额定单日工时产能，默认 16.0 小时两班倒)
- `default_operator_id` (BIGINT, 责任班组长/工位长)
- `bound_equipment_ids` (JSONB, 绑定设备清单，关联 `mm_plm_equipment.id`)
- `status` (INTEGER, 1有效 0停用)

#### (2) `mm_mes_traveler` —— 电子工单流转卡 / 派工流程卡表
- `id` (BIGINT, 主键)
- `traveler_no` (VARCHAR(50), 唯一索引，条码如 `TRV-20260918-0001`)
- `work_order_id` (BIGINT, 索引，外键关联 `mm_mes_work_order.id`)
- `job_no` (VARCHAR(20), 索引，如 `T26012` 非标作业号)
- `material_id` (BIGINT, 零件/成品主档ID)
- `serial_no` (VARCHAR(50), 唯一单件序列号，如 `T26012-3DY400-60-01`)
- `planned_qty` / `completed_qty` / `scrap_qty` (FLOAT, 计划数/合格完工数/报废数)
- `current_operation_seq` (INTEGER, 当前停留在第几道工序，如 10, 20, 30)
- `current_work_center_id` (BIGINT, 当前所在工作中心)
- `kitting_status` (VARCHAR(20), 齐套状态: READY 齐套, SHORTAGE 缺料)
- `frozen_routing_snapshot` (JSONB, 下发时冻结的工艺工序快照，防止后期改动)
- `status` (VARCHAR(30), 状态: CREATED, RELEASED, IN_PROGRESS, PAUSED, COMPLETED, SCRAPPED)

#### (3) `mm_mes_operation_execution` —— 工序过站执行与工时报工明细表
- `id` (BIGINT, 主键)
- `traveler_id` (BIGINT, 外键关联 `mm_mes_traveler.id`, 索引)
- `operation_no` (VARCHAR(50), 工序号，如 `OP-10`, `OP-20`)
- `operation_name` (VARCHAR(100), 工序名称，如 `车削螺纹`, `柱塞装配`, `高压气密性试验`)
- `work_center_id` (BIGINT, 执行工作中心)
- `operator_id` / `operator_name` (报工工人)
- `equipment_id` (加工设备ID，关联 `mm_plm_equipment`)
- `clock_in_time` (DATETIME, 开工打卡时间)
- `clock_out_time` (DATETIME, 完工打卡时间)
- `setup_time_mins` (FLOAT, 准备工时分钟)
- `runtime_mins` (FLOAT, 实际加工工时分钟)
- `standard_labor_hours` (FLOAT, 工艺定额工时)
- `good_qty` (FLOAT, 本次合格交验数)
- `defect_qty` (FLOAT, 不合格次品数)
- `ewi_viewed` (BOOLEAN, 是否已确认阅读电子作业指导书)
- `status` (VARCHAR(20), PENDING, IN_PROGRESS, COMPLETED, INTERRUPTED)

#### (4) `mm_mes_inspection_spec` —— 工序质检规程与特性标准表
- `id` (BIGINT, 主键)
- `operation_name` (VARCHAR(100), 关联标准工序)
- `material_category` (VARCHAR(30), 物料类别: CP, BJ, LJ, WG, BZ)
- `inspection_stage` (VARCHAR(30), 质检阶段: FIRST_ARTICLE 首检, PATROL 巡检, IN_PROCESS 工序检, FINAL 终检)
- `inspection_items` (JSONB, 检验项目明细：检验特性名、检测量具、标准目标值、公差上限/下限、是否破坏性试验、是否阻断性门禁)

#### (5) `mm_mes_inspection_record` —— 工序质量检验记录表
- `id` (BIGINT, 主键)
- `record_no` (VARCHAR(50), 唯一索引，如 `INSP-20260918-0001`)
- `traveler_id` (BIGINT, 外键关联流转卡)
- `execution_id` (BIGINT, 外键关联工序执行记录)
- `inspector_id` / `inspector_name` (专检/自检质检员)
- `inspection_stage` (VARCHAR(30), FIRST_ARTICLE, PATROL, STATION_CHECK, FINAL)
- `sample_size` (INTEGER, 抽检样本数)
- `actual_measurements` (JSONB, 实际实测数值矩阵与量规读数)
- `judgment` (VARCHAR(20), PASS 合格, FAIL 不合格, CONCESSION 特采让步)
- `ncr_id` (BIGINT, 若判定不合格，关联生成的审理单ID)

#### (6) `mm_mes_ncr` —— 不合格品审理单 (Non-Conformance Report / MRB)
- `id` (BIGINT, 主键)
- `ncr_no` (VARCHAR(50), 唯一单号，如 `NCR-20260918-001`)
- `job_no` (VARCHAR(20), 非标作业号)
- `traveler_id` (BIGINT, 关联流转卡)
- `defect_code` (VARCHAR(50), 缺陷分类代码: 尺寸超差, 裂纹砂眼, 硬度不达标, 装配卡涩, 试压渗漏)
- `defect_desc` (TEXT, 现场异常现象详述与附图)
- `containment_action` (VARCHAR(100), 应急遏制措施: 立即停机隔离、全数排查)
- `disposition` (VARCHAR(30), 审理处置结论: REWORK 返工, REPAIR 返修, SCRAP 报废, USE_AS_IS 让步接收特采)
- `rework_instructions` (TEXT, 技术部返工工艺方案)
- `responsible_dept` (VARCHAR(50), 责任归属部门: 机加车间, 采购外协, 研发设计, 工艺设计)
- `dingtalk_todo_task_id` (VARCHAR(100), 钉钉官方待办任务ID，支持多方协同会签)
- `status` (VARCHAR(30), DRAFT, IN_REVIEW, APPROVED, CLOSED)

#### (7) `mm_mes_andon_event` —— 现场安灯异常呼叫与协同升级表
- `id` (BIGINT, 主键)
- `event_no` (VARCHAR(50), 唯一单号，如 `ANDON-20260918-001`)
- `work_center_id` (BIGINT, 发起工作中心/工位)
- `andon_type` (VARCHAR(30), 异常类型: MATERIAL 缺料, EQUIPMENT 设备故障, QUALITY 质量异常, TECH 图纸技术疑问, SAFETY 安全隐患)
- `urgency_level` (VARCHAR(20), 级别: GENERAL 一般, URGENT 紧急, CRITICAL 停线)
- `initiator_id` / `initiator_name` (呼叫发起工人)
- `description` (TEXT, 呼叫现场描述)
- `responder_id` / `responder_name` (当前响应责任人)
- `trigger_time` (DATETIME, 呼叫发起时间)
- `response_time` (DATETIME, 响应接单时间)
- `resolve_time` (DATETIME, 现场恢复解决时间)
- `downtime_minutes` (FLOAT, 停线/停工工时损失分钟)
- `escalation_level` (INTEGER, 当前升级梯级: 1班组, 2车间, 3总监/厂级)
- `status` (VARCHAR(20), OPEN 呼叫中, ACCEPTED 已接单处理, RESOLVED 已解决关闭)

#### (8) `mm_mes_genealogy` —— 正反向装配与质量全息谱系表 (As-Built Tree)
- `id` (BIGINT, 主键)
- `parent_serial_no` (VARCHAR(50), 索引，父级总成/整机序列号，如 `T26012-3DY400-60-01`)
- `child_material_id` (BIGINT, 子零部件主档ID)
- `child_serial_or_lot_no` (VARCHAR(50), 索引，子零件序列号或批次号)
- `child_name` / `child_spec` (子零件名称规格)
- `installed_work_center_id` (BIGINT, 装配工作中心)
- `installer_id` / `installer_name` (装配操作工)
- `install_time` (DATETIME, 装配上件时间)
- `torque_or_test_value` (VARCHAR(100), 装配关键扭矩/初装测隙值)

---

## 四、系统功能模块划分与前端视图设计

前端文件统一归档于 `frontend/src/views/mes/`，保持与 JNPF 及系统现有风格统一：

### 1. 计划调度与流转中心
- **工单派工与齐套性控制台 (`views/mes/DispatchCenterView.vue`)**：
  - 呈现工单待派工池，一键执行“齐套性预检（物料/工装/图纸）”；
  - 针对齐套工单，自动生成并批量打印带二维码的《电子工单流转卡（Traveler）》；
  - 提供工位机台负荷甘特图，支持工单拖拽微调派工。

### 2. 工位现场交互与无纸化查图
- **工位机大屏触屏工作台 (`views/mes/TouchStationView.vue`)**：
  - 针对工业触摸屏优化（大按键、高对比度、支持戴手套触控）；
  - 工人扫卡/扫流转卡过站：【开工】、【暂停】、【完工报工】；
  - **EWI 电子作业指导与图纸联动**：右侧分栏秒级呈现当前工序对应的受控二维工程图（PDF）与 3D 装配轻量化模型（GLB/STL），支持触控旋转、缩放与爆炸图查看，严防装错件；
  - 快捷呼叫安灯（红/黄/蓝按键，一秒报修或报缺料）。

### 3. 全过程质量与不合格品闭环 (Opcenter Quality)
- **工序检验工作大厅 (`views/mes/QualityInspectionView.vue`)**：
  - 检验员待检工序任务池，自动加载当前工序的《特性尺寸与公差规程》；
  - 支持实测读数快速录入与越差红色高亮预警；
  - 合格一键放行过站；不合格一键触发 NCR 流程。
- **不合格品审理单中心 (NCR) (`views/mes/NcrManagementView.vue`)**：
  - 缺陷分类柏拉图统计（Pareto Chart）；
  - 审理处置单审批流（返工/返修/报废/特采），打通钉钉待办会签；
  - 处置执行闭环（返工工步自动追加至流转卡重新交验）。

### 4. 现场安灯与事件协同
- **车间安灯电子看板 (`views/mes/AndonBoardView.vue`)**：
  - 动态呈现各工位实时运行状态（正常绿、报警黄、停机红）；
  - 挂载声光报警与倒计时计时器；
  - 记录各异常事件的响应耗时与处理平均耗时（MTTR / MTBF）。

### 5. 数字化出生证明与谱系追溯大厅
- **产品全息双向追溯大厅 (`views/mes/GenealogyTraceView.vue`)**：
  - **正向追溯**：输入原料/零件批次号 ➔ 检索流向了哪几台成品设备、交付给了哪家客户；
  - **反向追溯**：输入成台出厂序列号（如 `T26012-01`） ➔ 树状展开其完整“数字化出生证明”：各关键件批次来源、装配人与时间、关键尺寸首检值、电气接线记录、联机调试签字、出厂高频打压试验时序曲线及合格证书。

### 6. 车间管理指挥中心与 OEE 效能看板
- **车间数字化指挥大屏 (`views/mes/ShopfloorCockpitView.vue`)**：
  - 全厂在制品（WIP）各车间堆积热力图；
  - 当日工单完工达成率、各工序合格率趋势；
  - 关键设备 OEE 稼动率分析柱状图（时间利用率 × 性能利用率 × 合格品率）。

---

## 五、四期实施阶段与里程碑路线图

为确保敏捷迭代、稳扎稳打且持续可用，建议将第四期 MES 划分为 **4 个敏捷里程碑（M1 ~ M4）**，每个里程碑均可独立验收与交付上线：

```mermaid
gantt
    title 第四期 MES 敏捷开发里程碑规划
    dateFormat  YYYY-MM-DD
    section M1 基础建模与电子流转卡
    工位/工作中心建模 (ISA-95)           :m1_1, 2026-09-20, 5d
    齐套性预检引擎与工艺快照冻结       :m1_2, after m1_1, 5d
    电子工单流转卡 (Traveler) 与条码打印 :m1_3, after m1_2, 5d
    section M2 工位触屏与无纸化EWI
    工位机触屏交互工作台 (TouchStation) :m2_1, 2026-10-05, 6d
    EWI 电子作业指导与 3D/PDF 图纸联动  :m2_2, after m2_1, 5d
    车间安灯呼叫 (Andon) 与钉钉多级协同  :m2_3, after m2_2, 5d
    section M3 质量全过程与PLC数据直连
    工序质检大厅 (首检/巡检/完工检)     :m3_1, 2026-10-21, 6d
    NCR 不合格品审理单与钉钉会签闭环    :m3_2, after m3_1, 5d
    PLC 试压直采与高频数据时序增强      :m3_3, after m3_2, 5d
    section M4 全息追溯与OEE指挥大屏
    双向 As-Built 谱系与数字化出生证明  :m4_1, 2026-11-06, 6d
    OEE 设备综合效率与稼动率分析引擎    :m4_2, after m4_1, 5d
    车间数字化管理驾驶舱大屏            :m4_3, after m4_2, 6d
```

### 里程碑交付目标：
1. **M1 阶段（工序调度与流转条码）**：
   - 物理工厂五级建模完成，工单实现下发前“图纸/外购件/毛坯”齐套性校验；
   - 随工单打印唯一二维码流转卡（Traveler），工人扫码即可定位工序。
2. **M2 阶段（车间触屏无纸化与安灯协同）**：
   - 工位机触屏上线，实现工人一键开工完工与实施工时采集；
   - 工位机直接调用 PLM 伴生 3D 模型与图纸，杜绝错装漏装；
   - 安灯系统上线，现场缺料、设备异常 15 分钟未响应自动升级推送钉钉工作通知。
3. **M3 阶段（质量严控与自动化打压）**：
   - 首检、巡检、工序终检全线上化，检验不合格直接截断过站并生成 NCR 审理单；
   - PLC 试压台直采对接，出厂压力试验曲线自动归档并关联非标作业号。
4. **M4 阶段（数字化出生证明与车间驾驶舱）**：
   - 产品全息装配追溯谱系大厅上线，输入产品序列号即可一键导出“数字化出厂档案（PDF/网页版）”；
   - 车间大屏实时透视 WIP 在制品分布与设备 OEE 综合利用率。

---

## 六、验证与验收方案

### 1. 自动化单元测试与回归测试
- 在 `backend/tests/` 新增 MES 完整测试套件：
  - `tests/test_mes_work_center.py`（工作中心与工位能力验证）
  - `tests/test_mes_traveler.py`（电子流转卡生成与过站状态机推进）
  - `tests/test_mes_inspection_and_ncr.py`（首检质检、公差越差与 NCR 审理闭环）
  - `tests/test_mes_andon.py`（安灯呼叫、超时计时与钉钉协同升级）
  - `tests/test_mes_genealogy.py`（双向树状追溯谱系遍历性能）
- 后端保证 `pytest` **100% 通过**，`ruff check` 0 报错；
- 前端通过 `npm run lint` 与 `npm run build` 生产构建。

### 2. 真实非标作业号全场景端到端实测（以 T26012 为例）
- 选用非标作业号 `T26012`（成台试验台），全链路走通：
  `销售通知单 ➔ 长周期采购入库 ➔ 技术资料受控发放 ➔ 工单生成并齐套预检 ➔ 打印 Traveler 条码 ➔ 工位机触屏扫码开工 ➔ EWI 查阅 3D 伴生模型 ➔ 首检合格过站 ➔ 联机调试 ➔ 高频 PLC 打压试验 ➔ 包装发运出库 ➔ 反向调取数字化出生证明`。
