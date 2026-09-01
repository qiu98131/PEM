from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import MaterialOut
from app.schemas.partner import CustomerOut


class ProjectBase(BaseModel):
    project_no: str
    name: str
    customer_id: Optional[int] = None
    customer: Optional[str] = None
    delivery_date: Optional[date] = None
    status: Optional[str] = "IN_PRODUCTION"
    total_amount: Optional[float] = 0.0
    target_material_id: Optional[int] = None
    bom_id: Optional[int] = None
    manager_name: Optional[str] = None
    notes: Optional[str] = None


class ProjectCreate(ProjectBase):
    pass


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    customer_id: Optional[int] = None
    customer: Optional[str] = None
    delivery_date: Optional[date] = None
    status: Optional[str] = None
    total_amount: Optional[float] = None
    target_material_id: Optional[int] = None
    bom_id: Optional[int] = None
    manager_name: Optional[str] = None
    notes: Optional[str] = None


class ProjectOut(ProjectBase):
    id: int
    target_material: Optional[MaterialOut] = None
    customer_rel: Optional[CustomerOut] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
