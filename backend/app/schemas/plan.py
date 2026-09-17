from datetime import date, datetime
from typing import Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class MpsVersionBase(BaseModel):
    title: str = Field(..., max_length=150, description="计划主题")
    plan_weeks: int = Field(8, ge=1, le=52, description="计划周期窗口周数")
    start_date: date = Field(..., description="计划窗口起始周一")
    notes: Optional[str] = Field(None, description="说明备注")


class MpsVersionCreate(BaseModel):
    version_no: Optional[str] = Field(None, max_length=50, description="MPS版本号，不传则自动生成")
    title: str = Field(..., max_length=150, description="计划主题")
    plan_weeks: int = Field(8, ge=1, le=52, description="计划周期窗口周数")
    start_date: date = Field(..., description="计划窗口起始周一")
    notes: Optional[str] = Field(None, description="说明备注")


class MpsVersionUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=150, description="计划主题")
    notes: Optional[str] = Field(None, description="说明备注")


class MpsLineOut(BaseModel):
    id: int
    version_id: int
    job_no: Optional[str] = None
    project_id: Optional[int] = None
    order_id: Optional[int] = None
    schedule_id: Optional[int] = None
    material_id: int
    material_code: str
    material_name: str
    bucket_date: date
    week_num: int
    source_type: str
    demand_qty: float
    produce_qty: float
    pir_qty: float
    status: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MpsLineUpdateItem(BaseModel):
    id: int = Field(..., description="明细行ID")
    produce_qty: Optional[float] = Field(None, ge=0, description="调整后的计划产出量")
    bucket_date: Optional[date] = Field(None, description="调整后的周桶起始日期")
    week_num: Optional[int] = Field(None, ge=1, description="调整后的周次")
    notes: Optional[str] = Field(None, description="备注")


class MpsLineBatchUpdateRequest(BaseModel):
    lines: List[MpsLineUpdateItem] = Field(..., description="待更新的明细列表")


class MpsVersionOut(BaseModel):
    id: int
    version_no: str
    title: str
    plan_weeks: int
    start_date: date
    end_date: date
    status: str
    approve_flow_id: Optional[int] = None
    published_at: Optional[datetime] = None
    published_by_user_id: Optional[int] = None
    published_by_name: Optional[str] = None
    notes: Optional[str] = None
    total_lines: int = 0
    total_demand_qty: float = 0.0
    total_produce_qty: float = 0.0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class WorkCenterLoad(BaseModel):
    work_center: str = Field(..., description="关键工作中心名称 (总装/试压台)")
    required_hours: float = Field(..., description="周桶需用工时定额合计")
    available_hours: float = Field(..., description="周桶可用基准工时合计")
    load_rate: float = Field(..., description="工时负荷率 (required/available)")
    is_overload: bool = Field(..., description="是否超载告警 (>85%)")


class MpsBoardWeekSummary(BaseModel):
    week_num: int
    bucket_date: date
    end_date: date
    total_demand: float
    total_produce: float
    loads: List[WorkCenterLoad]
    is_any_overload: bool


