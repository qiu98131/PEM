from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Any
from datetime import datetime

# ==================== 权限资源 ====================
class PermissionBase(BaseModel):
    name: str
    code: str
    parent_id: Optional[int] = None
    type: Optional[str] = "MENU" # DIR, MENU, BUTTON, API
    path: Optional[str] = None
    component: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    notes: Optional[str] = None

class PermissionCreate(PermissionBase):
    pass

class PermissionUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[int] = None
    type: Optional[str] = None
    path: Optional[str] = None
    component: Optional[str] = None
    icon: Optional[str] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None

class PermissionOut(PermissionBase):
    id: int
    created_at: Optional[datetime] = None
    model_config = ConfigDict(from_attributes=True)

class PermissionTreeNode(PermissionOut):
    children: List['PermissionTreeNode'] = []

# ==================== 角色授权与数据范围 ====================
class RoleAuthorizeRequest(BaseModel):
    permission_ids: List[int]

class RoleDataScopeRequest(BaseModel):
    data_scope: str # ALL, DEPT_AND_CHILD, DEPT, SELF, CUSTOM
    dept_ids: Optional[List[int]] = []

class RoleMemberAssignRequest(BaseModel):
    user_ids: List[int]

class RoleDetailOut(BaseModel):
    id: int
    name: str
    code: str
    category: Optional[str] = "全局角色"
    data_scope: Optional[str] = "ALL"
    description: Optional[str] = None
    sort_order: Optional[int] = 0
    status: Optional[int] = 1
    user_count: Optional[int] = 0
    permission_ids: List[int] = []
    dept_ids: List[int] = []
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class UserPermissionsResponse(BaseModel):
    user_id: int
    username: str
    name: str
    roles: List[str]
    permissions: List[str]
    menus: List[PermissionTreeNode]
