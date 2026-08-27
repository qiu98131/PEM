from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.schemas.material import MaterialOut


class WorkReportCreate(BaseModel):
    step_name: str
    worker_id: Optional[str] = None
    worker_name: str
    report_qty: float = 1.0
    scrap_qty: Optional[float] = 0.0
    hours_spent: Optional[float] = 0.0
    notes: Optional[str] = None

class WorkReportOut(WorkReportCreate):
    id: int
    work_order_id: int
    created_at: datetime
    class Config:
        from_attributes = True

class WorkOrderBase(BaseModel):
    order_no: str
    project_id: Optional[int] = None
    material_id: int
    plan_qty: Optional[float] = 1.0
    current_step: Optional[str] = "下料"
    status: Optional[str] = "IN_PROGRESS"
    priority: Optional[str] = "NORMAL"
    due_time: Optional[datetime] = None

class WorkOrderCreate(WorkOrderBase):
    pass

class WorkOrderOut(WorkOrderBase):
    id: int
    completed_qty: float
    scrap_qty: float
    start_time: datetime
    material: Optional[MaterialOut] = None
    reports: List[WorkReportOut] = []
    class Config:
        from_attributes = True
