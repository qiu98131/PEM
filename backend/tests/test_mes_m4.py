import uuid
from datetime import datetime, timedelta

from app.models.material import Material
from app.models.mes_m1 import (
    OperationExecution,
    OperationExecutionStatus,
    Traveler,
    TravelerStatus,
    WorkCenter,
)
from app.models.mes_m2 import AndonEvent, AndonEventType, AndonStatus
from app.models.work_order import WorkOrder
from app.services.permission_service import PermissionService


def test_oee_calculation_and_work_center_metrics(client, admin_headers, test_db):
    """测试 OEE 综合设备效率三要素算法与工作中心状态计算"""
    PermissionService.init_system_permissions(test_db)
    PermissionService.seed_mes_m4_permissions(test_db)

    # 1. 准备测试物料与工作中心
    mat_code = f"MAT-OEE-{uuid.uuid4().hex[:4].upper()}"
    mat = Material(code=mat_code, name="五轴加工机头壳体", category="FINISHED", is_deleted=False)
    test_db.add(mat)
    test_db.flush()

    wc_code = f"WC-OEE-{uuid.uuid4().hex[:4].upper()}"
    wc = WorkCenter(
        center_code=wc_code,
        center_name="精密卧加切削中心",
        work_center_type="MACHINING",
        status=1,
        is_deleted=False
    )
    test_db.add(wc)
    test_db.flush()

    # 2. 准备工单与流转卡
    wo = WorkOrder(
        order_no=f"WO-{mat_code}",
        job_no="T26088",
        material_id=mat.id,
        plan_qty=10.0,
        status="IN_PROGRESS",
        created_by="admin"
    )
    test_db.add(wo)
    test_db.flush()

    trv = Traveler(
        traveler_no=f"TRV-{uuid.uuid4().hex[:6].upper()}",
        work_order_id=wo.id,
        job_no="T26088",
        material_id=mat.id,
        serial_no=f"T26088-{mat_code}-01",
        planned_qty=10.0,
        completed_qty=8.0,
        scrap_qty=2.0,
        status=TravelerStatus.IN_PROGRESS.value,
        is_deleted=False
    )
    test_db.add(trv)
    test_db.flush()

    # 3. 准备工步执行记录 (定额 1小时=60分钟，加工8件合格+2件次品，实际加工工时 480分钟)
    op = OperationExecution(
        traveler_id=trv.id,
        sequence=10,
        operation_no="OP-10",
        operation_name="壳体精密镗孔",
        work_center_id=wc.id,
        operator_name="张师傅",
        setup_time_mins=30.0,
        runtime_mins=450.0,  # 实际工时 = 480 分钟
        standard_labor_hours=1.0,  # 定额 1小时
        planned_qty=10.0,
        good_qty=8.0,        # 理想工时 = 8 * 60 = 480 分钟 -> Performance = 100%
        defect_qty=2.0,      # Quality = 8 / (8 + 2) = 80%
        status=OperationExecutionStatus.COMPLETED.value,
        clock_in_time=datetime.utcnow() - timedelta(hours=8),
        clock_out_time=datetime.utcnow(),
        is_deleted=False
    )
    test_db.add(op)

    # 4. 准备安灯停机记录 (停机 120 分钟 -> 计划工时 = 480 + 120 = 600 分钟 -> Availability = 480 / 600 = 80%)
    andon = AndonEvent(
        event_no=f"AND-OEE-{uuid.uuid4().hex[:4].upper()}",
        work_center_id=wc.id,
        event_type=AndonEventType.EQUIPMENT.value,
        title="机床主轴过热停机",
        status=AndonStatus.CLOSED.value,
        downtime_minutes=120.0,
        reporter_name="张师傅",
        is_deleted=False
    )
    test_db.add(andon)
    test_db.commit()

    # 5. 调用 OEE 接口
    res = client.get(f"/api/v1/mes/analytics/oee?work_center_id={wc.id}&days=7", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()["data"]

    assert "overall_oee" in data
    assert "work_centers" in data
    assert len(data["work_centers"]) == 1

    wc_metric = data["work_centers"][0]
    assert wc_metric["work_center_id"] == wc.id
    # 验证三要素：Availability 80%, Performance 100%, Quality 80% -> OEE = 0.8 * 1.0 * 0.8 = 64%
    assert abs(wc_metric["availability"] - 80.0) < 1.0
    assert abs(wc_metric["performance"] - 100.0) < 1.0
    assert abs(wc_metric["quality"] - 80.0) < 1.0
    assert abs(wc_metric["oee"] - 64.0) < 1.0


def test_downtime_pareto_analysis(client, admin_headers, test_db):
    """测试机台停机根因帕累托 80/20 排序与累计百分比分析"""
    PermissionService.init_system_permissions(test_db)
    PermissionService.seed_mes_m4_permissions(test_db)

    wc = WorkCenter(
        center_code=f"WC-PAR-{uuid.uuid4().hex[:4].upper()}",
        center_name="总装流水线",
        work_center_type="ASSEMBLY",
        status=1,
        is_deleted=False
    )
    test_db.add(wc)
    test_db.flush()

    # 插入三类安灯故障停机：
    # EQUIPMENT: 120 分钟
    # MATERIAL: 60 分钟
    # QUALITY: 20 分钟
    # 总停机: 200 分钟
    e1 = AndonEvent(
        event_no=f"AND-P1-{uuid.uuid4().hex[:4].upper()}",
        work_center_id=wc.id,
        event_type=AndonEventType.EQUIPMENT.value,
        title="液压站打压不足",
        status=AndonStatus.CLOSED.value,
        downtime_minutes=120.0,
        reporter_name="李工",
        is_deleted=False
    )
    e2 = AndonEvent(
        event_no=f"AND-P2-{uuid.uuid4().hex[:4].upper()}",
        work_center_id=wc.id,
        event_type=AndonEventType.MATERIAL.value,
        title="缺密封圈配件",
        status=AndonStatus.CLOSED.value,
        downtime_minutes=60.0,
        reporter_name="李工",
        is_deleted=False
    )
    e3 = AndonEvent(
        event_no=f"AND-P3-{uuid.uuid4().hex[:4].upper()}",
        work_center_id=wc.id,
        event_type=AndonEventType.QUALITY.value,
        title="柱塞同轴度超差",
        status=AndonStatus.CLOSED.value,
        downtime_minutes=20.0,
        reporter_name="李工",
        is_deleted=False
    )
    test_db.add_all([e1, e2, e3])
    test_db.commit()

    # 调用帕累托接口
    res = client.get("/api/v1/mes/analytics/downtime-pareto?days=30", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()["data"]

    assert "total_downtime_minutes" in data
    assert "items" in data
    items = data["items"]
    assert len(items) >= 3

    # 验证降序排列：第一名必须停机时间最大
    for i in range(len(items) - 1):
        assert items[i]["downtime_minutes"] >= items[i + 1]["downtime_minutes"]

    # 验证累计百分比单调递增至 100%
    for i in range(len(items) - 1):
        assert items[i]["cumulative_percentage"] <= items[i + 1]["cumulative_percentage"]
    assert abs(items[-1]["cumulative_percentage"] - 100.0) < 0.1


def test_cockpit_dashboard_summary(client, admin_headers, test_db):
    """测试车间数字化运营驾驶舱聚合大屏接口"""
    PermissionService.init_system_permissions(test_db)
    PermissionService.seed_mes_m4_permissions(test_db)

    res = client.get("/api/v1/mes/analytics/cockpit", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()["data"]

    # 验证驾驶舱结构完整性
    assert "kpis" in data
    assert "oee_summary" in data
    assert "downtime_pareto" in data
    assert "production_trend" in data
    assert "operator_rankings" in data
    assert "job_trackings" in data

    kpis = data["kpis"]
    assert "active_work_orders_count" in kpis
    assert "active_travelers_count" in kpis
    assert "active_andon_count" in kpis
    assert "today_output_qty" in kpis
    assert "overall_oee" in kpis
    assert "on_time_delivery_rate" in kpis

    trend = data["production_trend"]
    assert len(trend["dates"]) == 7
    assert len(trend["qualified_series"]) == 7
