from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import MESException
from app.core.response import success_response
from app.models.user import User
from app.models.work_order import WorkOrder, WorkReport
from app.schemas.work_order import WorkOrderCreate, WorkOrderOut, WorkReportCreate, WorkReportOut

router = APIRouter(prefix="/work-orders", tags=["生产工单与报工(MES)"])

STEPS_ORDER = ["下料", "CNC机加", "焊接前处理", "机械总装", "PLC/电气接线", "组态联调", "打压测试", "包装出厂"]

@router.get("", summary="获取生产工单列表")
def list_work_orders(
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:view"))
):
    query = db.query(WorkOrder).filter(WorkOrder.is_deleted == False)
    if status:
        query = query.filter(WorkOrder.status == status)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(WorkOrder.order_no.ilike(kw))

    total = query.count()
    items = query.order_by(WorkOrder.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [WorkOrderOut.model_validate(wo).model_dump() for wo in items],
        "total": total,
        "page": page,
        "size": size
    })

@router.post("", summary="创建生产工单")
def create_work_order(
    item: WorkOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:create"))
):
    exist = db.query(WorkOrder).filter(
        WorkOrder.order_no == item.order_no.strip(),
        WorkOrder.is_deleted == False
    ).first()
    if exist:
        raise MESException(40001, f"工单号 [{item.order_no}] 已存在，请勿重复创建")

    wo = WorkOrder(
        **item.model_dump(),
        created_by=current_user.name
    )
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return success_response(data=WorkOrderOut.model_validate(wo).model_dump(), msg="生产工单创建成功")

@router.get("/{work_order_id}", summary="获取工单详情")
def get_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:view"))
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id, WorkOrder.is_deleted == False).first()
    if not wo:
        raise MESException(40002, "指定的生产工单不存在或已被删除")
    return success_response(data=WorkOrderOut.model_validate(wo).model_dump())

@router.post("/{work_order_id}/report", summary="车间工序扫码报工与工时提交")
def report_work_progress(
    work_order_id: int,
    report: WorkReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:report:create"))
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id, WorkOrder.is_deleted == False).first()
    if not wo:
        raise MESException(40002, "指定的生产工单不存在或已被删除")

    wr = WorkReport(
        work_order_id=wo.id,
        step_name=report.step_name,
        worker_id=report.worker_id or current_user.dingtalk_userid or str(current_user.id),
        worker_name=report.worker_name or current_user.name,
        report_qty=report.report_qty,
        scrap_qty=report.scrap_qty or 0.0,
        hours_spent=report.hours_spent or 0.0,
        notes=report.notes,
        created_by=current_user.name
    )
    db.add(wr)

    # 更新工单进度
    if report.step_name in STEPS_ORDER:
        idx = STEPS_ORDER.index(report.step_name)
        if idx + 1 < len(STEPS_ORDER):
            wo.current_step = STEPS_ORDER[idx + 1]
        else:
            wo.current_step = "完成出厂"
            wo.status = "COMPLETED"
            wo.completed_qty += report.report_qty

    wo.updated_by = current_user.name
    wo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(wr)
    return success_response(data=WorkReportOut.model_validate(wr).model_dump(), msg="工序报工成功")

@router.delete("/{work_order_id}", summary="软删除生产工单")
def delete_work_order(
    work_order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:delete"))
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id, WorkOrder.is_deleted == False).first()
    if not wo:
        raise MESException(40002, "指定的生产工单不存在或已被删除")
    wo.is_deleted = True
    wo.updated_by = current_user.name
    wo.updated_at = datetime.utcnow()
    db.commit()
    return success_response(data={"deleted_id": work_order_id}, msg="工单已成功软删除")
