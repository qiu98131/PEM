import datetime
import uuid

import pytest

from app.core.database import SessionLocal
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import ItemRevision, Material
from app.models.partner import Supplier
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.user import User
from app.schemas.purchase import (
    PurchaseInvoiceCreate,
    PurchaseOrderApproveRequest,
    PurchaseOrderCreate,
    PurchaseOrderLineCreate,
    PurchaseReceiptCreate,
    PurchaseReceiptLineCreate,
    PurchaseReceiptQcItem,
    PurchaseReceiptQcRequest,
    PurchaseReqConvertToPoRequest,
    PurchaseReqCreate,
    PurchaseReqLineCreate,
    SupplierPriceCreate,
)
from app.services.purchase_service import purchase_service


def _get_test_user(db):
    return db.query(User).filter(User.is_deleted.is_(False)).first()


def _create_supplier(db, name_prefix="SUP"):

    code = f"{name_prefix}-{uuid.uuid4().hex[:6].upper()}"
    sup = Supplier(
        supplier_code=code,
        supplier_name=f"测试供应商-{code}",
        contact_person="张经理",
        contact_phone="13800001111",
        status=1,
    )
    db.add(sup)
    db.commit()
    db.refresh(sup)
    return sup



def _create_material(db, code_prefix="MAT", name="测试外购件", category="WG"):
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
        purch_lead_time_days=5,
        prod_lead_time_days=3,
        moq=1.0,
        lot_increment=1.0,
    )
    db.add(rev)
    db.flush()

    mat.current_revision_id = rev.id
    db.commit()
    db.refresh(mat)
    return mat


# ==================== 1. 请购单基础生命周期测试 ====================

def test_purchase_requisition_flow():
    """测试请购单创建、金额累加、提交与审批状态流转"""
    db = SessionLocal()
    try:
        mat1 = _create_material(db, "VALVE", "高压球阀")
        mat2 = _create_material(db, "GAUGE", "耐震压力表")
        sup = _create_supplier(db)

        req_in = PurchaseReqCreate(
            title="2026年9月第1批生产试制采购申请",
            source_type="MANUAL",
            notes="非标定制项目急需配套物料",
            lines=[
                PurchaseReqLineCreate(
                    material_id=mat1.id,
                    job_no="T26012",
                    qty=5.0,
                    unit="件",
                    estimated_price=200.0,
                    need_date=datetime.date.today() + datetime.timedelta(days=7),
                    suggested_supplier_id=sup.id,
                ),
                PurchaseReqLineCreate(
                    material_id=mat2.id,
                    job_no=None,  # 通用公共件
                    qty=10.0,
                    unit="件",
                    estimated_price=50.0,
                    need_date=datetime.date.today() + datetime.timedelta(days=5),
                    suggested_supplier_id=sup.id,
                ),
            ],
        )

        # 1. 创建请购单
        user = _get_test_user(db)
        u_id = user.id if user else None
        u_name = (user.name or user.username) if user else "研发测试员"
        req = purchase_service.create_requisition(db, req_in, user_id=u_id, user_name=u_name)
        assert req.status == "DRAFT"
        assert req.total_estimated_amount == 1500.0  # 5*200 + 10*50
        assert len(req.lines) == 2
        assert req.lines[0].job_no == "T26012"
        assert req.lines[1].job_no is None

        # 2. 提交审批
        req_sub = purchase_service.submit_requisition(db, req.id)
        assert req_sub.status == "PENDING_APPROVAL"

        # 3. 审批通过
        req_app = purchase_service.approve_requisition(db, req.id, user_id=u_id)
        assert req_app.status == "APPROVED"

    finally:
        db.close()


# ==================== 2. 多请购行按供应商归集生成 PO 测试 ====================

