import datetime
import uuid

from app.core.database import SessionLocal
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.plan import MpsLine, MpsVersion, MrpSuggestion
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.work_order import WorkOrder
from app.schemas.plan import MrpConvertRequest, MrpRunCreate
from app.services.mrp_service import MrpService

mrp_service = MrpService()



def _create_material(db, code_prefix, name, category, lead_time=3, moq=1.0, increment=1.0, loss_rate=0.0, safety_stock=0.0):
    code = f"{code_prefix}-{uuid.uuid4().hex[:6].upper()}"
    mat = Material(
        code=code,
        name=name,
        category=category,
        unit="件",
        status=1,
    )
    db.add(mat)
    db.flush()

    rev = ItemRevision(
        item_id=mat.id,
        revision="A",
        lifecycle_state="RELEASED",
        is_current=True,
        purch_lead_time_days=lead_time if category in ("WG", "BZ") else 7,
        prod_lead_time_days=lead_time if category not in ("WG", "BZ") else 3,
        moq=moq,
        lot_increment=increment,
        loss_rate=loss_rate,
        safety_stock=safety_stock,
    )
    db.add(rev)
    db.flush()

    mat.current_revision_id = rev.id
    db.commit()
    db.refresh(mat)
    return mat


def test_mrp_llc_calculation():
    """测试多层 MBOM 拓扑低层码 (LLC) 计算"""
    db = SessionLocal()
    try:
        # 建立 3 级物料结构：
        # CP_0 (成品) -> BJ_1 (部件, L1) -> WG_2 (外购阀门, L2)
        #             -> LJ_2 (零件, 直接挂在CP下, 同时挂在BJ下，其LLC应为2)
        cp = _create_material(db, "CP", "高压气动试验台", "CP")
        bj = _create_material(db, "BJ", "增压缸总成", "BJ")
        lj = _create_material(db, "LJ", "双头高压螺柱", "LJ")
        wg = _create_material(db, "WG", "高压截止阀", "WG")

        # MBOM 1: CP -> BJ (qty=1), LJ (qty=2)
        bom_cp = BOMHeader(
            bom_family_id=f"FAM-{cp.code}",
            bom_code=f"BOM-{cp.code}-V1.0",
            material_id=cp.id,
            bom_type="MBOM",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
        )
        db.add(bom_cp)
        db.flush()

        item_cp_1 = BOMItem(bom_id=bom_cp.id, child_material_id=bj.id, quantity=1.0)
        item_cp_2 = BOMItem(bom_id=bom_cp.id, child_material_id=lj.id, quantity=2.0)
        db.add_all([item_cp_1, item_cp_2])

        # MBOM 2: BJ -> LJ (qty=4), WG (qty=1)
        bom_bj = BOMHeader(
            bom_family_id=f"FAM-{bj.code}",
            bom_code=f"BOM-{bj.code}-V1.0",
            material_id=bj.id,
            bom_type="MBOM",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
        )
        db.add(bom_bj)
        db.flush()

        item_bj_1 = BOMItem(bom_id=bom_bj.id, child_material_id=lj.id, quantity=4.0)
        item_bj_2 = BOMItem(bom_id=bom_bj.id, child_material_id=wg.id, quantity=1.0)
        db.add_all([item_bj_1, item_bj_2])
        db.commit()

        # 计算 LLC
        llc_map = mrp_service.calculate_llc(db)
        assert llc_map[cp.id] == 0
        assert llc_map[bj.id] == 1
        # LJ 既是 CP 的直接子件 (level 1)，又是 BJ 的子件 (level 2)，其 LLC 必须取最大深度 2！
        assert llc_map[lj.id] == 2
        assert llc_map[wg.id] == 2
    finally:
        db.close()


