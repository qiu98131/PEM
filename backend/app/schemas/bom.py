from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import ItemRevisionOut, MaterialOut


class BOMItemBase(BaseModel):
    child_material_id: int
    child_revision_id: Optional[int] = None
    source_bom_item_id: Optional[int] = None
    item_category: Optional[str] = "STANDARD"  # STANDARD, AUXILIARY, TOOLING, VIRTUAL
    quantity: float = 1.0
    spare_qty: Optional[float] = 0.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    process_notes: Optional[str] = None
    is_substitute: Optional[bool] = False
    substitute_group: Optional[str] = None
    is_wear_part: Optional[bool] = False


class BOMItemCreate(BOMItemBase):
    pass


class BOMAddItemRequest(BaseModel):
    """添加子项请求，支持指定所属父装配节点 (可指定当前顶层整机或整机树下的任意子部件)"""
    parent_material_id: Optional[int] = None
    child_material_id: int
    child_revision_id: Optional[int] = None
    source_bom_item_id: Optional[int] = None
    item_category: Optional[str] = "STANDARD"
    quantity: float = 1.0
    spare_qty: Optional[float] = 0.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    process_notes: Optional[str] = None
    is_substitute: Optional[bool] = False
    substitute_group: Optional[str] = None
    is_wear_part: Optional[bool] = False


class BOMItemUpdateRequest(BaseModel):
    """更新子项请求，支持通过bom_item_id或(parent_material_id, child_material_id)定位子项"""
    bom_item_id: Optional[int] = None
    parent_material_id: Optional[int] = None
    child_material_id: int
    quantity: Optional[float] = None
    spare_qty: Optional[float] = None
    unit: Optional[str] = None
    position_no: Optional[str] = None
    process_notes: Optional[str] = None
    is_substitute: Optional[bool] = None
    substitute_group: Optional[str] = None
    is_wear_part: Optional[bool] = None


class SuperBOMRuleBase(BaseModel):
    rule_type: Optional[str] = "INCLUDE"  # INCLUDE, EXCLUDE
    rule_expression: str  # e.g. "PRESSURE == '70MPA' and POWER == 'DIESEL'"
    mutex_group: Optional[str] = None
    description: Optional[str] = None


class SuperBOMRuleCreate(SuperBOMRuleBase):
    bom_item_id: int


class SuperBOMRuleUpdate(BaseModel):
    rule_type: Optional[str] = None
    rule_expression: Optional[str] = None
    mutex_group: Optional[str] = None
    description: Optional[str] = None


class SuperBOMRuleOut(SuperBOMRuleBase):
    id: int
    bom_item_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class BOMItemOut(BOMItemBase):
    id: int
    bom_id: int
    child_material: Optional[MaterialOut] = None
    child_revision: Optional[ItemRevisionOut] = None
    super_rules: List[SuperBOMRuleOut] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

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
    source_bom_id: Optional[int] = None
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


class BOMDeriveMBOMRequest(BaseModel):
    """EBOM 派生转化制造装配 MBOM 请求"""
    new_version: Optional[str] = "V1.0"
    notes: Optional[str] = None
    copy_children_mode: Optional[str] = "DIRECT"  # DIRECT (直接下级), RECURSIVE (整树递归)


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


class BOMAlignmentDiffItem(BaseModel):
    """西门子四色对齐比对行"""
    material_id: int
    code: str
    name: str
    category: Optional[str] = None
    item_category: str = "STANDARD"  # STANDARD, AUXILIARY, TOOLING, VIRTUAL
    alignment_status: str  # ALIGNED, QTY_MISMATCH, MISSING_IN_MBOM, MBOM_ONLY
    ebom_quantity: Optional[float] = None
    mbom_quantity: Optional[float] = None
    unit: str = "件"
    ebom_position: Optional[str] = None
    mbom_position: Optional[str] = None
    ebom_revision: Optional[str] = None
    mbom_revision: Optional[str] = None
    notes: Optional[str] = None


class BOMAlignmentResult(BaseModel):
    """EBOM vs MBOM 结构对齐全景比对结果"""
    ebom_id: int
    ebom_code: str
    ebom_version: str
    mbom_id: int
    mbom_code: str
    mbom_version: str
    alignment_rate: float  # 对齐度百分比 (0 - 100)
    summary: dict  # {"total": n, "aligned": n, "mismatch": n, "missing": n, "auxiliary": n}
    items: List[BOMAlignmentDiffItem] = []


class SBOMSpareItem(BaseModel):
    """SBOM 服务备件视界行"""
    material_id: int
    code: str
    name: str
    category: str
    spec: Optional[str] = None
    material_type: Optional[str] = None
    assembly_qty: float
    spare_qty: float
    unit: str = "件"
    is_substitute: bool = False
    substitute_group: Optional[str] = None
    positions_summary: Optional[str] = None
    has_drawing: bool = False
    is_wear_part: bool = False


class SBOMViewResult(BaseModel):
    """SBOM 售后备件清单视界响应"""
    bom_id: int
    bom_code: str
    material_id: int
    material_code: str
    material_name: str
    version: str
    total_spares_count: int
    total_spare_qty_sum: float
    items: List[SBOMSpareItem] = []


