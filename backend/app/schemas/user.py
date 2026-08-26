from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    username: str
    name: str
    dingtalk_userid: Optional[str] = None
    avatar: Optional[str] = None
    mobile: Optional[str] = None
    department: Optional[str] = None
    role: Optional[str] = "OPERATOR"
    is_active: Optional[bool] = True

class UserCreate(UserBase):
    password: Optional[str] = None

class UserOut(UserBase):
    id: int
    created_at: datetime
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
