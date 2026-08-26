from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.bom import BOMHeader, BOMItem
from app.models.material import Material
from app.schemas.bom import BOMHeaderCreate, BOMHeaderOut

router = APIRouter(prefix="/boms", tags=["多级BOM(PLM)"])

@router.get("/", response_model=List[BOMHeaderOut])
def list_boms(material_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(BOMHeader)
    if material_id:
        query = query.filter(BOMHeader.material_id == material_id)
    return query.all()

@router.get("/{bom_id}", response_model=BOMHeaderOut)
def get_bom(bom_id: int, db: Session = Depends(get_db)):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id).first()
    if not bom:
        raise HTTPException(status_code=404, detail="BOM 未找到")
    return bom

@router.post("/", response_model=BOMHeaderOut)
def create_bom(item: BOMHeaderCreate, db: Session = Depends(get_db)):
    exist = db.query(BOMHeader).filter(BOMHeader.bom_code == item.bom_code).first()
    if exist:
        raise HTTPException(status_code=400, detail="BOM编号已存在")
    
    bom = BOMHeader(
        bom_code=item.bom_code,
        material_id=item.material_id,
        version=item.version,
        status=item.status,
        notes=item.notes
    )
    db.add(bom)
    db.flush()

    for child in item.items:
        bi = BOMItem(
            bom_id=bom.id,
            child_material_id=child.child_material_id,
            quantity=child.quantity,
            position_no=child.position_no,
            process_notes=child.process_notes
        )
        db.add(bi)

    db.commit()
    db.refresh(bom)
    return bom

@router.get("/{bom_id}/tree")
def get_bom_tree(bom_id: int, db: Session = Depends(get_db)):
    """递归构建多级树形 BOM 结构"""
    root_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id).first()
    if not root_bom:
        raise HTTPException(status_code=404, detail="BOM 未找到")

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
        # 查找该物料是否有子级 BOM
        child_bom = db.query(BOMHeader).filter(BOMHeader.material_id == material.id).first()
        if child_bom:
            for item in child_bom.items:
                child_mat = db.query(Material).filter(Material.id == item.child_material_id).first()
                if child_mat:
                    node["children"].append(build_tree_node(child_mat, item.quantity, item.position_no or "", item.process_notes or ""))
        return node

    root_material = db.query(Material).filter(Material.id == root_bom.material_id).first()
    return {
        "bom_id": root_bom.id,
        "bom_code": root_bom.bom_code,
        "version": root_bom.version,
        "tree": build_tree_node(root_material, 1.0, "0", "顶层整机")
    }
