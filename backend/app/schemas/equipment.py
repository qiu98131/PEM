from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict

from app.schemas.material import MaterialOut
from app.schemas.service_kit import ServiceKitOut


class EquipmentAssetBase(BaseModel):
    serial_no: str
    asset_name: str
    material_id: int
    bom_id: int
    customer_name: Optional[str] = None
    manufacture_date: Optional[date] = None
    commissioning_date: Optional[date] = None
    running_hours: Optional[float] = 0.0
    status: Optional[str] = "RUNNING"  # RUNNING, MAINTENANCE, RETIRED
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    notes: Optional[str] = None
    job_no: Optional[str] = None
    sales_order_id: Optional[int] = None
    customer_id: Optional[int] = None
    shipping_order_id: Optional[int] = None
    technical_agreement_id: Optional[int] = None
    install_address: Optional[str] = None
    ship_date: Optional[date] = None
    warranty_months: Optional[int] = 12
    warranty_ship_cap_months: Optional[int] = 18
    control_mode: Optional[str] = None
    control_os: Optional[str] = "WINDOWS"
    local_db_type: Optional[str] = "MYSQL"


class EquipmentAssetCreate(EquipmentAssetBase):
    pass


class EquipmentAssetUpdate(BaseModel):
    asset_name: Optional[str] = None
    customer_name: Optional[str] = None
    manufacture_date: Optional[date] = None
    commissioning_date: Optional[date] = None
    status: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    notes: Optional[str] = None
    job_no: Optional[str] = None
    install_address: Optional[str] = None
    ship_date: Optional[date] = None
    warranty_months: Optional[int] = None
    warranty_ship_cap_months: Optional[int] = None
    calibration_instruments: Optional[List[Dict[str, Any]]] = None
    control_mode: Optional[str] = None
    control_os: Optional[str] = None
    local_db_type: Optional[str] = None


class EquipmentRunningHoursUpdate(BaseModel):
    running_hours: float
    notes: Optional[str] = None


class EquipmentAssetOut(EquipmentAssetBase):
    id: int
    qr_token: str
    warranty_start_date: Optional[date] = None
    warranty_end_date: Optional[date] = None
    warranty_status: str = "PRE_ACTIVATED"
    calibration_instruments: Optional[List[Dict[str, Any]]] = []
    remote_enabled: bool = False
    device_key: Optional[str] = None
    agent_version: Optional[str] = None
    control_sw_version: Optional[str] = None
    online_status: str = "OFFLINE"
    last_heartbeat_at: Optional[datetime] = None
    last_telemetry_snapshot: Optional[Dict[str, Any]] = None
    material: Optional[MaterialOut] = None
    bom_code: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None
    is_deleted: bool = False

    model_config = ConfigDict(from_attributes=True)


class WearPartHealthStatus(BaseModel):
    material_id: int
    code: str
    name: str
    category: str
    spec: Optional[str] = None
    assembly_qty: float
    unit: str
    is_wear_part: bool
    rated_lifespan_hours: float
    current_running_hours: float
    remaining_hours: float
    wear_ratio: float  # 0.0 ~ 100.0%
    health_status: str  # HEALTHY(健康正常), WARNING(临近维保), EXPIRED(超期服役告警)
    failure_mode: Optional[str] = None
    maintenance_guide: Optional[str] = None


class RecommendedServiceKit(BaseModel):
    kit_id: int
    kit_code: str
    kit_name: str
    maintenance_level: str
    interval_hours: float
    suggested_price: float
    match_reason: str
    included_parts: List[str] = []


class EquipmentHealthAnalysisResponse(BaseModel):
    asset_id: int
    serial_no: str
    asset_name: str
    material_code: str
    material_name: str
    running_hours: float
    health_score: int  # 0 ~ 100 分
    overall_status: str  # HEALTHY, WARNING, CRITICAL
    total_wear_parts: int
    healthy_count: int
    warning_count: int
    expired_count: int
    wear_parts: List[WearPartHealthStatus] = []
    recommended_kits: List[RecommendedServiceKit] = []


class EquipmentPublicProfileResponse(BaseModel):
    serial_no: str
    asset_name: str
    material_code: str
    material_name: str
    spec: Optional[str] = None
    customer_name: Optional[str] = None
    manufacture_date: Optional[str] = None
    commissioning_date: Optional[str] = None
    running_hours: float
    status: str
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    health_score: int
    overall_status: str
    wear_parts_count: int
    wear_parts: List[WearPartHealthStatus] = []
    available_kits: List[ServiceKitOut] = []
