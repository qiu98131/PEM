from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel

from app.schemas.material import MaterialOut


class ProjectBase(BaseModel):
    project_no: str
    name: str
    customer: str
    delivery_date: Optional[date] = None
    status: Optional[str] = "IN_PRODUCTION"
    total_amount: Optional[float] = 0.0
    target_material_id: Optional[int] = None
    bom_id: Optional[int] = None
    manager_name: Optional[str] = None
    notes: Optional[str] = None

class ProjectCreate(ProjectBase):
    pass

class ProjectOut(ProjectBase):
    id: int
    target_material: Optional[MaterialOut] = None
    created_at: datetime
    class Config:
        from_attributes = True
