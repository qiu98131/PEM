from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field

# ==================== 1. 采购请购单 (PR) Schemas ====================

class PurchaseReqLineCreate(BaseModel):
    material_id: int = Field(..., description="物料ID")
    job_no: Optional[str] = Field(None, max_length=20, description="非标作业号 (T26xxx/P26xxx，空为公共件)")
    qty: float = Field(..., gt=0, description="申请数量")
    unit: str = Field("件", max_length=20, description="单位")
    estimated_price: float = Field(0.0, ge=0, description="预估单价")
    need_date: date = Field(..., description="期望到货日期")
    suggested_supplier_id: Optional[int] = Field(None, description="建议供应商ID")
    notes: Optional[str] = Field(None, description="行备注")


class PurchaseReqCreate(BaseModel):
    title: str = Field(..., max_length=150, description="请购主题")
    source_type: str = Field("MANUAL", description="来源类型: MRP, MANUAL, EMERGENCY")
    source_id: Optional[int] = Field(None, description="关联需求源ID (如 MRP Suggestion ID)")
    notes: Optional[str] = Field(None, description="请购原因与说明")
    lines: List[PurchaseReqLineCreate] = Field(..., min_length=1, description="请购明细列表")


class PurchaseReqLineOut(BaseModel):
    id: int
    req_id: int
    line_no: int
    material_id: int
    material_code: str
    material_name: str
    job_no: Optional[str] = None
    qty: float
    unit: str
    estimated_price: float
    need_date: date
    suggested_supplier_id: Optional[int] = None
    suggested_supplier_name: Optional[str] = None
    status: str
    converted_po_id: Optional[int] = None
    converted_po_line_id: Optional[int] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseReqOut(BaseModel):
    id: int
    req_no: str
    title: str
    source_type: str
    source_id: Optional[int] = None
    applicant_id: Optional[int] = None
    applicant_name: Optional[str] = None
    applied_at: datetime
    total_estimated_amount: float
    status: str
    notes: Optional[str] = None
    lines: List[PurchaseReqLineOut] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseReqConvertToPoRequest(BaseModel):
    req_line_ids: List[int] = Field(..., min_length=1, description="待转化的请购单明细行ID列表")
    auto_group_by_supplier: bool = Field(True, description="是否自动按供应商归集生成多个采购订单草案")


# ==================== 2. 采购订单 (PO) Schemas ====================

class PurchaseOrderLineCreate(BaseModel):
    material_id: int = Field(..., description="物料ID")
    job_no: Optional[str] = Field(None, max_length=20, description="非标作业号 (T26xxx/P26xxx，空为公共件)")
    qty: float = Field(..., gt=0, description="订购数量")
    unit: str = Field("件", max_length=20, description="物料单位")
    unit_price: float = Field(..., ge=0, description="含税单价")
    tax_rate: float = Field(0.13, ge=0, le=1, description="税率 (如 0.13 代表 13%)")
    need_date: date = Field(..., description="承诺交期")
    warehouse_id: Optional[int] = Field(None, description="收货目标仓库ID")
    req_line_id: Optional[int] = Field(None, description="关联请购单行ID")
    notes: Optional[str] = Field(None, description="行备注")


class PurchaseOrderCreate(BaseModel):
    title: str = Field(..., max_length=150, description="订单主题")
    supplier_id: int = Field(..., description="供应商ID")
    currency: str = Field("CNY", max_length=10, description="币种")
    order_date: Optional[date] = Field(None, description="订购日期，默认今日")
    notes: Optional[str] = Field(None, description="商务合同与技术条款说明")
    lines: List[PurchaseOrderLineCreate] = Field(..., min_length=1, description="订单明细行列表")


class PurchaseOrderLineOut(BaseModel):
    id: int
    po_id: int
    line_no: int
    material_id: int
    material_code: str
    material_name: str
    job_no: Optional[str] = None
    qty: float
    unit: str
    unit_price: float
    tax_rate: float
    amount: float
    open_qty: float
    received_qty: float
    need_date: date
    warehouse_id: Optional[int] = None
    warehouse_name: Optional[str] = None
    req_line_id: Optional[int] = None
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderOut(BaseModel):
    id: int
    po_no: str
    title: str
    supplier_id: int
    supplier_name: Optional[str] = None
    total_amount: float
    tax_amount: float
    currency: str
    order_date: date
    buyer_id: Optional[int] = None
    buyer_name: Optional[str] = None
    status: str
    price_over_limit: bool
    approved_at: Optional[datetime] = None
    notes: Optional[str] = None
    lines: List[PurchaseOrderLineOut] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderApproveRequest(BaseModel):
    approve_over_limit: bool = Field(False, description="若存在价格超限，是否确认通过会签审批")
    update_benchmark_price: bool = Field(True, description="审核通过后是否将成交价回填更新至供应商价格库")
    notes: Optional[str] = Field(None, description="审批意见备注")


