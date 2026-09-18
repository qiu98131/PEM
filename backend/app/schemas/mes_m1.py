from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ==================== 1. 工作中心 (Work Center) Schema ====================
class WorkCenterBase(BaseModel):
    center_code: str = Field(..., description="工作中心/工位编码，如 WC-MACH-01")
    center_name: str = Field(..., description="工作中心名称")
    workshop: str = Field("机加车间", description="所属车间")
    work_center_type: str = Field("MACHINING", description="类型: MACHINING, ASSEMBLY, WELDING, ELECTRICAL, TESTING")
    capacity_hours_per_day: float = Field(16.0, ge=1.0, le=24.0, description="额定单日产能工时")
    default_operator_id: Optional[int] = Field(None, description="责任工位长用户ID")
    default_operator_name: Optional[str] = Field(None, description="责任工位长姓名")
    bound_equipment_ids: Optional[List[int]] = Field(default_factory=list, description="绑定设备ID清单")
    location_desc: Optional[str] = Field(None, description="车间物理位置描述")
    sort_code: int = Field(10, description="排序码")
    status: int = Field(1, description="状态: 1有效 0停用")
    notes: Optional[str] = Field(None, description="说明")


class WorkCenterCreate(WorkCenterBase):
    pass


class WorkCenterUpdate(BaseModel):
    center_name: Optional[str] = None
    workshop: Optional[str] = None
    work_center_type: Optional[str] = None
    capacity_hours_per_day: Optional[float] = None
    default_operator_id: Optional[int] = None
    default_operator_name: Optional[str] = None
    bound_equipment_ids: Optional[List[int]] = None
    location_desc: Optional[str] = None
    sort_code: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class WorkCenterOut(WorkCenterBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
    updated_at: datetime


# ==================== 2. 齐套性预检 (Kitting Check) Schema ====================
class KittingItemDetail(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    category: str
    required_qty: float
    current_stock: float
    warehouse_name: str
    is_sufficient: bool = Field(..., description="是否满足装配投料要求")


class KittingCheckResultOut(BaseModel):
    work_order_id: int
    work_order_no: str
    job_no: str
    material_id: int
    material_code: str
    material_name: str
    drawing_ready: bool = Field(..., description="受控工程图纸是否已归档发放")
    drawing_url: Optional[str] = None
    drawing_code: Optional[str] = None
    routing_ready: bool = Field(..., description="受控工艺路线是否已就绪")
    routing_name: Optional[str] = None
    items_total: int = Field(0, description="所需物料种类数")
    items_ready: int = Field(0, description="库存充裕满足的种类数")
    is_fully_kitted: bool = Field(..., description="综合判定是否全部齐套可以派工")
    kitting_details: List[KittingItemDetail] = Field(default_factory=list, description="物料齐套明细")
    summary_message: str


# ==================== 3. 电子流转卡 (Traveler) Schema ====================
class TravelerCreateRequest(BaseModel):
    work_order_id: int = Field(..., description="关联生产工单ID")
    serial_no: Optional[str] = Field(None, description="自定义单件序列号(不填则系统自动按规范派生)")
    force_release: bool = Field(False, description="是否在缺料预警下强制放行(需主管权限)")
    notes: Optional[str] = Field(None, description="派工批注")


class OperationExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    traveler_id: int
    sequence: int
    operation_no: str
    operation_name: str
    work_center_id: Optional[int] = None
    work_center_name: Optional[str] = None
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    equipment_id: Optional[int] = None
    equipment_name: Optional[str] = None
    clock_in_time: Optional[datetime] = None
    clock_out_time: Optional[datetime] = None
    setup_time_mins: float = 0.0
    runtime_mins: float = 0.0
    standard_labor_hours: float = 0.0
    planned_qty: float = 1.0
    good_qty: float = 0.0
    defect_qty: float = 0.0
    ewi_viewed: bool = False
    status: str
    notes: Optional[str] = None


class TravelerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    traveler_no: str
    work_order_id: int
    job_no: str
    material_id: int
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    material_spec: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    work_order_no: Optional[str] = None
    current_work_center_name: Optional[str] = None
    serial_no: Optional[str] = None
    planned_qty: float
    completed_qty: float
    scrap_qty: float
    current_operation_seq: int
    current_work_center_id: Optional[int] = None
    kitting_status: str
    status: str
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class TravelerDetailOut(TravelerOut):
    kitting_details: Optional[Dict[str, Any]] = None
    frozen_routing_snapshot: Optional[List[Dict[str, Any]]] = None
    executions: List[OperationExecutionOut] = Field(default_factory=list)


# ==================== 4. 工序开工与报工过站 Schema ====================
class OperationClockInRequest(BaseModel):
    operator_id: Optional[int] = Field(None, description="操作工人ID")
    operator_name: Optional[str] = Field(None, description="操作工人姓名")
    work_center_id: Optional[int] = Field(None, description="工作中心ID")
    equipment_id: Optional[int] = Field(None, description="加工设备ID")


class OperationReportRequest(BaseModel):
    good_qty: float = Field(..., ge=0.0, description="合格完工数量")
    defect_qty: float = Field(0.0, ge=0.0, description="次品报废数量")
    actual_runtime_mins: Optional[float] = Field(None, ge=0.0, description="实际加工工时分钟(若不填则按打卡自动计算)")
    setup_time_mins: Optional[float] = Field(0.0, ge=0.0, description="准备调试工时分钟")
    notes: Optional[str] = Field(None, description="报工说明")
