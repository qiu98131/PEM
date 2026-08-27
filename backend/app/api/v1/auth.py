from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import create_access_token, get_password_hash, verify_password
from app.models.user import User
from app.schemas.dingtalk import DingTalkAuthRequest
from app.schemas.permission import UserPermissionsResponse
from app.schemas.user import LoginRequest, Token, UserOut
from app.services.dingtalk_service import dingtalk_service
from app.services.log_service import log_service
from app.services.organize_service import organize_service
from app.services.permission_service import permission_service

router = APIRouter(prefix="/auth", tags=["认证与免登"])

@router.post("/login", response_model=Token)
def login_with_password(req: LoginRequest, db: Session = Depends(get_db)):
    """账号密码安全登录：支持工号、手机号、钉钉ID校验"""
    username = req.username.strip()
    password = req.password.strip()

    if not username or not password:
        raise HTTPException(status_code=400, detail="请输入工号/手机号与登录密码")

    # 多维查找用户：支持工号 username、手机号 mobile、钉钉 userid
    user = db.query(User).filter(
        (User.username == username) | (User.mobile == username) | (User.dingtalk_userid == username),
        User.is_deleted == False
    ).first()

    if not user:
        log_service.record_login_log_sync(username=username, status=0, msg="用户不存在，账号核对失败")
        raise HTTPException(status_code=400, detail="用户不存在，请核对工号或手机号")

    if not user.is_active:
        log_service.record_login_log_sync(username=user.username, user_name=user.name, status=0, msg="员工账号已被停用")
        raise HTTPException(status_code=400, detail="该员工账号已被停用，请联系系统管理员")

    # 密码校验
    pwd_valid = False
    if user.hashed_password:
        pwd_valid = verify_password(password, user.hashed_password)
    else:
        # 未独立设置密码时，支持初始密码 123456
        if password == "123456":
            pwd_valid = True
            user.hashed_password = get_password_hash("123456")
            db.commit()

    if not pwd_valid:
        log_service.record_login_log_sync(username=user.username, user_name=user.name, status=0, msg="登录密码校验错误")
        raise HTTPException(status_code=400, detail="密码错误，请重新输入（初始默认密码: 123456）")

    # 登录成功记录
    log_service.record_login_log_sync(username=user.username, user_name=user.name, login_type="PASSWORD", status=1, msg="账号密码登录成功")

    token = create_access_token(subject=user.id)
    res = organize_service.get_users_page(db=db, page=1, size=1, keyword=user.username)
    user_out = res["items"][0] if res["items"] else UserOut.model_validate(user)
    return Token(access_token=token, user=user_out)

@router.post("/dingtalk-login", response_model=Token)
async def dingtalk_login(req: DingTalkAuthRequest, db: Session = Depends(get_db)):
    """钉钉免登接口：前端传入本人 authCode 与 auth_type 换取当前钉钉用户信息并颁发 JWT（仅限本人免登）"""
    try:
        dd_user = await dingtalk_service.get_user_info_by_code(req.auth_code, auth_type=req.auth_type or "jsapi")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"钉钉授权失败: {str(e)}")

    userid = dd_user.get("userid")
    user = db.query(User).filter(User.dingtalk_userid == userid).first()
    if not user:
        # 首次登录自动创建企业员工档案
        user = User(
            username=f"dd_{userid}",
            name=dd_user.get("name", "钉钉员工"),
            dingtalk_userid=userid,
            avatar=dd_user.get("avatar"),
            mobile=dd_user.get("mobile"),
            department=dd_user.get("department", "生产制造部"),
            role=dd_user.get("role", "OPERATOR"),
            is_active=True
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # 恢复与同步最新头像与昵称
        user.is_deleted = False
        user.is_active = True
        if dd_user.get("avatar"):
            user.avatar = dd_user.get("avatar")
        if dd_user.get("name"):
            user.name = dd_user.get("name")
        db.commit()

    token = create_access_token(subject=user.id)
    # 获取包含完整部门、角色名称的用户信息
    res = organize_service.get_users_page(db=db, page=1, size=1, keyword=user.username)
    user_out = res["items"][0] if res["items"] else UserOut.model_validate(user)
    return Token(access_token=token, user=user_out)

@router.get("/user-permissions/{user_id}", response_model=UserPermissionsResponse, summary="获取用户权限与菜单树")
def get_current_user_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取指定用户的全套角色代码、操作权限点集合与菜单树（仅限本人或管理员查询）"""
    if current_user.id != user_id and current_user.role != "ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权查看其他用户的权限与菜单配置"
        )
    try:
        return permission_service.get_user_permissions(db, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
