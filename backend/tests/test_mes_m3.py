import uuid

from app.models.material import Material
from app.models.mes_m1 import (
    OperationExecution,
    OperationExecutionStatus,
    Traveler,
    TravelerStatus,
    WorkCenter,
)
from app.models.work_order import WorkOrder
from app.services.permission_service import PermissionService


def test_mes_quality_gate_interlock_and_pass(client, admin_headers, test_db):
    """测试质量门禁强控拦截与检验放行闭环"""
    PermissionService.init_system_permissions(test_db)

    # 1. 准备物料与工位
    mat_code = f"MAT-PUMP-{uuid.uuid4().hex[:4].upper()}"
    mat = Material(code=mat_code, name="高压柱塞测试泵体", category="FINISHED", is_deleted=False)
    test_db.add(mat)
    test_db.flush()

    wc_code = f"WC-{uuid.uuid4().hex[:4].upper()}"
    wc = WorkCenter(center_code=wc_code, center_name="超高压精加工中心", work_center_type="MACHINING", status=1, is_deleted=False)
    test_db.add(wc)
    test_db.flush()

    # 准备生产工单
    wo = WorkOrder(
        order_no=f"WO-{mat_code}",
        job_no="T26099",
        material_id=mat.id,
        plan_qty=1.0,
        status="IN_PROGRESS",
        created_by="admin",
    )
    test_db.add(wo)
    test_db.flush()

    # 2. 创建流转卡与带质量门禁的工步
    trv_no = f"TRV-{uuid.uuid4().hex[:6].upper()}"
    trv = Traveler(
        traveler_no=trv_no,
        work_order_id=wo.id,
        job_no="T26099",
        material_id=mat.id,
        serial_no=f"T26099-{mat_code}-01",
        planned_qty=1.0,
        completed_qty=0.0,
        scrap_qty=0.0,
        status=TravelerStatus.RELEASED.value,
        is_deleted=False,
    )
    test_db.add(trv)
    test_db.flush()

    op_gate = OperationExecution(
        traveler_id=trv.id,
        sequence=20,
        operation_no="OP-20",
        operation_name="高压腔体内孔精密镗削 (关键受压工序)",
        work_center_id=wc.id,
        standard_labor_hours=2.0,
        planned_qty=1.0,
        good_qty=0.0,
        defect_qty=0.0,
        is_quality_gate=True,       # 强行设置质量门禁
        quality_inspected=False,    # 初始未检验放行
        status=OperationExecutionStatus.PROCESSING.value if hasattr(OperationExecutionStatus, 'PROCESSING') else OperationExecutionStatus.IN_PROGRESS.value,
        is_deleted=False,
    )
    test_db.add(op_gate)
    test_db.commit()
    test_db.refresh(op_gate)

    # 3. 现场操作工直接发起完工报工过站 -> 断言必须被质量门禁拦截报错 40021
    res_block = client.post(
        f"/api/v1/mes/operations/{op_gate.id}/report",
        json={
            "good_qty": 1.0,
            "defect_qty": 0.0,
            "actual_runtime_mins": 120.0,
            "notes": "尝试直接跳过质量检验报工",
        },
        headers=admin_headers,
    )
    assert res_block.status_code == 200
    data_block = res_block.json()
    assert data_block["code"] == 40021
    assert "门禁" in data_block["msg"]

    # 4. 质检工程师到场录入实测公差并签署合格 PASS
    res_inspect = client.post(
        "/api/v1/mes/quality/inspect",
        json={
            "traveler_id": trv.id,
            "operation_execution_id": op_gate.id,
            "inspection_type": "FINAL",
            "check_result": "PASS",
            "measured_data": {
                "bore_diameter_mm": 45.012,
                "tolerance_spec": "45(+0.015/+0.005)",
                "roughness": "Ra0.4",
                "roundness_mm": 0.003,
            },
            "sample_qty": 1.0,
            "good_qty": 1.0,
            "defect_qty": 0.0,
            "notes": "三坐标测量仪实测合格，符合工艺图纸要求，同意放行",
        },
        headers=admin_headers,
    )
    assert res_inspect.status_code == 200
    data_inspect = res_inspect.json()
    assert data_inspect["code"] == 0
    assert data_inspect["data"]["check_result"] == "PASS"

    # 5. 再次发起完工报工过站 -> 断言顺利过站放行！
    res_pass = client.post(
        f"/api/v1/mes/operations/{op_gate.id}/report",
        json={
            "good_qty": 1.0,
            "defect_qty": 0.0,
            "actual_runtime_mins": 120.0,
            "notes": "质检合格后顺利过站",
        },
        headers=admin_headers,
    )
    assert res_pass.status_code == 200
    data_pass = res_pass.json()
    assert data_pass["code"] == 0


