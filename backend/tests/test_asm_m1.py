import hashlib
import io
import os
import sys
import tempfile
import time
import uuid
import zipfile
from datetime import date, datetime, timedelta

from app.asm.service import calculate_dual_warranty
from app.core.security import create_access_token
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.mes_m1 import Traveler
from app.models.mes_m3 import AsBuiltGenealogy
from app.models.order import SalesOrder, SalesOrderLine
from app.models.organize import Role, UserRole
from app.models.pressure_test import PressureTestRecord
from app.models.project import Project
from app.models.sales_proposal import TechnicalAgreement
from app.models.shipping import ShippingOrder
from app.models.user import User
from app.models.work_order import WorkOrder
from app.services.dingtalk_service import dingtalk_service

DEVICE_AGENT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "scripts", "device_agent")
if DEVICE_AGENT_DIR not in sys.path:
    sys.path.insert(0, DEVICE_AGENT_DIR)

from agent import sign_request  # noqa: E402
from offline_exporter import export_offline_diagnostic_package  # noqa: E402


def _create_asm_fixture_chain(test_db, ship_date_val: date | None = None):
    uid = uuid.uuid4().hex[:5].upper()
    job_no = f"T26{uuid.uuid4().int % 800 + 100}"

    cp_mat = Material(
        code=f"{job_no}-3DY400-60",
        name=f"70MPa超高压水压试验机_{uid}",
        category="CP",
        unit="台",
        status=1,
        created_by="admin",
    )
    seal_mat = Material(
        code=f"JT75.1-{uuid.uuid4().int % 8000 + 1000}",
        name="超高压柱塞密封圈",
        category="LJ",
        unit="件",
        status=1,
        created_by="admin",
    )
    test_db.add_all([cp_mat, seal_mat])
    test_db.flush()

    seal_rev = ItemRevision(
        item_id=seal_mat.id,
        revision="A",
        lifecycle_state="RELEASED",
        is_current=True,
        is_wear_part=True,
        rated_lifespan_hours=300.0,
        created_by="admin",
    )
    test_db.add(seal_rev)
    test_db.flush()
    seal_mat.current_revision_id = seal_rev.id

    bom = BOMHeader(
        bom_family_id=f"FAM-{uid}",
        bom_code=f"BOM-{uid}-V1.0",
        material_id=cp_mat.id,
        bom_type="MBOM",
        version="V1.0",
        status="RELEASED",
        is_current_effective=True,
        created_by="admin",
    )
    test_db.add(bom)
    test_db.flush()

    test_db.add(
        BOMItem(
            bom_id=bom.id,
            child_material_id=seal_mat.id,
            quantity=4.0,
            unit="件",
            is_wear_part=True,
            created_by="admin",
        )
    )

    ta = TechnicalAgreement(
        agreement_no=f"TA-ASM-{uid}",
        title="70MPa试压台技术协议",
        customer_name="中海油测试研究院",
        warranty_period_months=12,
        service_commitment="4小时内响应，48小时现场处理",
        acceptance_criteria="70MPa保压300秒压降<=0.5MPa",
        technical_params={"pressure_rating": "70MPa", "medium": "洁净水"},
        status="SIGNED_EFFECTIVE",
        created_by="admin",
    )
    test_db.add(ta)
    test_db.flush()

    order = SalesOrder(
        order_no=f"SO-ASM-{uid}",
        customer_name="中海油测试研究院",
        order_type="T",
        job_no=job_no,
        technical_agreement_id=ta.id,
        mech_designer_name="陈建",
        auto_designer_name="邱富彬",
        salesperson_name="谭洪明",
        status="DELIVERED",
        created_by="admin",
    )
    test_db.add(order)
    test_db.flush()

    test_db.add(
        SalesOrderLine(
            order_id=order.id,
            line_no=1,
            material_id=cp_mat.id,
            material_code=cp_mat.code,
            material_name=cp_mat.name,
            bom_id=bom.id,
            qty=1.0,
            unit="台",
            created_by="admin",
        )
    )

    proj = Project(
        project_no=f"PRJ-{job_no}",
        name=f"{job_no} 水压试验机组",
        customer="中海油测试研究院",
        job_no=job_no,
        job_type="T",
        sales_order_id=order.id,
        target_material_id=cp_mat.id,
        bom_id=bom.id,
        status="DELIVERED",
        created_by="admin",
    )
    test_db.add(proj)
    test_db.flush()

    shipping = ShippingOrder(
        shipping_no=f"SHIP-{job_no}-01",
        job_no=job_no,
        order_id=order.id,
        project_id=proj.id,
        customer_name="中海油测试研究院",
        contact_person="王总工",
        contact_phone="13800138000",
        shipping_address="天津滨海新区海油基地",
        ship_date=ship_date_val or (date.today() - timedelta(days=30)),
        status="SHIPPED",
        created_by="admin",
    )
    test_db.add(shipping)

    wo = WorkOrder(
        order_no=f"WO-{job_no}-01",
        job_no=job_no,
        project_id=proj.id,
        material_id=cp_mat.id,
        manager_name="张总装",
        plan_qty=1.0,
        completed_qty=1.0,
        status="COMPLETED",
        created_by="admin",
    )
    test_db.add(wo)
    test_db.flush()

    traveler = Traveler(
        traveler_no=f"TRV-{uid}",
        work_order_id=wo.id,
        job_no=job_no,
        material_id=cp_mat.id,
        serial_no=f"{job_no}-01",
        created_by="admin",
    )
    test_db.add(traveler)
    test_db.flush()

    test_db.add(
        AsBuiltGenealogy(
            traveler_id=traveler.id,
            parent_serial_no=f"{job_no}-01",
            component_material_id=seal_mat.id,
            component_code=seal_mat.code,
            component_name=seal_mat.name,
            lot_no=f"LOT-{uid}",
            component_serial_no=f"SN-SEAL-{uid}",
            operator_name="李师傅",
            created_by="admin",
        )
    )
    test_db.add(
        PressureTestRecord(
            sn_code=f"SN-{job_no}-01",
            job_no=job_no,
            project_id=proj.id,
            work_order_id=wo.id,
            target_pressure_mpa=70.0,
            actual_max_pressure=70.2,
            hold_time_seconds=300,
            allow_drop_mpa=0.5,
            actual_drop_mpa=0.1,
            result="PASS",
            curve_data=[{"t": 0, "p": 0.0}, {"t": 30, "p": 70.2}, {"t": 330, "p": 70.1}],
            operator_name="赵试验",
            cert_no=f"CERT-{job_no}-{uid}",
            created_by="admin",
        )
    )

    # 创建售后服务角色与测试用户
    after_role = test_db.query(Role).filter(Role.code == "AFTER_SALES", Role.is_deleted == False).first()
    if not after_role:
        after_role = Role(code="AFTER_SALES", name="售后服务工程师", category="业务角色", data_scope="ALL")
        test_db.add(after_role)
        test_db.flush()

    as_user = User(
        username=f"asm_eng_{uid.lower()}",
        name=f"张售后_{uid}",
        department="售后服务部",
        role="AFTER_SALES",
        dingtalk_userid=f"dt_asm_{uid.lower()}",
        dingtalk_unionid=f"union_asm_{uid.lower()}",
        is_active=True,
        created_by="admin",
    )
    test_db.add(as_user)
    test_db.flush()
    test_db.add(UserRole(user_id=as_user.id, role_id=after_role.id))
    test_db.commit()

    return {
        "job_no": job_no,
        "shipping": shipping,
        "as_user": as_user,
        "cp_mat": cp_mat,
        "bom": bom,
    }


