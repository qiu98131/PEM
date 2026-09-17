from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# ================== 客户主数据 Schemas ==================
class CustomerBase(BaseModel):
    customer_code: Optional[str] = None
    customer_name: str
    short_name: Optional[str] = None
    industry: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    status: Optional[int] = 1
    notes: Optional[str] = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    customer_name: Optional[str] = None
    short_name: Optional[str] = None
    industry: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class CustomerOut(CustomerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================== 供应商主数据 Schemas ==================
class SupplierBase(BaseModel):
    supplier_code: str
    supplier_name: str
    short_name: Optional[str] = None
    supplier_type: Optional[str] = "STANDARD_PARTS"
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    status: Optional[int] = 1
    notes: Optional[str] = None


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    supplier_name: Optional[str] = None
    short_name: Optional[str] = None
    supplier_type: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    email: Optional[str] = None
    address: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class SupplierOut(SupplierBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================== 库位储位 Schemas ==================
class StorageLocationBase(BaseModel):
    warehouse_id: int
    location_code: str
    location_name: str
    is_default: Optional[bool] = False
    status: Optional[int] = 1
    notes: Optional[str] = None


class StorageLocationCreate(StorageLocationBase):
    pass


class StorageLocationUpdate(BaseModel):
    location_code: Optional[str] = None
    location_name: Optional[str] = None
    is_default: Optional[bool] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class StorageLocationOut(StorageLocationBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================== 仓库主数据 Schemas ==================
class WarehouseBase(BaseModel):
    warehouse_code: str
    warehouse_name: str
    warehouse_type: Optional[str] = "RAW_AND_FINISHED"
    is_default: Optional[bool] = True
    manager_name: Optional[str] = None
    location_desc: Optional[str] = None
    status: Optional[int] = 1
    notes: Optional[str] = None


class WarehouseCreate(WarehouseBase):
    pass


class WarehouseUpdate(BaseModel):
    warehouse_name: Optional[str] = None
    warehouse_type: Optional[str] = None
    is_default: Optional[bool] = None
    manager_name: Optional[str] = None
    location_desc: Optional[str] = None
    status: Optional[int] = None
    notes: Optional[str] = None


class WarehouseOut(WarehouseBase):
    id: int
    storage_locations: List[StorageLocationOut] = []
    material_count: Optional[int] = 0
    total_stock_qty: Optional[float] = 0.0
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# 统一快捷下拉选项
class PartnerOptionOut(BaseModel):
    id: int
    code: str
    name: str
    short_name: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