def test_convert_reqs_to_po_grouping():
    """测试多个已审批请购明细行自动按供应商归集合并生成多个采购订单"""
    db = SessionLocal()
    try:
        sup_a = _create_supplier(db, "SUPA")
        sup_b = _create_supplier(db, "SUPB")
        mat_a = _create_material(db, "MATA", "A类外协件")
        mat_b = _create_material(db, "MATB", "B类标准件")

        # 在价格库为 sup_a 设置基准价 120.0
        purchase_service.create_supplier_price(
            db,
            SupplierPriceCreate(
                supplier_id=sup_a.id,
                material_id=mat_a.id,
                unit_price=120.0,
                tax_rate=0.13,
                currency="CNY",
                source="MANUAL",
            ),
        )

        req_in = PurchaseReqCreate(
            title="合批请购",
            lines=[
                PurchaseReqLineCreate(
                    material_id=mat_a.id,
                    job_no="T26012",
                    qty=4.0,
                    estimated_price=120.0,
                    need_date=datetime.date.today() + datetime.timedelta(days=10),
                    suggested_supplier_id=sup_a.id,
                ),
                PurchaseReqLineCreate(
                    material_id=mat_b.id,
                    job_no="P26012",
                    qty=20.0,
                    estimated_price=15.0,
                    need_date=datetime.date.today() + datetime.timedelta(days=12),
                    suggested_supplier_id=sup_b.id,
                ),
            ],
        )
        req = purchase_service.create_requisition(db, req_in)
        purchase_service.submit_requisition(db, req.id)
        purchase_service.approve_requisition(db, req.id)

        line_ids = [line.id for line in req.lines]

        # 转化
        user = _get_test_user(db)
        u_id = user.id if user else None
        u_name = (user.name or user.username) if user else "采购专员"
        pos = purchase_service.convert_reqs_to_po(
            db,
            PurchaseReqConvertToPoRequest(req_line_ids=line_ids),
            user_id=u_id,
            user_name=u_name,
        )

        # 验证生成了 2 张采购订单，分别对应两个供应商
        assert len(pos) == 2
        po_sup_map = {po.supplier_id: po for po in pos}
        assert sup_a.id in po_sup_map
        assert sup_b.id in po_sup_map

        # 验证 sup_a 订单继承了价格库单价 120
        po_a = po_sup_map[sup_a.id]
        assert po_a.lines[0].unit_price == 120.0
        assert po_a.lines[0].job_no == "T26012"
        assert not po_a.price_over_limit  # 未超限

        # 验证请购单已被全部转化，状态自动转为 CLOSED
        db.refresh(req)
        assert req.status == "CLOSED"

    finally:
        db.close()


# ==================== 3. 价格超限 5% 会签硬卡控测试 (ADR-005) ====================

def test_price_over_limit_approval_block():
    """测试采购价格超限 5% 会签拦截 (ADR-005) 与成交价自动回填价格库"""
    db = SessionLocal()
    try:
        sup = _create_supplier(db)
        mat = _create_material(db)

        # 1. 建立价格库基准价 100 元
        purchase_service.create_supplier_price(
            db,
            SupplierPriceCreate(
                supplier_id=sup.id,
                material_id=mat.id,
                unit_price=100.0,
                tax_rate=0.13,
                currency="CNY",
                source="CONTRACT",
            ),
        )

        # 2. 正常价格下单: 104 元 (<= 100 * 1.05)，不触发超限
        po_ok = purchase_service.create_purchase_order(
            db,
            PurchaseOrderCreate(
                title="正常价格采购单",
                supplier_id=sup.id,
                lines=[
                    PurchaseOrderLineCreate(
                        material_id=mat.id,
                        qty=10.0,
                        unit_price=104.0,
                        tax_rate=0.13,
                        need_date=datetime.date.today(),
                    )
                ],
            ),
        )
        assert not po_ok.price_over_limit
        # 直接审批通过
        approved_po = purchase_service.approve_purchase_order(
            db, po_ok.id, PurchaseOrderApproveRequest(approve_over_limit=False)
        )
        assert approved_po.status == "IN_TRANSIT"

        # 3. 超限价格下单: 110 元 (> 100 * 1.05)，标记超限
        po_over = purchase_service.create_purchase_order(
            db,
            PurchaseOrderCreate(
                title="高价异常采购单",
                supplier_id=sup.id,
                lines=[
                    PurchaseOrderLineCreate(
                        material_id=mat.id,
                        qty=10.0,
                        unit_price=110.0,
                        tax_rate=0.13,
                        need_date=datetime.date.today(),
                    )
                ],
            ),
        )
        assert po_over.price_over_limit

        # 4. 未勾选超限确认进行审批 -> 必须被硬拦截并抛出 30302
        with pytest.raises(ERPBusinessError) as exc_info:
            purchase_service.approve_purchase_order(
                db, po_over.id, PurchaseOrderApproveRequest(approve_over_limit=False)
            )
        assert exc_info.value.code == ERPErrorCode.PRICE_OVER_LIMIT_NEEDS_APPROVAL

        # 5. 勾选超限确认通过审批，并回填最新成交价
        po_over_app = purchase_service.approve_purchase_order(
            db,
            po_over.id,
            PurchaseOrderApproveRequest(
                approve_over_limit=True, update_benchmark_price=True
            ),
        )
        assert po_over_app.status == "IN_TRANSIT"

        # 验证价格库基准价被更新为 110 元
        new_bench = purchase_service.get_benchmark_price(db, sup.id, mat.id)
        assert new_bench == 110.0

    finally:
        db.close()


# ==================== 4. 0% 超收硬拦截测试 (Table 18 架构红线) ====================

