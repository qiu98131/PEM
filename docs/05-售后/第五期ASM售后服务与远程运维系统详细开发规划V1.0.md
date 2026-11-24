# 制造管理系统第五期（ASM 售后服务与远程运维系统）详细开发规划 V1.0

> **项目名称**：制造管理系统（PLM + ERP + MES + ASM）第五期 —— 售后服务与远程运维系统（After-Sales Management）  
> **文档版本**：V1.0 ｜ **编制日期**：2026-11-22  
> **适用产品**：70MPa~200MPa+ 超高压水压压力检测设备、柱塞泵机组及非标成套试验台  
> **架构依据**：`AGENTS.md`（V1.3+）及 `docs/questions.md`（`ADR-20261122-016`、`ADR-20261122-017`）

---

## 决策摘要（已锁定核心边界与架构定案）

> [!IMPORTANT]
> 本规划基于项目负责人已拍板的五项业务边界与**单台设备（Python / Web 控制系统）远程运维**需求编制，作为 M1~M3 阶段研发、联调与验收的唯一基线：
> 1. **独立五期子系统**：建立独立一级菜单与业务模块（后端 `backend/app/asm/`、前端 `frontend/src/views/asm/`、表前缀 `mm_asm_*`、API 前缀 `/api/v1/asm/*`、错误码段 **`5xxxx`**、权限前缀 `asm:*`）。
> 2. **质保期双限起算规则**：统一按 **“现场终验收（SAT）合格起 12 个月，或发货出库日起 18 个月，以先到者为准”**（可继承技术协议 `warranty_period_months`）。
> 3. **单号与保外收费规则**：售后报修工单号固定为 **`SR-YYMM-NNN`**；保外有偿备件/维修直接复用 **`PYYNNN`** 非标配件作业号走 ERP 销售订单与成本核算闭环。
> 4. **保内售后成本隔离核算**：建立独立表 **`mm_asm_warranty_cost`**（售后质保费用台账），仅通过 `job_no` 只读关联原整机 `T` 号用于全生命周期毛利透视，**严禁改动已月结冻结的 `mm_erp_job_cost_card`**。
> 5. **M1 开放节奏**：M1 面向内部人员（客服/销售后台代录 + 售后工程师钉钉移动端免登处理）；保留 `/public/qr/:token` 客户扫码报修扩展开关。
> 6. **Python / Web 单机远程运维**：严守超高压设备“只读观测优先、严禁远程启泵/升压/泄压、现场人工双授权”安全红线，支持 **在线主动上报 + 按需受控诊断/Web 协助 + 离线涉密诊断包导入** 三模架构。

---

## 第一章：现有能力复用全景与断点清单

前四期（PLM + ERP + MES）已沉淀出设备全生命周期“前半段”核心数字资产，第五期 ASM 严禁另起炉灶，直接基于既有模型打通闭环：

