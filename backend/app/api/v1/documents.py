import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.document import Document, DocumentRevision
from app.models.user import User
from app.schemas.document import (
    DocumentCreate,
    DocumentReleaseRequest,
    DocumentReviseRequest,
    DocumentRevisionOut,
    DocumentUpdate,
)

router = APIRouter(prefix="/documents", tags=["PLM 图文档一等公民管理"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "uploads", "documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _serialize_document(doc: Document) -> dict:
    """序列化 Document 对象主档及其当前有效工程版本"""
    rev = doc.current_revision
    return {
        "id": doc.id,
        "doc_code": doc.doc_code,
        "doc_name": doc.doc_name,
        "doc_type": doc.doc_type,
        "security_level": doc.security_level,
        "status": doc.status,
        "notes": doc.notes,
        "current_revision_id": doc.current_revision_id,
        "current_revision": DocumentRevisionOut.model_validate(rev).model_dump() if rev else None,
        # 兼容扁平工程属性
        "revision": rev.revision if rev else "A",
        "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
        "file_name": rev.file_name if rev else None,
        "file_path": rev.file_path if rev else None,
        "file_size": rev.file_size if rev else 0,
        "file_ext": rev.file_ext if rev else None,
        "preview_url": rev.preview_url if rev else None,
        "change_order_no": rev.change_order_no if rev else None,
        "effective_date": rev.effective_date if rev else None,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
        "created_by": doc.created_by,
        "updated_by": doc.updated_by,
        "is_deleted": doc.is_deleted,
    }


@router.get("", summary="分页获取图文档主数据列表")
def list_documents(
    doc_type: Optional[str] = None,
    security_level: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    query = db.query(Document).filter(Document.is_deleted == False)
    if doc_type:
        query = query.filter(Document.doc_type == doc_type)
    if security_level:
        query = query.filter(Document.security_level == security_level)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (Document.doc_code.ilike(kw)) |
            (Document.doc_name.ilike(kw))
        )

    total = query.count()
    items = query.order_by(Document.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [_serialize_document(d) for d in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/options", summary="获取图文档快捷下拉选项 (供物料主数据关联使用)")
def get_document_options(
    doc_type: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    query = db.query(Document).filter(Document.is_deleted == False, Document.status == 1)
    if doc_type:
        query = query.filter(Document.doc_type == doc_type)
    docs = query.order_by(Document.id.desc()).limit(200).all()

    options = []
    for d in docs:
        rev = d.current_revision
        options.append({
            "id": d.id,
            "doc_code": d.doc_code,
            "doc_name": d.doc_name,
            "doc_type": d.doc_type,
            "security_level": d.security_level,
            "revision": rev.revision if rev else "A",
            "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
            "file_name": rev.file_name if rev else None,
            "file_path": rev.file_path if rev else None,
        })
    return success_response(data=options)


@router.post("", summary="创建图文档对象主档 (自动初始化首版 Revision A)")
def create_document(
    doc_in: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:create"))
):
    code_clean = doc_in.doc_code.strip()
    exist = db.query(Document).filter(
        Document.doc_code == code_clean,
        Document.is_deleted == False
    ).first()
    if exist:
        raise PLMException(20001, f"图文档编码 [{code_clean}] 已存在，请勿重复创建")

    # 1. 创建文档主对象 (Document Master)
    doc = Document(
        doc_code=code_clean,
        doc_name=doc_in.doc_name.strip(),
        doc_type=doc_in.doc_type or "2D_CAD",
        security_level=doc_in.security_level or "INTERNAL",
        status=doc_in.status if doc_in.status is not None else 1,
        notes=doc_in.notes,
        created_by=current_user.name
    )
    db.add(doc)
    db.flush()

    # 2. 自动生成首版工程设计版本 (Document Revision A)
    initial_rev_code = doc_in.revision or "A"
    initial_state = doc_in.lifecycle_state or "DRAFT"
    rev = DocumentRevision(
        document_id=doc.id,
        revision=initial_rev_code,
        lifecycle_state=initial_state,
        file_name=doc_in.file_name,
        file_path=doc_in.file_path,
        file_size=doc_in.file_size or 0,
        file_ext=doc_in.file_ext,
        preview_url=doc_in.preview_url,
        change_order_no=doc_in.change_order_no,
        effective_date=doc_in.effective_date or (datetime.utcnow() if initial_state == "RELEASED" else None),
        notes="首发初始版本",
        is_current=True,
        created_by=current_user.name
    )
    db.add(rev)
    db.flush()

    # 3. 关联当前生效版本
    doc.current_revision_id = rev.id
    db.commit()
    db.refresh(doc)

    return success_response(data=_serialize_document(doc), msg="图文档主档及初始版本创建成功")


@router.get("/{doc_id}", summary="获取图文档详情 (含版本链列表)")
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    data = _serialize_document(doc)
    revisions = db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False
    ).order_by(DocumentRevision.id.desc()).all()
    data["revisions"] = [DocumentRevisionOut.model_validate(r).model_dump() for r in revisions]

    return success_response(data=data)


@router.get("/{doc_id}/revisions", summary="获取图文档全生命周期版本链流水")
def list_document_revisions(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    revisions = db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False
    ).order_by(DocumentRevision.id.desc()).all()

    return success_response(data=[DocumentRevisionOut.model_validate(r).model_dump() for r in revisions])


@router.put("/{doc_id}", summary="更新图文档 (若当前版本已发布则锁定文件与工程属性)")
def update_document(
    doc_id: int,
    doc_in: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    # 1. 更新主档信息
    if doc_in.doc_name is not None:
        doc.doc_name = doc_in.doc_name.strip()
    if doc_in.doc_type is not None:
        doc.doc_type = doc_in.doc_type
    if doc_in.security_level is not None:
        doc.security_level = doc_in.security_level
    if doc_in.status is not None:
        doc.status = doc_in.status
    if doc_in.notes is not None:
        doc.notes = doc_in.notes

    # 2. 检查版本文件属性是否有修改
    file_fields_changed = any([
        doc_in.file_name is not None,
        doc_in.file_path is not None,
        doc_in.file_size is not None,
        doc_in.file_ext is not None,
        doc_in.preview_url is not None,
        doc_in.change_order_no is not None,
    ])

    if file_fields_changed:
        rev = doc.current_revision
        if not rev:
            rev = DocumentRevision(
                document_id=doc.id,
                revision="A",
                lifecycle_state="DRAFT",
                is_current=True,
                created_by=current_user.name
            )
            db.add(rev)
            db.flush()
            doc.current_revision_id = rev.id

        if rev.lifecycle_state == "RELEASED":
            raise PLMException(
                20005,
                f"当前图文档版本 [Rev {rev.revision}] 已发布锁定，禁止原地修改文件！请使用'改版 (Revise)'派生新版本。"
            )

        if doc_in.file_name is not None:
            rev.file_name = doc_in.file_name
        if doc_in.file_path is not None:
            rev.file_path = doc_in.file_path
        if doc_in.file_size is not None:
            rev.file_size = doc_in.file_size
        if doc_in.file_ext is not None:
            rev.file_ext = doc_in.file_ext
        if doc_in.preview_url is not None:
            rev.preview_url = doc_in.preview_url
        if doc_in.change_order_no is not None:
            rev.change_order_no = doc_in.change_order_no
        rev.updated_by = current_user.name
        rev.updated_at = datetime.utcnow()

    doc.updated_by = current_user.name
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    return success_response(data=_serialize_document(doc), msg="图文档数据更新成功")


@router.post("/{doc_id}/revise", summary="对标 Teamcenter Revise: 图文档改版派生新版本")
def revise_document(
    doc_id: int,
    req: DocumentReviseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    new_rev_code = req.new_revision.strip()

    # 唯一性检查
    exist_rev = db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.revision == new_rev_code,
        DocumentRevision.is_deleted == False
    ).first()
    if exist_rev:
        raise PLMException(20006, f"版本 [{new_rev_code}] 已存在，请勿重复创建")

    base_rev = doc.current_revision

    new_rev = DocumentRevision(
        document_id=doc.id,
        revision=new_rev_code,
        lifecycle_state="DRAFT",
        file_name=req.file_name if req.file_name is not None else (base_rev.file_name if base_rev else None),
        file_path=req.file_path if req.file_path is not None else (base_rev.file_path if base_rev else None),
        file_size=req.file_size if req.file_size is not None else (base_rev.file_size if base_rev else 0),
        file_ext=req.file_ext if req.file_ext is not None else (base_rev.file_ext if base_rev else None),
        preview_url=req.preview_url if req.preview_url is not None else (base_rev.preview_url if base_rev else None),
        change_order_no=req.change_order_no or f"ECO-{datetime.now().strftime('%Y%m%d%H%M')}",
        notes=req.notes or f"基于版本 Rev {base_rev.revision if base_rev else 'A'} 改版派生",
        is_current=True,
        created_by=current_user.name
    )
    db.add(new_rev)
    db.flush()

    # 历史版本 is_current = False
    db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.id != new_rev.id
    ).update({"is_current": False})

    doc.current_revision_id = new_rev.id
    doc.updated_by = current_user.name
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    return success_response(
        data=_serialize_document(doc),
        msg=f"成功派生新图纸版本 [Rev {new_rev_code}]！新版本当前处于草稿状态，上传新图纸后可发布生效。"
    )


@router.post("/{doc_id}/revisions/{rev_id}/release", summary="发布图文档版本 (冻结锁定)")
def release_document_revision(
    doc_id: int,
    rev_id: int,
    req: DocumentReleaseRequest = DocumentReleaseRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    rev = db.query(DocumentRevision).filter(
        DocumentRevision.id == rev_id,
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False
    ).first()
    if not rev:
        raise PLMException(20007, "指定的图文档版本未找到")

    if rev.lifecycle_state == "RELEASED":
        raise PLMException(20008, f"版本 [Rev {rev.revision}] 已经是已发布状态，无需重复发布")

    rev.lifecycle_state = "RELEASED"
    rev.effective_date = req.effective_date or datetime.utcnow()
    if req.change_order_no:
        rev.change_order_no = req.change_order_no
    rev.is_current = True
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()

    # 同文档其他版本 is_current = False
    db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.id != rev.id
    ).update({"is_current": False})

    doc.current_revision_id = rev.id
    doc.updated_by = current_user.name
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    return success_response(
        data=_serialize_document(doc),
        msg=f"图文档版本 [Rev {rev.revision}] 已成功发布生效并已锁定！"
    )


@router.post("/upload", summary="上传图纸/技术文档物理文件")
async def upload_document_file(
    file: UploadFile = File(...),
    current_user: User = Depends(require_permission("plm:doc:create"))
):
    original_name = file.filename or "unknown_file"
    _, ext = os.path.splitext(original_name)
    ext = ext.lower()

    # 生成安全物理文件名
    unique_name = f"{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, unique_name)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)
    relative_url = f"/uploads/documents/{unique_name}"

    return success_response(data={
        "file_name": original_name,
        "file_path": relative_url,
        "file_size": file_size,
        "file_ext": ext,
        "preview_url": relative_url if ext in [".png", ".jpg", ".jpeg", ".pdf"] else None
    }, msg="图文档文件上传成功")


@router.get("/file/{filename}", summary="安全下载/预览图纸文件")
def download_file(
    filename: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="请求的图纸文件不存在")
    return FileResponse(file_path, filename=safe_filename)


@router.delete("/{doc_id}", summary="软删除图文档对象及其全部版本")
def delete_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:delete"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")

    doc.is_deleted = True
    doc.updated_by = current_user.name
    doc.updated_at = datetime.utcnow()

    db.query(DocumentRevision).filter(DocumentRevision.document_id == doc_id).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    db.commit()
    return success_response(data={"deleted_id": doc_id}, msg="图文档已成功软删除")
