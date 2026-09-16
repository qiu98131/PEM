import uuid
from datetime import date, timedelta

from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine
from app.models.project import Project
from app.models.work_order import WorkOrder


def _setup_pipeline_env(test_db, job_no: str = "T26888"):
    mat = Material(
        code=f"{job_no}-3DY400-60",
        name="智能超高压注水试压机组",
        category="CP",
        unit="台",
        status=1,
        created_by="admin"
    )
    test_db.add(mat)
    test_db.flush()

    order = SalesOrder(
        order_no=f"SO-PIPE-{uuid.uuid4().hex[:6].upper()}",
        customer_id=1,
        customer_name="中国航天科技集团六院",
        order_type="T",
        job_no=job_no,
        sign_date=date.today(),
        promise_date=date.today() + timedelta(days=60),
        status="CONFIRMED",
        created_by="admin"
    )
    test_db.add(order)
    test_db.flush()

    line = SalesOrderLine(
        order_id=order.id,
        line_no=1,
        material_id=mat.id,
        material_code=mat.code,
        material_name=mat.name,
        qty=1.0,
        unit="台",
        created_by="admin"
    )
    test_db.add(line)
    test_db.flush()

    proj = Project(
        project_no=f"PRJ-{job_no}",
        name=f"【{job_no}】航天超高压注水试验项目",
        customer="中国航天科技集团六院",
        job_no=job_no,
        job_type="T",
        yy=26,
        seq_no=888,
        sales_order_id=order.id,
        status="IN_PRODUCTION",
        created_by="admin"
    )
    test_db.add(proj)
    test_db.flush()

    wo = WorkOrder(
        order_no=f"WO-{job_no}-ASSY",
        job_no=job_no,
        project_id=proj.id,
        material_id=mat.id,
        manager_name="张总装",
        plan_qty=1.0,
        completed_qty=1.0,
        current_step="总装完成与联机准备",
        status="IN_PROGRESS",
        created_by="admin"
    )
    test_db.add(wo)
    test_db.commit()

    return {
        "job_no": job_no,
        "material": mat,
        "order": order,
        "project": proj,
        "work_order": wo
    }