| 已有系统资产 | 代码位置与核心表 | ASM 阶段直接复用方式 | 当前断点与五期改造要点 |
| :--- | :--- | :--- | :--- |
| **一机一码与易损件寿命雷达** | [service_kit.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/service_kit.py)<br>[equipment_asset_service.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/services/equipment_asset_service.py)<br>（`mm_plm_equipment_asset`、`mm_plm_service_kit`） | 复用 `serial_no`、`qr_token`、MBOM 易损件递归遍历、标准化维保套餐包（300h/800h/2000h）与健康度评分。 | 1. 补齐 `job_no`、`sales_order_id`、`customer_id`、`shipping_order_id`、`technical_agreement_id` 及质保/远程字段；<br>2. 新增换件履历表，修正“换新密封件后磨损率未清零”缺陷。 |
| **免登扫码 H5 页面** | [PublicEquipmentView.vue](file:///c:/Users/Bincoo/Desktop/PEM/frontend/src/views/plm/PublicEquipmentView.vue)<br>（`/public/qr/:token`） | 复用工业铭牌展示、易损件雷达、维保包清单与防伪外链架构。 | M1 保持对外只读展示；预留可配置开关，待公网网关就绪后开放“客户扫码一键报修 / 上报运行工时”。 |
| **合同技术协议** | [sales_proposal.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/sales_proposal.py)<br>（`mm_erp_technical_agreement`） | 复用 `warranty_period_months`、`service_commitment`、`acceptance_criteria`、`technical_params`、`scope_of_supply`。 | 建档与受理售后工单时自动穿透带出合同质保条款、服务响应时限承诺与设计工况上限。 |
| **包装发货出库单** | [shipping.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/shipping.py)<br>[shipping_service.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/services/shipping_service.py)<br>（`mm_erp_shipping_order`） | 复用收货联系人、地址、发货日期 `ship_date` 与装箱清单（随机备件/文件袋）。 | `confirm_shipping` 确认发货后，支持自动/一键创建待验收的 `EquipmentAsset` 档案并暂算 18 个月发货质保上限。 |
| **出厂数字履历（谱系/联调/打压）** | [mes_m3.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/mes_m3.py)（`mm_mes_asbuilt_genealogy`）<br>[commissioning.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/commissioning.py)（`mm_mes_commissioning`）<br>[pressure_test.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/pressure_test.py)（`mm_mes_pressure_test`） | 售后受理与现场排障时，通过 `serial_no` / `job_no` 秒级反查关键受压件批次、装配工人、出厂机械/电气联调记录与出厂 70MPa+ 保压基线曲线。 | 在 ASM 工单详情侧栏聚合形成 **“出厂数字出生证明对照视图”**，支持现场复测曲线与出厂基线叠加比对。 |
| **供应链库存与车辆派车** | [stock_movement.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/stock_movement.py)（`mm_erp_stock_movement`）<br>[vehicle.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/vehicle.py)（`mm_erp_vehicle_apply`） | 复用唯一库存凭证流水记账、`SPARE` 备件库及钉钉氚云标准 6 阶段用车审批（事由含“维修调试”）。 | `StockMovementType` 增补售后保内出库与 RMA 进出移动类型；售后派工一键跳转并预填 `VehicleApply`（回填 `job_no` 与 `ticket_no`）。 |
| **销售订单与工程变更** | [order.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/order.py)（`mm_erp_sales_order`）<br>[ecn.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/ecn.py)（`mm_plm_ecn`） | 保外收费备件直接复用 `PYYNNN` 配件订单流程；设计/质量高频缺陷直接派生 PLM ECN。 | 实现售后备件申请一键转 `PYYNNN` 销售订单、售后工单质量结论一键生成 ECN 草稿并携带来源工单号。 |
| **钉钉官方待办与推送** | [dingtalk_service.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/services/dingtalk_service.py) | 复用 `/v1.0/todo/users/{unionId}/tasks` 官方待办创建/消项及 `action_card` 通知。 | 统一使用 `ASM_TICKET_{id}`、`ASM_SAT_{id}`、`ASM_REMOTE_{id}` 作为 `sourceId` 防重发与闭环消项。 |

---

## 第二章：核心业务流与已锁定业务规则

### 2.1 全生命周期售后业务闭环

```mermaid
flowchart TD
    SHIP["ERP 包装发运确认<br/>ShippingOrder (ship_date)"] -->|"自动/一键建档"| ASSET["出厂机台数字档案<br/>EquipmentAsset (PRE_ACTIVATED)"]
    ASSET -->|"现场安装调试"| SAT["现场终验收单 SAT-YYMM-NNN<br/>客户电子签字/报告回传"]
    SAT -->|"锁定双限质保起算日"| WARRANTY{"质保状态判定<br/>min(SAT+12M, 发货+18M)"}

    WARRANTY -->|"被动服务: 客服代录/工程师提报"| TICKET["售后报修工单 SR-YYMM-NNN"]
    WARRANTY -->|"主动服务: 定时扫描"| PM["主动维保 & 强检预警<br/>300h/800h + 压力表/安全阀到期"]
    DEVICE["Python/Web 设备端 Agent"] -->|"心跳/工时/报警/离线诊断包"| TELE["远程遥测与告警归档"]
    TELE -->|"自动刷新运行工时 / 异常触发"| TICKET

    TICKET --> DIAG["远程分诊与知识库检索<br/>(出厂曲线 + 3D爆炸图 + 授权诊断)"]
    DIAG -->|"远程解决"| CLOSE["客户确认 & 沉淀知识库"]
    DIAG -->|"需现场处理"| DISPATCH["钉钉 Todo 派工 + 联动派车单<br/>现场打压复测曲线验证"]
    DIAG -->|"高价值件返厂"| RMA["返厂维修单 RMA-YYMM-NNN<br/>联动 MES 返修工单与复测"]

    DISPATCH --> SPARE["售后备件申请 SP-YYMM-NNN"]
    RMA --> SPARE
    SPARE -->|"保内质量问题"| COST["独立台账 mm_asm_warranty_cost<br/>库存流水 OUT_AFTER_SALES_WARRANTY"]
    SPARE -->|"保外/正常易损损耗"| PAID["一键转 PYYNNN 非标配件销售订单<br/>走 ERP 报价/发货/成本闭环"]

    COST --> REPLACE["登记换件履历 mm_asm_part_replacement<br/>重置单件磨损工时基线"]
    PAID --> REPLACE
    REPLACE -->|"设计/批次质量根因"| ECN["一键派生 PLM ECN + 谱系同批召回排查"]
    REPLACE --> CLOSE
```

### 2.2 质保期双限计算与状态机规则

根据 `ADR-20261122-016`，每台设备档案严格按如下逻辑计算与流转：

1. **计算公式**：
   - 继承合同技术协议 `warranty_months`（默认 `12` 个月）与发货上限 `warranty_ship_cap_months`（默认 `warranty_months + 6 = 18` 个月）。
   - **发货出库时（尚未完成 SAT）**：
     - `warranty_status = "PRE_ACTIVATED"`（待投运验收暂估）
     - `warranty_start_date = ship_date`
     - `warranty_end_date = add_months(ship_date, warranty_ship_cap_months)`（即默认 `发货日期 + 18 个月`）
   - **现场 SAT 终验收合格通过时**：
     - `sat_end = add_months(sat_pass_date, warranty_months)`（即默认 `终验收合格日 + 12 个月`）
     - `ship_cap_end = add_months(ship_date, warranty_ship_cap_months)`（即 `发货日期 + 18 个月`）
     - `warranty_start_date = sat_pass_date`
     - `warranty_end_date = min(sat_end, ship_cap_end)`（**两限先到者为准**）
     - `warranty_status = "IN_WARRANTY"`
2. **每日定时刷新状态**：
   - 距 `warranty_end_date <= 60` 天：置为 `EXPIRING_SOON`（即将过保，推送销售/维保团队跟进续保与巡检套餐）；
   - 超过 `warranty_end_date`：置为 `OUT_OF_WARRANTY`（已过保，新建售后工单默认走有偿 `PYYNNN` 流程）。
   - 若设备为样机试制或特殊协议免保/延保，支持在授权审批后通过 `warranty_override_reason` 调整期限并留痕审计。

### 2.3 售后单号编码与保外收费规则

| 单据类型 | 编码规则 | 示例 | 流水号生成策略 |
| :--- | :--- | :--- | :--- |
| **售后报修工单** | `SR-YYMM-NNN` | `SR-2611-001` | 按两位年份 + 两位月份归零顺序自增（如 26 年 11 月第 1 单） |
| **现场安调终验收单** | `SAT-YYMM-NNN` | `SAT-2611-001` | 按年月顺序自增，与 `ShippingOrder` / `EquipmentAsset` 关联 |
| **售后备件申请单** | `SP-YYMM-NNN` | `SP-2611-001` | 按年月顺序自增，区分 `WARRANTY_FREE`（保内免费）与 `PAID_QUOTE`（保外有偿） |
| **返厂维修单** | `RMA-YYMM-NNN` | `RMA-2611-001` | 按年月顺序自增，绑定返厂寄回物流单号与待修品入库凭证 |
| **保外收费配件/维修** | **`PYYNNN`** | `P26015` | **不自建新单号**，直接调用现有 ERP 非标配件作业号与销售订单体系立项核算 |

### 2.4 水压压力检测设备专属故障分类与定责口径

针对水压设备工况特性，系统内置结构化二级故障字典（严禁仅填自由文本）：

| 一级故障域 | 常见二级故障现象 | 售后排查默认关联系统数据 |
| :--- | :--- | :--- |
| **1. 液力端** (`HYDRAULIC_END`) | 柱塞高压密封渗漏、单向阀/进排液阀密封不严、升压缓慢、保压压降超标、缸体/阀块裂纹渗水 | 易损件雷达磨损率、装配谱系高压阀块批次号、出厂试压曲线 |
| **2. 动力端** (`POWER_END`) | 曲轴箱温升异常、润滑油压过低、传动异响振动、电机过载跳闸、联轴器磨损 | 电机/减速机 SN、设备实时遥测油温/电流快照 |
| **3. 高压管路与接口** (`PIPING_FITTING`) | 高压软管鼓包/爆裂、卡套/锥面接头泄漏、气动背压阀/卸荷阀内泄 | 装箱单高压软管配置、安全阀校验到期状态 |
| **4. 电气、PLC 与测控** (`PLC_CONTROL`) | 压力传感器零点漂移/断线、比例阀调节震荡、变频器故障码、Python/Web 上位机软件异常/曲线中断 | 远程诊断日志、传感器校准状态、软件版本号 |
| **5. 现场工况与操作** (`SITE_CONDITION`) | 进水水质杂质过多卡阀、气源/电源气压不足、超压/空转误操作、低温防冻未排空冻裂 | 现场水质/介质参数、技术协议设计工况上下限对比 |

**四类定责口径**（影响后续备件费用与成本归属）：
- `MANUFACTURER_WARRANTY`（**厂方质保**）：保内非易损结构件/制造/装配/设计质量缺陷 ➔ 免费更换，计入 `mm_asm_warranty_cost`；
- `WEAR_PART_NORMAL`（**易损件正常损耗**）：密封圈、填料、O 形圈、滤芯等按合同规定属于正常磨耗件 ➔ 默认按有偿备件转 `PYYNNN`（新机首保约定包换除外）；
- `CUSTOMER_MISUSE`（**客户工况/误操作**）：水质严重不达标、超额定压力使用、未排空冻坏等 ➔ 无论是否保内，需审批定责后转 `PYYNNN` 有偿维修；
- `OUT_OF_WARRANTY`（**过保收费**）：超出双限质保期 ➔ 一键转 `PYYNNN` 配件/服务销售订单。

---

## 第三章：专题设计 —— Python / Web 单台设备远程运维架构

由于贵司单台设备控制系统为自研 **Python 或 Web 版程序**，设备自身具备完整的日志、传感器采样、打压曲线与运行工时数据。但在 70MPa~200MPa+ 超高压流体环境下，必须把**物理安全防线**置于便捷性之上。

### 3.1 高压设备远程运维五大安全红线

> [!CAUTION]
> **以下五条为系统架构不可逾越的物理与代码级红线（并在后端与设备端双向强校验）：**
> 1. **严禁远程执行级控制**：总部平台**永久禁止**下发启泵、增压、保压、泄压、电磁阀/比例阀开闭、急停复位、修改安全超压联锁阈值等控制指令；设备控制权限 100% 保留在现场本地控制器。
> 2. **现场人工双授权机制**：任何“远程拉取深层配置/日志”、“Web 端远程协助画面”或“软件更新包下发”，必须满足**【后台生成临时会话请求】+【现场操作员在设备端点击确认并输入/告知 6 位一次性授权码（有效期 15~30 分钟）】**，过期立即断连。
> 3. **更新包只暂存不强刷**：远程下发 Python 控制端补丁或配置模板时，必须校验 SHA-256 哈希，且 Agent 仅将其保存至设备本地 `pending_updates/` 暂存目录；**严禁自动重启运行中的控制程序**，必须由现场人员确认设备完全停机卸压（`pressure < 0.1 MPa`）后在本地界面手动点击“应用更新”。
> 4. **一机一密与防重放**：每台联网设备独立绑定 `device_key` 与 `device_secret`（服务端仅存加盐哈希），所有请求强制携带时间戳与 HMAC-SHA256 签名；设备易主、报废或疑似泄密时可一键吊销凭证。
> 5. **全链路不可抵赖审计**：每一条远程指令、授权码签发与核销、Web 协助起止时间、拉取的日志摘要及暂存更新包，强制写入 `mm_asm_remote_session` 审计表。

### 3.2 三模兼容通信拓扑

兼顾普通联网工厂、防火墙严格的内网客户，以及军工/航天/核电等**完全物理断网**的涉密客户，采用轻量化三模架构（零重型物联网中间件依赖）：

```mermaid
flowchart LR
    subgraph CLIENT["客户现场单台试压设备 (NAT 后 / 局域网 / 涉密断网)"]
        CTRL["Python / Web 主控程序"]
        AGENT["轻量级 Edge Agent<br/>(backend/scripts/device_agent)"]
        AUTH["现场触屏/Web 本地弹窗<br/>(一次性授权码 + 停机卸压检测)"]
        PKG["离线诊断包导出器<br/>(AES/ZIP + SHA256)"]
        CTRL -->|"本地只读 IPC / SQLite / HTTP"| AGENT
        CTRL -->|"断网模式"| PKG
        AUTH --- AGENT
    end

    subgraph PEM["总部制造平台 PEM / ASM (FastAPI + PostgreSQL)"]
        EDGE_API["设备接入网关<br/>/api/v1/asm/edge/*<br/>(HTTPS + 出站 WSS)"]
        WHITELIST["只读命令白名单校验器<br/>(拦截一切写控制字)"]
        ASM_DB[("mm_plm_equipment_asset<br/>mm_asm_device_telemetry_event<br/>mm_asm_remote_session")]
        UI["售后远程监控台 & 工单协同<br/>(Web + 钉钉移动端)"]
        EDGE_API --> WHITELIST
        WHITELIST --> ASM_DB
        ASM_DB --> UI
    end

    AGENT -->|"模式A: 主动出站 HTTPS 心跳/工时/报警/曲线"| EDGE_API
    AGENT <-->|"模式B: 出站 WSS 双向通道<br/>仅在现场授权码有效期内执行只读诊断"| EDGE_API
    PKG -.->|"模式C: 现场导出加密诊断包<br/>售后在 SR 工单内手动上传解析"| UI
```

### 3.3 轻量级设备端 `device_agent` 规范与数据契约

设备端代理代码统一按规则存放在 `backend/scripts/device_agent/`（配套 `config.ini` 与 `README.md`），仅使用 Python 3.10+ 标准库或极简的 `httpx` / `websockets` 客户端库，资源占用低于 30MB 内存。

#### (1) 接口签名防重放规范
设备每次请求 `/api/v1/asm/edge/*` 必须携带请求头：
- `X-Device-Key`: 设备唯一标识（如 `DEV-SN202609001`）
- `X-Device-Timestamp`: Unix 秒级时间戳（服务端校验误差 `<= 300s`，防重放）
- `X-Device-Signature`: `HMAC-SHA256(device_secret, f"{method}\n{path}\n{timestamp}\n{sha256(body)}")`

#### (2) 心跳与累计工时上报契约（`POST /api/v1/asm/edge/heartbeat`）
建议每 60~300 秒上报一次（离线时本地缓存，恢复网络后补传），服务端自动更新 `mm_plm_equipment_asset` 的 `online_status`、`last_heartbeat_at`、`running_hours`（仅允许单调递增防回退）与 `last_telemetry_snapshot`：

```json
{
  "serial_no": "SN-202609-JT75-001",
  "reported_at": "2026-11-22T20:15:00+08:00",
  "control_mode": "PYTHON_DESKTOP",
  "control_sw_version": "V3.4.2-build1108",
  "agent_version": "1.0.0",
  "running_hours": 318.6,
  "pump_cycles": 1420,
  "machine_state": "IDLE",
  "current_pressure_mpa": 0.0,
  "sensors": {
    "main_pressure_mpa": 0.02,
    "oil_temp_c": 36.5,
    "water_tank_level_pct": 88.0,
    "inlet_water_pressure_mpa": 0.35
  },
  "active_alarms": []
}
```

#### (3) 报警与异常打压曲线同步契约（`POST /api/v1/asm/edge/events`）
当设备端发生停机故障报警、传感器异常或完成一次关键保压测试时，整包上传至 `mm_asm_device_telemetry_event`（沿用 PostgreSQL JSONB 整包归档规范，严禁单采样点拆行）：

```json
{
  "serial_no": "SN-202609-JT75-001",
  "event_type": "ALARM_WITH_CURVE",
  "severity": "HIGH",
  "alarm_code": "ALM-HYD-004",
  "alarm_message": "保压阶段压降超出设定阈值 (设定<=0.5MPa, 实测1.8MPa)",
  "occurred_at": "2026-11-22T19:40:12+08:00",
  "running_hours_snapshot": 318.5,
  "test_summary": {
    "target_pressure_mpa": 70.0,
    "actual_max_pressure": 69.8,
    "hold_time_seconds": 300,
    "actual_drop_mpa": 1.8,
    "result": "FAIL"
  },
  "curve_data": [
    {"t": 0, "p": 0.2},
    {"t": 10, "p": 35.4},
    {"t": 20, "p": 69.8},
    {"t": 320, "p": 68.0}
  ],
  "recent_error_logs": [
    "2026-11-22 19:35:10 [WARN] Hold pressure drop rate 0.006 MPa/s > limit",
    "2026-11-22 19:40:12 [ERR]  Alarm ALM-HYD-004 triggered, auto depressurize"
  ]
}
```

#### (4) 白名单只读诊断指令集（WSS 下发）
服务端 `WHITELIST` 严格限制只允许以下 5 种只读/暂存指令（任何未知指令码一律抛出 `50062` 安全拦截异常）：

| 指令码 | 说明 | 是否需要现场一次性授权码 | 设备端动作 |
| :--- | :--- | :--- | :--- |
| `FETCH_RECENT_LOGS` | 拉取最近 N 行运行与通信日志 | 否（若设备允许）或按站点策略开启 | 只读打包最近日志返回，自动脱敏客户名称/敏感路径 |
| `FETCH_SENSOR_STATUS` | 获取当前各路 ADC/PLC 寄存器与零点状态 | 否 | 只读采集传感器原始值与标定系数 |
| `FETCH_CONFIG_SNAPSHOT` | 拉取当前控制器参数配置与曲线配方列表 | **是** | 只读序列化参数 JSON 返回 |
| `FETCH_RECENT_CURVES` | 检索最近 20 条历史打压曲线摘要/明细 | **是** | 从本地 SQLite/JSON 检索指定时间窗曲线 |
| `STAGE_UPDATE_PACKAGE` | 下发经总工/售后主管审核的软件补丁至暂存区 | **是** | 校验 SHA-256 后存入 `pending_updates/`，等待现场停机后人工应用 |

#### (5) 模式 C：离线 / 涉密现场诊断包标准格式
对于不可联网的现场，设备控制软件提供 **“一键导出诊断包”** 按钮，生成标准文件 `PEM_DIAG_{serial_no}_{YYYYMMDD_HHMM}.zip`，内部包含：
- `manifest.json`：设备 SN、控制器版本、导出时间、累计运行工时、各文件 SHA-256 清单；
- `telemetry_summary.json`：传感器校准记录、配置参数快照、报警历史；
- `curves/*.json`：最近 30 次打压测试曲线 JSON；
- `logs/*.log`：最近 7 天控制与 PLC 通讯日志。

售后工程师拿到客户发来的诊断包后，在工单 `SR-YYMM-NNN` 中一键上传，后台自动校验完整性并导入 `mm_asm_device_telemetry_event` 与更新机台最新工时。

### 3.4 Web 版单机控制端远程协助方案
对于采用 **Python + 浏览器 Web 界面**（如 FastAPI/Flask + Vue 本地单机服务）的新一代水压试验台：
1. 设备端内置独立 `readonly-viewer` 只读镜像接口或截图/状态流推送模块（与控制接口隔离在不同路由/鉴权下，不暴露控制按钮）；
2. 售后工程师在总部点击 **“发起远程界面协助”** ➔ 生成本次工单关联的 `session_code` 与 6 位授权码；
3. 现场操作员在本地 Web 控制屏确认授权并输入该 6 位授权码后，本地 `device_agent` 主动建立到总部平台的一次性出站 WSS 隧道，将本地 Web 控制器的**只读监控视图/实时状态流**在限定 30 分钟内安全转发给授权售后工程师；
4. 工程师可利用内置画笔/标注功能在只读界面上标记故障点或文字指引，由现场人员亲自操作阀门与设备，结束后自动关闭隧道并存档协助记录。

---

## 第四章：数据库架构与 ER 模型设计

严格遵守 `AGENTS.md` 第 5 节规范：表名全小写 `mm_asm_*`，主键 `id`（BIGINT 自增），全表携带 `created_at`、`updated_at`、`created_by`、`updated_by`、`is_deleted`，结构变更均通过 Alembic 迁移。

### 4.1 实体关联 ER 图

```mermaid
erDiagram
    mm_erp_sales_order ||--o{ mm_plm_equipment_asset : "销售订单"
    mm_erp_shipping_order ||--o{ mm_plm_equipment_asset : "发货建档"
    mm_erp_technical_agreement ||--o{ mm_plm_equipment_asset : "继承质保条款"
    mm_plm_equipment_asset ||--o{ mm_asm_installation : "现场安调SAT"
    mm_plm_equipment_asset ||--o{ mm_asm_ticket : "售后报修SR"
    mm_plm_equipment_asset ||--o{ mm_asm_part_replacement : "易损件换件重置"
    mm_plm_equipment_asset ||--o{ mm_asm_device_telemetry_event : "遥测报警与诊断包"
    mm_plm_equipment_asset ||--o{ mm_asm_remote_session : "远程诊断审计"
    mm_plm_equipment_asset ||--o{ mm_asm_pm_plan : "维保与强检计划"

    mm_asm_ticket ||--o{ mm_asm_ticket_log : "处理与诊断轨迹"
    mm_asm_ticket ||--o{ mm_asm_spare_request : "备件申请SP"
    mm_asm_ticket ||--o{ mm_asm_rma_order : "返厂维修RMA"
    mm_asm_ticket ||--o{ mm_asm_warranty_cost : "保内独立质保费用"
    mm_asm_ticket }o--o| mm_erp_vehicle_apply : "联动派车"
    mm_asm_ticket }o--o| mm_plm_ecn : "质量反哺ECN"

    mm_asm_spare_request ||--o{ mm_erp_stock_movement : "保内出库流水"
    mm_asm_spare_request }o--o| mm_erp_sales_order : "保外转PYYNNN订单"
    mm_asm_rma_order }o--o| mm_mes_work_order : "派生MES返修工单"
```

### 4.2 既有表增量字段改造

#### 1. `mm_plm_equipment_asset`（出厂实物机台主档案，[service_kit.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/service_kit.py)）
在保留原有所有字段基础上，增补交付溯源、双限质保、强检台账与远程运维字段：

| 新增字段名 | 类型 | 默认值 / 约束 | 说明 |
| :--- | :--- | :--- | :--- |
| `job_no` | VARCHAR(20) | NULL, Index | 所属非标作业号（如 `T26012`） |
| `sales_order_id` | BIGINT | FK `mm_erp_sales_order.id` | 关联销售订单 ID |
| `customer_id` | BIGINT | FK `mm_erp_customer.id` | 关联规范客户主档 ID |
| `shipping_order_id` | BIGINT | FK `mm_erp_shipping_order.id` | 关联发货单 ID |
| `technical_agreement_id` | BIGINT | FK `mm_erp_technical_agreement.id` | 关联合同技术协议 ID |
| `install_address` | VARCHAR(255) | NULL | 设备实际现场安装详细地址 |
| `ship_date` | DATE | NULL | 出厂发货基准日（用于 18M 上限计算） |
| `warranty_months` | INTEGER | DEFAULT 12 | 验收后质保月数（继承自技术协议） |
| `warranty_ship_cap_months` | INTEGER | DEFAULT 18 | 发货起算上限月数（默认 `warranty_months + 6`） |
| `warranty_start_date` | DATE | NULL | 质保起算日期 |
| `warranty_end_date` | DATE | NULL, Index | 质保到期日期（`min(SAT+12M, 发货+18M)`） |
| `warranty_status` | VARCHAR(30) | DEFAULT `'PRE_ACTIVATED'` | `PRE_ACTIVATED`, `IN_WARRANTY`, `EXPIRING_SOON`, `OUT_OF_WARRANTY` |
| `calibration_instruments` | JSONB | DEFAULT `'[]'` | 强检计量器件清单 `[{name, spec, serial_no, cert_no, calib_cycle_months, next_due_date}]` |
| `remote_enabled` | BOOLEAN | DEFAULT `false` | 是否启用远程运维 |
| `device_key` | VARCHAR(64) | UNIQUE, NULL | 设备端一机一密接入标识 |
| `device_secret_hash` | VARCHAR(128) | NULL | 设备密钥哈希（支持轮换与吊销） |
| `control_mode` | VARCHAR(30) | NULL | 控制端形态：`PYTHON_DESKTOP`, `WEB_APP`, `OFFLINE_ONLY` |
| `agent_version` | VARCHAR(30) | NULL | Edge Agent 版本号 |
| `control_sw_version` | VARCHAR(50) | NULL | 单台控制软件版本号 |
| `online_status` | VARCHAR(20) | DEFAULT `'OFFLINE'` | `ONLINE`, `OFFLINE`, `DIAGNOSING`, `DISABLED` |
| `last_heartbeat_at` | DATETIME | NULL | 最近一次心跳上报时间 |
| `last_telemetry_snapshot` | JSONB | NULL | 最新一次运行状态与传感器快照（JSONB） |

#### 2. `mm_erp_stock_movement`（库存移动类型扩充，[stock_movement.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/models/stock_movement.py)）
在 `StockMovementType` 枚举中增加：
- `OUT_AFTER_SALES_WARRANTY = "OUT_AFTER_SALES_WARRANTY"`（售后保内领料出库 `-`）
- `IN_AFTER_SALES_RMA = "IN_AFTER_SALES_RMA"`（售后返厂维修件入库 `+`）
- `OUT_AFTER_SALES_RMA = "OUT_AFTER_SALES_RMA"`（售后返厂修毕发回出库 `-`）

---

### 4.3 新建 `mm_asm_*` 核心业务表设计（11 张）

#### 1. `mm_asm_installation` —— 现场安装调试与终验收（SAT）单表
- **核心字段**：
  - `sat_no` (VARCHAR(50), UNIQUE, `SAT-YYMM-NNN`)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `shipping_order_id` (BIGINT, FK `mm_erp_shipping_order.id`, NULL)
  - `job_no` (VARCHAR(20), Index)
  - `customer_id` (BIGINT, FK `mm_erp_customer.id`, NULL) / `customer_name` (VARCHAR(100))
  - `engineer_id` / `engineer_name` / `engineer_dingtalk_userid`（双存审计）
  - `arrival_date` (DATE) / `install_start_date` (DATE) / `sat_pass_date` (DATE, 验收合格日)
  - `site_conditions` (JSONB, 现场水/电/气/地基/环境温度实测)
  - `commissioning_items` (JSONB, 对标出厂 `CommissioningRecord` 的现场通水打压试运行逐项核验)
  - `pressure_retest_data` (JSONB, 现场试压最大压力/保压时长/压降与曲线)
  - `training_completed` (BOOLEAN) / `trainee_names` (VARCHAR(255))
  - `customer_sign_image` (VARCHAR(255), 客户手机端手写签名附件) / `acceptance_report_files` (JSONB)
  - `status` (VARCHAR(30): `DRAFT`, `IN_PROGRESS`, `PENDING_CONFIRM`, `PASSED`, `RECTIFYING`)
  - `dingtalk_todo_id` (VARCHAR(120), 关联内部核签或客户交付确认待办)

#### 2. `mm_asm_ticket` —— 售后报修与服务工单主表
- **核心字段**：
  - `ticket_no` (VARCHAR(50), UNIQUE, Index, **`SR-YYMM-NNN`**)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `serial_no` (VARCHAR(64), Index) / `job_no` (VARCHAR(20), Index)
  - `customer_id` (BIGINT, FK `mm_erp_customer.id`) / `customer_name` (VARCHAR(100))
  - `source_channel` (VARCHAR(30): `INTERNAL_CALL` 客服代录, `SALES_SUBMIT` 销售提报, `DEVICE_ALARM` 远程报警自动派生, `PM_PLAN` 巡检转报修, `QR_PUBLIC` 预留客户扫码)
  - `reporter_name` (VARCHAR(50)) / `reporter_phone` (VARCHAR(30))
  - `fault_category` (VARCHAR(40): `HYDRAULIC_END`, `POWER_END`, `PIPING_FITTING`, `PLC_CONTROL`, `SITE_CONDITION`)
  - `fault_sub_type` (VARCHAR(80)) / `fault_desc` (TEXT) / `fault_attachments` (JSONB, 照片/视频)
  - `running_hours_at_report` (FLOAT, 报修时设备累计运行工时)
  - `urgency_level` (VARCHAR(20): `LOW`, `NORMAL`, `URGENT`, `CRITICAL_STOP` 停机)
  - `warranty_judgement` (VARCHAR(30): `IN_WARRANTY`, `OUT_OF_WARRANTY`, `PENDING_VERIFY`)
  - `liability_type` (VARCHAR(30): `MANUFACTURER_WARRANTY`, `WEAR_PART_NORMAL`, `CUSTOMER_MISUSE`, `OUT_OF_WARRANTY`)
  - `service_mode` (VARCHAR(30): `REMOTE_SUPPORT` 远程指导, `ON_SITE` 现场上门, `RETURN_RMA` 返厂维修, `SPARE_ONLY` 仅寄件)
  - `receiver_id` / `receiver_name`（受理人）
  - `assignee_id` / `assignee_name` / `assignee_dingtalk_userid`（主责售后工程师）
  - `vehicle_apply_id` (BIGINT, FK `mm_erp_vehicle_apply.id`, NULL, 联动派车单)
  - `paid_order_id` (BIGINT, FK `mm_erp_sales_order.id`, NULL) / `paid_job_no` (VARCHAR(20), NULL, 保外关联 **`PYYNNN`**)
  - `ecn_id` (BIGINT, FK `mm_plm_ecn.id`, NULL, 质量问题触发的 PLM 工程变更单)
  - `site_retest_pressure_data` (JSONB, 维修后现场打压保压复测记录及曲线)
  - `root_cause` (TEXT) / `solution_summary` (TEXT)
  - `sla_response_deadline` (DATETIME) / `sla_resolve_deadline` (DATETIME)
  - `responded_at` (DATETIME) / `resolved_at` (DATETIME) / `closed_at` (DATETIME)
  - `escalation_level` (INTEGER, DEFAULT 0, 安灯式超时升级梯级 0/1/2)
  - `satisfaction_score` (INTEGER, NULL, 1~5 分) / `satisfaction_comment` (TEXT)
  - `active_dingtalk_todo_id` (VARCHAR(120)) / `active_todo_unionid` (VARCHAR(120))
  - `status` (VARCHAR(30): `NEW`, `TRIAGING`, `DISPATCHED`, `IN_SERVICE`, `PENDING_PARTS`, `PENDING_VERIFY`, `CLOSED`, `CANCELLED`)

#### 3. `mm_asm_ticket_log` —— 售后工单处理轨迹与外勤打卡明细表
- **核心字段**：
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, ON DELETE CASCADE, Index)
  - `action_type` (VARCHAR(30): `ACCEPT`, `REMOTE_DIAG`, `DISPATCH`, `CHECK_IN`, `WORK_LOG`, `CHECK_OUT`, `LIABILITY_CHANGE`, `RETEST_UPLOAD`, `CLOSE`, `ESCALATE`)
  - `operator_id` / `operator_name`
  - `content` (TEXT, 排查步骤/现场记录)
  - `location_text` (VARCHAR(255), NULL, 钉钉移动端打卡定位)
  - `work_hours` (FLOAT, DEFAULT 0.0, 本次工时)
  - `attachments` (JSONB, 现场照片/签收单)
  - `remote_session_id` (BIGINT, FK `mm_asm_remote_session.id`, NULL)

