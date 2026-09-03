from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import ItemRevisionOut, MaterialOut


class BOMItemBase(BaseModel):
    child_material_id: int
    child_revision_id: Optional[int] = None
    quantity: float = 1.0
    spare_qty: Optional[float] = 0.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    process_notes: Optional[str] = None
    is_substitute: Optional[bool] = False
    substitute_group: Optional[str] = None


class BOMItemCreate(BOMItemBase):
    pass


class BOMAddItemRequest(BaseModel):
    """添加子项请求，支持指定所属父装配节点 (可指定当前顶层整机或整机树下的任意子部件)"""
    parent_material_id: Optional[int] = None
    child_material_id: int
    child_revision_id: Optional[int] = None
    quantity: float = 1.0
    spare_qty: Optional[float] = 0.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    process_notes: Optional[str] = None



class BOMItemOut(BOMItemBase):
    id: int
    bom_id: int
    child_material: Optional[MaterialOut] = None
    child_revision: Optional[ItemRevisionOut] = None

    model_config = ConfigDict(from_attributes=True)


class BOMHeaderBase(BaseModel):
    bom_family_id: Optional[str] = None
    bom_code: Optional[str] = None
    material_id: int
    item_revision_id: Optional[int] = None
    bom_type: Optional[str] = "MBOM"  # EBOM, MBOM, PBOM, TYPICAL(典型结构BOM)
    version: Optional[str] = "V1.0"
    status: Optional[str] = "DRAFT"
    is_current_effective: Optional[bool] = False
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    change_order_no: Optional[str] = None
    flow_instance_id: Optional[int] = None
    notes: Optional[str] = None


class BOMApprovalRequest(BaseModel):
    """BOM 流程审批送审请求"""
    notes: Optional[str] = ""


class BOMHeaderCreate(BOMHeaderBase):
    items: List[BOMItemCreate] = []


class BOMHeaderUpdate(BaseModel):
    notes: Optional[str] = None
    bom_type: Optional[str] = None
    change_order_no: Optional[str] = None
    items: Optional[List[BOMItemCreate]] = None


class BOMReviseRequest(BaseModel):
    """BOM 升版派生请求"""
    new_version: str  # e.g. "V2.0", "V1.1"
    item_revision_id: Optional[int] = None
    change_order_no: Optional[str] = None
    notes: Optional[str] = None


class BOMReleaseRequest(BaseModel):
    """BOM 发布生效请求"""
    effective_from: Optional[datetime] = None
    effective_to: Optional[datetime] = None
    change_order_no: Optional[str] = None


class BOMCompareDiffItem(BaseModel):
    """BOM 版本差异明细"""
    child_material_id: int
    child_code: str
    child_name: str
    diff_type: str  # ADDED, REMOVED, MODIFIED, UNCHANGED
    old_quantity: Optional[float] = None
    new_quantity: Optional[float] = None
    old_position: Optional[str] = None
    new_position: Optional[str] = None
    old_revision: Optional[str] = None
    new_revision: Optional[str] = None
    unit: str = "件"


class BOMCompareResponse(BaseModel):
    """BOM 版本对比响应"""
    base_bom_id: int
    base_version: str
    target_bom_id: int
    target_version: str
    diff_items: List[BOMCompareDiffItem] = []


class BOMHeaderOut(BOMHeaderBase):
    id: int
    material: Optional[MaterialOut] = None
    item_revision: Optional[ItemRevisionOut] = None
    items: List[BOMItemOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)
