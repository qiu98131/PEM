from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class FormDesignBase(BaseModel):
    form_code: str = Field(..., description="表单编码，如 FORM_PLM_RD_APPLY")
    form_name: str = Field(..., description="表单名称")
    category: str = Field(default="PLM", description="所属分类: PLM, ERP, MES, BASE")
    description: Optional[str] = Field(None, description="表单说明")
    form_schema: Dict[str, Any] = Field(default_factory=dict, description="表单 JSON Schema 配置")
    form_type: str = Field(default="DYNAMIC", description="表单类型: DYNAMIC, CODEGEN, SYSTEM")
    version: str = Field(default="V1.0", description="版本号")
    status: str = Field(default="DRAFT", description="状态: DRAFT, PUBLISHED, ARCHIVED")
    icon: Optional[str] = Field("Document", description="表单图标")


class FormDesignCreate(FormDesignBase):
    pass


class FormDesignUpdate(BaseModel):
    form_name: Optional[str] = None
    category: Optional[str] = None
    description: Optional[str] = None
    form_schema: Optional[Dict[str, Any]] = None
    form_type: Optional[str] = None
    version: Optional[str] = None
    status: Optional[str] = None
    icon: Optional[str] = None


class FormDesignResponse(FormDesignBase):
    id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    class Config:
        from_attributes = True


class FormDesignListResponse(BaseModel):
    items: List[FormDesignResponse]
    total: int
    page: int
    size: int


class FormDataSubmitRequest(BaseModel):
    form_data: Dict[str, Any] = Field(..., description="填报的实体数据 JSON")
    submitter_name: Optional[str] = Field(None, description="填报人姓名")
    submitter_dept: Optional[str] = Field(None, description="填报人部门")


class FormDataRecordResponse(BaseModel):
    id: int
    form_id: str
    form_code: str
    form_name: Optional[str] = None
    form_data: Dict[str, Any]
    submitter_name: Optional[str] = None
    submitter_dept: Optional[str] = None
    version: str
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FormDataRecordListResponse(BaseModel):
    items: List[FormDataRecordResponse]
    total: int
    page: int
    size: int


class FormPresetTemplate(BaseModel):
    key: str
    name: str
    category: str
    description: str
    icon: str
    form_schema: Dict[str, Any]