#### 4. `mm_asm_part_replacement` —— 易损件与关键件更换履历表
> [!IMPORTANT]
> **解决核心痛点**：修复 `EquipmentAssetService.get_health_analysis()` 此前无法重置单件磨损周期的缺陷。计算某易损件磨损率时，系统查询本表最近一次 `(asset_id, material_id)` 更换记录的 `replaced_at_running_hours`，按 `(asset.running_hours - replaced_at_running_hours) / rated_lifespan_hours` 计算真实健康度！
- **核心字段**：
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, NULL, Index)
  - `spare_request_id` (BIGINT, FK `mm_asm_spare_request.id`, NULL)
  - `material_id` (BIGINT, FK `mm_plm_item.id`, Index) / `material_code` (VARCHAR(50)) / `material_name` (VARCHAR(100))
  - `quantity` (FLOAT, DEFAULT 1.0)
  - `old_part_serial_no` (VARCHAR(64), NULL) / `new_part_serial_no` (VARCHAR(64), NULL)
  - `replaced_at` (DATETIME)
  - `replaced_at_running_hours` (FLOAT, 更换当刻整机累计运行工时，**作为新一轮寿命归零基线**)
  - `replace_reason` (VARCHAR(50): `WEAR_EXPIRED`, `FAULT_DAMAGE`, `PM_KIT`, `UPGRADE`)
  - `operator_name` (VARCHAR(50)) / `notes` (TEXT)

