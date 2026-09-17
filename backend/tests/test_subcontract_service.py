import datetime
import uuid

import pytest
from fastapi.testclient import TestClient

from app.core.database import SessionLocal
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import ItemRevision, Material
from app.models.partner import Supplier, Warehouse
from app.models.plan import MrpRun, MrpSuggestion
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.user import User
from app.schemas.subcontract import (
    MrpSubConvertToOrderRequest,
    SubcontractComponentCreate,
    SubcontractInspectItem,
    SubcontractInspectRequest,
    SubcontractIssueItem,
    SubcontractIssueRequest,
    SubcontractLineCreate,
    SubcontractOrderCreate,
)
from app.services.subcontract_service import subcontract_service
from main import app


def _get_test_user(db):
    user = db.query(User).filter(User.is_deleted.is_(False)).first()
    if not user:
        user = User(
            username="test_subcontract_admin",
            name="外协管理员",
            email="subcontract@example.com",
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


def _create_supplier(db, name_prefix="SUB-SUP"):
    code = f"{name_prefix}-{uuid.uuid4().hex[:6].upper()}"
    sup = Supplier(
        supplier_code=code,
        supplier_name=f"测试外协厂-{code}",
        contact_person="李工",
        contact_phone="13900002222",
        status=1,
    )
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup


def _get_or_create_warehouse(db):
    wh = db.query(Warehouse).filter(Warehouse.is_deleted.is_(False)).first()
    if not wh:
        wh = Warehouse(
            warehouse_code=f"WH-TEST-{uuid.uuid4().hex[:4].upper()}",
            warehouse_name="测试委外发料与接收主库",
            status=1,
        )
        db.add(wh)
        db.commit()
        db.refresh(wh)
    return wh


def _get_or_create_mrp_run(db):
    run = db.query(MrpRun).filter(MrpRun.is_deleted.is_(False)).first()
    if not run:
        run = MrpRun(
            run_no=f"MRP-RUN-{uuid.uuid4().hex[:6].upper()}",
            as_of_date=datetime.date.today(),
            status="SUCCESS",
        )
        db.add(run)
        db.commit()
        db.refresh(run)
    return run


def _create_material(db, code, name, category="LJ", initial_stock=0.0):
    mat = db.query(Material).filter(Material.code == code).first()
    if not mat:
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
            stock_qty=initial_stock,
            purch_lead_time_days=5,
            prod_lead_time_days=3,
        )
        db.add(rev)
        db.flush()
        mat.current_revision_id = rev.id
        db.commit()
        db.refresh(mat)
    else:
        if mat.current_revision:
            mat.current_revision.stock_qty = initial_stock
            db.commit()
    return mat


# ==================== 1. 外协订单创建与审批测试 ====================

def test_subcontract_order_create_and_approve():
    """测试外协订单草案创建、总金额与税额计算、审批流转"""
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)

        # 零件物料与毛坯物料 (按公司主数据规范: 零件 T26012-JT75.1-1, 毛坯 T26012-JT75.1-1M)
        uid = uuid.uuid4().hex[:4]
        part_code = f"T26012-JT75.1-{uid}"
        blank_code = f"{part_code}M"

        part_mat = _create_material(db, part_code, "高压柱塞")
        blank_mat = _create_material(db, blank_code, "高压柱塞毛坯", initial_stock=50.0)

        order_in = SubcontractOrderCreate(
            title="T26012 柱塞外协高精度磨削与调质",
            supplier_id=sup.id,
            currency="CNY",
            order_date=datetime.date.today(),
            source_type="MANUAL",
            notes="加工公差 +/- 0.005mm，表面粗糙度 Ra0.4",
            lines=[
                SubcontractLineCreate(
                    target_material_id=part_mat.id,
                    job_no="T26012",
                    plan_qty=20.0,
                    unit="件",
                    unit_processing_fee=85.0,
                    tax_rate=0.13,
                    need_date=datetime.date.today() + datetime.timedelta(days=7),
                    process_requirement="调质 HB240-280 + 外圆精磨",
                    components=[
                        SubcontractComponentCreate(
                            material_id=blank_mat.id,
                            required_qty=20.0,
                            job_no="T26012",
                            unit="件",
                            notes="配套锻件毛坯",
                        )
                    ],
                )
            ],
        )

        order = subcontract_service.create_order(db, order_in, current_user=user)
        assert order.id is not None
        assert order.order_no.startswith("SCO-")
        assert order.status == "DRAFT"
        assert order.total_processing_fee == 1700.0  # 20 * 85
        assert order.total_tax_amount == 221.0  # 1700 * 0.13
        assert len(order.lines) == 1
        assert len(order.lines[0].components) == 1
        assert order.lines[0].target_material_code == part_code
        assert order.lines[0].components[0].material_code == blank_code

        # 审批订单
        approved_order = subcontract_service.approve_order(db, order.id, current_user=user)
        assert approved_order.status == "APPROVED"
        assert approved_order.approved_at is not None
    finally:
        db.close()


