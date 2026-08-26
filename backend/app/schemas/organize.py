from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Any
from datetime import datetime

# ==================== 组织/部门 ====================
class OrganizeBase(BaseModel):
    name: str
    code: str
    parent_id: Optional[int] = None
    category: Optional[str] = "DEPARTMENT" # COMPANY, DEPARTMENT, WORKSHOP
    manager_name: Optional[str] = None
    manager_id: Optional[int] = None
    sort_order: Optional[int] = 0
    dingtalk_dept_id: Optional[str] = None
    dingtalk_parent_id: Optional[str] = None
    status: Optional[int] = 1
    notes: Optional[str] = None

class OrganizeCreate(OrganizeBase):
    pass

class OrganizeUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[int] = None
    category: Optional[str] = None
    manager_name: Optional[str] = None
    manager_id: Optional[int] = None
    sort_order: Optional[int] = None
    dingtalk_dept_id: Optional[str] = None
    dingtalk_parent_id: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None

class OrganizeOut(OrganizeBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    user_count: Optional[int] = 0
    model_config = ConfigDict(from_attributes=True)

class OrganizeTreeNode(OrganizeOut):
    children: List['OrganizeTreeNode'] = []

# ==================== 岗位管理 ====================
class PositionBase(BaseModel):
    name: str
    code: str
    organize_id: Optional[int] = None
    category: Optional[str] = "技术类"
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    notes: Optional[str] = None

class PositionCreate(PositionBase):
    pass

class PositionUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    organize_id: Optional[int] = None
    category: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None

class PositionOut(PositionBase):
    id: int
    organize_name: Optional[str] = None
    user_count: Optional[int] = 0
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# ==================== 角色管理 ====================
class RoleBase(BaseModel):
    name: str
    code: str
    category: Optional[str] = "全局角色"
    data_scope: Optional[str] = "ALL"
    description: Optional[str] = None
    sort_order: Optional[int] = 0
    status: Optional[int] = 1

class RoleCreate(RoleBase):
    pass

class RoleUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    category: Optional[str] = None
    data_scope: Optional[str] = None
    description: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None

class RoleOut(RoleBase):
    id: int
    user_count: Optional[int] = 0
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

# ==================== 钉钉通讯录同步 ====================
class DingTalkSyncResult(BaseModel):
    success: bool
    message: str
    dept_total: int = 0
    dept_added: int = 0
    dept_updated: int = 0
    user_total: int = 0
    user_added: int = 0
    user_updated: int = 0
    details: List[str] = []
