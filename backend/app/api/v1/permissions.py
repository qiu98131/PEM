from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import List, Optional, Any
from app.core.database import get_db
from app.schemas.permission import (
    PermissionTreeNode, RoleAuthorizeRequest, RoleDataScopeRequest,
    RoleDetailOut, RoleMemberAssignRequest
)
from app.services.permission_service import permission_service

router = APIRouter(prefix="/permissions", tags=["系统管理-角色与权限"])

@router.get("/tree", response_model=List[PermissionTreeNode])
def get_permission_tree(db: Session = Depends(get_db)):
    """获取系统全部权限资源树 (目录、菜单、按钮)"""
    return permission_service.get_permission_tree(db)

@router.get("/role/{role_id}", response_model=RoleDetailOut)
def get_role_detail(role_id: int, db: Session = Depends(get_db)):
    """获取角色的授权详情、数据范围及已分配权限ID列表"""
    try:
        return permission_service.get_role_detail(db, role_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/role/{role_id}/authorize")
def authorize_role(role_id: int, req: RoleAuthorizeRequest, db: Session = Depends(get_db)):
    """为角色分配菜单与按钮操作权限（全量更新）"""
    try:
        permission_service.authorize_role(db, role_id, req.permission_ids)
        return {"code": 0, "msg": "角色权限配置已保存成功！", "permission_count": len(req.permission_ids)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/role/{role_id}/data-scope")
def update_role_data_scope(role_id: int, req: RoleDataScopeRequest, db: Session = Depends(get_db)):
    """更新角色的数据权限范围（全部/本部门及下级/仅本部门/仅本人/自定义）"""
    try:
        permission_service.update_role_data_scope(db, role_id, req.data_scope, req.dept_ids)
        return {"code": 0, "msg": "数据权限范围配置成功！", "data_scope": req.data_scope}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# ================= 角色成员管理 =================
@router.get("/role/{role_id}/members")
def get_role_members(
    role_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=200),
    keyword: Optional[str] = Query(None),
    db: Session = Depends(get_db)
):
    """分页查询属于该角色的员工列表"""
    return permission_service.get_role_members(db, role_id, page, size, keyword)

@router.post("/role/{role_id}/members")
def add_role_members(role_id: int, req: RoleMemberAssignRequest, db: Session = Depends(get_db)):
    """为角色批量添加员工成员"""
    try:
        added = permission_service.add_role_members(db, role_id, req.user_ids)
        return {"code": 0, "msg": f"成功为角色添加 {added} 位成员！", "added_count": added}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/role/{role_id}/members/{user_id}")
def remove_role_member(role_id: int, user_id: int, db: Session = Depends(get_db)):
    """将员工从该角色中移除"""
    try:
        permission_service.remove_role_member(db, role_id, user_id)
        return {"code": 0, "msg": "已将该员工从当前角色中移除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