class MpsBoardItemRow(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    job_no: Optional[str] = None
    source_type: str
    weekly_demands: Dict[str, float] = Field(default_factory=dict, description="周次对应毛需求量")
    weekly_produces: Dict[str, float] = Field(default_factory=dict, description="周次对应计划产出量")
    line_ids: Dict[str, int] = Field(default_factory=dict, description="周次对应明细行ID")


class MpsBoardOut(BaseModel):
    version: MpsVersionOut
    weeks: List[MpsBoardWeekSummary]
    matrix: List[MpsBoardItemRow]


class MpsVersionDiffItem(BaseModel):
    job_no: Optional[str] = None
    material_code: str
    material_name: str
    diff_type: str = Field(..., description="差异类型: ADDED(新增), REMOVED(移除), QTY_CHANGED(数量变动), WEEK_SHIFTED(周次挪动), UNCHANGED(无变化)")
    base_week: Optional[int] = None
    base_qty: Optional[float] = None
    compare_week: Optional[int] = None
    compare_qty: Optional[float] = None
    notes: Optional[str] = None


class MpsVersionDiffOut(BaseModel):
    base_version_no: str
    compare_version_no: str
    diff_items: List[MpsVersionDiffItem]
    total_changes: int


# ===================== MRP 物料需求计划 Schema =====================

class MrpRunCreate(BaseModel):
    mps_version_id: Optional[int] = Field(None, description="关联MPS版本ID，不传则自动选用最新发布版本")
    scope: str = Field("ALL", description="运行范围: ALL(全厂发布需求), JOB(单作业号过滤)")
    job_no: Optional[str] = Field(None, description="非标作业号过滤 (scope='JOB' 时必填)")
    as_of_date: Optional[date] = Field(None, description="计划基准日，默认为今日")
    lot_rule: str = Field("LFL", description="默认批量规则: LFL(批对批), MOQ(最小起订量), INCREMENT(增量倍数凑整)")
    consider_safety_stock: bool = Field(True, description="计算净需求时是否补足安全库存")
    param_json: Optional[Dict] = Field(default_factory=dict, description="额外扩展参数")


class LlcSnapshotOut(BaseModel):
    material_id: int
    material_code: str
    llc_level: int
    calculated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MrpSuggestionOut(BaseModel):
    id: int
    run_id: int
    suggest_no: str
    job_no: Optional[str] = None
    project_id: Optional[int] = None
    order_id: Optional[int] = None
    material_id: int
    material_code: str
    material_name: str
    suggest_type: str = Field(..., description="建议类型: PUR(采购建议), PRO(生产工单建议)")
    bom_level: int = Field(0, description="BOM展开层级")
    parent_material_id: Optional[int] = None
    parent_material_code: Optional[str] = None
    parent_material_name: Optional[str] = None
    parent_suggestion_id: Optional[int] = None
    gross_demand: float
    stock_available: float
    stock_reserved: float
    stock_in_transit: float
    safety_stock: float
    net_demand: float
    suggest_qty: float
    lot_rule: str
    need_date: date
    start_date: date
    lead_time_days: int
    source_type: str
    source_id: Optional[int] = None
    is_firm: bool
    conflict_flag: bool
    status: str
    converted_to: Optional[str] = None
    converted_doc_id: Optional[int] = None
    converted_doc_no: Optional[str] = None
    notes: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MrpRunOut(BaseModel):
    id: int
    run_no: str
    mps_version_id: Optional[int] = None
    scope: str
    job_no: Optional[str] = None
    as_of_date: date
    param_json: Optional[Dict] = None
    status: str
    total_suggestions: int
    duration_ms: int
    error_msg: Optional[str] = None
    triggered_by_user_id: Optional[int] = None
    triggered_by_name: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class MrpPeggingNode(BaseModel):
    suggestion_id: int
    suggest_no: str
    material_id: int
    material_code: str
    material_name: str
    suggest_type: str
    bom_level: int
    suggest_qty: float
    need_date: date
    start_date: date
    job_no: Optional[str] = None
    source_type: str
    parent: Optional["MrpPeggingNode"] = None


class MrpConvertRequest(BaseModel):
    suggestion_ids: List[int] = Field(..., description="待转化的建议ID列表")
    target_type: Optional[str] = Field(None, description="强制指定转化目标: PR, WORK_ORDER；默认按建议类型自动判断")


class MrpConvertResultItem(BaseModel):
    suggestion_id: int
    suggest_no: str
    target_type: str
    converted_doc_id: Optional[int] = None
    converted_doc_no: str
    status: str
    notes: Optional[str] = None


class MrpConvertResult(BaseModel):
    success_count: int
    failed_count: int
    items: List[MrpConvertResultItem]

