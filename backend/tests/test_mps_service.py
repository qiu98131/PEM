import datetime
import uuid

import pytest

from app.core.database import SessionLocal
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine, SalesOrderSchedule
from app.models.partner import Customer
from app.models.plan import MpsLine, MpsVersion
from app.models.routing import RoutingHeader, RoutingStep
from app.schemas.plan import MpsLineBatchUpdateRequest, MpsLineUpdateItem, MpsVersionCreate, MpsVersionUpdate
from app.services.mps_service import mps_service


def test_mps_version_crud_and_next_no():
    """测试 MPS 版本号自动生成、创建、查询与更新"""
    db = SessionLocal()
    try:
        # 1. 编号生成
        next_no = mps_service.generate_next_version_no(db)
        assert next_no.startswith("MPS-")
        assert "-W" in next_no
        assert "-V" in next_no

        # 2. 创建版本
        today = datetime.date.today()
        # 对齐到周一
        monday = today - datetime.timedelta(days=today.weekday())

        create_in = MpsVersionCreate(
            title="2026年三季度滚动主生产计划",
            plan_weeks=8,
            start_date=monday,
            notes="测试创建主生产计划",
        )
        version = mps_service.create_version(db, create_in, user_name="调度主管")
        assert version.id is not None
        assert version.status == "DRAFT"
        assert version.plan_weeks == 8
        assert version.start_date == monday
        # 8 周截止日 = monday + 55天 (8*7 - 1)
        assert version.end_date == monday + datetime.timedelta(days=55)

        # 3. 分页列表查询
        items, total = mps_service.list_versions(db, status="DRAFT", page=1, size=10)
        assert total >= 1
        found = next((item for item in items if item.id == version.id), None)
        assert found is not None
        assert found.title == "2026年三季度滚动主生产计划"

        # 4. 更新版本
        update_in = MpsVersionUpdate(title="2026年三季度滚动主生产计划(已修订)", notes="备注已更新")
        updated = mps_service.update_version(db, version.id, update_in)
        assert updated.title == "2026年三季度滚动主生产计划(已修订)"
        assert updated.notes == "备注已更新"
    finally:
        db.close()


