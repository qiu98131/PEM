from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Any
from app.core.database import get_db
from app.schemas.organize import (
    OrganizeCreate, OrganizeUpdate, OrganizeOut,
    PositionCreate, PositionUpdate, PositionOut,
    RoleCreate, RoleUpdate, RoleOut
)
from app.services.organize_service import organize_service

router = APIRouter(prefix="/organizes", tags=["系统管理-组织与岗位"])

# ================= 组织架构 =================
@router.get("/tree")
def get_organize_tree(
    include_disabled: bool = Query(True, description="是否包含停用的组织"),
    db: Session = Depends(get_db)
):
    """获取组织架构嵌套树（包含直属人员统计）"""
    return organize_service.get_organize_tree(db, include_disabled=include_disabled)

@router.get("/list")
def get_organize_list(db: Session = Depends(get_db)):
    """获取组织平铺列表"""
    return organize_service.get_organizes_flat(db)

@router.post("", response_model=OrganizeOut)
def create_organize(data: OrganizeCreate, db: Session = Depends(get_db)):
    """新增组织/部门"""
    try:
        return organize_service.create_organize(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{org_id}", response_model=OrganizeOut)
def update_organize(org_id: int, data: OrganizeUpdate, db: Session = Depends(get_db)):
    """修改组织/部门"""
    try:
        return organize_service.update_organize(db, org_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{org_id}")
def delete_organize(org_id: int, db: Session = Depends(get_db)):
    """删除组织/部门"""
    try:
        organize_service.delete_organize(db, org_id)
        return {"code": 0, "msg": "删除成功"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ================= 岗位管理 =================
@router.get("/positions/list")
def get_positions(
    organize_id: Optional[int] = Query(None, description="按组织过滤"),
    db: Session = Depends(get_db)
):
    """获取岗位列表"""
    return organize_service.get_positions(db, organize_id=organize_id)

@router.post("/positions", response_model=PositionOut)
def create_position(data: PositionCreate, db: Session = Depends(get_db)):
    """新增岗位"""
    try:
        return organize_service.create_position(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/positions/{pos_id}", response_model=PositionOut)
def update_position(pos_id: int, data: PositionUpdate, db: Session = Depends(get_db)):
    """修改岗位"""
    try:
        return organize_service.update_position(db, pos_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/positions/{pos_id}")
def delete_position(pos_id: int, db: Session = Depends(get_db)):
    """删除岗位"""
    try:
        organize_service.delete_position(db, pos_id)
        return {"code": 0, "msg": "删除成功"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ================= 角色管理 =================
@router.get("/roles/list")
def get_roles(db: Session = Depends(get_db)):
    """获取系统角色列表"""
    return organize_service.get_roles(db)

@router.post("/roles", response_model=RoleOut)
def create_role(data: RoleCreate, db: Session = Depends(get_db)):
    """新增角色"""
    try:
        return organize_service.create_role(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/roles/{role_id}", response_model=RoleOut)
def update_role(role_id: int, data: RoleUpdate, db: Session = Depends(get_db)):
    """修改角色"""
    try:
        return organize_service.update_role(db, role_id, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/roles/{role_id}")
def delete_role(role_id: int, db: Session = Depends(get_db)):
    """删除角色"""
    try:
        organize_service.delete_role(db, role_id)
        return {"code": 0, "msg": "删除成功"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
