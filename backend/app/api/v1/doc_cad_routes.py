from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.document import Document, DocumentAnnotation, DocumentRevision
from app.models.user import User
from app.schemas.document import (
    CADBOMExtractOut,
    CADBOMExtractRequest,
    CADCheckInRequest,
    CADCheckOutRequest,
    CADUndoCheckOutRequest,
    DocumentAnnotationCreate,
    DocumentAnnotationOut,
    DocumentAnnotationUpdate,
    DocumentCompareOut,
    DocumentCompareVersionItem,
    DocumentRevisionOut,
)

router = APIRouter()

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
        width=req.width if req.width is not None else 0.1,
        height=req.height if req.height is not None else 0.05,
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

    if rev.lifecycle_state == "RELEASED":
        raise PLMException(
            20005,
            f"当前图文档版本 [Rev {rev.revision}] 已发布锁定，禁止直接检出修改！请先执行改版 (Revise) 派生新草稿版本。"
        )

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

    if rev.is_locked and rev.locked_by and rev.locked_by != current_user.name:
        raise PLMException(20005, f"图纸已被设计员 [{rev.locked_by}] 独占检出锁定，非锁持有人禁止强行检入覆盖！")

    if rev.lifecycle_state == "RELEASED":
        new_rev_str = req.new_revision.strip() if req.new_revision else None
        if not new_rev_str or new_rev_str == rev.revision:
            raise PLMException(
                20005,
                f"当前图文档版本 [Rev {rev.revision}] 已发布锁定，禁止原地检入覆盖！请先在系统改版或指定新版本号 (new_revision)。"
            )
        # 检查目标版本号是否已存在
        exist_rev = db.query(DocumentRevision).filter(
            DocumentRevision.document_id == doc.id,
            DocumentRevision.revision == new_rev_str,
            DocumentRevision.is_deleted == False
        ).first()
        if exist_rev:
            raise PLMException(20001, f"图文档版本号 [Rev {new_rev_str}] 已存在，请更换新版本号")

        rev.is_current = False
        new_rev = DocumentRevision(
            document_id=doc.id,
            revision=new_rev_str,
            lifecycle_state="DRAFT",
            drawing_stage=doc.drawing_stage or "STANDARD",
            temp_status=doc.temp_status,
            project_no=doc.project_no,
            customer_name=doc.customer_name,
            file_name=req.file_name,
            file_path=req.file_path,
            file_size=req.file_size or rev.file_size,
            file_ext=req.file_ext or rev.file_ext,
            file_hash=req.file_hash or rev.file_hash,
            cad_software=req.cad_software or rev.cad_software,
            cad_drawing_type=rev.cad_drawing_type,
            preview_url=req.preview_url or rev.preview_url,
            companion_3d_url=req.companion_3d_url or rev.companion_3d_url,
            notes=f"[CAD升版检入 Rev {new_rev_str}]: {req.notes or '由CAD客户端检入自动升版'}",
            is_current=True,
            is_locked=False,
            created_by=current_user.name
        )
        db.add(new_rev)
        db.flush()
        doc.current_revision_id = new_rev.id
        doc.updated_by = current_user.name
        doc.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(doc)
        return success_response(
            data=_serialize_document(doc),
            msg=f"图纸 [{doc.doc_code}] 已自动派生新版本 [Rev {new_rev_str}] 并完成检入！"
        )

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


