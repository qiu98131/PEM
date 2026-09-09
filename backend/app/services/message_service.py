import asyncio
import concurrent.futures
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.message import Message, MessageUser
from app.models.user import User
from app.schemas.message import MessageCreate
from app.services.dingtalk_service import dingtalk_service

logger = logging.getLogger(__name__)


class MessageService:
    # ==================== 1. 消息发布与全员/定向分发 ====================
    @staticmethod
    def _save_message_and_recipients(
        db: Session,
        data: MessageCreate,
        sender_id: int = 0,
        sender_name: str = "系统通知"
    ) -> Tuple[Message, List[str]]:
        """核心持久化逻辑：解析目标员工、落库消息主体及批量生成收件箱记录"""
        target_user_ids: List[int] = []
        target_dingtalk_userids: List[str] = []

        if data.send_type == "ALL":
            # 全员广播
            all_users = db.query(User).filter(User.is_deleted == False, User.is_active == True).all()
            target_user_ids = [u.id for u in all_users]
            target_dingtalk_userids = [u.dingtalk_userid for u in all_users if u.dingtalk_userid]
        elif data.send_type == "DEPT" and data.target_ids:
            # 按部门分发
            dept_users = db.query(User).filter(
                User.organize_id.in_(data.target_ids),
                User.is_deleted == False,
                User.is_active == True
            ).all()
            target_user_ids = [u.id for u in dept_users]
            target_dingtalk_userids = [u.dingtalk_userid for u in dept_users if u.dingtalk_userid]
        elif data.send_type == "USER" and data.target_ids:
            # 指定员工列表
            selected_users = db.query(User).filter(
                User.id.in_(data.target_ids),
                User.is_deleted == False,
                User.is_active == True
            ).all()
            target_user_ids = [u.id for u in selected_users]
            target_dingtalk_userids = [u.dingtalk_userid for u in selected_users if u.dingtalk_userid]

        # 去重
        target_user_ids = list(set(target_user_ids))
        target_dingtalk_userids = list(set(target_dingtalk_userids))

        # 创建消息主体记录
        msg = Message(
            title=data.title,
            content=data.content,
            type=data.type or "SYSTEM",
            priority=data.priority or "NORMAL",
            sender_id=sender_id,
            sender_name=sender_name,
            send_type=data.send_type,
            target_ids=data.target_ids or [],
            is_dingtalk_push=data.is_dingtalk_push or False,
            link_url=data.link_url,
            send_time=datetime.now()
        )
        db.add(msg)
        db.flush()

        # 批量生成用户收件箱记录
        if target_user_ids:
            msg_users = [
                MessageUser(
                    message_id=msg.id,
                    user_id=uid,
                    is_read=False,
                    is_deleted=False
                )
                for uid in target_user_ids
            ]
            db.bulk_save_objects(msg_users)

        return msg, target_dingtalk_userids

    @staticmethod
    def _dispatch_dingtalk_sync(
        user_ids: List[str],
        to_all_user: bool = False,
        title: str = "",
        text: str = "",
        single_url: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """在同步调用上下文中安全触发钉钉工作通知异步推送"""
        if not user_ids and not to_all_user:
            return None

        async def _call():
            return await dingtalk_service.send_work_notice(
                user_ids=user_ids,
                to_all_user=to_all_user,
                title=title,
                text=text,
                single_url=single_url
            )

        try:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

            if loop and loop.is_running():
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                    fut = executor.submit(asyncio.run, _call())
                    return fut.result(timeout=10.0)
            else:
                return asyncio.run(_call())
        except Exception as e:
            logger.warning(f"[MessageService] 钉钉工作通知推送异常: {e}")
            return None

    @staticmethod
    def _resolve_action_url(raw_url: Optional[str]) -> str:
        """根据配置的前端根路径 FRONTEND_BASE_URL 将相对路由转换为完整跳转地址"""
        base_url = (getattr(settings, "FRONTEND_BASE_URL", None) or "http://localhost:3000").rstrip("/")
        if not raw_url or not raw_url.strip():
            return f"{base_url}/"
        clean = raw_url.strip()
        if clean.startswith("http://") or clean.startswith("https://") or clean.startswith("dingtalk://"):
            return clean
        return f"{base_url}/{clean.lstrip('/')}"

    @staticmethod
    def publish_message_sync(
        db: Session,
        data: MessageCreate,
        sender_id: int = 0,
        sender_name: str = "系统通知"
    ) -> Message:
        """同步发布消息并批量分发到目标用户收件箱 (落库站内信并安全触发钉钉推送)"""
        msg, target_dingtalk_userids = MessageService._save_message_and_recipients(
            db=db, data=data, sender_id=sender_id, sender_name=sender_name
        )

        # 若开启钉钉推送，同步安全调用钉钉工作通知 API
        if data.is_dingtalk_push and (target_dingtalk_userids or data.send_type == "ALL"):
            action_url = MessageService._resolve_action_url(data.link_url)
            dd_res = MessageService._dispatch_dingtalk_sync(
                user_ids=target_dingtalk_userids,
                to_all_user=(data.send_type == "ALL"),
                title=f"【{data.type}】{data.title}",
                text=data.content,
                single_url=action_url
            )
            if dd_res and dd_res.get("task_id"):
                msg.dingtalk_task_id = dd_res.get("task_id")

        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    async def publish_message(
        db: Session,
        data: MessageCreate,
        sender_id: int = 0,
        sender_name: str = "系统通知"
    ) -> Message:
        """发布消息并批量分发到目标用户的收件箱中 (支持异步环境原生 await 钉钉工作通知)"""
        msg, target_dingtalk_userids = MessageService._save_message_and_recipients(
            db=db, data=data, sender_id=sender_id, sender_name=sender_name
        )

        # 若开启钉钉推送，直接异步调用钉钉工作通知 API
        if data.is_dingtalk_push and (target_dingtalk_userids or data.send_type == "ALL"):
            try:
                action_url = MessageService._resolve_action_url(data.link_url)
                dd_res = await dingtalk_service.send_work_notice(
                    user_ids=target_dingtalk_userids,
                    to_all_user=(data.send_type == "ALL"),
                    title=f"【{data.type}】{data.title}",
                    text=data.content,
                    single_url=action_url
                )
                if dd_res and dd_res.get("task_id"):
                    msg.dingtalk_task_id = dd_res.get("task_id")
            except Exception as e:
                logger.warning(f"[MessageService] 钉钉工作通知推送异常: {e}")

        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def send_notification(
        db: Session,
        title: str,
        content: str,
        user_ids: List[int],
        msg_type: str = "SYSTEM",
        priority: str = "NORMAL",
        link_url: Optional[str] = None,
        push_dingtalk: bool = False,
        sender_name: str = "系统通知"
    ) -> Message:
        """供全站其他业务模块（工作流/工单派发/打压预警）快速调用的同步通知方法，保证消息 100% 同步落库"""
        req = MessageCreate(
            title=title,
            content=content,
            type=msg_type,
            priority=priority,
            send_type="USER",
            target_ids=user_ids,
            is_dingtalk_push=push_dingtalk,
            link_url=link_url
        )
        return MessageService.publish_message_sync(db, req, sender_id=0, sender_name=sender_name)

    # ==================== 2. 个人收件箱与已读操作 ====================
    @staticmethod
    def get_user_messages_page(
        db: Session,
        user_id: int,
        page: int = 1,
        size: int = 20,
        is_read: Optional[bool] = None,
        msg_type: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """分页获取个人收件箱消息列表"""
        query = db.query(MessageUser, Message).join(
            Message, MessageUser.message_id == Message.id
        ).filter(
            MessageUser.user_id == user_id,
            MessageUser.is_deleted == False,
            Message.is_deleted == False
        )

        if is_read is not None:
            query = query.filter(MessageUser.is_read == is_read)
        if msg_type:
            query = query.filter(Message.type == msg_type)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                (Message.title.ilike(kw)) |
                (Message.content.ilike(kw)) |
                (Message.sender_name.ilike(kw))
            )

        total = query.count()
        rows = query.order_by(MessageUser.is_read.asc(), Message.send_time.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for mu, m in rows:
            items.append({
                "user_message_id": mu.id,
                "message_id": m.id,
                "title": m.title,
                "content": m.content,
                "type": m.type,
                "priority": m.priority,
                "sender_name": m.sender_name,
                "link_url": m.link_url,
                "send_time": m.send_time,
                "is_read": mu.is_read,
                "read_time": mu.read_time
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def get_user_unread_count(db: Session, user_id: int) -> int:
        """获取当前用户未读消息总数"""
        return db.query(MessageUser).join(
            Message, MessageUser.message_id == Message.id
        ).filter(
            MessageUser.user_id == user_id,
            MessageUser.is_read == False,
            MessageUser.is_deleted == False,
            Message.is_deleted == False
        ).count()

    @staticmethod
    def mark_as_read(db: Session, user_id: int, user_message_id: int) -> bool:
        """将单条消息标记为已读"""
        mu = db.query(MessageUser).filter(
            MessageUser.id == user_message_id,
            MessageUser.user_id == user_id,
            MessageUser.is_deleted == False
        ).first()
        if mu and not mu.is_read:
            mu.is_read = True
            mu.read_time = datetime.now()
            db.commit()
        return True

    @staticmethod
    def mark_all_as_read(db: Session, user_id: int) -> int:
        """一键将当前用户的所有未读消息标为已读"""
        rows = db.query(MessageUser).filter(
            MessageUser.user_id == user_id,
            MessageUser.is_read == False,
            MessageUser.is_deleted == False
        ).update(
            {MessageUser.is_read: True, MessageUser.read_time: datetime.now()},
            synchronize_session=False
        )
        db.commit()
        return rows

    @staticmethod
    def delete_user_message(db: Session, user_id: int, user_message_id: int) -> bool:
        """个人收件箱软删除单条消息"""
        mu = db.query(MessageUser).filter(
            MessageUser.id == user_message_id,
            MessageUser.user_id == user_id
        ).first()
        if mu:
            mu.is_deleted = True
            db.commit()
        return True

    # ==================== 3. 管理员发布历史与已读统计 ====================
    @staticmethod
    def get_admin_messages_page(
        db: Session,
        page: int = 1,
        size: int = 20,
        msg_type: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """管理员分页查看所有发送历史及已读进度统计"""
        query = db.query(Message).filter(Message.is_deleted == False)

        if msg_type:
            query = query.filter(Message.type == msg_type)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((Message.title.ilike(kw)) | (Message.content.ilike(kw)))

        total = query.count()
        messages = query.order_by(Message.send_time.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for m in messages:
            # 统计该条消息已读人次与总目标人次
            total_target = db.query(MessageUser).filter(MessageUser.message_id == m.id, MessageUser.is_deleted == False).count()
            read_cnt = db.query(MessageUser).filter(MessageUser.message_id == m.id, MessageUser.is_read == True, MessageUser.is_deleted == False).count()
            
            m_dict = {
                "id": m.id,
                "title": m.title,
                "content": m.content,
                "type": m.type,
                "priority": m.priority,
                "sender_id": m.sender_id,
                "sender_name": m.sender_name,
                "send_type": m.send_type,
                "target_ids": m.target_ids,
                "is_dingtalk_push": m.is_dingtalk_push,
                "dingtalk_task_id": m.dingtalk_task_id,
                "link_url": m.link_url,
                "send_time": m.send_time,
                "created_at": m.created_at,
                "read_count": read_cnt,
                "total_target_count": total_target
            }
            items.append(m_dict)

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }

    @staticmethod
    def delete_admin_message(db: Session, message_id: int) -> bool:
        """管理员撤回/软删除消息"""
        msg = db.query(Message).filter(Message.id == message_id).first()
        if msg:
            msg.is_deleted = True
            db.commit()
        return True


message_service = MessageService()