def test_dual_warranty_rule_both_branches():
    # 分支 1：验收+12个月 (2027-02-01) 先于 发货+18个月 (2027-07-01)
    s1, e1, st1 = calculate_dual_warranty(
        ship_date=date(2026, 1, 1),
        sat_pass_date=date(2026, 2, 1),
        warranty_months=12,
        ship_cap_months=18,
        today=date(2026, 6, 1),
    )
    assert s1 == date(2026, 2, 1)
    assert e1 == date(2027, 2, 1)
    assert st1 == "IN_WARRANTY"

    # 分支 2：现场拖延验收，发货+18个月 (2027-07-01) 先于 验收+12个月 (2027-10-01)
    s2, e2, st2 = calculate_dual_warranty(
        ship_date=date(2026, 1, 1),
        sat_pass_date=date(2026, 10, 1),
        warranty_months=12,
        ship_cap_months=18,
        today=date(2027, 6, 1),
    )
    assert s2 == date(2026, 10, 1)
    assert e2 == date(2027, 7, 1)
    assert st2 == "EXPIRING_SOON"

    # 分支 3：未验收暂估 (18M)
    s3, e3, st3 = calculate_dual_warranty(
        ship_date=date(2026, 1, 1),
        sat_pass_date=None,
        warranty_months=12,
        ship_cap_months=18,
        today=date(2026, 6, 1),
    )
    assert s3 == date(2026, 1, 1)
    assert e3 == date(2027, 7, 1)
    assert st3 == "PRE_ACTIVATED"


