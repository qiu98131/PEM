from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel


class PressureTestBase(BaseModel):
    sn_code: str
    project_id: Optional[int] = None
    work_order_id: Optional[int] = None
    test_type: Optional[str] = "水压耐压/爆破试验"
    target_pressure_mpa: float
    hold_time_seconds: Optional[int] = 300
    allow_drop_mpa: Optional[float] = 0.5
    actual_max_pressure: float
    actual_drop_mpa: Optional[float] = 0.0
    result: Optional[str] = "PASS"
    curve_data: Optional[Any] = None
    operator_name: str
    inspector_name: Optional[str] = None
    notes: Optional[str] = None

class PressureTestCreate(PressureTestBase):
    pass

class PressureTestOut(PressureTestBase):
    id: int
    cert_no: Optional[str] = None
    test_time: datetime
    created_at: datetime
    class Config:
        from_attributes = True
