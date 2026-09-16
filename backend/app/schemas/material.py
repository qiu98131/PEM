from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, ConfigDict

from app.core.response import PageResult
from app.schemas.document import DocumentOut, DocumentRevisionOut


class ItemRevisionBase(BaseModel):
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    cost_price: Optional[float] = 0.0
    safety_stock: Optional[float] = 0.0
    stock_qty: Optional[float] = 0.0
    weight: Optional[float] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_current: Optional[bool] = False
    is_wear_part: Optional[bool] = False
    rated_lifespan_hours: Optional[float] = 0.0
    failure_mode: Optional[str] = None
    maintenance_guide: Optional[str] = None
    # ERP 三期物料计划参数
    purch_lead_time_days: Optional[int] = 7
    prod_lead_time_days: Optional[int] = 3
    moq: Optional[float] = 1.0
    lot_increment: Optional[float] = 1.0
    loss_rate: Optional[float] = 0.0
    is_common: Optional[bool] = False


class ItemRevisionCreate(ItemRevisionBase):
    pass


class ItemRevisionUpdate(BaseModel):
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    cost_price: Optional[float] = None
    safety_stock: Optional[float] = None
    stock_qty: Optional[float] = None
    weight: Optional[float] = None
    change_order_no: Optional[str] = None
    supplier_id: Optional[int] = None
    notes: Optional[str] = None
    is_wear_part: Optional[bool] = None
    rated_lifespan_hours: Optional[float] = None
    failure_mode: Optional[str] = None
    maintenance_guide: Optional[str] = None
    purch_lead_time_days: Optional[int] = None
    prod_lead_time_days: Optional[int] = None
    moq: Optional[float] = None
    lot_increment: Optional[float] = None
    loss_rate: Optional[float] = None
    is_common: Optional[bool] = None


class ItemRevisionOut(ItemRevisionBase):
    id: int
    item_id: int
    document: Optional[DocumentOut] = None
    doc_revision: Optional[DocumentRevisionOut] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class MaterialBase(BaseModel):
    code: str
    norm_code: Optional[str] = None
    sort_code: Optional[int] = 100
    name: str
    category: Optional[str] = "LJ"
    unit: Optional[str] = "件"
    status: Optional[int] = 1
    notes: Optional[str] = None


class MaterialCreate(MaterialBase):
    # 初始工程版本属性 (自动创建首版 Revision A)
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    cost_price: Optional[float] = 0.0
    safety_stock: Optional[float] = 0.0
    stock_qty: Optional[float] = 0.0
    weight: Optional[float] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    is_wear_part: Optional[bool] = False
    rated_lifespan_hours: Optional[float] = 0.0
    failure_mode: Optional[str] = None
    maintenance_guide: Optional[str] = None


class MaterialUpdate(BaseModel):
    name: Optional[str] = None
    norm_code: Optional[str] = None
    sort_code: Optional[int] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None
    # 当前草稿版本的属性更新 (已发布版本将由服务层拦截并拒绝)
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    cost_price: Optional[float] = None
    safety_stock: Optional[float] = None
    stock_qty: Optional[float] = None
    weight: Optional[float] = None
    change_order_no: Optional[str] = None
    is_wear_part: Optional[bool] = None
    rated_lifespan_hours: Optional[float] = None
    failure_mode: Optional[str] = None
    maintenance_guide: Optional[str] = None


class MaterialReviseRequest(BaseModel):
    """物料改版派生请求 (Revise Request)"""
    new_revision: str  # e.g. "B", "C", "V2.0"
    change_order_no: Optional[str] = None  # ECO-2026-001
    notes: Optional[str] = None  # 改版说明
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    cost_price: Optional[float] = None
    is_wear_part: Optional[bool] = None


class MaterialReleaseRequest(BaseModel):
    """物料版本发布请求"""
    effective_date: Optional[datetime] = None
    change_order_no: Optional[str] = None


class MaterialOut(MaterialBase):
    id: int
    current_revision_id: Optional[int] = None
    current_revision: Optional[ItemRevisionOut] = None
    document_id: Optional[int] = None
    doc_revision_id: Optional[int] = None
    document: Optional[DocumentOut] = None
    # 扁平兼容字段
    spec: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    cost_price: Optional[float] = 0.0
    standard_cost: Optional[float] = 0.0
    safety_stock: Optional[float] = 0.0
    stock_qty: Optional[float] = 0.0
    weight: Optional[float] = None
    revision: Optional[str] = "A"
    version: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    is_wear_part: Optional[bool] = False
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class MaterialPageResult(PageResult[MaterialOut]):
    pass


class MaterialCodeValidateRequest(BaseModel):
    code: str
    category: str
    item_id: Optional[int] = None


class MaterialCodeValidateResponse(BaseModel):
    is_valid: bool
    msg: str
    norm_code: str
    meta: Optional[Dict[str, Any]] = None


class StandardCodeFormatRequest(BaseModel):
    standard_no: str
    spec: str
    grade_or_material: str


class WhereUsedItemOut(BaseModel):
    """BOM使用清单反查行 (Where-Used)"""
    bom_id: int
    bom_code: str
    bom_family_id: str
    parent_material_id: int
    parent_code: str
    parent_name: str
    parent_category: str
    parent_revision: str
    position_no: Optional[str] = None
    quantity: float
    spare_qty: float
    unit: str
    process_notes: Optional[str] = None
    is_substitute: bool


class MaterialPlanningParamsUpdate(BaseModel):
    """物料计划参数批量或单项维护"""
    purch_lead_time_days: Optional[int] = None
    prod_lead_time_days: Optional[int] = None
    moq: Optional[float] = None
    lot_increment: Optional[float] = None
    loss_rate: Optional[float] = None
    is_common: Optional[bool] = None


class PlanningReadinessCategoryStat(BaseModel):
    """按物料分类统计的计划参数齐套情况"""
    category: str
    category_name: str
    total_count: int
    ready_count: int
    readiness_rate: float  # 百分比 0.0 ~ 100.0


class PlanningReadinessIssueItem(BaseModel):
    """缺参阻断物料明细清单 (影响 MRP 运算)"""
    material_id: int
    material_code: str
    material_name: str
    category: str
    revision: str
    missing_params: list[str]


class PlanningReadinessDashboardOut(BaseModel):
    """物料计划参数齐套度看板全量输出"""
    total_materials: int
    ready_materials: int
    overall_readiness_rate: float
    target_rate: float = 80.0
    is_gate_m1_ready: bool
    category_stats: list[PlanningReadinessCategoryStat]
    blocked_items: list[PlanningReadinessIssueItem]
