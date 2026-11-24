# 设备端远程运维 Edge Agent 与离线诊断包导出套件

本目录用于部署在**水压压力检测设备单台控制主机（Windows）**，对接总部制造管理系统第五期 **ASM（售后与远程运维）**。

## 1. 安全红线声明

- 本套件**仅包含只读遥测与导出代码**，不提供、也不允许添加任何启泵、升压、保压、泄压、电磁阀切换或安全联锁修改逻辑；
- 通讯采用**一机一密 + 300 秒时间戳防重放 + HMAC-SHA256 签名**，服务端不保存明文设备密钥，支持在平台侧一键吊销凭证。

## 2. 本地数据源平滑切换（MySQL → PostgreSQL）

设备当前控制端主要运行于 **Windows**，本地累计工时与打压曲线落盘于 **MySQL**：

1. **当前（MySQL）**：在 `config.ini` 中保持 `db_type = mysql`、`port = 3306`，确保本地 Python 环境已安装 `pymysql` 或 `mysql-connector-python`（只读账号即可）。
2. **后期切换（PostgreSQL）**：控制端数据库切换为 PostgreSQL 后，仅需修改 `config.ini` 中的 `db_type = postgresql` 及 `port = 5432`，无需修改 Agent 业务代码。
3. **Web 版单机控制端**：可将 `db_type = http` 并配置本地只读 JSON 状态接口。

## 3. 运行方式

- **在线常驻上报（Windows）**：双击 `start_agent_windows.bat` 或通过 Windows 任务计划程序开机自启。
- **单次联调测试（仿真数据）**：将 `config.ini` 临时设为 `db_type = demo`，执行 `python agent.py --once --push-events`。
- **涉密 / 断网设备离线导出**：执行 `python offline_exporter.py`，在 `exported_packages/` 生成带全文件 SHA-256 校验的 `PEM_DIAG_*.zip`，交付售后人员在平台上传解析。