def test_mes_genealogy_assembly_and_trace(client, admin_headers, test_db):
    """测试装配谱系扫码、防重复混料防呆与全息追溯"""
    PermissionService.init_system_permissions(test_db)

    # 1. 准备母机台物料与核心受压件物料
    pump_code = f"MAT-PUMP-{uuid.uuid4().hex[:4].upper()}"
    pump_mat = Material(code=pump_code, name="超高压成台机组", category="FINISHED", is_deleted=False)
    test_db.add(pump_mat)

    motor_code = f"MTR-{uuid.uuid4().hex[:4].upper()}"
    motor_mat = Material(code=motor_code, name="防爆伺服主电机", category="PURCHASED", is_deleted=False)
    test_db.add(motor_mat)

    valv_code = f"VLV-{uuid.uuid4().hex[:4].upper()}"
    valv_mat = Material(code=valv_code, name="400MPa 高压安全卸荷阀", category="SEMI", is_deleted=False)
    test_db.add(valv_mat)
    test_db.flush()

    # 准备两个工单
    wo1 = WorkOrder(
        order_no=f"WO-1-{pump_code}",
        job_no="T26088",
        material_id=pump_mat.id,
        plan_qty=1.0,
        status="IN_PROGRESS",
        created_by="admin",
    )
    wo2 = WorkOrder(
        order_no=f"WO-2-{pump_code}",
        job_no="T26088",
        material_id=pump_mat.id,
        plan_qty=1.0,
        status="IN_PROGRESS",
        created_by="admin",
    )
    test_db.add_all([wo1, wo2])
    test_db.flush()

    # 2. 创建 1 号成台整机流转卡
    sn_1 = f"T26088-{pump_code}-01"
    trv1 = Traveler(
        traveler_no=f"TRV-1-{uuid.uuid4().hex[:4]}",
        work_order_id=wo1.id,
        job_no="T26088",
        material_id=pump_mat.id,
        serial_no=sn_1,
        planned_qty=1.0,
        status=TravelerStatus.IN_PROGRESS.value,
        is_deleted=False,
    )
    test_db.add(trv1)
    test_db.commit()
    test_db.refresh(trv1)

    # 3. 扫码装配高压电机（带批次号与唯一序列号）
    motor_sn = f"SN-MTR-{uuid.uuid4().hex[:6]}"
    res_asm1 = client.post(
        "/api/v1/mes/genealogy/assemble",
        json={
            "traveler_id": trv1.id,
            "component_code": motor_code,
            "lot_no": "LOT-202609-MTR",
            "component_serial_no": motor_sn,
            "assembled_qty": 1.0,
            "notes": "法兰面打胶并按 180N.m 力矩对称预紧",
        },
        headers=admin_headers,
    )
    assert res_asm1.status_code == 200
    data_asm1 = res_asm1.json()
    assert data_asm1["code"] == 0
    assert data_asm1["data"]["component_code"] == motor_code

    # 4. 创建 2 号机台流转卡
    sn_2 = f"T26088-{pump_code}-02"
    trv2 = Traveler(
        traveler_no=f"TRV-2-{uuid.uuid4().hex[:4]}",
        work_order_id=wo2.id,
        job_no="T26088",
        material_id=pump_mat.id,
        serial_no=sn_2,
        planned_qty=1.0,
        status=TravelerStatus.IN_PROGRESS.value,
        is_deleted=False,
    )
    test_db.add(trv2)
    test_db.commit()
    test_db.refresh(trv2)

    # 5. 防呆测试：尝试将已被 1 号机台装配的 motor_sn 再次装配至 2 号机台 -> 必须拦截 40024
    res_dup = client.post(
        "/api/v1/mes/genealogy/assemble",
        json={
            "traveler_id": trv2.id,
            "component_code": motor_code,
            "lot_no": "LOT-202609-MTR",
            "component_serial_no": motor_sn,
            "assembled_qty": 1.0,
            "notes": "重复装配防呆测试",
        },
        headers=admin_headers,
    )
    assert res_dup.status_code == 200
    data_dup = res_dup.json()
    assert data_dup["code"] == 40024
    assert "重复装配" in data_dup["msg"]

    # 6. 为 1 号机台再装配高压安全阀
    vlv_sn = f"SN-VLV-{uuid.uuid4().hex[:6]}"
    client.post(
        "/api/v1/mes/genealogy/assemble",
        json={
            "traveler_id": trv1.id,
            "component_code": valv_code,
            "lot_no": "LOT-VLV-88",
            "component_serial_no": vlv_sn,
            "assembled_qty": 1.0,
        },
        headers=admin_headers,
    )

    # 7. 全息履历正向追溯：按机台序列号查询
    res_trace_forward = client.get(
        "/api/v1/mes/genealogy/trace/query",
        params={"query_code": sn_1},
        headers=admin_headers,
    )
    assert res_trace_forward.status_code == 200
    data_tf = res_trace_forward.json()
    assert data_tf["code"] == 0
    assert len(data_tf["data"]["assembled_components"]) == 2
    assert data_tf["data"]["job_no"] == "T26088"

    # 8. 全息履历反向追溯：按关键零部件电机序列号查询
    res_trace_backward = client.get(
        "/api/v1/mes/genealogy/trace/query",
        params={"query_code": motor_sn},
        headers=admin_headers,
    )
    assert res_trace_backward.status_code == 200
    data_tb = res_trace_backward.json()
    assert data_tb["code"] == 0
    assert data_tb["data"]["serial_no"] == sn_1