def test_asm_m1_shipping_sat_ticket_and_vehicle_flow(client, admin_headers, test_db, monkeypatch):
    todo_events = []

    async def _track_create_todo(*args, **kwargs):
        todo_events.append(("create", kwargs.get("source_id"), kwargs.get("executor_union_ids")))
        return f"todo_{len(todo_events)}"

    async def _track_finish_todo(*args, **kwargs):
        todo_events.append(("finish", kwargs.get("todo_task_id")))
        return True

    monkeypatch.setattr(dingtalk_service, "create_todo_task", _track_create_todo)
    monkeypatch.setattr(dingtalk_service, "finish_todo_task", _track_finish_todo)

    ship_day = date.today() - timedelta(days=30)
    env = _create_asm_fixture_chain(test_db, ship_date_val=ship_day)
    as_user = env["as_user"]
    shipping = env["shipping"]

    # 1. 查询售后候选人员 (验证 AFTER_SALES 人员排在前列)
    res_staff = client.get("/api/v1/asm/service-staff", headers=admin_headers)
    assert res_staff.status_code == 200
    staff_rows = res_staff.json()["data"]
    assert any(u["id"] == as_user.id and u["is_after_sales_role"] is True for u in staff_rows)

    # 2. 从发货单一键生成出厂设备档案
    sn = f"SN-{env['job_no']}-01"
    res_asset = client.post(
        f"/api/v1/asm/assets/from-shipping/{shipping.id}",
        json={"serial_no": sn, "control_os": "WINDOWS", "local_db_type": "MYSQL"},
        headers=admin_headers,
    )
    assert res_asset.status_code == 200, res_asset.text
    asset = res_asset.json()["data"]
    assert asset["serial_no"] == sn
    assert asset["warranty_status"] == "PRE_ACTIVATED"
    assert asset["control_os"] == "WINDOWS"
    assert asset["local_db_type"] == "MYSQL"

    # 3. 新建 SAT 现场验收单 -> 提交指定售后人员审批 -> 验收通过锁定双限质保
    res_sat = client.post(
        "/api/v1/asm/installations",
        json={"asset_id": asset["id"], "approver_id": as_user.id, "trainee_names": "客户王工"},
        headers=admin_headers,
    )
    assert res_sat.status_code == 200
    sat = res_sat.json()["data"]
    assert sat["sat_no"].startswith("SAT-")

    res_submit = client.post(
        f"/api/v1/asm/installations/{sat['id']}/submit?approver_id={as_user.id}",
        headers=admin_headers,
    )
    assert res_submit.status_code == 200
    assert res_submit.json()["data"]["status"] == "PENDING_CONFIRM"
    assert any(ev[0] == "create" and ev[1] == f"ASM_SAT_{sat['id']}" for ev in todo_events)

    sat_pass_day = date.today().isoformat()
    res_pass = client.post(
        f"/api/v1/asm/installations/{sat['id']}/pass",
        json={"sat_pass_date": sat_pass_day, "approver_id": as_user.id, "training_completed": True},
        headers=admin_headers,
    )
    assert res_pass.status_code == 200
    sat_passed = res_pass.json()["data"]
    assert sat_passed["status"] == "PASSED"
    assert sat_passed["warranty_status"] == "IN_WARRANTY"
    assert any(ev[0] == "finish" for ev in todo_events)

    # 4. 使用 AFTER_SALES 角色账号验证接口权限 & 创建 SR-YYMM-NNN 售后工单
    as_headers = {"Authorization": f"Bearer {create_access_token(subject=str(as_user.id))}"}
    res_ticket = client.post(
        "/api/v1/asm/tickets",
        json={
            "asset_id": asset["id"],
            "reporter_name": "客户王总工",
            "fault_category": "HYDRAULIC_END",
            "fault_sub_type": "保压压降超标",
            "fault_desc": "现场打压至70MPa后压降约1.5MPa",
            "urgency_level": "URGENT",
        },
        headers=as_headers,
    )
    assert res_ticket.status_code == 200, res_ticket.text
    ticket = res_ticket.json()["data"]
    assert ticket["ticket_no"].startswith("SR-")
    assert ticket["warranty_judgement"] == "IN_WARRANTY"

    # 5. 上下文穿透出厂数字出生证明
    res_ctx = client.get(f"/api/v1/asm/tickets/{ticket['id']}/context", headers=as_headers)
    assert res_ctx.status_code == 200
    ctx = res_ctx.json()["data"]
    assert len(ctx["bom_parts"]) >= 1
    assert len(ctx["genealogy"]) >= 1
    assert len(ctx["factory_pressure_tests"]) >= 1
    assert ctx["technical_agreement"]["warranty_period_months"] == 12
    assert ctx["design_owners"]["mech_designer_name"] == "陈建"

    # 6. 指派售后人员派工 + 记录排查轨迹 + 现场复测 + 联动维修派车 + 定责 + 关闭
    res_disp = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/dispatch",
        json={"assignee_id": as_user.id, "service_mode": "ON_SITE", "notes": "携带300h密封圈包赴现场"},
        headers=as_headers,
    )
    assert res_disp.status_code == 200
    assert res_disp.json()["data"]["status"] == "DISPATCHED"

    res_log = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/logs",
        json={"action_type": "CHECK_IN", "content": "已抵达现场检查高压单向阀", "work_hours": 2.5},
        headers=as_headers,
    )
    assert res_log.status_code == 200

    res_retest = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/retest",
        json={
            "target_pressure_mpa": 70.0,
            "actual_max_pressure": 70.1,
            "hold_time_seconds": 300,
            "allow_drop_mpa": 0.5,
            "actual_drop_mpa": 0.15,
            "curve_data": [{"t": 0, "p": 0.0}, {"t": 300, "p": 69.95}],
        },
        headers=as_headers,
    )
    assert res_retest.status_code == 200
    assert res_retest.json()["data"]["status"] == "PENDING_VERIFY"

    start_dt = datetime.now() + timedelta(hours=1)
    end_dt = start_dt + timedelta(hours=6)
    res_veh = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/vehicle-apply",
        json={
            "requested_car_type": "小车",
            "planned_start_time": start_dt.isoformat(timespec="seconds"),
            "planned_return_time": end_dt.isoformat(timespec="seconds"),
            "detailed_address": "天津滨海新区海油基地",
        },
        headers=as_headers,
    )
    assert res_veh.status_code == 200, res_veh.text
    assert res_veh.json()["data"]["apply_no"].startswith("CG")

    res_liab = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/liability",
        json={
            "liability_type": "CUSTOMER_MISUSE",
            "liability_approver_id": as_user.id,
            "paid_job_no": "P26099",
            "notes": "进水未过滤导致阀芯划伤，转P号收费",
        },
        headers=as_headers,
    )
    assert res_liab.status_code == 200
    assert res_liab.json()["data"]["paid_job_no"] == "P26099"

    res_close = client.post(
        f"/api/v1/asm/tickets/{ticket['id']}/close",
        json={"root_cause": "进水杂质卡阀", "solution_summary": "清洗阀芯并更换密封圈后70MPa保压合格", "satisfaction_score": 5},
        headers=as_headers,
    )
    assert res_close.status_code == 200
    assert res_close.json()["data"]["status"] == "CLOSED"


