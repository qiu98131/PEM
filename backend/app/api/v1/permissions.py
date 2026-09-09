from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.permission import (
    RoleAuthorizeRequest,
    RoleDataScopeRequest,
    RoleMemberAssignRequest,
)
from app.services.permission_service import permission_service

router = APIRouter(prefix="/permissions", tags=["系统管理-角色与权限"])

@router.get("/tree", summary="获取系统全部权限资源树")
def get_permission_tree(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:permission:view"))
):
    """获取系统全部权限资源树 (目录、菜单、按钮)"""
    data = permission_service.get_permission_tree(db)
    return success_response(data=data)

@router.get("/role/{role_id}", summary="获取角色的授权详情")
def get_role_detail(
    role_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:permission:view"))
):
    """获取角色的授权详情、数据范围及已分配权限ID列表"""
    try:
        data = permission_service.get_role_detail(db, role_id)
        return success_response(data=data)
    except ValueError as e:
        raise BasePlatformException(10014, str(e))

@router.post("/role/{role_id}/authorize", summary="为角色分配功能权限")
def authorize_role(
    role_id: int,
    req: RoleAuthorizeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:permission:authorize"))
):
    """为角色分配菜单与按钮操作权限（全量更新）"""
    try:
        permission_service.authorize_role(db, role_id, req.permission_ids)
        return success_response(
            data={"permission_count": len(req.permission_ids)},
            msg="角色权限配置已保存成功！"
        )
    except ValueError as e:
        raise BasePlatformException(10015, str(e))

@router.post("/role/{role_id}/data-scope", summary="更新角色的数据权限范围")
def update_role_data_scope(
    role_id: int,
    req: RoleDataScopeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:permission:authorize"))
):
    """更新角色的数据权限范围（全部/本部门及下级/仅本部门/仅本人/自定义）"""
    try:
        permission_service.update_role_data_scope(db, role_id, req.data_scope, req.dept_ids)
        return success_response(
            data={"data_scope": req.data_scope},
            msg="数据权限范围配置成功！"
        )
    except ValueError as e:
        raise BasePlatformException(10016, str(e))

# ================= 角色成员管理 =================
@router.get("/role/{role_id}/members", summary="分页查询角色成员")
def get_role_members(
    role_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    keyword: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:view"))
):
    """分页查询属于该角色的员工列表"""
    data = permission_service.get_role_members(db, role_id, page, size, keyword)
    return success_response(data=data)

@router.post("/role/{role_id}/members", summary="为角色批量添加员工")
def add_role_members(
    role_id: int,
    req: RoleMemberAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:assign"))
):
    """为角色批量添加员工成员"""
    try:
        added = permission_service.add_role_members(db, role_id, req.user_ids)
        return success_response(
            data={"added_count": added},
            msg=f"成功为角色添加 {added} 位成员！"
        )
    except ValueError as e:
        raise BasePlatformException(10017, str(e))

@router.delete("/role/{role_id}/members/{user_id}", summary="移除角色成员")
def remove_role_member(
    role_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:role:assign"))
):
    """将员工从该角色中移除"""
    try:
        permission_service.remove_role_member(db, role_id, user_id)
        return success_response(msg="已将该员工从当前角色中移除")
    except ValueError as e:
        raise BasePlatformException(10018, str(e))
