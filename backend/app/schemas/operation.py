from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class OperationBase(BaseModel):
    op_code: str
    op_name: str
    work_center: Optional[str] = "总装工段"
    standard_hours: Optional[float] = 1.0
    is_quality_check_point: Optional[bool] = False
    sort_order: Optional[int] = 1
    status: Optional[int] = 1
    notes: Optional[str] = None


class OperationCreate(OperationBase):
    pass


class OperationUpdate(BaseModel):
    op_name: Optional[str] = None
    work_center: Optional[str] = None
    standard_hours: Optional[float] = None
    is_quality_check_point: Optional[bool] = None
    sort_order: Optional[int] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class OperationOut(OperationBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class OperationOptionOut(BaseModel):
    id: int
    op_code: str
    op_name: str
    work_center: Optional[str] = None
    standard_hours: float = 1.0
    is_quality_check_point: bool = False
