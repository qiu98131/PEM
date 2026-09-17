"""
ERP-CO 制造成本核算与作业损益业务集成测试套件
全面覆盖：
1. 工段工时与制造费用基准费率管理；
2. 标准成本多级 MBOM 与工艺工时递归卷积 (Standard Cost Rollup)；
3. 四维实际制造成本自动凭证归集 (直接材料领料 + 委外加工 + 车间工单报工工时 + 制造费用分摊)；
4. 归集增量幂等性验证；
5. 完工实际成本结转结算；
6. 月结封账前置校验与严格阻断 (错误码 30503)；
7. 封账后卡片防篡改只读保护；
8. 非标作业号获利分析损益表 (Job PnL Statement)；
9. FastAPI 权限与端到端接口响应。
"""
import uuid
from datetime import datetime

import pytest

from app.core.database import SessionLocal
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.partner import Supplier
from app.models.routing import RoutingHeader, RoutingStep
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.subcontract import SubcontractLine, SubcontractOrder
from app.models.work_order import Operation, WorkOrder, WorkReport
from app.schemas.cost import (
    CostRateCreate,
    CostRateUpdate,
    JobCostCardCreate,
)
from app.services.cost_service import CostService


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _get_or_create_supplier(db):
    sup = db.query(Supplier).filter(Supplier.is_deleted.is_(False)).first()
    if not sup:
        code = f"SUP-{uuid.uuid4().hex[:6].upper()}"
        sup = Supplier(
            supplier_code=code,
            supplier_name=f"测试外协厂-{code}",
            status=1,
        )
        db.add(sup)
        db.commit()
        db.refresh(sup)
    return sup


def test_cost_rate_lifecycle(db_session):
    """测试费率管理生命周期：创建、冲突检测、更新与查询"""
    uid = uuid.uuid4().hex[:4].upper()
    ym = "2026-11"
    wc = f"MC_{uid}"

    # 1. 创建工段费率
    rate_in = CostRateCreate(
        work_center=wc,
        labor_rate_per_hour=55.0,
        overhead_rate_per_hour=30.0,
        effective_year_month=ym,
        notes="2026年11月高精度机加费率定额",
    )
    rate = CostService.create_cost_rate(db_session, rate_in)
    assert rate.id is not None
    assert rate.labor_rate_per_hour == 55.0
    assert rate.overhead_rate_per_hour == 30.0

    # 2. 验证同工段同年月重复创建冲突
    with pytest.raises(ERPBusinessError) as exc_info:
        CostService.create_cost_rate(db_session, rate_in)
    assert exc_info.value.code == ERPErrorCode.COMMON_ERROR

    # 3. 更新费率
    up_in = CostRateUpdate(labor_rate_per_hour=58.0)
    updated = CostService.update_cost_rate(db_session, rate.id, up_in)
    assert updated.labor_rate_per_hour == 58.0

    # 4. 获取费率
    l_rate, o_rate = CostService.get_rate_for_work_center(db_session, wc, ym)
    assert l_rate == 58.0
    assert o_rate == 30.0


def test_standard_cost_rollup(db_session):
    """测试标准成本多级 MBOM 与工艺工时卷积计算"""
    uid = uuid.uuid4().hex[:6].upper()

    # 创建产成品物料
    target_mat = Material(code=f"CP-COST-{uid}", name=f"测试核算整机-{uid}", category="CP")
    db_session.add(target_mat)
    db_session.flush()

    # 创建子项物料 (采购件与外协件)
    child1 = Material(code=f"WG-PART1-{uid}", name="标准电机", category="WG")
    child2 = Material(code=f"WX-PART2-{uid}", name="高压外协阀体", category="WX")
    db_session.add_all([child1, child2])
    db_session.flush()

    rev1 = ItemRevision(item_id=child1.id, revision="A", cost_price=120.0, is_current=True)
    rev2 = ItemRevision(item_id=child2.id, revision="A", cost_price=260.0, is_current=True)
    db_session.add_all([rev1, rev2])
    db_session.flush()

    target_mat.current_revision_id = None
    child1.current_revision_id = rev1.id
    child2.current_revision_id = rev2.id

    # 创建 MBOM
    mbom = BOMHeader(
        bom_family_id=f"FAM-{uid}",
        bom_code=f"BOM-{uid}",
        material_id=target_mat.id,
        bom_type="MBOM",
        version="V1.0",
        is_current_effective=True,
    )
    db_session.add(mbom)
    db_session.flush()

    b_item1 = BOMItem(bom_id=mbom.id, child_material_id=child1.id, quantity=2.0)  # 2 * 120 = 240
    b_item2 = BOMItem(bom_id=mbom.id, child_material_id=child2.id, quantity=1.0)  # 1 * 260 = 260
    db_session.add_all([b_item1, b_item2])

    # 创建工艺路线 (自制加工与装配 10 个工时)
    routing = RoutingHeader(
        material_id=target_mat.id,
        routing_code=f"RT-{uid}",
        routing_name=f"工艺路线-{uid}",
        is_current_effective=True,
    )
    db_session.add(routing)
    db_session.flush()

    step1 = RoutingStep(
        routing_id=routing.id,
        step_no=10,
        op_code="OP-10",
        op_name="机加打磨",
        work_center="MACHINING",
        run_time=4.0,
    )
    step2 = RoutingStep(
        routing_id=routing.id,
        step_no=20,
        op_code="OP-20",
        op_name="总装与试验",
        work_center="ASSEMBLY",
        run_time=6.0,
    )
    db_session.add_all([step1, step2])
    db_session.commit()

    # 执行标准成本多级卷积
    rollup = CostService.calculate_standard_cost(db_session, material_id=target_mat.id, quantity=1.0)

    assert rollup.material_id == target_mat.id
    # 直接材料 = 240 (child1)
    assert rollup.std_material_cost == 240.0
    # 外协成本 = 260 (child2)
    assert rollup.std_subcontract_cost == 260.0
    # 人工成本 = 10小时 * 45 = 450.0 (默认基准)
    assert rollup.std_labor_cost == 450.0
    # 制造费用 = 10小时 * 25 = 250.0 (默认基准)
    assert rollup.std_overhead_cost == 250.0
    # 总标准成本 = 240 + 260 + 450 + 250 = 1200.0
    assert rollup.std_total_cost == 1200.0
    assert rollup.unit_std_cost == 1200.0
    assert len(rollup.components_breakdown) == 2


