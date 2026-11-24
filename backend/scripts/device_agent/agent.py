"""
水压压力检测设备端轻量级远程运维 Edge Agent (Windows / Python 标准库实现)
严格遵循超高压安全红线：
- 仅出站发起只读状态/工时/告警/曲线上报；
- 不包含任何启泵、升压、保压、泄压、阀门写控制接口。
"""
from __future__ import annotations

import argparse
import configparser
import hashlib
import hmac
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from typing import Any, Dict

try:
    from .adapters import build_adapter
except ImportError:
    from adapters import build_adapter


def sign_request(method: str, path: str, body_bytes: bytes, device_secret: str, ts: str) -> str:
    """生成与后端 AsmRemoteService.verify_device_hmac 完全一致的 HMAC-SHA256 签名"""
    secret_hash = hashlib.sha256(device_secret.encode("utf-8")).hexdigest()
    body_hash = hashlib.sha256(body_bytes).hexdigest()
    canonical = f"{method.upper()}\n{path}\n{ts}\n{body_hash}"
    return hmac.new(secret_hash.encode("utf-8"), canonical.encode("utf-8"), hashlib.sha256).hexdigest()


def post_signed_json(
    base_url: str,
    api_path: str,
    payload: Dict[str, Any],
    device_key: str,
    device_secret: str,
) -> Dict[str, Any]:
    url = base_url.rstrip("/") + api_path
    parsed_path = urllib.parse.urlparse(url).path
    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ts = str(int(time.time()))
    signature = sign_request("POST", parsed_path, body_bytes, device_secret, ts)

    req = urllib.request.Request(
        url=url,
        data=body_bytes,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": ts,
            "X-Device-Signature": signature,
        },
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_once(cfg: configparser.ConfigParser, push_events: bool = False) -> None:
    base_url = cfg.get("server", "base_url")
    device_key = cfg.get("server", "device_key")
    device_secret = cfg.get("server", "device_secret")

    serial_no = cfg.get("device", "serial_no")
    control_mode = cfg.get("device", "control_mode", fallback="PYTHON_DESKTOP")
    control_os = cfg.get("device", "control_os", fallback="WINDOWS")
    control_sw_version = cfg.get("device", "control_sw_version", fallback="V1.0.0")

    local_cfg = dict(cfg.items("local_db")) if cfg.has_section("local_db") else {}
    db_type = local_cfg.get("db_type", "mysql")
    adapter = build_adapter(db_type, local_cfg)

    snapshot = adapter.read_heartbeat_snapshot()
    hb_payload = {
        "serial_no": serial_no,
        "reported_at": datetime.now().isoformat(timespec="seconds"),
        "control_mode": control_mode,
        "control_os": control_os,
        "local_db_type": db_type.upper(),
        "control_sw_version": control_sw_version,
        "agent_version": "1.0.0",
        "running_hours": snapshot.get("running_hours", 0.0),
        "pump_cycles": snapshot.get("pump_cycles", 0),
        "machine_state": snapshot.get("machine_state", "IDLE"),
        "current_pressure_mpa": snapshot.get("current_pressure_mpa", 0.0),
        "sensors": snapshot.get("sensors", {}),
        "active_alarms": snapshot.get("active_alarms", []),
    }
    res = post_signed_json(base_url, "/api/v1/asm/edge/heartbeat", hb_payload, device_key, device_secret)
    print(f"[Agent] Heartbeat OK: {res}")

    if push_events:
        for ev in adapter.read_recent_events(limit=3):
            ev_payload = {
                "serial_no": serial_no,
                "event_type": ev.get("event_type", "PRESSURE_CURVE"),
                "severity": ev.get("severity", "INFO"),
                "alarm_code": ev.get("alarm_code"),
                "alarm_message": ev.get("alarm_message"),
                "occurred_at": ev.get("occurred_at"),
                "running_hours_snapshot": ev.get("running_hours_snapshot"),
                "test_summary": ev.get("test_summary"),
                "curve_data": ev.get("curve_data"),
                "recent_error_logs": ev.get("recent_error_logs"),
            }
            ev_res = post_signed_json(base_url, "/api/v1/asm/edge/events", ev_payload, device_key, device_secret)
            print(f"[Agent] Event Synced: {ev_res}")


def main() -> None:
    parser = argparse.ArgumentParser(description="PEM 超高压试压设备远程运维 Edge Agent (只读上报)")
    parser.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "config.ini"))
    parser.add_argument("--once", action="store_true", help="仅执行一次心跳与测试曲线上报后退出")
    parser.add_argument("--push-events", action="store_true", help="同时上报近期测试曲线/报警事件")
    args = parser.parse_args()

    cfg = configparser.ConfigParser()
    cfg.read(args.config, encoding="utf-8")
    interval = cfg.getint("server", "heartbeat_interval_sec", fallback=60)

    if args.once:
        run_once(cfg, push_events=args.push_events)
        return

    print(f"[Agent] 启动 Windows 只读遥测上报服务，上报间隔 {interval}s...")
    while True:
        try:
            run_once(cfg, push_events=args.push_events)
        except Exception as exc:
            print(f"[Agent] 本轮上报异常(将在下周期自动重试): {exc}")
        time.sleep(max(10, interval))


if __name__ == "__main__":
    main()
