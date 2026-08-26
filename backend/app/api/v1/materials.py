from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.models.material import Material
from app.schemas.material import MaterialCreate, MaterialUpdate, MaterialOut

router = APIRouter(prefix="/materials", tags=["物料主数据(PLM)"])

@router.get("/", response_model=List[MaterialOut])
def list_materials(
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db)
):
    query = db.query(Material)
    if category:
        query = query.filter(Material.category == category)
    if keyword:
        query = query.filter(
            (Material.code.contains(keyword)) | 
            (Material.name.contains(keyword)) | 
            (Material.spec.contains(keyword))
        )
    return query.offset(skip).limit(limit).all()

@router.post("/", response_model=MaterialOut)
def create_material(item: MaterialCreate, db: Session = Depends(get_db)):
    exist = db.query(Material).filter(Material.code == item.code).first()
    if exist:
        raise HTTPException(status_code=400, detail="物料编码已存在")
    obj = Material(**item.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj

@router.get("/{material_id}", response_model=MaterialOut)
def get_material(material_id: int, db: Session = Depends(get_db)):
    obj = db.query(Material).filter(Material.id == material_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="物料未找到")
    return obj

@router.put("/{material_id}", response_model=MaterialOut)
def update_material(material_id: int, item: MaterialUpdate, db: Session = Depends(get_db)):
    obj = db.query(Material).filter(Material.id == material_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="物料未找到")
    for key, value in item.model_dump(exclude_unset=True).items():
        setattr(obj, key, value)
    db.commit()
    db.refresh(obj)
    return obj

@router.delete("/{material_id}")
def delete_material(material_id: int, db: Session = Depends(get_db)):
    obj = db.query(Material).filter(Material.id == material_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="物料未找到")
    db.delete(obj)
    db.commit()
    return {"status": "ok", "deleted_id": material_id}
