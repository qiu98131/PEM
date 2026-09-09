from app.core.database import SessionLocal
from app.models.document import Document, DocumentRevision
from app.models.user import User
from app.models.workflow import ProcessInstance, ProcessTask
from app.services.message_service import message_service


def main():
    db = SessionLocal()
    # 查找任务 1096 (或最新的待办图纸审批任务)
    task = db.query(ProcessTask).filter(ProcessTask.id == 1096).first()
    if not task or task.status != "PENDING":
        task = db.query(ProcessTask).filter(ProcessTask.status == "PENDING").order_by(ProcessTask.id.desc()).first()

    if not task:
        print("未找到任何待办审批任务")
        db.close()
        return

    inst = db.query(ProcessInstance).filter(ProcessInstance.id == task.instance_id).first()
    if not inst:
        print(f"未找到流程实例: {task.instance_id}")
        db.close()
        return

    # 从 form_data 中获取 doc 信息
    form_data = inst.form_data or {}
    doc_id = form_data.get("doc_id")
    doc = db.query(Document).filter(Document.id == doc_id).first() if doc_id else None
    if not doc:
        doc = db.query(Document).filter(Document.doc_code == "3DY1500.1").first()

    rev_id = form_data.get("revision_id")
    rev = db.query(DocumentRevision).filter(DocumentRevision.id == rev_id).first() if rev_id else None
    if not rev and doc:
        rev = doc.current_revision

    target_user = db.query(User).filter(User.id == task.assignee_id).first()
    if not target_user:
        print(f"未找到待办人: {task.assignee_id}")
        db.close()
        return

    doc_code = doc.doc_code if doc else form_data.get("doc_code", "3DY1500.1")
    doc_name = doc.doc_name if doc else form_data.get("doc_name", "液力端")
    rev_str = rev.revision if rev else form_data.get("revision", "A")

    print(f"待办任务 ID: {task.id}, 节点: {task.node_name}, 待办人: {target_user.name} (手机: {target_user.mobile})")
    print(f"图纸: [{doc_code}] {doc_name} (Rev {rev_str}), 送审人: {inst.initiator_name}")

    st_str = inst.start_time.strftime("%Y-%m-%d %H:%M:%S") if inst.start_time else ""
    msg = message_service.send_notification(
        db=db,
        title=f"【待办审批】图纸会签审查：[{doc_code}] {doc_name} (Rev {rev_str})",
        content=(
            f"您有一笔图纸会签审查待办任务【{task.node_name}】需要处理。\n\n"
            f"- 图纸代号：{doc_code}\n"
            f"- 图纸名称：{doc_name}\n"
            f"- 设计版本：Rev {rev_str}\n"
            f"- 送审人员：{inst.initiator_name}\n"
            f"- 送审时间：{st_str}\n"
            f"- 提醒渠道：系统站内信与钉钉工作通知双推已生效！\n\n"
            f"请点击下方按钮直接前往图文档中心查阅图纸并签署审批意见。"
        ),
        user_ids=[target_user.id],
        msg_type="TASK",
        priority="URGENT",
        link_url="/documents",
        push_dingtalk=True,
        sender_name="PLM图文档引擎"
    )

    print(f"推送完成: Message ID = {msg.id}, 钉钉 TaskID = {msg.dingtalk_task_id}")
    db.close()

if __name__ == "__main__":
    main()
