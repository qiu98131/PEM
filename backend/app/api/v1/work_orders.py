from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_any_permission, require_permission
from app.core.exceptions import MESException
from app.core.response import success_response
from app.models.user import User
from app.models.work_order import Operation, WorkOrder, WorkReport
from app.schemas.operation import (
    OperationCreate,
    OperationOptionOut,
    OperationOut,
    OperationUpdate,
)
from app.schemas.work_order import (
    WorkOrderCreate,
    WorkOrderOut,
    WorkOrderUpdate,
    WorkReportCreate,
    WorkReportOut,
)

router = APIRouter(prefix="/work-orders", tags=["生产工单与工序报工(MES)"])


# ================== 1. 标准工序/工艺工步主数据 (Operation Master) ==================
@router.get("/operations", summary="获取标准工序主数据列表")
def list_operations(
    keyword: Optional[str] = None,
    work_center: Optional[str] = None,
    status: Optional[int] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("mes:order:view", "plm:routing:view"))
):
    query = db.query(Operation).filter(Operation.is_deleted == False)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter((Operation.op_code.ilike(kw)) | (Operation.op_name.ilike(kw)))
    if work_center:
        query = query.filter(Operation.work_center == work_center)
    if status is not None:
        query = query.filter(Operation.status == status)

    total = query.count()
    items = query.order_by(Operation.sort_order.asc(), Operation.id.asc()).offset((page - 1) * size).limit(size).all()
    return success_response(data={
        "items": [OperationOut.model_validate(op).model_dump() for op in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/operations/options", summary="获取标准工序下拉选项")
def get_operation_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("mes:order:view", "plm:routing:view"))
):
    ops = db.query(Operation).filter(Operation.is_deleted == False, Operation.status == 1).order_by(Operation.sort_order.asc()).all()
    return success_response(data=[
        OperationOptionOut(
            id=op.id,
            op_code=op.op_code,
            op_name=op.op_name,
            work_center=op.work_center,
            standard_hours=op.standard_hours,
            is_quality_check_point=op.is_quality_check_point
        ).model_dump() for op in ops
    ])


@router.post("/operations", summary="新建标准工序主档")
def create_operation(
    op_in: OperationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("mes:order:create", "plm:routing:edit"))
):
    exists = db.query(Operation).filter(Operation.op_code == op_in.op_code.strip(), Operation.is_deleted == False).first()
    if exists:
        raise MESException(40003, f"工序编码 [{op_in.op_code}] 已存在")

    op = Operation(
        op_code=op_in.op_code.strip(),
        op_name=op_in.op_name.strip(),
        work_center=op_in.work_center,
        standard_hours=op_in.standard_hours or 1.0,
        is_quality_check_point=op_in.is_quality_check_point or False,
        sort_order=op_in.sort_order or 1,
        status=op_in.status if op_in.status is not None else 1,
        notes=op_in.notes,
        created_by=current_user.name
    )
    db.add(op)
    db.commit()
    db.refresh(op)
    return success_response(data=OperationOut.model_validate(op).model_dump(), msg="标准工序创建成功")


@router.put("/operations/{op_id}", summary="更新标准工序主档")
def update_operation(
    op_id: int,
    op_in: OperationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("mes:order:create", "plm:routing:edit"))
):
    op = db.query(Operation).filter(Operation.id == op_id, Operation.is_deleted == False).first()
    if not op:
        raise MESException(40003, "指定的工序不存在")

    if op_in.op_name is not None:
        op.op_name = op_in.op_name.strip()
    if op_in.work_center is not None:
        op.work_center = op_in.work_center
    if op_in.standard_hours is not None:
        op.standard_hours = op_in.standard_hours
    if op_in.is_quality_check_point is not None:
        op.is_quality_check_point = op_in.is_quality_check_point
    if op_in.sort_order is not None:
        op.sort_order = op_in.sort_order
    if op_in.status is not None:
        op.status = op_in.status
    if op_in.notes is not None:
        op.notes = op_in.notes
    op.updated_by = current_user.name

    db.commit()
    db.refresh(op)
    return success_response(data=OperationOut.model_validate(op).model_dump(), msg="工序主档更新成功")