#### 5. `mm_asm_spare_request` —— 售后备件申请与核销单表
- **核心字段**：
  - `request_no` (VARCHAR(50), UNIQUE, **`SP-YYMM-NNN`**)
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, Index)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `billing_mode` (VARCHAR(30): `WARRANTY_FREE` 保内免费领用, `PAID_P_JOB` 保外收费转 P 号)
  - `kit_id` (BIGINT, FK `mm_plm_service_kit.id`, NULL, 支持直接按标准化维保包一键带出明细)
  - `items` (JSONB, `[{material_id, material_code, material_name, spec, qty, unit, unit_cost, quote_price, is_wear_part}]`)
  - `total_cost_amount` (FLOAT, DEFAULT 0.0, 内部出库成本合计)
  - `total_quote_amount` (FLOAT, DEFAULT 0.0, 对客报价合计)
  - `paid_sales_order_id` (BIGINT, FK `mm_erp_sales_order.id`, NULL) / `paid_job_no` (VARCHAR(20), NULL, 关联生成的 `PYYNNN`)
  - `stock_movement_no` (VARCHAR(50), NULL, 关联生成的出库流水单号)
  - `approver_id` / `approver_name` / `dingtalk_todo_id`
  - `status` (VARCHAR(30): `DRAFT`, `IN_REVIEW`, `APPROVED`, `ISSUED`, `CONVERTED_TO_ORDER`, `REJECTED`)