def test_mrp_net_demand_and_lot_sizing():
    """测试净需求计算、在手库存扣减、损耗率与三种批量规则(LFL/MOQ/INCREMENT)"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        # 1. 创建物料：损耗率 10%，MOQ=10，增量=5
        mat_moq = _create_material(db, "WG", "承插管接头", "WG", lead_time=5, moq=10.0, increment=5.0, loss_rate=0.1)
        mat_inc = _create_material(db, "WG", "高压O型密封圈", "WG", lead_time=2, moq=20.0, increment=10.0, loss_rate=0.0)

        # 2. 注入在手库存流水：mat_moq 在手库存 5 件
        sm = StockMovement(
            movement_no=f"MOV-INIT-{uuid.uuid4().hex[:6]}",
            material_id=mat_moq.id,
            movement_type=StockMovementType.INITIAL_STOCK.value,
            quantity=5.0,
            unit="件",
            before_stock=0.0,
            after_stock=5.0,
        )
        db.add(sm)
        db.commit()

        # 3. 创建发布状态的 MPS 与 Line
        mps_ver = MpsVersion(
            version_no=f"MPS-TEST-{uuid.uuid4().hex[:6]}",
            title="MRP计算测试版本",
            plan_weeks=4,
            start_date=today,
            end_date=today + datetime.timedelta(days=28),
            status="RELEASED",
        )
        db.add(mps_ver)
        db.flush()

        # 毛需求 15 件 mat_moq
        line1 = MpsLine(
            version_id=mps_ver.id,
            job_no="T26099",
            material_id=mat_moq.id,
            material_code=mat_moq.code,
            material_name=mat_moq.name,
            bucket_date=today + datetime.timedelta(days=10),
            week_num=2,
            source_type="ORDER",
            demand_qty=15.0,
            produce_qty=15.0,
            pir_qty=15.0,
            status="PLANNED",
        )
        # 毛需求 12 件 mat_inc (无库存)
        line2 = MpsLine(
            version_id=mps_ver.id,
            job_no="T26099",
            material_id=mat_inc.id,
            material_code=mat_inc.code,
            material_name=mat_inc.name,
            bucket_date=today + datetime.timedelta(days=10),
            week_num=2,
            source_type="ORDER",
            demand_qty=12.0,
            produce_qty=12.0,
            pir_qty=12.0,
            status="PLANNED",
        )
        db.add_all([line1, line2])
        db.commit()

        # 4. 执行运算：规则采用 MOQ
        run_req = MrpRunCreate(
            mps_version_id=mps_ver.id,
            scope="JOB",
            job_no="T26099",
            lot_rule="MOQ",
        )
        run_res = mrp_service.run_mrp(db, run_req)
        assert run_res.status == "SUCCESS"
        assert run_res.total_suggestions == 2

        # 检查建议
        sug_moq = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res.id, MrpSuggestion.material_id == mat_moq.id).first()
        assert sug_moq is not None
        # 毛需求=15, 可用库存=5, 缺口=10, 损耗率10% -> 净需求=10 * 1.1 = 11.0
        assert sug_moq.gross_demand == 15.0
        assert sug_moq.stock_available == 5.0
        assert sug_moq.net_demand == 11.0
        # MOQ=10, 11 > 10, 所以建议数量为 11.0
        assert sug_moq.suggest_qty == 11.0
        # 外购件，提前期 5 天：start_date = need_date - 5 天
        assert sug_moq.start_date == sug_moq.need_date - datetime.timedelta(days=5)

        sug_inc = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res.id, MrpSuggestion.material_id == mat_inc.id).first()
        assert sug_inc is not None
        # mat_inc: 毛需求=12, 净需求=12, MOQ=20 -> 建议数量因 MOQ 放大为 20.0
        assert sug_inc.net_demand == 12.0
        assert sug_inc.suggest_qty == 20.0

        # 5. 再测试 INCREMENT 包装倍数凑整
        run_req2 = MrpRunCreate(
            mps_version_id=mps_ver.id,
            scope="JOB",
            job_no="T26099",
            lot_rule="INCREMENT",
        )
        run_res2 = mrp_service.run_mrp(db, run_req2)
        sug_inc2 = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res2.id, MrpSuggestion.material_id == mat_inc.id).first()
        # net_demand=12, moq=20, increment=10 -> ceil(20/10)*10 = 20
        assert sug_inc2.suggest_qty == 20.0

    finally:
        db.close()


def test_mrp_lead_time_offset_and_pegging_tree():
    """测试多阶 BOM 展开、提前期倒排偏置与 Pegging 需求溯源链路"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        # 1. 创建整机成品、总成部件、外购标准件
        cp = _create_material(db, "CP", "3DY400高压注水泵", "CP", lead_time=5) # 制造提前期 5 天
        bj = _create_material(db, "BJ", "液力端缸体总成", "BJ", lead_time=4) # 制造提前期 4 天
        wg = _create_material(db, "WG", "高压柱塞填料密封套", "WG", lead_time=7) # 采购提前期 7 天

        # MBOM 关系:
        # CP -> BJ (qty=2)
        bom_cp = BOMHeader(
            bom_family_id=f"FAM-{cp.code}",
            bom_code=f"BOM-{cp.code}-V1.0",
            material_id=cp.id,
            bom_type="MBOM",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
        )
        db.add(bom_cp)
        db.flush()
        db.add(BOMItem(bom_id=bom_cp.id, child_material_id=bj.id, quantity=2.0))

        # BJ -> WG (qty=3)
        bom_bj = BOMHeader(
            bom_family_id=f"FAM-{bj.code}",
            bom_code=f"BOM-{bj.code}-V1.0",
            material_id=bj.id,
            bom_type="MBOM",
            version="V1.0",
            status="RELEASED",
            is_current_effective=True,
        )
        db.add(bom_bj)
        db.flush()
        db.add(BOMItem(bom_id=bom_bj.id, child_material_id=wg.id, quantity=3.0))
        db.commit()

        # 2. 创建 MPS 版本，交付日为 20 天后，数量 2 台
        due_date = today + datetime.timedelta(days=20)
        mps_ver = MpsVersion(
            version_no=f"MPS-PEG-{uuid.uuid4().hex[:6]}",
            title="Pegging溯源测试计划",
            plan_weeks=4,
            start_date=today,
            end_date=today + datetime.timedelta(days=28),
            status="RELEASED",
        )
        db.add(mps_ver)
        db.flush()

        line = MpsLine(
            version_id=mps_ver.id,
            job_no="T26012",
            material_id=cp.id,
            material_code=cp.code,
            material_name=cp.name,
            bucket_date=due_date,
            week_num=3,
            source_type="ORDER",
            demand_qty=2.0,
            produce_qty=2.0,
            pir_qty=2.0,
            status="PLANNED",
        )
        db.add(line)
        db.commit()

        # 3. 运行 MRP
        run_res = mrp_service.run_mrp(
            db,
            MrpRunCreate(mps_version_id=mps_ver.id, scope="JOB", job_no="T26012", lot_rule="LFL"),
        )
        assert run_res.status == "SUCCESS"
        assert run_res.total_suggestions == 3  # CP, BJ, WG 三级

        # 4. 验证展开与日期偏置
        sug_cp = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res.id, MrpSuggestion.material_id == cp.id).first()
        sug_bj = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res.id, MrpSuggestion.material_id == bj.id).first()
        sug_wg = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run_res.id, MrpSuggestion.material_id == wg.id).first()

        assert sug_cp.suggest_type == "PRO"
        assert sug_cp.suggest_qty == 2.0
        assert sug_cp.need_date == due_date
        assert sug_cp.start_date == due_date - datetime.timedelta(days=5)

        # 部件 BJ 需用日 = 母项 CP 开工日，数量 = 2 * 2 = 4
        assert sug_bj.suggest_type == "PRO"
        assert sug_bj.suggest_qty == 4.0
        assert sug_bj.need_date == sug_cp.start_date
        assert sug_bj.start_date == sug_bj.need_date - datetime.timedelta(days=4)
        assert sug_bj.parent_suggestion_id == sug_cp.id

        # 外购件 WG 需用日 = 母项 BJ 开工日，数量 = 4 * 3 = 12，提前期 7 天
        assert sug_wg.suggest_type == "PUR"
        assert sug_wg.suggest_qty == 12.0
        assert sug_wg.need_date == sug_bj.start_date
        assert sug_wg.start_date == sug_wg.need_date - datetime.timedelta(days=7)
        assert sug_wg.parent_suggestion_id == sug_bj.id

        # 5. 测试自底向上 Pegging 追溯树
        tree = mrp_service.get_pegging_tree(db, sug_wg.id)
        assert tree.suggestion_id == sug_wg.id
        assert tree.material_code == wg.code
        assert tree.parent is not None
        assert tree.parent.suggestion_id == sug_bj.id
        assert tree.parent.material_code == bj.code
        assert tree.parent.parent is not None
        assert tree.parent.parent.suggestion_id == sug_cp.id
        assert tree.parent.parent.job_no == "T26012"
        assert tree.parent.parent.parent is None

    finally:
        db.close()


