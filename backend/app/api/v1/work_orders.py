from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.work_order import WorkOrder, WorkReport
from app.schemas.work_order import WorkOrderCreate, WorkOrderOut, WorkReportCreate, WorkReportOut

router = APIRouter(prefix="/work-orders", tags=["生产工单与报工(MES)"])

STEPS_ORDER = ["下料", "CNC机加", "焊接前处理", "机械总装", "PLC/电气接线", "组态联调", "打压测试", "包装出厂"]

@router.get("/", response_model=List[WorkOrderOut])
def list_work_orders(status: Optional[str] = None, db: Session = Depends(get_db)):
    q = db.query(WorkOrder)
    if status:
        q = q.filter(WorkOrder.status == status)
    return q.order_by(WorkOrder.created_at.desc()).all()

@router.post("/", response_model=WorkOrderOut)
def create_work_order(item: WorkOrderCreate, db: Session = Depends(get_db)):
    exist = db.query(WorkOrder).filter(WorkOrder.order_no == item.order_no).first()
    if exist:
        raise HTTPException(status_code=400, detail="工单号已存在")
    wo = WorkOrder(**item.model_dump())
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return wo

@router.post("/{work_order_id}/report", response_model=WorkReportOut)
def report_work_progress(work_order_id: int, report: WorkReportCreate, db: Session = Depends(get_db)):
    """车间工序扫码报工与工时提交"""
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id).first()
    if not wo:
        raise HTTPException(status_code=404, detail="工单未找到")

    wr = WorkReport(
        work_order_id=wo.id,
        step_name=report.step_name,
        worker_id=report.worker_id,
        worker_name=report.worker_name,
        report_qty=report.report_qty,
        scrap_qty=report.scrap_qty or 0.0,
        hours_spent=report.hours_spent or 0.0,
        notes=report.notes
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

    db.commit()
    db.refresh(wr)
    return wr
