import uuid

from app.models.document import DocumentRevision
from app.models.workflow import ProcessTask
from app.services.dingtalk_service import dingtalk_service


def test_dingtalk_todo_full_lifecycle_on_document_approval(client, admin_headers: dict, test_db, monkeypatch):
    """
    测试 PLM 图纸会签审批待办接入钉钉官方待办任务 (DingTalk Todo OpenAPI) 全生命周期：
    1. 提交送审 -> 自动调用 create_todo_task 生成待办并写入 ProcessTask.dingtalk_todo_id
    2. 工艺审查通过 -> 自动调用 finish_todo_task 标记消项，流转生成下一节点终审待办
    3. 主管终审批准 -> 自动消项终审待办，图纸正式生效归档锁定
    """
    created_todo_ids = []
    finished_todo_ids = []

    async def tracking_create_todo(*args, **kwargs):
        new_id = f"dd_todo_{uuid.uuid4().hex[:8]}"
        created_todo_ids.append(new_id)
        return new_id

    async def tracking_finish_todo(operator_union_id, todo_task_id):
        finished_todo_ids.append(todo_task_id)
        return True

    monkeypatch.setattr(dingtalk_service, "create_todo_task", tracking_create_todo)
    monkeypatch.setattr(dingtalk_service, "finish_todo_task", tracking_finish_todo)

    code_suffix = uuid.uuid4().hex[:6]
    doc_code = f"DWG-TODO-{code_suffix}"

    # 1. 创建图文档草稿
    create_res = client.post("/api/v1/documents", json={
        "doc_code": doc_code,
        "doc_name": f"待办测试图纸 {code_suffix}",
        "doc_type": "PART_DRAWING",
        "category": "PLM",
        "security_level": "INTERNAL"
    }, headers=admin_headers)
    assert create_res.status_code == 200
    doc_data = create_res.json()["data"]
    doc_id = doc_data["id"]
    rev_id = doc_data["current_revision"]["id"]

    # 挂载图纸文件路径以满足送审前置检查
    rev = test_db.query(DocumentRevision).filter(DocumentRevision.id == rev_id).first()
    rev.file_path = f"/uploads/documents/{doc_code}.pdf"
    test_db.commit()

    # 2. 发起送审 (提交工艺审查)
    submit_res = client.post(f"/api/v1/documents/{doc_id}/revisions/{rev_id}/submit-approval", json={
        "notes": "发起图纸待办测试送审"
    }, headers=admin_headers)
    assert submit_res.status_code == 200

    # 验证工艺审查任务已生成钉钉待办 ID
    tasks = test_db.query(ProcessTask).filter(
        ProcessTask.node_id == "node_review_craft",
        ProcessTask.status == "PENDING"
    ).order_by(ProcessTask.id.desc()).all()
    assert len(tasks) > 0
    craft_task = tasks[0]
    assert craft_task.dingtalk_todo_id is not None
    assert craft_task.dingtalk_todo_id in created_todo_ids
    first_todo_id = craft_task.dingtalk_todo_id

    # 3. 工艺审查通过 (PASS)
    craft_pass_res = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow",
        params={"action": "PASS", "comment": "工艺审查合格，同意发布"},
        headers=admin_headers
    )
    assert craft_pass_res.status_code == 200

    # 验证首个工艺任务待办已被调用 finish_todo_task 消项
    assert first_todo_id in finished_todo_ids

    # 验证已生成主管终审任务，并派发了新的钉钉待办
    lead_tasks = test_db.query(ProcessTask).filter(
        ProcessTask.node_id == "node_approve_lead",
        ProcessTask.status == "PENDING"
    ).order_by(ProcessTask.id.desc()).all()
    assert len(lead_tasks) > 0
    lead_task = lead_tasks[0]
    assert lead_task.dingtalk_todo_id is not None
    assert lead_task.dingtalk_todo_id in created_todo_ids
    second_todo_id = lead_task.dingtalk_todo_id

    # 4. 技术主管终审批准 (PASS)
    final_pass_res = client.post(
        f"/api/v1/documents/{doc_id}/revisions/{rev_id}/approve-flow",
        params={"action": "PASS", "comment": "总工批准生效"},
        headers=admin_headers
    )
    assert final_pass_res.status_code == 200
    assert final_pass_res.json()["data"]["lifecycle_state"] == "RELEASED"

    # 验证主管终审待办已被自动调用 finish_todo_task 消项
    assert second_todo_id in finished_todo_ids
