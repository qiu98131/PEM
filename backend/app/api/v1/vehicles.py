from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Body, Depends, File, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.user import User
from app.schemas.vehicle import (
    DeptApproveRequest,
    GuardCheckRequest,
    LogisticsDispatchRequest,
    PartyOfficeApproveRequest,
    SpecialExplainRequest,
    VehicleApplyCreate,
    VehicleApplyImportRequest,
    VehicleApplyOut,
    VehicleApplyUpdate,
    VehicleCreate,
    VehicleOut,
    VehicleUpdate,
)
from app.services.vehicle_service import vehicle_service

router = APIRouter(prefix="/erp/vehicles", tags=["ERP 车辆与派车管理"])


@router.get("/summary", summary="获取 6 辆车实时状态总览与统计看板")
def get_vehicle_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    return success_response(data=vehicle_service.get_dashboard_summary(db))


@router.get("/fleet", summary="获取公司全部车辆档案与实时占车态势")
def list_fleet_vehicles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    items = vehicle_service.list_vehicles(db)
    return success_response(
        data=[VehicleOut.model_validate(v).model_dump() for v in items]
    )


@router.post("/fleet", summary="新增车辆档案")
def create_fleet_vehicle(
    payload: VehicleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:manage")),
):
    obj = vehicle_service.create_vehicle(db, payload, current_user)
    return success_response(
        data=VehicleOut.model_validate(obj).model_dump(),
        msg="车辆档案新增成功",
    )


@router.put("/fleet/{vehicle_id}", summary="更新车辆档案（补充车牌号/司机/状态/保险年检）")
def update_fleet_vehicle(
    vehicle_id: int,
    payload: VehicleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:manage")),
):
    obj = vehicle_service.update_vehicle(db, vehicle_id, payload, current_user)
    return success_response(
        data=VehicleOut.model_validate(obj).model_dump(),
        msg="车辆档案已更新",
    )


@router.get("/applies/next-no", summary="获取下一个建议申请单号 (自 CG202611845 起步)")
def get_next_apply_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    return success_response(data={"next_apply_no": vehicle_service.get_next_apply_no(db)})


