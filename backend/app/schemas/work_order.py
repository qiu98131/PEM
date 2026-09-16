from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import MaterialOut
from app.schemas.operation import OperationOut


class WorkReportCreate(BaseModel):
    operation_id: Optional[int] = None
    step_name: Optional[str] = None
    user_id: Optional[int] = None
    worker_id: Optional[str] = None
    dingtalk_userid: Optional[str] = None
    worker_name: Optional[str] = None
    report_qty: float = 1.0
    scrap_qty: Optional[float] = 0.0
    hours_spent: Optional[float] = 0.0
    notes: Optional[str] = None


class WorkReportOut(BaseModel):
    id: int
    work_order_id: int
    operation_id: Optional[int] = None
    step_name: str
    user_id: Optional[int] = None
    worker_id: Optional[str] = None
    dingtalk_userid: Optional[str] = None
    worker_name: str
    report_qty: float
    scrap_qty: float
    hours_spent: float
    notes: Optional[str] = None
    operation: Optional[OperationOut] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class WorkOrderBase(BaseModel):
    order_no: str
    project_id: Optional[int] = None
    material_id: int
    plan_qty: Optional[float] = 1.0
    operation_id: Optional[int] = None
    current_step: Optional[str] = "下料"
    manager_id: Optional[int] = None
    manager_name: Optional[str] = None
    dingtalk_manager_id: Optional[str] = None
    status: Optional[str] = "IN_PROGRESS"
    priority: Optional[str] = "NORMAL"
    due_time: Optional[datetime] = None
    job_no: Optional[str] = None
    doc_code: Optional[str] = None
    doc_revision: Optional[str] = None
    drawing_url: Optional[str] = None
    dist_id: Optional[int] = None


class WorkOrderCreate(WorkOrderBase):
    pass


class WorkOrderUpdate(BaseModel):
    operation_id: Optional[int] = None
    current_step: Optional[str] = None
    manager_id: Optional[int] = None
    manager_name: Optional[str] = None
    status: Optional[str] = None
    priority: Optional[str] = None
    due_time: Optional[datetime] = None
    job_no: Optional[str] = None
    doc_code: Optional[str] = None
    doc_revision: Optional[str] = None
    drawing_url: Optional[str] = None
    dist_id: Optional[int] = None


class WorkOrderOut(WorkOrderBase):
    id: int
    completed_qty: float
    scrap_qty: float
    start_time: datetime
    material: Optional[MaterialOut] = None
    operation: Optional[OperationOut] = None
    reports: List[WorkReportOut] = []

    model_config = ConfigDict(from_attributes=True)
