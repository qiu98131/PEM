import uuid

from app.models.material import ItemRevision, Material
from app.models.routing import RoutingHeader, RoutingStep
from app.models.work_order import WorkOrder


def test_mes_work_center_crud(client, admin_headers, test_db):
    code = f"WC-TEST-{uuid.uuid4().hex[:6].upper()}"
    create_payload = {
        "center_code": code,
        "center_name": "超高压阀块试验工位",
        "workshop": "高压试验中心",
        "work_center_type": "TESTING",
        "capacity_hours_per_day": 16.0,
        "default_operator_name": "邱工",
        "location_desc": "试验楼102室",
        "status": 1,
    }

    # 1. 创建工作中心
    resp = client.post("/api/v1/mes/work-centers", json=create_payload, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["center_code"] == code
    wc_id = data["id"]

    # 2. 查询列表
    list_resp = client.get("/api/v1/mes/work-centers", headers=admin_headers)
    assert list_resp.status_code == 200
    assert any(it["id"] == wc_id for it in list_resp.json()["data"])

    # 3. 修改
    update_resp = client.put(
        f"/api/v1/mes/work-centers/{wc_id}",
        json={"center_name": "超高压阀块综合试验单元", "capacity_hours_per_day": 20.0},
        headers=admin_headers,
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["data"]["center_name"] == "超高压阀块综合试验单元"

    # 4. 软删除
    del_resp = client.delete(f"/api/v1/mes/work-centers/{wc_id}", headers=admin_headers)
    assert del_resp.status_code == 200


def test_mes_kitting_and_traveler_dispatch_and_execution(client, admin_headers, test_db):
    # 1. 准备测试主物料与版本
    mat_code = f"JT-PUMP-TEST-{uuid.uuid4().hex[:6].upper()}"
    mat = Material(
        code=mat_code,
        name="超高压试压泵总成",
        category="CP",
        unit="台",
        created_by="admin",
    )
    test_db.add(mat)
    test_db.flush()

    rev = ItemRevision(
        item_id=mat.id,
        revision="A",
        drawing_no="DWG-JT-PUMP-001",
        drawing_url="/drawings/DWG-JT-PUMP-001.pdf",
        stock_qty=10.0,
        safety_stock=2.0,
        is_current=True,
        created_by="admin",
    )
    test_db.add(rev)
    test_db.flush()
    mat.current_revision_id = rev.id
    test_db.flush()

    # 2. 准备工艺路线与标准工序
    routing = RoutingHeader(
        routing_code=f"RT-{mat_code}",
        routing_name="超高压泵标准装配工艺",
        material_id=mat.id,
        version="V1.0",
        status="RELEASED",
        is_current_effective=True,
        created_by="admin",
    )
    test_db.add(routing)
    test_db.flush()

    step1 = RoutingStep(
        routing_id=routing.id,
        step_no=10,
        op_code="OP-10",
        op_name="泵体精密机加工",
        work_center="数控机加单元",
        run_time=2.5,
        created_by="admin",
    )
    step2 = RoutingStep(
        routing_id=routing.id,
        step_no=20,
        op_code="OP-20",
        op_name="柱塞与高压密封总成部装",
        work_center="总装集成单元",
        run_time=3.0,
        created_by="admin",
    )
    test_db.add_all([step1, step2])
    test_db.flush()

    # 3. 准备工单
    wo = WorkOrder(
        order_no=f"WO-TEST-{mat_code}",
        job_no="T26012",
        material_id=mat.id,
        plan_qty=1.0,
        status="PENDING",
        created_by="admin",
    )
    test_db.add(wo)
    test_db.commit()

    # 4. 执行派工前齐套性预检
    kitting_resp = client.get(f"/api/v1/mes/kitting/check/{wo.id}", headers=admin_headers)
    assert kitting_resp.status_code == 200
    kitting_data = kitting_resp.json()["data"]
    assert kitting_data["drawing_ready"] is True
    assert kitting_data["routing_ready"] is True
    assert kitting_data["work_order_id"] == wo.id

    # 5. 派发电子工单流转卡 (Traveler Issue)
    dispatch_resp = client.post(
        "/api/v1/mes/travelers/dispatch",
        json={
            "work_order_id": wo.id,
            "serial_no": "T26012-PUMP-TEST-01",
            "force_release": False,
            "notes": "单元测试派工下达",
        },
        headers=admin_headers,
    )
    assert dispatch_resp.status_code == 200
    trv_data = dispatch_resp.json()["data"]
    assert trv_data["traveler_no"].startswith("TRV-")
    assert trv_data["status"] == "RELEASED"
    traveler_id = trv_data["id"]

    # 6. 查询流转卡明细与冻结快照
    detail_resp = client.get(f"/api/v1/mes/travelers/{traveler_id}", headers=admin_headers)
    assert detail_resp.status_code == 200
    detail = detail_resp.json()["data"]
    assert len(detail["frozen_routing_snapshot"]) == 2
    assert len(detail["executions"]) == 2
    exec1 = detail["executions"][0]
    assert exec1["operation_no"] == "OP-10"
    assert exec1["status"] == "PENDING"

    # 7. 第一工序开工打卡
    clock_resp = client.post(
        f"/api/v1/mes/operations/{exec1['id']}/clock-in",
        json={"operator_name": "李师傅"},
        headers=admin_headers,
    )
    assert clock_resp.status_code == 200
    assert clock_resp.json()["data"]["status"] == "IN_PROGRESS"

    # 8. 第一工序完工交验报工
    report_resp = client.post(
        f"/api/v1/mes/operations/{exec1['id']}/report",
        json={
            "good_qty": 1.0,
            "defect_qty": 0.0,
            "actual_runtime_mins": 145.0,
            "notes": "机加尺寸复检合格",
        },
        headers=admin_headers,
    )
    assert report_resp.status_code == 200
    assert report_resp.json()["data"]["status"] == "COMPLETED"

    # 9. 验证流转卡自动步进到下一工序 OP-20
    re_detail_resp = client.get(f"/api/v1/mes/travelers/{traveler_id}", headers=admin_headers)
    assert re_detail_resp.json()["data"]["current_operation_seq"] == 20

    # 10. 第二工序完工报工 ➔ 全流转卡完工并联动工单完工
    exec2 = detail["executions"][1]
    client.post(f"/api/v1/mes/operations/{exec2['id']}/clock-in", json={}, headers=admin_headers)
    report2_resp = client.post(
        f"/api/v1/mes/operations/{exec2['id']}/report",
        json={"good_qty": 1.0, "defect_qty": 0.0},
        headers=admin_headers,
    )
    assert report2_resp.status_code == 200

    final_detail = client.get(f"/api/v1/mes/travelers/{traveler_id}", headers=admin_headers).json()["data"]
    assert final_detail["status"] == "COMPLETED"