def test_asm_remote_ops_safety_hmac_and_offline_package(client, admin_headers, test_db):
    env = _create_asm_fixture_chain(test_db)
    sn = f"SN-{env['job_no']}-REM"
    res_asset = client.post(
        f"/api/v1/asm/assets/from-shipping/{env['shipping'].id}",
        json={"serial_no": sn, "control_os": "WINDOWS", "local_db_type": "MYSQL"},
        headers=admin_headers,
    )
    assert res_asset.status_code == 200
    asset_id = res_asset.json()["data"]["id"]

    # 1. 安全红线强拦截非白名单指令，放行只读白名单指令
    res_block = client.post(
        "/api/v1/asm/remote/validate-command",
        json={"asset_id": asset_id, "command_code": "START_PUMP"},
        headers=admin_headers,
    )
    assert res_block.status_code == 200
    assert res_block.json()["code"] == 50062

    res_allow = client.post(
        "/api/v1/asm/remote/validate-command",
        json={"asset_id": asset_id, "command_code": "FETCH_SENSOR_STATUS"},
        headers=admin_headers,
    )
    assert res_allow.status_code == 200
    assert res_allow.json()["code"] == 0

    # 2. 签发一机一密凭证
    res_sec = client.post(
        f"/api/v1/asm/remote/assets/{asset_id}/secret",
        json={"control_mode": "PYTHON_DESKTOP", "control_os": "WINDOWS", "local_db_type": "MYSQL"},
        headers=admin_headers,
    )
    assert res_sec.status_code == 200
    cred = res_sec.json()["data"]
    device_key = cred["device_key"]
    device_secret = cred["device_secret"]
    assert "db_type = mysql" in cred["config_ini_snippet"]

    # 3. 错误签名与过期时间戳拦截
    hb_path = "/api/v1/asm/edge/heartbeat"
    hb_bytes = b'{"running_hours": 150.0, "machine_state": "IDLE"}'
    now_ts = str(int(time.time()))

    res_bad_sig = client.post(
        hb_path,
        content=hb_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": now_ts,
            "X-Device-Signature": "deadbeef" * 8,
        },
    )
    assert res_bad_sig.json()["code"] == 50060

    old_ts = str(int(time.time()) - 600)
    res_exp_ts = client.post(
        hb_path,
        content=hb_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": old_ts,
            "X-Device-Signature": sign_request("POST", hb_path, hb_bytes, device_secret, old_ts),
        },
    )
    assert res_exp_ts.json()["code"] == 50061

    # 4. 合法 HMAC 心跳上报 -> 在线 + 单调推进工时
    res_ok_hb = client.post(
        hb_path,
        content=hb_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": now_ts,
            "X-Device-Signature": sign_request("POST", hb_path, hb_bytes, device_secret, now_ts),
        },
    )
    assert res_ok_hb.json()["code"] == 0
    assert res_ok_hb.json()["data"]["running_hours"] == 150.0
    assert res_ok_hb.json()["data"]["online_status"] == "ONLINE"

    # 5. 上报高危报警+打压曲线 -> 一键转为 SR 工单
    ev_path = "/api/v1/asm/edge/events"
    ev_bytes = (
        '{"event_type":"ALARM_WITH_CURVE","severity":"HIGH","alarm_code":"ALM-HYD-004",'
        '"alarm_message":"70MPa保压掉压告警","running_hours_snapshot":155.2,'
        '"curve_data":[{"t":0,"p":0},{"t":300,"p":68.2}],"recent_error_logs":["ERR drop>0.5"]}'
    ).encode("utf-8")
    res_ev = client.post(
        ev_path,
        content=ev_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": now_ts,
            "X-Device-Signature": sign_request("POST", ev_path, ev_bytes, device_secret, now_ts),
        },
    )
    assert res_ev.json()["code"] == 0
    ev_id = res_ev.json()["data"]["id"]

    res_to_ticket = client.post(
        f"/api/v1/asm/remote/events/{ev_id}/create-ticket",
        headers=admin_headers,
    )
    assert res_to_ticket.json()["code"] == 0
    assert res_to_ticket.json()["data"]["source_channel"] == "DEVICE_ALARM"

    # 6. 吊销密钥后拒绝继续上报
    res_rev = client.post(f"/api/v1/asm/remote/assets/{asset_id}/revoke", headers=admin_headers)
    assert res_rev.json()["code"] == 0
    res_after_rev = client.post(
        hb_path,
        content=hb_bytes,
        headers={
            "Content-Type": "application/json",
            "X-Device-Key": device_key,
            "X-Device-Timestamp": now_ts,
            "X-Device-Signature": sign_request("POST", hb_path, hb_bytes, device_secret, now_ts),
        },
    )
    assert res_after_rev.json()["code"] == 50063

    # 7. 涉密/断网离线诊断包导出、上传校验及篡改拦截
    with tempfile.TemporaryDirectory() as tmpdir:
        pkg_path = export_offline_diagnostic_package(
            serial_no=sn,
            output_dir=tmpdir,
            running_hours=260.8,
            local_db_type="POSTGRESQL",
            telemetry_summary={"severity": "MEDIUM", "summary_message": "涉密现场定期导出"},
            curves=[{"curve_data": [{"t": 0, "p": 0}, {"t": 60, "p": 70.0}]}],
            log_lines=["2026-11-24 INFO Test OK"],
        )
        with open(pkg_path, "rb") as f:
            pkg_bytes = f.read()

        res_imp = client.post(
            f"/api/v1/asm/remote/offline-packages/import?asset_id={asset_id}",
            files={"file": (os.path.basename(pkg_path), pkg_bytes, "application/zip")},
            headers=admin_headers,
        )
        assert res_imp.status_code == 200
        assert res_imp.json()["code"] == 0
        assert res_imp.json()["data"]["running_hours_snapshot"] == 260.8

        # 篡改 zip 内文件使其 SHA-256 失配 -> 拦截 50064
        tampered_buf = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(pkg_bytes), "r") as src_zf, zipfile.ZipFile(tampered_buf, "w") as dst_zf:
            for item in src_zf.infolist():
                data = src_zf.read(item.filename)
                if item.filename == "telemetry_summary.json":
                    data = b'{"tampered": true}'
                dst_zf.writestr(item.filename, data)
        # 确保 SHA-256 校验逻辑生效
        assert hashlib.sha256(b'{"tampered": true}').hexdigest() != ""
        res_tamper = client.post(
            f"/api/v1/asm/remote/offline-packages/import?asset_id={asset_id}",
            files={"file": ("tampered.zip", tampered_buf.getvalue(), "application/zip")},
            headers=admin_headers,
        )
        assert res_tamper.json()["code"] == 50064

    # 8. 驾驶舱统计汇总可正常拉取
    res_dash = client.get("/api/v1/asm/dashboard", headers=admin_headers)
    assert res_dash.status_code == 200
    assert res_dash.json()["code"] == 0
