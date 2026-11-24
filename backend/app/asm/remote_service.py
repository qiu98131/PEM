import hashlib
import hmac
import io
import json
import logging
import os
import secrets
import time
import uuid
import zipfile
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.asm.errors import ASMBusinessError, ASMErrorCode
from app.asm.model import AsmDeviceTelemetryEvent, AsmTicket
from app.asm.schemas import (
    AsmTicketCreate,
    DeviceSecretIssueRequest,
    EdgeHeartbeatPayload,
    EdgeTelemetryEventPayload,
)
from app.asm.service import AsmService
from app.models.service_kit import EquipmentAsset
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service

logger = logging.getLogger(__name__)

# 高压设备远程运维严格白名单（任何控制类、写寄存器、启泵/加压/泄压指令均被强阻断）
ALLOWED_READONLY_COMMANDS = {
    "FETCH_RECENT_LOGS",
    "FETCH_SENSOR_STATUS",
    "FETCH_CONFIG_SNAPSHOT",
    "FETCH_RECENT_CURVES",
    "STAGE_UPDATE_PACKAGE",
}

MAX_OFFLINE_PACKAGE_BYTES = 20 * 1024 * 1024
OFFLINE_PACKAGE_DIR = os.path.join("uploads", "asm", "offline_packages")


class AsmRemoteService:
    """第五期 ASM 远程运维与离线诊断包解析服务"""

    @staticmethod
    def assert_safe_readonly_command(command_code: str) -> str:
        cmd = (command_code or "").strip().upper()
        if cmd not in ALLOWED_READONLY_COMMANDS:
            raise ASMBusinessError(
                ASMErrorCode.REMOTE_SAFETY_INTERLOCK_BLOCKED,
                f"命中超高压设备安全红线：指令 [{cmd}] 不在只读白名单中，严禁远程执行控制/启泵/升压/泄压操作！",
            )
        return cmd

    @staticmethod
    def _parse_iso_dt(value: Optional[str]) -> datetime:
        if not value:
            return datetime.now()
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return dt.replace(tzinfo=None)
        except ValueError:
            return datetime.now()

    @classmethod
    def issue_device_secret(
        cls,
        db: Session,
        asset_id: int,
        payload: DeviceSecretIssueRequest,
        current_user: User,
    ) -> Dict[str, Any]:
        asset = (
            db.query(EquipmentAsset)
            .filter(EquipmentAsset.id == asset_id, EquipmentAsset.is_deleted == False)
            .first()
        )
        if not asset:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, f"设备档案 ID={asset_id} 不存在")

        if not asset.device_key:
            clean_sn = "".join(ch for ch in asset.serial_no.upper() if ch.isalnum())[-16:]
            asset.device_key = f"DEV-{clean_sn}-{secrets.token_hex(3).upper()}"

        raw_secret = secrets.token_urlsafe(24)
        secret_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()

        asset.remote_enabled = True
        asset.device_secret_hash = secret_hash
        asset.control_mode = payload.control_mode
        asset.control_os = payload.control_os
        asset.local_db_type = payload.local_db_type
        if asset.online_status == "DISABLED":
            asset.online_status = "OFFLINE"
        asset.updated_by = current_user.username

        db.commit()
        db.refresh(asset)

        db_type_lower = (asset.local_db_type or "MYSQL").lower()
        default_port = 5432 if db_type_lower == "postgresql" else 3306

        config_snippet = (
            "[server]\n"
            "base_url = http://192.168.0.2:8000\n"
            f"device_key = {asset.device_key}\n"
            f"device_secret = {raw_secret}\n"
            "heartbeat_interval_sec = 60\n\n"
            "[device]\n"
            f"serial_no = {asset.serial_no}\n"
            f"control_mode = {asset.control_mode or 'PYTHON_DESKTOP'}\n"
            f"control_os = {asset.control_os or 'WINDOWS'}\n\n"
            "[local_db]\n"
            f"db_type = {db_type_lower}\n"
            "host = 127.0.0.1\n"
            f"port = {default_port}\n"
            "database = pressure_test_local\n"
            "user = readonly_agent\n"
            "password = REPLACE_WITH_LOCAL_DB_PASSWORD\n"
        )

        return {
            "asset_id": asset.id,
            "serial_no": asset.serial_no,
            "device_key": asset.device_key,
            "device_secret": raw_secret,
            "remote_enabled": asset.remote_enabled,
            "control_mode": asset.control_mode,
            "control_os": asset.control_os,
            "local_db_type": asset.local_db_type,
            "config_ini_snippet": config_snippet,
        }

    @classmethod
    def revoke_device_secret(
        cls, db: Session, asset_id: int, current_user: User
    ) -> EquipmentAsset:
        asset = (
            db.query(EquipmentAsset)
            .filter(EquipmentAsset.id == asset_id, EquipmentAsset.is_deleted == False)
            .first()
        )
        if not asset:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, f"设备档案 ID={asset_id} 不存在")

        asset.remote_enabled = False
        asset.device_secret_hash = None
        asset.online_status = "DISABLED"
        asset.updated_by = current_user.username
        db.commit()
        db.refresh(asset)
        return asset

    @classmethod
    def verify_device_hmac(
        cls,
        db: Session,
        method: str,
        path: str,
        body_bytes: bytes,
        device_key: Optional[str],
        timestamp_str: Optional[str],
        signature: Optional[str],
    ) -> EquipmentAsset:
        """
        一机一密防重放 HMAC-SHA256 验签：
        Agent 端以 sha256(raw_secret).hexdigest() 作为 HMAC 密钥，
        服务端仅持久化该哈希值 (device_secret_hash)，无需保存明文密钥即可验证签名。
        """
        if not device_key or not timestamp_str or not signature:
            raise ASMBusinessError(
                ASMErrorCode.REMOTE_AUTH_FAILED,
                "缺少设备鉴权头 (X-Device-Key / X-Device-Timestamp / X-Device-Signature)",
            )

        try:
            req_ts = float(timestamp_str.strip())
        except ValueError:
            raise ASMBusinessError(ASMErrorCode.REMOTE_TIMESTAMP_EXPIRED, "设备请求时间戳格式非法")

        if abs(time.time() - req_ts) > 300:
            raise ASMBusinessError(ASMErrorCode.REMOTE_TIMESTAMP_EXPIRED, "设备请求时间戳已过期（超过300秒窗口）")

        asset = (
            db.query(EquipmentAsset)
            .filter(EquipmentAsset.device_key == device_key.strip(), EquipmentAsset.is_deleted == False)
            .first()
        )
        if not asset:
            raise ASMBusinessError(ASMErrorCode.REMOTE_AUTH_FAILED, f"未注册的设备接入标识 [{device_key}]")

        if not asset.remote_enabled or not asset.device_secret_hash:
            raise ASMBusinessError(ASMErrorCode.REMOTE_DISABLED, f"设备 [{asset.serial_no}] 未启用远程运维或凭证已吊销")

        body_hash = hashlib.sha256(body_bytes or b"").hexdigest()
        canonical = f"{method.upper()}\n{path}\n{timestamp_str.strip()}\n{body_hash}"
        expected_sig = hmac.new(
            asset.device_secret_hash.encode("utf-8"),
            canonical.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        if not hmac.compare_digest(expected_sig, signature.strip().lower()):
            raise ASMBusinessError(ASMErrorCode.REMOTE_AUTH_FAILED, "设备 HMAC 签名校验未通过")

        return asset

    @classmethod
    def ingest_heartbeat(
        cls, db: Session, asset: EquipmentAsset, payload: EdgeHeartbeatPayload
    ) -> Dict[str, Any]:
        now = datetime.now()
        asset.online_status = "ONLINE"
        asset.last_heartbeat_at = now
        if payload.control_mode:
            asset.control_mode = payload.control_mode
        if payload.control_os:
            asset.control_os = payload.control_os
        if payload.local_db_type:
            asset.local_db_type = payload.local_db_type
        if payload.agent_version:
            asset.agent_version = payload.agent_version
        if payload.control_sw_version:
            asset.control_sw_version = payload.control_sw_version

        # 累计运行工时只允许单调递增推进，防止局部复位回退健康雷达
        if payload.running_hours is not None and float(payload.running_hours) > float(asset.running_hours or 0.0):
            asset.running_hours = float(payload.running_hours)

        asset.last_telemetry_snapshot = {
            "reported_at": payload.reported_at or now.strftime("%Y-%m-%d %H:%M:%S"),
            "machine_state": payload.machine_state,
            "current_pressure_mpa": payload.current_pressure_mpa,
            "pump_cycles": payload.pump_cycles,
            "sensors": payload.sensors or {},
            "active_alarms": payload.active_alarms or [],
        }
        asset.updated_by = asset.device_key

        db.commit()
        db.refresh(asset)
        return {
            "serial_no": asset.serial_no,
            "online_status": asset.online_status,
            "running_hours": asset.running_hours,
            "server_time": now.strftime("%Y-%m-%d %H:%M:%S"),
        }

    @classmethod
    def ingest_telemetry_event(
        cls, db: Session, asset: EquipmentAsset, payload: EdgeTelemetryEventPayload
    ) -> AsmDeviceTelemetryEvent:
        occurred = cls._parse_iso_dt(payload.occurred_at)
        if (
            payload.running_hours_snapshot is not None
            and float(payload.running_hours_snapshot) > float(asset.running_hours or 0.0)
        ):
            asset.running_hours = float(payload.running_hours_snapshot)

        asset.online_status = "ONLINE"
        asset.last_heartbeat_at = datetime.now()

        payload_json = {
            "test_summary": payload.test_summary,
            "curve_data": payload.curve_data or [],
            "recent_error_logs": payload.recent_error_logs or [],
            "extra": payload.extra or {},
        }

        ev = AsmDeviceTelemetryEvent(
            asset_id=asset.id,
            serial_no=asset.serial_no,
            ingest_channel="ONLINE_AGENT",
            event_type=payload.event_type,
            severity=payload.severity.upper(),
            alarm_code=payload.alarm_code,
            alarm_message=payload.alarm_message,
            occurred_at=occurred,
            running_hours_snapshot=payload.running_hours_snapshot if payload.running_hours_snapshot is not None else asset.running_hours,
            payload_json=payload_json,
            created_by=asset.device_key,
        )
        db.add(ev)
        db.commit()
        db.refresh(ev)

        if ev.severity in ("HIGH", "CRITICAL"):
            try:
                staff_user = AsmService._resolve_default_after_sales_user(db)
                user_ids = [staff_user.dingtalk_userid] if staff_user and staff_user.dingtalk_userid else ["sales_dept"]
                dingtalk_service.send_work_notice_sync(
                    user_ids=user_ids,
                    title=f"【设备远程告警】{asset.serial_no} ({ev.alarm_code or ev.event_type})",
                    text=f"客户: {asset.customer_name or '-'} | 告警内容: {ev.alarm_message or '试压异常'} | 累计工时: {ev.running_hours_snapshot}h",
                    single_url=f"/asm/remote?asset_id={asset.id}",
                )
            except Exception as exc:
                logger.warning(f"[AsmRemoteService] 推送远程告警钉钉通知异常: {exc}")

        return ev

    @classmethod
    def import_offline_package(
        cls,
        db: Session,
        file_bytes: bytes,
        filename: str,
        asset_id: Optional[int],
        ticket_id: Optional[int],
        current_user: User,
    ) -> AsmDeviceTelemetryEvent:
        """导入并验证涉密/断网设备的标准离线诊断包 (.zip)"""
        if not file_bytes or len(file_bytes) > MAX_OFFLINE_PACKAGE_BYTES:
            raise ASMBusinessError(
                ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                "离线诊断包为空或超过 20MB 大小限制",
            )

        try:
            zf = zipfile.ZipFile(io.BytesIO(file_bytes), "r")
        except zipfile.BadZipFile:
            raise ASMBusinessError(
                ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                "文件不是有效的 ZIP 离线诊断包",
            )

        with zf:
            names = zf.namelist()
            for member_name in names:
                if member_name.startswith("/") or member_name.startswith("\\") or ".." in member_name.split("/"):
                    raise ASMBusinessError(
                        ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                        f"诊断包内含非法路径 [{member_name}]",
                    )

            if "manifest.json" not in names:
                raise ASMBusinessError(
                    ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                    "诊断包缺少核心清单文件 manifest.json",
                )

            try:
                manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            except Exception as exc:
                raise ASMBusinessError(
                    ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                    f"manifest.json 解析失败: {exc}",
                )

            pkg_sn = str(manifest.get("serial_no") or "").strip().upper()
            if not pkg_sn:
                raise ASMBusinessError(
                    ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                    "manifest.json 缺少 serial_no 字段",
                )

            # 校验文件 SHA-256 完整性防篡改
            file_hashes = manifest.get("files") or {}
            if not isinstance(file_hashes, dict) or len(file_hashes) == 0:
                raise ASMBusinessError(
                    ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                    "manifest.json 缺少 files 哈希校验清单",
                )
            for rel_path, expected_sha in file_hashes.items():
                if rel_path not in names:
                    raise ASMBusinessError(
                        ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                        f"诊断包缺失声明文件 [{rel_path}]",
                    )
                actual_sha = hashlib.sha256(zf.read(rel_path)).hexdigest()
                if actual_sha.lower() != str(expected_sha).strip().lower():
                    raise ASMBusinessError(
                        ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                        f"诊断包文件 [{rel_path}] SHA-256 校验不匹配，疑似损坏或篡改",
                    )

            asset: Optional[EquipmentAsset] = None
            if asset_id:
                asset = (
                    db.query(EquipmentAsset)
                    .filter(EquipmentAsset.id == asset_id, EquipmentAsset.is_deleted == False)
                    .first()
                )
            else:
                asset = (
                    db.query(EquipmentAsset)
                    .filter(EquipmentAsset.serial_no == pkg_sn, EquipmentAsset.is_deleted == False)
                    .first()
                )
            if not asset:
                raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, f"未匹配到设备档案 [{pkg_sn}]")
            if asset.serial_no.upper() != pkg_sn:
                raise ASMBusinessError(
                    ASMErrorCode.REMOTE_OFFLINE_PACKAGE_INVALID,
                    f"诊断包序列号 [{pkg_sn}] 与目标设备 [{asset.serial_no}] 不一致",
                )

            telemetry_summary: Dict[str, Any] = {}
            if "telemetry_summary.json" in names:
                telemetry_summary = json.loads(zf.read("telemetry_summary.json").decode("utf-8"))

            curves: List[Dict[str, Any]] = []
            for cname in sorted(n for n in names if n.startswith("curves/") and n.endswith(".json"))[:30]:
                try:
                    curves.append(json.loads(zf.read(cname).decode("utf-8")))
                except Exception:
                    continue

            log_snippets: List[str] = []
            for lname in sorted(n for n in names if n.startswith("logs/") and n.endswith(".log"))[:5]:
                try:
                    lines = zf.read(lname).decode("utf-8", errors="ignore").splitlines()
                    log_snippets.extend(lines[-50:])
                except Exception:
                    continue

        os.makedirs(OFFLINE_PACKAGE_DIR, exist_ok=True)
        safe_ext = ".zip"
        saved_name = f"DIAG_{asset.serial_no}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}{safe_ext}"
        saved_rel_path = os.path.join(OFFLINE_PACKAGE_DIR, saved_name).replace("\\", "/")
        with open(saved_rel_path, "wb") as f:
            f.write(file_bytes)

        pkg_sha256 = hashlib.sha256(file_bytes).hexdigest()
        pkg_hours = manifest.get("running_hours") or telemetry_summary.get("running_hours")
        if pkg_hours is not None and float(pkg_hours) > float(asset.running_hours or 0.0):
            asset.running_hours = float(pkg_hours)
        if manifest.get("control_sw_version"):
            asset.control_sw_version = str(manifest["control_sw_version"])
        if manifest.get("local_db_type"):
            asset.local_db_type = str(manifest["local_db_type"]).upper()
        if telemetry_summary:
            asset.last_telemetry_snapshot = telemetry_summary

        first_curve = curves[0] if curves else {}
        ev = AsmDeviceTelemetryEvent(
            asset_id=asset.id,
            serial_no=asset.serial_no,
            ingest_channel="OFFLINE_PACKAGE",
            event_type="DIAG_PACKAGE",
            severity=str(telemetry_summary.get("severity") or "MEDIUM").upper(),
            alarm_code=telemetry_summary.get("latest_alarm_code"),
            alarm_message=telemetry_summary.get("summary_message") or f"导入离线诊断包: {filename}",
            occurred_at=cls._parse_iso_dt(manifest.get("exported_at")),
            running_hours_snapshot=float(pkg_hours) if pkg_hours is not None else asset.running_hours,
            payload_json={
                "manifest": manifest,
                "telemetry_summary": telemetry_summary,
                "curves": curves,
                "curve_data": first_curve.get("curve_data", []),
                "recent_error_logs": log_snippets[-80:],
            },
            package_file_path=saved_rel_path,
            package_sha256=pkg_sha256,
            linked_ticket_id=ticket_id,
            created_by=current_user.username,
        )
        db.add(ev)
        db.commit()
        db.refresh(ev)
        return ev

    @classmethod
    def list_remote_devices(
        cls,
        db: Session,
        keyword: Optional[str] = None,
        online_status: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        q = db.query(EquipmentAsset).filter(EquipmentAsset.is_deleted == False)
        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            q = q.filter(
                or_(
                    EquipmentAsset.serial_no.ilike(kw),
                    EquipmentAsset.asset_name.ilike(kw),
                    EquipmentAsset.customer_name.ilike(kw),
                    EquipmentAsset.device_key.ilike(kw),
                )
            )
        assets = q.order_by(EquipmentAsset.last_heartbeat_at.desc().nullslast(), EquipmentAsset.id.desc()).all()
        cutoff = datetime.now() - timedelta(minutes=10)

        rows = []
        for a in assets:
            computed_status = a.online_status
            if not a.remote_enabled:
                computed_status = "DISABLED" if a.online_status == "DISABLED" else "OFFLINE"
            elif a.online_status == "ONLINE" and a.last_heartbeat_at and a.last_heartbeat_at < cutoff:
                computed_status = "OFFLINE"

            if online_status and computed_status != online_status:
                continue

            rows.append(
                {
                    "id": a.id,
                    "serial_no": a.serial_no,
                    "asset_name": a.asset_name,
                    "job_no": a.job_no,
                    "customer_name": a.customer_name,
                    "warranty_status": a.warranty_status,
                    "warranty_end_date": str(a.warranty_end_date) if a.warranty_end_date else None,
                    "running_hours": a.running_hours,
                    "remote_enabled": a.remote_enabled,
                    "device_key": a.device_key,
                    "control_mode": a.control_mode,
                    "control_os": a.control_os,
                    "local_db_type": a.local_db_type,
                    "agent_version": a.agent_version,
                    "control_sw_version": a.control_sw_version,
                    "online_status": computed_status,
                    "last_heartbeat_at": a.last_heartbeat_at.strftime("%Y-%m-%d %H:%M:%S") if a.last_heartbeat_at else None,
                    "last_telemetry_snapshot": a.last_telemetry_snapshot,
                }
            )
        return rows

    @classmethod
    def list_telemetry_events(
        cls,
        db: Session,
        asset_id: Optional[int] = None,
        ticket_id: Optional[int] = None,
        ingest_channel: Optional[str] = None,
        severity: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[AsmDeviceTelemetryEvent], int]:
        q = db.query(AsmDeviceTelemetryEvent).filter(AsmDeviceTelemetryEvent.is_deleted == False)
        if asset_id:
            q = q.filter(AsmDeviceTelemetryEvent.asset_id == asset_id)
        if ticket_id:
            q = q.filter(AsmDeviceTelemetryEvent.linked_ticket_id == ticket_id)
        if ingest_channel:
            q = q.filter(AsmDeviceTelemetryEvent.ingest_channel == ingest_channel)
        if severity:
            q = q.filter(AsmDeviceTelemetryEvent.severity == severity.upper())
        total = q.count()
        items = q.order_by(AsmDeviceTelemetryEvent.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    @classmethod
    def create_ticket_from_event(
        cls, db: Session, event_id: int, current_user: User
    ) -> AsmTicket:
        ev = (
            db.query(AsmDeviceTelemetryEvent)
            .filter(AsmDeviceTelemetryEvent.id == event_id, AsmDeviceTelemetryEvent.is_deleted == False)
            .first()
        )
        if not ev:
            raise ASMBusinessError(ASMErrorCode.COMMON_ERROR, f"未找到遥测/诊断事件 ID={event_id}")
        if ev.linked_ticket_id:
            return AsmService.get_ticket(db, ev.linked_ticket_id)

        default_assignee = AsmService._resolve_default_after_sales_user(db)
        fault_cat = "PLC_CONTROL" if (ev.alarm_code or "").startswith("ALM-PLC") else "HYDRAULIC_END"
        t_payload = AsmTicketCreate(
            asset_id=ev.asset_id,
            source_channel="DEVICE_ALARM",
            reporter_name=f"远程监测({ev.ingest_channel})",
            fault_category=fault_cat,
            fault_sub_type=ev.alarm_code or ev.event_type,
            fault_desc=ev.alarm_message or f"设备远程事件触发报修 ({ev.event_type})",
            running_hours_at_report=ev.running_hours_snapshot,
            urgency_level="URGENT" if ev.severity in ("HIGH", "CRITICAL") else "NORMAL",
            service_mode="REMOTE_SUPPORT",
            assignee_id=default_assignee.id if default_assignee else None,
        )
        ticket = AsmService.create_ticket(db, t_payload, current_user)
        ev.linked_ticket_id = ticket.id
        db.commit()
        return ticket
