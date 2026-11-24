from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class ServiceStaffOut(BaseModel):
    id: int
    username: str
    name: str
    department: Optional[str] = None
    position_name: Optional[str] = None
    mobile: Optional[str] = None
    dingtalk_userid: Optional[str] = None
    is_after_sales_role: bool = False


class AssetFromShippingCreate(BaseModel):
    serial_no: Optional[str] = Field(None, description="出厂序列号，留空自动按发货单生成")
    asset_name: Optional[str] = Field(None, description="设备资产名称，留空取订单首行产品名称")
    material_id: Optional[int] = Field(None, description="整机物料ID，留空自动从作业号/订单匹配")
    bom_id: Optional[int] = Field(None, description="出厂制造MBOM ID，留空自动匹配生效MBOM")
    manufacture_date: Optional[date] = None
    install_address: Optional[str] = None
    contact_person: Optional[str] = None
    contact_phone: Optional[str] = None
    control_mode: Optional[str] = "PYTHON_DESKTOP"
    control_os: Optional[str] = "WINDOWS"
    local_db_type: Optional[str] = "MYSQL"
    notes: Optional[str] = None


class AsmInstallationCreate(BaseModel):
    asset_id: int
    shipping_order_id: Optional[int] = None
    engineer_id: Optional[int] = None
    approver_id: Optional[int] = Field(None, description="指定售后服务审批人ID")
    arrival_date: Optional[date] = None
    install_start_date: Optional[date] = None
    site_conditions: Optional[Dict[str, Any]] = Field(default_factory=dict)
    commissioning_items: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    pressure_retest_data: Optional[Dict[str, Any]] = Field(default_factory=dict)
    training_completed: bool = False
    trainee_names: Optional[str] = None
    notes: Optional[str] = None


class AsmInstallationUpdate(BaseModel):
    engineer_id: Optional[int] = None
    approver_id: Optional[int] = None
    arrival_date: Optional[date] = None
    install_start_date: Optional[date] = None
    site_conditions: Optional[Dict[str, Any]] = None
    commissioning_items: Optional[List[Dict[str, Any]]] = None
    pressure_retest_data: Optional[Dict[str, Any]] = None
    training_completed: Optional[bool] = None
    trainee_names: Optional[str] = None
    customer_sign_image: Optional[str] = None
    acceptance_report_files: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class AsmInstallationPassRequest(BaseModel):
    sat_pass_date: Optional[date] = Field(None, description="终验收合格日期，默认今日")
    approver_id: Optional[int] = Field(None, description="指定售后服务审批人ID")
    pressure_retest_data: Optional[Dict[str, Any]] = None
    training_completed: Optional[bool] = None
    trainee_names: Optional[str] = None
    customer_sign_image: Optional[str] = None
    acceptance_report_files: Optional[List[Dict[str, Any]]] = None
    notes: Optional[str] = None


class AsmInstallationOut(BaseModel):
    id: int
    sat_no: str
    asset_id: int
    serial_no: Optional[str] = None
    asset_name: Optional[str] = None
    shipping_order_id: Optional[int] = None
    job_no: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: str
    engineer_id: Optional[int] = None
    engineer_name: Optional[str] = None
    approver_id: Optional[int] = None
    approver_name: Optional[str] = None
    arrival_date: Optional[date] = None
    install_start_date: Optional[date] = None
    sat_pass_date: Optional[date] = None
    site_conditions: Optional[Dict[str, Any]] = {}
    commissioning_items: List[Dict[str, Any]] = []
    pressure_retest_data: Optional[Dict[str, Any]] = {}
    training_completed: bool = False
    trainee_names: Optional[str] = None
    customer_sign_image: Optional[str] = None
    acceptance_report_files: Optional[List[Dict[str, Any]]] = []
    status: str
    active_dingtalk_todo_id: Optional[str] = None
    notes: Optional[str] = None
    warranty_start_date: Optional[date] = None
    warranty_end_date: Optional[date] = None
    warranty_status: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AsmTicketCreate(BaseModel):
    asset_id: int
    source_channel: str = "INTERNAL_CALL"
    reporter_name: str
    reporter_phone: Optional[str] = None
    fault_category: str = "HYDRAULIC_END"
    fault_sub_type: Optional[str] = None
    fault_desc: str
    fault_attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    running_hours_at_report: Optional[float] = None
    urgency_level: str = "NORMAL"
    service_mode: str = "REMOTE_SUPPORT"
    assignee_id: Optional[int] = Field(None, description="建单时直接指派售后服务人员ID(选填)")
    liability_approver_id: Optional[int] = Field(None, description="指定售后服务定责人ID(选填)")


class AsmTicketDispatchRequest(BaseModel):
    assignee_id: int = Field(..., description="指派的售后服务工程师ID")
    service_mode: Optional[str] = None
    urgency_level: Optional[str] = None
    notes: Optional[str] = None


class AsmTicketLogCreate(BaseModel):
    action_type: str = "WORK_LOG"
    content: str
    location_text: Optional[str] = None
    work_hours: float = 0.0
    attachments: Optional[List[Dict[str, Any]]] = Field(default_factory=list)


class AsmTicketRetestRequest(BaseModel):
    target_pressure_mpa: float
    actual_max_pressure: float
    hold_time_seconds: int = 300
    allow_drop_mpa: float = 0.5
    actual_drop_mpa: float = 0.0
    result: str = "PASS"
    curve_data: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    notes: Optional[str] = None


