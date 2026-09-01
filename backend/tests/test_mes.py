import uuid


def test_pressure_test_and_certificate(client, admin_headers):
    # 1. 列表查询
    res_list = client.get("/api/v1/pressure-tests?page=1&size=5", headers=admin_headers)
    assert res_list.status_code == 200
    assert res_list.json()["code"] == 0

    # 2. 录入打压记录 (自动注入当前操作员 user_id)
    test_sn = f"SN-{uuid.uuid4().hex[:6].upper()}"
    res_record = client.post("/api/v1/pressure-tests", json={
        "sn_code": test_sn,
        "test_type": "水压耐压/爆破试验",
        "target_pressure_mpa": 70.0,
        "hold_time_seconds": 300,
        "allow_drop_mpa": 0.5,
        "actual_max_pressure": 70.2,
        "actual_drop_mpa": 0.1,
        "curve_data": [{"time": 0, "pressure": 0}, {"time": 60, "pressure": 70.2}]
    }, headers=admin_headers)
    assert res_record.status_code == 200
    test_data = res_record.json()["data"]
    test_id = test_data["id"]
    assert test_data["result"] == "PASS"
    assert test_data["operator_id"] is not None
    assert test_data["operator_name"] is not None

    # 3. 获取出厂检验合格证数据
    res_cert = client.get(f"/api/v1/pressure-tests/{test_id}/certificate", headers=admin_headers)
    assert res_cert.status_code == 200
    cert = res_cert.json()["data"]
    assert cert["sn_code"] == test_sn
    assert cert["result"] == "PASS"
    assert "CALIB-" in cert["cert_no"]


def test_operation_master_and_standard_process_routing(client, admin_headers):
    """测试标准工序主数据 (mm_mes_operation) CRUD 与选项列表"""
    op_code = f"OP-{uuid.uuid4().hex[:4].upper()}-TEST"
    res_op = client.post("/api/v1/work-orders/operations", json={
        "op_code": op_code,
        "op_name": "超高压阀体微孔脉冲去毛刺",
        "work_center": "特种清洗站",
        "standard_hours": 1.8,
        "is_quality_check_point": True,
        "sort_order": 25
    }, headers=admin_headers)
    assert res_op.status_code == 200
    op = res_op.json()["data"]
    op_id = op["id"]
    assert op["op_code"] == op_code
    assert op["standard_hours"] == 1.8

    # 查询下拉
    res_opts = client.get("/api/v1/work-orders/operations/options", headers=admin_headers)
    assert res_opts.status_code == 200
    assert any(o["id"] == op_id for o in res_opts.json()["data"])


def test_work_order_and_reporting_dual_identity_storage(client, admin_headers):
    """测试工单与扫码报工人员“姓名 + user_id / 钉钉ID”双存审计机制与工序流转"""
    # 1. 创建物料
    mat_code = f"MAT-MES-{uuid.uuid4().hex[:6].upper()}"
    res_mat = client.post("/api/v1/materials", json={
        "code": mat_code,
        "name": "高压调压阀组装总成",
        "category": "SELF_MADE",
        "unit": "台",
        "revision": "A"
    }, headers=admin_headers)
    mat_id = res_mat.json()["data"]["id"]

    # 2. 查询标准工序
    res_opts = client.get("/api/v1/work-orders/operations/options", headers=admin_headers)
    ops = res_opts.json()["data"]
    first_op = ops[0] if ops else None

    # 3. 创建工单，关联负责人与第一道工序
    wo_no = f"WO-TEST-{uuid.uuid4().hex[:6].upper()}"
    res_wo = client.post("/api/v1/work-orders", json={
        "order_no": wo_no,
        "material_id": mat_id,
        "plan_qty": 2.0,
        "operation_id": first_op["id"] if first_op else None,
        "priority": "URGENT"
    }, headers=admin_headers)
    assert res_wo.status_code == 200
    wo = res_wo.json()["data"]
    wo_id = wo["id"]
    assert wo["manager_name"] is not None
    if first_op:
        assert wo["current_step"] == first_op["op_name"]

    # 4. 扫码报工，验证 user_id / worker_name / dingtalk_userid 双存注入
    res_rep = client.post(f"/api/v1/work-orders/{wo_id}/report", json={
        "operation_id": first_op["id"] if first_op else None,
        "report_qty": 1.0,
        "hours_spent": 1.5,
        "notes": "首件试制打样完成"
    }, headers=admin_headers)
    assert res_rep.status_code == 200
    rep = res_rep.json()["data"]
    assert rep["worker_name"] is not None
    assert rep["user_id"] is not None
    assert rep["report_qty"] == 1.0