class BOMHeaderOut(BOMHeaderBase):
    id: int
    material: Optional[MaterialOut] = None
    item_revision: Optional[ItemRevisionOut] = None
    source_bom_code: Optional[str] = None
    items: List[BOMItemOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class VariantOptionBase(BaseModel):
    option_code: str
    option_name: str
    spec_value: Optional[str] = None
    cost_factor: Optional[float] = 1.0
    sort_order: Optional[float] = 0.0
    description: Optional[str] = None


class VariantOptionCreate(VariantOptionBase):
    feature_id: Optional[int] = None


class VariantOptionUpdate(BaseModel):
    option_name: Optional[str] = None
    spec_value: Optional[str] = None
    cost_factor: Optional[float] = None
    sort_order: Optional[float] = None
    description: Optional[str] = None


class VariantOptionOut(VariantOptionBase):
    id: int
    feature_id: int
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class VariantFeatureBase(BaseModel):
    feature_code: str
    feature_name: str
    data_type: Optional[str] = "STRING"  # STRING, NUMBER, BOOLEAN
    is_required: Optional[bool] = True
    sort_order: Optional[float] = 0.0
    description: Optional[str] = None


class VariantFeatureCreate(VariantFeatureBase):
    options: Optional[List[VariantOptionBase]] = []


class VariantFeatureUpdate(BaseModel):
    feature_name: Optional[str] = None
    data_type: Optional[str] = None
    is_required: Optional[bool] = None
    sort_order: Optional[float] = None
    description: Optional[str] = None


class VariantFeatureOut(VariantFeatureBase):
    id: int
    options: List[VariantOptionOut] = []
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class SuperBOMConfigureRequest(BaseModel):
    """超级 BOM 特征参数选配派生请求"""
    selected_features: Dict[str, Any]  # 例如 {"PRESSURE": "70MPA", "POWER": "DIESEL", "CHASSIS": "SKID"}
    target_bom_type: Optional[str] = "MBOM"  # 派生目标 BOM 类型: MBOM, EBOM
    target_version: Optional[str] = "V1.0"
    target_material_code: Optional[str] = None  # 派生专属整机物料编码，若为空则由系统自动派生
    target_material_name: Optional[str] = None  # 派生专属整机物料名称
    notes: Optional[str] = None
    preview_only: Optional[bool] = False  # 仅做裁减规则预览试算，不落库


class SuperBOMPreviewItem(BaseModel):
    """超级 BOM 规则裁减比对单行"""
    bom_item_id: int
    child_material_id: int
    child_code: str
    child_name: str
    spec: Optional[str] = None
    quantity: float
    unit: str
    position_no: Optional[str] = None
    is_matched: bool  # 是否符合选配条件
    rule_type: Optional[str] = None  # INCLUDE, EXCLUDE
    rule_expression: Optional[str] = None
    mutex_group: Optional[str] = None
    reason: Optional[str] = None  # 裁减或保留原因解释


class SuperBOMConfigureOut(BaseModel):
    """超级 BOM 选配试算/派生产出响应"""
    is_preview: bool
    source_bom_id: int
    source_bom_code: str
    selected_features: Dict[str, Any]
    total_source_items: int
    matched_count: int
    excluded_count: int
    items: List[SuperBOMPreviewItem] = []
    derived_bom_id: Optional[int] = None
    derived_bom_code: Optional[str] = None
    derived_material_id: Optional[int] = None
    derived_material_code: Optional[str] = None


class BOMReverseImportItem(BaseModel):
    """装配清单逆向导入明细项 (由 CAD 或 Excel 提取解析)"""
    level: int = 1  # 装配层级，1 为一级子件，2 为二级组件...
    parent_code: Optional[str] = None  # 所属父级部件编码
    item_code: str
    item_name: str
    spec: Optional[str] = None
    quantity: float = 1.0
    unit: Optional[str] = "件"
    item_category: Optional[str] = "STANDARD"  # STANDARD, AUXILIARY, TOOLING, VIRTUAL
    position_no: Optional[str] = None
    process_notes: Optional[str] = None


class BOMReverseImportPreviewRow(BaseModel):
    """装配清单逆向导入预览比对行"""
    level: int
    parent_code: Optional[str] = None
    item_code: str
    item_name: str
    spec: Optional[str] = None
    quantity: float
    unit: str
    item_category: str
    position_no: Optional[str] = None
    matched_material_id: Optional[int] = None
    is_existing: bool  # 系统中是否已存在该物料
    status: str  # "EXISTING" (已匹配已有物料), "NEW_PLACEHOLDER" (待自动创建占位物料)
    message: Optional[str] = None


class BOMReverseImportRequest(BaseModel):
    """装配清单逆向导入请求"""
    parent_material_id: Optional[int] = None  # 若指定已有顶层装配整机
    top_assembly_code: Optional[str] = None  # 若需要新生成顶层装配整机
    top_assembly_name: Optional[str] = None
    bom_type: Optional[str] = "EBOM"  # 逆向导入的目标 BOM 类型 (默认设计 EBOM)
    version: Optional[str] = "V1.0"
    items: List[BOMReverseImportItem]


class BOMReverseImportPreviewOut(BaseModel):
    """逆向导入预览试算响应"""
    total_items: int
    existing_count: int
    new_placeholder_count: int
    rows: List[BOMReverseImportPreviewRow] = []


class BOMReverseImportConfirmOut(BaseModel):
    """逆向导入确认建账响应"""
    bom_id: int
    bom_code: str
    material_id: int
    material_code: str
    material_name: str
    items_count: int
    new_materials_created: int

