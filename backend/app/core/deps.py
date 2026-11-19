from typing import Optional

from fastapi import Depends, HTTPException, Query, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models.user import User
from app.services.permission_service import permission_service

# OAuth2 密码流程/Bearer Token 提取器
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login",
    auto_error=False
)

def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    token: Optional[str] = Depends(oauth2_scheme)
) -> User:
    """从请求头提取 JWT 校验并获取当前已认证用户"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="认证凭据已失效或未提供，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="当前用户账号已被停用，请联系系统管理员"
        )
    request.state.user = user
    return user
 
 
def get_current_user_flexible(
    request: Request,
    token_header: Optional[str] = Depends(oauth2_scheme),
    token_query: Optional[str] = Query(None, alias="token"),
    db: Session = Depends(get_db)
) -> User:
    """从请求头或 URL Query 参数 (?token=...) 提取 JWT 并认证用户 (适配 iframe/标签页查图)"""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="认证凭据已失效或未提供，请重新登录",
        headers={"WWW-Authenticate": "Bearer"},
    )
    token = token_header or token_query
    if not token:
        raise credentials_exception

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id, User.is_deleted == False).first()
    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="当前用户账号已被停用，请联系系统管理员"
        )
    request.state.user = user
    return user

def require_permission(permission_code: str):
    """RBAC 权限点拦截器工厂依赖项 (符合 AGENTS.md 第 4.2 节规定)"""
    def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        # 0. 开发阶段权限全开模式放行（单元测试执行时仍走严格鉴权）
        import os
        if settings.DEV_OPEN_ALL_PERMISSIONS and not os.getenv("PYTEST_CURRENT_TEST"):
            return current_user

        # 1. 超级管理员拥有全站最高通配权限
        if current_user.role and current_user.role.upper() in ("ADMIN", "SUPERADMIN"):
            return current_user

        # 2. 查询当前用户所持有的所有权限点集合
        user_perms_data = permission_service.get_user_permissions(db, current_user.id)
        user_permissions = set(user_perms_data.get("permissions", []))

        # 3. 校验是否具备该权限点或通配权限
        if permission_code in user_permissions or "*:*:*" in user_permissions:
            return current_user

        # 4. 如果没有权限，抛出 403 明确拒绝
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"无操作权限：当前用户缺少权限点 [{permission_code}]"
        )

    return permission_checker


def require_any_permission(*permission_codes: str):
    """RBAC 权限点多选拦截器 (支持满足任一权限点即可放行，例如 PLM 工艺与 MES 生产均可管理工序库)"""
    def permission_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db)
    ) -> User:
        import os
        if settings.DEV_OPEN_ALL_PERMISSIONS and not os.getenv("PYTEST_CURRENT_TEST"):
            return current_user

        if current_user.role and current_user.role.upper() in ("ADMIN", "SUPERADMIN"):
            return current_user

        user_perms_data = permission_service.get_user_permissions(db, current_user.id)
        user_permissions = set(user_perms_data.get("permissions", []))

        if "*:*:*" in user_permissions or any(p in user_permissions for p in permission_codes):
            return current_user

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"无操作权限：当前用户缺少以下任一权限点 [{', '.join(permission_codes)}]"
        )

    return permission_checker

