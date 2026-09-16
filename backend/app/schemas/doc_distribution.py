from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TechPackageItem(BaseModel):
    doc_id: int
    doc_code: str
    doc_name: str
    doc_type: Optional[str] = "2D_CAD"
    drawing_stage: Optional[str] = "STANDARD"
    revision: Optional[str] = "A"
    lifecycle_state: Optional[str] = "RELEASED"
    cad_software: Optional[str] = "CAXA"
    cad_drawing_type: Optional[str] = "PART_DRAWING"
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None
    is_locked: bool = False
    created_by: Optional[str] = None
    effective_date: Optional[datetime] = None


class TechDataPackageOut(BaseModel):
    job_no: str
    total_docs: int = 0
    approved_docs: int = 0
    pending_docs: int = 0
    mechanical_docs: List[TechPackageItem] = Field(default_factory=list)
    electrical_docs: List[TechPackageItem] = Field(default_factory=list)
    general_docs: List[TechPackageItem] = Field(default_factory=list)
    is_ready_for_distribute: bool = False
    tech_notices: List[Dict[str, Any]] = Field(default_factory=list)


class DocDistributionItem(BaseModel):
    doc_id: int
    doc_code: str
    doc_name: str
    revision: str = "A"
    drawing_stage: Optional[str] = "STANDARD"
    cad_software: Optional[str] = None
    cad_drawing_type: Optional[str] = None
    preview_url: Optional[str] = None
    companion_3d_url: Optional[str] = None


class DocDistributionCreate(BaseModel):
    job_no: str
    dist_no: Optional[str] = None
    title: str
    dist_type: Optional[str] = "TECH_PACKAGE"
    target_depts: List[str] = Field(default_factory=list)
    items: List[DocDistributionItem] = Field(default_factory=list)
    remark: Optional[str] = None
    auto_generate_work_orders: bool = True


class DocDistributionOut(BaseModel):
    id: int
    dist_no: str
    job_no: Optional[str] = None
    title: str
    dist_type: str
    target_depts: List[str] = Field(default_factory=list)
    items: List[Dict[str, Any]] = Field(default_factory=list)
    stamp_info: Optional[Dict[str, Any]] = None
    ding_task_ids: Optional[List[str]] = None
    remark: Optional[str] = None
    status: str
    distributed_by: Optional[str] = None
    distributed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    work_orders_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)


class GenerateWorkOrdersRequest(BaseModel):
    dist_id: int
    target_depts: Optional[List[str]] = None
