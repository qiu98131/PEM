from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

# ==================== 1. 工时与制造费用基准费率 Schemas ====================

class CostRateCreate(BaseModel):
    work_center: str = Field(..., max_length=50, description="所属工段/工作中心 (MACHINING, ASSEMBLY, PRESSURE_TEST, WELDING)")
    labor_rate_per_hour: float = Field(..., ge=0, description="综合人工工时费率 (元/工时)")
    overhead_rate_per_hour: float = Field(..., ge=0, description="制造费用分摊率 (元/工时)")
    effective_year_month: str = Field(..., pattern=r"^\d{4}-\d{2}$", description="生效年月 (如 2026-09)")
    status: int = Field(1, description="状态: 1有效 0停用")
    notes: Optional[str] = Field(None, description="费率制定依据与备注")


class CostRateUpdate(BaseModel):
    work_center: Optional[str] = Field(None, max_length=50)
    labor_rate_per_hour: Optional[float] = Field(None, ge=0)
    overhead_rate_per_hour: Optional[float] = Field(None, ge=0)
    effective_year_month: Optional[str] = Field(None, pattern=r"^\d{4}-\d{2}$")
    status: Optional[int] = None
    notes: Optional[str] = None


class CostRateOut(BaseModel):
    id: int
    work_center: str
    labor_rate_per_hour: float
    overhead_rate_per_hour: float
    effective_year_month: str
    status: int
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 2. 标准成本卷积 (Rollup) Schemas ====================

