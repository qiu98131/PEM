from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.message import (
    AdminMessagePageResult,
    MessageCreate,
    MessageOut,
    UnreadCountOut,
    UserMessagePageResult,
)
from app.services.message_service import message_service

router = APIRouter(prefix="/messages", tags=["系统底座-消息通知中心"])


# ==================== 1. 员工个人收件箱端点 ====================
@router.get("/my", response_model=UserMessagePageResult, summary="分页获取个人收件箱消息")
def get_my_messages(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    is_read: Optional[bool] = Query(None, description="是否已读: true/false"),
    msg_type: Optional[str] = Query(None, description="消息类型"),
    keyword: Optional[str] = Query(None, description="搜索标题或内容"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取当前登录用户的站内消息列表"""
    return message_service.get_user_messages_page(
        db=db,
        user_id=current_user.id,
        page=page,
        size=size,
        is_read=is_read,
        msg_type=msg_type,
        keyword=keyword
    )


@router.get("/my/unread-count", response_model=UnreadCountOut, summary="获取当前用户未读消息总数")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取未读消息总数（供顶部导航栏铃铛未读数展示）"""
    cnt = message_service.get_user_unread_count(db, current_user.id)
    return {"unread_count": cnt}


@router.put("/my/{user_message_id}/read", summary="标记单条消息为已读")
def mark_message_as_read(
    user_message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """将指定的个人消息标为已读"""
    message_service.mark_as_read(db, current_user.id, user_message_id)
    return success_response(msg="已标为已读")


@router.put("/my/read-all", summary="一键全部标为已读")
def mark_all_as_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """一键将当前用户的所有未读消息标为已读"""
    count = message_service.mark_all_as_read(db, current_user.id)
    return success_response(data={"read_count": count}, msg=f"成功将 {count} 条未读消息全部标为已读")


@router.delete("/my/{user_message_id}", summary="从个人收件箱删除消息")
def delete_my_message(
    user_message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """个人收件箱移除消息"""
    message_service.delete_user_message(db, current_user.id, user_message_id)
    return success_response(msg="消息已移除")


# ==================== 2. 管理员消息发布与监控端点 ====================
@router.get("/admin/page", response_model=AdminMessagePageResult, summary="管理员查看全站消息发送历史")
def get_admin_messages(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    msg_type: Optional[str] = Query(None, description="消息类型"),
    keyword: Optional[str] = Query(None, description="搜索标题或内容"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:message:view"))
):
    """管理员查看消息发布记录与已读率统计"""
    return message_service.get_admin_messages_page(
        db=db,
        page=page,
        size=size,
        msg_type=msg_type,
        keyword=keyword
    )


@router.post("/publish", response_model=MessageOut, summary="发布新消息/全员公告/定向通知")
async def publish_message(
    data: MessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:message:create"))
):
    """发布新消息并批量派发，支持同步推送钉钉工作通知"""
    msg = await message_service.publish_message(
        db=db,
        data=data,
        sender_id=current_user.id,
        sender_name=current_user.name or current_user.username
    )
    return msg


@router.delete("/admin/{message_id}", summary="管理员撤回/删除消息")
def delete_admin_message(
    message_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:message:delete"))
):
    """管理员撤回/删除消息"""
    message_service.delete_admin_message(db, message_id)
    return success_response(msg="消息已撤回/删除")
