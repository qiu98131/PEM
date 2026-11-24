"""
单台水压试压设备数据源可插拔适配器 (只读模式)
默认支持当前 Windows 单机版 MySQL，后期切换至 PostgreSQL 仅需在 config.ini 中修改 db_type = postgresql。
所有数据库连接仅按需动态导入驱动（pymysql / mysql.connector / psycopg2 / psycopg），不引入平台重型依赖。
"""
from __future__ import annotations

import json
import urllib.request
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, List


class BaseTelemetryAdapter(ABC):
    """设备端只读遥测数据适配器基类"""

    @abstractmethod
    def read_heartbeat_snapshot(self) -> Dict[str, Any]:
        """读取最新累计运行工时、传感器状态与整机运行态"""

    @abstractmethod
    def read_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:
        """读取尚未同步的最新故障报警与保压打压曲线"""


class _SqlBaseAdapter(BaseTelemetryAdapter):
    def __init__(self, cfg: Dict[str, str]):
        self.host = cfg.get("host", "127.0.0.1")
        self.port = int(cfg.get("port", "3306"))
        self.database = cfg.get("database", "pressure_test_local")
        self.user = cfg.get("user", "readonly_agent")
        self.password = cfg.get("password", "")
        self.metrics_sql = cfg.get(
            "metrics_sql",
            "SELECT running_hours, pump_cycles, machine_state, current_pressure_mpa, oil_temp_c, water_tank_level_pct, inlet_water_pressure_mpa "
            "FROM device_runtime_status ORDER BY id DESC LIMIT 1",
        )
        self.events_sql = cfg.get(
            "events_sql",
            "SELECT id, event_type, severity, alarm_code, alarm_message, occurred_at, running_hours_snapshot, "
            "target_pressure_mpa, actual_max_pressure, hold_time_seconds, actual_drop_mpa, result, curve_json, recent_logs_json "
            "FROM device_test_events ORDER BY id DESC LIMIT %s",
        )

    def _connect(self):  # pragma: no cover - requires live DB driver
        raise NotImplementedError

    def read_heartbeat_snapshot(self) -> Dict[str, Any]:  # pragma: no cover
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(self.metrics_sql)
            row = cur.fetchone()
            if not row:
                return {
                    "running_hours": 0.0,
                    "pump_cycles": 0,
                    "machine_state": "IDLE",
                    "current_pressure_mpa": 0.0,
                    "sensors": {},
                    "active_alarms": [],
                }
            return {
                "running_hours": float(row[0] or 0.0),
                "pump_cycles": int(row[1] or 0),
                "machine_state": str(row[2] or "IDLE"),
                "current_pressure_mpa": float(row[3] or 0.0),
                "sensors": {
                    "oil_temp_c": float(row[4] or 0.0),
                    "water_tank_level_pct": float(row[5] or 0.0),
                    "inlet_water_pressure_mpa": float(row[6] or 0.0),
                },
                "active_alarms": [],
            }
        finally:
            conn.close()

    def read_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:  # pragma: no cover
        conn = self._connect()
        try:
            cur = conn.cursor()
            cur.execute(self.events_sql, (limit,))
            rows = cur.fetchall()
            events: List[Dict[str, Any]] = []
            for r in rows:
                curve_raw = r[12]
                logs_raw = r[13]
                events.append(
                    {
                        "local_id": r[0],
                        "event_type": r[1] or "PRESSURE_CURVE",
                        "severity": r[2] or "INFO",
                        "alarm_code": r[3],
                        "alarm_message": r[4],
                        "occurred_at": r[5].isoformat() if hasattr(r[5], "isoformat") else str(r[5]),
                        "running_hours_snapshot": float(r[6] or 0.0),
                        "test_summary": {
                            "target_pressure_mpa": float(r[7] or 0.0),
                            "actual_max_pressure": float(r[8] or 0.0),
                            "hold_time_seconds": int(r[9] or 300),
                            "actual_drop_mpa": float(r[10] or 0.0),
                            "result": str(r[11] or "PASS"),
                        },
                        "curve_data": json.loads(curve_raw) if isinstance(curve_raw, str) else (curve_raw or []),
                        "recent_error_logs": json.loads(logs_raw) if isinstance(logs_raw, str) else (logs_raw or []),
                    }
                )
            return events
        finally:
            conn.close()


