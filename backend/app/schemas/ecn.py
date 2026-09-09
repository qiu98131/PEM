from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.core.response import PageResult


class ECNAffectedItemBase(BaseModel):
    object_type: str  # MATERIAL, BOM, DOCUMENT
    object_id: int
    object_code: str
    object_name: str
    sort_order: Optional[int] = 1
    before_content: Optional[str] = None
    change_mark: Optional[str] = "——"
    change_places: Optional[str] = "1"
    after_content: Optional[str] = None
    change_item_reason: Optional[str] = "设计调整"
    disposition_req: Optional[str] = "用完为止"
    before_revision: Optional[str] = None
    before_revision_id: Optional[int] = None
    after_revision: Optional[str] = None
    after_revision_id: Optional[int] = None
    change_action: Optional[str] = "REVISE_UPGRADE"
    execution_status: Optional[str] = "PENDING"
    change_desc: Optional[str] = None


class ECNAffectedItemCreate(ECNAffectedItemBase):
    pass


class ECNAffectedItemUpdate(BaseModel):
    sort_order: Optional[int] = None
    before_content: Optional[str] = None
    change_mark: Optional[str] = None
    change_places: Optional[str] = None
    after_content: Optional[str] = None
    change_item_reason: Optional[str] = None
    disposition_req: Optional[str] = None
    after_revision: Optional[str] = None
    after_revision_id: Optional[int] = None
    change_action: Optional[str] = None
    execution_status: Optional[str] = None
    change_desc: Optional[str] = None


class ECNAffectedItemOut(ECNAffectedItemBase):
    id: int
    ecn_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class ECNBase(BaseModel):
    ecn_no: Optional[str] = None
    title: str
    change_type: Optional[str] = "DESIGN"
    change_reason: str
    urgency_level: Optional[str] = "NORMAL"
    notes: Optional[str] = None

    # 四川杰特现行纸质表单规范字段 (JT/QR（7.5）-J05)
    doc_form_no: Optional[str] = "JT/QR（7.5）-J05"
    initiator_dept: Optional[str] = "技术部"
    distribution_depts: Optional[str] = "质保部、物保部、生计部、总装、综合、金工、技术部、资料室"
    product_model: Optional[str] = None
    change_finish_time: Optional[datetime] = None
    craft_signer: Optional[str] = None
    quota_signer: Optional[str] = None
    standard_signer: Optional[str] = None
    audit_signer: Optional[str] = None
    approve_signer: Optional[str] = None
    flow_instance_id: Optional[int] = None


class ECNCreate(ECNBase):
    affected_items: List[ECNAffectedItemCreate] = []


class ECNUpdate(BaseModel):
    title: Optional[str] = None
    change_type: Optional[str] = None
    change_reason: Optional[str] = None
    urgency_level: Optional[str] = None
    notes: Optional[str] = None
    affected_items: Optional[List[ECNAffectedItemCreate]] = None


class ECNSubmitRequest(BaseModel):
    notes: Optional[str] = None


class ECNReviewRequest(BaseModel):
    approved: bool = True
    review_opinion: str


class ECNExecuteItemRequest(BaseModel):
    after_revision: Optional[str] = None
    after_revision_id: Optional[int] = None
    execution_status: Optional[str] = "COMPLETED"
    change_desc: Optional[str] = None


class ECNMakeEffectiveRequest(BaseModel):
    effective_time: Optional[datetime] = None
    notes: Optional[str] = None


class ECNBOMRedlineBase(BaseModel):
    action: str  # ADD, DELETE, MODIFY, REPLACE
    bom_id: int
    affected_item_id: int
    bom_item_id: Optional[int] = None
    child_material_id: int
    child_revision_id: Optional[int] = None
    replace_material_id: Optional[int] = None
    replace_revision_id: Optional[int] = None
    before_qty: Optional[float] = 0.0
    after_qty: Optional[float] = 0.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    process_notes: Optional[str] = None
    disposition_req: Optional[str] = "用完为止"


class ECNBOMRedlineCreate(ECNBOMRedlineBase):
    pass


class ECNBOMRedlineBatchSave(BaseModel):
    affected_item_id: int
    bom_id: int
    items: List[ECNBOMRedlineCreate]


class ECNBOMRedlineOut(ECNBOMRedlineBase):
    id: int
    ecn_id: int
    child_material_code: Optional[str] = None
    child_material_name: Optional[str] = None
    child_material_spec: Optional[str] = None
    replace_material_code: Optional[str] = None
    replace_material_name: Optional[str] = None
    replace_material_spec: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class ECNOut(ECNBase):
    id: int
    ecn_no: str
    status: str
    applicant_id: Optional[int] = None
    applicant_name: Optional[str] = None
    reviewer_id: Optional[int] = None
    reviewer_name: Optional[str] = None
    review_opinion: Optional[str] = None
    apply_time: Optional[datetime] = None
    review_time: Optional[datetime] = None
    effective_time: Optional[datetime] = None
    affected_items: List[ECNAffectedItemOut] = []
    redline_items: List[ECNBOMRedlineOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class CandidateObjectOut(BaseModel):
    object_type: str  # MATERIAL, BOM, DOCUMENT
    object_id: int
    object_code: str
    object_name: str
    current_revision: Optional[str] = None
    current_revision_id: Optional[int] = None
    lifecycle_state: Optional[str] = None
    spec: Optional[str] = None


class ECNPageResult(PageResult[ECNOut]):
    pass


# 阶段 2.2: 在制在途库存影响反查 Impact Analysis Schema
class ImpactWIPWorkOrder(BaseModel):
    work_order_id: int
    order_no: str
    project_id: Optional[int] = None
    project_no: Optional[str] = None
    project_name: Optional[str] = None
    plan_qty: float
    completed_qty: float
    wip_qty: float
    current_step: Optional[str] = "装配"
    manager_name: Optional[str] = None
    status: str


class ImpactMaterialSummary(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    spec: Optional[str] = None
    action: str  # DELETE, MODIFY, REPLACE, AFFECTED_PARENT
    change_role: str  # 被删除旧料, 被替换旧料, 用量调减料, 影响父项
    before_qty: float
    after_qty: float
    diff_qty: float
    stock_qty: float
    wip_qty: float
    on_order_qty: float
    recommend_disposition: str  # CUT_OFF, USE_UP, REWORK, SCRAP
    disposition_reason: str
    work_orders: List[ImpactWIPWorkOrder] = []


class ECNImpactAnalysisOut(BaseModel):
    ecn_id: int
    ecn_no: str
    total_affected_materials: int
    total_stock_qty: float
    total_wip_qty: float
    total_wip_orders: int
    has_critical_wip_risk: bool
    items: List[ImpactMaterialSummary] = []


class ECNApplyRedlineRequest(BaseModel):
    affected_item_id: Optional[int] = None
    target_revision: Optional[str] = None

