from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class CommissioningTestItem(BaseModel):
    item_name: str = Field(..., description="测试检验项目名称，如 电机正反转与相序确认")
    category: str = Field("MECHANICAL", description="测试分类: MECHANICAL(机械), ELECTRICAL(电气自动化), HYDRAULIC(液压管路), SAFETY(安全急停)")
    standard: str = Field(..., description="设计标准与技术协议验收指标")
    actual: Optional[str] = Field(None, description="现场实测值/运行现象")
    result: str = Field("PENDING", description="单项结论: PENDING, PASS, FAIL")
    notes: Optional[str] = Field(None, description="异常或整改说明")


class CommissioningCreate(BaseModel):
    job_no: str = Field(..., description="所属非标作业号 (如 T26012)")
    project_id: Optional[int] = Field(None, description="关联项目台账ID")
    work_order_id: Optional[int] = Field(None, description="关联总装工单ID")
    title: str = Field(..., description="联机调试主题")
    test_items: Optional[List[CommissioningTestItem]] = Field(default_factory=list, description="调试项清单")
    mech_engineer_id: Optional[int] = Field(None, description="机械工程师用户ID")
    mech_engineer_name: Optional[str] = Field(None, description="机械工程师姓名")
    elec_engineer_id: Optional[int] = Field(None, description="自动化工程师用户ID")
    elec_engineer_name: Optional[str] = Field(None, description="自动化工程师姓名")
    notes: Optional[str] = Field(None, description="调试环境与要求")


class CommissioningUpdate(BaseModel):
    title: Optional[str] = None
    test_items: Optional[List[CommissioningTestItem]] = None
    notes: Optional[str] = None
    attachments: Optional[List[Any]] = None


class CommissioningMechSign(BaseModel):
    mech_status: str = Field(..., description="机械调试判定: PASS, FAIL")
    mech_notes: Optional[str] = Field(None, description="机械调试实测记录与技术说明")


class CommissioningElecSign(BaseModel):
    elec_status: str = Field(..., description="电气自动化调试判定: PASS, FAIL")
    elec_notes: Optional[str] = Field(None, description="电气调试实测记录与技术说明")


class CommissioningOut(BaseModel):
    id: int
    comm_no: str
    job_no: str
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    title: str
    test_items: List[Any] = []
    mech_engineer_id: Optional[int] = None
    mech_engineer_name: Optional[str] = None
    mech_status: str
    mech_notes: Optional[str] = None
    mech_sign_time: Optional[datetime] = None
    elec_engineer_id: Optional[int] = None
    elec_engineer_name: Optional[str] = None
    elec_status: str
    elec_notes: Optional[str] = None
    elec_sign_time: Optional[datetime] = None
    overall_result: str
    status: str
    notes: Optional[str] = None
    attachments: Optional[List[Any]] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
