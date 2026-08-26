from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.user import Token, UserOut, UserCreate
from app.schemas.dingtalk import DingTalkAuthRequest
from app.schemas.permission import UserPermissionsResponse
from app.services.dingtalk_service import dingtalk_service
from app.services.permission_service import permission_service
from app.services.organize_service import organize_service

router = APIRouter(prefix="/auth", tags=["认证与免登"])

@router.post("/dingtalk-login", response_model=Token)
async def dingtalk_login(req: DingTalkAuthRequest, db: Session = Depends(get_db)):
    """钉钉免登接口：前端传入 authCode 换取当前用户信息并颁发 JWT"""
    try:
        dd_user = await dingtalk_service.get_user_info_by_code(req.auth_code)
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

@router.get("/user-permissions/{user_id}", response_model=UserPermissionsResponse)
def get_current_user_permissions(user_id: int, db: Session = Depends(get_db)):
    """获取指定用户的全套角色代码、操作权限点集合与菜单树"""
    try:
        return permission_service.get_user_permissions(db, user_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/mock-users", response_model=list[UserOut])
def get_mock_users(db: Session = Depends(get_db)):
    """获取系统可选的模拟测试用户列表"""
    res = organize_service.get_users_page(db=db, page=1, size=50)
    return res["items"]
