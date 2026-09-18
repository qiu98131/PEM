import uuid
from datetime import datetime, timedelta

from app.models.material import ItemRevision, Material
from app.models.mes_m1 import OperationExecution, Traveler, TravelerStatus, WorkCenter
from app.models.mes_m2 import AndonEvent
from app.models.routing import RoutingHeader, RoutingStep
from app.models.work_order import WorkOrder


def test_station_context_and_ewi_retrieval(client, admin_headers, test_db):
    """测试工位机台账上下文获取与 EWI 电子作业指导书伴生图纸渲染"""
    # 1. 准备工位
    wc = WorkCenter(
        center_code=f"WC-CNC-{uuid.uuid4().hex[:4].upper()}",
        center_name="精密数控加工单元01",
        work_center_type="MACHINING",
        status=1,
        location_desc="192.168.1.101",
        created_by="admin",
    )
    test_db.add(wc)
    test_db.flush()

    # 2. 准备物料与受控图纸
    mat_code = f"JT-VALVE-{uuid.uuid4().hex[:6].upper()}"
    mat = Material(code=mat_code, name="超高压截止阀体", category="LJ", unit="件", created_by="admin")
    test_db.add(mat)
    test_db.flush()

    rev = ItemRevision(
        item_id=mat.id,
        revision="A",
        drawing_no=f"DWG-{mat_code}-01",
        drawing_url=f"/drawings/{mat_code}.pdf",
        stock_qty=50.0,
        is_current=True,
        created_by="admin",
    )
    test_db.add(rev)
    test_db.flush()
    mat.current_revision_id = rev.id
    test_db.flush()

    # 3. 准备工艺路线
    routing = RoutingHeader(
        routing_code=f"RT-{mat_code}",
        routing_name="高压阀体精密加工工艺",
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
        op_name="阀体四轴精密铣削",
        work_center=wc.center_name,
        run_time=1.5,
        description="注意同轴度0.01mm，精铣密封面确保Ra0.4",
        created_by="admin",
    )
    test_db.add(step1)
    test_db.flush()

    # 4. 准备工单与流转卡
    wo = WorkOrder(
        order_no=f"WO-{mat_code}",
        job_no="T26012",
        material_id=mat.id,
        plan_qty=5.0,
        status="IN_PROGRESS",
        created_by="admin",
    )
    test_db.add(wo)
    test_db.flush()

    trv = Traveler(
        traveler_no=f"TRV-{mat_code}-01",
        work_order_id=wo.id,
        job_no="T26012",
        material_id=mat.id,
        serial_no="T26012-JT-VALVE-01",
        planned_qty=5.0,
        completed_qty=0.0,
        scrap_qty=0.0,
        current_operation_seq=10,
        current_work_center_id=wc.id,
        kitting_status="READY",
        frozen_routing_snapshot=[{
            "sequence": 10,
            "operation_no": "OP-10",
            "operation_name": "阀体四轴精密铣削",
            "description": "注意同轴度0.01mm，精铣密封面确保Ra0.4",
            "standard_labor_hours": 1.5,
        }],
        status=TravelerStatus.IN_PROGRESS.value,
        created_by="admin",
    )
    test_db.add(trv)
    test_db.flush()

    op_exec = OperationExecution(
        traveler_id=trv.id,
        sequence=10,
        operation_no="OP-10",
        operation_name="阀体四轴精密铣削",
        work_center_id=wc.id,
        standard_labor_hours=1.5,
        planned_qty=5.0,
        good_qty=0.0,
        defect_qty=0.0,
        status="IN_PROGRESS",
        created_by="admin",
    )
    test_db.add(op_exec)
    test_db.commit()

    # 5. 请求工位机作业台账上下文
    ctx_resp = client.get(f"/api/v1/mes/stations/{wc.id}/context", headers=admin_headers)
    assert ctx_resp.status_code == 200
    ctx_data = ctx_resp.json()["data"]
    assert ctx_data["work_center_id"] == wc.id
    assert ctx_data["work_center_code"] == wc.center_code
    assert ctx_data["active_traveler"] is not None
    assert ctx_data["active_traveler"]["traveler_no"] == trv.traveler_no
    assert ctx_data["current_operation"] is not None
    assert ctx_data["current_operation"]["operation_no"] == "OP-10"

    # 6. 请求工序 EWI 电子作业指导明细与伴生图纸
    ewi_resp = client.get(f"/api/v1/mes/stations/ewi/{op_exec.id}", headers=admin_headers)
    assert ewi_resp.status_code == 200
    ewi_data = ewi_resp.json()["data"]
    assert ewi_data["operation_no"] == "OP-10"
    assert "同轴度0.01mm" in ewi_data["description"]
    assert ewi_data["drawing_code"] == f"DWG-{mat_code}-01"
    assert ewi_data["drawing_url"] == f"/drawings/{mat_code}.pdf"