# ==================== 2. 委外毛坯发料调拨与凭证测试 (OUT_SUBCONTRACT) ====================

def test_subcontract_issue_and_stock_movement():
    """测试委外发料触发 StockMovement (OUT_SUBCONTRACT) 扣减毛坯库存与超额拦截"""
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)
        wh = _get_or_create_warehouse(db)

        uid = uuid.uuid4().hex[:4]
        part_code = f"T26013-JT75.1-{uid}"
        blank_code = f"{part_code}M"

        part_mat = _create_material(db, part_code, "泵体法兰")
        blank_mat = _create_material(db, blank_code, "泵体法兰锻件", initial_stock=100.0)

        order_in = SubcontractOrderCreate(
            title="T26013 泵体法兰数控加工委外",
            supplier_id=sup.id,
            currency="CNY",
            lines=[
                SubcontractLineCreate(
                    target_material_id=part_mat.id,
                    job_no="T26013",
                    plan_qty=10.0,
                    unit="件",
                    unit_processing_fee=120.0,
                    tax_rate=0.13,
                    need_date=datetime.date.today() + datetime.timedelta(days=5),
                    components=[
                        SubcontractComponentCreate(
                            material_id=blank_mat.id,
                            required_qty=10.0,
                            job_no="T26013",
                            unit="件",
                        )
                    ],
                )
            ],
        )
        order = subcontract_service.create_order(db, order_in, current_user=user)
        subcontract_service.approve_order(db, order.id, current_user=user)

        comp = order.lines[0].components[0]

        # 1. 尝试超额发料拦截 (定额 10，拟发 15)
        with pytest.raises(ERPBusinessError) as exc_info:
            subcontract_service.issue_components(
                db,
                SubcontractIssueRequest(
                    order_id=order.id,
                    items=[
                        SubcontractIssueItem(
                            component_id=comp.id,
                            issue_qty=15.0,
                            warehouse_id=wh.id,
                        )
                    ],
                ),
                current_user=user,
            )
        assert exc_info.value.code == ERPErrorCode.SUBCONTRACT_ISSUE_EXCEEDED

        # 2. 正式发料 10 件
        before_stock = float(blank_mat.current_revision.stock_qty)
        order_issued = subcontract_service.issue_components(
            db,
            SubcontractIssueRequest(
                order_id=order.id,
                items=[
                    SubcontractIssueItem(
                        component_id=comp.id,
                        issue_qty=10.0,
                        warehouse_id=wh.id,
                        notes="发车间A区",
                    )
                ],
            ),
            current_user=user,
        )

        assert order_issued.status == "ISSUED"
        db.refresh(blank_mat.current_revision)
        after_stock = float(blank_mat.current_revision.stock_qty)
        assert after_stock == before_stock - 10.0

        # 校验生成的库存凭证
        mov = (
            db.query(StockMovement)
            .filter(
                StockMovement.source_doc_no == order.order_no,
                StockMovement.movement_type == StockMovementType.OUT_SUBCONTRACT.value,
            )
            .first()
        )
        assert mov is not None
        assert mov.quantity == -10.0
        assert "T26013" in mov.notes
    finally:
        db.close()


