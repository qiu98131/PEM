import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.tech_notice import (
    TechNoticeCreate,
    TechNoticeReviewRequest,
    TechNoticeUpdate,
)
from app.services.tech_notice_service import TechNoticeService

router = APIRouter(prefix="/plm/tech-notices", tags=["PLM 技术通知单与长周期采购协同"])

TECH_NOTICE_UPLOAD_DIR = os.path.join(settings.UPLOAD_DIR, "plm", "tech_notices")
os.makedirs(TECH_NOTICE_UPLOAD_DIR, exist_ok=True)


@router.post("/upload-attachment", summary="上传技术通知单设计附件或参考资料")
async def upload_tech_notice_attachment(
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("plm:tech_notice:create")),
):
    """上传技术通知单相关附件（工程草图、选型样本、客户技术协议摘录等）"""
    original_name = file.filename or "attachment"
    _, ext = os.path.splitext(original_name)
    saved_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(TECH_NOTICE_UPLOAD_DIR, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)
    download_url = f"/api/v1/plm/tech-notices/attachment-file/{saved_filename}"

    return success_response(
        data={
            "name": original_name,
            "url": download_url,
            "size": file_size,
            "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        msg="附件上传成功",
    )


@router.get("/attachment-file/{filename}", summary="下载或预览技术通知单附件")
def download_tech_notice_attachment(
    filename: str,
    current_user: User = Depends(require_permission("plm:tech_notice:view")),
):
    """安全下载或预览技术通知单附件"""
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(TECH_NOTICE_UPLOAD_DIR, safe_filename)

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="附件文件不存在或已被删除")

    return FileResponse(
        path=file_path,
        filename=safe_filename,
        media_type="application/octet-stream",
    )


@router.get("/next-no", summary="获取当前作业号下下一个建议技术通知单号")
def get_next_notice_no(
    job_no: str = Query(..., description="非标作业号，例如 T26012 或 P26012"),
    dept_type: str = Query("MECH", description="出具部门类型: MECH(技术部/机械) 或 AUTO(技术中心/自动化)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:view")),
):
    """根据非标作业号计算技术通知单编号（如 T26012J-01、T26012J-02）"""
    res = TechNoticeService.get_next_notice_no(db, job_no=job_no, dept_type=dept_type)
    return success_response(data=res.model_dump())


@router.post("", summary="创建技术通知单草稿")
def create_tech_notice(
    payload: TechNoticeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:create")),
):
    """创建技术通知单草稿并提报长周期急购件采购明细"""
    notice = TechNoticeService.create_tech_notice(db, payload=payload, current_user=current_user)
    detail = TechNoticeService.get_tech_notice_detail(db, notice.id)
    return success_response(data=detail.model_dump(), msg="技术通知单创建成功")


@router.get("", summary="分页查询技术通知单列表")
def list_tech_notices(
    job_no: Optional[str] = Query(None, description="按作业号筛选"),
    dept_type: Optional[str] = Query(None, description="按部门类型筛选: MECH / AUTO"),
    status: Optional[str] = Query(None, description="状态: DRAFT / IN_REVIEW / APPROVED / REJECTED"),
    keyword: Optional[str] = Query(None, description="模糊关键字"),
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页大小"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:view")),
):
    """多维条件分页查询技术通知单台账列表"""
    data = TechNoticeService.list_tech_notices(
        db=db,
        job_no=job_no,
        dept_type=dept_type,
        status=status,
        keyword=keyword,
        page=page,
        size=size,
    )
    return success_response(data=data)


@router.get("/{id}", summary="获取技术通知单详情")
def get_tech_notice(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:view")),
):
    """查询单张技术通知单的完整信息及长周期物资明细行"""
    detail = TechNoticeService.get_tech_notice_detail(db, notice_id=id)
    return success_response(data=detail.model_dump())


@router.put("/{id}", summary="编辑修改技术通知单")
def update_tech_notice(
    id: int,
    payload: TechNoticeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:edit")),
):
    """修改技术通知单（仅限草稿 DRAFT 或被驳回 REJECTED 状态）"""
    notice = TechNoticeService.update_tech_notice(db, notice_id=id, payload=payload, current_user=current_user)
    detail = TechNoticeService.get_tech_notice_detail(db, notice.id)
    return success_response(data=detail.model_dump(), msg="技术通知单更新成功")


@router.delete("/{id}", summary="删除技术通知单")
def delete_tech_notice(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:delete")),
):
    """软删除技术通知单（仅限草稿或驳回状态）"""
    TechNoticeService.delete_tech_notice(db, notice_id=id, current_user=current_user)
    return success_response(data={"id": id}, msg="技术通知单已删除")


@router.post("/{id}/submit", summary="提交技术通知单审核")
def submit_tech_notice(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:edit")),
):
    """提审技术通知单，并向主管（机械->陈建，自动化->邱富彬）派发钉钉待办"""
    res = TechNoticeService.submit_tech_notice(db, notice_id=id, current_user=current_user)
    return success_response(data=res, msg=res["msg"])


@router.post("/{id}/review", summary="主管审批技术通知单")
def review_tech_notice(
    id: int,
    payload: TechNoticeReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:tech_notice:approve")),
):
    """
    部门主管审批技术通知单：
    - 销项主管钉钉待办
    - PASS：通过并自动向物保部（唐波）派发长周期采购钉钉待办
    - REJECT：驳回退回编制人修改
    """
    res = TechNoticeService.review_tech_notice(
        db=db,
        notice_id=id,
        req=payload,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])
