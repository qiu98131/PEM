from datetime import date, datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class PurchaseRequisition(BaseModel):
    """采购请购单头表 (mm_erp_purchase_req)"""
    __tablename__ = "mm_erp_purchase_req"

    req_no = Column(String(50), unique=True, index=True, nullable=False, comment="请购单号 (如 PR-20260917-001)")
    title = Column(String(150), nullable=False, comment="请购主题")
    source_type = Column(String(30), default="MANUAL", nullable=False, comment="来源类型: MRP, MANUAL, EMERGENCY")
    source_id = Column(BigInteger, nullable=True, index=True, comment="关联需求源ID (如 MRP Suggestion ID)")
    applicant_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="申请人用户ID")
    applicant_name = Column(String(50), nullable=True, comment="申请人姓名快照")
    applied_at = Column(DateTime, nullable=False, default=datetime.utcnow, comment="申请时间")
    total_estimated_amount = Column(Float, default=0.0, nullable=False, comment="预估总金额")
    status = Column(String(30), default="DRAFT", nullable=False, index=True, comment="状态: DRAFT, PENDING_APPROVAL, APPROVED, REJECTED, CLOSED")
    notes = Column(Text, nullable=True, comment="请购原因与说明")

    lines = relationship("PurchaseRequisitionLine", back_populates="requisition", cascade="all, delete-orphan", order_by="PurchaseRequisitionLine.id")
    applicant = relationship("User", foreign_keys=[applicant_id])


class PurchaseRequisitionLine(BaseModel):
    """采购请购单行表 (mm_erp_purchase_req_line)"""
    __tablename__ = "mm_erp_purchase_req_line"

    req_id = Column(BigInteger, ForeignKey("mm_erp_purchase_req.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属请购单ID")
    line_no = Column(Integer, default=1, nullable=False, comment="行号")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="物料ID")
    material_code = Column(String(50), nullable=False, index=True, comment="物料编码快照")
    material_name = Column(String(100), nullable=False, comment="物料名称快照")
    job_no = Column(String(20), index=True, nullable=True, comment="非标作业号 (T26xxx/P26xxx，空为公共件)")
    qty = Column(Float, nullable=False, default=1.0, comment="申请数量")
    unit = Column(String(20), default="件", nullable=False, comment="单位")
    estimated_price = Column(Float, default=0.0, nullable=False, comment="预估单价")
    need_date = Column(Date, nullable=False, index=True, comment="期望到货日期")
    suggested_supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="SET NULL"), nullable=True, index=True, comment="建议供应商ID")
    status = Column(String(30), default="PENDING", nullable=False, index=True, comment="状态: PENDING, CONVERTED, REJECTED")
    converted_po_id = Column(BigInteger, ForeignKey("mm_erp_purchase_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="转化后采购订单ID")
    converted_po_line_id = Column(BigInteger, nullable=True, index=True, comment="转化后采购订单明细行ID")
    notes = Column(Text, nullable=True, comment="行备注")

    requisition = relationship("PurchaseRequisition", back_populates="lines")
    material = relationship("Material", foreign_keys=[material_id])
    suggested_supplier = relationship("Supplier", foreign_keys=[suggested_supplier_id])
    converted_po = relationship("PurchaseOrder", foreign_keys=[converted_po_id])


class PurchaseOrder(BaseModel):
    """采购订单头表 (mm_erp_purchase_order)"""
    __tablename__ = "mm_erp_purchase_order"

    po_no = Column(String(50), unique=True, index=True, nullable=False, comment="采购订单号 (如 PO-20260917-001)")
    title = Column(String(150), nullable=False, comment="订单主题")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="RESTRICT"), nullable=False, index=True, comment="供应商ID")
    total_amount = Column(Float, default=0.0, nullable=False, comment="含税总金额")
    tax_amount = Column(Float, default=0.0, nullable=False, comment="税额合计")
    currency = Column(String(10), default="CNY", nullable=False, comment="币种")
    order_date = Column(Date, nullable=False, default=date.today, comment="订购日期")
    buyer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="采购员用户ID")
    buyer_name = Column(String(50), nullable=True, comment="采购员姓名快照")
    status = Column(String(30), default="DRAFT", nullable=False, index=True, comment="状态: DRAFT, PENDING_APPROVAL, APPROVED, IN_TRANSIT, PARTIALLY_RECEIVED, RECEIVED, CLOSED, CANCELLED")
    price_over_limit = Column(Boolean, default=False, nullable=False, comment="是否触发价格超限5%会签")
    approved_at = Column(DateTime, nullable=True, comment="审批通过时间")
    notes = Column(Text, nullable=True, comment="商务合同与技术条款说明")

    lines = relationship("PurchaseOrderLine", back_populates="order", cascade="all, delete-orphan", order_by="PurchaseOrderLine.line_no")
    supplier = relationship("Supplier", foreign_keys=[supplier_id])
    buyer = relationship("User", foreign_keys=[buyer_id])
    receipts = relationship("PurchaseReceipt", back_populates="order")


