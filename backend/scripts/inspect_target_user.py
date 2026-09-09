import asyncio

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service


async def main():
    db = SessionLocal()
    u = db.query(User).filter(
        (User.mobile == '13708247546') | (User.username == '13708247546')
    ).first()

    print("=== 1. 数据库用户查询 ===")
    if u:
        print(f"找到用户: ID={u.id}, Name={u.name}, Username={u.username}, Mobile={u.mobile}, DingTalk_UserID={u.dingtalk_userid}")
    else:
        print("数据库中未直接匹配到手机号为 13708247546 的用户。")
        all_users = db.query(User).filter(User.is_deleted == False).all()
        print(f"当前数据库共有 {len(all_users)} 名有效用户：")
        for user in all_users:
            print(f"  - ID={user.id}, Username={user.username}, Name={user.name}, Mobile={user.mobile}, DingUserID={user.dingtalk_userid}")

    print("\n=== 2. 钉钉配置状态 ===")
    print(f"DINGTALK_APP_KEY: {settings.DINGTALK_APP_KEY}")
    print(f"DINGTALK_APP_SECRET: {'***' + settings.DINGTALK_APP_SECRET[-4:] if settings.DINGTALK_APP_SECRET else '未配置'}")
    print(f"DINGTALK_AGENT_ID: {settings.DINGTALK_AGENT_ID}")
    print(f"DINGTALK_CORP_ID: {settings.DINGTALK_CORP_ID}")

    print("\n=== 3. 尝试通过手机号在钉钉通讯录中反查 UserID ===")
    try:
        token = await dingtalk_service.get_access_token()
        print(f"钉钉 AccessToken 获取成功: {token[:10]}...")
        dt_userid = await dingtalk_service.get_userid_by_mobile("13708247546")
        print(f"通过手机号 13708247546 查询钉钉 UserID 结果: {dt_userid}")
    except Exception as e:
        print(f"查询钉钉通讯录异常: {e}")

    db.close()

if __name__ == "__main__":
    asyncio.run(main())
