from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.user import User
from app.schemas.user import Token, UserOut, UserCreate
from app.schemas.dingtalk import DingTalkAuthRequest
from app.services.dingtalk_service import dingtalk_service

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
        # 同步最新头像与昵称
        if dd_user.get("avatar"):
            user.avatar = dd_user.get("avatar")
        if dd_user.get("name"):
            user.name = dd_user.get("name")
        db.commit()

    token = create_access_token(subject=user.id)
    return Token(access_token=token, user=UserOut.model_validate(user))

@router.get("/mock-users", response_model=list[UserOut])
def get_mock_users(db: Session = Depends(get_db)):
    """获取系统可选的模拟测试用户列表"""
    return db.query(User).all()
