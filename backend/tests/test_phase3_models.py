import datetime
import uuid

from app.core.database import SessionLocal
from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine, SalesOrderSchedule
from app.models.partner import Customer
from app.models.plan import LlcSnapshot, MpsLine, MpsVersion, MrpRun, MrpSuggestion


def test_mps_version_and_lines_lifecycle():
    """测试主生产计划 MPS 版本头与周桶明细行持久化及状态流转"""
    db = SessionLocal()
    try:
        ver_no = "MPS-TEST-" + uuid.uuid4().hex[:6].upper()
        start_date = datetime.date.today()
        end_date = start_date + datetime.timedelta(days=56)

        # 1. 创建测试物料
        mat = Material(
            code="CP-TEST-" + uuid.uuid4().hex[:6].upper(),
            name="测试超高压试压机组",
            category="CP",
            unit="台",
        )
        db.add(mat)
        db.flush()

        # 2. 创建 MPS 版本头
        version = MpsVersion(
            version_no=ver_no,
            title="2026年第38周滚动主生产计划",
            plan_weeks=8,
            start_date=start_date,
            end_date=end_date,
            status="DRAFT",
            notes="测试用 MPS 版本",
        )
        db.add(version)
        db.flush()

        # 3. 创建周桶明细行
        line1 = MpsLine(
            version_id=version.id,
            job_no="T26012",
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=start_date,
            week_num=1,
            source_type="ORDER",
            demand_qty=2.0,
            produce_qty=2.0,
            pir_qty=2.0,
            status="PLANNED",
        )
        line2 = MpsLine(
            version_id=version.id,
            job_no=None,
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=start_date + datetime.timedelta(days=7),
            week_num=2,
            source_type="SPARE",
            demand_qty=5.0,
            produce_qty=5.0,
            pir_qty=5.0,
            status="PLANNED",
        )
        db.add_all([line1, line2])
        db.commit()

        # 4. 验证读取与关联
        db.refresh(version)
        assert version.id is not None
        assert len(version.lines) == 2
        assert version.lines[0].job_no == "T26012"
        assert version.lines[0].pir_qty == 2.0
        assert version.lines[1].source_type == "SPARE"

        # 5. 模拟发布
        version.status = "RELEASED"
        version.published_at = datetime.datetime.now()
        db.commit()
        db.refresh(version)
        assert version.status == "RELEASED"
        assert version.published_at is not None
    finally:
        db.close()


def test_so_schedule_mps_linkage():
    """测试销售订单交付计划行与主生产计划 MPS 的双向贯通与标记回写"""
    db = SessionLocal()
    try:
        # 1. 基础数据准备
        cust = Customer(
            customer_code="CUST-" + uuid.uuid4().hex[:4].upper(),
            customer_name="中国石油集团长庆油田分公司",
        )
        db.add(cust)
        db.flush()

        order = SalesOrder(
            order_no="SO-TEST-" + uuid.uuid4().hex[:6].upper(),
            customer_id=cust.id,
            customer_name=cust.customer_name,
            job_no="T26012",
            status="CONFIRMED",
        )
        db.add(order)
        db.flush()

        mat = Material(
            code="CP-TEST-" + uuid.uuid4().hex[:6].upper(),
            name="试压泵整机",
            category="CP",
        )
        db.add(mat)
        db.flush()

        line = SalesOrderLine(
            order_id=order.id,
            line_no=1,
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            qty=2.0,
        )
        db.add(line)
        db.flush()

        # 2. 计划行默认值验证
        schedule = SalesOrderSchedule(
            order_id=order.id,
            line_id=line.id,
            set_no="-01",
            qty=1.0,
            promise_date=datetime.date.today() + datetime.timedelta(days=30),
        )
        db.add(schedule)
        db.commit()
        db.refresh(schedule)

        assert schedule.is_mps_planned is False
        assert schedule.mps_line_id is None

        # 3. 关联排入 MPS
        mps_ver = MpsVersion(
            version_no="MPS-SO-" + uuid.uuid4().hex[:6].upper(),
            title="订单排产测试",
            plan_weeks=4,
            start_date=datetime.date.today(),
            end_date=datetime.date.today() + datetime.timedelta(days=28),
        )
        db.add(mps_ver)
        db.flush()

        mps_line = MpsLine(
            version_id=mps_ver.id,
            job_no=order.job_no,
            order_id=order.id,
            schedule_id=schedule.id,
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=datetime.date.today(),
            week_num=1,
            source_type="ORDER",
            demand_qty=1.0,
            produce_qty=1.0,
            pir_qty=1.0,
        )
        db.add(mps_line)
        db.flush()

        # 回写标记
        schedule.is_mps_planned = True
        schedule.mps_line_id = mps_line.id
        db.commit()

        # 4. 重新查询检验
        db.refresh(schedule)
        assert schedule.is_mps_planned is True
        assert schedule.mps_line_id == mps_line.id
    finally:
        db.close()


