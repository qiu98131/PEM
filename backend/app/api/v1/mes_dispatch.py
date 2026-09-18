from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.mes_m1 import (
    OperationClockInRequest,
    OperationExecutionOut,
    OperationReportRequest,
    TravelerCreateRequest,
    TravelerDetailOut,
    TravelerOut,
    WorkCenterCreate,
    WorkCenterOut,
    WorkCenterUpdate,
)
from app.services.mes_dispatch_service import mes_dispatch_service

router = APIRouter(prefix="/mes", tags=["MES 调度派工与电子流转卡 (Traveler & Kitting)"])


# ==================== 1. 工作中心 / 工位建模 ====================
@router.post("/work-centers", summary="创建车间工作中心/工位 (ISA-95 Work Center)")
def create_work_center(
    wc_in: WorkCenterCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:work_center:create")),
):
    wc = mes_dispatch_service.create_work_center(db=db, wc_in=wc_in, operator=current_user)
    return success_response(data=WorkCenterOut.model_validate(wc), msg="工作中心创建成功")


@router.get("/work-centers", summary="查询车间工作中心列表")
def list_work_centers(
    workshop: Optional[str] = Query(None, description="所属车间过滤"),
    center_type: Optional[str] = Query(None, description="工作中心类型过滤"),
    keyword: Optional[str] = Query(None, description="编码或名称模糊检索"),
    status: Optional[int] = Query(None, description="状态过滤"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:work_center:view")),
):
    wcs = mes_dispatch_service.list_work_centers(
        db=db, workshop=workshop, center_type=center_type, keyword=keyword, status=status
    )
    return success_response(data=[WorkCenterOut.model_validate(w) for w in wcs])


@router.put("/work-centers/{wc_id}", summary="修改车间工作中心")
def update_work_center(
    wc_id: int,
    wc_in: WorkCenterUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:work_center:edit")),
):
    wc = mes_dispatch_service.update_work_center(db=db, wc_id=wc_id, wc_in=wc_in, operator=current_user)
    return success_response(data=WorkCenterOut.model_validate(wc), msg="工作中心更新成功")


@router.delete("/work-centers/{wc_id}", summary="删除车间工作中心 (软删除)")
def delete_work_center(
    wc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:work_center:delete")),
):
    mes_dispatch_service.delete_work_center(db=db, wc_id=wc_id, operator=current_user)
    return success_response(msg="工作中心删除成功")


# ==================== 2. 齐套性预检与电子流转卡 ====================
@router.get("/kitting/check/{work_order_id}", summary="工单派工前齐套性硬件级预检 (图纸/外购件/毛坯/工艺)")
def check_work_order_kitting(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:view")),
):
    res = mes_dispatch_service.check_work_order_kitting(db=db, work_order_id=work_order_id)
    return success_response(data=res.model_dump(), msg="齐套性检查完成")


@router.post("/travelers/dispatch", summary="从工单派发电子流转卡 (Traveler 生成并冻结工艺快照)")
def dispatch_work_order_traveler(
    req: TravelerCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:operate")),
):
    trv = mes_dispatch_service.generate_traveler_from_work_order(db=db, req=req, operator=current_user)
    return success_response(data=TravelerOut.model_validate(trv), msg="电子流转卡派工成功！已冻结工艺快照")


@router.get("/travelers", summary="分页查询车间电子工单流转卡")
def list_travelers(
    job_no: Optional[str] = Query(None, description="非标作业号过滤"),
    status: Optional[str] = Query(None, description="流转状态过滤"),
    keyword: Optional[str] = Query(None, description="卡号/序列号模糊检索"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:view")),
):
    res = mes_dispatch_service.list_travelers(
        db=db, job_no=job_no, status=status, keyword=keyword, page=page, size=size
    )
    items_out = []
    for t in res["items"]:
        dto = TravelerDetailOut.model_validate(t)
        if t.material:
            dto.material_code = t.material.code
            dto.material_name = t.material.name
            dto.material_spec = t.material.spec
            dto.drawing_no = t.material.drawing_no
            dto.drawing_url = t.material.drawing_url
        if t.work_order:
            dto.work_order_no = getattr(t.work_order, "order_no", None) or getattr(t.work_order, "work_order_no", "")
        if t.current_work_center:
            dto.current_work_center_name = t.current_work_center.center_name
        items_out.append(dto)

    return success_response(
        data={
            "items": items_out,
            "total": res["total"],
            "page": res["page"],
            "size": res["size"],
        }
    )


@router.get("/travelers/{traveler_id}", summary="查询单张流转卡全息明细 (含EWI图纸与工序过站状态)")
def get_traveler_detail(
    traveler_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:view")),
):
    t = mes_dispatch_service.get_traveler_detail(db=db, traveler_id=traveler_id)
    dto = TravelerDetailOut.model_validate(t)
    if t.material:
        dto.material_code = t.material.code
        dto.material_name = t.material.name
        dto.material_spec = t.material.spec
        dto.drawing_no = t.material.drawing_no
        dto.drawing_url = t.material.drawing_url
    if t.work_order:
        dto.work_order_no = getattr(t.work_order, "order_no", None) or getattr(t.work_order, "work_order_no", "")
    if t.current_work_center:
        dto.current_work_center_name = t.current_work_center.center_name
    dto.executions = [OperationExecutionOut.model_validate(e) for e in t.executions]
    return success_response(data=dto)


# ==================== 3. 工序开工打卡与报工过站 ====================
@router.post("/operations/{execution_id}/clock-in", summary="工人工位扫码开工打卡")
def clock_in_operation(
    execution_id: int,
    req: OperationClockInRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:operate")),
):
    op_exec = mes_dispatch_service.clock_in_operation(
        db=db, execution_id=execution_id, req=req, operator=current_user
    )
    return success_response(data=OperationExecutionOut.model_validate(op_exec), msg="开工打卡成功！工序计时启动")


@router.post("/operations/{execution_id}/report", summary="工序完工交验报工过站")
def report_operation_completion(
    execution_id: int,
    req: OperationReportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:dispatch:operate")),
):
    op_exec = mes_dispatch_service.report_operation_completion(
        db=db, execution_id=execution_id, req=req, operator=current_user
    )
    return success_response(data=OperationExecutionOut.model_validate(op_exec), msg="工序完工报工成功！已流转至下一工序")
