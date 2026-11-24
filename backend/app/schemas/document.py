from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, field_validator

from app.core.response import PageResult


class DocumentRevisionBase(BaseModel):
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    drawing_stage: Optional[str] = "STANDARD"
    temp_status: Optional[str] = "ACTIVE"
    project_no: Optional[str] = None
    customer_name: Optional[str] = None
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = 0
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = "CAXA"
    cad_drawing_type: Optional[str] = "PART_DRAWING"
    preview_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_current: Optional[bool] = False
    is_locked: Optional[bool] = False
    locked_by: Optional[str] = None
    locked_at: Optional[datetime] = None
    companion_3d_url: Optional[str] = None
    distribute_depts: Optional[List[str]] = None
    sign_records: Optional[Dict[str, Any]] = None

    @field_validator("drawing_stage", mode="before")
    @classmethod
    def normalize_drawing_stage(cls, v):
        if isinstance(v, str):
            val = v.strip().upper()
            return "STANDARD" if val == "REGULAR" else val
        return v

    @field_validator("project_no", mode="before")
    @classmethod
    def normalize_project_no(cls, v):
        if isinstance(v, str) and v.strip():
            return v.strip().upper()
        return v


class DocumentRevisionCreate(DocumentRevisionBase):
    pass


class DocumentRevisionUpdate(BaseModel):
    drawing_stage: Optional[str] = None
    temp_status: Optional[str] = None
    project_no: Optional[str] = None
    customer_name: Optional[str] = None
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = None
    cad_drawing_type: Optional[str] = None
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("drawing_stage", mode="before")
    @classmethod
    def normalize_drawing_stage(cls, v):
        if isinstance(v, str):
            val = v.strip().upper()
            return "STANDARD" if val == "REGULAR" else val
        return v


class DocumentRevisionOut(DocumentRevisionBase):
    id: int
    document_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class DocumentBase(BaseModel):
    doc_code: str
    doc_name: str
    doc_type: Optional[str] = "2D_CAD"
    drawing_stage: Optional[str] = "STANDARD"  # STANDARD, TEMPORARY, PROTOTYPE
    temp_status: Optional[str] = "ACTIVE"      # ACTIVE, SHELVED
    project_id: Optional[int] = None
    project_no: Optional[str] = None
    customer_name: Optional[str] = None
    prototype_source_id: Optional[int] = None
    security_level: Optional[str] = "INTERNAL"
    status: Optional[int] = 1
    notes: Optional[str] = None

    @field_validator("drawing_stage", mode="before")
    @classmethod
    def normalize_drawing_stage(cls, v):
        if isinstance(v, str):
            val = v.strip().upper()
            return "STANDARD" if val == "REGULAR" else val
        return v

    @field_validator("project_no", mode="before")
    @classmethod
    def normalize_project_no(cls, v):
        if isinstance(v, str) and v.strip():
            return v.strip().upper()
        return v


class DocumentCreate(DocumentBase):
    # 初始工程版本属性 (自动创建首版 Revision A)
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = 0
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = "CAXA"
    cad_drawing_type: Optional[str] = "PART_DRAWING"
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None


class DocumentUpdate(BaseModel):
    doc_name: Optional[str] = None
    doc_type: Optional[str] = None
    drawing_stage: Optional[str] = None
    temp_status: Optional[str] = None
    project_id: Optional[int] = None
    project_no: Optional[str] = None
    customer_name: Optional[str] = None
    security_level: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None
    # 当前草稿版本的属性更新 (已发布版本由服务层拦截)
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = None
    cad_drawing_type: Optional[str] = None
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None

    @field_validator("drawing_stage", mode="before")
    @classmethod
    def normalize_drawing_stage(cls, v):
        if isinstance(v, str):
            val = v.strip().upper()
            return "STANDARD" if val == "REGULAR" else val
        return v


