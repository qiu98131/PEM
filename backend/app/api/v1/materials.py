from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.schemas.material import (
    ItemRevisionOut,
    MaterialCreate,
    MaterialReleaseRequest,
    MaterialReviseRequest,
    MaterialUpdate,
)

router = APIRouter(prefix="/materials", tags=["物料主数据与版本链(PLM)"])


def _serialize_material(mat: Material) -> dict:
    """辅助序列化 Material 对象及其当前生效 Revision 属性"""
    rev = mat.current_revision
    doc = rev.document if rev else None
    doc_rev = rev.doc_revision if rev else None

    # 优先使用受控 Document 属性
    resolved_drawing_no = doc.doc_code if doc else (rev.drawing_no if rev else None)
    resolved_drawing_url = (doc_rev.file_path if doc_rev else (doc.current_revision.file_path if doc and doc.current_revision else None)) if doc else (rev.drawing_url if rev else None)

    return {
        "id": mat.id,
        "code": mat.code,
        "name": mat.name,
        "category": mat.category,
        "unit": mat.unit,
        "status": mat.status,
        "notes": mat.notes,
        "current_revision_id": mat.current_revision_id,
        "current_revision": ItemRevisionOut.model_validate(rev).model_dump() if rev else None,
        "document_id": rev.document_id if rev else None,
        "doc_revision_id": rev.doc_revision_id if rev else None,
        "document": {
            "id": doc.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "doc_type": doc.doc_type,
            "security_level": doc.security_level,
            "file_path": resolved_drawing_url
        } if doc else None,
        # 兼容性扁平工程字段
        "spec": rev.spec if rev else None,
        "material_type": rev.material_type if rev else None,
        "pressure_rating": rev.pressure_rating if rev else None,
        "drawing_no": resolved_drawing_no,
        "drawing_url": resolved_drawing_url,
        "cost_price": rev.cost_price if rev else 0.0,
        "standard_cost": rev.cost_price if rev else 0.0,
        "safety_stock": rev.safety_stock if rev else 0.0,
        "stock_qty": rev.stock_qty if rev else 0.0,
        "weight": rev.weight if rev else None,
        "revision": rev.revision if rev else "A",
        "version": rev.revision if rev else "A",
        "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
        "created_at": mat.created_at,
        "updated_at": mat.updated_at,
        "created_by": mat.created_by,
        "updated_by": mat.updated_by,
        "is_deleted": mat.is_deleted,
    }