@router.delete("/operations/{op_id}", summary="删除标准工序")
def delete_operation(
    op_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("mes:order:create", "plm:routing:edit"))
):
    op = db.query(Operation).filter(Operation.id == op_id, Operation.is_deleted == False).first()
    if not op:
        raise MESException(40003, "指定的工序不存在")
    op.is_deleted = True
    op.updated_by = current_user.name
    db.commit()
    return success_response(msg="工序已软删除")


# ================== 2. 工单管理 (Work Order) ==================
@router.get("", summary="获取生产工单列表")
def list_work_orders(
    status: Optional[str] = None,
    job_no: Optional[str] = None,
    keyword: Optional[str] = None,
    operation_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:view"))
):
    query = db.query(WorkOrder).filter(WorkOrder.is_deleted == False)
    if status:
        query = query.filter(WorkOrder.status == status)
    if job_no:
        query = query.filter(WorkOrder.job_no == job_no.strip().upper())
    if operation_id:
        query = query.filter(WorkOrder.operation_id == operation_id)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (WorkOrder.order_no.ilike(kw))
            | (WorkOrder.current_step.ilike(kw))
            | (WorkOrder.manager_name.ilike(kw))
            | (WorkOrder.doc_code.ilike(kw))
            | (WorkOrder.job_no.ilike(kw))
        )

    total = query.count()
    items = query.order_by(WorkOrder.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [WorkOrderOut.model_validate(wo).model_dump() for wo in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.post("", summary="创建生产工单 (支持标准工序与负责人关联)")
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

    step_name = item.current_step or "下料"
    op_id = item.operation_id
    if op_id:
        op = db.query(Operation).filter(Operation.id == op_id, Operation.is_deleted == False).first()
        if op:
            step_name = op.op_name
    else:
        # 尝试通过 step_name 模糊匹配标准工序
        op = db.query(Operation).filter(Operation.op_name.ilike(f"%{step_name}%"), Operation.is_deleted == False).first()
        if op:
            op_id = op.id

    mgr_name = item.manager_name
    mgr_ding = item.dingtalk_manager_id
    if item.manager_id:
        mgr_user = db.query(User).filter(User.id == item.manager_id, User.is_deleted == False).first()
        if mgr_user:
            mgr_name = mgr_user.name
            mgr_ding = mgr_user.dingtalk_userid

    wo = WorkOrder(
        order_no=item.order_no.strip(),
        project_id=item.project_id,
        material_id=item.material_id,
        plan_qty=item.plan_qty or 1.0,
        operation_id=op_id,
        current_step=step_name,
        manager_id=item.manager_id,
        manager_name=mgr_name or current_user.name,
        dingtalk_manager_id=mgr_ding,
        status=item.status or "IN_PROGRESS",
        priority=item.priority or "NORMAL",
        due_time=item.due_time,
        job_no=item.job_no.strip().upper() if item.job_no else None,
        doc_code=item.doc_code.strip() if item.doc_code else None,
        doc_revision=item.doc_revision,
        drawing_url=item.drawing_url,
        dist_id=item.dist_id,
        created_by=current_user.name
    )
    db.add(wo)
    db.commit()
    db.refresh(wo)
    return success_response(data=WorkOrderOut.model_validate(wo).model_dump(), msg="生产工单创建成功")


@router.put("/{work_order_id}", summary="更新生产工单")
def update_work_order(
    work_order_id: int,
    item: WorkOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:create"))
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id, WorkOrder.is_deleted == False).first()
    if not wo:
        raise MESException(40002, "指定的生产工单不存在或已被删除")

    if item.operation_id is not None:
        wo.operation_id = item.operation_id
        op = db.query(Operation).filter(Operation.id == item.operation_id, Operation.is_deleted == False).first()
        if op:
            wo.current_step = op.op_name
    elif item.current_step is not None:
        wo.current_step = item.current_step

    if item.manager_id is not None:
        wo.manager_id = item.manager_id
        mgr_user = db.query(User).filter(User.id == item.manager_id, User.is_deleted == False).first()
        if mgr_user:
            wo.manager_name = mgr_user.name
            wo.dingtalk_manager_id = mgr_user.dingtalk_userid
    elif item.manager_name is not None:
        wo.manager_name = item.manager_name

    if item.status is not None:
        wo.status = item.status
    if item.priority is not None:
        wo.priority = item.priority
    if item.due_time is not None:
        wo.due_time = item.due_time

    if item.job_no is not None:
        wo.job_no = item.job_no.strip().upper() if item.job_no else None
    if item.doc_code is not None:
        wo.doc_code = item.doc_code.strip() if item.doc_code else None
    if item.doc_revision is not None:
        wo.doc_revision = item.doc_revision
    if item.drawing_url is not None:
        wo.drawing_url = item.drawing_url
    if item.dist_id is not None:
        wo.dist_id = item.dist_id

    wo.updated_by = current_user.name
    wo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(wo)
    return success_response(data=WorkOrderOut.model_validate(wo).model_dump(), msg="工单更新成功")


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


# ================== 3. 扫码报工 (Work Reporting with Dual-Storage) ==================
@router.post("/{work_order_id}/report", summary="车间工序扫码报工与工时提交 (姓名 + user_id / 钉钉ID 双存)")
def report_work_progress(
    work_order_id: int,
    report: WorkReportCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:report:create"))
):
    wo = db.query(WorkOrder).filter(WorkOrder.id == work_order_id, WorkOrder.is_deleted == False).first()
    if not wo:
        raise MESException(40002, "指定的生产工单不存在或已被删除")

    # 规范工序解析
    op_id = report.operation_id
    step_name = report.step_name
    if op_id:
        op = db.query(Operation).filter(Operation.id == op_id, Operation.is_deleted == False).first()
        if op:
            step_name = op.op_name
    elif step_name:
        op = db.query(Operation).filter(Operation.op_name == step_name.strip(), Operation.is_deleted == False).first()
        if op:
            op_id = op.id
    else:
        step_name = wo.current_step

    # 人员身份双存注入
    user_id = report.user_id or current_user.id
    worker_name = report.worker_name or current_user.name
    dingtalk_userid = report.dingtalk_userid or current_user.dingtalk_userid
    worker_id = report.worker_id or current_user.username

    wr = WorkReport(
        work_order_id=wo.id,
        operation_id=op_id,
        step_name=step_name,
        user_id=user_id,
        worker_id=worker_id,
        dingtalk_userid=dingtalk_userid,
        worker_name=worker_name,
        report_qty=report.report_qty,
        scrap_qty=report.scrap_qty or 0.0,
        hours_spent=report.hours_spent or 0.0,
        notes=report.notes,
        created_by=current_user.name
    )
    db.add(wr)

    # 自动推进工单工序
    all_ops = db.query(Operation).filter(Operation.is_deleted == False, Operation.status == 1).order_by(Operation.sort_order.asc()).all()
    if all_ops and op_id:
        current_idx = next((i for i, o in enumerate(all_ops) if o.id == op_id), -1)
        if current_idx != -1 and current_idx + 1 < len(all_ops):
            next_op = all_ops[current_idx + 1]
            wo.operation_id = next_op.id
            wo.current_step = next_op.op_name
        elif current_idx == len(all_ops) - 1:
            wo.current_step = "完工质检验收"
            wo.status = "COMPLETED"
            wo.completed_qty += report.report_qty

    wo.updated_by = current_user.name
    wo.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(wr)
    return success_response(data=WorkReportOut.model_validate(wr).model_dump(), msg="工序报工记录成功，工单已自动推进！")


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
