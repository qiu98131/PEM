from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class SystemFeedback(BaseModel):
    """
    基础平台 - 系统使用问题反馈与公开反馈池主表 (mm_base_feedback)
    编号规则: FB-YYMM-NNN (如 FB-2611-001)
    """

    __tablename__ = "mm_base_feedback"

    feedback_no = Column(String(30), unique=True, index=True, nullable=False, comment="问题反馈单号 (FB-YYMM-NNN)")
    title = Column(String(160), index=True, nullable=False, comment="问题/建议标题")
    description = Column(Text, nullable=False, comment="详细现象、复现步骤或建议说明")

    category = Column(
        String(30),
        default="BUG",
        index=True,
        nullable=False,
        comment="问题分类: BUG(功能异常), UX(操作不便), FEATURE(功能建议), PERMISSION(权限账号), DATA(数据问题)",
    )
    module_code = Column(
        String(30),
        default="BASE",
        index=True,
        nullable=False,
        comment="所属模块: BASE, PLM, ERP, MES, ASM, OTHER",
    )
    severity = Column(
        String(20),
        default="MAJOR",
        index=True,
        nullable=False,
        comment="严重程度: BLOCKER(阻断), MAJOR(主要), MINOR(一般), SUGGESTION(建议)",
    )
    status = Column(
        String(30),
        default="OPEN",
        server_default="OPEN",
        index=True,
        nullable=False,
        comment="处理状态: OPEN(待受理), IN_PROGRESS(处理中), RESOLVED(已解决待确认), CLOSED(已关闭), REJECTED(不采纳/重复)",
    )

    is_pinned = Column(Boolean, default=False, server_default="false", index=True, nullable=False, comment="是否置顶为常见问题(FAQ)")
    upvote_count = Column(Integer, default=0, server_default="0", index=True, nullable=False, comment="同事点赞(+1我也遇到)计数")
    comment_count = Column(Integer, default=0, server_default="0", nullable=False, comment="评论与流转记录数")

    reporter_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), index=True, nullable=True, comment="提报人ID")
    reporter_name = Column(String(50), nullable=False, comment="提报人姓名快照")
    reporter_dept_id = Column(BigInteger, ForeignKey("mm_base_organize.id", ondelete="SET NULL"), index=True, nullable=True, comment="提报人所属部门ID")
    reporter_dept = Column(String(100), nullable=True, comment="提报人部门名称快照")

    assignee_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), index=True, nullable=True, comment="指派处理人ID")
    assignee_name = Column(String(50), nullable=True, comment="指派处理人姓名快照")

    page_path = Column(String(255), nullable=True, comment="提报时所在页面路由")
    page_title = Column(String(120), nullable=True, comment="提报时所在页面标题")
    context_json = Column(JSON, nullable=True, comment="自动采集的环境上下文与最近接口报错快照JSON")
    attachments = Column(JSON, default=list, nullable=False, comment="截图附件列表")

    resolution_note = Column(Text, nullable=True, comment="排查结论/修复方案或驳回说明")
    resolved_at = Column(DateTime, nullable=True, comment="标记已解决时间")
    closed_at = Column(DateTime, nullable=True, comment="提报人确认关闭时间")

    reporter = relationship("User", foreign_keys=[reporter_id])
    reporter_organize = relationship("Organize", foreign_keys=[reporter_dept_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    comments = relationship(
        "SystemFeedbackComment",
        back_populates="feedback",
        cascade="all, delete-orphan",
        order_by="SystemFeedbackComment.created_at.asc()",
    )


class SystemFeedbackComment(BaseModel):
    """系统使用问题反馈讨论与状态流转记录子表 (mm_base_feedback_comment)"""

    __tablename__ = "mm_base_feedback_comment"

    feedback_id = Column(BigInteger, ForeignKey("mm_base_feedback.id", ondelete="CASCADE"), index=True, nullable=False, comment="关联反馈单ID")
    author_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), index=True, nullable=True, comment="发表人ID")
    author_name = Column(String(50), nullable=False, comment="发表人姓名")
    author_role = Column(String(30), default="STAFF", nullable=False, comment="发表人身份: ADMIN, REPORTER, STAFF")
    comment_type = Column(String(30), default="COMMENT", nullable=False, comment="记录类型: COMMENT, STATUS_CHANGE, RESOLUTION")
    content = Column(Text, nullable=False, comment="评论内容或状态流转说明")
    attachments = Column(JSON, default=list, nullable=False, comment="评论截图附件列表")

    feedback = relationship("SystemFeedback", back_populates="comments")
    author = relationship("User", foreign_keys=[author_id])


class SystemFeedbackUpvote(BaseModel):
    """系统反馈 '+1 我也遇到' 同事点赞表 (mm_base_feedback_upvote)"""

    __tablename__ = "mm_base_feedback_upvote"
    __table_args__ = (
        UniqueConstraint("feedback_id", "user_id", name="uq_mm_base_feedback_upvote_fb_user"),
    )

    feedback_id = Column(BigInteger, ForeignKey("mm_base_feedback.id", ondelete="CASCADE"), index=True, nullable=False, comment="关联反馈单ID")
    user_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="CASCADE"), index=True, nullable=False, comment="点赞员工ID")
