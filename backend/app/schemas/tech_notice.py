from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


# ================= 采购明细行 Item Schemas =================
class TechNoticeItemBase(BaseModel):
    item_no: int = 1
    item_code: str
    item_name: str
    spec: Optional[str] = None
    qty: float = 1.0
    unit: str = "台"
    is_long_lead: bool = True
    lead_time_days: Optional[int] = 30
    required_date: Optional[date] = None
    suggested_supplier: Optional[str] = None
    technical_requirement: Optional[str] = None
    item_material_id: Optional[int] = None
    status: Optional[str] = "PENDING"
    purchase_order_no: Optional[str] = None


class TechNoticeItemCreate(TechNoticeItemBase):
    pass


class TechNoticeItemUpdate(BaseModel):
    item_no: Optional[int] = None
    item_code: Optional[str] = None
    item_name: Optional[str] = None
    spec: Optional[str] = None
    qty: Optional[float] = None
    unit: Optional[str] = None
    is_long_lead: Optional[bool] = None
    lead_time_days: Optional[int] = None
    required_date: Optional[date] = None
    suggested_supplier: Optional[str] = None
    technical_requirement: Optional[str] = None
    item_material_id: Optional[int] = None
    status: Optional[str] = None
    purchase_order_no: Optional[str] = None


class TechNoticeItemOut(TechNoticeItemBase):
    id: int
    notice_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= 技术通知单 Header Schemas =================
class TechNoticeBase(BaseModel):
    job_no: str
    order_id: Optional[int] = None
    project_id: Optional[int] = None
    dept_type: str = "MECH"  # MECH(机械设计) 或 AUTO(自动化控制)
    dept_name: Optional[str] = "技术部"
    designer_id: Optional[int] = None
    designer_name: Optional[str] = None
    title: str
    notice_type: str = "LONG_LEAD"  # LONG_LEAD, DESIGN_CHANGE, SPECIAL_CRAFT
    urgency_level: str = "NORMAL"   # NORMAL, URGENT, TOP_URGENT
    description: Optional[str] = None
    attachments: Optional[List[Any]] = []


class TechNoticeCreate(TechNoticeBase):
    items: List[TechNoticeItemCreate] = []


class TechNoticeUpdate(BaseModel):
    title: Optional[str] = None
    dept_type: Optional[str] = None
    dept_name: Optional[str] = None
    designer_id: Optional[int] = None
    designer_name: Optional[str] = None
    notice_type: Optional[str] = None
    urgency_level: Optional[str] = None
    description: Optional[str] = None
    attachments: Optional[List[Any]] = None
    items: Optional[List[TechNoticeItemCreate]] = None


class TechNoticeListOut(BaseModel):
    id: int
    notice_no: str
    job_no: str
    order_id: Optional[int] = None
    project_id: Optional[int] = None
    dept_type: str
    dept_name: str
    designer_id: Optional[int] = None
    designer_name: Optional[str] = None
    title: str
    notice_type: str
    seq_no: int
    status: str
    urgency_level: str
    item_count: int = 0
    dingtalk_todo_id: Optional[str] = None
    purchase_dingtalk_todo_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TechNoticeOut(TechNoticeBase):
    id: int
    notice_no: str
    seq_no: int
    status: str
    approver_id: Optional[int] = None
    approver_name: Optional[str] = None
    approval_time: Optional[datetime] = None
    approval_comment: Optional[str] = None
    dingtalk_todo_id: Optional[str] = None
    purchase_dingtalk_todo_id: Optional[str] = None
    items: List[TechNoticeItemOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class TechNoticeReviewRequest(BaseModel):
    action: str  # PASS 或 REJECT
    comment: Optional[str] = None


class TechNoticeNextNoOut(BaseModel):
    job_no: str
    dept_type: str
    next_seq: int
    next_notice_no: str
