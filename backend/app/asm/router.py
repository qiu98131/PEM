from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Header, Query, Request, UploadFile
from sqlalchemy.orm import Session

from app.asm.remote_service import ALLOWED_READONLY_COMMANDS, AsmRemoteService
from app.asm.schemas import (
    AsmInstallationCreate,
    AsmInstallationOut,
    AsmInstallationPassRequest,
    AsmInstallationUpdate,
    AsmTelemetryEventOut,
    AsmTicketCloseRequest,
    AsmTicketCreate,
    AsmTicketDispatchRequest,
    AsmTicketLiabilityRequest,
    AsmTicketLogCreate,
    AsmTicketOut,
    AsmTicketRetestRequest,
    AsmTicketVehicleRequest,
    AssetFromShippingCreate,
    DeviceSecretIssueRequest,
    EdgeHeartbeatPayload,
    EdgeTelemetryEventPayload,
    RemoteCommandValidateRequest,
)
from app.asm.service import AsmService
from app.core.database import get_db
from app.core.deps import require_any_permission, require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.equipment import EquipmentAssetOut

router = APIRouter(prefix="/asm", tags=["ASM 售后服务与远程运维 (五期)"])


def _serialize_installation(inst) -> dict:
    data = AsmInstallationOut.model_validate(inst).model_dump()
    if inst.asset:
        data["serial_no"] = inst.asset.serial_no
        data["asset_name"] = inst.asset.asset_name
        data["warranty_start_date"] = str(inst.asset.warranty_start_date) if inst.asset.warranty_start_date else None
        data["warranty_end_date"] = str(inst.asset.warranty_end_date) if inst.asset.warranty_end_date else None
        data["warranty_status"] = inst.asset.warranty_status
    return data


def _serialize_ticket(ticket) -> dict:
    data = AsmTicketOut.model_validate(ticket).model_dump()
    if ticket.asset:
        data["asset_name"] = ticket.asset.asset_name
    if ticket.vehicle_apply:
        data["vehicle_apply_no"] = ticket.vehicle_apply.apply_no
    return data


# ==============================================================================
# 1. 售后驾驶舱、售后人员列表与发货一键建档
# ==============================================================================


@router.get("/dashboard", summary="获取售后与远程运维驾驶舱统计")
def get_asm_dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:dashboard:view")),
):
    return success_response(data=AsmService.get_dashboard_summary(db))


@router.get("/service-staff", summary="获取售后服务人员候选列表(用于派工与指定审批人)")
def list_service_staff(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_any_permission("asm:install:view", "asm:ticket:view", "asm:remote:view")
    ),
):
    return success_response(data=AsmService.list_service_staff(db))


@router.post("/assets/from-shipping/{shipping_id}", summary="从包装发货单一键建立出厂设备与质保台账")
def create_asset_from_shipping(
    shipping_id: int,
    payload: AssetFromShippingCreate = Body(default_factory=AssetFromShippingCreate),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:create")),
):
    asset = AsmService.create_asset_from_shipping(db, shipping_id, payload, current_user)
    return success_response(
        data=EquipmentAssetOut.model_validate(asset).model_dump(),
        msg=f"已根据发货单生成出厂设备档案 [{asset.serial_no}]，质保上限截止 {asset.warranty_end_date}",
    )


# ==============================================================================
# 2. 现场安装调试与终验收 (SAT)
# ==============================================================================