class AsmTicketLiabilityRequest(BaseModel):
    liability_type: str = Field(..., description="MANUFACTURER_WARRANTY / WEAR_PART_NORMAL / CUSTOMER_MISUSE / OUT_OF_WARRANTY")
    liability_approver_id: Optional[int] = Field(None, description="指定售后服务定责审批人ID")
    paid_job_no: Optional[str] = Field(None, description="保外关联非标配件作业号 (PYYNNN)")
    notes: Optional[str] = None


class AsmTicketVehicleRequest(BaseModel):
    requested_car_type: str = "小车"
    planned_start_time: datetime
    planned_return_time: Optional[datetime] = None
    trip_type: str = "往返"
    passenger_count: str = "1人"
    companions: List[Any] = Field(default_factory=list)
    destination_region: Optional[str] = None
    detailed_address: str
    urgency_level: Optional[str] = "紧急用车（及时响应，优先安排）"
    notes: Optional[str] = None


class AsmTicketCloseRequest(BaseModel):
    root_cause: str
    solution_summary: str
    satisfaction_score: Optional[int] = Field(None, ge=1, le=5)
    satisfaction_comment: Optional[str] = None


class AsmTicketLogOut(BaseModel):
    id: int
    ticket_id: int
    action_type: str
    operator_id: Optional[int] = None
    operator_name: str
    content: str
    location_text: Optional[str] = None
    work_hours: float = 0.0
    attachments: Optional[List[Dict[str, Any]]] = []
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AsmTicketOut(BaseModel):
    id: int
    ticket_no: str
    asset_id: int
    serial_no: str
    asset_name: Optional[str] = None
    job_no: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    source_channel: str
    reporter_name: str
    reporter_phone: Optional[str] = None
    fault_category: str
    fault_sub_type: Optional[str] = None
    fault_desc: str
    fault_attachments: Optional[List[Dict[str, Any]]] = []
    running_hours_at_report: Optional[float] = None
    urgency_level: str
    warranty_judgement: str
    liability_type: str
    liability_approver_id: Optional[int] = None
    liability_approver_name: Optional[str] = None
    service_mode: str
    receiver_id: Optional[int] = None
    receiver_name: Optional[str] = None
    assignee_id: Optional[int] = None
    assignee_name: Optional[str] = None
    vehicle_apply_id: Optional[int] = None
    vehicle_apply_no: Optional[str] = None
    paid_order_id: Optional[int] = None
    paid_job_no: Optional[str] = None
    ecn_id: Optional[int] = None
    site_retest_pressure_data: Optional[Dict[str, Any]] = None
    root_cause: Optional[str] = None
    solution_summary: Optional[str] = None
    sla_response_deadline: Optional[datetime] = None
    sla_resolve_deadline: Optional[datetime] = None
    responded_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None
    escalation_level: int = 0
    satisfaction_score: Optional[int] = None
    satisfaction_comment: Optional[str] = None
    active_dingtalk_todo_id: Optional[str] = None
    status: str
    logs: List[AsmTicketLogOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeviceSecretIssueRequest(BaseModel):
    control_mode: str = Field("PYTHON_DESKTOP", description="PYTHON_DESKTOP / WEB_APP / OFFLINE_ONLY")
    control_os: str = Field("WINDOWS", description="WINDOWS / UBUNTU")
    local_db_type: str = Field("MYSQL", description="MYSQL / POSTGRESQL")


class EdgeHeartbeatPayload(BaseModel):
    serial_no: Optional[str] = None
    reported_at: Optional[str] = None
    control_mode: Optional[str] = "PYTHON_DESKTOP"
    control_os: Optional[str] = "WINDOWS"
    local_db_type: Optional[str] = "MYSQL"
    control_sw_version: Optional[str] = None
    agent_version: Optional[str] = "1.0.0"
    running_hours: float = 0.0
    pump_cycles: Optional[int] = 0
    machine_state: str = "IDLE"
    current_pressure_mpa: float = 0.0
    sensors: Dict[str, Any] = Field(default_factory=dict)
    active_alarms: List[Dict[str, Any]] = Field(default_factory=list)


class EdgeTelemetryEventPayload(BaseModel):
    serial_no: Optional[str] = None
    event_type: str = "ALARM"  # ALARM, ALARM_WITH_CURVE, PRESSURE_CURVE
    severity: str = "HIGH"     # INFO, MEDIUM, HIGH, CRITICAL
    alarm_code: Optional[str] = None
    alarm_message: Optional[str] = None
    occurred_at: Optional[str] = None
    running_hours_snapshot: Optional[float] = None
    test_summary: Optional[Dict[str, Any]] = None
    curve_data: Optional[List[Dict[str, Any]]] = None
    recent_error_logs: Optional[List[str]] = None
    extra: Optional[Dict[str, Any]] = None


class RemoteCommandValidateRequest(BaseModel):
    asset_id: int
    command_code: str


class AsmTelemetryEventOut(BaseModel):
    id: int
    asset_id: int
    serial_no: str
    ingest_channel: str
    event_type: str
    severity: str
    alarm_code: Optional[str] = None
    alarm_message: Optional[str] = None
    occurred_at: datetime
    running_hours_snapshot: Optional[float] = None
    payload_json: Optional[Dict[str, Any]] = {}
    package_file_path: Optional[str] = None
    package_sha256: Optional[str] = None
    linked_ticket_id: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
