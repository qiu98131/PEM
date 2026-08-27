from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.organize import (
    OrganizeCreate,
    OrganizeOut,
    OrganizeUpdate,
    PositionCreate,
    PositionOut,
    PositionUpdate,
    RoleCreate,
    RoleOut,
    RoleUpdate,
)
from app.services.organize_service import organize_service

router = APIRouter(prefix="/organizes", tags=["系统管理-组织/岗位/角色"])

# ================= 组织架构 =================
@router.get("/tree", summary="获取组织架构树")
def get_organize_tree(
    include_disabled: bool = Query(True, description="是否包含停用的组织"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:organize:view"))
):
    """获取组织架构嵌套树（包含直属人员统计）"""
    return organize_service.get_organize_tree(db, include_disabled=include_disabled)

@router.get("/list", summary="获取组织平铺列表")
def get_organize_list(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取组织平铺列表"""
    return organize_service.get_organizes_flat(db)

@router.post("", response_model=OrganizeOut, summary="新增组织/部门")
def create_organize(
    data: OrganizeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:organize:create"))
):
    """新增组织/部门"""
    try:
        return organize_service.create_organize(db, data)
    except ValueError as e:
        raise BasePlatformException(10005, str(e))

@router.put("/{org_id}", response_model=OrganizeOut, summary="修改组织/部门")
def update_organize(
    org_id: int,
    data: OrganizeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:organize:edit"))
):
    """修改组织/部门"""
    try:
        return organize_service.update_organize(db, org_id, data)
    except ValueError as e:
        raise BasePlatformException(10006, str(e))

@router.delete("/{org_id}", summary="删除组织/部门")
def delete_organize(
    org_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:organize:delete"))
):
    """删除组织/部门"""
    try:
        organize_service.delete_organize(db, org_id)
        return success_response(msg="组织机构删除成功")
    except ValueError as e:
        raise BasePlatformException(10007, str(e))


# ================= 岗位管理 =================
@router.get("/positions/list", summary="获取岗位列表")
def get_positions(
    organize_id: Optional[int] = Query(None, description="按组织过滤"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:position:view"))
):
    """获取岗位列表"""
    return organize_service.get_positions(db, organize_id=organize_id)

@router.post("/positions", response_model=PositionOut, summary="新增岗位")
def create_position(
    data: PositionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:position:create"))
):
    """新增岗位"""
    try:
        return organize_service.create_position(db, data)
    except ValueError as e:
        raise BasePlatformException(10008, str(e))

@router.put("/positions/{pos_id}", response_model=PositionOut, summary="修改岗位")
def update_position(
    pos_id: int,
    data: PositionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:position:edit"))
):
    """修改岗位"""
    try:
        return organize_service.update_position(db, pos_id, data)
    except ValueError as e:
        raise BasePlatformException(10009, str(e))

@router.delete("/positions/{pos_id}", summary="删除岗位")
def delete_position(
    pos_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:position:delete"))
):
    """删除岗位"""
    try:
        organize_service.delete_position(db, pos_id)
        return success_response(msg="岗位删除成功")
    except ValueError as e:
        raise BasePlatformException(10010, str(e))


# ================= 角色管理 =================
@router.get("/roles/list", summary="获取系统角色列表")
def get_roles(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:view"))
):
    """获取系统角色列表"""
    return organize_service.get_roles(db)

@router.post("/roles", response_model=RoleOut, summary="新增角色")
def create_role(
    data: RoleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:create"))
):
    """新增角色"""
    try:
        return organize_service.create_role(db, data)
    except ValueError as e:
        raise BasePlatformException(10011, str(e))

@router.put("/roles/{role_id}", response_model=RoleOut, summary="修改角色")
def update_role(
    role_id: int,
    data: RoleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:edit"))
):
    """修改角色"""
    try:
        return organize_service.update_role(db, role_id, data)
    except ValueError as e:
        raise BasePlatformException(10012, str(e))

@router.delete("/roles/{role_id}", summary="删除角色")
def delete_role(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:delete"))
):
    """删除角色"""
    try:
        organize_service.delete_role(db, role_id)
        return success_response(msg="角色删除成功")
    except ValueError as e:
        raise BasePlatformException(10013, str(e))
