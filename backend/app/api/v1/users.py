from fastapi import APIRouter, Depends, HTTPException, Query, Body
from sqlalchemy.orm import Session
from typing import Optional, Dict, Any
from app.core.database import get_db
from app.schemas.user import UserCreate, UserUpdate, UserOut, UserPageResult
from app.services.organize_service import organize_service

router = APIRouter(prefix="/users", tags=["系统管理-用户与员工"])

@router.get("", response_model=UserPageResult)
def get_users(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=200, description="每页条数"),
    organize_id: Optional[int] = Query(None, description="所属组织/部门ID"),
    position_id: Optional[int] = Query(None, description="所属岗位ID"),
    role_id: Optional[int] = Query(None, description="所属角色ID"),
    role_code: Optional[str] = Query(None, description="所属角色代码或名称"),
    keyword: Optional[str] = Query(None, description="搜索工号/姓名/手机/钉钉ID/角色"),
    is_active: Optional[bool] = Query(None, description="是否启用"),
    db: Session = Depends(get_db)
):
    """多维分页查询员工列表（支持组织树与角色联动过滤）"""
    return organize_service.get_users_page(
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

@router.get("/all")
def get_all_users_simple(db: Session = Depends(get_db)):
    """获取所有员工简要列表（用于业务下拉选择）"""
    res = organize_service.get_users_page(db=db, page=1, size=1000)
    return res["items"]

@router.post("", response_model=UserOut)
def create_user(data: UserCreate, db: Session = Depends(get_db)):
    """新增员工档案"""
    try:
        u = organize_service.create_user(db, data)
        # 获取完整详情返回
        res = organize_service.get_users_page(db=db, page=1, size=1, keyword=u.username)
        if res["items"]:
            return res["items"][0]
        return u
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{user_id}", response_model=UserOut)
def update_user(user_id: int, data: UserUpdate, db: Session = Depends(get_db)):
    """更新员工信息"""
    try:
        u = organize_service.update_user(db, user_id, data)
        res = organize_service.get_users_page(db=db, page=1, size=1, keyword=u.username)
        if res["items"]:
            return res["items"][0]
        return u
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.put("/{user_id}/status")
def toggle_user_status(
    user_id: int,
    is_active: bool = Body(..., embed=True),
    db: Session = Depends(get_db)
):
    """启用或停用员工账号"""
    try:
        organize_service.update_user(db, user_id, UserUpdate(is_active=is_active))
        return {"code": 0, "msg": "状态更新成功", "is_active": is_active}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/{user_id}/reset-password")
def reset_user_password(
    user_id: int,
    new_password: str = Body("123456", embed=True),
    db: Session = Depends(get_db)
):
    """重置员工密码"""
    try:
        organize_service.reset_password(db, user_id, new_password)
        return {"code": 0, "msg": f"密码已成功重置为: {new_password}"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.delete("/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    """删除员工"""
    try:
        organize_service.delete_user(db, user_id)
        return {"code": 0, "msg": "员工已删除"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
