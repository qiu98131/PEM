from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Message(BaseModel):
    """消息通知主体表"""
    __tablename__ = "mm_base_message"

    title = Column(String(200), nullable=False, comment="消息标题")
    content = Column(Text, nullable=False, comment="消息正文内容(支持Markdown)")
    type = Column(String(50), default="SYSTEM", index=True, nullable=False, comment="消息分类: SYSTEM, WORK_ORDER, QUALITY_ALERT, APPROVAL, OTHER")
    priority = Column(String(20), default="NORMAL", index=True, nullable=False, comment="优先级: HIGH 紧急, NORMAL 普通, LOW 次要")
    sender_id = Column(BigInteger, default=0, nullable=False, comment="发送人ID (0为系统自动)")
    sender_name = Column(String(100), default="系统通知", nullable=False, comment="发送人姓名")
    send_type = Column(String(50), default="ALL", nullable=False, comment="发送范围: ALL 全员, USER 指定人员, DEPT 指定部门")
    target_ids = Column(JSON, nullable=True, default=list, comment="接收目标ID列表 (用户ID或部门ID)")
    is_dingtalk_push = Column(Boolean, default=False, nullable=False, comment="是否同步推送钉钉工作通知")
    dingtalk_task_id = Column(BigInteger, nullable=True, comment="钉钉工作通知任务ID")
    link_url = Column(String(500), nullable=True, comment="深层业务跳转链接")
    send_time = Column(DateTime, default=datetime.now, index=True, nullable=False, comment="发送时间")

    user_messages = relationship("MessageUser", back_populates="message", cascade="all, delete-orphan")


class MessageUser(BaseModel):
    """用户消息接收与阅读状态表"""
    __tablename__ = "mm_base_message_user"

    message_id = Column(BigInteger, ForeignKey("mm_base_message.id", ondelete="CASCADE"), index=True, nullable=False, comment="关联消息ID")
    user_id = Column(BigInteger, index=True, nullable=False, comment="接收员工用户ID")
    is_read = Column(Boolean, default=False, index=True, nullable=False, comment="是否已读: true已读 false未读")
    read_time = Column(DateTime, nullable=True, comment="阅读时间")

    message = relationship("Message", back_populates="user_messages")