def test_mrp_firm_suggestion_and_conflict_flag():
    """测试人工锁定建议与差异冲突告警标记"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        mat = _create_material(db, "WG", "特种高压截止阀", "WG")

        mps_ver = MpsVersion(
            version_no=f"MPS-FIRM-{uuid.uuid4().hex[:6]}",
            title="锁定测试版本",
            plan_weeks=4,
            start_date=today,
            end_date=today + datetime.timedelta(days=28),
            status="RELEASED",
        )
        db.add(mps_ver)
        db.flush()

        line = MpsLine(
            version_id=mps_ver.id,
            job_no="P26012",
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            bucket_date=today + datetime.timedelta(days=10),
            week_num=2,
            source_type="ORDER",
            demand_qty=10.0,
            produce_qty=10.0,
            pir_qty=10.0,
            status="PLANNED",
        )
        db.add(line)
        db.commit()

        # 运行第一次 MRP，生成建议
        run1 = mrp_service.run_mrp(
            db, MrpRunCreate(mps_version_id=mps_ver.id, scope="JOB", job_no="P26012")
        )
        sug1 = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run1.id).first()
        assert sug1.suggest_qty == 10.0
        assert not sug1.is_firm

        # 人工锁定该建议
        firmed_sug = mrp_service.firm_suggestion(db, sug1.id, is_firm=True)
        assert firmed_sug.is_firm

        # 变更 MPS 数量为 18 台
        line.pir_qty = 18.0
        line.produce_qty = 18.0
        db.commit()

        # 重新运行 MRP
        run2 = mrp_service.run_mrp(
            db, MrpRunCreate(mps_version_id=mps_ver.id, scope="JOB", job_no="P26012")
        )
        sug2 = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run2.id).first()
        assert sug2.suggest_qty == 18.0
        # 验证冲突标记被自动点亮
        assert sug2.conflict_flag is True
        assert "锁定冲突" in (sug2.notes or "")

    finally:
        db.close()


def test_mrp_convert_suggestions():
    """测试将计划建议批量转化为 MES 生产工单与采购请购单"""
    db = SessionLocal()
    try:
        today = datetime.date.today()
        mat_pro = _create_material(db, "LJ", "自制偏心轴", "LJ")
        mat_pur = _create_material(db, "WG", "调心滚子轴承", "WG")

        mps_ver = MpsVersion(
            version_no=f"MPS-CVT-{uuid.uuid4().hex[:6]}",
            title="建议转化测试计划",
            plan_weeks=4,
            start_date=today,
            end_date=today + datetime.timedelta(days=28),
            status="RELEASED",
        )
        db.add(mps_ver)
        db.flush()

        line1 = MpsLine(
            version_id=mps_ver.id,
            job_no="T26088",
            material_id=mat_pro.id,
            material_code=mat_pro.code,
            material_name=mat_pro.name,
            bucket_date=today + datetime.timedelta(days=12),
            week_num=2,
            demand_qty=5.0,
            produce_qty=5.0,
            pir_qty=5.0,
            status="PLANNED",
        )
        line2 = MpsLine(
            version_id=mps_ver.id,
            job_no="T26088",
            material_id=mat_pur.id,
            material_code=mat_pur.code,
            material_name=mat_pur.name,
            bucket_date=today + datetime.timedelta(days=12),
            week_num=2,
            demand_qty=8.0,
            produce_qty=8.0,
            pir_qty=8.0,
            status="PLANNED",
        )
        db.add_all([line1, line2])
        db.commit()

        run = mrp_service.run_mrp(
            db, MrpRunCreate(mps_version_id=mps_ver.id, scope="JOB", job_no="T26088")
        )
        sugs = db.query(MrpSuggestion).filter(MrpSuggestion.run_id == run.id).all()
        assert len(sugs) == 2

        sug_pro = next(s for s in sugs if s.suggest_type == "PRO")
        sug_pur = next(s for s in sugs if s.suggest_type == "PUR")

        # 批量转化
        cvt_req = MrpConvertRequest(suggestion_ids=[sug_pro.id, sug_pur.id])
        res = mrp_service.convert_suggestions(db, cvt_req, user_name="生产计划主管")
        assert res.success_count == 2
        assert res.failed_count == 0

        db.refresh(sug_pro)
        db.refresh(sug_pur)

        assert sug_pro.status == "CONVERTED"
        assert sug_pro.converted_to == "WORK_ORDER"
        assert sug_pro.converted_doc_id is not None
        assert sug_pro.converted_doc_no.startswith("WO-")

        # 验证 WorkOrder 物理表记录
        wo = db.query(WorkOrder).filter(WorkOrder.id == sug_pro.converted_doc_id).first()
        assert wo is not None
        assert wo.plan_qty == 5.0
        assert wo.job_no == "T26088"
        assert wo.status == "PENDING"

        assert sug_pur.status == "CONVERTED"
        assert sug_pur.converted_to == "PR"
        assert sug_pur.converted_doc_no.startswith("PR-")

        # 重复转化应安全跳过
        res_repeat = mrp_service.convert_suggestions(db, cvt_req)
        assert res_repeat.items[0].status == "SKIPPED"
        assert res_repeat.items[1].status == "SKIPPED"

    finally:
        db.close()


def test_mrp_api_endpoints(client, admin_headers):
    """测试 MRP Web API 端点调用链路"""
    # 1. 获取下一个建议批次号
    resp = client.get("/api/v1/mrp/runs/next-no", headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["code"] == 0
    assert data["data"]["next_run_no"].startswith("MRP-")

    # 2. 分页查询历史批次
    resp_list = client.get("/api/v1/mrp/runs?page=1&size=5", headers=admin_headers)
    assert resp_list.status_code == 200
    assert resp_list.json()["code"] == 0
    assert "items" in resp_list.json()["data"]


