from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


class UserBase(BaseModel):
    username: str
    name: str
    organize_id: Optional[int] = None
    position_id: Optional[int] = None
    dingtalk_userid: Optional[str] = None
    dingtalk_unionid: Optional[str] = None
    avatar: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None
    gender: Optional[int] = 1 # 1男 2女 0未知
    department: Optional[str] = None
    role: Optional[str] = "OPERATOR"
    is_active: Optional[bool] = True
    notes: Optional[str] = None

class UserCreate(UserBase):
    password: Optional[str] = None
    role_ids: Optional[List[int]] = []

class UserUpdate(BaseModel):
    name: Optional[str] = None
    organize_id: Optional[int] = None
    position_id: Optional[int] = None
    dingtalk_userid: Optional[str] = None
    dingtalk_unionid: Optional[str] = None
    avatar: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None
    gender: Optional[int] = None
    department: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None
    role_ids: Optional[List[int]] = None
    notes: Optional[str] = None

    model_config = ConfigDict(extra="ignore")

class UserOut(UserBase):
    id: int
    created_at: datetime
    organize_name: Optional[str] = None
    position_name: Optional[str] = None
    role_names: List[str] = []
    role_ids: List[int] = []

    model_config = ConfigDict(from_attributes=True)

class UserPageResult(BaseModel):
    items: List[UserOut]
    total: int
    page: int
    size: int

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Optional[UserOut] = None

class LoginRequest(BaseModel):
    username: str
    password: str