# ==================== 3. 外协回厂质检入库与凭证测试 (IN_SUBCONTRACT) ====================

def test_subcontract_inspect_and_stock_movement():
    """测试回厂质检合格/让步接收入库触发 StockMovement (IN_SUBCONTRACT) 增加成品库存与超额拦截"""
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)
        wh = _get_or_create_warehouse(db)

        uid = uuid.uuid4().hex[:4]
        part_code = f"T26014-JT75.1-{uid}"
        blank_code = f"{part_code}M"

        part_mat = _create_material(db, part_code, "阀体总成", initial_stock=0.0)
        blank_mat = _create_material(db, blank_code, "阀体毛坯", initial_stock=50.0)

        order_in = SubcontractOrderCreate(
            title="T26014 阀体深孔钻与珩磨委外",
            supplier_id=sup.id,
            currency="CNY",
            lines=[
                SubcontractLineCreate(
                    target_material_id=part_mat.id,
                    job_no="T26014",
                    plan_qty=10.0,
                    unit="件",
                    unit_processing_fee=200.0,
                    tax_rate=0.13,
                    need_date=datetime.date.today() + datetime.timedelta(days=5),
                    components=[
                        SubcontractComponentCreate(
                            material_id=blank_mat.id,
                            required_qty=10.0,
                            job_no="T26014",
                            unit="件",
                        )
                    ],
                )
            ],
        )
        order = subcontract_service.create_order(db, order_in, current_user=user)
        subcontract_service.approve_order(db, order.id, current_user=user)
        line = order.lines[0]

        # 先发料
        subcontract_service.issue_components(
            db,
            SubcontractIssueRequest(
                order_id=order.id,
                items=[
                    SubcontractIssueItem(
                        component_id=line.components[0].id,
                        issue_qty=10.0,
                        warehouse_id=wh.id,
                    )
                ],
            ),
            current_user=user,
        )

        # 1. 尝试超额报检入库拦截 (计划 10 件，拟入库 12 件)
        with pytest.raises(ERPBusinessError) as exc_info:
            subcontract_service.inspect_and_receive(
                db,
                SubcontractInspectRequest(
                    order_id=order.id,
                    items=[
                        SubcontractInspectItem(
                            line_id=line.id,
                            inspect_qty=12.0,
                            qualified_qty=12.0,
                            concession_qty=0.0,
                            rejected_qty=0.0,
                            warehouse_id=wh.id,
                        )
                    ],
                ),
                current_user=user,
            )
        assert exc_info.value.code == ERPErrorCode.SUBCONTRACT_INSPECT_EXCEEDED

        # 2. 第一批回厂质检：报检 6 件，合格 5 件，让步接收 1 件 (入库计 6 件)
        order_part = subcontract_service.inspect_and_receive(
            db,
            SubcontractInspectRequest(
                order_id=order.id,
                items=[
                    SubcontractInspectItem(
                        line_id=line.id,
                        inspect_qty=6.0,
                        qualified_qty=5.0,
                        concession_qty=1.0,
                        rejected_qty=0.0,
                        warehouse_id=wh.id,
                        defect_desc="1件表面轻微划痕，让步接收",
                    )
                ],
            ),
            current_user=user,
        )
        assert order_part.status == "PARTIALLY_RECEIVED"
        db.refresh(part_mat.current_revision)
        assert float(part_mat.current_revision.stock_qty) == 6.0

        # 3. 第二批回厂质检：报检 4 件，合格 4 件 (全部收齐，入库计 10 件)
        order_completed = subcontract_service.inspect_and_receive(
            db,
            SubcontractInspectRequest(
                order_id=order.id,
                items=[
                    SubcontractInspectItem(
                        line_id=line.id,
                        inspect_qty=4.0,
                        qualified_qty=4.0,
                        concession_qty=0.0,
                        rejected_qty=0.0,
                        warehouse_id=wh.id,
                    )
                ],
            ),
            current_user=user,
        )
        assert order_completed.status == "COMPLETED"
        db.refresh(part_mat.current_revision)
        assert float(part_mat.current_revision.stock_qty) == 10.0

        # 验证生成的 IN_SUBCONTRACT 库存入库凭证
        movs = (
            db.query(StockMovement)
            .filter(
                StockMovement.source_doc_no == order.order_no,
                StockMovement.movement_type == StockMovementType.IN_SUBCONTRACT.value,
            )
            .all()
        )
        assert len(movs) == 2
        assert sum(m.quantity for m in movs) == 10.0
    finally:
        db.close()