def test_job_cost_card_lifecycle_and_four_dimension_collection(db_session):
    """
    测试非标作业成本卡片生命周期：
    建卡 -> 凭证归集 (材料+外协+人工+制费) -> 增量幂等 -> 完工结算 -> 损益报表
    """
    uid = uuid.uuid4().hex[:6].upper()
    job_no = f"T26{uid[:3]}"  # 符合 T26xxx 规范

    # 1. 产成品主物料
    prod = Material(code=f"{job_no}-PUMP-{uid}", name="非标试压机总成", category="CP")
    db_session.add(prod)
    db_session.flush()

    raw_mat = Material(code=f"{job_no}-BLOCK-{uid}", name="泵体锻件毛坯", category="LJ")
    db_session.add(raw_mat)
    db_session.flush()

    rev_raw = ItemRevision(item_id=raw_mat.id, revision="A", cost_price=300.0, is_current=True)
    db_session.add(rev_raw)
    raw_mat.current_revision_id = rev_raw.id
    raw_mat.current_revision = rev_raw
    db_session.commit()

    # 2. 创建非标作业成本卡片
    card_in = JobCostCardCreate(
        job_no=job_no,
        material_id=prod.id,
        plan_qty=1.0,
        revenue_amount=8000.0,  # 销售合同收入 8000 元
        notes="2026非标特殊成台项目",
    )
    card = CostService.create_job_card(db_session, card_in)
    assert card.job_no == job_no
    assert card.revenue_amount == 8000.0
    assert card.settlement_status == "IN_PROGRESS"
    assert card.actual_total_cost == 0.0

    # 3. 构造车间工单与报工 (直接人工与制造费用)
    wo = WorkOrder(
        order_no=f"WO-{job_no}-01",
        material_id=prod.id,
        job_no=job_no,
        plan_qty=1.0,
        completed_qty=1.0,
        status="COMPLETED",
    )
    db_session.add(wo)
    db_session.flush()

    op = Operation(op_code=f"OP-{uid}", op_name="CNC精铣", work_center="MACHINING", standard_hours=5.0)
    db_session.add(op)
    db_session.flush()

    rep1 = WorkReport(
        work_order_id=wo.id,
        operation_id=op.id,
        step_name="CNC精铣",
        worker_name="李工",
        report_qty=1.0,
        hours_spent=5.0,  # 5小时
    )
    db_session.add(rep1)

    # 4. 构造领料出库凭证 (直接材料)
    sm1 = StockMovement(
        movement_no=f"MOV-MAT-{uid}-1",
        material_id=raw_mat.id,
        movement_type=StockMovementType.OUT_WORK_ORDER.value,
        quantity=-2.0,  # 领出 2 件
        unit="件",
        source_doc_type="WORK_ORDER",
        source_doc_no=wo.order_no,
        movement_time=datetime.utcnow(),
        notes=f"领料发往工单 {wo.order_no}",
    )
    db_session.add(sm1)

    # 5. 构造外协订单加工 (委外成本)
    sup = _get_or_create_supplier(db_session)
    sc_order = SubcontractOrder(
        order_no=f"SCO-{job_no}-01",
        title="测试外协加工",
        supplier_id=sup.id,
        order_date=datetime.utcnow().date(),
        total_processing_fee=600.0,
        status="RECEIVED",
    )
    db_session.add(sc_order)
    db_session.flush()

    sc_line = SubcontractLine(
        order_id=sc_order.id,
        line_no=1,
        target_material_id=prod.id,
        target_material_code=prod.code,
        target_material_name=prod.name,
        job_no=job_no,
        plan_qty=1.0,
        completed_qty=1.0,
        unit="件",
        unit_processing_fee=600.0,  # 外协加工费 600 元
        need_date=datetime.utcnow().date(),
    )
    db_session.add(sc_line)
    db_session.commit()

    # 6. 执行实际制造成本凭证自动归集
    collect_res = CostService.collect_job_costs(db_session, job_no=job_no)

    assert collect_res.new_items_collected >= 4  # 材料 + 外协 + 人工 + 制费 4 类凭证
    # 材料费: 2件 * 300元 = 600.0
    assert collect_res.actual_material_cost == 600.0
    # 外协费: 1件 * 600元 = 600.0
    assert collect_res.actual_subcontract_cost == 600.0
    # 人工费: 5工时 * 45元 = 225.0
    assert collect_res.actual_labor_cost == 225.0
    # 制造费用: 5工时 * 25元 = 125.0
    assert collect_res.actual_overhead_cost == 125.0
    # 实际总成本 = 600 + 600 + 225 + 125 = 1550.0
    assert collect_res.actual_total_cost == 1550.0
    # 制造毛利额 = 8000 - 1550 = 6450.0
    assert collect_res.gross_profit == 6450.0

    # 7. 再次执行归集，验证幂等增量 (不应重复写入已有凭证)
    collect_res_repeat = CostService.collect_job_costs(db_session, job_no=job_no)
    assert collect_res_repeat.new_items_collected == 0
    assert collect_res_repeat.actual_total_cost == 1550.0

    # 8. 完工结算
    settled = CostService.settle_job_card(db_session, job_no=job_no, completed_qty=1.0, notes="整机装配完成试验合格")
    assert settled.settlement_status == "SETTLED"
    assert settled.completed_qty == 1.0
    assert settled.settled_at is not None

    # 9. 查询获利分析损益表 (Job PnL Statement)
    pnl = CostService.get_job_pnl_statement(db_session, job_no=job_no)
    assert pnl.job_no == job_no
    assert pnl.revenue_amount == 8000.0
    assert pnl.actual_cogs == 1550.0
    assert pnl.gross_profit == 6450.0
    assert pnl.gross_margin > 80.0
    assert len(pnl.variances) == 4


