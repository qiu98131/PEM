from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# ==================== 操作日志 Schemas ====================
class OperationLogBase(BaseModel):
    module: str
    business_type: Optional[str] = "OTHER"
    title: str
    method: str
    request_url: str
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    operator_dept: Optional[str] = None
    oper_ip: Optional[str] = None
    oper_location: Optional[str] = None
    oper_param: Optional[str] = None
    json_result: Optional[str] = None
    status: Optional[int] = 1
    error_msg: Optional[str] = None
    cost_time: Optional[int] = 0
    oper_time: Optional[datetime] = None


class OperationLogOut(OperationLogBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OperationLogPageResult(BaseModel):
    items: List[OperationLogOut]
    total: int
    page: int
    size: int


# ==================== 登录日志 Schemas ====================
class LoginLogBase(BaseModel):
    username: str
    user_name: Optional[str] = None
    login_type: Optional[str] = "PASSWORD"
    ip_address: Optional[str] = None
    login_location: Optional[str] = None
    browser: Optional[str] = None
    os: Optional[str] = None
    status: Optional[int] = 1
    msg: Optional[str] = None
    login_time: Optional[datetime] = None


class LoginLogOut(LoginLogBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class LoginLogPageResult(BaseModel):
    items: List[LoginLogOut]
    total: int
    page: int
    size: int


# ==================== 日志概览统计 ====================
class LogStatsOut(BaseModel):
    today_oper_count: int
    today_oper_success_rate: float
    today_error_count: int
    avg_cost_time_ms: float
    today_login_count: int