# ==================== 4. MRP SUB 建议一键转外协单测试 ====================

def test_mrp_sub_convert_to_order():
    """测试 MRP 运算产生的委外加工建议 (SUB) 一键转委外订单并自动带出毛坯"""
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)
        run = _get_or_create_mrp_run(db)

        uid = uuid.uuid4().hex[:4]
        part_code = f"T26015-JT75.1-{uid}"
        blank_code = f"{part_code}M"

        part_mat = _create_material(db, part_code, "齿轮轴")
        blank_mat = _create_material(db, blank_code, "齿轮轴毛坯锻件", initial_stock=30.0)

        # 模拟生成一条 MRP 委外建议
        sug = MrpSuggestion(
            run_id=run.id,
            suggest_no=f"SUG-{uuid.uuid4().hex[:6].upper()}",
            suggest_type="SUB",
            material_id=part_mat.id,
            material_code=part_mat.code,
            material_name=part_mat.name,
            job_no="T26015",
            suggest_qty=15.0,
            start_date=datetime.date.today(),
            need_date=datetime.date.today() + datetime.timedelta(days=10),
            status="PENDING",
        )
        db.add(sug)
        db.commit()
        db.refresh(sug)

        # 一键转化
        req = MrpSubConvertToOrderRequest(
            mrp_suggestion_ids=[sug.id],
            supplier_id=sup.id,
            title="MRP自动转委外: 齿轮轴精密滚齿",
        )
        order = subcontract_service.convert_from_mrp_suggestions(db, req, current_user=user)

        assert order.status == "APPROVED"
        assert order.source_type == "MRP"
        assert len(order.lines) == 1
        assert order.lines[0].plan_qty == 15.0
        assert order.lines[0].job_no == "T26015"
        # 验证自动带出毛坯
        assert len(order.lines[0].components) == 1
        assert order.lines[0].components[0].material_id == blank_mat.id

        # 验证 MRP 建议已被反写状态
        db.refresh(sug)
        assert sug.status == "CONVERTED"
        assert sug.converted_to == "SUB_ORDER"
        assert sug.converted_doc_id == order.id
        assert sug.converted_doc_no == order.order_no
    finally:
        db.close()


# ==================== 5. 加工费对账台账结算测试 ====================

def test_subcontract_settlement_summary():
    """测试外协加工费按实收良品合格对账核算"""
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)
        wh = _get_or_create_warehouse(db)

        uid = uuid.uuid4().hex[:4]
        part_code = f"T26016-JT75.1-{uid}"
        part_mat = _create_material(db, part_code, "端盖")

        order_in = SubcontractOrderCreate(
            title="T26016 端盖钻孔",
            supplier_id=sup.id,
            lines=[
                SubcontractLineCreate(
                    target_material_id=part_mat.id,
                    job_no="T26016",
                    plan_qty=100.0,
                    unit_processing_fee=10.0,
                    tax_rate=0.13,
                    need_date=datetime.date.today(),
                )
            ],
        )
        order = subcontract_service.create_order(db, order_in, current_user=user)
        subcontract_service.approve_order(db, order.id, current_user=user)

        # 实收入库 40 件
        subcontract_service.inspect_and_receive(
            db,
            SubcontractInspectRequest(
                order_id=order.id,
                items=[
                    SubcontractInspectItem(
                        line_id=order.lines[0].id,
                        inspect_qty=40.0,
                        qualified_qty=40.0,
                        concession_qty=0.0,
                        rejected_qty=0.0,
                        warehouse_id=wh.id,
                    )
                ],
            ),
            current_user=user,
        )

        summary = subcontract_service.get_settlement_summary(db, order.id)
        assert summary.total_ordered_fee == 1000.0  # 100 * 10
        assert summary.total_completed_fee == 400.0  # 40 * 10
        assert summary.total_tax_amount == 52.0  # 400 * 0.13
        assert len(summary.lines) == 1
        assert summary.lines[0]["completed_qty"] == 40.0
    finally:
        db.close()


