from datetime import date, datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

# ==================== 1. 供料组件 (Component) Schemas ====================

class SubcontractComponentCreate(BaseModel):
    material_id: int = Field(..., description="发料毛坯/原材料物料ID")
    required_qty: float = Field(..., gt=0, description="定额需发料数量")
    job_no: Optional[str] = Field(None, max_length=20, description="非标作业号")
    unit: str = Field("件", max_length=20, description="物料单位")
    warehouse_id: Optional[int] = Field(None, description="建议发料仓库ID")
    notes: Optional[str] = Field(None, description="发料备注")


class SubcontractComponentOut(BaseModel):
    id: int
    order_id: int
    line_id: int
    material_id: int
    material_code: str
    material_name: str
    job_no: Optional[str] = None
    required_qty: float
    issued_qty: float
    unit: str
    warehouse_id: Optional[int] = None
    warehouse_name: Optional[str] = None
    stock_movement_id: Optional[int] = None
    status: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 2. 外协加工明细 (Line) Schemas ====================

class SubcontractLineCreate(BaseModel):
    target_material_id: int = Field(..., description="加工目标产成品/半成品物料ID")
    job_no: Optional[str] = Field(None, max_length=20, description="非标作业号 (如 T26012)")
    plan_qty: float = Field(..., gt=0, description="外协加工计划数量")
    unit: str = Field("件", max_length=20, description="物料单位")
    unit_processing_fee: float = Field(..., ge=0, description="加工费单价(含税)")
    tax_rate: float = Field(0.13, ge=0, le=1, description="增值税率")
    need_date: date = Field(..., description="要求完工交期")
    work_order_id: Optional[int] = Field(None, description="关联车间工单ID")
    routing_step_id: Optional[int] = Field(None, description="关联外协工序ID")
    process_requirement: Optional[str] = Field(None, description="外协工序要求与公差标准")
    drawing_doc_id: Optional[int] = Field(None, description="受控工程图纸ID")
    notes: Optional[str] = Field(None, description="行备注")
    components: List[SubcontractComponentCreate] = Field(default=[], description="该行配套需发出的毛坯/原材料明细")


class SubcontractLineOut(BaseModel):
    id: int
    order_id: int
    line_no: int
    target_material_id: int
    target_material_code: str
    target_material_name: str
    job_no: Optional[str] = None
    plan_qty: float
    completed_qty: float
    unit: str
    unit_processing_fee: float
    tax_rate: float
    total_fee: float
    need_date: date
    work_order_id: Optional[int] = None
    routing_step_id: Optional[int] = None
    process_requirement: Optional[str] = None
    drawing_doc_id: Optional[int] = None
    notes: Optional[str] = None
    components: List[SubcontractComponentOut] = []
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 3. 外协委外订单 (Order) Schemas ====================

class SubcontractOrderCreate(BaseModel):
    title: str = Field(..., max_length=150, description="外协加工主题")
    supplier_id: int = Field(..., description="外协加工商ID")
    currency: str = Field("CNY", max_length=10, description="币种")
    order_date: Optional[date] = Field(None, description="开单日期，默认今日")
    source_type: str = Field("MANUAL", description="来源: MRP, WORK_ORDER, MANUAL")
    source_id: Optional[int] = Field(None, description="关联需求源ID")
    notes: Optional[str] = Field(None, description="外协工艺要求与检验技术标准说明")
    lines: List[SubcontractLineCreate] = Field(..., min_length=1, description="加工明细行列表")


class SubcontractOrderUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=150, description="外协加工主题")
    supplier_id: Optional[int] = Field(None, description="外协加工商ID")
    notes: Optional[str] = Field(None, description="外协工艺要求与检验技术标准说明")


class SubcontractOrderOut(BaseModel):
    id: int
    order_no: str
    title: str
    supplier_id: int
    supplier_name: Optional[str] = None
    supplier_code: Optional[str] = None
    status: str
    source_type: str
    source_id: Optional[int] = None
    total_processing_fee: float
    total_tax_amount: float
    currency: str
    order_date: date
    buyer_id: Optional[int] = None
    buyer_name: Optional[str] = None
    approved_at: Optional[datetime] = None
    notes: Optional[str] = None
    lines: List[SubcontractLineOut] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 4. 业务动作 (Actions) Schemas ====================

class SubcontractIssueItem(BaseModel):
    component_id: int = Field(..., description="待发料组件ID")
    issue_qty: float = Field(..., gt=0, description="实际发料数量")
    warehouse_id: int = Field(..., description="出库仓库ID")
    notes: Optional[str] = Field(None, description="发料调拨说明")


class SubcontractIssueRequest(BaseModel):
    order_id: int = Field(..., description="外协订单ID")
    items: List[SubcontractIssueItem] = Field(..., min_length=1, description="发料清单明细")
    notes: Optional[str] = Field(None, description="调拨出库总说明")


class SubcontractInspectItem(BaseModel):
    line_id: int = Field(..., description="加工明细行ID")
    inspect_qty: float = Field(..., gt=0, description="报检接收数量")
    qualified_qty: float = Field(..., ge=0, description="合格入库数量")
    concession_qty: float = Field(0.0, ge=0, description="让步接收数量(计入入库)")
    rejected_qty: float = Field(0.0, ge=0, description="拒收/报废退回数量")
    warehouse_id: int = Field(..., description="合格品/让步接收品目标入库仓库ID")
    defect_desc: Optional[str] = Field(None, description="缺陷/不合格说明")


class SubcontractInspectRequest(BaseModel):
    order_id: int = Field(..., description="外协订单ID")
    items: List[SubcontractInspectItem] = Field(..., min_length=1, description="检验入库清单明细")
    notes: Optional[str] = Field(None, description="质检接收总说明")


class MrpSubConvertToOrderRequest(BaseModel):
    mrp_suggestion_ids: List[int] = Field(..., min_length=1, description="MRP SUB 建议ID列表")
    supplier_id: int = Field(..., description="指定外协加工商ID")
    title: Optional[str] = Field(None, description="外协委外订单主题(若为空则自动生成)")


class SubcontractSettlementSummaryOut(BaseModel):
    order_id: int
    order_no: str
    title: str
    supplier_id: int
    supplier_name: Optional[str] = None
    currency: str
    status: str
    total_ordered_fee: float
    total_completed_fee: float
    total_tax_amount: float
    lines: List[dict] = []
