from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.pressure_test import PressureTestOut


# ==================== 1. 质量门禁 (Quality Gate) 检验模型 ====================
class QualityInspectionCreateRequest(BaseModel):
    """录入工序质量门禁检验结果请求"""
    traveler_id: int = Field(..., description="流转卡ID")
    operation_execution_id: int = Field(..., description="工步执行记录ID")
    inspection_type: str = Field(default="FINAL", description="检验类型: FIRST_PIECE首检, IN_PROCESS过程巡检, FINAL终检门禁")
    check_result: str = Field(default="PASS", description="检验结论: PASS合格, FAIL不合格, CONCESSION特采让步")
    measured_data: Optional[Dict[str, Any]] = Field(default=None, description="关键受压尺寸实测公差键值对 (如外径、粗糙度、同轴度)")
    sample_qty: float = Field(default=1.0, ge=0.1, description="抽样数量")
    good_qty: float = Field(default=1.0, ge=0.0, description="合格数量")
    defect_qty: float = Field(default=0.0, ge=0.0, description="不良品数量")
    defect_reason: Optional[str] = Field(None, description="不良根因说明")
    disposition: Optional[str] = Field(None, description="处置结论 (返工/报废/让步放行)")
    notes: Optional[str] = Field(None, description="检验补充备忘")


class QualityInspectionOut(BaseModel):
    """质量门禁检验单详细输出"""
    id: int
    inspection_no: str
    traveler_id: int
    operation_execution_id: int
    operation_no: Optional[str] = None
    operation_name: Optional[str] = None
    work_center_id: Optional[int] = None
    work_center_name: Optional[str] = None
    inspection_type: str
    check_result: str
    measured_data: Optional[Dict[str, Any]] = None
    sample_qty: float
    good_qty: float
    defect_qty: float
    defect_reason: Optional[str] = None
    disposition: Optional[str] = None
    inspector_id: Optional[int] = None
    inspector_name: str
    inspection_time: datetime
    dingtalk_task_id: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== 2. 装配谱系 (As-Built Genealogy) 模型 ====================
class AsBuiltAssembleRequest(BaseModel):
    """整机装配扫码上件录入请求"""
    traveler_id: int = Field(..., description="装配流转卡ID")
    operation_execution_id: Optional[int] = Field(None, description="装配工步执行ID")
    component_code: str = Field(..., description="零部件物料编码")
    lot_no: Optional[str] = Field(None, description="投入原材料/外购批次号")
    component_serial_no: Optional[str] = Field(None, description="关键件唯一序列号SN (如高压电机SN、阀体SN)")
    assembled_qty: float = Field(default=1.0, ge=0.01, description="装配消耗数量")
    notes: Optional[str] = Field(None, description="装配特征记录 (如预紧力矩、润滑油脂批号)")


class AsBuiltGenealogyOut(BaseModel):
    """实际装配谱系明细输出"""
    id: int
    traveler_id: int
    operation_execution_id: Optional[int] = None
    parent_serial_no: str
    component_material_id: int
    component_code: str
    component_name: str
    component_spec: Optional[str] = None
    lot_no: Optional[str] = None
    component_serial_no: Optional[str] = None
    assembled_qty: float
    operator_id: Optional[int] = None
    operator_name: str
    assembly_time: datetime
    notes: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================== 3. 全息正反向质量与数字产品履历 (Digital Product Passport) ====================
class ProductGenealogyTraceOut(BaseModel):
    """全息产品履历档案 (对标西门子电子设备批记录 eBR)"""
    serial_no: str                              # 成台序列号 / 零件条码
    job_no: str                                 # 所属非标作业号
    material_code: str                          # 成品/零部件编码
    material_name: str                          # 物料名称
    material_spec: Optional[str] = None         # 规格型号
    traveler_no: str                            # 生产流转卡号
    traveler_status: str                        # 流转状态
    work_order_no: str                          # 关联生产工单号
    assembled_components: List[AsBuiltGenealogyOut] = [] # 实际装配关键件谱系
    quality_inspections: List[QualityInspectionOut] = []  # 全工序质量门禁与实测公差
    pressure_tests: List[PressureTestOut] = []            # PLC 高频压力测试时序曲线档案
