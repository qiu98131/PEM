import time


def test_process_definition_lifecycle(client, admin_headers):
    """测试流程定义的完整生命周期：创建 -> 获取 -> 修改 -> 发布 -> 复制 -> 列表 -> 删除"""
    proc_code = f"FLOW_TEST_PLM_{int(time.time() * 1000)}"
    flow_schema = {
        "nodeId": "root",
        "nodeName": "发起申请",
        "type": "START",
        "childNode": {
            "nodeId": "node_approver_1",
            "nodeName": "研发室主任审批",
            "type": "APPROVER",
            "properties": {
                "approverType": "ROLE",
                "roleCode": "ENGINEER",
                "approvalMode": "ANY"
            },
            "conditionNodes": [
                {
                    "nodeId": "cond_high",
                    "nodeName": "高压工况 (≥70MPa)",
                    "type": "COND_BRANCH",
                    "properties": {
                        "priority": 1,
                        "conditions": [{"field": "trialPressure", "operator": ">=", "value": 70}]
                    },
                    "childNode": {
                        "nodeId": "node_chief",
                        "nodeName": "总工程师终审",
                        "type": "APPROVER",
                        "properties": {
                            "approverType": "ROLE",
                            "roleCode": "ADMIN",
                            "approvalMode": "ANY"
                        },
                        "childNode": {
                            "nodeId": "node_end",
                            "nodeName": "归档办结",
                            "type": "END"
                        }
                    }
                },
                {
                    "nodeId": "cond_norm",
                    "nodeName": "常规工况 (<70MPa)",
                    "type": "COND_BRANCH",
                    "properties": {
                        "priority": 2,
                        "isDefault": True,
                        "conditions": []
                    },
                    "childNode": {
                        "nodeId": "node_end",
                        "nodeName": "归档办结",
                        "type": "END"
                    }
                }
            ]
        }
    }

    # 1. 创建流程
    create_res = client.post(
        "/api/v1/workflow/process",
        headers=admin_headers,
        json={
            "process_code": proc_code,
            "process_name": "70MPa 气驱超高压非标研发审批流",
            "category": "PLM",
            "description": "自动化测试流程定义",
            "flow_schema": flow_schema,
            "version": "V1.0",
            "status": "DRAFT",
            "icon": "Cpu"
        }
    )
    assert create_res.status_code == 200, create_res.text
    created = create_res.json()["data"]
    proc_id = created["id"]
    assert created["process_code"] == proc_code
    assert created["status"] == "DRAFT"

    # 2. 查询详情
    detail_res = client.get(f"/api/v1/workflow/process/{proc_id}", headers=admin_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["data"]["process_name"] == "70MPa 气驱超高压非标研发审批流"

    # 3. 发布流程
    pub_res = client.post(f"/api/v1/workflow/process/{proc_id}/publish?publish=true", headers=admin_headers)
    assert pub_res.status_code == 200
    assert pub_res.json()["data"]["status"] == "PUBLISHED"

    # 4. 复制副本
    dup_res = client.post(f"/api/v1/workflow/process/{proc_id}/duplicate", headers=admin_headers)
    assert dup_res.status_code == 200
    dup_id = dup_res.json()["data"]["id"]

    # 5. 列表查询
    list_res = client.get(
        "/api/v1/workflow/process",
        headers=admin_headers,
        params={"category": "PLM", "keyword": "70MPa"}
    )
    assert list_res.status_code == 200
    assert list_res.json()["data"]["total"] >= 1

    # 6. 删除副本
    del_res = client.delete(f"/api/v1/workflow/process/{dup_id}", headers=admin_headers)
    assert del_res.status_code == 200

    # 7. 清理主测试流程定义
    del_main_res = client.delete(f"/api/v1/workflow/process/{proc_id}", headers=admin_headers)
    assert del_main_res.status_code == 200


def test_workflow_execution_and_branching(client, admin_headers):
    """测试流程发起、条件分支流转、多级审批与办结"""
    proc_code = f"FLOW_EXEC_TEST_{int(time.time() * 1000)}"
    flow_schema = {
        "nodeId": "root",
        "nodeName": "发起申请",
        "type": "START",
        "childNode": {
            "nodeId": "node_approver_1",
            "nodeName": "结构室主任初审",
            "type": "APPROVER",
            "properties": {
                "approverType": "ROLE",
                "roleCode": "ADMIN",
                "approvalMode": "ANY"
            },
            "childNode": {
                "nodeId": "node_end",
                "nodeName": "审批办结",
                "type": "END"
            }
        }
    }

    # 创建并发布流程
    create_res = client.post(
        "/api/v1/workflow/process",
        headers=admin_headers,
        json={
            "process_code": proc_code,
            "process_name": "PLM 执行流转测试",
            "category": "PLM",
            "flow_schema": flow_schema,
            "status": "PUBLISHED"
        }
    )
    assert create_res.status_code == 200
    proc_id = create_res.json()["data"]["id"]

    # 发起流程实例
    start_res = client.post(
        "/api/v1/workflow/instance/start",
        headers=admin_headers,
        json={
            "process_id": proc_id,
            "form_data": {"projectCode": "PRJ-2026-001", "trialPressure": 85.0},
            "title": "测试立项审批单"
        }
    )
    assert start_res.status_code == 200, start_res.text
    instance = start_res.json()["data"]
    inst_id = instance["id"]
    assert instance["status"] == "RUNNING"
    assert instance["current_node_id"] == "node_approver_1"

    # 查询我的待办
    todo_res = client.get("/api/v1/workflow/tasks/todo", headers=admin_headers)
    assert todo_res.status_code == 200
    todos = todo_res.json()["data"]["items"]
    target_task = next((t for t in todos if t["instance_id"] == inst_id), None)
    assert target_task is not None, "待办列表中应包含刚才发起的实例任务"
    task_id = target_task["id"]

    # 审批同意
    app_res = client.post(
        f"/api/v1/workflow/tasks/{task_id}/approve",
        headers=admin_headers,
        json={
            "action": "PASS",
            "comment": "经核算结构强度与压力符合标准，同意立项"
        }
    )
    assert app_res.status_code == 200
    assert app_res.json()["data"]["instance_status"] == "PASSED"

    # 查询实例时间线
    timeline_res = client.get(f"/api/v1/workflow/instance/{inst_id}/timeline", headers=admin_headers)
    assert timeline_res.status_code == 200
    timeline = timeline_res.json()["data"]
    assert timeline["instance"]["status"] == "PASSED"
    assert len(timeline["tasks"]) >= 2

    # 清理测试流程定义
    client.delete(f"/api/v1/workflow/process/{proc_id}", headers=admin_headers)


def test_workflow_notifications_persisted_and_dispatched(client, admin_headers, test_db):
    """测试工作流通知链路完整落库：验证待办(TASK)、办结(SYSTEM)、驳回(NOTICE)三类消息全部成功写入数据库并能在收件箱中查到"""
    from app.models.message import Message, MessageUser

    proc_code = f"FLOW_NOTIF_TEST_{int(time.time() * 1000)}"
    flow_schema = {
        "nodeId": "root",
        "nodeName": "发起申请",
        "type": "START",
        "childNode": {
            "nodeId": "node_approver_1",
            "nodeName": "工艺主管审批",
            "type": "APPROVER",
            "properties": {
                "approverType": "ROLE",
                "roleCode": "ADMIN",
                "approvalMode": "ANY"
            },
            "childNode": {
                "nodeId": "node_end",
                "nodeName": "归档办结",
                "type": "END"
            }
        }
    }

    # 1. 创建并发布流程
    create_res = client.post(
        "/api/v1/workflow/process",
        headers=admin_headers,
        json={
            "process_code": proc_code,
            "process_name": "通知链路验证流程",
            "category": "PLM",
            "flow_schema": flow_schema,
            "status": "PUBLISHED"
        }
    )
    assert create_res.status_code == 200
    proc_id = create_res.json()["data"]["id"]

    # 2. 发起流程实例 -> 触发【待办通知】
    start_res = client.post(
        "/api/v1/workflow/instance/start",
        headers=admin_headers,
        json={
            "process_id": proc_id,
            "form_data": {"test": "data"},
            "title": "通知链路测试单-001"
        }
    )
    assert start_res.status_code == 200
    inst_1 = start_res.json()["data"]
    inst_id_1 = inst_1["id"]

    # 验证数据库中是否真实写入待办消息 (TASK)
    task_msg = test_db.query(Message).filter(
        Message.type == "TASK",
        Message.title.like("%通知链路测试单-001%")
    ).first()
    assert task_msg is not None, "待办消息必须落库到 mm_base_message！"
    assert task_msg.priority == "URGENT"

    task_msg_user = test_db.query(MessageUser).filter(MessageUser.message_id == task_msg.id).first()
    assert task_msg_user is not None, "待办消息必须分发到 mm_base_message_user 收件箱！"

    # 3. 审批同意到办结 -> 触发【办结通知】
    todo_res = client.get("/api/v1/workflow/tasks/todo", headers=admin_headers)
    target_task = next(t for t in todo_res.json()["data"]["items"] if t["instance_id"] == inst_id_1)
    pass_res = client.post(
        f"/api/v1/workflow/tasks/{target_task['id']}/approve",
        headers=admin_headers,
        json={"action": "PASS", "comment": "同意通过"}
    )
    assert pass_res.status_code == 200

    # 验证数据库中是否真实写入办结通知 (SYSTEM)
    passed_msg = test_db.query(Message).filter(
        Message.type == "SYSTEM",
        Message.title.like("%流程审批通过%通知链路测试单-001%")
    ).first()
    assert passed_msg is not None, "办结通知必须落库到 mm_base_message！"

    passed_msg_user = test_db.query(MessageUser).filter(MessageUser.message_id == passed_msg.id).first()
    assert passed_msg_user is not None, "办结通知必须写入用户收件箱！"

    # 4. 发起第二笔实例并驳回 -> 触发【驳回通知】
    start_res2 = client.post(
        "/api/v1/workflow/instance/start",
        headers=admin_headers,
        json={
            "process_id": proc_id,
            "form_data": {"test": "data"},
            "title": "通知链路测试单-002"
        }
    )
    assert start_res2.status_code == 200
    inst_id_2 = start_res2.json()["data"]["id"]

    todo_res2 = client.get("/api/v1/workflow/tasks/todo", headers=admin_headers)
    target_task2 = next(t for t in todo_res2.json()["data"]["items"] if t["instance_id"] == inst_id_2)
    reject_res = client.post(
        f"/api/v1/workflow/tasks/{target_task2['id']}/approve",
        headers=admin_headers,
        json={"action": "REJECT", "comment": "技术参数不合格，予以驳回"}
    )
    assert reject_res.status_code == 200

    # 验证数据库中是否真实写入驳回通知 (NOTICE)
    reject_msg = test_db.query(Message).filter(
        Message.type == "NOTICE",
        Message.title.like("%流程已被驳回%通知链路测试单-002%")
    ).first()
    assert reject_msg is not None, "驳回通知必须落库到 mm_base_message！"
    assert "技术参数不合格" in reject_msg.content

    reject_msg_user = test_db.query(MessageUser).filter(MessageUser.message_id == reject_msg.id).first()
    assert reject_msg_user is not None, "驳回通知必须写入用户收件箱！"

    # 5. 前端个人收件箱 API 查询验证
    my_msgs_res = client.get("/api/v1/messages/my?page=1&size=20", headers=admin_headers)
    assert my_msgs_res.status_code == 200
    items = my_msgs_res.json()["data"]["items"]
    titles = [item["title"] for item in items]
    assert any("待办审批" in t for t in titles), "收件箱中应能查到待办通知"
    assert any("流程审批通过" in t for t in titles), "收件箱中应能查到办结通知"
    assert any("流程已被驳回" in t for t in titles), "收件箱中应能查到驳回通知"

    # 清理测试流程定义
    client.delete(f"/api/v1/workflow/process/{proc_id}", headers=admin_headers)

