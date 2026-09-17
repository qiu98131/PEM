import mimetypes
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
from app.core.deps import get_current_user_flexible, require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.document import Document, DocumentAnnotation, DocumentRevision
from app.models.user import User
from app.schemas.doc_distribution import (
    DocDistributionCreate,
    GenerateWorkOrdersRequest,
)
from app.schemas.document import (
    CADBOMExtractOut,
    CADBOMExtractRequest,
    CADCheckInRequest,
    CADCheckOutRequest,
    CADUndoCheckOutRequest,
    DocumentAnnotationCreate,
    DocumentAnnotationOut,
    DocumentAnnotationUpdate,
    DocumentApprovalRequest,
    DocumentCloneForProjectRequest,
    DocumentCompareOut,
    DocumentCompareVersionItem,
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
        query = query.filter(
            (Document.doc_code.ilike(kw)) |
            (Document.doc_name.ilike(kw)) |
            (Document.project_no.ilike(kw)) |
            (Document.customer_name.ilike(kw))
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


@router.post("/{doc_id}/revise", summary="图文档改版派生新版本")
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


@router.post("/{doc_id}/revisions/{rev_id}/approve-flow", summary="推进图文档会签审批流节点 (工艺->标准化->主管批准->自动发布锁定)")
def approve_doc_flow(
    doc_id: int,
    rev_id: int,
    action: str = Query("PASS", description="PASS(同意) 或 REJECT(驳回)"),
    comment: Optional[str] = Query("", description="签审意见"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    result = DocumentService.approve_workflow_node(
        db=db,
        doc_id=doc_id,
        rev_id=rev_id,
        action=action,
        comment=comment,
        user=current_user
    )
    return success_response(data=result, msg=result.get("msg", "审批推进成功"))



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
        "is_previewable": inspect_info["is_previewable"],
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

    if rev.lifecycle_state == "RELEASED":
        raise PLMException(20005, f"图文档版本 [Rev {rev.revision}] 已发布锁定，禁止更改伴生模型！")

    original_name = file.filename or "model.glb"
    _, ext = os.path.splitext(original_name)
    ext = ext.lower()
    if ext not in [".glb", ".gltf", ".stl"]:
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
    secure_url = f"/api/v1/documents/file/{unique_name}"

    rev.companion_3d_url = secure_url
    if not rev.preview_url:
        rev.preview_url = secure_url
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()
    db.commit()

    return success_response(
        data={
            "doc_id": doc.id,
            "rev_id": rev.id,
            "companion_3d_url": secure_url,
            "file_name": original_name,
            "file_size": file_size,
        },
        msg="伴生 3D 轻量化模型上传并关联成功！"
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
        approver_id=req.approver_id
    )
    return success_response(data=flow_res, msg=f"图文档版本 [Rev {rev.revision}] 审批流发起成功，当前处于工艺与设计多人会签阶段")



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
    comment: str = Query("会签合格，同意发布", description="审批意见"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    res = DocumentService.approve_workflow_node(
        db=db,
        doc_id=doc_id,
        rev_id=rev_id,
        action=action,
        comment=comment,
        user=current_user
    )
    return success_response(data=res, msg=res.get("msg", "审批操作执行成功"))


@router.post("/{doc_id}/revisions/{rev_id}/distribute", summary="图纸受控发放至指定部门/车间并正式发布生效")
def distribute_document_revision(
    doc_id: int,
    rev_id: int,
    req: DocumentDistributeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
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

# ==================== 阶段 2.3: 图纸在线审图标注 (Drawing Markup / Annotation) ====================

@router.get("/{doc_id}/annotations", summary="获取指定图纸版本的审图标注列表")
def list_document_annotations(
    doc_id: int,
    doc_revision_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到")

    query = db.query(DocumentAnnotation).filter(
        DocumentAnnotation.document_id == doc_id,
        DocumentAnnotation.is_deleted == False
    )
    if doc_revision_id:
        query = query.filter(DocumentAnnotation.doc_revision_id == doc_revision_id)
    else:
        if doc.current_revision_id:
            query = query.filter(DocumentAnnotation.doc_revision_id == doc.current_revision_id)

    annotations = query.order_by(DocumentAnnotation.id.asc()).all()
    return success_response(
        data=[DocumentAnnotationOut.model_validate(a).model_dump() for a in annotations],
        msg=f"已成功加载 {len(annotations)} 条图面审图标注"
    )


@router.post("/{doc_id}/annotations", summary="在图面指定位置新增审图标注 (画圈/框选/批注)")
def create_document_annotation(
    doc_id: int,
    req: DocumentAnnotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到")

    rev = db.query(DocumentRevision).filter(
        DocumentRevision.id == req.doc_revision_id,
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False
    ).first()
    if not rev:
        raise PLMException(20002, "指定的图纸版本未找到")

    if rev.lifecycle_state in ["RELEASED", "OBSOLETE"]:
        raise PLMException(20005, f"图纸版本 [Rev {rev.revision}] 处于 [{rev.lifecycle_state}] 归档锁定状态，禁止追加或修改图面批注！")

    anno = DocumentAnnotation(
        document_id=doc.id,
        doc_revision_id=rev.id,
        annotation_type=req.annotation_type or "RECT",
        coord_x=req.coord_x,
        coord_y=req.coord_y,
        width=req.width or 0.1,
        height=req.height or 0.05,
        content=req.content,
        color=req.color or "#F56C6C",
        status=req.status or "OPEN",
        created_by=current_user.name
    )
    db.add(anno)
    db.commit()
    db.refresh(anno)

    return success_response(data=DocumentAnnotationOut.model_validate(anno).model_dump(), msg="图面批注已成功登记")


@router.put("/annotations/{annotation_id}", summary="修改审图标注或标记整改已闭环 (RESOLVED)")
def update_document_annotation(
    annotation_id: int,
    req: DocumentAnnotationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    anno = db.query(DocumentAnnotation).filter(
        DocumentAnnotation.id == annotation_id,
        DocumentAnnotation.is_deleted == False
    ).first()
    if not anno:
        raise PLMException(20002, "指定的审图标注未找到")

    rev = db.query(DocumentRevision).filter(DocumentRevision.id == anno.doc_revision_id).first()
    if rev and rev.lifecycle_state in ["RELEASED", "OBSOLETE"]:
        raise PLMException(20005, "所属图纸版本已发布锁定，批注历史只读不可修改！")

    if req.content is not None:
        anno.content = req.content
    if req.color is not None:
        anno.color = req.color
    if req.status is not None:
        anno.status = req.status
    if req.coord_x is not None:
        anno.coord_x = req.coord_x
    if req.coord_y is not None:
        anno.coord_y = req.coord_y
    if req.width is not None:
        anno.width = req.width
    if req.height is not None:
        anno.height = req.height

    anno.updated_by = current_user.name
    anno.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(anno)

    return success_response(data=DocumentAnnotationOut.model_validate(anno).model_dump(), msg="标注更新成功")


@router.delete("/annotations/{annotation_id}", summary="删除图面审图标注")
def delete_document_annotation(
    annotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    anno = db.query(DocumentAnnotation).filter(
        DocumentAnnotation.id == annotation_id,
        DocumentAnnotation.is_deleted == False
    ).first()
    if not anno:
        raise PLMException(20002, "指定的审图标注未找到")

    rev = db.query(DocumentRevision).filter(DocumentRevision.id == anno.doc_revision_id).first()
    if rev and rev.lifecycle_state in ["RELEASED", "OBSOLETE"]:
        raise PLMException(20005, "所属图纸版本已发布锁定，历史批注不可删除！")

    anno.is_deleted = True
    anno.updated_by = current_user.name
    anno.updated_at = datetime.utcnow()
    db.commit()
    return success_response(data={"deleted_id": annotation_id}, msg="标注已删除")


# ==================== 阶段 2.3: 图纸多版本比对 (Drawing Version Comparison) ====================

@router.get("/{doc_id}/compare", summary="获取图文档两个版本的并排比对数据 (Side-by-Side & Overlay Diff)")
def compare_document_versions(
    doc_id: int,
    base_rev_id: Optional[int] = Query(None, description="基准版本ID (如 Rev A)"),
    compare_rev_id: Optional[int] = Query(None, description="对比版本ID (如 Rev B)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, "指定的图文档未找到")

    all_revs = db.query(DocumentRevision).filter(
        DocumentRevision.document_id == doc_id,
        DocumentRevision.is_deleted == False
    ).order_by(DocumentRevision.id.desc()).all()

    if len(all_revs) < 2 and (not base_rev_id or not compare_rev_id):
        raise PLMException(20008, "该图文档历史版本少于 2 个，无法执行多版本并排比对！")

    if compare_rev_id:
        rev_compare = next((r for r in all_revs if r.id == compare_rev_id), None)
    else:
        rev_compare = all_revs[0]

    if base_rev_id:
        rev_base = next((r for r in all_revs if r.id == base_rev_id), None)
    else:
        rev_base = all_revs[1] if len(all_revs) > 1 else all_revs[0]

    if not rev_base or not rev_compare:
        raise PLMException(20002, "指定的比对版本不存在")

    def _to_version_item(r: DocumentRevision) -> DocumentCompareVersionItem:
        return DocumentCompareVersionItem(
            revision_id=r.id,
            revision=r.revision,
            lifecycle_state=r.lifecycle_state,
            file_name=r.file_name,
            file_path=r.file_path,
            preview_url=r.preview_url,
            companion_3d_url=r.companion_3d_url,
            file_ext=r.file_ext,
            change_order_no=r.change_order_no,
            effective_date=r.effective_date,
            notes=r.notes,
            created_at=r.created_at,
            created_by=r.created_by
        )

    out = DocumentCompareOut(
        document_id=doc.id,
        doc_code=doc.doc_code,
        doc_name=doc.doc_name,
        base_version=_to_version_item(rev_base),
        compare_version=_to_version_item(rev_compare)
    )
    return success_response(data=out.model_dump(), msg="版本比对元数据获取成功")


# ==================== 阶段 2.3: CAD 客户端集成预留接口 (CAD Integration Ready) ====================

@router.post("/cad/check-out", summary="CAD客户端集成: 独占检出锁定图纸版本 (防并发修改冲突)")
def cad_check_out(
    req: CADCheckOutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.doc_code == req.doc_code, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, f"图纸编码 [{req.doc_code}] 不存在")

    rev = doc.current_revision
    if not rev:
        raise PLMException(20002, "该图纸尚未初始化任何工程版本")

    if rev.is_locked and rev.locked_by != current_user.name:
        raise PLMException(20005, f"图纸已被设计员 [{rev.locked_by}] 于 {rev.locked_at} 独占检出锁定，请勿并发冲突改图！")

    rev.is_locked = True
    rev.locked_by = current_user.name
    rev.locked_at = datetime.utcnow()
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()
    db.commit()

    return success_response(
        data={
            "doc_code": doc.doc_code,
            "revision": rev.revision,
            "file_name": rev.file_name,
            "file_path": rev.file_path,
            "locked_by": rev.locked_by,
            "locked_at": rev.locked_at
        },
        msg=f"图纸 [{doc.doc_code}] (Rev {rev.revision}) 检出锁定成功！您可以安全在 CAD 本地编辑。"
    )


@router.post("/cad/check-in", summary="CAD客户端集成: 检入图纸并解除锁定 (上传新图样并自动关联)")
def cad_check_in(
    req: CADCheckInRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:create"))
):
    doc = db.query(Document).filter(Document.doc_code == req.doc_code, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, f"图纸编码 [{req.doc_code}] 不存在")

    rev = doc.current_revision
    if not rev:
        raise PLMException(20002, "该图纸缺少基础版本")

    rev.is_locked = False
    rev.locked_by = None
    rev.locked_at = None
    rev.file_name = req.file_name
    rev.file_path = req.file_path
    rev.file_size = req.file_size or rev.file_size
    rev.file_ext = req.file_ext or rev.file_ext
    rev.file_hash = req.file_hash or rev.file_hash
    rev.cad_software = req.cad_software or rev.cad_software
    if req.preview_url:
        rev.preview_url = req.preview_url
    if req.companion_3d_url:
        rev.companion_3d_url = req.companion_3d_url
    if req.notes:
        rev.notes = (rev.notes or "") + f"\n[CAD检入说明]: {req.notes}"

    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()
    db.commit()

    return success_response(
        data=_serialize_document(doc),
        msg=f"图纸 [{doc.doc_code}] 已由 CAD 客户端成功检入！独占锁已释放。"
    )


@router.post("/cad/undo-check-out", summary="CAD客户端集成: 放弃检出并解锁")
def cad_undo_check_out(
    req: CADUndoCheckOutRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    doc = db.query(Document).filter(Document.doc_code == req.doc_code, Document.is_deleted == False).first()
    if not doc:
        raise PLMException(20002, f"图纸编码 [{req.doc_code}] 不存在")

    rev = doc.current_revision
    if not rev:
        raise PLMException(20002, "该图纸缺少基础版本")

    rev.is_locked = False
    rev.locked_by = None
    rev.locked_at = None
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()
    db.commit()

    return success_response(data={"doc_code": doc.doc_code, "is_locked": False}, msg="已撤销检出并成功释放独占锁")


@router.post("/cad/bom-extract", summary="CAD客户端集成: 逆向解析装配 CAD 清单为标准 BOM 候选树")
def cad_bom_extract(
    req: CADBOMExtractRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    from app.models.material import Material
    matched_count = 0
    unmatched_count = 0

    for item in req.items:
        clean_code = item.item_code.strip()
        mat = db.query(Material).filter(Material.code == clean_code, Material.is_deleted == False).first()
        if mat:
            matched_count += 1
            if not item.item_name:
                item.item_name = mat.name
            if not item.unit:
                item.unit = mat.unit or "件"
        else:
            unmatched_count += 1

    out = CADBOMExtractOut(
        total_extracted=len(req.items),
        matched_materials=matched_count,
        unmatched_materials=unmatched_count,
        items=req.items
    )
    return success_response(
        data=out.model_dump(),
        msg=f"CAD 装配清单提取完成！共解析 {len(req.items)} 项子件，匹配存量物料库 {matched_count} 项，引导规范建档 {unmatched_count} 项。"
    )


# ==================== 成套技术资料编制受控发放与车间工单联动 ====================

@router.get("/tech-packages/seq/next-dist-no", summary="获取建议成套发放单号 DIST-(T|P)YYNNN-XX")
def get_next_distribution_no(
    job_no: str = Query(..., description="非标作业号，例如 T26012"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    next_no = DocumentService.get_next_dist_no(db=db, job_no=job_no)
    return success_response(data={"job_no": job_no.strip().upper(), "next_dist_no": next_no})


@router.post("/tech-packages/distribute", summary="成套技术资料受控发放（加盖受控章并联动车间工单）")
def batch_distribute_tech_package(
    req: DocDistributionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:edit"))
):
    res = DocumentService.batch_distribute_tech_package(
        db=db,
        user=current_user,
        job_no=req.job_no,
        title=req.title,
        target_depts=req.target_depts,
        items=[it.model_dump() for it in req.items],
        dist_no=req.dist_no,
        dist_type=req.dist_type or "TECH_PACKAGE",
        remark=req.remark,
        auto_generate_work_orders=req.auto_generate_work_orders
    )
    return success_response(data=res, msg=res.get("msg", "技术资料成套受控发放成功"))


@router.post("/tech-packages/generate-work-orders", summary="根据受控发放单明细联动生成车间工单")
def generate_work_orders_from_distribution(
    req: GenerateWorkOrdersRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:create"))
):
    res = DocumentService.generate_work_orders_from_distribution(
        db=db,
        dist_id=req.dist_id,
        user=current_user,
        target_depts=req.target_depts
    )
    return success_response(data=res, msg=f"成功根据发放单生成/更新 {len(res)} 笔生产工单")


@router.get("/tech-packages/distributions/list", summary="分页查询成套技术资料发放单台账")
def list_doc_distributions(
    job_no: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.list_distributions(
        db=db,
        job_no=job_no,
        status=status,
        page=page,
        size=size
    )
    return success_response(data=res)


@router.get("/tech-packages/distributions/{dist_id}", summary="获取成套技术资料发放单详情与关联工单")
def get_doc_distribution_detail(
    dist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.get_distribution_detail(db=db, dist_id=dist_id)
    return success_response(data=res)


@router.get("/tech-packages/{job_no}", summary="获取某非标作业号成套技术资料包（图纸与技术通知单）")
def get_tech_data_package(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.get_tech_data_package(db=db, job_no=job_no)
    return success_response(data=res)


