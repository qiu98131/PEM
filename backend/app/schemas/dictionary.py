from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# ==================== 字典类型/分类 ====================
class DictionaryTypeBase(BaseModel):
    name: str
    code: str
    parent_id: Optional[int] = None
    is_tree: Optional[bool] = False
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    notes: Optional[str] = None


class DictionaryTypeCreate(DictionaryTypeBase):
    pass


class DictionaryTypeUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[int] = None
    is_tree: Optional[bool] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None

    model_config = ConfigDict(extra="ignore")


class DictionaryTypeOut(DictionaryTypeBase):
    id: int
    item_count: Optional[int] = 0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DictionaryTypeTreeNode(DictionaryTypeOut):
    children: List["DictionaryTypeTreeNode"] = []


# ==================== 字典数据项 ====================
class DictionaryDataBase(BaseModel):
    type_id: int
    type_code: Optional[str] = None
    parent_id: Optional[int] = None
    label: str
    value: str
    css_tag: Optional[str] = "default" # primary, success, warning, danger, info, default
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    is_default: Optional[bool] = False
    notes: Optional[str] = None


class DictionaryDataCreate(DictionaryDataBase):
    pass


class DictionaryDataUpdate(BaseModel):
    type_id: Optional[int] = None
    type_code: Optional[str] = None
    parent_id: Optional[int] = None
    label: Optional[str] = None
    value: Optional[str] = None
    css_tag: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    is_default: Optional[bool] = None
    notes: Optional[str] = None

    model_config = ConfigDict(extra="ignore")


class DictionaryDataOut(DictionaryDataBase):
    id: int
    type_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DictionaryDataTreeNode(DictionaryDataOut):
    children: List["DictionaryDataTreeNode"] = []


class DictionaryDataPageResult(BaseModel):
    items: List[DictionaryDataOut]
    total: int
    page: int
    size: int


# ==================== 业务下拉快捷结构 ====================
class DictionaryOptionItem(BaseModel):
    label: str
    value: str
    css_tag: Optional[str] = "default"
    is_default: Optional[bool] = False
    sort_order: Optional[int] = 0
    notes: Optional[str] = None
