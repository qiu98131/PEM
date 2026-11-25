from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.feedback import (
    FeedbackCommentCreate,
    FeedbackConfirmRequest,
    FeedbackCreate,
    FeedbackManageUpdate,
)
from app.services.feedback_service import FeedbackService

router = APIRouter(prefix="/feedbacks", tags=["系统底座-问题反馈与公开反馈池"])


@router.get("/summary", summary="获取系统问题反馈池汇总统计")
def get_feedback_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:view")),
):
    return success_response(data=FeedbackService.get_summary(db, current_user))


@router.get("/assignees", summary="获取可指派的处理人候选列表")
def list_feedback_assignees(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:handle")),
):
    return success_response(data=FeedbackService.list_assignable_users(db))


@router.post("/upload-image", summary="上传问题反馈截图 (支持 Ctrl+V 粘贴)")
async def upload_feedback_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("system:feedback:submit")),
):
    raw_bytes = await file.read()
    data = FeedbackService.save_uploaded_image(file.filename, raw_bytes)
    return success_response(data=data, msg="截图上传成功")


@router.get("/attachments/{filename}", summary="鉴权预览或下载反馈截图")
def get_feedback_attachment(
    filename: str,
    current_user: User = Depends(require_permission("system:feedback:view")),
):
    file_path, media_type = FeedbackService.resolve_attachment_file(filename)
    return FileResponse(path=file_path, filename=filename, media_type=media_type)


@router.get("", summary="分页获取公开问题反馈池列表")
def list_feedbacks(
    scope: str = Query("all", description="范围: all 公开池, mine 我提报的, upvoted 我点赞的, pinned 常见问题置顶, todo 待处理"),
    keyword: Optional[str] = Query(None, description="搜索单号/标题/描述/提报人"),
    module_code: Optional[str] = Query(None, description="按所属模块筛选"),
    category: Optional[str] = Query(None, description="按问题分类筛选"),
    severity: Optional[str] = Query(None, description="按严重程度筛选"),
    status: Optional[str] = Query(None, description="按处理状态筛选"),
    sort_by: str = Query("latest", description="排序: latest 最新, hot 最多点赞, updated 最近动态"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:view")),
):
    data = FeedbackService.list_feedbacks(
        db=db,
        current_user=current_user,
        scope=scope,
        keyword=keyword,
        module_code=module_code,
        category=category,
        severity=severity,
        status=status,
        sort_by=sort_by,
        page=page,
        size=size,
    )
    return success_response(data=data)


@router.post("", summary="提报新的系统使用问题或建议")
def create_feedback(
    payload: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:submit")),
):
    data = FeedbackService.create_feedback(db, payload, current_user)
    return success_response(data=data, msg=f"已提交反馈 {data['feedback_no']} 并通知系统管理员")


@router.get("/{feedback_id}", summary="获取系统问题反馈详情与讨论流")
def get_feedback_detail(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:view")),
):
    return success_response(data=FeedbackService.get_detail(db, feedback_id, current_user))


@router.post("/{feedback_id}/upvote", summary="点赞或取消点赞 (+1 我也遇到)")
def toggle_feedback_upvote(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:submit")),
):
    data = FeedbackService.toggle_upvote(db, feedback_id, current_user)
    return success_response(data=data, msg="已+1关注该问题" if data["has_upvoted"] else "已取消+1")


@router.post("/{feedback_id}/comments", summary="发表问题补充说明或回复评论")
def add_feedback_comment(
    feedback_id: int,
    payload: FeedbackCommentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:submit")),
):
    data = FeedbackService.add_comment(db, feedback_id, payload, current_user)
    return success_response(data=data, msg="评论发表成功")


@router.post("/{feedback_id}/confirm", summary="提报人确认关闭或打回重开")
def confirm_feedback(
    feedback_id: int,
    payload: FeedbackConfirmRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:submit")),
):
    data = FeedbackService.confirm_feedback(db, feedback_id, payload, current_user)
    msg = "问题已确认关闭" if payload.action == "CLOSE" else "问题已重新打开并通知管理员"
    return success_response(data=data, msg=msg)


@router.put("/{feedback_id}/manage", summary="管理员处置、指派、置顶与变更状态")
def manage_feedback(
    feedback_id: int,
    payload: FeedbackManageUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:handle")),
):
    data = FeedbackService.manage_feedback(db, feedback_id, payload, current_user)
    return success_response(data=data, msg="问题处理记录已更新")


@router.delete("/{feedback_id}", summary="管理员软删除问题反馈")
def delete_feedback(
    feedback_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:feedback:handle")),
):
    FeedbackService.soft_delete_feedback(db, feedback_id, current_user)
    return success_response(msg="反馈已删除")
