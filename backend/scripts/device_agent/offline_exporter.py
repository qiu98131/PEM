"""
涉密 / 物理断网客户现场专用：一键导出标准离线诊断包 (.zip)
内部封装 manifest.json (含全文件 SHA-256)、telemetry_summary.json、curves/*.json、logs/*.log。
"""
from __future__ import annotations

import argparse
import configparser
import hashlib
import io
import json
import os
import zipfile
from datetime import datetime
from typing import Any, Dict, List, Optional

try:
    from .adapters import build_adapter
except ImportError:
    from adapters import build_adapter


def export_offline_diagnostic_package(
    serial_no: str,
    output_dir: str,
    running_hours: float,
    control_sw_version: str = "V1.0.0",
    local_db_type: str = "MYSQL",
    telemetry_summary: Optional[Dict[str, Any]] = None,
    curves: Optional[List[Dict[str, Any]]] = None,
    log_lines: Optional[List[str]] = None,
) -> str:
    """生成标准离线诊断包并返回 ZIP 文件绝对路径"""
    os.makedirs(output_dir, exist_ok=True)
    ts_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    sn_clean = serial_no.strip().upper()
    zip_name = f"PEM_DIAG_{sn_clean}_{ts_str}.zip"
    zip_path = os.path.join(output_dir, zip_name)

    file_blobs: Dict[str, bytes] = {}

    summary_obj = dict(telemetry_summary or {})
    summary_obj.setdefault("serial_no", sn_clean)
    summary_obj.setdefault("running_hours", float(running_hours))
    summary_obj.setdefault("severity", "MEDIUM")
    summary_obj.setdefault("summary_message", f"设备 {sn_clean} 离线导出诊断包")
    file_blobs["telemetry_summary.json"] = json.dumps(summary_obj, ensure_ascii=False, indent=2).encode("utf-8")

    for idx, curve in enumerate(curves or [], start=1):
        rel = f"curves/curve_{idx:02d}.json"
        file_blobs[rel] = json.dumps(curve, ensure_ascii=False, indent=2).encode("utf-8")

    if log_lines:
        file_blobs["logs/controller.log"] = "\n".join(log_lines).encode("utf-8")

    file_hashes = {
        rel: hashlib.sha256(blob).hexdigest()
        for rel, blob in file_blobs.items()
    }
    manifest = {
        "package_version": "1.0",
        "serial_no": sn_clean,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "running_hours": float(running_hours),
        "control_os": "WINDOWS",
        "local_db_type": local_db_type.upper(),
        "control_sw_version": control_sw_version,
        "files": file_hashes,
    }
    manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest_bytes)
        for rel, blob in file_blobs.items():
            zf.writestr(rel, blob)

    with open(zip_path, "wb") as f:
        f.write(buf.getvalue())
    return os.path.abspath(zip_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="导出 PEM 水压设备离线诊断包 (.zip)")
    parser.add_argument("--config", default=os.path.join(os.path.dirname(__file__), "config.ini"))
    parser.add_argument("--output-dir", default=os.path.join(os.path.dirname(__file__), "exported_packages"))
    args = parser.parse_args()

    cfg = configparser.ConfigParser()
    cfg.read(args.config, encoding="utf-8")

    serial_no = cfg.get("device", "serial_no", fallback="SN-DEMO-001")
    control_sw = cfg.get("device", "control_sw_version", fallback="V1.0.0")
    local_cfg = dict(cfg.items("local_db")) if cfg.has_section("local_db") else {}
    db_type = local_cfg.get("db_type", "demo")

    adapter = build_adapter(db_type, local_cfg)
    snapshot = adapter.read_heartbeat_snapshot()
    events = adapter.read_recent_events(limit=30)

    curves = [
        {
            "event_type": ev.get("event_type"),
            "occurred_at": ev.get("occurred_at"),
            "test_summary": ev.get("test_summary"),
            "curve_data": ev.get("curve_data", []),
        }
        for ev in events
    ]
    logs: List[str] = []
    for ev in events:
        logs.extend(ev.get("recent_error_logs") or [])

    out_path = export_offline_diagnostic_package(
        serial_no=serial_no,
        output_dir=args.output_dir,
        running_hours=float(snapshot.get("running_hours", 0.0)),
        control_sw_version=control_sw,
        local_db_type=db_type.upper(),
        telemetry_summary={
            "severity": events[0].get("severity", "INFO") if events else "INFO",
            "latest_alarm_code": events[0].get("alarm_code") if events else None,
            "summary_message": events[0].get("alarm_message") if events else "离线巡检常规导出",
            "sensors": snapshot.get("sensors", {}),
        },
        curves=curves,
        log_lines=logs or ["No error logs recorded."],
    )
    print(f"离线诊断包已导出: {out_path}")


if __name__ == "__main__":
    main()
