from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class PackingItem(BaseModel):
    item_name: str = Field(..., description="装箱品名，如 3DY400-60超高压试压泵成台")
    item_code: Optional[str] = Field(None, description="物料或图号编码")
    unit: str = Field("台", description="计量单位")
    qty: float = Field(1.0, description="装箱数量")
    box_no: Optional[str] = Field("1#箱", description="包装箱号")
    package_size: Optional[str] = Field(None, description="木箱外形尺寸 (如 1800x1200x1500mm)")
    gross_weight: Optional[float] = Field(None, description="毛重 (kg)")
    notes: Optional[str] = Field(None, description="箱内防护与辅件说明")


class ShippingCreate(BaseModel):
    job_no: str = Field(..., description="所属非标作业号 (如 T26012)")
    order_id: Optional[int] = Field(None, description="关联销售订单ID")
    project_id: Optional[int] = Field(None, description="关联项目台账ID")
    customer_name: str = Field(..., description="客户名称快照")
    contact_person: Optional[str] = Field(None, description="收货联系人")
    contact_phone: Optional[str] = Field(None, description="收货联系电话")
    shipping_address: Optional[str] = Field(None, description="收货详细地址")
    packing_items: Optional[List[PackingItem]] = Field(default_factory=list, description="装箱明细清单")
    carrier_name: Optional[str] = Field(None, description="承运物流/车牌")
    tracking_no: Optional[str] = Field(None, description="货运单号")
    driver_phone: Optional[str] = Field(None, description="随车司机电话")
    estimated_arrival_date: Optional[date] = Field(None, description="预计到达日期")
    notes: Optional[str] = Field(None, description="发货说明")


class ShippingUpdate(BaseModel):
    customer_name: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    shipping_address: Optional[str] = None
    packing_items: Optional[List[PackingItem]] = None
    carrier_name: Optional[str] = None
    tracking_no: Optional[str] = None
    driver_phone: Optional[str] = None
    estimated_arrival_date: Optional[date] = None
    notes: Optional[str] = None


class ShippingConfirm(BaseModel):
    carrier_name: str = Field(..., description="承运物流公司/专车车牌")
    tracking_no: str = Field(..., description="货运单号/车次流水")
    driver_phone: Optional[str] = Field(None, description="司机联系方式")
    ship_date: Optional[date] = Field(None, description="实际发货装车日期 (留空则默认为今日)")
    estimated_arrival_date: Optional[date] = Field(None, description="预计到货签收日期")
    notes: Optional[str] = Field(None, description="出库与装车备注")


class ShippingOut(BaseModel):
    id: int
    shipping_no: str
    job_no: str
    order_id: Optional[int] = None
    project_id: Optional[int] = None
    customer_name: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    shipping_address: Optional[str] = None
    packing_items: List[Any] = []
    carrier_name: Optional[str] = None
    tracking_no: Optional[str] = None
    driver_phone: Optional[str] = None
    ship_date: Optional[date] = None
    estimated_arrival_date: Optional[date] = None
    packager_id: Optional[int] = None
    packager_name: Optional[str] = None
    inspector_id: Optional[int] = None
    inspector_name: Optional[str] = None
    status: str
    dingtalk_notice_sent: bool
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
