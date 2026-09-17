from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict

from app.core.response import PageResult


class StockMovementBase(BaseModel):
    material_id: int
    movement_type: str  # IN_PURCHASE, OUT_WORK_ORDER, IN_FINISH_GOODS, IN_RETURN, OUT_SCRAP, ADJUST_IN, ADJUST_OUT, INITIAL_STOCK
    quantity: float     # 移动数量 (入库为正数，出库为负数，或绝对值)
    unit: Optional[str] = "件"
    source_doc_type: Optional[str] = None  # WORK_ORDER, PURCHASE_ORDER, STOCKTAKING, INITIAL_STOCK
    source_doc_no: Optional[str] = None
    warehouse_location: Optional[str] = "A-01-01"
    batch_no: Optional[str] = None
    notes: Optional[str] = None


class StockMovementCreate(StockMovementBase):
    movement_no: Optional[str] = None
    movement_time: Optional[datetime] = None


class StockMovementOut(BaseModel):
    id: int
    movement_no: str
    material_id: int
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    movement_type: str
    quantity: float
    unit: str
    before_stock: float
    after_stock: float
    source_doc_type: Optional[str] = None
    source_doc_no: Optional[str] = None
    warehouse_location: Optional[str] = None
    batch_no: Optional[str] = None
    operator_id: Optional[int] = None
    operator_name: Optional[str] = None
    movement_time: datetime
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MaterialInventoryItemOut(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    category: Optional[str] = None
    spec: Optional[str] = None
    unit: str
    current_stock: float
    safety_stock: float
    stock_status: str  # NORMAL, LOW, EMPTY
    cost_price: Optional[float] = 0.0
    total_value: Optional[float] = 0.0
    warehouse_name: Optional[str] = None
    warehouse_location: Optional[str] = None


class InventorySummaryStats(BaseModel):
    total_categories: int
    total_stock_count: float
    low_stock_count: int
    empty_stock_count: int


class MaterialStockSummaryOut(BaseModel):
    material_id: int
    material_code: str
    material_name: str
    unit: str
    current_stock: float
    total_in: float
    total_out: float
    recent_movements: List[StockMovementOut] = []


class StockMovementPageResult(PageResult[StockMovementOut]):
    pass
