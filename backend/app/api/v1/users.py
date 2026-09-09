from typing import Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.organize_service import organize_service

router = APIRouter(prefix="/users", tags=["系统管理-用户与员工"])

@router.get("", summary="多维分页查询员工列表")
def get_users(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=200, description="每页条数"),
    organize_id: Optional[int] = Query(None, description="所属组织/部门ID"),
    position_id: Optional[int] = Query(None, description="所属岗位ID"),
    role_id: Optional[int] = Query(None, description="所属角色ID"),
    role_code: Optional[str] = Query(None, description="所属角色代码或名称"),
    keyword: Optional[str] = Query(None, description="搜索工号/姓名/手机/钉钉ID/角色"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:view"))
):
    """多维分页查询员工列表（支持组织树与角色联动过滤）"""
    data = organize_service.get_users_page(
        db=db,
        page=page,
        size=size,
        organize_id=organize_id,
        position_id=position_id,
        role_id=role_id,
        role_code=role_code,
        keyword=keyword,
        is_active=is_active
    )
    return success_response(data=data)

@router.get("/all", summary="获取所有员工简要列表")
def get_all_users_simple(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取所有员工简要列表（用于业务下拉选择）"""
    res = organize_service.get_users_page(db=db, page=1, size=1000)
    return success_response(data=res["items"])

@router.post("", summary="新增员工档案")
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:create"))
):
    """新增员工档案"""
    try:
        u = organize_service.create_user(db, data)
        res = organize_service.get_users_page(db=db, page=1, size=1, keyword=u.username)
        user_out = res["items"][0] if res["items"] else u
        return success_response(data=user_out, msg="新增员工成功")
    except ValueError as e:
        raise BasePlatformException(10001, str(e))

@router.put("/{user_id}", summary="更新员工信息")
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:edit"))
):
    """更新员工信息"""
    try:
        u = organize_service.update_user(db, user_id, data)
        res = organize_service.get_users_page(db=db, page=1, size=1, keyword=u.username)
        user_out = res["items"][0] if res["items"] else u
        return success_response(data=user_out, msg="更新员工信息成功")
    except ValueError as e:
        raise BasePlatformException(10002, str(e))

@router.put("/{user_id}/status", summary="启用或停用员工账号")
def toggle_user_status(
    user_id: int,
    is_active: bool = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:edit"))
):
    """启用或停用员工账号"""
    try:
        organize_service.update_user(db, user_id, UserUpdate(is_active=is_active))
        return success_response(data={"is_active": is_active}, msg="状态更新成功")
    except ValueError as e:
        raise BasePlatformException(10002, str(e))

@router.post("/{user_id}/reset-password", summary="重置员工密码")
def reset_user_password(
    user_id: int,
    new_password: str = Body("123456", embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:reset_pwd"))
):
    """重置员工密码"""
    try:
        organize_service.reset_password(db, user_id, new_password)
        return success_response(msg=f"密码已成功重置为: {new_password}")
    except ValueError as e:
        raise BasePlatformException(10003, str(e))

@router.delete("/{user_id}", summary="删除员工")
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:user:delete"))
):
    """删除员工"""
    try:
        organize_service.delete_user(db, user_id)
        return success_response(msg="员工档案已软删除")
    except ValueError as e:
        raise BasePlatformException(10004, str(e))