def test_mrp_run_and_suggestions_pegging():
    """测试物料需求计划 MRP 批次运行、建议推导与 Pegging 上下级追溯树"""
    db = SessionLocal()
    try:
        # 1. 建立物料 (成品与零部件)
        parent_mat = Material(
            code="CP-" + uuid.uuid4().hex[:6].upper(),
            name="70MPa 超高压机组",
            category="CP",
        )
        child_mat = Material(
            code="WG-" + uuid.uuid4().hex[:6].upper(),
            name="高压球阀 DN10",
            category="WG",
        )
        db.add_all([parent_mat, child_mat])
        db.flush()

        # 2. 建立 MRP 批次
        run_no = "MRP-RUN-" + uuid.uuid4().hex[:6].upper()
        mrp_run = MrpRun(
            run_no=run_no,
            scope="JOB",
            job_no="T26012",
            as_of_date=datetime.date.today(),
            param_json={"consider_safety_stock": True, "lot_rule": "MOQ"},
            status="SUCCESS",
            total_suggestions=2,
            duration_ms=185,
        )
        db.add(mrp_run)
        db.flush()

        # 3. 顶层工单建议 (PRO)
        need_date = datetime.date.today() + datetime.timedelta(days=20)
        sugg_parent = MrpSuggestion(
            run_id=mrp_run.id,
            suggest_no="SUGG-" + uuid.uuid4().hex[:8].upper(),
            job_no="T26012",
            material_id=parent_mat.id,
            material_code=parent_mat.code,
            material_name=parent_mat.name,
            suggest_type="PRO",
            bom_level=0,
            gross_demand=1.0,
            stock_available=0.0,
            net_demand=1.0,
            suggest_qty=1.0,
            lot_rule="LFL",
            need_date=need_date,
            start_date=need_date - datetime.timedelta(days=5),
            lead_time_days=5,
            source_type="MPS_PIR",
            is_firm=True,
            status="PENDING",
        )
        db.add(sugg_parent)
        db.flush()

        # 4. 底层采购建议 (PUR)，Pegging 挂接 parent_suggestion_id
        child_need_date = sugg_parent.start_date
        sugg_child = MrpSuggestion(
            run_id=mrp_run.id,
            suggest_no="SUGG-" + uuid.uuid4().hex[:8].upper(),
            job_no="T26012",
            material_id=child_mat.id,
            material_code=child_mat.code,
            material_name=child_mat.name,
            suggest_type="PUR",
            bom_level=1,
            parent_material_id=parent_mat.id,
            parent_suggestion_id=sugg_parent.id,
            gross_demand=2.0,
            stock_available=1.0,
            safety_stock=2.0,
            net_demand=3.0,
            suggest_qty=5.0,  # MOQ 批量规整
            lot_rule="MOQ",
            need_date=child_need_date,
            start_date=child_need_date - datetime.timedelta(days=10),
            lead_time_days=10,
            source_type="BOM_EXPLOSION",
            status="PENDING",
        )
        db.add(sugg_child)

        # 5. 记录低层码快照
        llc1 = LlcSnapshot(
            run_id=mrp_run.id,
            material_id=parent_mat.id,
            material_code=parent_mat.code,
            llc_level=0,
            calculated_at=datetime.datetime.now(),
        )
        llc2 = LlcSnapshot(
            run_id=mrp_run.id,
            material_id=child_mat.id,
            material_code=child_mat.code,
            llc_level=1,
            calculated_at=datetime.datetime.now(),
        )
        db.add_all([llc1, llc2])
        db.commit()

        # 6. 验证 Pegging 追溯
        db.refresh(sugg_child)
        assert sugg_child.parent_suggestion_id == sugg_parent.id
        assert sugg_child.parent_suggestion.suggest_no == sugg_parent.suggest_no
        assert sugg_child.parent_material_id == parent_mat.id
        assert sugg_child.parent_material.code == parent_mat.code

        # 验证低层码
        db.refresh(mrp_run)
        assert len(mrp_run.llc_snapshots) == 2
        levels = {snap.material_code: snap.llc_level for snap in mrp_run.llc_snapshots}
        assert levels[parent_mat.code] == 0
        assert levels[child_mat.code] == 1
    finally:
        db.close()
