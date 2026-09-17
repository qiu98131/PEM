import uuid
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import Material
from app.models.partner import Supplier
from app.models.plan import MrpSuggestion
from app.models.purchase import (
    PurchaseInvoice,
    PurchaseOrder,
    PurchaseOrderLine,
    PurchaseReceipt,
    PurchaseReceiptLine,
    PurchaseRequisition,
    PurchaseRequisitionLine,
)
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.supplier_price import SupplierPrice
from app.schemas.purchase import (
    PurchaseInvoiceCreate,
    PurchaseOrderApproveRequest,
    PurchaseOrderCreate,
    PurchaseReceiptCreate,
    PurchaseReceiptQcRequest,
    PurchaseReqConvertToPoRequest,
    PurchaseReqCreate,
    SupplierPriceCreate,
)


class PurchaseService:
    """
    多级采购与供应链协同领域服务 (ERP-MM-PUR)
    对标 SAP MM 体系：
    1. 请购单 (PR) 创建、审批与 MRP 建议承接
    2. 多 PR 合并按供应商归集生成 PO 草案
    3. 供应商报价价格库基准价自动比对与超限 5% 会签拦截 (ADR-005)
    4. 到货登记与 0% 超收容差硬卡控 (Table 18 架构红线)
    5. IQC 质检与凭证驱动入库 (ADR-001 架构红线，驱动 StockMovement)
    6. 采购对账与发票付款台账登记
    """

    # ==================== 1. 单据编号生成器 ====================

    @staticmethod
    def generate_pr_no(db: Session) -> str:
        """生成采购请购单号，如 PR-20260917-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"PR-{today_str}-"
        count = db.query(PurchaseRequisition).filter(PurchaseRequisition.req_no.like(f"{prefix}%")).count()
        return f"{prefix}{count + 1:03d}"

    @staticmethod
    def generate_po_no(db: Session) -> str:
        """生成采购订单号，如 PO-20260917-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"PO-{today_str}-"
        count = db.query(PurchaseOrder).filter(PurchaseOrder.po_no.like(f"{prefix}%")).count()
        return f"{prefix}{count + 1:03d}"

    @staticmethod
    def generate_receipt_no(db: Session) -> str:
        """生成收货通知单号，如 REC-20260917-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"REC-{today_str}-"
        count = db.query(PurchaseReceipt).filter(PurchaseReceipt.receipt_no.like(f"{prefix}%")).count()
        return f"{prefix}{count + 1:03d}"

    @staticmethod
    def generate_invoice_no(db: Session) -> str:
        """生成发票登记流水号，如 INV-20260917-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"INV-{today_str}-"
        count = db.query(PurchaseInvoice).filter(PurchaseInvoice.invoice_no.like(f"{prefix}%")).count()
        return f"{prefix}{count + 1:03d}"

    # ==================== 2. 价格库自动检索与超限判定 ====================

    def get_benchmark_price(self, db: Session, supplier_id: int, material_id: int) -> Optional[float]:
        """获取指定供应商与物料当前生效的基准单价"""
        today = date.today()
        price_record = (
            db.query(SupplierPrice)
            .filter(
                SupplierPrice.supplier_id == supplier_id,
                SupplierPrice.material_id == material_id,
                SupplierPrice.status == "ACTIVE",
                SupplierPrice.is_deleted.is_(False),
            )
            .order_by(SupplierPrice.id.desc())
            .first()
        )
        if price_record:
            if price_record.valid_from and price_record.valid_from > today:
                return None
            if price_record.valid_to and price_record.valid_to < today:
                return None
            return price_record.unit_price
        return None

    def check_price_over_limit(self, db: Session, supplier_id: int, material_id: int, unit_price: float) -> Tuple[bool, Optional[float]]:
        """
        比对价格超限规则 (ADR-005):
        若价格库无基准价，或当前单价高于基准价 5% (price > benchmark * 1.05)，判定为超限
        返回: (is_over_limit, benchmark_price)
        """
        benchmark = self.get_benchmark_price(db, supplier_id, material_id)
        if benchmark is None or benchmark <= 0:
            return True, None
        if unit_price > benchmark * 1.05:
            return True, benchmark
        return False, benchmark

    # ==================== 3. 采购请购单 (PR) 业务逻辑 ====================

    def create_requisition(
        self,
        db: Session,
        data: PurchaseReqCreate,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseRequisition:
        """创建采购请购单 (支持手工新增与 MRP 建议转化)"""
        req_no = self.generate_pr_no(db)
        total_estimated = sum(line.qty * line.estimated_price for line in data.lines)

        req = PurchaseRequisition(
            req_no=req_no,
            title=data.title,
            source_type=data.source_type,
            source_id=data.source_id,
            applicant_id=user_id,
            applicant_name=user_name,
            applied_at=datetime.utcnow(),
            total_estimated_amount=round(total_estimated, 2),
            status="DRAFT",
            notes=data.notes,
        )
        db.add(req)
        db.flush()

        line_no = 1
        for line_in in data.lines:
            mat = db.query(Material).filter(Material.id == line_in.material_id, Material.is_deleted.is_(False)).first()
            if not mat:
                raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"物料不存在: ID {line_in.material_id}")

            req_line = PurchaseRequisitionLine(
                req_id=req.id,
                line_no=line_no,
                material_id=mat.id,
                material_code=mat.code,
                material_name=mat.name,
                job_no=line_in.job_no,
                qty=line_in.qty,
                unit=line_in.unit or mat.unit or "件",
                estimated_price=line_in.estimated_price,
                need_date=line_in.need_date,
                suggested_supplier_id=line_in.suggested_supplier_id,
                status="PENDING",
                notes=line_in.notes,
            )
            db.add(req_line)
            line_no += 1

        # 若来源是 MRP Suggestion，回写建议单据状态
        if data.source_type == "MRP" and data.source_id:
            sug = db.query(MrpSuggestion).filter(MrpSuggestion.id == data.source_id).first()
            if sug and sug.status != "CONVERTED":
                sug.status = "CONVERTED"
                sug.converted_to = "PR"
                sug.converted_doc_id = req.id
                sug.converted_doc_no = req.req_no

        db.commit()
        db.refresh(req)
        return req

    def submit_requisition(self, db: Session, req_id: int) -> PurchaseRequisition:
        """提交请购单进入待审批"""
        req = db.query(PurchaseRequisition).filter(PurchaseRequisition.id == req_id, PurchaseRequisition.is_deleted.is_(False)).first()
        if not req:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"请购单不存在: ID {req_id}")
        if req.status != "DRAFT":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"当前状态 {req.status} 无法提交审批")

        req.status = "PENDING_APPROVAL"
        db.commit()
        db.refresh(req)
        return req

    def approve_requisition(self, db: Session, req_id: int, user_id: Optional[int] = None) -> PurchaseRequisition:
        """审批通过请购单，进入待转订单池"""
        req = db.query(PurchaseRequisition).filter(PurchaseRequisition.id == req_id, PurchaseRequisition.is_deleted.is_(False)).first()
        if not req:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"请购单不存在: ID {req_id}")
        if req.status != "PENDING_APPROVAL":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"当前状态 {req.status} 无法审批通过")

        req.status = "APPROVED"
        db.commit()
        db.refresh(req)
        return req

    def convert_reqs_to_po(
        self,
        db: Session,
        request: PurchaseReqConvertToPoRequest,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> List[PurchaseOrder]:
        """
        核心合并转化算法：
        将多个请购单明细行按供应商自动分组归集，生成一个或多个采购订单草案 (PO)
        """
        lines = (
            db.query(PurchaseRequisitionLine)
            .join(PurchaseRequisition, PurchaseRequisitionLine.req_id == PurchaseRequisition.id)
            .filter(
                PurchaseRequisitionLine.id.in_(request.req_line_ids),
                PurchaseRequisitionLine.status == "PENDING",
                PurchaseRequisitionLine.is_deleted.is_(False),
                PurchaseRequisition.status == "APPROVED",
            )
            .all()
        )
        if not lines:
            raise ERPBusinessError(
                ERPErrorCode.ORDER_STATUS_INVALID, "所选请购明细行均不可用或其请购单未处于已批准状态"
            )

        # 1. 供应商分组映射: supplier_id -> List[PurchaseRequisitionLine]
        supplier_groups: Dict[int, List[PurchaseRequisitionLine]] = {}
        for req_line in lines:
            sup_id = req_line.suggested_supplier_id
            if not sup_id:
                # 尝试从物料主档中获取优选供应商
                mat = db.query(Material).filter(Material.id == req_line.material_id).first()
                if mat and mat.current_revision and mat.current_revision.supplier_id:
                    sup_id = mat.current_revision.supplier_id

            if not sup_id:
                # 寻找系统中任意可用供应商或阻断提示
                fallback_sup = db.query(Supplier).filter(Supplier.status == 1, Supplier.is_deleted.is_(False)).first()
                if fallback_sup:
                    sup_id = fallback_sup.id
                else:
                    raise ERPBusinessError(
                        ERPErrorCode.PARTNER_NOT_FOUND, f"物料 {req_line.material_code} 请购行无指定供应商且全厂无可用供应商主档"
                    )

            supplier_groups.setdefault(sup_id, []).append(req_line)

        created_pos: List[PurchaseOrder] = []
        today = date.today()

        # 2. 为每个供应商分组创建 PO
        for sup_id, group_lines in supplier_groups.items():
            sup = db.query(Supplier).filter(Supplier.id == sup_id).first()
            po_no = self.generate_po_no(db)
            po_title = f"{sup.short_name or sup.supplier_name if sup else '供应商'}采购订单-{po_no}"

            po = PurchaseOrder(
                po_no=po_no,
                title=po_title,
                supplier_id=sup_id,
                total_amount=0.0,
                tax_amount=0.0,
                currency="CNY",
                order_date=today,
                buyer_id=user_id,
                buyer_name=user_name,
                status="DRAFT",
                price_over_limit=False,
                notes=f"由系统请购单合并转化生成，共 {len(group_lines)} 笔明细",
            )
            db.add(po)
            db.flush()

            po_total = 0.0
            po_tax = 0.0
            po_has_over_limit = False
            line_idx = 1

            for req_line in group_lines:
                # 自动检索报价价格库
                unit_price = req_line.estimated_price
                bench_price = self.get_benchmark_price(db, sup_id, req_line.material_id)
                if bench_price is not None and bench_price > 0:
                    unit_price = bench_price

                # 价格超限判定
                is_over, _ = self.check_price_over_limit(db, sup_id, req_line.material_id, unit_price)
                if is_over:
                    po_has_over_limit = True

                tax_rate = 0.13
                line_amt = round(req_line.qty * unit_price, 2)
                line_tax = round(line_amt * (tax_rate / (1 + tax_rate)), 2)

                po_line = PurchaseOrderLine(
                    po_id=po.id,
                    line_no=line_idx,
                    material_id=req_line.material_id,
                    material_code=req_line.material_code,
                    material_name=req_line.material_name,
                    job_no=req_line.job_no,
                    qty=req_line.qty,
                    unit=req_line.unit,
                    unit_price=unit_price,
                    tax_rate=tax_rate,
                    amount=line_amt,
                    open_qty=req_line.qty,
                    received_qty=0.0,
                    need_date=req_line.need_date,
                    req_line_id=req_line.id,
                )
                db.add(po_line)
                db.flush()

                # 回写请购行
                req_line.status = "CONVERTED"
                req_line.converted_po_id = po.id
                req_line.converted_po_line_id = po_line.id

                po_total += line_amt
                po_tax += line_tax
                line_idx += 1

            po.total_amount = round(po_total, 2)
            po.tax_amount = round(po_tax, 2)
            po.price_over_limit = po_has_over_limit
            created_pos.append(po)

        # 3. 检查并关闭已全部转化的请购单
        db.flush()
        req_ids = {line.req_id for line in lines}
        for r_id in req_ids:
            unconverted_count = (
                db.query(PurchaseRequisitionLine)
                .filter(
                    PurchaseRequisitionLine.req_id == r_id,
                    PurchaseRequisitionLine.status == "PENDING",
                    PurchaseRequisitionLine.is_deleted.is_(False),
                )
                .count()
            )
            if unconverted_count == 0:
                req_parent = db.query(PurchaseRequisition).filter(PurchaseRequisition.id == r_id).first()
                if req_parent and req_parent.status == "APPROVED":
                    req_parent.status = "CLOSED"

        db.commit()
        for p in created_pos:
            db.refresh(p)
        return created_pos

    # ==================== 4. 采购订单 (PO) 业务逻辑 ====================

    def create_purchase_order(
        self,
        db: Session,
        data: PurchaseOrderCreate,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseOrder:
        """手动录入创建采购订单 (含价格库比对与超限 5% 会签标记)"""
        sup = db.query(Supplier).filter(Supplier.id == data.supplier_id, Supplier.is_deleted.is_(False)).first()
        if not sup:
            raise ERPBusinessError(ERPErrorCode.PARTNER_NOT_FOUND, f"供应商不存在: ID {data.supplier_id}")

        po_no = self.generate_po_no(db)
        order_date = data.order_date or date.today()

        po = PurchaseOrder(
            po_no=po_no,
            title=data.title,
            supplier_id=sup.id,
            total_amount=0.0,
            tax_amount=0.0,
            currency=data.currency,
            order_date=order_date,
            buyer_id=user_id,
            buyer_name=user_name,
            status="DRAFT",
            price_over_limit=False,
            notes=data.notes,
        )
        db.add(po)
        db.flush()

        po_total = 0.0
        po_tax = 0.0
        has_over_limit = False
        line_idx = 1

        for line_in in data.lines:
            mat = db.query(Material).filter(Material.id == line_in.material_id, Material.is_deleted.is_(False)).first()
            if not mat:
                raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"物料不存在: ID {line_in.material_id}")

            is_over, _ = self.check_price_over_limit(db, sup.id, mat.id, line_in.unit_price)
            if is_over:
                has_over_limit = True

            line_amt = round(line_in.qty * line_in.unit_price, 2)
            line_tax = round(line_amt * (line_in.tax_rate / (1 + line_in.tax_rate)), 2)

            po_line = PurchaseOrderLine(
                po_id=po.id,
                line_no=line_idx,
                material_id=mat.id,
                material_code=mat.code,
                material_name=mat.name,
                job_no=line_in.job_no,
                qty=line_in.qty,
                unit=line_in.unit or mat.unit or "件",
                unit_price=line_in.unit_price,
                tax_rate=line_in.tax_rate,
                amount=line_amt,
                open_qty=line_in.qty,
                received_qty=0.0,
                need_date=line_in.need_date,
                warehouse_id=line_in.warehouse_id,
                req_line_id=line_in.req_line_id,
                notes=line_in.notes,
            )
            db.add(po_line)
            po_total += line_amt
            po_tax += line_tax
            line_idx += 1

        po.total_amount = round(po_total, 2)
        po.tax_amount = round(po_tax, 2)
        po.price_over_limit = has_over_limit

        db.commit()
        db.refresh(po)
        return po

    def approve_purchase_order(
        self,
        db: Session,
        po_id: int,
        req_params: PurchaseOrderApproveRequest,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseOrder:
        """
        审批通过采购订单 (入途生效):
        - 若存在价格超限 5% 且审批人未勾选 approve_over_limit，强行拦截并抛 30302
        - 审核通过后可选择自动回填最新成交价至供应商价格库
        """
        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id, PurchaseOrder.is_deleted.is_(False)).first()
        if not po:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"采购订单不存在: ID {po_id}")
        if po.status not in ("DRAFT", "PENDING_APPROVAL"):
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"当前状态 {po.status} 无法执行审批")

        # 价格超限硬卡控 (ADR-005)
        if po.price_over_limit and not req_params.approve_over_limit:
            raise ERPBusinessError(
                ERPErrorCode.PRICE_OVER_LIMIT_NEEDS_APPROVAL,
                "采购订单包含高于基准价5%或无报价物料，必须确认价格超限会签节点方可批准！",
            )

        po.status = "IN_TRANSIT"
        po.approved_at = datetime.utcnow()

        # 自动回填成交价至价格库
        if req_params.update_benchmark_price:
            today = date.today()
            for line in po.lines:
                price_rec = (
                    db.query(SupplierPrice)
                    .filter(
                        SupplierPrice.supplier_id == po.supplier_id,
                        SupplierPrice.material_id == line.material_id,
                        SupplierPrice.status == "ACTIVE",
                        SupplierPrice.is_deleted.is_(False),
                    )
                    .first()
                )
                if price_rec:
                    price_rec.unit_price = line.unit_price
                    price_rec.tax_rate = line.tax_rate
                    price_rec.source = "HISTORICAL"
                else:
                    new_price = SupplierPrice(
                        supplier_id=po.supplier_id,
                        material_id=line.material_id,
                        unit_price=line.unit_price,
                        tax_rate=line.tax_rate,
                        currency=po.currency,
                        valid_from=today,
                        source="HISTORICAL",
                        status="ACTIVE",
                        notes=f"由采购订单 {po.po_no} 成交自动回填",
                    )
                    db.add(new_price)

        db.commit()
        db.refresh(po)
        return po

    # ==================== 5. 收货通知与 0% 超收硬拦截 ====================

    def create_receipt(
        self,
        db: Session,
        data: PurchaseReceiptCreate,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseReceipt:
        """
        创建收货通知单：
        - 严格执行【0% 超收硬拦截】(Table 18 架构红线)
        - 到货数量 > 未收敞口量 (arrival_qty > open_qty) 直接阻断并抛 30301
        """
        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == data.po_id, PurchaseOrder.is_deleted.is_(False)).first()
        if not po:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"采购订单不存在: ID {data.po_id}")
        if po.status not in ("APPROVED", "IN_TRANSIT", "PARTIALLY_RECEIVED"):
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"采购订单当前处于 {po.status} 状态，无法登记收货")

        receipt_no = self.generate_receipt_no(db)
        received_date = data.received_date or date.today()

        receipt = PurchaseReceipt(
            receipt_no=receipt_no,
            po_id=po.id,
            supplier_id=po.supplier_id,
            delivery_note_no=data.delivery_note_no,
            received_date=received_date,
            receiver_id=user_id,
            receiver_name=user_name,
            status="PENDING_INSPECTION",
            notes=data.notes,
        )
        db.add(receipt)
        db.flush()

        for line_in in data.lines:
            po_line = db.query(PurchaseOrderLine).filter(PurchaseOrderLine.id == line_in.po_line_id, PurchaseOrderLine.po_id == po.id).first()
            if not po_line:
                raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"采购订单明细行不存在: ID {line_in.po_line_id}")

            # 0% 超收容差硬拦截 (Table 18 架构红线)
            if line_in.arrival_qty > po_line.open_qty:
                raise ERPBusinessError(
                    ERPErrorCode.OVER_RECEIPT_BLOCKED,
                    f"物料 [{po_line.material_code}] 到货数量 ({line_in.arrival_qty}) 超过采购订单未收敞口数量 ({po_line.open_qty})，超收容差为0%，系统严禁无审批超收！",
                )

            rec_line = PurchaseReceiptLine(
                receipt_id=receipt.id,
                po_line_id=po_line.id,
                material_id=po_line.material_id,
                material_code=po_line.material_code,
                material_name=po_line.material_name,
                job_no=po_line.job_no,
                arrival_qty=line_in.arrival_qty,
                accepted_qty=0.0,
                concession_qty=0.0,
                scrap_qty=0.0,
                returned_qty=0.0,
                qc_status="PENDING",
            )
            db.add(rec_line)

        db.commit()
        db.refresh(receipt)
        return receipt

    # ==================== 6. IQC 质检与凭证驱动入库 ====================

    def execute_qc_and_post_stock(
        self,
        db: Session,
        receipt_id: int,
        qc_data: PurchaseReceiptQcRequest,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseReceipt:
        """
        IQC 质检处置与凭证驱动入库：
        1. 校验质检数量守恒 (合格 + 让步 + 报废 + 退货 == 到货量)
        2. 合格量 + 让步接收量 唯一通过 StockMovement 凭证过账入库 (ADR-001)
        3. 自动继承非标作业号 job_no
        4. 扣减采购订单明细 open_qty，更新已收量
        5. 联动刷新采购订单状态为 PARTIALLY_RECEIVED 或 RECEIVED
        """
        receipt = db.query(PurchaseReceipt).filter(PurchaseReceipt.id == receipt_id, PurchaseReceipt.is_deleted.is_(False)).first()
        if not receipt:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"收货单不存在: ID {receipt_id}")
        if receipt.status == "POSTED":
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, "该收货单此前已质检过账，禁止重复过账")

        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == receipt.po_id).first()
        now = datetime.utcnow()
        today_str = date.today().strftime("%Y%m%d")

        for qc_item in qc_data.items:
            rec_line = (
                db.query(PurchaseReceiptLine)
                .filter(PurchaseReceiptLine.id == qc_item.receipt_line_id, PurchaseReceiptLine.receipt_id == receipt.id)
                .first()
            )
            if not rec_line:
                continue

            po_line = db.query(PurchaseOrderLine).filter(PurchaseOrderLine.id == rec_line.po_line_id).first()
            if not po_line:
                continue

            total_qc = qc_item.accepted_qty + qc_item.concession_qty + qc_item.scrap_qty + qc_item.returned_qty
            if abs(total_qc - rec_line.arrival_qty) > 0.001:
                raise ERPBusinessError(
                    ERPErrorCode.COMMON_ERROR,
                    f"物料 [{rec_line.material_code}] 质检处置数量总和 ({total_qc}) 与实际到货量 ({rec_line.arrival_qty}) 不一致",
                )

            # 更新质检明细
            rec_line.accepted_qty = qc_item.accepted_qty
            rec_line.concession_qty = qc_item.concession_qty
            rec_line.scrap_qty = qc_item.scrap_qty
            rec_line.returned_qty = qc_item.returned_qty
            rec_line.qc_inspector_id = user_id
            rec_line.qc_inspector_name = user_name
            rec_line.qc_time = now
            rec_line.qc_notes = qc_item.qc_notes

            if qc_item.accepted_qty == rec_line.arrival_qty:
                rec_line.qc_status = "PASS"
            elif qc_item.concession_qty > 0:
                rec_line.qc_status = "CONCESSION"
            else:
                rec_line.qc_status = "FAIL"

            in_qty = qc_item.accepted_qty + qc_item.concession_qty

            # 驱动 StockMovement 凭证过账 (ADR-001)
            if in_qty > 0:
                # 获取当前库存流水结存
                curr_stock_rec = (
                    db.query(func.sum(StockMovement.quantity))
                    .filter(StockMovement.material_id == rec_line.material_id, StockMovement.is_deleted.is_(False))
                    .scalar()
                )
                curr_stock = float(curr_stock_rec or 0.0)

                mov_no = f"MOV-{today_str}-{uuid.uuid4().hex[:6].upper()}"
                movement = StockMovement(
                    movement_no=mov_no,
                    material_id=rec_line.material_id,
                    movement_type=StockMovementType.IN_PURCHASE.value,
                    quantity=in_qty,
                    unit=po_line.unit,
                    before_stock=curr_stock,
                    after_stock=curr_stock + in_qty,
                    source_doc_type="PURCHASE_ORDER",
                    source_doc_no=po.po_no if po else None,
                    warehouse_id=po_line.warehouse_id,
                    batch_no=f"B{today_str}-{po.po_no[-4:] if po else '0000'}",
                    operator_id=user_id,
                    operator_name=user_name,
                    notes=f"采购订单 {po.po_no if po else ''} 到货检验合格入库，作业号: {po_line.job_no or '公共通用'}",
                )
                db.add(movement)
                db.flush()

                rec_line.stock_movement_id = movement.id

                # 扣减 PO 敞口并增加已收数量
                po_line.received_qty += in_qty
                po_line.open_qty = max(0.0, po_line.qty - po_line.received_qty)

        # 更新收货单状态
        receipt.status = "POSTED"

        # 联动刷新 PO 状态
        if po:
            total_open = sum(line.open_qty for line in po.lines)
            total_recv = sum(line.received_qty for line in po.lines)
            if total_open == 0:
                po.status = "RECEIVED"
            elif total_recv > 0:
                po.status = "PARTIALLY_RECEIVED"


        db.commit()
        db.refresh(receipt)
        return receipt

    # ==================== 7. 采购对账与发票登记 ====================

    def create_invoice(
        self,
        db: Session,
        data: PurchaseInvoiceCreate,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> PurchaseInvoice:
        """登记采购发票与对账台账"""
        sup = db.query(Supplier).filter(Supplier.id == data.supplier_id, Supplier.is_deleted.is_(False)).first()
        if not sup:
            raise ERPBusinessError(ERPErrorCode.PARTNER_NOT_FOUND, f"供应商不存在: ID {data.supplier_id}")

        existing = db.query(PurchaseInvoice).filter(PurchaseInvoice.invoice_no == data.invoice_no, PurchaseInvoice.is_deleted.is_(False)).first()
        if existing:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"发票号码 {data.invoice_no} 已登记，禁止重复录入")

        invoice = PurchaseInvoice(
            invoice_no=data.invoice_no,
            supplier_id=sup.id,
            invoice_amount=data.invoice_amount,
            tax_amount=data.tax_amount,
            invoice_date=data.invoice_date,
            due_date=data.due_date,
            receipt_ids=data.receipt_ids or [],
            status="REGISTERED",
            paid_amount=0.0,
            notes=data.notes,
        )
        db.add(invoice)
        db.commit()
        db.refresh(invoice)
        return invoice

    def pay_invoice(
        self, db: Session, invoice_id: int, pay_amount: float, notes: Optional[str] = None
    ) -> PurchaseInvoice:
        """登记发票付款"""
        invoice = db.query(PurchaseInvoice).filter(PurchaseInvoice.id == invoice_id, PurchaseInvoice.is_deleted.is_(False)).first()
        if not invoice:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"发票不存在: ID {invoice_id}")
        if pay_amount <= 0:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, "付款金额必须大于0")
        if invoice.paid_amount + pay_amount > invoice.invoice_amount:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"累计付款金额 ({invoice.paid_amount + pay_amount}) 超过发票金额 ({invoice.invoice_amount})")

        invoice.paid_amount = round(invoice.paid_amount + pay_amount, 2)
        if abs(invoice.paid_amount - invoice.invoice_amount) < 0.01:
            invoice.status = "PAID"
        else:
            invoice.status = "PARTIALLY_PAID"

        if notes:
            invoice.notes = f"{invoice.notes or ''}; 付款备注: {notes}".strip("; ")
        db.commit()
        db.refresh(invoice)
        return invoice

    # ==================== 8. 价格库维护 ====================


    def create_supplier_price(self, db: Session, data: SupplierPriceCreate) -> SupplierPrice:
        """创建/更新供应商价格库"""
        sup = db.query(Supplier).filter(Supplier.id == data.supplier_id, Supplier.is_deleted.is_(False)).first()
        if not sup:
            raise ERPBusinessError(ERPErrorCode.PARTNER_NOT_FOUND, f"供应商不存在: ID {data.supplier_id}")

        mat = db.query(Material).filter(Material.id == data.material_id, Material.is_deleted.is_(False)).first()
        if not mat:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"物料不存在: ID {data.material_id}")

        price = SupplierPrice(
            supplier_id=data.supplier_id,
            material_id=data.material_id,
            unit_price=data.unit_price,
            tax_rate=data.tax_rate,
            currency=data.currency,
            valid_from=data.valid_from or date.today(),
            valid_to=data.valid_to,
            min_pack_qty=data.min_pack_qty,
            lead_time_days=data.lead_time_days,
            source=data.source,
            status="ACTIVE",
            notes=data.notes,
        )
        db.add(price)
        db.commit()
        db.refresh(price)
        return price

    # ==================== 9. 通用列表与详情查询 ====================

    def list_requisitions(
        self,
        db: Session,
        status: Optional[str] = None,
        source_type: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[PurchaseRequisition], int]:
        query = db.query(PurchaseRequisition).filter(PurchaseRequisition.is_deleted.is_(False))
        if status:
            query = query.filter(PurchaseRequisition.status == status)
        if source_type:
            query = query.filter(PurchaseRequisition.source_type == source_type)
        total = query.count()
        items = query.order_by(PurchaseRequisition.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def get_requisition(self, db: Session, req_id: int) -> PurchaseRequisition:
        req = db.query(PurchaseRequisition).filter(PurchaseRequisition.id == req_id, PurchaseRequisition.is_deleted.is_(False)).first()
        if not req:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"请购单不存在: ID {req_id}")
        return req

    def list_orders(
        self,
        db: Session,
        supplier_id: Optional[int] = None,
        status: Optional[str] = None,
        price_over_limit: Optional[bool] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[PurchaseOrder], int]:
        query = db.query(PurchaseOrder).filter(PurchaseOrder.is_deleted.is_(False))
        if supplier_id:
            query = query.filter(PurchaseOrder.supplier_id == supplier_id)
        if status:
            query = query.filter(PurchaseOrder.status == status)
        if price_over_limit is not None:
            query = query.filter(PurchaseOrder.price_over_limit.is_(price_over_limit))
        total = query.count()
        items = query.order_by(PurchaseOrder.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def get_order(self, db: Session, po_id: int) -> PurchaseOrder:
        po = db.query(PurchaseOrder).filter(PurchaseOrder.id == po_id, PurchaseOrder.is_deleted.is_(False)).first()
        if not po:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"采购订单不存在: ID {po_id}")
        return po

    def list_receipts(
        self,
        db: Session,
        po_id: Optional[int] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[PurchaseReceipt], int]:
        query = db.query(PurchaseReceipt).filter(PurchaseReceipt.is_deleted.is_(False))
        if po_id:
            query = query.filter(PurchaseReceipt.po_id == po_id)
        if status:
            query = query.filter(PurchaseReceipt.status == status)
        total = query.count()
        items = query.order_by(PurchaseReceipt.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def get_receipt(self, db: Session, receipt_id: int) -> PurchaseReceipt:
        receipt = db.query(PurchaseReceipt).filter(PurchaseReceipt.id == receipt_id, PurchaseReceipt.is_deleted.is_(False)).first()
        if not receipt:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"收货单不存在: ID {receipt_id}")
        return receipt

    def list_invoices(
        self,
        db: Session,
        supplier_id: Optional[int] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[PurchaseInvoice], int]:
        query = db.query(PurchaseInvoice).filter(PurchaseInvoice.is_deleted.is_(False))
        if supplier_id:
            query = query.filter(PurchaseInvoice.supplier_id == supplier_id)
        if status:
            query = query.filter(PurchaseInvoice.status == status)
        total = query.count()
        items = query.order_by(PurchaseInvoice.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def list_prices(
        self,
        db: Session,
        supplier_id: Optional[int] = None,
        material_id: Optional[int] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[SupplierPrice], int]:
        query = db.query(SupplierPrice).filter(SupplierPrice.is_deleted.is_(False))
        if supplier_id:
            query = query.filter(SupplierPrice.supplier_id == supplier_id)
        if material_id:
            query = query.filter(SupplierPrice.material_id == material_id)
        if status:
            query = query.filter(SupplierPrice.status == status)
        total = query.count()
        items = query.order_by(SupplierPrice.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total


purchase_service = PurchaseService()