@router.get("/applies/conflicts", summary="校验时段车辆/司机冲突及推荐可合并用车单据")
def check_dispatch_conflicts(
    planned_start_time: datetime = Query(..., description="计划用车时间"),
    planned_return_time: Optional[datetime] = Query(None, description="计划返回时间"),
    exclude_apply_id: Optional[int] = Query(None, description="排除的当前申请单ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    data = vehicle_service.check_dispatch_conflicts(
        db,
        planned_start_time=planned_start_time,
        planned_return_time=planned_return_time,
        exclude_apply_id=exclude_apply_id,
    )
    return success_response(data=data)


@router.get("/applies/export/csv", summary="导出用车申请台账 CSV")
def export_applies_csv(
    status: Optional[str] = Query(None, description="按单据状态筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    csv_text = vehicle_service.export_applies_csv(db, status=status)
    return Response(
        content=csv_text.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=vehicle_applies.csv"},
    )


@router.get("/applies/import-template/csv", summary="下载氚云兼容 CSV 导入模板")
def download_import_template(
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    header = (
        "申请单号,用车人,用车部门,用车人数,随车人员,用车事由,其它事由,行程类型,拟申请车型,"
        "计划用车时间,计划返回时间,目的地,详细地址,用车部门意见,用车等级,党政办意见,物保部意见,"
        "驾驶员,车辆,车辆调配,车辆外出时间,无外出记录,车辆返回时间,无返回记录,临时情况,特殊情况说明（理想-ONE除外）,单据状态\n"
        "CG202611830,张三,技术中心,2人,李四,行政公差,,往返,小车,"
        "2026-11-15 09:00,2026-11-15 17:00,四川省-成都市-龙泉驿区,客户单位现场交流,同意,常规用车（预约固定，按时发车）,同意,同意派比亚迪-秦,"
        "张书涛,比亚迪-秦,单独用车,2026-11-15 09:05,,2026-11-15 16:40,,,,已生效\n"
    )
    return Response(
        content=("\ufeff" + header).encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=tritium_vehicle_import_template.csv"},
    )


@router.get("/applies", summary="分页多维查询用车申请列表")
def list_vehicle_applies(
    keyword: Optional[str] = Query(None, description="单号/标题/用车人/地址/司机/作业号模糊搜索"),
    status: Optional[str] = Query(None, description="单据状态: DRAFT, IN_PROGRESS, EFFECTIVE, CANCELLED, REJECTED"),
    current_node: Optional[str] = Query(None, description="流程节点过滤"),
    requested_car_type: Optional[str] = Query(None, description="拟申请车型过滤"),
    apply_reason: Optional[str] = Query(None, description="用车事由过滤"),
    vehicle_name: Optional[str] = Query(None, description="指派车辆过滤"),
    driver_name: Optional[str] = Query(None, description="驾驶员过滤"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    items, total = vehicle_service.list_applies(
        db,
        keyword=keyword,
        status=status,
        current_node=current_node,
        requested_car_type=requested_car_type,
        apply_reason=apply_reason,
        vehicle_name=vehicle_name,
        driver_name=driver_name,
        page=page,
        size=size,
    )
    return success_response(
        data={
            "items": [VehicleApplyOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/applies", summary="提交或暂存用车申请单")
def create_vehicle_apply(
    payload: VehicleApplyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:apply")),
):
    obj = vehicle_service.create_apply(db, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="草稿已暂存" if obj.status == "DRAFT" else f"用车申请 {obj.apply_no} 已提交至部门主管审批",
    )


@router.post("/applies/import", summary="批量 JSON 导入钉钉氚云历史用车记录")
def import_vehicle_applies_json(
    payload: VehicleApplyImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:manage")),
):
    res = vehicle_service.import_applies(db, payload.items, payload.skip_duplicates, current_user)
    return success_response(
        data=res,
        msg=f"导入完成：成功 {res['imported_count']} 条，跳过重复 {res['skipped_count']} 条",
    )


@router.post("/applies/import-file", summary="上传氚云导出的 CSV 或 XLSX 文件导入历史记录")
async def import_vehicle_applies_file(
    file: UploadFile = File(...),
    skip_duplicates: bool = Query(True, description="是否按申请单号/标题跳过重复项"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:manage")),
):
    content = await file.read()
    if not content:
        raise ERPBusinessError(ERPErrorCode.VEHICLE_IMPORT_ERROR, "上传文件内容为空")
    items = vehicle_service.parse_uploaded_file(file.filename or "import.csv", content)
    if not items:
        raise ERPBusinessError(ERPErrorCode.VEHICLE_IMPORT_ERROR, "未在文件中识别到有效的用车申请记录")
    res = vehicle_service.import_applies(db, items, skip_duplicates, current_user)
    return success_response(
        data=res,
        msg=f"文件解析导入成功：新增 {res['imported_count']} 条，跳过重复 {res['skipped_count']} 条",
    )


@router.get("/applies/{apply_id}", summary="获取用车申请单详情")
def get_vehicle_apply(
    apply_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:view")),
):
    obj = vehicle_service.get_apply(db, apply_id)
    return success_response(data=VehicleApplyOut.model_validate(obj).model_dump())


@router.put("/applies/{apply_id}", summary="修改草稿或退回状态用车申请")
def update_vehicle_apply(
    apply_id: int,
    payload: VehicleApplyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:apply")),
):
    obj = vehicle_service.update_apply(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="用车申请已更新",
    )


@router.post("/applies/{apply_id}/submit", summary="提交草稿或重提已驳回申请")
def submit_vehicle_apply(
    apply_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:apply")),
):
    obj = vehicle_service.submit_draft(db, apply_id, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="已提交至申请部门主管审批",
    )


@router.post("/applies/{apply_id}/dept-approve", summary="节点2：申请部门主管审批（意见+用车等级）")
def dept_approve_apply(
    apply_id: int,
    payload: DeptApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:approve")),
):
    obj = vehicle_service.dept_approve(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="部门主管审批已处理",
    )


@router.post("/applies/{apply_id}/party-approve", summary="节点3：党政办-小车审批（汪胜）")
def party_approve_apply(
    apply_id: int,
    payload: PartyOfficeApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:approve")),
):
    obj = vehicle_service.party_approve(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="党政办小车审批已处理",
    )


@router.post("/applies/{apply_id}/logistics-dispatch", summary="节点4：物保部派车审批（唐波：指派司机/车辆/调配并抄送）")
def logistics_dispatch_apply(
    apply_id: int,
    payload: LogisticsDispatchRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:approve")),
):
    obj = vehicle_service.logistics_dispatch(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="物保部派车审批已完成",
    )


@router.post("/applies/{apply_id}/guard-check", summary="节点5：门卫核签登记（外出/返回/无外出/无返回/临时情况）")
def guard_check_apply(
    apply_id: int,
    payload: GuardCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:guard")),
):
    obj = vehicle_service.guard_check(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="门卫室核签记录已保存",
    )


@router.post("/applies/{apply_id}/special-explain", summary="节点6：特殊情况说明（理想-ONE除外，唐波）")
def special_explain_apply(
    apply_id: int,
    payload: SpecialExplainRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:approve")),
):
    obj = vehicle_service.special_explain(db, apply_id, payload, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="特殊情况说明已提交并办结归档",
    )


@router.post("/applies/{apply_id}/cancel", summary="取消用车申请")
def cancel_vehicle_apply(
    apply_id: int,
    reason: str = Body("取消用车", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:vehicle:apply")),
):
    obj = vehicle_service.cancel_apply(db, apply_id, reason, current_user)
    return success_response(
        data=VehicleApplyOut.model_validate(obj).model_dump(),
        msg="用车申请已取消",
    )
