import csv
import io
import logging
import os
import uuid
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import extract, func, or_
from sqlalchemy.orm import Session

from app.core.exceptions import BasePlatformException
from app.models.feedback import (
    SystemFeedback,
    SystemFeedbackComment,
    SystemFeedbackUpvote,
)
from app.models.organize import Organize, Role, UserRole
from app.models.user import User
from app.schemas.feedback import (
    FeedbackCommentCreate,
    FeedbackCommentOut,
    FeedbackConfirmRequest,
    FeedbackCreate,
    FeedbackDetailOut,
    FeedbackManageUpdate,
    FeedbackOut,
)
from app.schemas.message import MessageCreate
from app.services.message_service import message_service

logger = logging.getLogger(__name__)

FEEDBACK_UPLOAD_DIR = os.path.join("uploads", "base", "feedback")
ALLOWED_IMAGE_EXTENSIONS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 单张截图最大 5MB
MAX_ATTACHMENTS_PER_ITEM = 6

STATUS_LABELS = {
    "OPEN": "待受理",
    "IN_PROGRESS": "处理中",
    "RESOLVED": "已解决待确认",
    "CLOSED": "已关闭",
    "REJECTED": "不采纳/重复",
}

SEVERITY_LABELS = {
    "BLOCKER": "阻断问题",
    "MAJOR": "主要异常",
    "MINOR": "一般瑕疵",
    "SUGGESTION": "优化建议",
}

MODULE_LABELS = {
    "BASE": "基础平台",
    "PLM": "PLM 研发工程",
    "ERP": "ERP 计划与销售",
    "MES": "MES 车间与质检",
    "ASM": "售后与远程运维",
    "OTHER": "其他模块",
}