class DocumentReviseRequest(BaseModel):
    """图文档改版派生请求 (Revise Request)"""
    new_revision: str  # e.g. "B", "C", "V2.0", "A.1"
    change_order_no: Optional[str] = None
    notes: Optional[str] = None
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = None
    cad_drawing_type: Optional[str] = None
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    # 小改快审通道参数（仅允许试制/临时非标图纸使用，定型图禁止）
    is_fast_track: bool = False
    auto_submit_approval: bool = False
    approver_id: Optional[int] = None
    auto_redistribute: bool = True
    redistribute_depts: Optional[List[str]] = None


class DocumentReleaseRequest(BaseModel):
    """图文档发布请求"""
    effective_date: Optional[datetime] = None
    change_order_no: Optional[str] = None


class DocumentApprovalRequest(BaseModel):
    """发起图文档会签与发布审批流请求"""
    reviewer_ids: Optional[List[int]] = None  # 会签审核人列表 (支持多人并行会签)
    approver_id: Optional[int] = None         # 技术主管终审批准人 (单选)
    notes: Optional[str] = None
    # 小改快审通道参数（仅允许试制/临时非标图纸使用，定型图禁止）
    fast_track: bool = False
    auto_redistribute: bool = True
    redistribute_depts: Optional[List[str]] = None


class DocumentDistributeRequest(BaseModel):
    """图文档受控分发请求"""
    distribute_depts: List[str]               # 受控发放部门/车间列表 (多选)
    notes: Optional[str] = None


class DocumentShelveRequest(BaseModel):
    """临时非标图纸交付封存休眠请求"""
    reason: Optional[str] = "项目已交付结项，非标图纸封存休眠备用"


class DocumentReactivateRequest(BaseModel):
    """临时图纸再次来单唤醒再启用请求"""
    project_id: Optional[int] = None
    project_no: Optional[str] = None
    customer_name: Optional[str] = None
    notes: Optional[str] = "同类非标订货再次启用"

    @field_validator("project_no", mode="before")
    @classmethod
    def normalize_project_no(cls, v):
        if isinstance(v, str) and v.strip():
            return v.strip().upper()
        return v


class DocumentPromoteRequest(BaseModel):
    """试制图纸验证合格申请转定型请求"""
    new_doc_code: Optional[str] = None
    notes: Optional[str] = "样机试制试验合格，正式转为定型量产图纸"
    auto_link_material: Optional[bool] = True


class DocumentCloneForProjectRequest(BaseModel):
    """以已有临时图/定型图为基线，派生新非标作业号的临时图"""
    target_project_id: Optional[int] = None
    target_project_no: str
    target_customer_name: Optional[str] = None
    new_doc_code: str
    new_doc_name: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("target_project_no", mode="before")
    @classmethod
    def normalize_target_project_no(cls, v):
        if isinstance(v, str) and v.strip():
            return v.strip().upper()
        return v


class DocumentCreateMaterialRequest(BaseModel):
    """非标临时图纸进主物料成本建档请求"""
    is_product: Optional[bool] = False         # True 为成台整机 (CP), False 为零部件 (LS)
    is_blank: Optional[bool] = False           # 是否毛坯/坯料 (加 M 后缀)
    unit_no: Optional[str] = None              # 台序编号，如 "02" 代表第2台产品 (-02)
    custom_code: Optional[str] = None          # 自定义物料编码 (留空则自动按规则组装)


class DocumentOut(DocumentBase):
    id: int
    current_revision_id: Optional[int] = None
    current_revision: Optional[DocumentRevisionOut] = None
    # 兼容扁平工程属性
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "DRAFT"
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = 0
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = "CAXA"
    cad_drawing_type: Optional[str] = "PART_DRAWING"
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class DocumentDetailOut(DocumentOut):
    revisions: List[DocumentRevisionOut] = []


class ItemDocumentLinkRequest(BaseModel):
    document_id: int
    doc_revision_id: Optional[int] = None
    relation_type: Optional[str] = "PRIMARY_DRAWING"


