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

    from app.core.database import SessionLocal
    from app.models.log import LoginLog
    db = SessionLocal()
    db.query(LoginLog).filter(LoginLog.username == "admin_test").update(
        {LoginLog.is_deleted: True}, synchronize_session=False
    )
    db.commit()
    db.close()


def test_log_unauthorized_access(client):
    """测试匿名访问日志端点被 401 拦截"""
    res = client.get("/api/v1/logs/operations")
    assert res.status_code == 401


def test_no_anonymous_user_in_logs_and_dingtalk_login_audit(client, admin_headers, monkeypatch):
    """测试取消匿名登录与拒绝记录匿名操作日志，且钉钉实名登录正确记录至登录日志"""
    from app.core.database import SessionLocal
    from app.models.log import LoginLog
    from app.models.user import User
    from app.services.dingtalk_service import dingtalk_service

    # 1. 尝试写入“匿名用户”操作日志应被直接忽略
    log_service.record_operation_log_sync(
        module="基础平台",
        business_type="INSERT",
        title="非法匿名动作",
        method="POST",
        request_url="/api/v1/auth/dingtalk-login",
        operator_name="匿名用户",
        oper_ip="127.0.0.1",
        status=1
    )

    res_oper = client.get("/api/v1/logs/operations?keyword=非法匿名动作", headers=admin_headers)
    assert res_oper.status_code == 200
    assert res_oper.json()["data"]["total"] == 0

    created_test_login_ids = []
    try:
        # 2. 模拟非企业通讯录外部人员扫码登录 -> 必须被 403 拒绝，禁止自动创建匿名/孤立账号
        async def _mock_stranger_info(code, auth_type="oauth"):
            return {
                "userid": "stranger_outside_999999",
                "unionid": "stranger_union_999999",
                "name": "外部陌生人",
                "mobile": "19999999999"
            }

        monkeypatch.setattr(dingtalk_service, "get_user_info_by_code", _mock_stranger_info)
        res_stranger = client.post("/api/v1/auth/dingtalk-login", json={
            "auth_code": "stranger_code_123",
            "auth_type": "oauth"
        })
        assert res_stranger.status_code == 403
        assert "禁止匿名或外部人员登录" in res_stranger.json()["msg"]

        # 3. 模拟在册实名员工钉钉免登 -> 必须成功并记录实名 LoginLog
        db = SessionLocal()
        real_user = db.query(User).filter(User.is_deleted == False, User.is_active == True, User.dingtalk_userid.isnot(None)).first()
        real_userid = real_user.dingtalk_userid
        real_name = real_user.name
        db.close()

        async def _mock_real_employee_info(code, auth_type="jsapi"):
            return {
                "userid": real_userid,
                "name": real_name,
                "department": "技术研发中心"
            }

        monkeypatch.setattr(dingtalk_service, "get_user_info_by_code", _mock_real_employee_info)
        res_real = client.post("/api/v1/auth/dingtalk-login", json={
            "auth_code": "valid_emp_code_456",
            "auth_type": "jsapi"
        })
        assert res_real.status_code == 200

        res_logins = client.get(f"/api/v1/logs/logins?username={real_name}", headers=admin_headers)
        assert res_logins.status_code == 200
        login_items = res_logins.json()["data"]["items"]
        assert any(item["user_name"] == real_name and item["login_type"] == "DINGTALK_JSAPI" for item in login_items)
        if login_items:
            created_test_login_ids.append(login_items[0]["id"])
    finally:
        db = SessionLocal()
        db.query(LoginLog).filter(
            (LoginLog.username == "stranger_outside_999999") |
            (LoginLog.id.in_(created_test_login_ids))
        ).update({LoginLog.is_deleted: True}, synchronize_session=False)
        db.commit()
        db.close()


