import time
from datetime import datetime

from app.core.database import SessionLocal
from app.models.message import MessageUser
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service
from app.services.message_service import message_service


def main():
    db = SessionLocal()
    user = db.query(User).filter(User.mobile == "13708247546").first()
    if not user:
        print("未找到手机号为 13708247546 的用户！")
        db.close()
        return

    print(f"目标接收人：ID={user.id}, 姓名={user.name}, 手机={user.mobile}, 钉钉UserID={user.dingtalk_userid}")

    curr_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    title = "【制造系统通知】钉钉免登域名对齐验证"
    content = (
        f"尊敬的 {user.name}（手机号 {user.mobile}）：\n\n"
        f"您好！钉钉免登域名已与企业微应用（AgentId: 4891849565）后台登记的首页地址对齐。\n\n"
        f"- 发送时间：{curr_time}\n"
        f"- 消息类别：工作流待办/系统通知 (TASK/SYSTEM)\n"
        f"- 跳转地址：http://192.168.0.2:3000/dashboard\n"
        f"- 修复说明：钉钉 JSAPI 原生鉴权要求访问域名与微应用后台登记一致。现已将跳转域名由 localhost 切换为微应用登记的 192.168.0.2:3000，彻底消除 errorCode:9，支持客户端内静默免登。\n\n"
        f"请点击下方按钮直接免登进入制造管理系统看板。"
    )

    print("\n正在通过 message_service.send_notification 发送真实通知...")
    msg = message_service.send_notification(
        db=db,
        title=title,
        content=content,
        user_ids=[user.id],
        msg_type="TASK",
        priority="URGENT",
        link_url="/dashboard",
        push_dingtalk=True,
        sender_name="制造管理系统流程引擎"
    )

    print("\n=== 1. 站内信数据库落库验证 ===")
    print(f"消息 ID (Message.id): {msg.id}")
    print(f"消息标题: {msg.title}")
    print(f"消息类型: {msg.type}, 优先级: {msg.priority}")
    print(f"发送时间: {msg.send_time}")
    print(f"钉钉任务 ID (dingtalk_task_id): {msg.dingtalk_task_id}")

    # 查收件箱明细
    mu = db.query(MessageUser).filter(MessageUser.message_id == msg.id, MessageUser.user_id == user.id).first()
    if mu:
        print(f"收件箱记录 (MessageUser.id): {mu.id}, 接收人ID={mu.user_id}, 已读状态={mu.is_read}")
    else:
        print("警告：未找到对应的 MessageUser 收件箱记录！")

    print("\n=== 2. 钉钉工作通知投递状态验证 ===")
    if msg.dingtalk_task_id:
        print(f"钉钉任务 TaskID: {msg.dingtalk_task_id}")
        try:
            import asyncio
            time.sleep(1.5)
            diag = asyncio.run(dingtalk_service.get_send_result(msg.dingtalk_task_id))
            print(f"钉钉开放平台投递状态明细: {diag}")
        except Exception as e:
            print(f"查询钉钉投递明细异常: {e}")
    else:
        print("未生成 dingtalk_task_id，请检查钉钉推送日志。")

    db.close()

if __name__ == "__main__":
    main()