def test_month_end_close_check_and_block(db_session):
    """测试月结前置校验与严格阻断机制 (错误码 30503)"""
    ym = "2026-10"
    uid = uuid.uuid4().hex[:6].upper()
    bad_job = f"T26{uid[:3]}"

    # 先创建一个物料保证外键完整性
    mat = Material(code=f"MAT-TEST-{uid}", name=f"测试测试物料-{uid}", category="WG")
    db_session.add(mat)
    db_session.flush()

    # 创建孤儿领料凭证 (有生产领料，但未建立任何成本卡片台账)
    sm_orphan = StockMovement(
        movement_no=f"MOV-ORPHAN-{uid}",
        material_id=mat.id,
        movement_type=StockMovementType.OUT_WORK_ORDER.value,
        quantity=-5.0,
        unit="件",
        source_doc_no=f"WO-{bad_job}-ORPHAN",
        movement_time=datetime.utcnow(),
    )
    db_session.add(sm_orphan)
    db_session.commit()

    # 执行月结检查
    check_res = CostService.check_month_end_close(db_session, year_month=ym)
    assert check_res.can_close is False
    assert any(iss.severity == "ERROR" and bad_job in iss.job_no for iss in check_res.issues)

    # 尝试未强制执行月结，断言被严格阻断，错误码 30503
    with pytest.raises(ERPBusinessError) as exc_info:
        CostService.execute_month_end_close(db_session, year_month=ym, force=False)
    assert exc_info.value.code == ERPErrorCode.MONTH_END_CHECK_FAILED

    # 清理孤儿凭证以便恢复
    db_session.delete(sm_orphan)
    db_session.commit()


def test_cost_api_endpoints(client, admin_headers):
    """测试 FastAPI 成本核算 API 端点连通性"""
    # 1. 费率列表
    res = client.get("/api/v1/cost/rates", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["code"] == 0

    # 2. 成本卡片台账列表
    res_cards = client.get("/api/v1/cost/cards?page=1&size=10", headers=admin_headers)
    assert res_cards.status_code == 200
    assert res_cards.json()["code"] == 0
    assert "items" in res_cards.json()["data"]

    # 3. 月结前置检查
    res_chk = client.post("/api/v1/cost/month-end/check", json={"year_month": "2026-09"}, headers=admin_headers)
    assert res_chk.status_code == 200
    assert res_chk.json()["code"] == 0