class StdCostComponentBreakdown(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    level: int = Field(..., description="BOM 层级 (1为直接下层)")
    bom_qty: float = Field(..., description="BOM 单台定额用量")
    unit_price: float = Field(..., description="采购基准价/标准材料价 (元)")
    subtotal: float = Field(..., description="该项标准成本小计 (元)")
    source_type: str = Field("PURCHASE", description="物料来源: PURCHASE 自制/外购, SUBCONTRACT 外协, MANUFACTURE 自制")


class StdCostRollupRequest(BaseModel):
    material_id: int = Field(..., description="目标产成品物料ID")
    effective_year_month: Optional[str] = Field(None, description="费率核算基准年月 (默认当月)")
    quantity: float = Field(1.0, gt=0, description="核算台套数 (默认1台)")


class StdCostRollupResult(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    quantity: float
    std_material_cost: float = Field(..., description="标准直接材料成本")
    std_subcontract_cost: float = Field(..., description="标准委外加工成本")
    std_labor_cost: float = Field(..., description="标准直接人工成本")
    std_overhead_cost: float = Field(..., description="标准制造费用分摊")
    std_total_cost: float = Field(..., description="标准总制造成本")
    unit_std_cost: float = Field(..., description="单台标准制造成本")
    components_breakdown: List[StdCostComponentBreakdown] = Field(default=[], description="底层物料与成本明细分解")


# ==================== 3. 成本凭证明细 (Cost Item) Schemas ====================

class JobCostItemCreate(BaseModel):
    cost_category: str = Field(..., description="DIRECT_MATERIAL, SUBCONTRACT, DIRECT_LABOR, OVERHEAD")
    source_doc_type: str = Field(..., description="STOCK_MOVEMENT, SUBCONTRACT_ORDER, WORK_REPORT, OVERHEAD_ALLOCATION")
    source_doc_id: Optional[int] = None
    source_doc_no: Optional[str] = None
    material_id: Optional[int] = None
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    work_order_id: Optional[int] = None
    work_order_no: Optional[str] = None
    quantity: float = Field(..., description="数量或工时")
    unit: str = Field("件", description="单位")
    unit_price: float = Field(..., description="单价或费率")
    total_cost: float = Field(..., description="总金额 (元)")
    occurred_at: Optional[datetime] = None
    notes: Optional[str] = None


class JobCostItemOut(BaseModel):
    id: int
    job_card_id: int
    job_no: str
    cost_category: str
    source_doc_type: str
    source_doc_id: Optional[int] = None
    source_doc_no: Optional[str] = None
    material_id: Optional[int] = None
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    work_order_id: Optional[int] = None
    work_order_no: Optional[str] = None
    quantity: float
    unit: str
    unit_price: float
    total_cost: float
    occurred_at: datetime
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ==================== 4. 非标作业成本卡片 (Cost Card) Schemas ====================

class JobCostCardCreate(BaseModel):
    job_no: str = Field(..., max_length=20, description="非标作业号 (如 T26012, P26012)")
    order_id: Optional[int] = Field(None, description="关联销售订单ID")
    project_id: Optional[int] = Field(None, description="关联项目ID")
    material_id: int = Field(..., description="主产成品物料ID")
    plan_qty: float = Field(1.0, gt=0, description="计划生产台数")
    revenue_amount: float = Field(0.0, ge=0, description="销售合同不含税收入")
    notes: Optional[str] = None


class JobCostCardUpdate(BaseModel):
    plan_qty: Optional[float] = Field(None, gt=0)
    completed_qty: Optional[float] = Field(None, ge=0)
    revenue_amount: Optional[float] = Field(None, ge=0)
    notes: Optional[str] = None


class JobCostCardOut(BaseModel):
    id: int
    job_no: str
    order_id: Optional[int] = None
    project_id: Optional[int] = None
    material_id: int
    material_code: str
    material_name: str
    plan_qty: float
    completed_qty: float
    revenue_amount: float

    # 标准成本四项
    std_material_cost: float
    std_subcontract_cost: float
    std_labor_cost: float
    std_overhead_cost: float
    std_total_cost: float

    # 实际成本四项
    actual_material_cost: float
    actual_subcontract_cost: float
    actual_labor_cost: float
    actual_overhead_cost: float
    actual_total_cost: float

    # 差异与利润
    variance_amount: float
    variance_rate: float
    gross_profit: float
    gross_margin: float

    settlement_status: str
    settled_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    items_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)


class JobCostCardDetailOut(JobCostCardOut):
    items: List[JobCostItemOut] = []


# ==================== 5. 成本归集、完工结算与月结控制 Schemas ====================

class JobCostCollectRequest(BaseModel):
    job_no: str = Field(..., description="待归集的非标作业号 (如 T26012)")
    effective_year_month: Optional[str] = Field(None, description="费率核算年月 (默认当前月)")


class JobCostCollectResult(BaseModel):
    job_no: str
    new_items_collected: int = Field(..., description="本次新归集的凭证笔数")
    total_items_count: int = Field(..., description="当前累计凭证笔数")
    actual_material_cost: float
    actual_subcontract_cost: float
    actual_labor_cost: float
    actual_overhead_cost: float
    actual_total_cost: float
    variance_amount: float
    gross_profit: float


class JobCostSettlementRequest(BaseModel):
    job_no: str = Field(..., description="非标作业号")
    completed_qty: Optional[float] = Field(None, description="本次完工结转数量 (缺省以工单入库量为准)")
    notes: Optional[str] = Field(None, description="完工结转说明")


class MonthEndCloseCheckRequest(BaseModel):
    year_month: str = Field(..., pattern=r"^\d{4}-\d{2}$", description="待核查会计期间 (如 2026-09)")


class MonthEndCloseIssue(BaseModel):
    job_no: str
    issue_type: str = Field(..., description="UNSETTLED_WORK_ORDER / MISSING_STOCK_MOVEMENTS / ABNORMAL_VARIANCE")
    description: str
    severity: str = Field("ERROR", description="ERROR (阻断) 或 WARNING (警告)")


class MonthEndCloseCheckResult(BaseModel):
    year_month: str
    can_close: bool
    total_jobs_checked: int
    unsettled_jobs_count: int
    issues: List[MonthEndCloseIssue] = []


class MonthEndCloseRequest(BaseModel):
    year_month: str = Field(..., pattern=r"^\d{4}-\d{2}$", description="封账年月 (如 2026-09)")
    force: bool = Field(False, description="遇到警告时是否强制封账")


# ==================== 6. 非标作业获利分析 (Job PnL) Schemas ====================

class JobVarianceDetail(BaseModel):
    cost_element: str = Field(..., description="成本要素 (直接材料/委外加工/直接人工/制造费用)")
    std_cost: float
    actual_cost: float
    variance_amount: float
    variance_rate: float
    analysis: str = Field(..., description="差异动因剖析")


class JobPnLStatementOut(BaseModel):
    job_no: str
    material_code: str
    material_name: str
    plan_qty: float
    completed_qty: float
    settlement_status: str

    # 收入与成本
    revenue_amount: float = Field(..., description="销售合同不含税收入")
    actual_cogs: float = Field(..., description="实际销售制造成本 (COGS)")
    gross_profit: float = Field(..., description="制造毛利额")
    gross_margin: float = Field(..., description="制造毛利率 (%)")

    # 成本构成占比 (%)
    material_ratio: float
    subcontract_ratio: float
    labor_ratio: float
    overhead_ratio: float

    # 差异明细分解
    variances: List[JobVarianceDetail] = []
