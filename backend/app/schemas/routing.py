from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------- 工步物料分配 Schemas ----------------
class RoutingStepMaterialBase(BaseModel):
    bom_item_id: int = Field(..., description="MBOM装配子项行ID")
    allocated_qty: float = Field(..., gt=0, description="该工步装配消耗定额数量")
    notes: Optional[str] = Field(None, max_length=255, description="工位装配要点 (如 紧固预紧力矩、配合公差、涂胶要求)")


class RoutingStepMaterialAssignItem(RoutingStepMaterialBase):
    pass


class RoutingStepMaterialAssignRequest(BaseModel):
    materials: List[RoutingStepMaterialAssignItem] = Field(..., description="要分配给该工序步骤的MBOM装配行清单")


class RoutingStepMaterialOut(RoutingStepMaterialBase):
    id: int
    routing_step_id: int
    child_material_id: Optional[int] = None
    child_material_code: Optional[str] = None
    child_material_name: Optional[str] = None
    child_material_spec: Optional[str] = None
    unit: Optional[str] = None
    is_wear_part: bool = False
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ---------------- 工步工序明细 Schemas ----------------
class RoutingStepBase(BaseModel):
    step_no: int = Field(..., ge=1, description="工序步骤序号 (推荐 10, 20, 30...)")
    operation_id: Optional[int] = Field(None, description="关联标准工序库ID")
    op_code: str = Field(..., min_length=1, max_length=50, description="工序编码快照 (如 OP-20-CNC)")
    op_name: str = Field(..., min_length=1, max_length=100, description="工序名称快照 (如 主阀体CNC精密机加)")
    work_center: Optional[str] = Field(None, max_length=50, description="所属工段/工作中心/设备机台组")
    setup_time: float = Field(0.0, ge=0, description="批次准备工时 (小时)")
    run_time: float = Field(0.5, ge=0, description="单件定额工时 (小时/件)")
    is_quality_gate: bool = Field(False, description="是否质量检验卡控门禁工序")
    sop_document_id: Optional[int] = Field(None, description="关联SOP标准作业指导书/工艺图纸ID")
    description: Optional[str] = Field(None, description="工艺操作指导、公差技术要求与刀具夹具说明")


class RoutingStepCreate(RoutingStepBase):
    pass


class RoutingStepUpdate(BaseModel):
    step_no: Optional[int] = Field(None, ge=1)
    operation_id: Optional[int] = None
    op_code: Optional[str] = Field(None, min_length=1, max_length=50)
    op_name: Optional[str] = Field(None, min_length=1, max_length=100)
    work_center: Optional[str] = Field(None, max_length=50)
    setup_time: Optional[float] = Field(None, ge=0)
    run_time: Optional[float] = Field(None, ge=0)
    is_quality_gate: Optional[bool] = None
    sop_document_id: Optional[int] = None
    description: Optional[str] = None


class RoutingStepOut(RoutingStepBase):
    id: int
    routing_id: int
    created_at: Optional[datetime] = None
    materials: List[RoutingStepMaterialOut] = []

    model_config = ConfigDict(from_attributes=True)


# ---------------- 工艺路线主表 Schemas ----------------
class RoutingHeaderBase(BaseModel):
    material_id: int = Field(..., description="目标加工/装配母件物料ID")
    bom_id: Optional[int] = Field(None, description="绑定的制造BOM (MBOM) ID")
    routing_code: str = Field(..., min_length=2, max_length=50, description="工艺路线单据编码 (如 RT-CP-JT75-120-35-V1.0)")
    routing_name: str = Field(..., min_length=2, max_length=100, description="工艺路线名称")
    version: str = Field("V1.0", max_length=20, description="工艺版本号")
    notes: Optional[str] = Field(None, description="工艺编制总说明与指导要求")


class RoutingHeaderCreate(RoutingHeaderBase):
    steps: Optional[List[RoutingStepCreate]] = Field(default_factory=list, description="初始工序步骤清单")


class RoutingHeaderUpdate(BaseModel):
    routing_name: Optional[str] = Field(None, min_length=2, max_length=100)
    bom_id: Optional[int] = None
    notes: Optional[str] = None


class RoutingHeaderOut(RoutingHeaderBase):
    id: int
    status: str
    is_current_effective: bool
    total_setup_time: float
    total_run_time: float
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    material_category: Optional[str] = None
    bom_version: Optional[str] = None
    bom_type: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    steps: List[RoutingStepOut] = []

    model_config = ConfigDict(from_attributes=True)


class RoutingReviseRequest(BaseModel):
    new_version: str = Field(..., min_length=2, max_length=20, description="新工艺版本号 (如 V1.1, V2.0)")
    notes: Optional[str] = Field(None, description="改版升级说明与变更背景")


# ---------------- MBOM 工位分配完整度检查 ----------------
class RoutingAllocationCheckItem(BaseModel):
    bom_item_id: int
    material_id: int
    material_code: str
    material_name: str
    material_spec: Optional[str] = None
    unit: str
    mbom_qty: float
    allocated_qty: float
    remaining_qty: float
    is_fully_allocated: bool
    assigned_steps: List[dict] = []


class RoutingAllocationCheckResult(BaseModel):
    routing_id: int
    bom_id: Optional[int] = None
    total_bom_items: int
    fully_allocated_items: int
    partially_allocated_items: int
    unallocated_items: int
    allocation_rate: float
    items: List[RoutingAllocationCheckItem] = []