def test_mps_calculation_and_schedule_linkage():
    """测试从销售订单交付计划行汇聚排产至周桶并核算粗产能负荷"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        monday = today - datetime.timedelta(days=today.weekday())

        # 1. 创建测试物料与工艺路线
        mat = Material(
            code=f"CP-MPS-{uuid.uuid4().hex[:6].upper()}",
            name="70MPa超高压成套试验机",
            category="CP",
            unit="台",
        )
        db.add(mat)
        db.flush()

        # 增加生效工艺路线：总装20h，试压台8h
        routing = RoutingHeader(
            material_id=mat.id,
            routing_code=f"RT-{mat.code}-V1.0",
            routing_name=f"{mat.name}标准工艺路线",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
        )
        db.add(routing)
        db.flush()

        step1 = RoutingStep(
            routing_id=routing.id,
            step_no=10,
            op_code="OP-ASSY",
            op_name="整机机械总装与接线",
            work_center="总装工段",
            setup_time=0.0,
            run_time=20.0,
        )
        step2 = RoutingStep(
            routing_id=routing.id,
            step_no=20,
            op_code="OP-TEST",
            op_name="超高压保压试压检测",
            work_center="试压台位",
            setup_time=0.0,
            run_time=8.0,
        )
        db.add_all([step1, step2])
        db.flush()

        # 2. 创建客户与销售订单
        cust = Customer(
            customer_code=f"CUST-{uuid.uuid4().hex[:4].upper()}",
            customer_name="中石化胜利油田分公司",
        )
        db.add(cust)
        db.flush()

        order = SalesOrder(
            order_no=f"SO-MPS-{uuid.uuid4().hex[:6].upper()}",
            customer_id=cust.id,
            customer_name=cust.customer_name,
            job_no="T26012",
            status="CONFIRMED",
        )
        db.add(order)
        db.flush()

        so_line = SalesOrderLine(
            order_id=order.id,
            line_no=1,
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            qty=3.0,
        )
        db.add(so_line)
        db.flush()

        # 分两批交付：第一批交期在第1周(2台)，第二批交期在第3周(1台)
        sch1 = SalesOrderSchedule(
            order_id=order.id,
            line_id=so_line.id,
            set_no="-01",
            qty=2.0,
            promise_date=monday + datetime.timedelta(days=2),  # 落在第1周
            is_mps_planned=False,
        )
        sch2 = SalesOrderSchedule(
            order_id=order.id,
            line_id=so_line.id,
            set_no="-02",
            qty=1.0,
            promise_date=monday + datetime.timedelta(days=16),  # 落在第3周
            is_mps_planned=False,
        )
        db.add_all([sch1, sch2])
        db.commit()

        # 3. 创建 MPS 版本并试算
        create_in = MpsVersionCreate(
            title="试算验证主生产计划",
            plan_weeks=8,
            start_date=monday,
        )
        ver = mps_service.create_version(db, create_in)
        simulated_ver = mps_service.calculate_mps(db, ver.id, order_ids=[order.id])

        assert simulated_ver.status == "SIMULATED"
        assert len(simulated_ver.lines) == 2

        # 检查周桶分配
        line_w1 = next((line for line in simulated_ver.lines if line.schedule_id == sch1.id), None)
        line_w3 = next((line for line in simulated_ver.lines if line.schedule_id == sch2.id), None)
        assert line_w1 is not None
        assert line_w1.week_num == 1
        assert line_w1.produce_qty == 2.0
        assert line_w3 is not None
        assert line_w3.week_num == 3
        assert line_w3.produce_qty == 1.0

        # 4. 获取周桶看板与粗产能负荷核算
        board = mps_service.get_board_data(db, ver.id)
        assert len(board.weeks) == 8
        w1_summary = board.weeks[0]
        assert w1_summary.week_num == 1
        assert w1_summary.total_produce == 2.0

        # 第1周产出2台：总装定额2台*20h=40h (基准80h, 负荷50%)；试压定额2台*8h=16h (基准40h, 负荷40%)
        load_assy = next(ld for ld in w1_summary.loads if "总装" in ld.work_center)
        assert load_assy.required_hours == 40.0
        assert load_assy.load_rate == 0.5
        assert load_assy.is_overload is False

        # 5. 微调行项：将第1周产量加到 5 台 (5*20h=100h > 80h，应触发总装超载告警)
        update_req = MpsLineBatchUpdateRequest(
            lines=[MpsLineUpdateItem(id=line_w1.id, produce_qty=5.0, notes="紧急插单增产")]
        )
        mps_service.batch_update_lines(db, ver.id, update_req)

        board_after = mps_service.get_board_data(db, ver.id)
        w1_after = board_after.weeks[0]
        load_assy_after = next(ld for ld in w1_after.loads if "总装" in ld.work_center)
        assert load_assy_after.required_hours == 100.0
        assert load_assy_after.load_rate == 1.25
        assert load_assy_after.is_overload is True
        assert w1_after.is_any_overload is True

        # 6. 正式发布：固化 PIR 并回写订单计划行
        pub_ver = mps_service.publish_version(db, ver.id, user_name="生产副总")
        assert pub_ver.status == "RELEASED"
        assert pub_ver.published_at is not None

        # 验证 PIR 固化
        db.refresh(line_w1)
        assert line_w1.pir_qty == 5.0

        # 验证销售订单 Schedule 状态回写
        db.refresh(sch1)
        assert sch1.is_mps_planned is True
        assert sch1.mps_line_id == line_w1.id
        assert sch1.status == "PLANNED"

        # 7. 防篡改校验：已发布版本禁止微调或修改
        with pytest.raises(ERPBusinessError) as exc_info:
            mps_service.update_version(db, ver.id, MpsVersionUpdate(title="试图改写"))
        assert exc_info.value.code == ERPErrorCode.PLAN_VERSION_READONLY

        with pytest.raises(ERPBusinessError) as exc_info2:
            mps_service.calculate_mps(db, ver.id)
        assert exc_info2.value.code == ERPErrorCode.PLAN_VERSION_READONLY
    finally:
        db.close()


def test_mps_version_diff_and_freeze_preceding():
    """测试新旧版本比对 (Diff) 与发布新版自动冻结旧版"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        monday = today - datetime.timedelta(days=today.weekday())

        # 创建物料
        mat = Material(
            code=f"CP-DIFF-{uuid.uuid4().hex[:6].upper()}",
            name="专机总成",
            category="CP",
        )
        db.add(mat)
        db.flush()

        # 1. 建立 V1 版本并添加初始明细
        v1 = MpsVersion(
            version_no=f"MPS-DIFF-{uuid.uuid4().hex[:6].upper()}-V1",
            title="基准版本V1",
            plan_weeks=4,
            start_date=monday,
            end_date=monday + datetime.timedelta(days=27),
            status="DRAFT",
        )
        db.add(v1)
        db.flush()

        l1 = MpsLine(
            version_id=v1.id,
            job_no="T26012",
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=monday,
            week_num=1,
            source_type="ORDER",
            demand_qty=2.0,
            produce_qty=2.0,
            pir_qty=2.0,
            status="PLANNED",
        )
        db.add(l1)
        db.commit()

        # 发布 V1
        mps_service.publish_version(db, v1.id)
        db.refresh(v1)
        assert v1.status == "RELEASED"

        # 2. 建立 V2 版本（挪动周次且调整产出量）
        v2 = MpsVersion(
            version_no=f"MPS-DIFF-{uuid.uuid4().hex[:6].upper()}-V2",
            title="调整后版本V2",
            plan_weeks=4,
            start_date=monday,
            end_date=monday + datetime.timedelta(days=27),
            status="DRAFT",
        )
        db.add(v2)
        db.flush()

        l2 = MpsLine(
            version_id=v2.id,
            job_no="T26012",
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=monday + datetime.timedelta(days=7),
            week_num=2,  # 挪到第2周
            source_type="ORDER",
            demand_qty=2.0,
            produce_qty=4.0,  # 增产到4台
            pir_qty=4.0,
            status="PLANNED",
        )
        db.add(l2)
        db.commit()

        # 3. 版本 Diff 比对
        diff = mps_service.diff_versions(db, base_id=v1.id, compare_id=v2.id)
        assert diff.total_changes == 1
        d_item = diff.diff_items[0]
        assert d_item.diff_type == "QTY_CHANGED"
        assert d_item.base_week == 1
        assert d_item.compare_week == 2
        assert d_item.base_qty == 2.0
        assert d_item.compare_qty == 4.0

        # 4. 发布 V2，验证 V1 自动被置为 FROZEN
        mps_service.publish_version(db, v2.id)
        db.refresh(v1)
        db.refresh(v2)
        assert v2.status == "RELEASED"
        assert v1.status == "FROZEN"
    finally:
        db.close()


