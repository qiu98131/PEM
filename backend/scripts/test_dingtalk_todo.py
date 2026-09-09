import argparse
import asyncio
from datetime import datetime

from app.core.database import SessionLocal
from app.models.user import User
from app.services.dingtalk_service import dingtalk_service


async def main():
    parser = argparse.ArgumentParser(description="钉钉官方待办任务 (DingTalk Todo) 联调测试工具")
    parser.add_argument("--mobile", type=str, default="13708247546", help="目标员工手机号")
    parser.add_argument("--keep", action="store_true", help="是否保留待办不自动消项/删除 (默认自动消项)")
    args = parser.parse_args()

    db = SessionLocal()
    user = db.query(User).filter(User.mobile == args.mobile).first()
    if not user:
        print(f"[-] 错误：未在数据库中找到手机号为 {args.mobile} 的员工！")
        db.close()
        return

    print(f"[*] 目标员工：ID={user.id}, 姓名={user.name}, 手机={user.mobile}")

    # 自动解析/同步 UnionID
    union_id = dingtalk_service.get_or_sync_user_unionid(db, user)
    if not union_id:
        print("[-] 错误：未能获取目标用户的钉钉 UnionID，请检查钉钉通讯录权限与网络连接。")
        db.close()
        return

    print(f"[+] 成功锁定钉钉 UnionID: {union_id}")
    curr_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    subject = f"【PLM待办】制造管理系统待办功能联调验证 ({curr_time})"
    description = (
        f"审批人：{user.name}\n"
        f"发送时间：{curr_time}\n"
        f"任务类型：PLM工作流会签待办\n"
        f"功能说明：本任务用于验证 PLM 审批接入钉钉官方待办模块的实时同步与办结消项特性。"
    )

    print("\n[*] 正在调用 DingTalk Todo OpenAPI 创建官方待办任务...")
    todo_id = await dingtalk_service.create_todo_task(
        operator_union_id=union_id,
        executor_union_ids=[union_id],
        subject=subject,
        description=description,
        detail_url="/dashboard",
        source_id=f"plm_verify_{int(datetime.now().timestamp())}",
        priority=30
    )

    if not todo_id:
        print("[-] 待办任务创建失败！请检查钉钉开放平台是否已开通待办读写权限 (Todo.Todo.Write)。")
        db.close()
        return

    print(f"[+] 钉钉待办创建成功！TaskID = {todo_id}")
    print(f"[*] 请打开手机/电脑端钉钉，点击底栏或侧边栏【待办】，确认是否已收到主题为：\n    '{subject}' 的待办事项。")

    if args.keep:
        print("[!] 用户指定了 --keep 参数，已保留该待办供手工在钉钉端点击体验。")
    else:
        print("\n[*] 系统将在 5 秒后自动模拟流程办结，执行消项 (Done)...")
        await asyncio.sleep(5)
        ok = await dingtalk_service.finish_todo_task(
            operator_union_id=union_id,
            todo_task_id=todo_id
        )
        if ok:
            print("[+] 消项成功！钉钉端待办已标记为已完成并从主待办列表划掉。")
        else:
            print("[-] 消项调用失败，请查看日志。")

    db.close()


if __name__ == "__main__":
    asyncio.run(main())