#### 6. `mm_asm_warranty_cost` —— 独立售后质保费用台账表
> [!NOTE]
> 严格遵守 `ADR-20261122-016`：保内费用全部归集于此表，**绝不改动已月结的 `mm_erp_job_cost_card`**；查询“作业号全生命周期收益”时在报表层做只读汇总：`销售收入 - (T号制造成本 + 售后质保成本)`。
- **核心字段**：
  - `cost_no` (VARCHAR(50), UNIQUE)
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, Index) / `ticket_no` (VARCHAR(50))
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `job_no` (VARCHAR(20), Index, 关联原整机 `TYYNNN` 作业号，仅作归集维度)
  - `cost_category` (VARCHAR(30): `WARRANTY_PART` 保内换件材料费, `FIELD_LABOR` 售后人工津贴, `TRAVEL_EXPENSE` 差旅住宿费, `FREIGHT` 物流运费, `RMA_REWORK` 返修加工费)
  - `source_doc_type` (VARCHAR(30)) / `source_doc_no` (VARCHAR(50))
  - `amount` (FLOAT, DEFAULT 0.0) / `occurred_date` (DATE)
  - `recorder_id` / `recorder_name` / `notes` (TEXT)

#### 7. `mm_asm_rma_order` —— 返厂维修与高价值件回收单表
- **核心字段**：
  - `rma_no` (VARCHAR(50), UNIQUE, **`RMA-YYMM-NNN`**)
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, Index)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `return_material_id` (BIGINT, FK `mm_plm_item.id`, NULL) / `return_part_sn` (VARCHAR(64), NULL)
  - `inbound_tracking_no` (VARCHAR(100), 客户寄回运单号) / `outbound_tracking_no` (VARCHAR(100), 修毕寄出运单号)
  - `received_at` (DATETIME) / `warehouse_id` (BIGINT, FK `mm_erp_warehouse.id`, 暂存库)
  - `inspection_conclusion` (TEXT, 拆检定损与失效判定)
  - `mes_work_order_id` (BIGINT, FK `mm_mes_work_order.id`, NULL, 需要车间机加/重装时派生的 MES 返修工单)
  - `pressure_test_id` (BIGINT, FK `mm_mes_pressure_test.id`, NULL, 返修出厂必须重打压检验)
  - `status` (VARCHAR(30): `REQUESTED`, `IN_TRANSIT_IN`, `RECEIVED`, `DIAGNOSING`, `IN_REPAIR`, `RETEST_PASSED`, `SHIPPED_BACK`, `CLOSED`)

