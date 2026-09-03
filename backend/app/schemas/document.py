from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.core.response import PageResult


class DocumentRevisionBase(BaseModel):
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
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None
    notes: Optional[str] = None
    is_current: Optional[bool] = False


class DocumentRevisionCreate(DocumentRevisionBase):
    pass


class DocumentRevisionUpdate(BaseModel):
    file_name: Optional[str] = None
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    file_ext: Optional[str] = None
    file_hash: Optional[str] = None
    cad_software: Optional[str] = None
    cad_drawing_type: Optional[str] = None
    preview_url: Optional[str] = None
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    notes: Optional[str] = None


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
    security_level: Optional[str] = "INTERNAL"
    status: Optional[int] = 1
    notes: Optional[str] = None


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
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None
    effective_date: Optional[datetime] = None


class DocumentUpdate(BaseModel):
    doc_name: Optional[str] = None
    doc_type: Optional[str] = None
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
    flow_instance_id: Optional[int] = None
    change_order_no: Optional[str] = None


class DocumentReviseRequest(BaseModel):
    """图文档改版派生请求 (Revise Request)"""
    new_revision: str  # e.g. "B", "C", "V2.0"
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


class DocumentReleaseRequest(BaseModel):
    """图文档发布请求"""
    effective_date: Optional[datetime] = None
    change_order_no: Optional[str] = None


class DocumentApprovalRequest(BaseModel):
    """发起图文档会签与发布审批流请求"""
    notes: Optional[str] = None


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
