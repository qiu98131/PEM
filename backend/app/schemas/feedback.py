from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

FeedbackCategory = Literal["BUG", "UX", "FEATURE", "PERMISSION", "DATA"]
FeedbackModuleCode = Literal["BASE", "PLM", "ERP", "MES", "ASM", "OTHER"]
FeedbackSeverity = Literal["BLOCKER", "MAJOR", "MINOR", "SUGGESTION"]
FeedbackStatus = Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED", "REJECTED"]


class FeedbackAttachmentItem(BaseModel):
    filename: str = Field(..., max_length=255)
    original_name: str = Field(..., max_length=255)
    size: int = Field(..., ge=0)
    mime_type: str = Field(..., max_length=100)
    url: str = Field(..., max_length=500)
    uploaded_at: Optional[str] = None


class FeedbackCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=160, description="问题或建议标题")
    description: str = Field(..., min_length=2, max_length=5000, description="详细现象、复现步骤或建议说明")
    category: FeedbackCategory = Field(default="BUG", description="问题分类")
    module_code: FeedbackModuleCode = Field(default="BASE", description="所属模块")
    severity: FeedbackSeverity = Field(default="MAJOR", description="严重程度")
    page_path: Optional[str] = Field(None, max_length=255, description="提报时所在页面路由")
    page_title: Optional[str] = Field(None, max_length=120, description="提报时所在页面标题")
    context_json: Optional[Dict[str, Any]] = Field(None, description="自动采集的运行环境与最近报错日志")
    attachments: List[FeedbackAttachmentItem] = Field(default_factory=list, max_length=6, description="截图附件列表")


class FeedbackCommentCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=3000, description="评论或补充说明内容")
    attachments: List[FeedbackAttachmentItem] = Field(default_factory=list, max_length=6, description="评论截图列表")


class FeedbackManageUpdate(BaseModel):
    status: Optional[FeedbackStatus] = Field(None, description="目标状态")
    assignee_id: Optional[int] = Field(None, description="指派处理人用户ID")
    is_pinned: Optional[bool] = Field(None, description="是否置顶为常见问题")
    severity: Optional[FeedbackSeverity] = Field(None, description="调整严重程度")
    category: Optional[FeedbackCategory] = Field(None, description="调整分类")
    module_code: Optional[FeedbackModuleCode] = Field(None, description="调整所属模块")
    resolution_note: Optional[str] = Field(None, max_length=3000, description="排查结论或驳回说明")


class FeedbackConfirmRequest(BaseModel):
    action: Literal["CLOSE", "REOPEN"] = Field(..., description="确认动作: CLOSE 关闭, REOPEN 重新打开")
    comment: Optional[str] = Field(None, max_length=1000, description="确认附言或打回原因")


class FeedbackCommentOut(BaseModel):
    id: int
    feedback_id: int
    author_id: Optional[int] = None
    author_name: str
    author_role: str
    comment_type: str
    content: str
    attachments: List[Dict[str, Any]] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FeedbackOut(BaseModel):
    id: int
    feedback_no: str
    title: str
    description: str
    category: str
    module_code: str
    severity: str
    status: str
    is_pinned: bool
    upvote_count: int
    comment_count: int
    reporter_id: Optional[int] = None
    reporter_name: str
    reporter_dept_id: Optional[int] = None
    reporter_dept: Optional[str] = None
    assignee_id: Optional[int] = None
    assignee_name: Optional[str] = None
    page_path: Optional[str] = None
    page_title: Optional[str] = None
    context_json: Optional[Dict[str, Any]] = None
    attachments: List[Dict[str, Any]] = []
    resolution_note: Optional[str] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    has_upvoted: bool = False
    is_mine: bool = False

    model_config = ConfigDict(from_attributes=True)


class FeedbackDetailOut(FeedbackOut):
    comments: List[FeedbackCommentOut] = []