@router.get("/installations", summary="获取现场安调与终验收(SAT)列表")
def list_installations(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:view")),
):
    items, total = AsmService.list_installations(db, keyword=keyword, status=status, page=page, size=size)
    return success_response(
        data={
            "items": [_serialize_installation(i) for i in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/installations", summary="新建现场安调与终验收(SAT)单")
def create_installation(
    payload: AsmInstallationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:create")),
):
    obj = AsmService.create_installation(db, payload, current_user)
    return success_response(data=_serialize_installation(obj), msg=f"已新建现场验收单 {obj.sat_no}")


@router.get("/installations/{inst_id}", summary="获取现场终验收单详情")
def get_installation(
    inst_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:view")),
):
    obj = AsmService.get_installation(db, inst_id)
    return success_response(data=_serialize_installation(obj))


@router.put("/installations/{inst_id}", summary="更新现场终验收单")
def update_installation(
    inst_id: int,
    payload: AsmInstallationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:create")),
):
    obj = AsmService.update_installation(db, inst_id, payload, current_user)
    return success_response(data=_serialize_installation(obj), msg="现场验收单已更新")


@router.post("/installations/{inst_id}/submit", summary="提交SAT终验收给指定售后服务人员审批(派发钉钉待办)")
def submit_installation(
    inst_id: int,
    approver_id: Optional[int] = Query(None, description="指定售后服务审批人ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:create")),
):
    obj = AsmService.submit_installation(db, inst_id, approver_id, current_user)
    return success_response(data=_serialize_installation(obj), msg="已提交审批并推送钉钉待办")


@router.post("/installations/{inst_id}/pass", summary="终验收合格通过并锁定双限质保期")
def pass_installation(
    inst_id: int,
    payload: AsmInstallationPassRequest = Body(default_factory=AsmInstallationPassRequest),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:install:approve")),
):
    obj = AsmService.pass_installation(db, inst_id, payload, current_user)
    return success_response(
        data=_serialize_installation(obj),
        msg=f"终验收通过，设备双限质保已锁定至 {obj.asset.warranty_end_date if obj.asset else '-'}",
    )


# ==============================================================================
# 3. 售后报修与服务工单 (SR-YYMM-NNN)
# ==============================================================================


@router.get("/tickets", summary="获取售后报修工单列表")
def list_tickets(
    keyword: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    fault_category: Optional[str] = Query(None),
    assignee_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:view")),
):
    items, total = AsmService.list_tickets(
        db,
        keyword=keyword,
        status=status,
        fault_category=fault_category,
        assignee_id=assignee_id,
        page=page,
        size=size,
    )
    return success_response(
        data={
            "items": [_serialize_ticket(t) for t in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/tickets", summary="内部受理或提报售后工单 (SR-YYMM-NNN)")
def create_ticket(
    payload: AsmTicketCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:create")),
):
    ticket = AsmService.create_ticket(db, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg=f"已建立售后工单 {ticket.ticket_no}")


@router.get("/tickets/{ticket_id}", summary="获取售后工单详情")
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:view")),
):
    ticket = AsmService.get_ticket(db, ticket_id)
    return success_response(data=_serialize_ticket(ticket))


@router.get("/tickets/{ticket_id}/context", summary="穿透获取出厂数字履历(MBOM/3D/谱系/打压曲线/质保/遥测)")
def get_ticket_context(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:view")),
):
    return success_response(data=AsmService.get_ticket_context(db, ticket_id))


@router.post("/tickets/{ticket_id}/dispatch", summary="指派售后服务工程师并派发钉钉官方待办")
def dispatch_ticket(
    ticket_id: int,
    payload: AsmTicketDispatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:dispatch")),
):
    ticket = AsmService.dispatch_ticket(db, ticket_id, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg=f"已指派给 {ticket.assignee_name}")


@router.post("/tickets/{ticket_id}/logs", summary="登记工单排查轨迹或外勤打卡")
def add_ticket_log(
    ticket_id: int,
    payload: AsmTicketLogCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:handle")),
):
    ticket = AsmService.add_ticket_log(db, ticket_id, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg="处理轨迹已记录")


@router.post("/tickets/{ticket_id}/retest", summary="录入维修后现场打压保压复测记录与曲线")
def upload_site_retest(
    ticket_id: int,
    payload: AsmTicketRetestRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:handle")),
):
    ticket = AsmService.upload_site_retest(db, ticket_id, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg="现场打压复测曲线已保存")


@router.post("/tickets/{ticket_id}/liability", summary="超期或客户原因定责(指定售后服务人员复核)")
def update_ticket_liability(
    ticket_id: int,
    payload: AsmTicketLiabilityRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:dispatch")),
):
    ticket = AsmService.update_liability(db, ticket_id, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg="售后定责已更新")


@router.post("/tickets/{ticket_id}/vehicle-apply", summary="从售后工单联动发起“维修调试”派车申请")
def create_ticket_vehicle_apply(
    ticket_id: int,
    payload: AsmTicketVehicleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:handle")),
):
    ticket, apply = AsmService.create_linked_vehicle_apply(db, ticket_id, payload, current_user)
    return success_response(
        data={"ticket": _serialize_ticket(ticket), "apply_no": apply.apply_no, "apply_id": apply.id},
        msg=f"已联动生成维修调试派车单 {apply.apply_no}",
    )


@router.post("/tickets/{ticket_id}/close", summary="关闭售后工单并消项钉钉待办")
def close_ticket(
    ticket_id: int,
    payload: AsmTicketCloseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:close")),
):
    ticket = AsmService.close_ticket(db, ticket_id, payload, current_user)
    return success_response(data=_serialize_ticket(ticket), msg=f"工单 {ticket.ticket_no} 已关闭")


# ==============================================================================
# 4. 远程运维控制台与离线诊断包导入 (RBAC 鉴权)
# ==============================================================================


@router.get("/remote/devices", summary="获取远程运维设备状态矩阵")
def list_remote_devices(
    keyword: Optional[str] = Query(None),
    online_status: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:remote:view")),
):
    return success_response(data=AsmRemoteService.list_remote_devices(db, keyword=keyword, online_status=online_status))


@router.get("/remote/events", summary="获取设备遥测报警、打压曲线与离线诊断包记录")
def list_remote_events(
    asset_id: Optional[int] = Query(None),
    ticket_id: Optional[int] = Query(None),
    ingest_channel: Optional[str] = Query(None),
    severity: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:remote:view")),
):
    items, total = AsmRemoteService.list_telemetry_events(
        db,
        asset_id=asset_id,
        ticket_id=ticket_id,
        ingest_channel=ingest_channel,
        severity=severity,
        page=page,
        size=size,
    )
    return success_response(
        data={
            "items": [AsmTelemetryEventOut.model_validate(i).model_dump() for i in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/remote/assets/{asset_id}/secret", summary="签发或轮换设备一机一密接入凭证")
def issue_device_secret(
    asset_id: int,
    payload: DeviceSecretIssueRequest = Body(default_factory=DeviceSecretIssueRequest),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:remote:secret_manage")),
):
    res = AsmRemoteService.issue_device_secret(db, asset_id, payload, current_user)
    return success_response(data=res, msg=f"已为设备 [{res['serial_no']}] 签发远程接入密钥")


@router.post("/remote/assets/{asset_id}/revoke", summary="吊销设备远程接入凭证并下线")
def revoke_device_secret(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:remote:secret_manage")),
):
    asset = AsmRemoteService.revoke_device_secret(db, asset_id, current_user)
    return success_response(data={"id": asset.id, "serial_no": asset.serial_no}, msg="设备远程凭证已吊销")


@router.post("/remote/validate-command", summary="校验远程诊断指令是否符合高压设备安全白名单红线")
def validate_remote_command(
    payload: RemoteCommandValidateRequest,
    current_user: User = Depends(require_permission("asm:remote:diagnose")),
):
    cmd = AsmRemoteService.assert_safe_readonly_command(payload.command_code)
    return success_response(
        data={"allowed": True, "command_code": cmd, "whitelist": sorted(ALLOWED_READONLY_COMMANDS)},
        msg=f"只读指令 [{cmd}] 通过安全红线校验",
    )


@router.post("/remote/offline-packages/import", summary="上传并解析涉密/断网设备的离线诊断包 (.zip)")
async def import_offline_package(
    file: UploadFile = File(...),
    asset_id: Optional[int] = Query(None),
    ticket_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:remote:diagnose")),
):
    content = await file.read()
    ev = AsmRemoteService.import_offline_package(
        db,
        file_bytes=content,
        filename=file.filename or "offline_diag.zip",
        asset_id=asset_id,
        ticket_id=ticket_id,
        current_user=current_user,
    )
    return success_response(
        data=AsmTelemetryEventOut.model_validate(ev).model_dump(),
        msg=f"离线诊断包解析入库成功，已同步设备 [{ev.serial_no}] 最新工时 {ev.running_hours_snapshot}h",
    )


@router.post("/remote/events/{event_id}/create-ticket", summary="将设备远程告警或离线诊断包一键转为售后工单")
def create_ticket_from_event(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("asm:ticket:create")),
):
    ticket = AsmRemoteService.create_ticket_from_event(db, event_id, current_user)
    return success_response(data=_serialize_ticket(ticket), msg=f"已关联/派生售后工单 {ticket.ticket_no}")


# ==============================================================================
# 5. 设备端 Edge Agent 出站接入网关 (HMAC-SHA256 防重放鉴权)
# ==============================================================================


@router.post("/edge/heartbeat", summary="设备端上报在线心跳、累计工时与传感器快照")
async def edge_heartbeat(
    request: Request,
    x_device_key: Optional[str] = Header(None, alias="X-Device-Key"),
    x_device_timestamp: Optional[str] = Header(None, alias="X-Device-Timestamp"),
    x_device_signature: Optional[str] = Header(None, alias="X-Device-Signature"),
    db: Session = Depends(get_db),
):
    body_bytes = await request.body()
    asset = AsmRemoteService.verify_device_hmac(
        db=db,
        method=request.method,
        path=request.url.path,
        body_bytes=body_bytes,
        device_key=x_device_key,
        timestamp_str=x_device_timestamp,
        signature=x_device_signature,
    )
    payload = EdgeHeartbeatPayload.model_validate_json(body_bytes or b"{}")
    res = AsmRemoteService.ingest_heartbeat(db, asset, payload)
    return success_response(data=res)


@router.post("/edge/events", summary="设备端上报故障报警与保压测试曲线 JSONB")
async def edge_events(
    request: Request,
    x_device_key: Optional[str] = Header(None, alias="X-Device-Key"),
    x_device_timestamp: Optional[str] = Header(None, alias="X-Device-Timestamp"),
    x_device_signature: Optional[str] = Header(None, alias="X-Device-Signature"),
    db: Session = Depends(get_db),
):
    body_bytes = await request.body()
    asset = AsmRemoteService.verify_device_hmac(
        db=db,
        method=request.method,
        path=request.url.path,
        body_bytes=body_bytes,
        device_key=x_device_key,
        timestamp_str=x_device_timestamp,
        signature=x_device_signature,
    )
    payload = EdgeTelemetryEventPayload.model_validate_json(body_bytes or b"{}")
    ev = AsmRemoteService.ingest_telemetry_event(db, asset, payload)
    return success_response(data=AsmTelemetryEventOut.model_validate(ev).model_dump())