class FeedbackService:
    """基础平台 - 系统使用问题反馈与公开反馈池业务逻辑"""

    @staticmethod
    def _is_admin(db: Session, user: User) -> bool:
        if user.role and user.role.upper() in ("ADMIN", "SUPERADMIN"):
            return True
        has_admin_role = (
            db.query(Role.id)
            .join(UserRole, Role.id == UserRole.role_id)
            .filter(
                UserRole.user_id == user.id,
                Role.is_deleted == False,
                Role.status == 1,
                func.upper(Role.code).in_(("ADMIN", "SUPERADMIN")),
            )
            .first()
        )
        return bool(has_admin_role)

    @classmethod
    def assert_strict_admin(cls, db: Session, user: User) -> None:
        """分部门统计严格校验真实管理员身份（不受 DEV_OPEN_ALL_PERMISSIONS 宽松开关影响）"""
        if not cls._is_admin(db, user):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无操作权限：分部门反馈统计仅限系统管理员查看",
            )

    @staticmethod
    def _resolve_user_department(db: Session, user: Optional[User]) -> Tuple[Optional[int], str]:
        """解析员工所属部门（优先组织架构节点，其次用户部门文本，兜底未分配部门）"""
        if not user:
            return None, "未分配部门"
        if user.organize_id:
            org = (
                db.query(Organize)
                .filter(Organize.id == user.organize_id, Organize.is_deleted == False)
                .first()
            )
            if org:
                return org.id, org.name
        raw_dept = (user.department or "").strip()
        if raw_dept and raw_dept != "-":
            matched_org = (
                db.query(Organize)
                .filter(Organize.name == raw_dept, Organize.is_deleted == False)
                .first()
            )
            return (matched_org.id if matched_org else None), raw_dept
        return None, "未分配部门"

    @staticmethod
    def _get_admin_user_ids(db: Session) -> List[int]:
        direct_admins = (
            db.query(User.id)
            .filter(
                User.is_deleted == False,
                User.is_active == True,
                func.upper(User.role).in_(("ADMIN", "SUPERADMIN")),
            )
            .all()
        )
        role_admins = (
            db.query(User.id)
            .join(UserRole, User.id == UserRole.user_id)
            .join(Role, UserRole.role_id == Role.id)
            .filter(
                User.is_deleted == False,
                User.is_active == True,
                Role.is_deleted == False,
                Role.status == 1,
                func.upper(Role.code).in_(("ADMIN", "SUPERADMIN")),
            )
            .all()
        )
        return sorted({uid for (uid,) in [*direct_admins, *role_admins] if uid})

    @staticmethod
    def _notify_users_safe(
        db: Session,
        target_user_ids: List[int],
        title: str,
        content: str,
        msg_type: str,
        priority: str,
        link_url: str,
        sender_name: str,
    ) -> None:
        clean_ids = sorted({uid for uid in target_user_ids if uid})
        if not clean_ids:
            return
        try:
            req = MessageCreate(
                title=title,
                content=content,
                type=msg_type,
                priority=priority,
                send_type="USER",
                target_ids=clean_ids,
                is_dingtalk_push=True,
                link_url=link_url,
            )
            message_service.publish_message_sync(
                db=db,
                data=req,
                sender_id=0,
                sender_name=sender_name,
            )
        except Exception as exc:
            logger.warning(f"[FeedbackService] 发送站内信/钉钉通知异常(已降级忽略): {exc}")

    @staticmethod
    def _generate_feedback_no(db: Session) -> str:
        prefix = f"FB-{datetime.now().strftime('%y%m')}-"
        existing = (
            db.query(SystemFeedback.feedback_no)
            .filter(SystemFeedback.feedback_no.like(f"{prefix}%"))
            .all()
        )
        max_seq = 0
        for (no,) in existing:
            suffix = (no or "")[len(prefix):]
            if suffix.isdigit():
                max_seq = max(max_seq, int(suffix))
        return f"{prefix}{max_seq + 1:03d}"

    @staticmethod
    def _detect_image_mime(raw_bytes: bytes, ext: str) -> str:
        if ext == ".png" and raw_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
            return "image/png"
        if ext in (".jpg", ".jpeg") and raw_bytes.startswith(b"\xff\xd8\xff"):
            return "image/jpeg"
        if ext == ".gif" and (raw_bytes.startswith(b"GIF87a") or raw_bytes.startswith(b"GIF89a")):
            return "image/gif"
        if ext == ".webp" and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP":
            return "image/webp"
        raise BasePlatformException(
            code=11002,
            msg="图片文件内容与扩展名不匹配，请上传真实有效的 PNG/JPG/WEBP/GIF 截图",
        )

    @classmethod
    def save_uploaded_image(cls, original_name: Optional[str], raw_bytes: bytes) -> Dict[str, Any]:
        """校验并保存问题反馈截图 (支持 Ctrl+V 剪贴板粘贴与常规图片选择)"""
        clean_name = os.path.basename(original_name or "screenshot.png")
        _, ext_raw = os.path.splitext(clean_name)
        ext = ext_raw.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise BasePlatformException(
                code=11002,
                msg="仅支持上传 PNG / JPG / JPEG / WEBP / GIF 格式的截图图片",
            )
        if not raw_bytes:
            raise BasePlatformException(code=11003, msg="上传的截图文件为空，请重新选择或粘贴")
        if len(raw_bytes) > MAX_IMAGE_BYTES:
            raise BasePlatformException(code=11003, msg="单张截图大小不能超过 5MB")

        mime_type = cls._detect_image_mime(raw_bytes, ext)
        os.makedirs(FEEDBACK_UPLOAD_DIR, exist_ok=True)
        saved_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
        dest_path = os.path.join(FEEDBACK_UPLOAD_DIR, saved_filename)
        with open(dest_path, "wb") as fp:
            fp.write(raw_bytes)

        return {
            "filename": saved_filename,
            "original_name": clean_name,
            "size": len(raw_bytes),
            "mime_type": mime_type,
            "url": f"/api/v1/feedbacks/attachments/{saved_filename}",
            "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }

    @staticmethod
    def resolve_attachment_file(filename: str) -> Tuple[str, str]:
        safe_name = os.path.basename(filename or "")
        if not safe_name or safe_name != filename:
            raise BasePlatformException(code=11002, msg="非法的附件文件名")
        _, ext_raw = os.path.splitext(safe_name)
        ext = ext_raw.lower()
        if ext not in ALLOWED_IMAGE_EXTENSIONS:
            raise BasePlatformException(code=11002, msg="不支持的反馈截图文件类型")
        file_path = os.path.join(FEEDBACK_UPLOAD_DIR, safe_name)
        if not os.path.isfile(file_path):
            raise BasePlatformException(code=11001, msg="反馈截图不存在或已被清理")
        return file_path, ALLOWED_IMAGE_EXTENSIONS[ext]

    @staticmethod
    def _fill_reporter_dept_fallback(data: Dict[str, Any], fb: SystemFeedback) -> None:
        if (not data.get("reporter_dept") or str(data.get("reporter_dept")).strip() in ("", "-")) and fb.reporter:
            if fb.reporter.organize and not fb.reporter.organize.is_deleted:
                data["reporter_dept"] = fb.reporter.organize.name
                data["reporter_dept_id"] = data.get("reporter_dept_id") or fb.reporter.organize_id
            elif fb.reporter.department and fb.reporter.department.strip() not in ("", "-"):
                data["reporter_dept"] = fb.reporter.department.strip()

    @classmethod
    def _serialize_item(
        cls,
        fb: SystemFeedback,
        current_user: User,
        upvoted_ids: set[int],
    ) -> Dict[str, Any]:
        data = FeedbackOut.model_validate(fb).model_dump()
        cls._fill_reporter_dept_fallback(data, fb)
        data["has_upvoted"] = fb.id in upvoted_ids
        data["is_mine"] = fb.reporter_id == current_user.id
        return data

    @classmethod
    def _get_feedback_or_raise(cls, db: Session, feedback_id: int) -> SystemFeedback:
        fb = (
            db.query(SystemFeedback)
            .filter(SystemFeedback.id == feedback_id, SystemFeedback.is_deleted == False)
            .first()
        )
        if not fb:
            raise BasePlatformException(code=11001, msg=f"反馈单 ID={feedback_id} 不存在或已被删除")
        return fb

    @classmethod
    def create_feedback(
        cls,
        db: Session,
        payload: FeedbackCreate,
        current_user: User,
    ) -> Dict[str, Any]:
        reporter_name = current_user.name or current_user.username
        reporter_dept_id, reporter_dept_name = cls._resolve_user_department(db, current_user)
        attachments_data = [item.model_dump() for item in payload.attachments[:MAX_ATTACHMENTS_PER_ITEM]]

        fb = SystemFeedback(
            feedback_no=cls._generate_feedback_no(db),
            title=payload.title.strip(),
            description=payload.description.strip(),
            category=payload.category,
            module_code=payload.module_code,
            severity=payload.severity,
            status="OPEN",
            is_pinned=False,
            upvote_count=0,
            comment_count=0,
            reporter_id=current_user.id,
            reporter_name=reporter_name,
            reporter_dept_id=reporter_dept_id,
            reporter_dept=reporter_dept_name,
            page_path=payload.page_path,
            page_title=payload.page_title,
            context_json=payload.context_json,
            attachments=attachments_data,
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(fb)
        db.commit()
        db.refresh(fb)

        admin_ids = cls._get_admin_user_ids(db)
        module_label = MODULE_LABELS.get(fb.module_code, fb.module_code)
        sev_label = SEVERITY_LABELS.get(fb.severity, fb.severity)

        if fb.severity == "BLOCKER":
            notice_prefix = "🚨【阻断问题】"
            msg_type = "ALERT"
            priority = "URGENT"
        elif fb.category == "BUG":
            notice_prefix = "🐛【系统Bug】"
            msg_type = "ALERT"
            priority = "URGENT"
        else:
            notice_prefix = "💡【系统反馈】"
            msg_type = "SYSTEM"
            priority = "NORMAL"

        notice_title = f"{notice_prefix}{fb.feedback_no} {fb.title}"
        notice_content = (
            f"**单号**：{fb.feedback_no}\n\n"
            f"**所属模块**：{module_label} | **类型**：{fb.category} | **严重度**：{sev_label}\n\n"
            f"**提报人**：{fb.reporter_name}（{fb.reporter_dept or '未填写部门'}）\n\n"
            f"**页面路由**：{fb.page_path or '-'}\n\n"
            f"**问题描述**：\n{fb.description[:300]}"
        )
        cls._notify_users_safe(
            db=db,
            target_user_ids=admin_ids,
            title=notice_title,
            content=notice_content,
            msg_type=msg_type,
            priority=priority,
            link_url=f"/feedbacks?id={fb.id}",
            sender_name="系统问题反馈台",
        )

        return cls._serialize_item(fb, current_user, set())

    @classmethod
    def list_feedbacks(
        cls,
        db: Session,
        current_user: User,
        scope: str = "all",
        keyword: Optional[str] = None,
        module_code: Optional[str] = None,
        category: Optional[str] = None,
        severity: Optional[str] = None,
        status: Optional[str] = None,
        reporter_dept: Optional[str] = None,
        sort_by: str = "latest",
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        query = db.query(SystemFeedback).filter(SystemFeedback.is_deleted == False)

        if scope == "mine":
            query = query.filter(SystemFeedback.reporter_id == current_user.id)
        elif scope == "upvoted":
            upvoted_subq = db.query(SystemFeedbackUpvote.feedback_id).filter(
                SystemFeedbackUpvote.user_id == current_user.id,
                SystemFeedbackUpvote.is_deleted == False,
            )
            query = query.filter(SystemFeedback.id.in_(upvoted_subq))
        elif scope == "pinned":
            query = query.filter(SystemFeedback.is_pinned == True)
        elif scope == "todo":
            query = query.filter(SystemFeedback.status.in_(["OPEN", "IN_PROGRESS"]))

        if module_code:
            query = query.filter(SystemFeedback.module_code == module_code)
        if category:
            query = query.filter(SystemFeedback.category == category)
        if severity:
            query = query.filter(SystemFeedback.severity == severity)
        if status:
            query = query.filter(SystemFeedback.status == status)
        if reporter_dept and reporter_dept.strip():
            target_dept = reporter_dept.strip()
            empty_dept_cond = or_(
                SystemFeedback.reporter_dept.is_(None),
                SystemFeedback.reporter_dept == "",
                SystemFeedback.reporter_dept == "-",
            )
            if target_dept == "未分配部门":
                unassigned_user_ids = db.query(User.id).filter(
                    User.organize_id.is_(None),
                    or_(User.department.is_(None), User.department == "", User.department == "-"),
                )
                query = query.filter(
                    or_(
                        SystemFeedback.reporter_dept == "未分配部门",
                        empty_dept_cond & SystemFeedback.reporter_id.in_(unassigned_user_ids),
                        empty_dept_cond & SystemFeedback.reporter_id.is_(None),
                    )
                )
            else:
                dept_org_ids = db.query(Organize.id).filter(
                    Organize.name == target_dept, Organize.is_deleted == False
                )
                dept_user_ids = db.query(User.id).filter(
                    or_(User.organize_id.in_(dept_org_ids), User.department == target_dept)
                )
                query = query.filter(
                    or_(
                        SystemFeedback.reporter_dept == target_dept,
                        SystemFeedback.reporter_dept_id.in_(dept_org_ids),
                        empty_dept_cond & SystemFeedback.reporter_id.in_(dept_user_ids),
                    )
                )
        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    SystemFeedback.feedback_no.ilike(kw),
                    SystemFeedback.title.ilike(kw),
                    SystemFeedback.description.ilike(kw),
                    SystemFeedback.reporter_name.ilike(kw),
                )
            )

        if sort_by == "hot":
            order_cols = [
                SystemFeedback.is_pinned.desc(),
                SystemFeedback.upvote_count.desc(),
                SystemFeedback.comment_count.desc(),
                SystemFeedback.id.desc(),
            ]
        elif sort_by == "updated":
            order_cols = [
                SystemFeedback.is_pinned.desc(),
                SystemFeedback.updated_at.desc(),
                SystemFeedback.id.desc(),
            ]
        else:
            order_cols = [
                SystemFeedback.is_pinned.desc(),
                SystemFeedback.created_at.desc(),
                SystemFeedback.id.desc(),
            ]

        total = query.count()
        items = query.order_by(*order_cols).offset((page - 1) * size).limit(size).all()

        item_ids = [item.id for item in items]
        upvoted_ids: set[int] = set()
        if item_ids:
            rows = (
                db.query(SystemFeedbackUpvote.feedback_id)
                .filter(
                    SystemFeedbackUpvote.user_id == current_user.id,
                    SystemFeedbackUpvote.is_deleted == False,
                    SystemFeedbackUpvote.feedback_id.in_(item_ids),
                )
                .all()
            )
            upvoted_ids = {fid for (fid,) in rows}

        return {
            "items": [cls._serialize_item(item, current_user, upvoted_ids) for item in items],
            "total": total,
            "page": page,
            "size": size,
        }

    @staticmethod
    def get_summary(db: Session, current_user: User) -> Dict[str, Any]:
        base_q = db.query(SystemFeedback).filter(SystemFeedback.is_deleted == False)
        total = base_q.count()
        open_count = base_q.filter(SystemFeedback.status == "OPEN").count()
        in_progress_count = base_q.filter(SystemFeedback.status == "IN_PROGRESS").count()
        resolved_count = base_q.filter(SystemFeedback.status == "RESOLVED").count()
        closed_count = base_q.filter(SystemFeedback.status == "CLOSED").count()
        blocker_open_count = base_q.filter(
            SystemFeedback.severity == "BLOCKER",
            SystemFeedback.status.in_(["OPEN", "IN_PROGRESS"]),
        ).count()
        my_submitted_count = base_q.filter(SystemFeedback.reporter_id == current_user.id).count()
        pinned_count = base_q.filter(SystemFeedback.is_pinned == True).count()

        module_rows = (
            db.query(SystemFeedback.module_code, func.count(SystemFeedback.id))
            .filter(SystemFeedback.is_deleted == False)
            .group_by(SystemFeedback.module_code)
            .all()
        )
        by_module = dict(module_rows)

        return {
            "total": total,
            "open_count": open_count,
            "in_progress_count": in_progress_count,
            "resolved_count": resolved_count,
            "closed_count": closed_count,
            "blocker_open_count": blocker_open_count,
            "my_submitted_count": my_submitted_count,
            "pinned_count": pinned_count,
            "by_module": by_module,
            "can_view_dept_stats": FeedbackService._is_admin(db, current_user),
        }

    @classmethod
    def get_detail(cls, db: Session, feedback_id: int, current_user: User) -> Dict[str, Any]:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        upvoted = (
            db.query(SystemFeedbackUpvote.id)
            .filter(
                SystemFeedbackUpvote.feedback_id == fb.id,
                SystemFeedbackUpvote.user_id == current_user.id,
                SystemFeedbackUpvote.is_deleted == False,
            )
            .first()
        )
        active_comments = [c for c in fb.comments if not c.is_deleted]
        data = FeedbackDetailOut.model_validate(fb).model_dump()
        cls._fill_reporter_dept_fallback(data, fb)
        data["has_upvoted"] = bool(upvoted)
        data["is_mine"] = fb.reporter_id == current_user.id
        data["comments"] = [FeedbackCommentOut.model_validate(c).model_dump() for c in active_comments]
        return data

    @classmethod
    def toggle_upvote(cls, db: Session, feedback_id: int, current_user: User) -> Dict[str, Any]:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        record = (
            db.query(SystemFeedbackUpvote)
            .filter(
                SystemFeedbackUpvote.feedback_id == fb.id,
                SystemFeedbackUpvote.user_id == current_user.id,
            )
            .first()
        )
        if record:
            if record.is_deleted:
                record.is_deleted = False
                record.updated_by = current_user.username
                has_upvoted = True
            else:
                record.is_deleted = True
                record.updated_by = current_user.username
                has_upvoted = False
        else:
            db.add(
                SystemFeedbackUpvote(
                    feedback_id=fb.id,
                    user_id=current_user.id,
                    created_by=current_user.username,
                    updated_by=current_user.username,
                )
            )
            has_upvoted = True

        db.flush()
        active_count = (
            db.query(SystemFeedbackUpvote)
            .filter(
                SystemFeedbackUpvote.feedback_id == fb.id,
                SystemFeedbackUpvote.is_deleted == False,
            )
            .count()
        )
        fb.upvote_count = active_count
        fb.updated_by = current_user.username
        db.commit()
        db.refresh(fb)

        return {
            "id": fb.id,
            "upvote_count": fb.upvote_count,
            "has_upvoted": has_upvoted,
        }

    @classmethod
    def add_comment(
        cls,
        db: Session,
        feedback_id: int,
        payload: FeedbackCommentCreate,
        current_user: User,
    ) -> Dict[str, Any]:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        author_name = current_user.name or current_user.username
        if cls._is_admin(db, current_user):
            author_role = "ADMIN"
        elif current_user.id == fb.reporter_id:
            author_role = "REPORTER"
        else:
            author_role = "STAFF"

        attachments_data = [item.model_dump() for item in payload.attachments[:MAX_ATTACHMENTS_PER_ITEM]]
        comment = SystemFeedbackComment(
            feedback_id=fb.id,
            author_id=current_user.id,
            author_name=author_name,
            author_role=author_role,
            comment_type="COMMENT",
            content=payload.content.strip(),
            attachments=attachments_data,
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(comment)
        db.flush()
        fb.comment_count = (
            db.query(SystemFeedbackComment)
            .filter(SystemFeedbackComment.feedback_id == fb.id, SystemFeedbackComment.is_deleted == False)
            .count()
        )
        fb.updated_by = current_user.username
        db.commit()
        db.refresh(comment)

        notify_ids = [uid for uid in {fb.reporter_id, fb.assignee_id} if uid and uid != current_user.id]
        if notify_ids:
            cls._notify_users_safe(
                db=db,
                target_user_ids=notify_ids,
                title=f"💬【反馈新回复】{fb.feedback_no} {fb.title}",
                content=(
                    f"**回复人**：{author_name}\n\n"
                    f"**回复内容**：\n{comment.content[:300]}"
                ),
                msg_type="SYSTEM",
                priority="NORMAL",
                link_url=f"/feedbacks?id={fb.id}",
                sender_name="系统问题反馈台",
            )

        return FeedbackCommentOut.model_validate(comment).model_dump()

    @classmethod
    def manage_feedback(
        cls,
        db: Session,
        feedback_id: int,
        payload: FeedbackManageUpdate,
        current_user: User,
    ) -> Dict[str, Any]:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        operator_name = current_user.name or current_user.username
        logs: List[str] = []
        old_status = fb.status
        newly_assigned_id: Optional[int] = None

        if payload.status is not None and payload.status != fb.status:
            if payload.status == "REJECTED":
                final_note = payload.resolution_note if payload.resolution_note is not None else fb.resolution_note
                if not final_note or not final_note.strip():
                    raise BasePlatformException(
                        code=11006,
                        msg="标记为不采纳或重复问题时，必须填写处理结论/原因说明",
                    )
            old_label = STATUS_LABELS.get(fb.status, fb.status)
            new_label = STATUS_LABELS.get(payload.status, payload.status)
            fb.status = payload.status
            if payload.status == "RESOLVED":
                fb.resolved_at = datetime.now()
            elif payload.status == "CLOSED":
                fb.closed_at = datetime.now()
            logs.append(f"状态变更：{old_label} → {new_label}")

        if payload.assignee_id is not None and payload.assignee_id != fb.assignee_id:
            if payload.assignee_id == 0:
                fb.assignee_id = None
                fb.assignee_name = None
                logs.append("取消指派处理人")
            else:
                target_user = (
                    db.query(User)
                    .filter(User.id == payload.assignee_id, User.is_deleted == False, User.is_active == True)
                    .first()
                )
                if not target_user:
                    raise BasePlatformException(code=11004, msg=f"目标处理人 ID={payload.assignee_id} 不存在或已停用")
                fb.assignee_id = target_user.id
                fb.assignee_name = target_user.name or target_user.username
                newly_assigned_id = target_user.id
                logs.append(f"指派处理人：{fb.assignee_name}")

        if payload.is_pinned is not None and payload.is_pinned != fb.is_pinned:
            fb.is_pinned = payload.is_pinned
            logs.append("置顶为常见问题 (FAQ)" if payload.is_pinned else "取消常见问题置顶")

        if payload.severity is not None and payload.severity != fb.severity:
            fb.severity = payload.severity
            logs.append(f"调整严重度：{SEVERITY_LABELS.get(payload.severity, payload.severity)}")

        if payload.category is not None and payload.category != fb.category:
            fb.category = payload.category
            logs.append(f"调整分类：{payload.category}")

        if payload.module_code is not None and payload.module_code != fb.module_code:
            fb.module_code = payload.module_code
            logs.append(f"调整所属模块：{MODULE_LABELS.get(payload.module_code, payload.module_code)}")

        if payload.resolution_note is not None:
            clean_note = payload.resolution_note.strip()
            if clean_note != (fb.resolution_note or ""):
                fb.resolution_note = clean_note
                if clean_note:
                    logs.append(f"处理结论：{clean_note}")

        if logs:
            comment_type = "RESOLUTION" if fb.status in ("RESOLVED", "REJECTED", "CLOSED") else "STATUS_CHANGE"
            db.add(
                SystemFeedbackComment(
                    feedback_id=fb.id,
                    author_id=current_user.id,
                    author_name=operator_name,
                    author_role="ADMIN" if cls._is_admin(db, current_user) else "STAFF",
                    comment_type=comment_type,
                    content="；".join(logs),
                    attachments=[],
                    created_by=current_user.username,
                    updated_by=current_user.username,
                )
            )
            db.flush()
            fb.comment_count = (
                db.query(SystemFeedbackComment)
                .filter(SystemFeedbackComment.feedback_id == fb.id, SystemFeedbackComment.is_deleted == False)
                .count()
            )

        fb.updated_by = current_user.username
        db.commit()
        db.refresh(fb)

        if logs and fb.reporter_id and fb.reporter_id != current_user.id:
            status_changed = fb.status != old_status
            if fb.status == "RESOLVED":
                title_prefix = "✅【问题已修复待确认】"
            elif fb.status == "REJECTED":
                title_prefix = "ℹ️【反馈处理说明】"
            elif status_changed:
                title_prefix = f"🔄【状态更新：{STATUS_LABELS.get(fb.status, fb.status)}】"
            else:
                title_prefix = "🔧【问题处置更新】"
            cls._notify_users_safe(
                db=db,
                target_user_ids=[fb.reporter_id],
                title=f"{title_prefix}{fb.feedback_no} {fb.title}",
                content=(
                    f"**处理人**：{operator_name}\n\n"
                    f"**当前状态**：{STATUS_LABELS.get(fb.status, fb.status)}\n\n"
                    f"**变更记录**：\n" + "；".join(logs)
                ),
                msg_type="SYSTEM",
                priority="NORMAL",
                link_url=f"/feedbacks?id={fb.id}",
                sender_name="系统问题反馈台",
            )

        if newly_assigned_id and newly_assigned_id != current_user.id:
            cls._notify_users_safe(
                db=db,
                target_user_ids=[newly_assigned_id],
                title=f"📌【指派给您】{fb.feedback_no} {fb.title}",
                content=f"{operator_name} 已将该系统反馈指派给您处理，请点击查看详情与现场上下文。",
                msg_type="SYSTEM",
                priority="URGENT" if fb.severity == "BLOCKER" else "NORMAL",
                link_url=f"/feedbacks?id={fb.id}",
                sender_name="系统问题反馈台",
            )

        return cls.get_detail(db, fb.id, current_user)

    @classmethod
    def confirm_feedback(
        cls,
        db: Session,
        feedback_id: int,
        payload: FeedbackConfirmRequest,
        current_user: User,
    ) -> Dict[str, Any]:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        is_admin = cls._is_admin(db, current_user)
        if fb.reporter_id != current_user.id and not is_admin:
            raise BasePlatformException(
                code=11005,
                msg="仅问题提报人本人或系统管理员可执行确认关闭 / 重新打开操作",
            )

        operator_name = current_user.name or current_user.username
        extra_comment = f"（说明：{payload.comment.strip()}）" if payload.comment and payload.comment.strip() else ""

        if payload.action == "CLOSE":
            fb.status = "CLOSED"
            fb.closed_at = datetime.now()
            log_text = f"提报人确认问题已解决并关闭工单{extra_comment}"
        else:
            fb.status = "OPEN"
            fb.closed_at = None
            log_text = f"问题未完全解决，提报人重新打开工单{extra_comment}"

        db.add(
            SystemFeedbackComment(
                feedback_id=fb.id,
                author_id=current_user.id,
                author_name=operator_name,
                author_role="ADMIN" if is_admin else "REPORTER",
                comment_type="STATUS_CHANGE",
                content=log_text,
                attachments=[],
                created_by=current_user.username,
                updated_by=current_user.username,
            )
        )
        db.flush()
        fb.comment_count = (
            db.query(SystemFeedbackComment)
            .filter(SystemFeedbackComment.feedback_id == fb.id, SystemFeedbackComment.is_deleted == False)
            .count()
        )
        fb.updated_by = current_user.username
        db.commit()
        db.refresh(fb)

        if payload.action == "REOPEN":
            notify_ids = set(cls._get_admin_user_ids(db))
            if fb.assignee_id:
                notify_ids.add(fb.assignee_id)
            cls._notify_users_safe(
                db=db,
                target_user_ids=sorted(notify_ids),
                title=f"🔁【问题重开】{fb.feedback_no} {fb.title}",
                content=f"**操作人**：{operator_name}\n\n{log_text}",
                msg_type="ALERT",
                priority="URGENT",
                link_url=f"/feedbacks?id={fb.id}",
                sender_name="系统问题反馈台",
            )

        return cls.get_detail(db, fb.id, current_user)

    @classmethod
    def soft_delete_feedback(cls, db: Session, feedback_id: int, current_user: User) -> bool:
        fb = cls._get_feedback_or_raise(db, feedback_id)
        fb.is_deleted = True
        fb.updated_by = current_user.username
        db.commit()
        return True

    @staticmethod
    def list_assignable_users(db: Session) -> List[Dict[str, Any]]:
        users = (
            db.query(User)
            .filter(User.is_deleted == False, User.is_active == True)
            .order_by(User.id.asc())
            .all()
        )
        return [
            {
                "id": u.id,
                "name": u.name or u.username,
                "username": u.username,
                "department": u.organize.name if u.organize else (u.department or ""),
                "role": u.role,
            }
            for u in users
        ]

    @staticmethod
    def get_department_stats(
        db: Session,
        year: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        module_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        """仅限管理员：按提报员工所属部门汇总反馈数量与质量指标（用于内部复盘与年度评优）"""
        year_rows = (
            db.query(extract("year", SystemFeedback.created_at))
            .filter(SystemFeedback.is_deleted == False)
            .distinct()
            .all()
        )
        available_years = sorted({int(y) for (y,) in year_rows if y is not None} | {datetime.now().year}, reverse=True)

        query = db.query(SystemFeedback).filter(SystemFeedback.is_deleted == False)
        if year is not None:
            query = query.filter(
                SystemFeedback.created_at >= datetime(year, 1, 1),
                SystemFeedback.created_at < datetime(year + 1, 1, 1),
            )
        if start_date is not None:
            query = query.filter(SystemFeedback.created_at >= datetime.combine(start_date, datetime.min.time()))
        if end_date is not None:
            query = query.filter(SystemFeedback.created_at <= datetime.combine(end_date, datetime.max.time()))
        if module_code:
            query = query.filter(SystemFeedback.module_code == module_code)

        feedbacks = query.order_by(SystemFeedback.created_at.desc()).all()

        all_orgs = db.query(Organize).filter(Organize.is_deleted == False).all()
        org_map = {org.id: org for org in all_orgs}
        org_by_name = {org.name: org.id for org in all_orgs}

        reporter_ids = {fb.reporter_id for fb in feedbacks if fb.reporter_id is not None}
        user_map = (
            {u.id: u for u in db.query(User).filter(User.id.in_(reporter_ids)).all()}
            if reporter_ids
            else {}
        )

        buckets: Dict[str, Dict[str, Any]] = {}
        active_reporters_all: set[Any] = set()

        for fb in feedbacks:
            user = user_map.get(fb.reporter_id) if fb.reporter_id else None
            snap_dept = (fb.reporter_dept or "").strip()
            dept_id = fb.reporter_dept_id

            if snap_dept and snap_dept != "-":
                dept_name = snap_dept
                if dept_id is None:
                    dept_id = org_by_name.get(dept_name)
            elif dept_id and dept_id in org_map:
                dept_name = org_map[dept_id].name
            elif user and user.organize_id and user.organize_id in org_map:
                dept_id = user.organize_id
                dept_name = org_map[user.organize_id].name
            elif user and user.department and user.department.strip() not in ("", "-"):
                dept_name = user.department.strip()
                dept_id = org_by_name.get(dept_name)
            else:
                dept_name = "未分配部门"
                dept_id = None

            parent_dept_name = None
            if dept_id and dept_id in org_map and org_map[dept_id].parent_id in org_map:
                parent_dept_name = org_map[org_map[dept_id].parent_id].name

            bucket = buckets.get(dept_name)
            if not bucket:
                bucket = {
                    "dept_id": dept_id,
                    "dept_name": dept_name,
                    "parent_dept_name": parent_dept_name,
                    "total_count": 0,
                    "valid_count": 0,
                    "bug_count": 0,
                    "blocker_count": 0,
                    "suggestion_count": 0,
                    "resolved_or_closed_count": 0,
                    "rejected_count": 0,
                    "total_upvotes": 0,
                    "reporter_keys": set(),
                    "last_submitted_dt": None,
                }
                buckets[dept_name] = bucket

            bucket["total_count"] += 1
            if fb.status != "REJECTED":
                bucket["valid_count"] += 1
            else:
                bucket["rejected_count"] += 1

            if fb.category == "BUG":
                bucket["bug_count"] += 1
            if fb.severity == "BLOCKER":
                bucket["blocker_count"] += 1
            if fb.category in ("FEATURE", "UX"):
                bucket["suggestion_count"] += 1
            if fb.status in ("RESOLVED", "CLOSED"):
                bucket["resolved_or_closed_count"] += 1

            bucket["total_upvotes"] += int(fb.upvote_count or 0)
            rep_key = fb.reporter_id or fb.reporter_name
            bucket["reporter_keys"].add(rep_key)
            active_reporters_all.add(rep_key)

            if bucket["last_submitted_dt"] is None or (fb.created_at and fb.created_at > bucket["last_submitted_dt"]):
                bucket["last_submitted_dt"] = fb.created_at

        valid_feedbacks_total = sum(b["valid_count"] for b in buckets.values())
        sorted_buckets = sorted(
            buckets.values(),
            key=lambda b: (
                -b["valid_count"],
                -b["total_count"],
                -b["total_upvotes"],
                -(b["bug_count"] + b["blocker_count"]),
                b["dept_name"],
            ),
        )

        items: List[Dict[str, Any]] = []
        for idx, b in enumerate(sorted_buckets, start=1):
            last_dt = b["last_submitted_dt"]
            items.append(
                {
                    "rank": idx,
                    "dept_id": b["dept_id"],
                    "dept_name": b["dept_name"],
                    "parent_dept_name": b["parent_dept_name"],
                    "total_count": b["total_count"],
                    "valid_count": b["valid_count"],
                    "bug_count": b["bug_count"],
                    "blocker_count": b["blocker_count"],
                    "suggestion_count": b["suggestion_count"],
                    "resolved_or_closed_count": b["resolved_or_closed_count"],
                    "rejected_count": b["rejected_count"],
                    "total_upvotes": b["total_upvotes"],
                    "active_reporters_count": len(b["reporter_keys"]),
                    "share_pct": round((b["valid_count"] / valid_feedbacks_total) * 100, 1)
                    if valid_feedbacks_total > 0
                    else 0.0,
                    "last_submitted_at": last_dt.strftime("%Y-%m-%d %H:%M:%S") if last_dt else None,
                }
            )

        return {
            "total_departments": len(items),
            "total_feedbacks": len(feedbacks),
            "valid_feedbacks": valid_feedbacks_total,
            "active_reporters_total": len(active_reporters_all),
            "total_upvotes": sum(b["total_upvotes"] for b in buckets.values()),
            "available_years": available_years,
            "items": items,
        }

    @classmethod
    def export_department_stats_csv(
        cls,
        db: Session,
        year: Optional[int] = None,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        module_code: Optional[str] = None,
    ) -> str:
        stats = cls.get_department_stats(
            db=db,
            year=year,
            start_date=start_date,
            end_date=end_date,
            module_code=module_code,
        )
        buf = io.StringIO()
        buf.write("\ufeff")
        writer = csv.writer(buf)
        writer.writerow(
            [
                "排名",
                "所属部门",
                "上级组织",
                "总提报数",
                "有效问题数(剔除不采纳)",
                "有效占比(%)",
                "Bug数",
                "阻断问题数",
                "优化建议/体验数",
                "已解决/闭环数",
                "不采纳/重复数",
                "同事+1赞总数",
                "参与提报人数",
                "最近提报时间",
            ]
        )
        for row in stats["items"]:
            writer.writerow(
                [
                    row["rank"],
                    row["dept_name"],
                    row["parent_dept_name"] or "-",
                    row["total_count"],
                    row["valid_count"],
                    row["share_pct"],
                    row["bug_count"],
                    row["blocker_count"],
                    row["suggestion_count"],
                    row["resolved_or_closed_count"],
                    row["rejected_count"],
                    row["total_upvotes"],
                    row["active_reporters_count"],
                    row["last_submitted_at"] or "-",
                ]
            )
        return buf.getvalue()
