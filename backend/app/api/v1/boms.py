from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.bom import BOMHeader, BOMItem
from app.models.material import Material
from app.models.user import User
from app.schemas.bom import BOMHeaderCreate, BOMHeaderOut

router = APIRouter(prefix="/boms", tags=["多级BOM(PLM)"])

@router.get("", summary="获取BOM单据列表")
def list_boms(
    material_id: Optional[int] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    query = db.query(BOMHeader).filter(BOMHeader.is_deleted == False)
    if material_id:
        query = query.filter(BOMHeader.material_id == material_id)
    if keyword:
        query = query.filter(BOMHeader.bom_code.ilike(f"%{keyword.strip()}%"))

    total = query.count()
    items = query.order_by(BOMHeader.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [BOMHeaderOut.model_validate(b).model_dump() for b in items],
        "total": total,
        "page": page,
        "size": size
    })

@router.get("/{bom_id}", summary="获取BOM单据详情")
def get_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")
    return success_response(data=BOMHeaderOut.model_validate(bom).model_dump())

@router.post("", summary="创建BOM单据")
def create_bom(
    item: BOMHeaderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    exist = db.query(BOMHeader).filter(
        BOMHeader.bom_code == item.bom_code.strip(),
        BOMHeader.is_deleted == False
    ).first()
    if exist:
        raise PLMException(20004, f"BOM编号 [{item.bom_code}] 已存在，请勿重复创建")

    bom = BOMHeader(
        bom_code=item.bom_code.strip(),
        material_id=item.material_id,
        version=item.version,
        status=item.status,
        notes=item.notes,
        created_by=current_user.name
    )
    db.add(bom)
    db.flush()

    for child in item.items:
        bi = BOMItem(
            bom_id=bom.id,
            child_material_id=child.child_material_id,
            quantity=child.quantity,
            position_no=child.position_no,
            process_notes=child.process_notes,
            created_by=current_user.name
        )
        db.add(bi)

    db.commit()
    db.refresh(bom)
    return success_response(data=BOMHeaderOut.model_validate(bom).model_dump(), msg="BOM创建成功")

@router.delete("/{bom_id}", summary="软删除BOM单据")
def delete_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    bom.is_deleted = True
    bom.updated_by = current_user.name
    bom.updated_at = datetime.utcnow()
    for child in bom.items:
        child.is_deleted = True
        child.updated_by = current_user.name
        child.updated_at = datetime.utcnow()

    db.commit()
    return success_response(data={"deleted_id": bom_id}, msg="BOM单据已成功软删除")

@router.get("/{bom_id}/tree", summary="递归获取多级树形BOM")
def get_bom_tree(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    root_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not root_bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    def build_tree_node(material: Material, qty: float = 1.0, pos: str = "", notes: str = ""):
        node = {
            "key": f"mat_{material.id}_{pos}",
            "material_id": material.id,
            "code": material.code,
            "name": material.name,
            "spec": material.spec,
            "category": material.category,
            "unit": material.unit,
            "pressure_rating": material.pressure_rating,
            "quantity": qty,
            "position_no": pos,
            "process_notes": notes,
            "children": []
        }
        child_bom = db.query(BOMHeader).filter(
            BOMHeader.material_id == material.id,
            BOMHeader.is_deleted == False
        ).first()
        if child_bom:
            for item in child_bom.items:
                if not item.is_deleted:
                    child_mat = db.query(Material).filter(
                        Material.id == item.child_material_id,
                        Material.is_deleted == False
                    ).first()
                    if child_mat:
                        node["children"].append(build_tree_node(child_mat, item.quantity, item.position_no or "", item.process_notes or ""))
        return node

    root_material = db.query(Material).filter(
        Material.id == root_bom.material_id,
        Material.is_deleted == False
    ).first()

    tree_data = {
        "bom_id": root_bom.id,
        "bom_code": root_bom.bom_code,
        "version": root_bom.version,
        "tree": build_tree_node(root_material, 1.0, "0", "顶层整机") if root_material else None
    }
    return success_response(data=tree_data)