class PurchaseOrderLine(BaseModel):
    """采购订单明细行 (mm_erp_purchase_order_line)"""
    __tablename__ = "mm_erp_purchase_order_line"

    po_id = Column(BigInteger, ForeignKey("mm_erp_purchase_order.id", ondelete="CASCADE"), nullable=False, index=True, comment="采购订单ID")
    line_no = Column(Integer, default=1, nullable=False, comment="行序号")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="物料ID")
    material_code = Column(String(50), nullable=False, index=True, comment="物料编码快照")
    material_name = Column(String(100), nullable=False, comment="物料名称快照")
    job_no = Column(String(20), index=True, nullable=True, comment="非标作业号 (T26xxx/P26xxx，空为公共件)")
    qty = Column(Float, nullable=False, default=1.0, comment="订购数量")
    unit = Column(String(20), default="件", nullable=False, comment="物料单位")
    unit_price = Column(Float, nullable=False, default=0.0, comment="含税单价")
    tax_rate = Column(Float, nullable=False, default=0.13, comment="税率 (如 0.13 代表 13%)")
    amount = Column(Float, nullable=False, default=0.0, comment="含税行金额 (qty * unit_price)")
    open_qty = Column(Float, nullable=False, default=0.0, comment="未收货敞口数量 (初始为 qty)")
    received_qty = Column(Float, nullable=False, default=0.0, comment="已累计收货合格入库量")
    need_date = Column(Date, nullable=False, index=True, comment="承诺交期")
    warehouse_id = Column(BigInteger, ForeignKey("mm_erp_warehouse.id", ondelete="SET NULL"), nullable=True, comment="收货目标仓库ID")
    req_line_id = Column(BigInteger, ForeignKey("mm_erp_purchase_req_line.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联请购单行ID")
    notes = Column(Text, nullable=True, comment="行备注")

    order = relationship("PurchaseOrder", back_populates="lines")
    material = relationship("Material", foreign_keys=[material_id])
    warehouse = relationship("Warehouse", foreign_keys=[warehouse_id])
    req_line = relationship("PurchaseRequisitionLine", foreign_keys=[req_line_id])


class PurchaseReceipt(BaseModel):
    """采购收货通知主表 (mm_erp_purchase_receipt)"""
    __tablename__ = "mm_erp_purchase_receipt"

    receipt_no = Column(String(50), unique=True, index=True, nullable=False, comment="收货通知单号 (如 REC-20260917-001)")
    po_id = Column(BigInteger, ForeignKey("mm_erp_purchase_order.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联采购订单ID")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="RESTRICT"), nullable=False, index=True, comment="供应商ID")
    delivery_note_no = Column(String(50), nullable=True, comment="供应商送货单号/运单号")
    received_date = Column(Date, nullable=False, default=date.today, comment="到货签收日期")
    receiver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="库管收货人ID")
    receiver_name = Column(String(50), nullable=True, comment="库管收货人姓名快照")
    status = Column(String(30), default="PENDING_INSPECTION", nullable=False, index=True, comment="状态: PENDING_INSPECTION(待质检), INSPECTED(已质检), POSTED(已入库过账)")
    notes = Column(Text, nullable=True, comment="收货外观与批次说明")

    lines = relationship("PurchaseReceiptLine", back_populates="receipt", cascade="all, delete-orphan", order_by="PurchaseReceiptLine.id")
    order = relationship("PurchaseOrder", back_populates="receipts")
    supplier = relationship("Supplier", foreign_keys=[supplier_id])
    receiver = relationship("User", foreign_keys=[receiver_id])


