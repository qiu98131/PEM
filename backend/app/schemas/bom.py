from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from app.schemas.material import MaterialOut


class BOMItemBase(BaseModel):
    child_material_id: int
    quantity: float = 1.0
    position_no: Optional[str] = None
    process_notes: Optional[str] = None

class BOMItemCreate(BOMItemBase):
    pass

class BOMItemOut(BOMItemBase):
    id: int
    bom_id: int
    child_material: Optional[MaterialOut] = None
    class Config:
        from_attributes = True

class BOMHeaderBase(BaseModel):
    bom_code: str
    material_id: int
    version: Optional[str] = "V1.0"
    status: Optional[str] = "RELEASED"
    notes: Optional[str] = None

class BOMHeaderCreate(BOMHeaderBase):
    items: List[BOMItemCreate] = []

class BOMHeaderOut(BOMHeaderBase):
    id: int
    material: Optional[MaterialOut] = None
    items: List[BOMItemOut] = []
    created_at: datetime
    updated_at: datetime
    class Config:
        from_attributes = True
