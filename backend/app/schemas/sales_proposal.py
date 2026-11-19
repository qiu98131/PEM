from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

# ==================== 1. 方案制作 Schemas ====================

class ConfigurationItem(BaseModel):
    item_name: str = Field(..., description="拟选部件/组件名称")
    spec_model: Optional[str] = Field(None, description="型号规格")
    qty: float = Field(1.0, description="数量")
    unit: str = Field("台", description="单位")
    estimated_cost: float = Field(0.0, description="预估单价(元)")
    supplier_candidate: Optional[str] = Field(None, description="拟推荐品牌/供应商")
    notes: Optional[str] = Field(None, description="技术选型说明")


class SolutionProposalBase(BaseModel):
    title: str = Field(..., description="方案主题/项目名称")
    customer_id: Optional[int] = Field(None, description="客户ID")
    customer_name: str = Field(..., description="客户名称")
    lead_time_days: Optional[int] = Field(45, description="预估交期(天)")
    budget_amount: Optional[float] = Field(0.0, description="客户预算(元)")
    target_device_type: Optional[str] = Field(None, description="目标装备类别")
    pressure_rating: Optional[str] = Field(None, description="额定压力(如 140MPa)")
    medium: Optional[str] = Field(None, description="测试介质")
    flow_rate: Optional[str] = Field(None, description="流量规格")
    temperature_range: Optional[str] = Field(None, description="工作温度")
    drive_mode: Optional[str] = Field(None, description="驱动方式")
    control_system: Optional[str] = Field(None, description="控制系统")
    explosion_proof: bool = Field(False, description="是否防爆")
    technical_summary: Optional[str] = Field(None, description="方案概述与技术路线")
    configurations: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="拟选核心配置清单")
    attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="方案附件列表")
    notes: Optional[str] = Field(None, description="备注说明")


class SolutionProposalCreate(SolutionProposalBase):
    pass


class SolutionProposalUpdate(BaseModel):
    title: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    lead_time_days: Optional[int] = None
    budget_amount: Optional[float] = None
    target_device_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    medium: Optional[str] = None
    flow_rate: Optional[str] = None
    temperature_range: Optional[str] = None
    drive_mode: Optional[str] = None
    control_system: Optional[str] = None
    explosion_proof: Optional[bool] = None
    technical_summary: Optional[str] = None
    configurations: Optional[List[Dict[str, Any]]] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class ProposalReviewOut(BaseModel):
    id: int
    proposal_id: int
    reviewer_id: Optional[int] = None
    reviewer_name: str
    dept_name: str
    review_result: str
    feasibility_score: int
    delivery_assessment: Optional[str] = None
    tech_risks: Optional[str] = None
    cost_risks: Optional[str] = None
    comment: Optional[str] = None
    reviewed_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class SolutionProposalOut(SolutionProposalBase):
    id: int
    proposal_no: str
    version: str
    status: str
    author_id: Optional[int] = None
    author_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    reviews: Optional[List[ProposalReviewOut]] = []

    class Config:
        from_attributes = True


# ==================== 2. 方案评审 Schemas ====================

class ProposalReviewCreate(BaseModel):
    dept_name: str = Field(..., description="评审部门 (技术部/生产部/物保部/质保部/销售部)")
    review_result: str = Field("APPROVED", description="结论: APPROVED, REJECTED, REVISE")
    feasibility_score: int = Field(90, ge=0, le=100, description="综合可行性评分 (0-100)")
    delivery_assessment: Optional[str] = Field("FEASIBLE", description="交期可行性评估")
    tech_risks: Optional[str] = Field(None, description="技术工艺难点与风险")
    cost_risks: Optional[str] = Field(None, description="采购成本难点与风险")
    comment: Optional[str] = Field(None, description="综合评审意见")


# ==================== 3. 方案报价 Schemas ====================

class QuotationLineItem(BaseModel):
    line_no: int = Field(1, description="序号")
    item_name: str = Field(..., description="部件/产品名称")
    spec: Optional[str] = Field(None, description="规格型号")
    qty: float = Field(1.0, description="数量")
    unit: str = Field("台", description="单位")
    unit_cost: float = Field(0.0, description="核算单件成本(元)")
    unit_price: float = Field(0.0, description="含税对外单价(元)")
    total_price: float = Field(0.0, description="含税合价(元)")
    notes: Optional[str] = Field(None, description="说明")


