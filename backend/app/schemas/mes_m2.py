from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.mes_m1 import OperationExecutionOut, TravelerOut


class AndonTriggerRequest(BaseModel):
    """车间工位发起安灯异常呼叫请求"""
    work_center_id: int = Field(..., description="呼叫发生的工位/工作中心ID")
    traveler_id: Optional[int] = Field(None, description="当前在制流转卡ID (可空)")
    operation_execution_id: Optional[int] = Field(None, description="当前工序执行记录ID (可空)")
    event_type: str = Field(default="EQUIPMENT", description="异常类别: MATERIAL, EQUIPMENT, QUALITY, TECHNICAL, SAFETY")
    severity: str = Field(default="URGENT", description="严重程度: NORMAL, URGENT, CRITICAL")
    title: str = Field(..., min_length=2, max_length=100, description="异常简要标题")
    description: Optional[str] = Field(None, description="详细故障/缺料/图纸疑问描述")


class AndonRespondRequest(BaseModel):
    """责任人现场接单响应请求"""
    notes: Optional[str] = Field(None, description="响应签到排查备注")


class AndonResolveRequest(BaseModel):
    """异常排除恢复消警请求"""
    solution: str = Field(..., min_length=2, description="根本原因分析与纠正处置措施")
    downtime_minutes: Optional[float] = Field(default=0.0, ge=0.0, description="累计影响工位停机时长 (分钟)")


class AndonEventOut(BaseModel):
    """安灯事件输出明细"""
    id: int
    event_no: str
    work_center_id: int
    work_center_code: Optional[str] = None
    work_center_name: Optional[str] = None
    traveler_id: Optional[int] = None
    traveler_no: Optional[str] = None
    operation_execution_id: Optional[int] = None
    operation_no: Optional[str] = None
    operation_name: Optional[str] = None
    event_type: str
    severity: str
    title: str
    description: Optional[str] = None
    status: str
    reporter_id: Optional[int] = None
    reporter_name: str
    responder_id: Optional[int] = None
    responder_name: Optional[str] = None
    response_time: Optional[datetime] = None
    resolved_by_id: Optional[int] = None
    resolved_by_name: Optional[str] = None
    resolve_time: Optional[datetime] = None
    solution: Optional[str] = None
    downtime_minutes: float
    escalation_level: int
    last_escalated_at: datetime
    dingtalk_task_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class StationCurrentContextOut(BaseModel):
    """工位机当前执行台账上下文"""
    work_center_id: int
    work_center_code: str
    work_center_name: str
    center_type: str
    status: str
    ip_address: Optional[str] = None
    active_traveler: Optional[TravelerOut] = None
    current_operation: Optional[OperationExecutionOut] = None
    queued_travelers: List[TravelerOut] = []
    active_andons: List[AndonEventOut] = []


class EwiInstructionOut(BaseModel):
    """EWI 电子作业指导书全息数据 (工艺指导 + 伴生 3D/PDF 图纸)"""
    operation_execution_id: int
    traveler_id: int
    traveler_no: str
    job_no: str
    serial_no: Optional[str] = None
    material_id: int
    material_code: str
    material_name: str
    material_spec: Optional[str] = None
    sequence: int
    operation_no: str
    operation_name: str
    standard_labor_hours: float
    description: Optional[str] = None
    is_quality_gate: bool = False
    drawing_code: Optional[str] = None
    drawing_url: Optional[str] = None           # 伴生 2D PDF 工程图
    model_3d_url: Optional[str] = None          # 伴生 3D GLB/STL 轻量化网格模型
    assigned_components: List[Dict[str, Any]] = [] # 工步分配物料