#### 8. `mm_asm_device_telemetry_event` —— 设备遥测报警、曲线与离线诊断包归档表
- **核心字段**：
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `serial_no` (VARCHAR(64), Index)
  - `ingest_channel` (VARCHAR(20): `ONLINE_AGENT`, `OFFLINE_PACKAGE`)
  - `event_type` (VARCHAR(30): `ALARM`, `ALARM_WITH_CURVE`, `PRESSURE_CURVE`, `DIAG_PACKAGE`)
  - `severity` (VARCHAR(20): `INFO`, `MEDIUM`, `HIGH`, `CRITICAL`)
  - `alarm_code` (VARCHAR(50), Index, NULL) / `alarm_message` (TEXT, NULL)
  - `occurred_at` (DATETIME, Index)
  - `running_hours_snapshot` (FLOAT)
  - `payload_json` (JSONB, 完整报警上下文、压力采样曲线点阵、近期错误日志或离线包摘要)
  - `package_file_path` (VARCHAR(255), NULL, 离线诊断包压缩包存储路径)
  - `package_sha256` (VARCHAR(64), NULL)
  - `linked_ticket_id` (BIGINT, FK `mm_asm_ticket.id`, NULL, Index)

#### 9. `mm_asm_remote_session` —— 远程诊断、Web 协助与更新暂存全审计表
- **核心字段**：
  - `session_no` (VARCHAR(50), UNIQUE, `REM-YYMM-NNN`)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `ticket_id` (BIGINT, FK `mm_asm_ticket.id`, NULL, Index)
  - `session_type` (VARCHAR(30): `READONLY_CMD`, `WEB_ASSIST_VIEW`, `UPDATE_STAGE`)
  - `command_code` (VARCHAR(50), 仅允许白名单枚举)
  - `auth_code_hash` (VARCHAR(128), 现场一次性 6 位授权码哈希)
  - `auth_code_expires_at` (DATETIME)
  - `site_operator_confirmed` (BOOLEAN, DEFAULT `false`, 是否已获设备现场确认)
  - `site_confirmed_at` (DATETIME, NULL)
  - `operator_id` / `operator_name` / `operator_dingtalk_userid`（发起的售后工程师）
  - `request_params` (JSONB) / `response_summary` (JSONB) / `artifact_path` (VARCHAR(255), 抓取的日志包或更新包路径)
  - `status` (VARCHAR(30): `WAITING_SITE_AUTH`, `ACTIVE`, `COMPLETED`, `EXPIRED`, `REJECTED_BY_SAFETY`, `FAILED`)
  - `started_at` (DATETIME) / `ended_at` (DATETIME)

#### 10. `mm_asm_pm_plan` —— 预防性维保与计量强检预警计划表
- **核心字段**：
  - `plan_no` (VARCHAR(50), UNIQUE)
  - `asset_id` (BIGINT, FK `mm_plm_equipment_asset.id`, Index)
  - `plan_type` (VARCHAR(30): `WEAR_CYCLE` 易损件工时保养, `CALIBRATION_DUE` 压力表/传感器/安全阀检定, `WARRANTY_EXPIRING` 临近过保回访)
  - `target_item_name` (VARCHAR(120), 如 “300h一级小修包” 或 “70MPa精密压力表强检”)
  - `trigger_threshold` (VARCHAR(100), 如 `300.0h` 或 `2026-12-31`)
  - `due_date` (DATE, Index)
  - `recommended_kit_id` (BIGINT, FK `mm_plm_service_kit.id`, NULL)
  - `owner_id` / `owner_name`
  - `dingtalk_notified` (BOOLEAN, DEFAULT `false`)
  - `converted_ticket_id` (BIGINT, FK `mm_asm_ticket.id`, NULL)
  - `status` (VARCHAR(20): `PENDING`, `REMINDED`, `COMPLETED`, `SKIPPED`)

#### 11. `mm_asm_knowledge` —— 水压装备故障诊断与排障知识库表
- **核心字段**：
  - `kb_code` (VARCHAR(50), UNIQUE, `KB-ASM-NNN`)
  - `title` (VARCHAR(150), Index)
  - `fault_category` (VARCHAR(40), Index)
  - `applicable_models` (JSONB, 适用整机型号/压力等级标签)
  - `symptom_desc` (TEXT, 故障现象)
  - `root_cause_analysis` (TEXT, 根因机理)
  - `troubleshooting_steps` (TEXT, 分步排查与拆装工艺要点)
  - `related_material_codes` (JSONB, 常见涉及零件/密封件编码)
  - `source_ticket_id` (BIGINT, FK `mm_asm_ticket.id`, NULL)
  - `author_id` / `author_name` / `use_count` (INTEGER, DEFAULT 0) / `status` (VARCHAR(20): `DRAFT`, `PUBLISHED`)

