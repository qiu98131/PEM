from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.material import Material
from app.models.user import User
from app.schemas.material import MaterialCreate, MaterialOut, MaterialUpdate

router = APIRouter(prefix="/materials", tags=["物料主数据(PLM)"])

@router.get("", summary="分页获取物料主数据列表")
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
            (Material.name.ilike(kw)) |
            (Material.spec.ilike(kw))
        )

    total = query.count()
    items = query.order_by(Material.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [MaterialOut.model_validate(item).model_dump() for item in items],
        "total": total,
        "page": page,
        "size": size
    })

@router.post("", summary="创建物料主数据")
def create_material(
    item: MaterialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:create"))
):
    exist = db.query(Material).filter(
        Material.code == item.code.strip(),
        Material.is_deleted == False
    ).first()
    if exist:
        raise PLMException(20001, f"物料编码 [{item.code}] 已存在，请勿重复创建")

    obj = Material(
        **item.model_dump(),
        created_by=current_user.name
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return success_response(data=MaterialOut.model_validate(obj).model_dump(), msg="物料创建成功")

@router.get("/{material_id}", summary="获取指定物料详情")
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    obj = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not obj:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")
    return success_response(data=MaterialOut.model_validate(obj).model_dump())

@router.put("/{material_id}", summary="更新物料主数据")
def update_material(
    material_id: int,
    item: MaterialUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    obj = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not obj:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    update_data = item.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(obj, key, value)

    obj.updated_by = current_user.name
    obj.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(obj)
    return success_response(data=MaterialOut.model_validate(obj).model_dump(), msg="物料更新成功")

@router.delete("/{material_id}", summary="软删除物料")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:delete"))
):
    obj = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not obj:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    # 软删除 (AGENTS.md 第 5 节规范)
    obj.is_deleted = True
    obj.updated_by = current_user.name
    obj.updated_at = datetime.utcnow()
    db.commit()
    return success_response(data={"deleted_id": material_id}, msg="物料档案已成功软删除")