def test_mps_api_endpoints(client, admin_headers, test_db):
    """测试 MPS Web API 接口端到端链路"""
    today = datetime.date.today()
    monday = today - datetime.timedelta(days=today.weekday())

    # 1. 测试建议编号
    res = client.get("/api/v1/mps/versions/next-no", headers=admin_headers)
    assert res.status_code == 200
    assert "next_version_no" in res.json()["data"]

    # 2. 测试创建版本
    create_payload = {
        "title": "API集成测试主生产计划",
        "plan_weeks": 8,
        "start_date": monday.isoformat(),
        "notes": "API创建测试",
    }
    res = client.post("/api/v1/mps/versions", json=create_payload, headers=admin_headers)
    assert res.status_code == 200
    res_data = res.json()["data"]
    version_id = res_data["id"]
    assert res_data["status"] == "DRAFT"

    # 3. 测试获取看板
    res_board = client.get(f"/api/v1/mps/versions/{version_id}/board", headers=admin_headers)
    assert res_board.status_code == 200
    assert len(res_board.json()["data"]["weeks"]) == 8

    # 4. 测试列表
    res_list = client.get("/api/v1/mps/versions?page=1&size=10", headers=admin_headers)
    assert res_list.status_code == 200
    assert res_list.json()["data"]["total"] >= 1
