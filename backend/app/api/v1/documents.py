import mimetypes
import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.api.v1.doc_cad_routes import router as doc_cad_router
from app.api.v1.doc_package_routes import router as doc_package_router
from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user_flexible, require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.doc_borrow import DocBorrow
from app.models.doc_distribution import DocDistribution
from app.models.document import Document, DocumentRevision
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.schemas.document import (
    DocumentApprovalRequest,
    DocumentBorrowCreate,
    DocumentCloneForProjectRequest,
    DocumentCreate,
    DocumentCreateMaterialRequest,
    DocumentDistributeRequest,
    DocumentPromoteRequest,
    DocumentReactivateRequest,
    DocumentReleaseRequest,
    DocumentReviseRequest,
    DocumentRevisionOut,
    DocumentShelveRequest,
    DocumentUpdate,
)
from app.services.document_service import DocumentService

router = APIRouter(prefix="/documents", tags=["PLM 图文档一等公民管理"])

UPLOAD_DIR = os.path.join(settings.UPLOAD_DIR, "documents")
os.makedirs(UPLOAD_DIR, exist_ok=True)


def _serialize_document(doc: Document) -> dict:
    """序列化 Document 对象主档及其当前有效工程版本"""
    rev = doc.current_revision
    return {
        "id": doc.id,
        "doc_code": doc.doc_code,
        "doc_name": doc.doc_name,
        "doc_type": doc.doc_type,
        "drawing_stage": doc.drawing_stage,
        "temp_status": doc.temp_status,
        "project_id": doc.project_id,
        "project_no": doc.project_no,
        "customer_name": doc.customer_name,
        "prototype_source_id": doc.prototype_source_id,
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
        "file_hash": rev.file_hash if rev else None,
        "cad_software": rev.cad_software if rev else "CAXA",
        "cad_drawing_type": rev.cad_drawing_type if rev else "PART_DRAWING",
        "preview_url": rev.preview_url if rev else None,
        "companion_3d_url": rev.companion_3d_url if rev else None,
        "flow_instance_id": rev.flow_instance_id if rev else None,
        "change_order_no": rev.change_order_no if rev else None,
        "effective_date": rev.effective_date if rev else None,
        "distribute_depts": rev.distribute_depts if rev else [],
        "sign_records": rev.sign_records if rev else None,
        "is_locked": rev.is_locked if rev else False,
        "locked_by": rev.locked_by if rev else None,
        "locked_at": rev.locked_at if rev else None,
        "created_at": doc.created_at,
        "updated_at": doc.updated_at,
        "created_by": doc.created_by,
        "updated_by": doc.updated_by,
        "is_deleted": doc.is_deleted,
    }