# ==================== 6. FastAPI Web API 综合联调测试 ====================

def test_subcontract_api_endpoints(admin_headers):
    """测试外协委外模块 HTTP API 端点"""
    client = TestClient(app)
    db = SessionLocal()
    try:
        user = _get_test_user(db)
        sup = _create_supplier(db)
        wh = _get_or_create_warehouse(db)

        uid = uuid.uuid4().hex[:4]
        part_code = f"T26017-JT75.1-{uid}"
        blank_code = f"{part_code}M"

        part_mat = _create_material(db, part_code, "传动轴")
        blank_mat = _create_material(db, blank_code, "传动轴毛坯", initial_stock=80.0)

        # 1. 获取下一可用单号
        resp = client.get("/api/v1/subcontract/orders/next-no", headers=admin_headers)
        assert resp.status_code == 200
        res_data = resp.json()
        assert res_data["code"] == 0
        assert "SCO-" in res_data["data"]["next_order_no"]

        # 2. 创建订单 API
        order_payload = {
            "title": "API测试委外订单",
            "supplier_id": sup.id,
            "currency": "CNY",
            "lines": [
                {
                    "target_material_id": part_mat.id,
                    "job_no": "T26017",
                    "plan_qty": 10.0,
                    "unit": "件",
                    "unit_processing_fee": 60.0,
                    "tax_rate": 0.13,
                    "need_date": str(datetime.date.today()),
                    "components": [
                        {
                            "material_id": blank_mat.id,
                            "required_qty": 10.0,
                            "job_no": "T26017",
                            "unit": "件",
                        }
                    ],
                }
            ],
        }
        resp = client.post("/api/v1/subcontract/orders", json=order_payload, headers=admin_headers)
        assert resp.status_code == 200
        created = resp.json()["data"]
        order_id = created["id"]
        assert created["status"] == "DRAFT"

        # 3. 审批订单 API
        resp = client.post(f"/api/v1/subcontract/orders/{order_id}/approve", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "APPROVED"

        # 4. 发料出库 API
        comp_id = created["lines"][0]["components"][0]["id"]
        issue_payload = {
            "order_id": order_id,
            "items": [
                {
                    "component_id": comp_id,
                    "issue_qty": 10.0,
                    "warehouse_id": wh.id,
                    "notes": "API发料",
                }
            ],
        }
        resp = client.post(f"/api/v1/subcontract/orders/{order_id}/issue", json=issue_payload, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "ISSUED"

        # 5. 回厂入库 API
        line_id = created["lines"][0]["id"]
        inspect_payload = {
            "order_id": order_id,
            "items": [
                {
                    "line_id": line_id,
                    "inspect_qty": 10.0,
                    "qualified_qty": 10.0,
                    "concession_qty": 0.0,
                    "rejected_qty": 0.0,
                    "warehouse_id": wh.id,
                }
            ],
        }
        resp = client.post(f"/api/v1/subcontract/orders/{order_id}/inspect", json=inspect_payload, headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["status"] == "COMPLETED"

        # 6. 对账台账 API
        resp = client.get(f"/api/v1/subcontract/orders/{order_id}/settlement", headers=admin_headers)
        assert resp.status_code == 200
        settlement = resp.json()["data"]
        assert settlement["total_completed_fee"] == 600.0  # 10 * 60

        # 7. 列表查询 API
        resp = client.get("/api/v1/subcontract/orders?page=1&size=10", headers=admin_headers)
        assert resp.status_code == 200
        assert resp.json()["data"]["total"] >= 1
    finally:
        db.close()
