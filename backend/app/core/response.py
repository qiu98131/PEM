from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")

class PageResult(BaseModel, Generic[T]):
    """统一分页数据载荷结构"""
    items: List[T]
    total: int
    page: int
    size: int

    model_config = ConfigDict(from_attributes=True)

class ApiResponse(BaseModel, Generic[T]):
    """统一 API 响应格式 (符合 AGENTS.md 第 4.2 节约定)"""
    code: int = 0
    msg: str = "success"
    data: Optional[T] = None

    model_config = ConfigDict(from_attributes=True)

def success_response(data: Any = None, msg: str = "success", code: int = 0) -> dict:
    """快捷构造统一成功响应字典"""
    return {
        "code": code,
        "msg": msg,
        "data": data
    }