def test_over_receipt_blocked():
    """测试到货量超过采购订单未收敞口数量时，0% 容差硬卡控 (Table 18 架构红线)"""
    db = SessionLocal()
    try:
        sup = _create_supplier(db)
        mat = _create_material(db)

        po = purchase_service.create_purchase_order(
            db,
            PurchaseOrderCreate(
                title="严格控量采购单",
                supplier_id=sup.id,
                lines=[
                    PurchaseOrderLineCreate(
                        material_id=mat.id,
                        qty=10.0,
                        unit_price=50.0,
                        tax_rate=0.13,
                        need_date=datetime.date.today(),
                    )
                ],
            ),
        )
        # 批准入途
        purchase_service.approve_purchase_order(
            db, po.id, PurchaseOrderApproveRequest(approve_over_limit=True)
        )
        po_line_id = po.lines[0].id

        # 1. 尝试超收登记: 实际送来 11 件 (> open_qty 10.0)
        with pytest.raises(ERPBusinessError) as exc_info:
            purchase_service.create_receipt(
                db,
                PurchaseReceiptCreate(
                    po_id=po.id,
                    delivery_note_no="DN-EXCEED-001",
                    lines=[
                        PurchaseReceiptLineCreate(
                            po_line_id=po_line_id,
                            arrival_qty=11.0,
                        )
                    ],
                ),
            )
        # 验证抛出 30301 OVER_RECEIPT_BLOCKED
        assert exc_info.value.code == ERPErrorCode.OVER_RECEIPT_BLOCKED

        # 2. 合法登记: 正好 10 件
        receipt = purchase_service.create_receipt(
            db,
            PurchaseReceiptCreate(
                po_id=po.id,
                delivery_note_no="DN-OK-001",
                lines=[
                    PurchaseReceiptLineCreate(
                        po_line_id=po_line_id,
                        arrival_qty=10.0,
                    )
                ],
            ),
        )
        assert receipt.status == "PENDING_INSPECTION"
        assert receipt.lines[0].arrival_qty == 10.0

    finally:
        db.close()


# ==================== 5. IQC 质检与凭证驱动入库 (ADR-001) ====================

def test_iqc_inspection_and_stock_movement_posting():
    """测试 IQC 质检守恒、驱动 StockMovement 凭证入库 (ADR-001) 及 PO 状态联动刷新"""
    db = SessionLocal()
    try:
        sup = _create_supplier(db)
        mat = _create_material(db)

        po = purchase_service.create_purchase_order(
            db,
            PurchaseOrderCreate(
                title="IQC质检测试单",
                supplier_id=sup.id,
                lines=[
                    PurchaseOrderLineCreate(
                        material_id=mat.id,
                        job_no="T26012",
                        qty=10.0,
                        unit_price=80.0,
                        tax_rate=0.13,
                        need_date=datetime.date.today(),
                    )
                ],
            ),
        )
        purchase_service.approve_purchase_order(
            db, po.id, PurchaseOrderApproveRequest(approve_over_limit=True)
        )
        po_line = po.lines[0]

        # 第一批到货 6 件
        receipt = purchase_service.create_receipt(
            db,
            PurchaseReceiptCreate(
                po_id=po.id,
                delivery_note_no="DN-BATCH-01",
                lines=[PurchaseReceiptLineCreate(po_line_id=po_line.id, arrival_qty=6.0)],
            ),
        )
        rec_line = receipt.lines[0]

        # 1. 质检数量不守恒测试 (4 + 1 != 6)
        with pytest.raises(ERPBusinessError):
            purchase_service.execute_qc_and_post_stock(
                db,
                receipt.id,
                PurchaseReceiptQcRequest(
                    items=[
                        PurchaseReceiptQcItem(
                            receipt_line_id=rec_line.id,
                            accepted_qty=4.0,
                            concession_qty=1.0,  # 合计 5 != 6
                        )
                    ]
                ),
            )

        user = _get_test_user(db)
        u_id = user.id if user else None
        u_name = (user.name or user.username) if user else "IQC质检员"
        posted_rec = purchase_service.execute_qc_and_post_stock(
            db,
            receipt.id,
            PurchaseReceiptQcRequest(
                items=[
                    PurchaseReceiptQcItem(
                        receipt_line_id=rec_line.id,
                        accepted_qty=4.0,
                        concession_qty=1.0,
                        scrap_qty=1.0,
                        returned_qty=0.0,
                        qc_notes="1件螺纹轻微磕碰但经工艺评审允许让步接收",
                    )
                ]
            ),
            user_id=u_id,
            user_name=u_name,
        )
        assert posted_rec.status == "POSTED"
        assert posted_rec.lines[0].qc_status == "CONCESSION"

        # 验证生成了出入库凭证 StockMovement
        mov_id = posted_rec.lines[0].stock_movement_id
        assert mov_id is not None
        mov = db.query(StockMovement).filter(StockMovement.id == mov_id).first()
        assert mov is not None
        assert mov.movement_type == StockMovementType.IN_PURCHASE.value
        assert mov.quantity == 5.0  # 4 + 1
        assert "T26012" in mov.notes

        # 验证采购订单状态变为部分收货 PARTIALLY_RECEIVED
        db.refresh(po)
        db.refresh(po_line)
        assert po.status == "PARTIALLY_RECEIVED"
        assert po_line.received_qty == 5.0
        assert po_line.open_qty == 5.0  # 10 - 5

        # 3. 第二批到货剩余 5 件并全部合格入库
        receipt2 = purchase_service.create_receipt(
            db,
            PurchaseReceiptCreate(
                po_id=po.id,
                delivery_note_no="DN-BATCH-02",
                lines=[PurchaseReceiptLineCreate(po_line_id=po_line.id, arrival_qty=5.0)],
            ),
        )
        purchase_service.execute_qc_and_post_stock(
            db,
            receipt2.id,
            PurchaseReceiptQcRequest(
                items=[
                    PurchaseReceiptQcItem(
                        receipt_line_id=receipt2.lines[0].id,
                        accepted_qty=5.0,
                    )
                ]
            ),
        )

        # 验证 PO 全收完，状态转为 RECEIVED
        db.refresh(po)
        db.refresh(po_line)
        assert po_line.open_qty == 0.0
        assert po_line.received_qty == 10.0
        assert po.status == "RECEIVED"

    finally:
        db.close()