---

## 第五章：后端分包、错误码 (`5xxxx`)、API 清单与 RBAC 权限矩阵

### 5.1 后端代码目录结构（对齐 `AGENTS.md` 4.1 节与既有分包规范）

```text
backend/app/asm/
├── __init__.py          # 导出 asm_router（挂载至 main.py /api/v1）
├── errors.py            # ASMErrorCode (50001~50099) 与 ASMBusinessError
├── model.py             # 上述 11 张 mm_asm_* SQLAlchemy 模型
├── schemas.py           # Pydantic v2 请求/响应模型（时间统一 YYYY-MM-DD HH:mm:ss）
├── service.py           # SAT 验收、双限质保、SR 工单、备件、RMA、质保台账、PM/知识库服务
├── remote_service.py    # 一机一密鉴权、心跳/工时/事件接入、白名单指令、安全红线拦截、离线包解析
└── router.py            # FastAPI 路由注册（严禁在 router 中编写业务逻辑）

backend/scripts/device_agent/
├── agent.py             # 轻量级 Python 设备端代理（标准库/httpx/websockets）
├── offline_exporter.py  # 涉密/断网设备离线诊断包一键生成脚本
├── config.ini           # 设备接入配置样例
└── README.md            # 设备集成与安全配置说明
```

同时在 [exceptions.py](file:///c:/Users/Bincoo/Desktop/PEM/backend/app/core/exceptions.py) 中新增 `ASMException(AppException)`（默认 `code=50001`）。

### 5.2 错误码分段规划（`5xxxx`）

| 码段 | 枚举示例 | 业务含义 |
| :--- | :--- | :--- |
| `50001~50019` | `ASSET_NOT_FOUND` (50001)<br>`SAT_ALREADY_PASSED` (50002)<br>`SAT_SHIP_DATE_MISSING` (50003) | 设备售后档案缺失、SAT 重复验收、缺失发货日导致质保基准异常 |
| `50020~50039` | `TICKET_NOT_FOUND` (50020)<br>`TICKET_INVALID_TRANSITION` (50021)<br>`TICKET_RETEST_REQUIRED` (50022) | 工单不存在、状态机越级流转、高压故障未完成现场复测校验禁止关单 |
| `50040~50059` | `SPARE_OUT_OF_WARRANTY` (50040)<br>`SPARE_ALREADY_CONVERTED` (50041)<br>`RMA_MES_LINK_ERROR` (50042) | 过保设备违规申请保内免费领料、备件单重复转 P 号订单、RMA 关联 MES 返修失败 |
| `50060~50079` | `REMOTE_AUTH_FAILED` (50060)<br>`REMOTE_TIMESTAMP_EXPIRED` (50061)<br>`REMOTE_SAFETY_INTERLOCK_BLOCKED` (50062)<br>`REMOTE_SITE_AUTH_REQUIRED` (50063)<br>`REMOTE_OFFLINE_PACKAGE_INVALID` (50064) | 一机一密验签失败、防重放超时、**命中远程控制安全红线物理阻断**、未获现场一次性授权码、离线诊断包校验失败 |
| `50080~50099` | `PM_PLAN_NOT_FOUND` (50080)<br>`KB_ITEM_NOT_FOUND` (50081) | 维保计划与知识库异常 |

### 5.3 核心 API 路由清单（前缀 `/api/v1/asm`）

#### A. 内部管理与钉钉移动端 API（需 JWT 登录 + `asm:*` RBAC 校验）
- `GET /api/v1/asm/dashboard`：售后与远程运维经营驾驶舱聚合指标
- `POST /api/v1/asm/assets/from-shipping/{shipping_id}`：从发货单一键初始化出厂设备台账与暂估质保
- `GET/POST /api/v1/asm/installations`、`POST /api/v1/asm/installations/{id}/pass`：现场 SAT 验收单与一键锁定双限质保
- `GET/POST /api/v1/asm/tickets`、`GET /api/v1/asm/tickets/{id}/context`：报修工单及**聚合上下文**（出厂 MBOM、3D GLB、装配谱系、出厂打压曲线、技术协议质保）
- `POST /api/v1/asm/tickets/{id}/dispatch`：钉钉派工（生成 `ASM_TICKET_{id}` 官方待办）
- `POST /api/v1/asm/tickets/{id}/vehicle-apply`：一键预填派车单跳转或联动生成
- `POST /api/v1/asm/tickets/{id}/retest`、`POST /api/v1/asm/tickets/{id}/close`：上传现场复测曲线与结单（同时消项钉钉待办）
- `POST /api/v1/asm/tickets/{id}/create-ecn`：质量问题一键派生 PLM ECN
- `GET/POST /api/v1/asm/spares`、`POST /api/v1/asm/spares/{id}/issue-warranty`、`POST /api/v1/asm/spares/{id}/convert-to-order`：售后备件核销（保内出库入质保台账 / 保外转 `PYYNNN` 销售订单）
- `GET/POST /api/v1/asm/part-replacements`：换件履历登记与单件寿命基线重置
- `GET/POST /api/v1/asm/rma`、`POST /api/v1/asm/rma/{id}/create-mes-rework`：RMA 返厂维修与 MES 返修工单派生
- `GET /api/v1/asm/warranty-costs`、`GET /api/v1/asm/warranty-costs/job-summary/{job_no}`：独立售后质保费用台账与只读原 `T` 号全生命周期毛利对比
- `POST /api/v1/asm/remote/assets/{asset_id}/secret`：签发/轮换/吊销设备端 `device_key` 与密钥
- `POST /api/v1/asm/remote/sessions`：发起远程只读诊断、Web 受控协助或更新包暂存会话（生成 6 位授权码）
- `POST /api/v1/asm/remote/offline-packages/import`：工单内上传并解析涉密离线诊断包
- `GET/POST /api/v1/asm/pm-plans`、`GET/POST /api/v1/asm/knowledge`：主动维保/强检预警与故障知识库

#### B. 设备端 Edge Agent 接入 API（走一机一密 HMAC 鉴权，不走用户 JWT）
- `POST /api/v1/asm/edge/heartbeat`：上报设备在线心跳、累计工时、传感器快照
- `POST /api/v1/asm/edge/events`：上报报警与打压测试曲线 JSONB
- `POST /api/v1/asm/edge/sessions/{session_no}/confirm-site-auth`：现场操作员在设备上确认并回传一次性授权码
- `WS /api/v1/asm/edge/ws`：设备主动出站建立 WSS 长连接，拉取白名单只读命令并回传结果

### 5.4 RBAC 权限点规划

| 权限前缀 | 建议权限点 | 典型授权岗位 |
| :--- | :--- | :--- |
| `asm:dashboard` | `asm:dashboard:view` | 售后经理、质量部长、销售总监、总经理 |
| `asm:install` | `asm:install:menu`, `view`, `create`, `approve` | 现场调试工程师、售后主管 |
| `asm:ticket` | `asm:ticket:menu`, `view`, `create`, `dispatch`, `handle`, `close`, `export` | 客服/销售（建单）、售后主管（派工/定责）、售后工程师（处理） |
| `asm:spare` | `asm:spare:menu`, `view`, `create`, `approve_warranty`, `convert_paid` | 售后工程师、仓库主管、销售内勤 |
| `asm:rma` | `asm:rma:menu`, `view`, `create`, `receive`, `dispatch_mes` | 质检员、售后主管、车间调度 |
| `asm:cost` | `asm:cost:menu`, `view`, `create` | 财务会计、售后经理 |
| `asm:remote` | `asm:remote:menu`, `view`, `diagnose`, `secret_manage`, `stage_update` | 自动化工程师、售后技术支持（密钥与更新暂存限专人） |
| `asm:pm` / `asm:kb` | `asm:pm:menu/view/manage`, `asm:kb:menu/view/publish` | 售后内勤、技术骨干 |

---

## 第六章：前端一级菜单规划与交互页面设计

前端统一在 `frontend/src/views/asm/` 下开发，遵循 Vue 3 `<script setup lang="ts">` + Element Plus + ECharts + `@hey-api/openapi-ts` 自动生成 API 客户端。

### 6.1 左侧导航新增一级菜单：**“售后与远程运维”**

| 菜单项 | 路由路径 | 对应组件 (`views/asm/`) | 核心功能定位 |
| :--- | :--- | :--- | :--- |
| **售后与运维驾驶舱** | `/asm/dashboard` | `AsmDashboardView.vue` | SLA 响应/闭环率、故障部位帕累托图、在线设备地图/状态分布、保内质保成本 vs 保外配件创收看板 |
| **设备远程监控台** | `/asm/remote` | `RemoteOpsConsoleView.vue` | 设备在线矩阵、运行工时趋势、报警事件流、离线诊断包上传解析、远程只读协助与安全审计回放 |
| **现场安调与终验收** | `/asm/installations` | `InstallationSatView.vue` | 待验收发货单清单、现场通水打压试运行核验单、电子签字/PDF 归档、双限质保状态卡 |
| **售后报修工单** | `/asm/tickets` | `ServiceTicketView.vue` | 工单列表与抽屉式穿透工作台（左：处理轨迹/复测/备件/派车；右：出厂 MBOM/3D GLB/谱系/出厂曲线） |
| **售后备件与返修** | `/asm/spares-rma` | `SparesAndRmaView.vue` | 备件申请核销（一键按 ServiceKit 选件、保内领料、保外转 `PYYNNN`）、RMA 返厂追踪 |
| **质保费用台账** | `/asm/warranty-costs` | `WarrantyCostView.vue` | 独立保内费用明细表 + 按 `T` 号聚合全生命周期收益透视视图（只读联动 `JobCostCard`） |
| **维保与计量预警** | `/asm/pm-plans` | `PmAndCalibrationView.vue` | 易损件临期/超期机台雷达、压力表/传感器/安全阀强检到期提醒、一键转回访/配件报价 |
| **故障诊断知识库** | `/asm/knowledge` | `FaultKnowledgeView.vue` | 按液压/动力/管路/PLC 维度检索典型故障案例、推荐排查步骤与关联配件编码 |

### 6.2 钉钉移动端协同体验
- 售后工程师在钉钉内部工作台免登打开待办直达链接（如 `/asm/tickets?ticket_id=xxx`）；
- 现场页面针对手机竖屏优化：**扫码识别机身二维码 → 查看出厂基准打压曲线 → 外勤签到拍照 → 现场复测压力录入 → 关联申请备件与换件寿命重置**。

---

## 第七章：M1 → M2 → M3 分阶段实施计划与验收清单

遵循“小步快跑、主干先行、价值闭环”的原则，分 3 个里程碑交付（总计约 7~8 周）：

| 阶段 | 周期估算 | 核心交付范围 | 可量化验收标准（DoD） |
| :--- | :--- | :--- | :--- |
| **M1：售后主干闭环 + 远程基础可观测** | 第 1~3 周 | 1. 完成 `mm_plm_equipment_asset` 升级与 `mm_asm_installation`、`mm_asm_ticket`、`mm_asm_ticket_log`、`mm_asm_device_telemetry_event` 建表迁移；<br>2. 发货确认支持一键建出厂机台档案；<br>3. 上线现场 SAT 验收与 **SAT+12M / 发货+18M** 双限质保自动算期；<br>4. 上线 `SR-YYMM-NNN` 工单（内部客服/销售代录 + 钉钉官方待办派工 + 联动 `VehicleApply` 派车 + 穿透出厂 MBOM/谱系/曲线）；<br>5. 上线一机一密签发、Python `device_agent` 心跳/运行工时自动回写/报警上报，及**离线诊断包导入解析**。 | - 一条真实发货单生成档案后，SAT 通过能精确按 `min(SAT+12M, 发货+18M)` 锁定质保期；<br>- 工单派发自动生成钉钉 Todo 并完成办结消项；<br>- 模拟 1 台 Python 控制设备出站上报工时与报警曲线，及 1 份离线 ZIP 包导入全部入库。 |
| **M2：备件/RMA/质保账本 + 远程按需诊断** | 第 4~6 周 | 1. 上线 `mm_asm_spare_request`、`mm_asm_part_replacement`、`mm_asm_warranty_cost`、`mm_asm_rma_order`；<br>2. 保内备件走 `OUT_AFTER_SALES_WARRANTY` 出库记入独立质保台账，**`mm_erp_job_cost_card` 零改动**；<br>3. 保外/易损件一键转 `PYYNNN` 非标配件销售订单；<br>4. 换件后**单件易损寿命重置算法**生效；<br>5. 上线出站 WSS、现场一次性授权码、白名单只读诊断指令、Web 只读协助与更新包暂存（全记 `mm_asm_remote_session`）。 | - 换件后雷达对应密封件磨损率立即归零；<br>- 测试下发非白名单控制字（如启泵/加压）被 `50062` 强阻断并记入审计；<br>- 保内费用与 `T` 号只读毛利透视对账无误，保外顺利流转 `PYYNNN`。 |
| **M3：主动服务 + 质量反哺 + 经营驾驶舱** | 第 7~8 周 | 1. 上线 `mm_asm_pm_plan`（易损件保养 + 压力表/传感器/安全阀强检提前 30 天预警 + 过保前 60 天续保提醒）；<br>2. 上线出厂 vs 现场打压曲线双曲线叠加分析；<br>3. 上线故障知识库 `mm_asm_knowledge` 与高频质量缺陷一键转 **PLM ECN**；<br>4. 上线售后与远程运维全景驾驶舱；<br>5. 预留 `/public/qr/:token` 客户扫码报修功能开关联调。 | - 定时巡检任务可准确筛出到期压力表与超期易损件并推钉钉提醒；<br>- 工单质量问题可一键生成 ECN 草稿并保留双向追溯；<br>- 前后端全量 `pytest`、`ruff`、`npm run lint`、`npm run build` 全绿通过。 |

---

## 第八章：开工前同步与已确认事项

### 8.1 文档同步状态
根目录 [AGENTS.md](file:///c:/Users/Bincoo/Desktop/PEM/AGENTS.md) 已获项目负责人批准同步升级至 **V1.4**：
- 在第 1 节建设路线补入“五期 ASM 售后与远程运维”；
- 在第 3 节目录树补入 `docs/05-售后/`、`backend/app/asm/`、`backend/scripts/device_agent/`、`frontend/src/views/asm/`；
- 在第 4.2 节错误码分段补入 `5xxxx` ASM 售后服务与远程运维；
- 新增第 4.6 节水压压力检测装备售后服务与远程运维规范；
- 在第 5 节补入 `mm_asm_*` 表前缀，第 6 节补入 `views/asm/`。

### 8.2 M1 启动开发前已确认的 2 项实现细节
1. **单台设备 Python / Web 控制程序运行形态与本地落盘（已定案）**：设备端当前运行在 **Windows** 操作系统，累计工时与打压曲线在本地落盘于 **MySQL**（后期可平滑切换至与平台一致的 **PostgreSQL**）；`backend/scripts/device_agent/` 通过可插拔 `MySQLAdapter` / `PostgreSQLAdapter` / `LocalHttpAdapter` / `MockDemoAdapter` 适配器支持零改动切换；
2. **默认审批人/岗位指定规则（已定案）**：现场 SAT 验收、保内免费领料以及超期/客户原因定责的默认钉钉审批，均支持**指定售后服务人员**（系统内置 `AFTER_SALES` 售后服务工程师角色，并在单据中支持指定审批人与钉钉待办直达）。