class PurchaseReceiptLine(BaseModel):
    """收货明细与 IQC 质检行表 (mm_erp_purchase_receipt_line)"""
    __tablename__ = "mm_erp_purchase_receipt_line"

    receipt_id = Column(BigInteger, ForeignKey("mm_erp_purchase_receipt.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属收货单ID")
    po_line_id = Column(BigInteger, ForeignKey("mm_erp_purchase_order_line.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联PO明细行ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="物料ID")
    material_code = Column(String(50), nullable=False, index=True, comment="物料编码快照")
    material_name = Column(String(100), nullable=False, comment="物料名称快照")
    job_no = Column(String(20), index=True, nullable=True, comment="非标作业号快照")
    arrival_qty = Column(Float, nullable=False, default=1.0, comment="本次实际到货签收量")
    accepted_qty = Column(Float, default=0.0, nullable=False, comment="IQC检验合格良品数")
    concession_qty = Column(Float, default=0.0, nullable=False, comment="让步接收数 (降级入库)")
    scrap_qty = Column(Float, default=0.0, nullable=False, comment="报废数")
    returned_qty = Column(Float, default=0.0, nullable=False, comment="退货数")
    qc_status = Column(String(20), default="PENDING", nullable=False, comment="质检状态: PENDING, PASS, FAIL, CONCESSION")
    qc_inspector_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="检验员用户ID")
    qc_inspector_name = Column(String(50), nullable=True, comment="检验员姓名快照")
    qc_time = Column(DateTime, nullable=True, comment="质检时间")
    qc_notes = Column(Text, nullable=True, comment="质检报告与不合格处置说明")
    stock_movement_id = Column(BigInteger, ForeignKey("mm_erp_stock_movement.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联入库凭证ID")

    receipt = relationship("PurchaseReceipt", back_populates="lines")
    po_line = relationship("PurchaseOrderLine", foreign_keys=[po_line_id])
    material = relationship("Material", foreign_keys=[material_id])
    qc_inspector = relationship("User", foreign_keys=[qc_inspector_id])
    stock_movement = relationship("StockMovement", foreign_keys=[stock_movement_id])


class PurchaseInvoice(BaseModel):
    """采购对账与发票付款登记台账表 (mm_erp_purchase_invoice)"""
    __tablename__ = "mm_erp_purchase_invoice"

    invoice_no = Column(String(50), unique=True, index=True, nullable=False, comment="发票号码")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="RESTRICT"), nullable=False, index=True, comment="供应商ID")
    invoice_amount = Column(Float, nullable=False, default=0.0, comment="发票含税金额")
    tax_amount = Column(Float, nullable=False, default=0.0, comment="发票税额")
    invoice_date = Column(Date, nullable=False, comment="开票日期")
    due_date = Column(Date, nullable=True, comment="预计付款截止日期")
    receipt_ids = Column(JSON, nullable=True, comment="关联的一组收货单ID列表 [1, 2, ...]")
    status = Column(String(30), default="REGISTERED", nullable=False, index=True, comment="状态: REGISTERED(已登记), APPROVED(已对账确认), PAID(已付清)")
    paid_amount = Column(Float, default=0.0, nullable=False, comment="已付金额")
    notes = Column(Text, nullable=True, comment="对账说明与付款备注")

    supplier = relationship("Supplier", foreign_keys=[supplier_id])
