from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import MaterialOut


class ServiceKitItemBase(BaseModel):
    material_id: int
    quantity: float = 1.0
    unit: Optional[str] = "件"
    is_critical: Optional[bool] = True
    notes: Optional[str] = None


class ServiceKitItemCreate(ServiceKitItemBase):
    pass


class ServiceKitItemOut(ServiceKitItemBase):
    id: int
    kit_id: int
    material: Optional[MaterialOut] = None
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class ServiceKitBase(BaseModel):
    kit_code: str
    kit_name: str
    target_material_id: Optional[int] = None
    maintenance_level: Optional[str] = "MINOR"  # MINOR, MEDIUM, MAJOR, SPECIAL
    interval_hours: float = 300.0
    suggested_price: Optional[float] = 0.0
    status: Optional[str] = "RELEASED"
    description: Optional[str] = None


class ServiceKitCreate(ServiceKitBase):
    items: List[ServiceKitItemBase] = []


class ServiceKitUpdate(BaseModel):
    kit_name: Optional[str] = None
    target_material_id: Optional[int] = None
    maintenance_level: Optional[str] = None
    interval_hours: Optional[float] = None
    suggested_price: Optional[float] = None
    status: Optional[str] = None
    description: Optional[str] = None
    items: Optional[List[ServiceKitItemBase]] = None


class ServiceKitOut(ServiceKitBase):
    id: int
    target_material: Optional[MaterialOut] = None
    items: List[ServiceKitItemOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)