# ==================== 3. 采购收货与质检 (GR / IQC) Schemas ====================

class PurchaseReceiptLineCreate(BaseModel):
    po_line_id: int = Field(..., description="关联采购订单行ID")
    arrival_qty: float = Field(..., gt=0, description="本次到货实际签收数量")


class PurchaseReceiptCreate(BaseModel):
    po_id: int = Field(..., description="关联采购订单ID")
    delivery_note_no: Optional[str] = Field(None, max_length=50, description="供应商送货单号/运单号")
    received_date: Optional[date] = Field(None, description="到货签收日期，默认今日")
    notes: Optional[str] = Field(None, description="收货说明与批次备注")
    lines: List[PurchaseReceiptLineCreate] = Field(..., min_length=1, description="到货明细列表")


class PurchaseReceiptLineOut(BaseModel):
    id: int
    receipt_id: int
    po_line_id: int
    material_id: int
    material_code: str
    material_name: str
    job_no: Optional[str] = None
    arrival_qty: float
    accepted_qty: float
    concession_qty: float
    scrap_qty: float
    returned_qty: float
    qc_status: str
    qc_inspector_id: Optional[int] = None
    qc_inspector_name: Optional[str] = None
    qc_time: Optional[datetime] = None
    qc_notes: Optional[str] = None
    stock_movement_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseReceiptOut(BaseModel):
    id: int
    receipt_no: str
    po_id: int
    po_no: Optional[str] = None
    supplier_id: int
    supplier_name: Optional[str] = None
    delivery_note_no: Optional[str] = None
    received_date: date
    receiver_id: Optional[int] = None
    receiver_name: Optional[str] = None
    status: str
    notes: Optional[str] = None
    lines: List[PurchaseReceiptLineOut] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PurchaseReceiptQcItem(BaseModel):
    receipt_line_id: int = Field(..., description="收货单明细行ID")
    accepted_qty: float = Field(..., ge=0, description="IQC检验合格良品数")
    concession_qty: float = Field(0.0, ge=0, description="让步接收数 (降级入库)")
    scrap_qty: float = Field(0.0, ge=0, description="报废数")
    returned_qty: float = Field(0.0, ge=0, description="退货数")
    qc_notes: Optional[str] = Field(None, description="检验结果与质量评价说明")


class PurchaseReceiptQcRequest(BaseModel):
    items: List[PurchaseReceiptQcItem] = Field(..., min_length=1, description="质检录入项目")


# ==================== 4. 采购对账与发票付款台账 Schemas ====================

class PurchaseInvoiceCreate(BaseModel):
    invoice_no: str = Field(..., max_length=50, description="发票号码")
    supplier_id: int = Field(..., description="供应商ID")
    invoice_amount: float = Field(..., gt=0, description="发票含税金额")
    tax_amount: float = Field(0.0, ge=0, description="发票税额")
    invoice_date: date = Field(..., description="开票日期")
    due_date: Optional[date] = Field(None, description="预计付款截止日期")
    receipt_ids: Optional[List[int]] = Field(default_factory=list, description="关联收货通知单ID列表")
    notes: Optional[str] = Field(None, description="对账说明与付款备注")


class PurchaseInvoiceOut(BaseModel):
    id: int
    invoice_no: str
    supplier_id: int
    supplier_name: Optional[str] = None
    invoice_amount: float
    tax_amount: float
    invoice_date: date
    due_date: Optional[date] = None
    receipt_ids: Optional[Any] = None
    status: str
    paid_amount: float
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 5. 供应商价格库 (SupplierPrice) Schemas ====================

class SupplierPriceCreate(BaseModel):
    supplier_id: int = Field(..., description="供应商ID")
    material_id: int = Field(..., description="物料主档ID")
    unit_price: float = Field(..., ge=0, description="含税采购单价")
    tax_rate: float = Field(0.13, ge=0, le=1, description="增值税率 (如 0.13 代表 13%)")
    currency: str = Field("CNY", max_length=10, description="币种")
    valid_from: Optional[date] = Field(None, description="价格生效起始日期")
    valid_to: Optional[date] = Field(None, description="价格生效截止日期")
    min_pack_qty: float = Field(1.0, ge=1, description="最小包装量/最小采购批量")
    lead_time_days: Optional[int] = Field(None, description="供应商承诺交期(天)")
    source: str = Field("MANUAL", description="价格来源: CONTRACT, HISTORICAL, MANUAL, BID")
    notes: Optional[str] = Field(None, description="报价说明与定价依据")


class SupplierPriceOut(BaseModel):
    id: int
    supplier_id: int
    supplier_name: Optional[str] = None
    material_id: int
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    unit_price: float
    tax_rate: float
    currency: str
    valid_from: Optional[date] = None
    valid_to: Optional[date] = None
    min_pack_qty: float
    lead_time_days: Optional[int] = None
    source: str
    status: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