class ItemDocumentOut(BaseModel):
    id: int
    item_id: int
    document_id: int
    doc_revision_id: Optional[int] = None
    relation_type: str
    document: Optional[DocumentOut] = None
    doc_revision: Optional[DocumentRevisionOut] = None

    model_config = ConfigDict(from_attributes=True)


class DocumentPageResult(PageResult[DocumentOut]):
    pass


# ==================== 阶段 2.3: 图纸在线审图标注 (Markup / Annotation) ====================

class DocumentBorrowCreate(BaseModel):
    """图文档借阅申请请求"""
    borrow_purpose: Optional[str] = None  # 借阅用途
    expected_return_date: Optional[datetime] = None  # 预计归还时间
    notes: Optional[str] = None


class DocumentBorrowOut(BaseModel):
    """图文档借阅台账行"""
    id: int
    borrow_no: str
    document_id: int
    doc_revision_id: Optional[int] = None
    doc_code: Optional[str] = None
    doc_name: Optional[str] = None
    revision: Optional[str] = None
    borrower_id: Optional[int] = None
    borrower_name: Optional[str] = None
    borrow_purpose: Optional[str] = None
    expected_return_date: Optional[datetime] = None
    borrow_time: Optional[datetime] = None
    return_time: Optional[datetime] = None
    returned_by: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class DocumentAnnotationBase(BaseModel):
    annotation_type: Optional[str] = "RECT"  # RECT, CLOUD, ARROW, TEXT, STAMP
    coord_x: float
    coord_y: float
    width: Optional[float] = 0.1
    height: Optional[float] = 0.05
    content: str
    color: Optional[str] = "#F56C6C"
    status: Optional[str] = "OPEN"  # OPEN, RESOLVED


class DocumentAnnotationCreate(DocumentAnnotationBase):
    doc_revision_id: int


class DocumentAnnotationUpdate(BaseModel):
    content: Optional[str] = None
    color: Optional[str] = None
    status: Optional[str] = None
    coord_x: Optional[float] = None
    coord_y: Optional[float] = None
    width: Optional[float] = None
    height: Optional[float] = None


class DocumentAnnotationOut(DocumentAnnotationBase):
    id: int
    document_id: int
    doc_revision_id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


# ==================== 阶段 2.3: 图纸多版本比对 (Drawing Version Comparison) ====================

class DocumentCompareVersionItem(BaseModel):
    revision_id: int
    revision: str
    lifecycle_state: str
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    file_ext: Optional[str] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: datetime
    created_by: Optional[str] = None


class DocumentCompareOut(BaseModel):
    document_id: int
    doc_code: str
    doc_name: str
    base_version: DocumentCompareVersionItem
    compare_version: DocumentCompareVersionItem


# ==================== 阶段 2.3: CAD 客户端集成预留接口 ====================

class CADCheckOutRequest(BaseModel):
    doc_code: str
    revision: Optional[str] = None
    notes: Optional[str] = None


class CADCheckInRequest(BaseModel):
    doc_code: str
    new_revision: Optional[str] = None
    file_name: str
    file_path: str
    file_size: Optional[int] = 0
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = "CAXA"
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    notes: Optional[str] = None


class CADUndoCheckOutRequest(BaseModel):
    doc_code: str
    revision: Optional[str] = None


class CADBOMExtractItem(BaseModel):
    item_code: str
    item_name: str
    spec: Optional[str] = None
    quantity: float = 1.0
    unit: Optional[str] = "件"
    position_no: Optional[str] = None
    material_type: Optional[str] = None


class CADBOMExtractRequest(BaseModel):
    doc_code: str
    assembly_code: str
    items: List[CADBOMExtractItem] = []


class CADBOMExtractOut(BaseModel):
    total_extracted: int
    matched_materials: int
    unmatched_materials: int
    items: List[CADBOMExtractItem]

