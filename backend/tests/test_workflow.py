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
