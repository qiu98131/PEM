from typing import List, Optional

from pydantic import BaseModel, Field


class WorkCenterOeeOut(BaseModel):
    """单工作中心/工位 OEE 稼动率详情"""
    work_center_id: int
    work_center_code: str
    work_center_name: str
    workshop: str
    status: str = Field("IDLE", description="状态: RUNNING, IDLE, FAULT, MAINTENANCE")
    availability: float = Field(..., description="时间可用率 (0-100)")
    performance: float = Field(..., description="性能表现率 (0-100)")
    quality: float = Field(..., description="质量合格率 (0-100)")
    oee: float = Field(..., description="综合设备稼动率 OEE (0-100)")
    current_traveler_no: Optional[str] = None
    current_job_no: Optional[str] = None
    current_item_name: Optional[str] = None
    current_operator_name: Optional[str] = None


class OeeSummaryOut(BaseModel):
    """车间全厂及各工位 OEE 综合统计"""
    overall_oee: float = Field(..., description="全厂综合 OEE 百分比")
    overall_availability: float = Field(..., description="全厂综合时间可用率")
    overall_performance: float = Field(..., description="全厂综合性能表现率")
    overall_quality: float = Field(..., description="全厂综合质量合格率")
    work_centers: List[WorkCenterOeeOut] = []


class ParetoItem(BaseModel):
    """停机根因帕累托单项"""
    reason_type: str
    reason_label: str
    event_count: int
    downtime_minutes: float
    percentage: float = Field(..., description="占总停机时长的百分比")
    cumulative_percentage: float = Field(..., description="累计百分比 (0-100%)")


class DowntimeParetoOut(BaseModel):
    """停机根因帕累托 80/20 分析"""
    total_downtime_minutes: float
    total_events_count: int
    items: List[ParetoItem] = []


class CockpitKpiOut(BaseModel):
    """车间核心 KPI 卡片指标"""
    active_work_orders_count: int = Field(0, description="在制排产工单数")
    active_travelers_count: int = Field(0, description="现场流转卡数")
    active_andon_count: int = Field(0, description="当前未消除安灯异常数")
    today_output_qty: float = Field(0.0, description="今日完工入库良品数")
    overall_oee: float = Field(0.0, description="车间综合 OEE 稼动率 (%)")
    on_time_delivery_rate: float = Field(100.0, description="工单按期交付履约率 (%)")


class DailyProductionTrendOut(BaseModel):
    """近 7 日生产趋势曲线"""
    dates: List[str] = []
    qualified_series: List[float] = []
    scrap_series: List[float] = []
    planned_series: List[float] = []


class OperatorRankingOut(BaseModel):
    """班组工人工时与绩效排行"""
    rank: int
    operator_name: str
    completed_ops_count: int
    total_work_minutes: float
    qualified_rate: float


class JobTrackingOut(BaseModel):
    """非标定制作业号在制监控卡片"""
    job_no: str = Field(..., description="非标作业号 (如 T26012, P26012)")
    work_order_no: str
    item_name: str
    item_code: str
    total_ops: int
    completed_ops: int
    progress_percent: float
    current_step: str
    current_work_center: str
    status: str
    due_time: Optional[str] = None
    is_delayed: bool = False


class CockpitSummaryOut(BaseModel):
    """车间数字化运营驾驶舱全息大屏聚合模型"""
    kpis: CockpitKpiOut
    oee_summary: OeeSummaryOut
    downtime_pareto: DowntimeParetoOut
    production_trend: DailyProductionTrendOut
    operator_rankings: List[OperatorRankingOut] = []
    job_trackings: List[JobTrackingOut] = []
