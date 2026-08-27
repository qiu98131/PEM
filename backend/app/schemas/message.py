from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict


class MessageCreate(BaseModel):
    title: str
    content: str
    type: Optional[str] = "SYSTEM"  # SYSTEM, WORK_ORDER, QUALITY_ALERT, APPROVAL, OTHER
    priority: Optional[str] = "NORMAL"  # HIGH, NORMAL, LOW
    send_type: Optional[str] = "ALL"  # ALL, USER, DEPT
    target_ids: Optional[List[int]] = []  # 用户ID列表或部门ID列表
    is_dingtalk_push: Optional[bool] = False
    link_url: Optional[str] = None


class MessageOut(BaseModel):
    id: int
    title: str
    content: str
    type: str
    priority: str
    sender_id: int
    sender_name: str
    send_type: str
    target_ids: Optional[List[Any]] = []
    is_dingtalk_push: bool
    dingtalk_task_id: Optional[int] = None
    link_url: Optional[str] = None
    send_time: datetime
    created_at: datetime
    read_count: Optional[int] = 0
    total_target_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)


class UserMessageOut(BaseModel):
    user_message_id: int
    message_id: int
    title: str
    content: str
    type: str
    priority: str
    sender_name: str
    link_url: Optional[str] = None
    send_time: datetime
    is_read: bool
    read_time: Optional[datetime] = None


class UserMessagePageResult(BaseModel):
    items: List[UserMessageOut]
    total: int
    page: int
    size: int


class AdminMessagePageResult(BaseModel):
    items: List[MessageOut]
    total: int
    page: int
    size: int


class UnreadCountOut(BaseModel):
    unread_count: int
