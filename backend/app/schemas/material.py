from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.core.response import PageResult


class MaterialBase(BaseModel):
    code: str
    name: str
    spec: Optional[str] = None
    category: Optional[str] = "SELF_MADE"
    unit: Optional[str] = "件"
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    stock_qty: Optional[float] = 0.0
    safety_stock: Optional[float] = 0.0
    cost_price: Optional[float] = 0.0
    status: Optional[int] = 1
    version: Optional[int] = 1
    notes: Optional[str] = None

class MaterialCreate(MaterialBase):
    pass

class MaterialUpdate(BaseModel):
    name: Optional[str] = None
    spec: Optional[str] = None
    category: Optional[str] = None
    unit: Optional[str] = None
    material_type: Optional[str] = None
    pressure_rating: Optional[str] = None
    drawing_no: Optional[str] = None
    drawing_url: Optional[str] = None
    stock_qty: Optional[float] = None
    safety_stock: Optional[float] = None
    cost_price: Optional[float] = None
    status: Optional[int] = None
    version: Optional[int] = None
    notes: Optional[str] = None

class MaterialOut(MaterialBase):
    id: int
    created_at: datetime
    updated_at: datetime
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)

class MaterialPageResult(PageResult[MaterialOut]):
    pass