@router.get("", summary="分页获取图文档主数据列表")
def list_documents(
    doc_type: Optional[str] = None,
    drawing_stage: Optional[str] = None,
    temp_status: Optional[str] = None,
    project_no: Optional[str] = None,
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
    if drawing_stage:
        query = query.filter(Document.drawing_stage == drawing_stage)
    if temp_status:
        query = query.filter(Document.temp_status == temp_status)
    if project_no:
        query = query.filter(Document.project_no.ilike(f"%{project_no.strip()}%"))
    if security_level:
        query = query.filter(Document.security_level == security_level)
    if keyword:
        kw = f"%{keyword.strip()}%"
        # 图号 / 关联物料 / 文件名存在版本行与物料版本行中，不在 Document 主档上，
        # 必须用 EXISTS 子查询覆盖，否则搜图号、文件名、编制人永远返回 0 条。
        file_name_sub = select(DocumentRevision.document_id).where(
            DocumentRevision.is_deleted == False,
            DocumentRevision.file_name.ilike(kw),
        )
        drawing_no_sub = select(ItemRevision.document_id).where(
            ItemRevision.is_deleted == False,
            ItemRevision.document_id.isnot(None),
            ItemRevision.drawing_no.ilike(kw),
        )
        material_sub = (
            select(ItemRevision.document_id)
            .join(Material, Material.id == ItemRevision.item_id)
            .where(
                ItemRevision.is_deleted == False,
                ItemRevision.document_id.isnot(None),
                or_(Material.code.ilike(kw), Material.name.ilike(kw)),
            )
        )
        query = query.filter(
            or_(
                Document.doc_code.ilike(kw),
                Document.doc_name.ilike(kw),
                Document.project_no.ilike(kw),
                Document.customer_name.ilike(kw),
                Document.created_by.ilike(kw),
                Document.notes.ilike(kw),
                Document.id.in_(file_name_sub),
                Document.id.in_(drawing_no_sub),
                Document.id.in_(material_sub),
            )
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


@router.get("/distribution-departments", summary="获取图纸受控发放目标部门与工段候选列表")
def get_distribution_departments(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    from app.models.dictionary import DictionaryData, DictionaryType
    from app.models.organize import Organize

    depts = db.query(Organize).filter(
        Organize.is_deleted == False,
        Organize.category.in_(["DEPARTMENT", "WORKSHOP"])
    ).order_by(Organize.sort_order.asc(), Organize.id.asc()).all()

    dept_list = []
    for d in depts:
        if d.name not in ["离职人员", "退休人员"]:
            dept_list.append({
                "id": d.id,
                "name": d.name,
                "code": d.code,
                "category": d.category,
                "manager_name": d.manager_name
            })

    # MES 标准工作中心工段
    work_center_type = db.query(DictionaryType).filter(DictionaryType.code == "mes_work_center", DictionaryType.is_deleted == False).first()
    wc_list = []
    if work_center_type:
        wcs = db.query(DictionaryData).filter(DictionaryData.type_id == work_center_type.id, DictionaryData.is_deleted == False).order_by(DictionaryData.sort_order.asc()).all()
        wc_list = [w.label for w in wcs]

    return success_response(data={
        "departments": dept_list,
        "work_centers": wc_list
    })


@router.get("/next-task-no", summary="获取最新非标作业号编号 (T/P+年份+三位流水)")
def get_next_task_no(
    is_part: bool = Query(False, description="是否为配件 (True: P前缀, False: T前缀)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    task_no = DocumentService.generate_next_custom_task_no(db, is_part=is_part)
    return success_response(data={"task_no": task_no, "is_part": is_part})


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
    stage = doc_in.drawing_stage or "STANDARD"
    temp_st = doc_in.temp_status or ("ACTIVE" if stage == "TEMPORARY" else None)
    doc = Document(
        doc_code=code_clean,
        doc_name=doc_in.doc_name.strip(),
        doc_type=doc_in.doc_type or "2D_CAD",
        drawing_stage=stage,
        temp_status=temp_st,
        project_id=doc_in.project_id,
        project_no=doc_in.project_no,
        customer_name=doc_in.customer_name,
        prototype_source_id=doc_in.prototype_source_id,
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
        drawing_stage=stage,
        temp_status=temp_st,
        project_no=doc_in.project_no,
        customer_name=doc_in.customer_name,
        file_name=doc_in.file_name,
        file_path=doc_in.file_path,
        file_size=doc_in.file_size or 0,
        file_ext=doc_in.file_ext,
        file_hash=doc_in.file_hash,
        cad_software=doc_in.cad_software or "CAXA",
        cad_drawing_type=doc_in.cad_drawing_type or "PART_DRAWING",
        preview_url=doc_in.preview_url,
        companion_3d_url=doc_in.companion_3d_url,
        flow_instance_id=doc_in.flow_instance_id,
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

    # 4. 图物同码自动关联
    DocumentService.auto_link_material_by_code(db, doc, rev)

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
    if doc_in.drawing_stage is not None:
        doc.drawing_stage = doc_in.drawing_stage
    if doc_in.temp_status is not None:
        doc.temp_status = doc_in.temp_status
    if doc_in.project_id is not None:
        doc.project_id = doc_in.project_id
    if doc_in.project_no is not None:
        doc.project_no = doc_in.project_no
    if doc_in.customer_name is not None:
        doc.customer_name = doc_in.customer_name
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
        doc_in.file_hash is not None,
        doc_in.cad_software is not None,
        doc_in.cad_drawing_type is not None,
        doc_in.preview_url is not None,
        doc_in.companion_3d_url is not None,
        doc_in.change_order_no is not None,
    ])

    if file_fields_changed:
        rev = doc.current_revision
        if not rev:
            rev = DocumentRevision(
                document_id=doc.id,
                revision="A",
                lifecycle_state="DRAFT",
                drawing_stage=doc.drawing_stage,
                temp_status=doc.temp_status,
                project_no=doc.project_no,
                customer_name=doc.customer_name,
                is_current=True,
                created_by=current_user.name
            )
            db.add(rev)
            db.flush()
            doc.current_revision_id = rev.id

        if rev.lifecycle_state == "RELEASED":
            raise PLMException(
                20005,
                f"当前图文档版本 [Rev {rev.revision}] 已发布锁定，禁止原地修改文件！请使用'改版'派生新版本。"
            )

        if doc_in.file_name is not None:
            rev.file_name = doc_in.file_name
        if doc_in.file_path is not None:
            rev.file_path = doc_in.file_path
        if doc_in.file_size is not None:
            rev.file_size = doc_in.file_size
        if doc_in.file_ext is not None:
            rev.file_ext = doc_in.file_ext
        if doc_in.file_hash is not None:
            rev.file_hash = doc_in.file_hash
        if doc_in.cad_software is not None:
            rev.cad_software = doc_in.cad_software
        if doc_in.cad_drawing_type is not None:
            rev.cad_drawing_type = doc_in.cad_drawing_type
        if doc_in.preview_url is not None:
            rev.preview_url = doc_in.preview_url
        if doc_in.companion_3d_url is not None:
            rev.companion_3d_url = doc_in.companion_3d_url
        if doc_in.change_order_no is not None:
            rev.change_order_no = doc_in.change_order_no
        rev.updated_by = current_user.name
        rev.updated_at = datetime.utcnow()

    doc.updated_by = current_user.name
    doc.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(doc)

    return success_response(data=_serialize_document(doc), msg="图文档数据更新成功")


@router.post("/{doc_id}/revise", summary="图文档改版派生新版本 (支持试制/临时图纸小改快审直达)")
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

    # 小改快审红线校验：仅试制 (PROTOTYPE) 与临时非标 (TEMPORARY) 允许，定型图 (STANDARD) 拦截 20016
    if req.is_fast_track:
        DocumentService.assert_fast_track_allowed(doc, base_rev)
        if req.auto_submit_approval:
            effective_file_path = req.file_path if req.file_path is not None else (base_rev.file_path if base_rev else None)
            if not effective_file_path:
                raise PLMException(20012, "发起小改快审前请先上传新版物理图纸文件（CAD 或 PDF）。")

    default_order_prefix = "ERRATA" if req.is_fast_track else "ECO"
    new_rev = DocumentRevision(
        document_id=doc.id,
        revision=new_rev_code,
        lifecycle_state="DRAFT",
        drawing_stage=doc.drawing_stage,
        temp_status=doc.temp_status,
        project_no=doc.project_no,
        customer_name=doc.customer_name,
        file_name=req.file_name if req.file_name is not None else (base_rev.file_name if base_rev else None),
        file_path=req.file_path if req.file_path is not None else (base_rev.file_path if base_rev else None),
        file_size=req.file_size if req.file_size is not None else (base_rev.file_size if base_rev else 0),
        file_ext=req.file_ext if req.file_ext is not None else (base_rev.file_ext if base_rev else None),
        file_hash=req.file_hash if req.file_hash is not None else (base_rev.file_hash if base_rev else None),
        cad_software=req.cad_software if req.cad_software is not None else (base_rev.cad_software if base_rev else "CAXA"),
        cad_drawing_type=req.cad_drawing_type if req.cad_drawing_type is not None else (base_rev.cad_drawing_type if base_rev else "PART_DRAWING"),
        preview_url=req.preview_url if req.preview_url is not None else (base_rev.preview_url if base_rev else None),
        companion_3d_url=req.companion_3d_url if req.companion_3d_url is not None else (base_rev.companion_3d_url if base_rev else None),
        change_order_no=req.change_order_no or f"{default_order_prefix}-{datetime.now().strftime('%Y%m%d%H%M')}",
        notes=req.notes or f"基于版本 Rev {base_rev.revision if base_rev else 'A'} {'轻微勘误派生' if req.is_fast_track else '改版派生'}",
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
    db.refresh(new_rev)

    if req.is_fast_track and req.auto_submit_approval:
        target_depts = req.redistribute_depts
        if target_depts is None and req.auto_redistribute and base_rev and base_rev.distribute_depts:
            target_depts = list(base_rev.distribute_depts)
        flow_res = DocumentService.submit_for_approval(
            db=db,
            doc=doc,
            rev=new_rev,
            user=current_user,
            notes=req.notes,
            approver_id=req.approver_id,
            fast_track=True,
            auto_redistribute=req.auto_redistribute,
            redistribute_depts=target_depts
        )
        db.refresh(doc)
        payload = _serialize_document(doc)
        payload["fast_track_submitted"] = True
        payload["flow_result"] = flow_res
        return success_response(
            data=payload,
            msg=f"⚡ 已派生小版本 [Rev {new_rev_code}] 并直达技术部主管小改快审！"
        )

    payload = _serialize_document(doc)
    payload["fast_track_submitted"] = False
    return success_response(
        data=payload,
        msg=f"成功派生新图纸版本 [Rev {new_rev_code}]！新版本当前处于草稿状态，上传新图纸后可发布生效。"
    )


@router.post("/{doc_id}/shelve", summary="临时非标图纸交付封存休眠")
def shelve_document(
    doc_id: int,
    req: DocumentShelveRequest = DocumentShelveRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = DocumentService.shelve_temporary_document(db, doc_id, current_user, reason=req.reason)
    return success_response(data=_serialize_document(doc), msg="临时图纸已成功封存休眠！已暂停车间投料调用。")


@router.post("/{doc_id}/reactivate", summary="临时图纸同类非标再来单【唤醒再启用】")
def reactivate_document(
    doc_id: int,
    req: DocumentReactivateRequest = DocumentReactivateRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = DocumentService.reactivate_temporary_document(
        db,
        doc_id=doc_id,
        user=current_user,
        project_id=req.project_id,
        project_no=req.project_no,
        customer_name=req.customer_name,
        notes=req.notes
    )
    return success_response(data=_serialize_document(doc), msg="临时图纸已成功唤醒并重新启用！")


@router.post("/{doc_id}/promote", summary="试制图纸验证合格【申请转定型】")
def promote_document(
    doc_id: int,
    req: DocumentPromoteRequest = DocumentPromoteRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = DocumentService.promote_prototype_to_standard(
        db,
        doc_id=doc_id,
        user=current_user,
        new_doc_code=req.new_doc_code,
        notes=req.notes,
        auto_link_material=req.auto_link_material if req.auto_link_material is not None else True
    )
    return success_response(data=_serialize_document(doc), msg="试制图纸已成功转为定型量产图纸！")


@router.post("/{doc_id}/clone-project", summary="以图改图【派生新项目临时非标图】")
def clone_document_for_project(
    doc_id: int,
    req: DocumentCloneForProjectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:create"))
):
    new_doc = DocumentService.clone_temporary_document_for_project(
        db,
        source_doc_id=doc_id,
        user=current_user,
        target_project_id=req.target_project_id,
        target_project_no=req.target_project_no,
        target_customer_name=req.target_customer_name,
        new_doc_code=req.new_doc_code,
        new_doc_name=req.new_doc_name,
        notes=req.notes
    )
    return success_response(data=_serialize_document(new_doc), msg="成功派生新项目临时图纸！")


@router.post("/{doc_id}/create-material", summary="非标图纸进主物料档案库 (成本核算建档)")
def create_material_for_custom_document(
    doc_id: int,
    req: DocumentCreateMaterialRequest = DocumentCreateMaterialRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    result = DocumentService.create_or_link_custom_material(
        db,
        doc_id=doc_id,
        user=current_user,
        is_product=req.is_product or False,
        is_blank=req.is_blank or False,
        unit_no=req.unit_no,
        custom_code=req.custom_code
    )
    return success_response(data=result, msg=f"非标主物料 [{result['material_code']}] 建档与关联成功！")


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

    # 图物同码自动关联
    DocumentService.auto_link_material_by_code(db, doc, rev)

    db.commit()
    db.refresh(doc)

    return success_response(
        data=_serialize_document(doc),
        msg=f"图文档版本 [Rev {rev.revision}] 已成功发布生效并已锁定！"
    )


@router.post("/upload", summary="上传图纸/技术文档物理文件 (含CAD规范校验与SHA256计算)")
async def upload_document_file(
    file: UploadFile = File(...),
    doc_code: Optional[str] = Query(None, description="绑定的图文档编码"),
    current_user: User = Depends(require_permission("plm:doc:create"))
):
    original_name = file.filename or "unknown_file"
    _, ext = os.path.splitext(original_name)
    ext = ext.lower()

    # 1. 执行 CAD 与文件名入库规范校验 (拦截带版次号的不规范命名)
    inspect_info = DocumentService.validate_cad_naming_and_inspect(original_name, doc_code)

    # 2. 生成安全物理文件名并持久化存储
    unique_name = f"{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, unique_name)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 针对 3D 模型 (.glb, .stl) 进行物理完整性与非空校验
    try:
        if ext.lower() in (".glb", ".stl"):
            DocumentService.validate_3d_model_file(dest_path, ext)
    except Exception:
        if os.path.exists(dest_path):
            try:
                os.remove(dest_path)
            except OSError:
                pass
        raise

    # 针对 PDF 文件执行元数据脱敏 (清除 Windows 虚拟打印机/CAXA 自动注入的本地磁盘路径如 C:\Users\...)
    if ext == ".pdf":
        DocumentService.sanitize_pdf_local_paths(dest_path, original_name)

    file_size = os.path.getsize(dest_path)
    relative_url = f"/uploads/documents/{unique_name}"
    secure_file_url = f"/api/v1/documents/file/{unique_name}"

    # 3. 计算 SHA256 哈希值
    file_hash = DocumentService.calculate_file_hash(dest_path)

    return success_response(data={
        "file_name": original_name,
        "file_path": relative_url,
        "file_size": file_size,
        "file_ext": ext,
        "file_hash": file_hash,
        "cad_software": inspect_info["cad_software"],
        "cad_drawing_type": inspect_info["cad_drawing_type"],
        "suggested_doc_type": inspect_info["suggested_doc_type"],
        "suggested_doc_code": inspect_info["suggested_doc_code"],
        "preview_url": secure_file_url if inspect_info["is_previewable"] else None,
        "companion_3d_url": secure_file_url if inspect_info["is_3d_model"] else None,
        "is_previewable": inspect_info["is_previewable"],
        "is_3d_model": inspect_info["is_3d_model"],
        "is_cad": inspect_info["is_cad"]
    }, msg="图纸文件规范校验通过，上传成功")


@router.get("/file/{filename}", summary="安全下载/预览图纸文件 (含密级卡控与全鉴权)")
def download_file(
    filename: str,
    disposition: str = Query("inline", description="inline 用于在线查图，attachment 用于文件下载"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_flexible)
):
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(UPLOAD_DIR, safe_filename)
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="请求的图纸文件不存在")

    # 1. RBAC 权限校验 (plm:doc:view)
    user_roles = [r.role_code for r in current_user.roles] if hasattr(current_user, "roles") and current_user.roles else []
    if current_user.role:
        user_roles.append(current_user.role.upper())

    from app.services.permission_service import permission_service
    user_perms_data = permission_service.get_user_permissions(db, current_user.id)
    user_permissions = set(user_perms_data.get("permissions", []))
    is_admin = "ADMIN" in user_roles or "SUPERADMIN" in user_roles or current_user.username == "admin"
    if not is_admin and "plm:doc:view" not in user_permissions and "*:*:*" not in user_permissions:
        raise HTTPException(
            status_code=403,
            detail="无操作权限：当前用户缺少图文档查看权限 [plm:doc:view]"
        )

    # 2. 检查密级卡控: 若图文档密级为 CONFIDENTIAL，非管理员不可下载与查阅
    matched_rev = db.query(DocumentRevision).filter(
        (DocumentRevision.file_path.like(f"%{safe_filename}")) |
        (DocumentRevision.preview_url.like(f"%{safe_filename}")) |
        (DocumentRevision.companion_3d_url.like(f"%{safe_filename}")),
        DocumentRevision.is_deleted == False
    ).first()

    _, safe_ext = os.path.splitext(safe_filename)
    safe_ext_lower = safe_ext.lower()

    real_download_name = safe_filename
    if matched_rev and matched_rev.document:
        doc = matched_rev.document
        if doc.security_level == "CONFIDENTIAL" and not is_admin:
            raise HTTPException(
                status_code=403,
                detail="该图纸为核心商密 (CONFIDENTIAL) 级文件，您的账号权限受控，禁止直接查看或下载原始文件！请联系技术主管。"
            )
        if matched_rev.file_name:
            base_orig_name, orig_ext = os.path.splitext(matched_rev.file_name)
            # 若请求的是伴生预览文件 (如 .pdf)，必须保持其实际文件扩展名，防止因原图纸 .exb 导致浏览器识别为二进制下载流
            if safe_ext_lower == ".pdf":
                real_download_name = f"{base_orig_name}.pdf"
            elif safe_ext_lower in (".glb", ".gltf"):
                real_download_name = f"{base_orig_name}{safe_ext_lower}"
            elif safe_ext_lower == orig_ext.lower():
                real_download_name = matched_rev.file_name
            else:
                real_download_name = f"{base_orig_name}{safe_ext_lower}"

    # 显式推断并设置正确的 Content-Type，确保浏览器预览与下载行为符合预期
    media_type = None
    if safe_ext_lower == ".pdf":
        media_type = "application/pdf"
    elif safe_ext_lower == ".png":
        media_type = "image/png"
    elif safe_ext_lower in (".jpg", ".jpeg"):
        media_type = "image/jpeg"
    elif safe_ext_lower == ".svg":
        media_type = "image/svg+xml"
    elif safe_ext_lower == ".webp":
        media_type = "image/webp"
    elif safe_ext_lower == ".glb":
        media_type = "model/gltf-binary"
    elif safe_ext_lower == ".gltf":
        media_type = "model/gltf+json"
    elif safe_ext_lower == ".stl":
        media_type = "model/stl"
    elif safe_ext_lower in (".html", ".htm"):
        media_type = "text/html; charset=utf-8"
    elif safe_ext_lower == ".json":
        media_type = "application/json"
    else:
        guessed, _ = mimetypes.guess_type(safe_filename)
        media_type = guessed or "application/octet-stream"

    disp_type = disposition if disposition in ("inline", "attachment") else "inline"

    return FileResponse(
        file_path,
        filename=real_download_name,
        media_type=media_type,
        content_disposition_type=disp_type
    )


@router.post("/{doc_id}/revisions/{rev_id}/companion-3d", summary="上传并绑定伴生 3D 轻量化模型 (.glb/.gltf/.stl)")
async def upload_companion_3d_model(
    doc_id: int,
    rev_id: int,
    file: UploadFile = File(...),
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

    if rev.lifecycle_state == "OBSOLETE":
        raise PLMException(20005, f"图文档版本 [Rev {rev.revision}] 已废弃归档，禁止补传伴生模型！")

    if rev.lifecycle_state == "RELEASED" and rev.companion_3d_url:
        raise PLMException(
            20005,
            f"图文档版本 [Rev {rev.revision}] 已发布锁定且已有伴生 3D 模型，禁止原地覆盖！请使用'改版'派生新版本。"
        )

    original_name = file.filename or "model.glb"
    _, ext = os.path.splitext(original_name)
    ext = ext.lower()
    if ext not in DocumentService.MODEL_3D_EXTS:
        raise PLMException(20010, "伴生 3D 轻量化模型格式不合规，仅支持 .glb, .gltf 或 .stl")

    unique_name = f"3d_{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        DocumentService.validate_3d_model_file(dest_path, ext)
    except Exception:
        if os.path.exists(dest_path):
            try:
                os.remove(dest_path)
            except OSError:
                pass
        raise

    file_size = os.path.getsize(dest_path)
    file_hash = DocumentService.calculate_file_hash(dest_path)
    secure_url = f"/api/v1/documents/file/{unique_name}"

    rev.companion_3d_url = secure_url
    # 若该版本尚未绑定任何主物理文件，则一并补齐基础文件元数据；已有主 CAD 文件时严禁篡改主文件
    if not rev.file_path:
        rev.file_path = f"/uploads/documents/{unique_name}"
        rev.file_name = original_name
        rev.file_size = file_size
        rev.file_ext = ext
        rev.file_hash = file_hash
        if rev.is_current:
            DocumentService.auto_link_material_by_code(db, doc, rev)

    now = datetime.utcnow()
    rev.updated_by = current_user.name
    rev.updated_at = now
    doc.updated_by = current_user.name
    doc.updated_at = now
    db.commit()
    db.refresh(rev)
    db.refresh(doc)

    return success_response(
        data={
            "doc_id": doc.id,
            "rev_id": rev.id,
            "is_current": rev.is_current,
            "preview_url": rev.preview_url,
            "companion_3d_url": rev.companion_3d_url,
            "file_name": rev.file_name,
            "file_path": rev.file_path,
            "file_size": rev.file_size,
            "file_ext": rev.file_ext,
            "file_hash": rev.file_hash,
            "document": _serialize_document(doc),
        },
        msg="伴生 3D 轻量化模型上传并关联成功！"
    )


@router.post("/{doc_id}/revisions/{rev_id}/companion-preview", summary="补传并绑定伴生二维在线预览件 (.pdf/图片)")
async def upload_companion_preview(
    doc_id: int,
    rev_id: int,
    file: UploadFile = File(...),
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

    if rev.lifecycle_state == "OBSOLETE":
        raise PLMException(20005, f"图文档版本 [Rev {rev.revision}] 已废弃归档，禁止补传伴生预览件！")

    # 已发布版本允许首次补传缺失（或被 .glb/.stl 等 3D 地址误占）的伴生二维预览件，但不允许覆盖已有受控 2D 预览件
    if rev.lifecycle_state == "RELEASED" and DocumentService.is_2d_preview_url(rev.preview_url):
        raise PLMException(
            20005,
            f"图文档版本 [Rev {rev.revision}] 已发布锁定且已有受控预览件，禁止原地覆盖！请使用'改版'派生新版本。"
        )

    original_name = file.filename or "preview.pdf"
    _, ext = os.path.splitext(original_name)
    ext = ext.lower()
    if ext not in DocumentService.PREVIEW_2D_EXTS:
        raise PLMException(
            20010,
            "伴生二维预览件格式不合规，仅支持 .pdf, .png, .jpg, .jpeg, .svg, .webp"
        )

    unique_name = f"{datetime.now().strftime('%Y%m%d')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(UPLOAD_DIR, unique_name)
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    if ext == ".pdf":
        DocumentService.sanitize_pdf_local_paths(dest_path, original_name)

    file_size = os.path.getsize(dest_path)
    file_hash = DocumentService.calculate_file_hash(dest_path)
    secure_url = f"/api/v1/documents/file/{unique_name}"

    rev.preview_url = secure_url
    # 若该版本尚未绑定任何主物理文件（如存量待补传历史图纸），同步回填基础主文件信息；已有主 CAD 文件时严禁篡改主文件
    if not rev.file_path:
        rev.file_path = f"/uploads/documents/{unique_name}"
        rev.file_name = original_name
        rev.file_size = file_size
        rev.file_ext = ext
        rev.file_hash = file_hash
        if not rev.cad_software or rev.cad_software == "OTHER":
            rev.cad_software = "PDF" if ext == ".pdf" else "IMAGE"
        if rev.is_current:
            DocumentService.auto_link_material_by_code(db, doc, rev)

    now = datetime.utcnow()
    rev.updated_by = current_user.name
    rev.updated_at = now
    doc.updated_by = current_user.name
    doc.updated_at = now
    db.commit()
    db.refresh(rev)
    db.refresh(doc)

    return success_response(
        data={
            "doc_id": doc.id,
            "rev_id": rev.id,
            "is_current": rev.is_current,
            "preview_url": rev.preview_url,
            "companion_3d_url": rev.companion_3d_url,
            "file_name": rev.file_name,
            "file_path": rev.file_path,
            "file_size": rev.file_size,
            "file_ext": rev.file_ext,
            "file_hash": rev.file_hash,
            "document": _serialize_document(doc),
        },
        msg="伴生二维预览件补传并关联成功！"
    )


@router.post("/{doc_id}/revisions/{rev_id}/submit-approval", summary="发起图文档会签与发布审批流")
def submit_document_approval(
    doc_id: int,
    rev_id: int,
    req: DocumentApprovalRequest = DocumentApprovalRequest(),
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

    flow_res = DocumentService.submit_for_approval(
        db=db,
        doc=doc,
        rev=rev,
        user=current_user,
        notes=req.notes,
        reviewer_ids=req.reviewer_ids,
        approver_id=req.approver_id,
        fast_track=req.fast_track,
        auto_redistribute=req.auto_redistribute,
        redistribute_depts=req.redistribute_depts
    )
    msg = (
        f"⚡ 图文档版本 [Rev {rev.revision}] 已进入小改快审通道，直达技术部主管审批！"
        if req.fast_track
        else f"图文档版本 [Rev {rev.revision}] 审批流发起成功，当前处于工艺与设计多人会签阶段"
    )
    return success_response(data=flow_res, msg=msg)



@router.get("/{doc_id}/revisions/{rev_id}/approval-status", summary="查看图文档审批流流转状态并自动同步")
def get_document_approval_status(
    doc_id: int,
    rev_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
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

    status_data = DocumentService.sync_workflow_status(db, doc, rev)
    return success_response(data=status_data)


@router.post("/{doc_id}/revisions/{rev_id}/approve-flow", summary="流转图文档审批节点通过或驳回 (终审自动发布生效)")
def approve_document_flow(
    doc_id: int,
    rev_id: int,
    action: str = Query("PASS", description="PASS(同意) 或 REJECT(驳回)"),
    comment: Optional[str] = Query("会签合格，同意发布", description="审批意见"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    res = DocumentService.approve_workflow_node(
        db=db,
        doc_id=doc_id,
        rev_id=rev_id,
        action=action,
        comment=comment or "会签合格，同意发布",
        user=current_user
    )
    return success_response(data=res, msg=res.get("msg", "审批操作执行成功"))


@router.post("/{doc_id}/revisions/{rev_id}/distribute", summary="图纸受控发放至指定部门/车间并正式发布生效")
def distribute_document_revision(
    doc_id: int,
    rev_id: int,
    req: DocumentDistributeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:distribute"))
):
    res = DocumentService.distribute_document_revision(
        db=db,
        doc_id=doc_id,
        rev_id=rev_id,
        distribute_depts=req.distribute_depts,
        user=current_user,
        notes=req.notes
    )
    return success_response(data=res, msg=res.get("msg", "图纸受控发放成功"))


def _serialize_borrow(b: DocBorrow) -> dict:
    """序列化借阅台账行（含图文档快照）"""
    doc = b.document
    rev = b.doc_revision
    return {
        "id": b.id,
        "borrow_no": b.borrow_no,
        "document_id": b.document_id,
        "doc_revision_id": b.doc_revision_id,
        "doc_code": doc.doc_code if doc else None,
        "doc_name": doc.doc_name if doc else None,
        "revision": rev.revision if rev else None,
        "borrower_id": b.borrower_id,
        "borrower_name": b.borrower_name,
        "borrow_purpose": b.borrow_purpose,
        "expected_return_date": b.expected_return_date,
        "borrow_time": b.borrow_time,
        "return_time": b.return_time,
        "returned_by": b.returned_by,
        "status": b.status,
        "notes": b.notes,
        "created_at": b.created_at,
    }


def _serialize_distribution(d: DocDistribution) -> dict:
    return {
        "id": d.id,
        "dist_no": d.dist_no,
        "job_no": d.job_no,
        "title": d.title,
        "distribute_type": d.distribute_type,
        "target_depts": d.target_depts or [],
        "doc_revisions": d.doc_revisions or [],
        "doc_count": d.doc_count,
        "distributor_name": d.distributor_name,
        "distribute_time": d.distribute_time.strftime("%Y-%m-%d %H:%M:%S") if d.distribute_time else None,
        "status": d.status,
        "notes": d.notes,
    }


@router.get("/distributions/list", summary="分页查询单图受控发放台账")
def list_doc_distributions(
    job_no: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view")),
):
    query = db.query(DocDistribution).filter(DocDistribution.is_deleted == False)
    if job_no:
        query = query.filter(DocDistribution.job_no.ilike(f"%{job_no.strip()}%"))
    total = query.count()
    items = query.order_by(DocDistribution.id.desc()).offset((page - 1) * size).limit(size).all()
    return success_response(data={"items": [_serialize_distribution(d) for d in items], "total": total, "page": page, "size": size})


@router.get("/borrow/list", summary="分页查询图文档借阅台账")
def list_doc_borrows(
    status: Optional[str] = None,
    document_id: Optional[int] = None,
    borrower_id: Optional[int] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:borrow")),
):
    query = db.query(DocBorrow).filter(DocBorrow.is_deleted == False)
    if status:
        query = query.filter(DocBorrow.status == status)
    if document_id:
        query = query.filter(DocBorrow.document_id == document_id)
    if borrower_id:
        query = query.filter(DocBorrow.borrower_id == borrower_id)
    total = query.count()
    items = query.order_by(DocBorrow.id.desc()).offset((page - 1) * size).limit(size).all()
    return success_response(data={"items": [_serialize_borrow(b) for b in items], "total": total, "page": page, "size": size})


@router.post("/{doc_id}/revisions/{rev_id}/borrow", summary="借阅已发布生效的图文档版本")
def borrow_document_revision(
    doc_id: int,
    rev_id: int,
    req: DocumentBorrowCreate = DocumentBorrowCreate(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:borrow")),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到或已被删除")
    rev = db.query(DocumentRevision).filter(
        DocumentRevision.id == rev_id,
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False,
    ).first()
    if not rev:
        raise PLMException(20007, "指定的图文档版本未找到")
    if rev.lifecycle_state != "RELEASED":
        raise PLMException(20016, f"版本 [Rev {rev.revision}] 尚未发布生效，仅已发布图纸可借阅")
    existing = db.query(DocBorrow).filter(
        DocBorrow.document_id == doc_id,
        DocBorrow.doc_revision_id == rev_id,
        DocBorrow.borrower_id == current_user.id,
        DocBorrow.status == "BORROWED",
        DocBorrow.is_deleted == False,
    ).first()
    if existing:
        raise PLMException(20017, f"您已借阅 [{doc.doc_code} Rev {rev.revision}] 且未归还，请先归还后再借")
    borrow = DocBorrow(
        borrow_no=f"BOR-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}",
        document_id=doc.id,
        doc_revision_id=rev.id,
        borrower_id=current_user.id,
        borrower_name=current_user.name,
        borrow_purpose=req.borrow_purpose,
        expected_return_date=req.expected_return_date,
        borrow_time=datetime.now(),
        status="BORROWED",
        notes=req.notes,
        created_by=current_user.name,
    )
    db.add(borrow)
    db.commit()
    db.refresh(borrow)
    return success_response(data=_serialize_borrow(borrow), msg=f"已借阅 [{doc.doc_code} Rev {rev.revision}]，请按期归还")


@router.post("/borrow/{borrow_id}/return", summary="归还借阅的图文档")
def return_doc_borrow(
    borrow_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:borrow")),
):
    borrow = db.query(DocBorrow).filter(DocBorrow.id == borrow_id, DocBorrow.is_deleted == False).first()
    if not borrow:
        raise PLMException(20018, "指定的借阅记录未找到")
    if borrow.status == "RETURNED":
        raise PLMException(20019, "该借阅记录已归还，无需重复归还")
    borrow.status = "RETURNED"
    borrow.return_time = datetime.now()
    borrow.returned_by = current_user.name
    borrow.updated_by = current_user.name
    borrow.updated_at = datetime.now()
    db.commit()
    db.refresh(borrow)
    return success_response(data=_serialize_borrow(borrow), msg=f"借阅单 [{borrow.borrow_no}] 已归还")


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


router.include_router(doc_cad_router)
router.include_router(doc_package_router)