class QuotationBase(BaseModel):
    title: str = Field(..., description="报价单主题")
    proposal_id: Optional[int] = Field(None, description="关联方案ID")
    customer_id: Optional[int] = Field(None, description="客户ID")
    customer_name: str = Field(..., description="客户名称")
    salesperson_name: Optional[str] = Field(None, description="销售负责人")
    validity_days: int = Field(30, description="报价有效期(天)")
    delivery_cycle_days: int = Field(45, description="承诺交付周期(天)")
    material_cost: float = Field(0.0, description="材料及外购件成本")
    manufacturing_cost: float = Field(0.0, description="机加制造费用")
    outsource_cost: float = Field(0.0, description="工序外协费用")
    assembly_test_cost: float = Field(0.0, description="装配调试试验费")
    dev_design_cost: float = Field(0.0, description="研发设计费")
    shipping_cost: float = Field(0.0, description="包装运输费")
    profit_rate: float = Field(0.25, description="目标毛利率")
    tax_rate: float = Field(0.13, description="增值税税率")
    discount_amount: float = Field(0.0, description="优惠折扣金额")
    total_quote_price: float = Field(0.0, description="最终含税总报价")
    payment_terms: Optional[str] = Field(None, description="付款约定条款")
    items: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="报价明细清单")
    attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="报价附件")
    notes: Optional[str] = Field(None, description="备注说明")


class QuotationCreate(QuotationBase):
    pass


class QuotationUpdate(BaseModel):
    title: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    salesperson_name: Optional[str] = None
    validity_days: Optional[int] = None
    delivery_cycle_days: Optional[int] = None
    material_cost: Optional[float] = None
    manufacturing_cost: Optional[float] = None
    outsource_cost: Optional[float] = None
    assembly_test_cost: Optional[float] = None
    dev_design_cost: Optional[float] = None
    shipping_cost: Optional[float] = None
    profit_rate: Optional[float] = None
    tax_rate: Optional[float] = None
    discount_amount: Optional[float] = None
    total_quote_price: Optional[float] = None
    payment_terms: Optional[str] = None
    items: Optional[List[Dict[str, Any]]] = None
    attachments: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class QuotationFeedbackRequest(BaseModel):
    is_accepted: bool = Field(..., description="客户是否满意接受: True满意通过, False驳回/调价")
    feedback: Optional[str] = Field(None, description="客户反馈与谈判意见")


class QuotationOut(QuotationBase):
    id: int
    quotation_no: str
    proposal_no: Optional[str] = None
    version: str
    status: str
    salesperson_id: Optional[int] = None
    total_cost: float
    expiry_date: Optional[date] = None
    customer_feedback: Optional[str] = None
    accepted_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ==================== 4. 技术协议 Schemas ====================

class TechnicalAgreementBase(BaseModel):
    title: str = Field(..., description="技术协议名称")
    customer_id: Optional[int] = Field(None, description="客户主档ID")
    customer_name: str = Field(..., description="客户名称")
    proposal_id: Optional[int] = Field(None, description="关联方案ID")
    quotation_id: Optional[int] = Field(None, description="关联报价单ID")
    technical_params: Optional[Dict[str, Any]] = Field(default_factory=dict, description="工况技术参数集")
    acceptance_criteria: Optional[str] = Field(None, description="验收指标与试验标准")
    scope_of_supply: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="供货范围清单")
    doc_deliverables: Optional[str] = Field(None, description="随机技术文件交付清单")
    warranty_period_months: int = Field(12, description="质保期(月)")
    service_commitment: Optional[str] = Field(None, description="售后服务与故障响应承诺")
    notes: Optional[str] = Field(None, description="补充协议说明")


class TechnicalAgreementCreate(TechnicalAgreementBase):
    pass


class TechnicalAgreementUpdate(BaseModel):
    title: Optional[str] = None
    technical_params: Optional[Dict[str, Any]] = None
    acceptance_criteria: Optional[str] = None
    scope_of_supply: Optional[List[Dict[str, Any]]] = None
    doc_deliverables: Optional[str] = None
    warranty_period_months: Optional[int] = None
    service_commitment: Optional[str] = None
    notes: Optional[str] = None
    attachments: Optional[List[Dict[str, Any]]] = None


class TechnicalAgreementSignRequest(BaseModel):
    sign_date: Optional[date] = Field(None, description="签署日期")
    effective_date: Optional[date] = Field(None, description="生效日期")
    our_signatory: str = Field(..., description="我方签署代表")
    customer_signatory: str = Field(..., description="客户签署代表")
    attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list, description="盖章文本扫描件附件")


class TechnicalAgreementOut(TechnicalAgreementBase):
    id: int
    agreement_no: str
    proposal_no: Optional[str] = None
    quotation_no: Optional[str] = None
    sales_order_id: Optional[int] = None
    sales_order_no: Optional[str] = None
    version: str
    status: str
    sign_date: Optional[date] = None
    effective_date: Optional[date] = None
    our_signatory: Optional[str] = None
    customer_signatory: Optional[str] = None
    attachments: Optional[List[Dict[str, Any]]] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AgreementConvertToOrderRequest(BaseModel):
    order_type: str = Field("T", description="订单类型: T(非标整机), P(非标配件)")
    promise_date: Optional[date] = Field(None, description="整体承诺交期")
    salesperson_name: Optional[str] = Field(None, description="销售员姓名")