@router.get("", summary="分页获取物料主数据列表 (含当前生效版本)")
def list_materials(
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    query = db.query(Material).filter(Material.is_deleted == False)
    if category:
        query = query.filter(Material.category == category)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (Material.code.ilike(kw)) |
            (Material.name.ilike(kw))
        )

    total = query.count()
    items = query.order_by(Material.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [_serialize_material(item) for item in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.post("", summary="创建物料主数据 (自动初始化首版 Revision A)")
def create_material(
    item_in: MaterialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:create"))
):
    code_clean = item_in.code.strip()
    exist = db.query(Material).filter(
        Material.code == code_clean,
        Material.is_deleted == False
    ).first()
    if exist:
        raise PLMException(20001, f"物料编码 [{item_in.code}] 已存在，请勿重复创建")

    # 1. 创建物料对象主档 (Item Master)
    mat = Material(
        code=code_clean,
        name=item_in.name.strip(),
        category=item_in.category or "SELF_MADE",
        unit=item_in.unit or "件",
        status=item_in.status if item_in.status is not None else 1,
        notes=item_in.notes,
        created_by=current_user.name
    )
    db.add(mat)
    db.flush()

    # 2. 自动生成首版工程设计版本 (Item Revision A)
    initial_rev_code = item_in.revision or "A"
    initial_state = item_in.lifecycle_state or "DRAFT"
    init_stock = float(item_in.stock_qty or 0.0)
    rev = ItemRevision(
        item_id=mat.id,
        revision=initial_rev_code,
        lifecycle_state=initial_state,
        spec=item_in.spec,
        material_type=item_in.material_type,
        pressure_rating=item_in.pressure_rating,
        drawing_no=item_in.drawing_no,
        drawing_url=item_in.drawing_url,
        document_id=item_in.document_id,
        doc_revision_id=item_in.doc_revision_id,
        cost_price=item_in.cost_price or 0.0,
        safety_stock=item_in.safety_stock or 0.0,
        stock_qty=init_stock,
        weight=item_in.weight,
        change_order_no=item_in.change_order_no,
        effective_date=item_in.effective_date or (datetime.utcnow() if initial_state == "RELEASED" else None),
        notes="首发初始版本",
        is_current=True,
        created_by=current_user.name
    )
    db.add(rev)
    db.flush()

    # 如果录入了期初库存，自动生成首笔期初库存凭证 (确保凭证全量可追溯)
    if init_stock > 0:
        from app.models.stock_movement import StockMovement
        init_mov = StockMovement(
            movement_no=f"MOV-INIT-{datetime.now().strftime('%Y%m%d')}-{mat.id}",
            material_id=mat.id,
            movement_type="INITIAL_STOCK",
            quantity=init_stock,
            unit=mat.unit or "件",
            before_stock=0.0,
            after_stock=init_stock,
            source_doc_type="INITIAL_STOCK",
            source_doc_no="INIT",
            warehouse_location="A-01-01",
            operator_id=current_user.id,
            operator_name=current_user.name,
            notes="创建物料时录入的期初建账库存",
            created_by=current_user.name
        )
        db.add(init_mov)

    # 3. 关联当前版本
    mat.current_revision_id = rev.id
    db.commit()
    db.refresh(mat)

    return success_response(data=_serialize_material(mat), msg="物料主档及初始版本创建成功")


@router.get("/{material_id}", summary="获取指定物料详情 (含当前工程版本与版本列表)")
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    data = _serialize_material(mat)
    revisions = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).order_by(ItemRevision.id.desc()).all()
    data["revisions"] = [ItemRevisionOut.model_validate(r).model_dump() for r in revisions]

    return success_response(data=data)


@router.get("/{material_id}/revisions", summary="获取物料全生命周期版本链列表")
def list_material_revisions(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    revisions = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).order_by(ItemRevision.id.desc()).all()

    return success_response(data=[ItemRevisionOut.model_validate(r).model_dump() for r in revisions])


@router.put("/{material_id}", summary="更新物料主数据 (若当前版本已发布则锁定工程字段)")
def update_material(
    material_id: int,
    item_in: MaterialUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    # 1. 更新物料主档身份字段 (永远可由具有权限者维护)
    if item_in.name is not None:
        mat.name = item_in.name.strip()
    if item_in.category is not None:
        mat.category = item_in.category
    if item_in.unit is not None:
        mat.unit = item_in.unit
    if item_in.status is not None:
        mat.status = item_in.status
    if item_in.notes is not None:
        mat.notes = item_in.notes

    rev = mat.current_revision

    # 对标 SAP 约束：拦截直接向物料主档篡改库存数量 (严格要求出入库凭证过账)
    if item_in.stock_qty is not None and rev and abs(float(item_in.stock_qty) - float(rev.stock_qty or 0.0)) > 1e-4:
        raise PLMException(
            30002,
            "对标 SAP 规范：物料当前库存为收发存凭证派生属性，禁止直接编辑！请通过【出入库移动凭证 (Stock Movement)】过账维护。"
        )

    # 2. 检查工程属性更新是否命中已发布锁定版本
    engineering_fields_changed = any([
        item_in.spec is not None,
        item_in.material_type is not None,
        item_in.pressure_rating is not None,
        item_in.drawing_no is not None,
        item_in.drawing_url is not None,
        item_in.cost_price is not None,
        item_in.safety_stock is not None,
        item_in.weight is not None,
        item_in.change_order_no is not None,
    ])

    if engineering_fields_changed or item_in.document_id is not None or item_in.doc_revision_id is not None:
        if not rev:
            # 补建 Revision A
            rev = ItemRevision(
                item_id=mat.id,
                revision="A",
                lifecycle_state="DRAFT",
                is_current=True,
                created_by=current_user.name
            )
            db.add(rev)
            db.flush()
            mat.current_revision_id = rev.id

        # 对标 Teamcenter 规则：已发布版本物理锁定不可原地修改！
        if rev.lifecycle_state == "RELEASED":
            raise PLMException(
                20005,
                f"当前版本 [Rev {rev.revision}] 已发布锁定，禁止原地修改！请使用'改版 (Revise)'派生新版本。"
            )

        # 草稿状态允许正常更新
        if item_in.spec is not None:
            rev.spec = item_in.spec
        if item_in.material_type is not None:
            rev.material_type = item_in.material_type
        if item_in.pressure_rating is not None:
            rev.pressure_rating = item_in.pressure_rating
        if item_in.drawing_no is not None:
            rev.drawing_no = item_in.drawing_no
        if item_in.drawing_url is not None:
            rev.drawing_url = item_in.drawing_url
        if item_in.document_id is not None:
            rev.document_id = item_in.document_id
        if item_in.doc_revision_id is not None:
            rev.doc_revision_id = item_in.doc_revision_id
        if item_in.cost_price is not None:
            rev.cost_price = item_in.cost_price
        if item_in.safety_stock is not None:
            rev.safety_stock = item_in.safety_stock
        if item_in.weight is not None:
            rev.weight = item_in.weight
        if item_in.change_order_no is not None:
            rev.change_order_no = item_in.change_order_no
        rev.updated_by = current_user.name
        rev.updated_at = datetime.utcnow()

    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(data=_serialize_material(mat), msg="物料数据更新成功")


@router.post("/{material_id}/revise", summary="对标 Teamcenter Revise: 物料改版派生新版本")
def revise_material(
    material_id: int,
    req: MaterialReviseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    new_rev_code = req.new_revision.strip()

    # 检查版本号唯一性约束 (item_id, revision)
    exist_rev = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.revision == new_rev_code,
        ItemRevision.is_deleted == False
    ).first()
    if exist_rev:
        raise PLMException(20006, f"版本 [{new_rev_code}] 已存在，请勿重复创建相同版本号")

    base_rev = mat.current_revision

    # 基于基准版本派生新版本，初始生命周期为 DRAFT
    new_rev = ItemRevision(
        item_id=mat.id,
        revision=new_rev_code,
        lifecycle_state="DRAFT",
        spec=req.spec if req.spec is not None else (base_rev.spec if base_rev else None),
        material_type=req.material_type if req.material_type is not None else (base_rev.material_type if base_rev else None),
        pressure_rating=req.pressure_rating if req.pressure_rating is not None else (base_rev.pressure_rating if base_rev else None),
        drawing_no=req.drawing_no if req.drawing_no is not None else (base_rev.drawing_no if base_rev else None),
        drawing_url=req.drawing_url if req.drawing_url is not None else (base_rev.drawing_url if base_rev else None),
        document_id=req.document_id if req.document_id is not None else (base_rev.document_id if base_rev else None),
        doc_revision_id=req.doc_revision_id if req.doc_revision_id is not None else (base_rev.doc_revision_id if base_rev else None),
        cost_price=req.cost_price if req.cost_price is not None else (base_rev.cost_price if base_rev else 0.0),
        safety_stock=base_rev.safety_stock if base_rev else 0.0,
        stock_qty=base_rev.stock_qty if base_rev else 0.0,
        weight=base_rev.weight if base_rev else None,
        change_order_no=req.change_order_no or (f"ECO-{datetime.now().strftime('%Y%m%d%H%M')}"),
        notes=req.notes or f"基于版本 {base_rev.revision if base_rev else 'A'} 改版派生",
        is_current=True,
        created_by=current_user.name
    )
    db.add(new_rev)
    db.flush()

    # 将历史版本的 is_current 置为 False
    db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.id != new_rev.id
    ).update({"is_current": False})

    mat.current_revision_id = new_rev.id
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(
        data=_serialize_material(mat),
        msg=f"成功派生新版本 [Rev {new_rev_code}]！新版本当前处于草稿状态，编辑完成后可发布生效。"
    )


@router.post("/{material_id}/revisions/{rev_id}/release", summary="发布物料版本 (冻结锁定为生效版本)")
def release_material_revision(
    material_id: int,
    rev_id: int,
    req: MaterialReleaseRequest = MaterialReleaseRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    rev = db.query(ItemRevision).filter(
        ItemRevision.id == rev_id,
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).first()
    if not rev:
        raise PLMException(20007, "指定的物料版本未找到")

    if rev.lifecycle_state == "RELEASED":
        raise PLMException(20008, f"版本 [Rev {rev.revision}] 已经是已发布状态，无需重复发布")

    # 1. 冻结锁定版本
    rev.lifecycle_state = "RELEASED"
    rev.effective_date = req.effective_date or datetime.utcnow()
    if req.change_order_no:
        rev.change_order_no = req.change_order_no
    rev.is_current = True
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()

    # 2. 将同物料其他版本 is_current 置为 False
    db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.id != rev.id
    ).update({"is_current": False})

    mat.current_revision_id = rev.id
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(
        data=_serialize_material(mat),
        msg=f"版本 [Rev {rev.revision}] 已成功发布生效并已锁定！"
    )


@router.delete("/{material_id}", summary="软删除物料主数据及其全部版本")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:delete"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    mat.is_deleted = True
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()

    # 级联软删除版本
    db.query(ItemRevision).filter(ItemRevision.item_id == material_id).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    db.commit()
    return success_response(data={"deleted_id": material_id}, msg="物料主数据已成功软删除")