def test_andon_lifecycle_and_escalation(client, admin_headers, test_db):
    """测试现场安灯异常呼叫、工位声光故障联动、接单响应、排除消警与超时多级升级"""
    # 1. 准备工位机
    wc = WorkCenter(
        center_code=f"WC-TEST-{uuid.uuid4().hex[:4].upper()}",
        center_name="高压测试机台01",
        work_center_type="TESTING",
        status=1,
        created_by="admin",
    )
    test_db.add(wc)
    test_db.commit()

    # 2. 发起现场安灯异常呼叫 (CRITICAL 严重停线)
    trigger_payload = {
        "work_center_id": wc.id,
        "event_type": "EQUIPMENT",
        "severity": "CRITICAL",
        "title": "高压打压机增压泵主密封圈破损漏油",
        "description": "打压进行至45MPa时剧烈泄压，机台紧急停产",
    }
    trig_resp = client.post("/api/v1/mes/andon/trigger", json=trigger_payload, headers=admin_headers)
    assert trig_resp.status_code == 200
    andon_data = trig_resp.json()["data"]
    andon_id = andon_data["id"]
    event_no = andon_data["event_no"]
    assert andon_data["status"] == "TRIGGERED"
    assert andon_data["severity"] == "CRITICAL"
    assert andon_data["escalation_level"] == 1

    # 验证工位机当前状态已被联动置为 FAULT (严重停线报警)
    ctx_resp = client.get(f"/api/v1/mes/stations/{wc.id}/context", headers=admin_headers)
    assert ctx_resp.status_code == 200
    assert ctx_resp.json()["data"]["status"] == "FAULT"

    # 3. 模拟安灯超时升级 (人工将创建时间回推 20 分钟以触发 Level 2 升级)
    andon_obj = test_db.query(AndonEvent).filter(AndonEvent.id == andon_id).first()
    andon_obj.created_at = datetime.utcnow() - timedelta(minutes=20)
    test_db.commit()

    esc_resp = client.post("/api/v1/mes/andon/check-escalation", headers=admin_headers)
    assert esc_resp.status_code == 200
    esc_data = esc_resp.json()["data"]
    assert esc_data["escalated_count"] >= 1
    test_db.refresh(andon_obj)
    assert andon_obj.escalation_level == 2

    # 4. 责任人到场接单响应
    resp_resp = client.post(
        f"/api/v1/mes/andon/{andon_id}/respond",
        json={"notes": "维修班组已携带特种密封圈工具包到场"},
        headers=admin_headers,
    )
    assert resp_resp.status_code == 200
    resp_data = resp_resp.json()["data"]
    assert resp_data["status"] == "RESPONDED"
    assert resp_data["responder_name"] is not None
    assert resp_data["response_time"] is not None

    # 重复接单防呆
    dup_resp = client.post(
        f"/api/v1/mes/andon/{andon_id}/respond",
        json={"notes": "再次接单"},
        headers=admin_headers,
    )
    assert dup_resp.status_code == 200
    assert dup_resp.json()["code"] == 40012

    # 5. 故障排除消警恢复机台
    resolve_payload = {
        "solution": "更换高压四氟加丁腈组合密封圈，耐压试车达到80MPa合格放行",
        "downtime_minutes": 25.5,
    }
    res_resp = client.post(
        f"/api/v1/mes/andon/{andon_id}/resolve",
        json=resolve_payload,
        headers=admin_headers,
    )
    assert res_resp.status_code == 200
    res_data = res_resp.json()["data"]
    assert res_data["status"] == "RESOLVED"
    assert res_data["solution"] == resolve_payload["solution"]
    assert res_data["downtime_minutes"] == 25.5

    # 验证工位机机台自动解除警报恢复 RUNNING
    ctx_resp2 = client.get(f"/api/v1/mes/stations/{wc.id}/context", headers=admin_headers)
    assert ctx_resp2.status_code == 200
    assert ctx_resp2.json()["data"]["status"] == "RUNNING"

    # 6. 安灯闭环归档
    close_resp = client.post(f"/api/v1/mes/andon/{andon_id}/close", headers=admin_headers)
    assert close_resp.status_code == 200
    assert close_resp.json()["data"]["status"] == "CLOSED"

    # 7. 安灯看板检索验证
    list_resp = client.get(f"/api/v1/mes/andon/events?keyword={event_no}", headers=admin_headers)
    assert list_resp.status_code == 200
    list_items = list_resp.json()["data"]["items"]
    assert len(list_items) >= 1
    assert list_items[0]["event_no"] == event_no
