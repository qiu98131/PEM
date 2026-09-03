from app.services.log_service import log_service


def test_operation_and_login_logs_workflow(client, admin_headers):
    """测试操作日志与登录审计日志完整工作流"""
    # 1. 模拟写入一条操作日志与登录日志
    log_service.record_operation_log_sync(
        module="基础平台",
        business_type="INSERT",
        title="测试操作审计动作",
        method="POST",
        request_url="/api/v1/materials",
        operator_name="超管邱富彬",
        oper_ip="127.0.0.1",
        oper_param='{"name": "测试阀体", "password": "***"}',
        status=1,
        cost_time=15
    )

    log_service.record_login_log_sync(
        username="admin_test",
        user_name="超管邱富彬",
        login_type="PASSWORD",
        ip_address="127.0.0.1",
        browser="Chrome/120",
        status=1,
        msg="测试登录成功"
    )

    # 2. 查询操作日志列表
    res_oper = client.get("/api/v1/logs/operations", headers=admin_headers)
    assert res_oper.status_code == 200
    oper_json = res_oper.json()["data"]
    assert isinstance(oper_json["items"], list)
    assert oper_json["total"] >= 1
    log_id = oper_json["items"][0]["id"]

    # 3. 获取操作日志详情
    res_detail = client.get(f"/api/v1/logs/operations/{log_id}", headers=admin_headers)
    assert res_detail.status_code == 200
    detail_data = res_detail.json()["data"]
    assert detail_data["id"] == log_id
    assert detail_data["module"] is not None

    # 4. 查询登录日志列表
    res_login = client.get("/api/v1/logs/logins", headers=admin_headers)
    assert res_login.status_code == 200
    login_json = res_login.json()["data"]
    assert isinstance(login_json["items"], list)
    assert login_json["total"] >= 1

    # 5. 获取今日统计概览
    res_stats = client.get("/api/v1/logs/stats", headers=admin_headers)
    assert res_stats.status_code == 200
    stats_data = res_stats.json()["data"]
    assert "today_oper_count" in stats_data
    assert "today_oper_success_rate" in stats_data
    assert "today_login_count" in stats_data

    # 6. 批量删除操作日志
    res_del = client.post("/api/v1/logs/operations/batch-delete", json={"ids": [log_id]}, headers=admin_headers)
    assert res_del.status_code == 200
    assert res_del.json()["code"] == 0


def test_log_unauthorized_access(client):
    """测试匿名访问日志端点被 401 拦截"""
    res = client.get("/api/v1/logs/operations")
    assert res.status_code == 401