# ==================== 6. 采购发票与付款台账测试 ====================

def test_purchase_invoice_and_payment():
    """测试发票登记、分批付款核销及付款超限校验"""
    db = SessionLocal()
    try:
        sup = _create_supplier(db)
        inv_no = f"FP-{uuid.uuid4().hex[:8].upper()}"

        # 1. 登记采购发票 1000 元
        inv = purchase_service.create_invoice(
            db,
            PurchaseInvoiceCreate(
                invoice_no=inv_no,
                supplier_id=sup.id,
                invoice_amount=1000.0,
                tax_amount=115.04,
                invoice_date=datetime.date.today(),
            ),
        )
        assert inv.status == "REGISTERED"
        assert inv.paid_amount == 0.0

        # 2. 第一笔付款 400 元
        inv = purchase_service.pay_invoice(db, inv.id, pay_amount=400.0, notes="付首期40%")
        assert inv.status == "PARTIALLY_PAID"
        assert inv.paid_amount == 400.0

        # 3. 尝试超额付款: 再付 700 元 (400 + 700 = 1100 > 1000)
        with pytest.raises(ERPBusinessError):
            purchase_service.pay_invoice(db, inv.id, pay_amount=700.0)

        # 4. 付清尾款 600 元
        inv = purchase_service.pay_invoice(db, inv.id, pay_amount=600.0, notes="结清全款")
        assert inv.status == "PAID"
        assert inv.paid_amount == 1000.0

    finally:
        db.close()


# ==================== 7. API 端点测试 ====================

def test_purchase_api_endpoints(client, admin_headers):
    """测试采购模块各子 API 端点基础响应"""
    # 1. 测试单据号自增生成接口
    res_pr = client.get("/api/v1/purchase/requisitions/next-no", headers=admin_headers)
    assert res_pr.status_code == 200
    assert "next_pr_no" in res_pr.json()["data"]

    res_po = client.get("/api/v1/purchase/orders/next-no", headers=admin_headers)
    assert res_po.status_code == 200
    assert "next_po_no" in res_po.json()["data"]

    res_rec = client.get("/api/v1/purchase/receipts/next-no", headers=admin_headers)
    assert res_rec.status_code == 200
    assert "next_receipt_no" in res_rec.json()["data"]

    res_inv = client.get("/api/v1/purchase/invoices/next-no", headers=admin_headers)
    assert res_inv.status_code == 200
    assert "next_invoice_no" in res_inv.json()["data"]

    # 2. 测试列表查询分页接口
    res_list_pr = client.get("/api/v1/purchase/requisitions", headers=admin_headers)
    assert res_list_pr.status_code == 200
    assert "items" in res_list_pr.json()["data"]

    res_list_po = client.get("/api/v1/purchase/orders", headers=admin_headers)
    assert res_list_po.status_code == 200
    assert "items" in res_list_po.json()["data"]

    res_list_prices = client.get("/api/v1/purchase/prices", headers=admin_headers)
    assert res_list_prices.status_code == 200
    assert "items" in res_list_prices.json()["data"]