def test_shopfloor_to_shipping_full_flow(client, admin_headers, test_db):
    """
    测试从装配完工 -> 联调双签 -> 压力验收合格证 -> 包装发运出库 -> 全链查询端到端闭环
    """
    env = _setup_pipeline_env(test_db, job_no="T26888")
    job_no = env["job_no"]
    proj_id = env["project"].id
    wo_id = env["work_order"].id

    # 1. 创建联机调试单
    comm_payload = {
        "job_no": job_no,
        "project_id": proj_id,
        "work_order_id": wo_id,
        "title": f"【{job_no}】成套机电一体化试车与安全联锁调试",
        "mech_engineer_name": "陈建",
        "elec_engineer_name": "邱富彬",
        "notes": "试验台供电供水就绪"
    }
    resp = client.post("/api/v1/mes/commissioning", json=comm_payload, headers=admin_headers)
    assert resp.status_code == 200, resp.text
    res_data = resp.json()["data"]
    comm_id = res_data["id"]
    assert res_data["comm_no"].startswith(f"COMM-{job_no}")
    assert len(res_data["test_items"]) >= 5
    assert res_data["overall_result"] == "IN_DEBUGGING"

    # 2. 机械工程师(陈建)签署通过
    resp_mech = client.post(
        f"/api/v1/mes/commissioning/{comm_id}/sign-mech",
        json={"mech_status": "PASS", "mech_notes": "主轴对中同轴度0.02mm，温升平稳，机械机构运转正常"},
        headers=admin_headers
    )
    assert resp_mech.status_code == 200
    assert resp_mech.json()["data"]["mech_status"] == "PASS"
    assert resp_mech.json()["data"]["overall_result"] == "IN_DEBUGGING"  # 电气尚未签

    # 3. 自动化工程师(邱富彬)签署通过 -> 触发整体 PASS 并推进项目状态为 TESTING
    resp_elec = client.post(
        f"/api/v1/mes/commissioning/{comm_id}/sign-elec",
        json={"elec_status": "PASS", "elec_notes": "以太网通信无丢包，急停拍下0.05秒动力全切断，合格"},
        headers=admin_headers
    )
    assert resp_elec.status_code == 200
    elec_data = resp_elec.json()["data"]
    assert elec_data["elec_status"] == "PASS"
    assert elec_data["overall_result"] == "PASS"
    assert elec_data["status"] == "PASSED"

    # 验证项目状态推进为 TESTING
    test_db.refresh(env["project"])
    assert env["project"].status == "TESTING"

    # 4. 质保部进行高压打压终检并生成合格证
    test_payload = {
        "sn_code": f"SN-{job_no}-01",
        "job_no": job_no,
        "project_id": proj_id,
        "work_order_id": wo_id,
        "stage": "FINAL_ACCEPTANCE",
        "test_type": "超高压水压保压终检",
        "target_pressure_mpa": 60.0,
        "hold_time_seconds": 600,
        "allow_drop_mpa": 0.5,
        "actual_max_pressure": 60.5,
        "actual_drop_mpa": 0.1,
        "curve_data": [{"t": 0, "p": 0}, {"t": 300, "p": 60.5}, {"t": 600, "p": 60.4}],
        "operator_name": "王质检",
        "inspector_name": "李质保部长",
        "notes": "全压保压10分钟无压降泄漏，出厂合格"
    }
    resp_test = client.post("/api/v1/pressure-tests", json=test_payload, headers=admin_headers)
    assert resp_test.status_code == 200
    test_res = resp_test.json()["data"]
    assert test_res["result"] == "PASS"
    assert test_res["cert_no"].startswith(f"CERT-{job_no}")

    # 5. 编制包装发货单 (装箱清单 Packing List)
    ship_payload = {
        "job_no": job_no,
        "order_id": env["order"].id,
        "project_id": proj_id,
        "customer_name": "中国航天科技集团六院",
        "contact_person": "刘主任",
        "contact_phone": "13800138000",
        "shipping_address": "陕西省西安市航天基地101号",
        "carrier_name": "德邦精准卡航",
        "tracking_no": "DPK9876543210",
        "driver_phone": "13911112222",
        "estimated_arrival_date": str(date.today() + timedelta(days=3)),
        "notes": "精密防震木箱包装，随带出厂技术文件"
    }
    resp_ship = client.post("/api/v1/erp/shipping", json=ship_payload, headers=admin_headers)
    assert resp_ship.status_code == 200
    ship_data = resp_ship.json()["data"]
    ship_id = ship_data["id"]
    assert ship_data["shipping_no"].startswith(f"SHIP-{job_no}")
    assert ship_data["status"] == "PACKED"
    assert len(ship_data["packing_items"]) >= 3

    # 6. 质检出厂放行并确认发货出库
    confirm_payload = {
        "carrier_name": "德邦精准卡航",
        "tracking_no": "DPK9876543210",
        "driver_phone": "13911112222",
        "ship_date": str(date.today()),
        "estimated_arrival_date": str(date.today() + timedelta(days=3)),
        "notes": "装车完毕，已加盖雨布防雨绑扎稳固"
    }
    resp_confirm = client.post(f"/api/v1/erp/shipping/{ship_id}/confirm", json=confirm_payload, headers=admin_headers)
    assert resp_confirm.status_code == 200
    confirmed_data = resp_confirm.json()["data"]
    assert confirmed_data["status"] == "SHIPPED"
    assert confirmed_data["dingtalk_notice_sent"] is True

    # 验证订单和项目状态推进为 DELIVERED
    test_db.refresh(env["order"])
    test_db.refresh(env["project"])
    assert env["order"].status == "DELIVERED"
    assert env["project"].status == "DELIVERED"

    # 7. 全链聚合接口贯通验证
    resp_chain = client.get(f"/api/v1/erp/jobs/{job_no}/chain", headers=admin_headers)
    assert resp_chain.status_code == 200
    chain = resp_chain.json()["data"]
    assert chain["job_no"] == job_no
    assert chain["status"] == "DELIVERED"

    # 验证阶段六联调、阶段七打压、阶段八包装发运完整呈现
    assert chain["commissioning_info"]["comm_count"] >= 1
    assert chain["commissioning_info"]["records"][0]["overall_result"] == "PASS"
    assert chain["commissioning_info"]["records"][0]["mech_status"] == "PASS"
    assert chain["commissioning_info"]["records"][0]["elec_status"] == "PASS"

    assert chain["quality_info"]["test_count"] >= 1
    assert chain["quality_info"]["tests"][0]["result"] == "PASS"
    assert chain["quality_info"]["tests"][0]["cert_no"].startswith(f"CERT-{job_no}")
    assert chain["quality_info"]["tests"][0]["target_pressure_mpa"] == 60.0

    assert chain["shipping_info"]["shipping_count"] >= 1
    assert chain["shipping_info"]["orders"][0]["shipping_no"].startswith(f"SHIP-{job_no}")
    assert chain["shipping_info"]["orders"][0]["status"] == "SHIPPED"
    assert len(chain["shipping_info"]["orders"][0]["packing_items"]) >= 3