class MySQLAdapter(_SqlBaseAdapter):
    """Windows 单机版当前默认 MySQL 数据源只读适配器"""

    def _connect(self):  # pragma: no cover
        try:
            import pymysql

            return pymysql.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                charset="utf8mb4",
                connect_timeout=5,
            )
        except ImportError:
            import mysql.connector

            return mysql.connector.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                connection_timeout=5,
            )


class PostgreSQLAdapter(_SqlBaseAdapter):
    """后期统一切换至 PostgreSQL 后的平滑迁移适配器"""

    def __init__(self, cfg: Dict[str, str]):
        cfg_copy = dict(cfg)
        if not cfg_copy.get("port") or cfg_copy.get("port") == "3306":
            cfg_copy["port"] = "5432"
        super().__init__(cfg_copy)

    def _connect(self):  # pragma: no cover
        try:
            import psycopg2

            return psycopg2.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                dbname=self.database,
                connect_timeout=5,
            )
        except ImportError:
            import psycopg

            return psycopg.connect(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                dbname=self.database,
                connect_timeout=5,
            )


class LocalHttpAdapter(BaseTelemetryAdapter):
    """Web 版单机控制端本地只读 HTTP 接口适配器"""

    def __init__(self, cfg: Dict[str, str]):
        self.status_url = cfg.get("local_http_status_url", "http://127.0.0.1:9000/api/readonly/status")
        self.events_url = cfg.get("local_http_events_url", "http://127.0.0.1:9000/api/readonly/events")

    def read_heartbeat_snapshot(self) -> Dict[str, Any]:
        with urllib.request.urlopen(self.status_url, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def read_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:
        url = f"{self.events_url}?limit={limit}"
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if isinstance(data, list) else data.get("items", [])


class MockDemoAdapter(BaseTelemetryAdapter):
    """仿真联调适配器（无需真实连接 MySQL/PostgreSQL 即可演示与验证）"""

    def __init__(self, cfg: Dict[str, str] | None = None):
        self._hours = float((cfg or {}).get("demo_running_hours", "125.5"))

    def read_heartbeat_snapshot(self) -> Dict[str, Any]:
        return {
            "running_hours": self._hours,
            "pump_cycles": 640,
            "machine_state": "IDLE",
            "current_pressure_mpa": 0.0,
            "sensors": {
                "main_pressure_mpa": 0.01,
                "oil_temp_c": 34.2,
                "water_tank_level_pct": 91.0,
                "inlet_water_pressure_mpa": 0.32,
            },
            "active_alarms": [],
        }

    def read_recent_events(self, limit: int = 10) -> List[Dict[str, Any]]:
        return [
            {
                "local_id": 1,
                "event_type": "ALARM_WITH_CURVE",
                "severity": "HIGH",
                "alarm_code": "ALM-HYD-004",
                "alarm_message": "保压阶段压降超出设定阈值 (设定<=0.5MPa, 实测1.4MPa)",
                "occurred_at": datetime.now().isoformat(),
                "running_hours_snapshot": self._hours,
                "test_summary": {
                    "target_pressure_mpa": 70.0,
                    "actual_max_pressure": 69.9,
                    "hold_time_seconds": 300,
                    "actual_drop_mpa": 1.4,
                    "result": "FAIL",
                },
                "curve_data": [
                    {"t": 0, "p": 0.2},
                    {"t": 10, "p": 36.0},
                    {"t": 20, "p": 69.9},
                    {"t": 170, "p": 69.1},
                    {"t": 320, "p": 68.5},
                ],
                "recent_error_logs": [
                    "WARN Hold pressure drop exceeded 0.5 MPa threshold",
                    "INFO Safe auto depressurize sequence finished",
                ],
            }
        ][:limit]


def build_adapter(db_type: str, cfg: Dict[str, str]) -> BaseTelemetryAdapter:
    mode = (db_type or "mysql").strip().lower()
    if mode == "mysql":
        return MySQLAdapter(cfg)
    if mode in ("postgresql", "postgres", "pg"):
        return PostgreSQLAdapter(cfg)
    if mode == "http":
        return LocalHttpAdapter(cfg)
    if mode == "demo":
        return MockDemoAdapter(cfg)
    raise ValueError(f"不支持的本地数据源类型: {db_type}")
