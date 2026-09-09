import sys

from app.core.database import SessionLocal
from app.models.workflow import ProcessDefinition, ProcessInstance


def clean_duplicate_test_workflows(dry_run: bool = False):
    db = SessionLocal()
    try:
        # 1. 查找历史测试残留与重复的流程模型
        # 这些是由早期测试生成的 FLOW_TEST_PLM_* 与 FLOW_EXEC_TEST_*
        all_candidates = db.query(ProcessDefinition).filter(
            (ProcessDefinition.process_code.like("FLOW_TEST_PLM_%")) |
            (ProcessDefinition.process_code.like("FLOW_EXEC_TEST_%")) |
            (ProcessDefinition.process_code.like("FLOW_NOTIF_TEST_%"))
        ).order_by(ProcessDefinition.id.asc()).all()

        print(f"[*] 扫描到测试流程候选记录: {len(all_candidates)} 条")

        # 安全防护检查：若存在任何一条被流程实例引用的记录，坚决拦截
        to_delete = []
        for p in all_candidates:
            inst_cnt = db.query(ProcessInstance).filter(ProcessInstance.process_id == p.id).count()
            if inst_cnt > 0:
                print(f"[!] 警告：流程 ID={p.id}, Code={p.process_code} 存在 {inst_cnt} 个关联实例，已跳过！")
            else:
                to_delete.append(p)

        print(f"[*] 经过实例关联安全校验，确认待清理的垃圾记录共: {len(to_delete)} 条")

        if dry_run:
            print("[!] 当前处于 dry_run 预检模式，未执行真实删除。")
            db.close()
            return

        # 2. 执行物理删除
        deleted_count = 0
        for p in to_delete:
            db.delete(p)
            deleted_count += 1

        db.commit()
        print(f"[+] 成功从数据库物理删除 {deleted_count} 条重复测试垃圾流程！")

        # 3. 统计并展示清理后剩余的合法业务流程
        remaining = db.query(ProcessDefinition).filter(ProcessDefinition.is_deleted == False).order_by(ProcessDefinition.id.asc()).all()
        print(f"\n=== 清理后当前有效业务流程 ({len(remaining)} 条) ===")
        for r in remaining:
            inst_cnt = db.query(ProcessInstance).filter(ProcessInstance.process_id == r.id).count()
            print(f"  - ID={r.id:3d} | Code={r.process_code:25s} | Name={r.process_name:30s} | 实例数={inst_cnt}")

    except Exception as e:
        db.rollback()
        print(f"[-] 清理过程异常已回滚: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    is_dry = "--dry-run" in sys.argv
    clean_duplicate_test_workflows(dry_run=is_dry)
