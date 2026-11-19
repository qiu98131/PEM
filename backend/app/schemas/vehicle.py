from datetime import date, datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class VehicleCreate(BaseModel):
    vehicle_code: str = Field(..., description="车辆编码 (如 VEH-TRUCK-01)")
    vehicle_name: str = Field(..., description="车辆名称 (如 货车(5吨)、比亚迪-秦)")
    plate_no: Optional[str] = Field(None, description="车牌号码 (预留可随时补充)")
    vehicle_category: str = Field("CAR", description="车辆大类: TRUCK(货车) / CAR(小车)")
    vehicle_type_label: str = Field("小车", description="拟申请车型分类: 小车 / 微货 / 货车(5吨) / 货车(10吨)")
    capacity_spec: Optional[str] = Field(None, description="核定载重/座位数")
    default_driver_id: Optional[int] = Field(None, description="默认驾驶员ID")
    default_driver_name: Optional[str] = Field(None, description="默认驾驶员姓名")
    exempt_guard_explain: bool = Field(False, description="是否免填未归特殊说明 (理想-ONE 为 True)")
    insurance_expire_date: Optional[date] = Field(None, description="保险到期日")
    inspection_expire_date: Optional[date] = Field(None, description="年检到期日")
    notes: Optional[str] = Field(None, description="备注")


class VehicleUpdate(BaseModel):
    vehicle_name: Optional[str] = None
    plate_no: Optional[str] = None
    vehicle_category: Optional[str] = None
    vehicle_type_label: Optional[str] = None
    capacity_spec: Optional[str] = None
    default_driver_id: Optional[int] = None
    default_driver_name: Optional[str] = None
    current_status: Optional[str] = None
    exempt_guard_explain: Optional[bool] = None
    insurance_expire_date: Optional[date] = None
    inspection_expire_date: Optional[date] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class VehicleOut(BaseModel):
    id: int
    vehicle_code: str
    vehicle_name: str
    plate_no: Optional[str] = None
    vehicle_category: str
    vehicle_type_label: str
    capacity_spec: Optional[str] = None
    default_driver_id: Optional[int] = None
    default_driver_name: Optional[str] = None
    current_status: str
    current_apply_no: Optional[str] = None
    exempt_guard_explain: bool
    insurance_expire_date: Optional[date] = None
    inspection_expire_date: Optional[date] = None
    version: str
    status: str
    notes: Optional[str] = None
    active_apply: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class VehicleApplyCreate(BaseModel):
    applicant_id: Optional[int] = Field(None, description="用车人ID (留空则默认为当前登录人)")
    applicant_name: Optional[str] = Field(None, description="用车人姓名")
    department_id: Optional[int] = Field(None, description="用车部门ID")
    department_name: Optional[str] = Field(None, description="用车部门名称")

    passenger_count: str = Field("1人", description="用车人数: 1人/2人/3人/4人/5人/5人以上/仅驾驶员")
    companions: List[Any] = Field(default_factory=list, description="随车人员名单")
    apply_reason: str = Field(..., description="用车事由: 行政公差/采购外协/会议学习/人员接送/维修调试/产品配送/其它")
    other_reason: Optional[str] = Field(None, description="其它事由说明")
    trip_type: str = Field("往返", description="行程类型: 单程 / 往返")
    requested_car_type: str = Field(..., description="拟申请车型: 小车 / 微货 / 货车(5吨) / 货车(10吨)")
    planned_start_time: datetime = Field(..., description="计划用车时间")
    planned_return_time: Optional[datetime] = Field(None, description="计划返回时间 (单程可留空)")
    destination_region: Optional[str] = Field(None, description="目的地 (省-市-县/区)")
    detailed_address: str = Field(..., description="详细地址")

    job_no: Optional[str] = Field(None, description="关联非标作业号 (选填)")
    related_doc_no: Optional[str] = Field(None, description="关联发货单或外协单号 (选填)")
    urgency_level: Optional[str] = Field(None, description="用车等级 (可在发起或主管节点选择)")
    save_as_draft: bool = Field(False, description="是否存为草稿 (False 则立即提交至申请部门主管)")


class VehicleApplyUpdate(BaseModel):
    applicant_id: Optional[int] = None
    applicant_name: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    passenger_count: Optional[str] = None
    companions: Optional[List[Any]] = None
    apply_reason: Optional[str] = None
    other_reason: Optional[str] = None
    trip_type: Optional[str] = None
    requested_car_type: Optional[str] = None
    planned_start_time: Optional[datetime] = None
    planned_return_time: Optional[datetime] = None
    destination_region: Optional[str] = None
    detailed_address: Optional[str] = None
    job_no: Optional[str] = None
    related_doc_no: Optional[str] = None
    urgency_level: Optional[str] = None


class DeptApproveRequest(BaseModel):
    approved: bool = Field(True, description="True 同意流转, False 退回/驳回")
    dept_opinion: str = Field(..., description="用车部门意见")
    urgency_level: str = Field(..., description="用车等级: 常规用车（预约固定，按时发车）/ 紧急用车（及时响应，优先安排）/ 弹性用车（可拼可改，灵活调配）")


class PartyOfficeApproveRequest(BaseModel):
    approved: bool = Field(True, description="True 同意流转至物保部, False 退回/驳回")
    party_office_opinion: str = Field(..., description="党政办意见 (小车专属)")


class LogisticsDispatchRequest(BaseModel):
    approved: bool = Field(True, description="True 同意并派车, False 退回/驳回")
    logistics_opinion: str = Field(..., description="物保部意见")
    driver_id: Optional[int] = Field(None, description="指派驾驶员ID")
    driver_name: Optional[str] = Field(None, description="指派驾驶员姓名 (同意时必填)")
    vehicle_id: Optional[int] = Field(None, description="指派车辆ID")
    vehicle_name: Optional[str] = Field(None, description="指派车辆名称 (同意时必填，6选1)")
    dispatch_mode: Optional[str] = Field(None, description="车辆调配: 单独用车 / 合并用车 (同意时必填)")
    passenger_count: Optional[str] = Field(None, description="物保部可微调: 用车人数")
    companions: Optional[List[Any]] = Field(None, description="物保部可微调: 随车人员")
    planned_start_time: Optional[datetime] = Field(None, description="物保部可微调: 计划用车时间")
    planned_return_time: Optional[datetime] = Field(None, description="物保部可微调: 计划返回时间")


class GuardCheckRequest(BaseModel):
    action: str = Field("RECORD", description="动作: OUT(登记外出) / RETURN(登记返回并核签) / NO_OUT(无外出记录) / NO_RETURN(无返回记录) / TEMP_CANCEL(当日未按计划出行) / COMPLETE(核签完成)")
    actual_out_time: Optional[datetime] = Field(None, description="车辆外出时间")
    no_out_record: Optional[str] = Field(None, description="无外出记录 (如 当日未从公司出发)")
    actual_return_time: Optional[datetime] = Field(None, description="车辆返回时间")
    no_return_record: Optional[str] = Field(None, description="无返回记录 (如 当日未返回公司)")
    temp_situation: Optional[str] = Field(None, description="临时情况 (如 当日未按计划出行)")
    finalize: bool = Field(False, description="是否立即完成门卫核签流转")


class SpecialExplainRequest(BaseModel):
    special_explanation: str = Field(..., description="特殊情况说明（理想-ONE除外）")


class VehicleApplyImportItem(BaseModel):
    apply_no: Optional[str] = None
    data_title: Optional[str] = None
    applicant_name: Optional[str] = None
    department_name: Optional[str] = None
    passenger_count: Optional[str] = "1人"
    companions: Optional[Any] = None
    apply_reason: Optional[str] = "行政公差"
    other_reason: Optional[str] = None
    trip_type: Optional[str] = "往返"
    requested_car_type: Optional[str] = None
    planned_start_time: Optional[str] = None
    planned_return_time: Optional[str] = None
    destination_region: Optional[str] = None
    detailed_address: Optional[str] = None
    dept_opinion: Optional[str] = None
    urgency_level: Optional[str] = None
    party_office_opinion: Optional[str] = None
    logistics_opinion: Optional[str] = None
    driver_name: Optional[str] = None
    vehicle_name: Optional[str] = None
    dispatch_mode: Optional[str] = "单独用车"
    actual_out_time: Optional[str] = None
    no_out_record: Optional[str] = None
    actual_return_time: Optional[str] = None
    no_return_record: Optional[str] = None
    temp_situation: Optional[str] = None
    special_explanation: Optional[str] = None
    status: Optional[str] = "已生效"
    created_at: Optional[str] = None


class VehicleApplyImportRequest(BaseModel):
    items: List[VehicleApplyImportItem] = Field(default_factory=list)
    skip_duplicates: bool = Field(True, description="按申请单号/标题去重跳过")


class VehicleApplyOut(BaseModel):
    id: int
    apply_no: str
    data_title: str
    applicant_id: Optional[int] = None
    applicant_name: str
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    passenger_count: str
    companions: List[Any] = []
    apply_reason: str
    other_reason: Optional[str] = None
    trip_type: str
    requested_car_type: str
    planned_start_time: datetime
    planned_return_time: Optional[datetime] = None
    destination_region: Optional[str] = None
    detailed_address: Optional[str] = None
    job_no: Optional[str] = None
    related_doc_no: Optional[str] = None
    dept_opinion: Optional[str] = None
    urgency_level: Optional[str] = None
    dept_approver_name: Optional[str] = None
    dept_approve_time: Optional[datetime] = None
    party_office_opinion: Optional[str] = None
    party_approver_name: Optional[str] = None
    party_approve_time: Optional[datetime] = None
    logistics_opinion: Optional[str] = None
    logistics_approver_name: Optional[str] = None
    logistics_approve_time: Optional[datetime] = None
    driver_id: Optional[int] = None
    driver_name: Optional[str] = None
    vehicle_id: Optional[int] = None
    vehicle_name: Optional[str] = None
    dispatch_mode: Optional[str] = None
    cc_records: List[Any] = []
    actual_out_time: Optional[datetime] = None
    no_out_record: Optional[str] = None
    actual_return_time: Optional[datetime] = None
    no_return_record: Optional[str] = None
    temp_situation: Optional[str] = None
    guard_signer_name: Optional[str] = None
    guard_sign_time: Optional[datetime] = None
    special_explanation: Optional[str] = None
    special_explainer_name: Optional[str] = None
    special_explain_time: Optional[datetime] = None
    current_node: str
    status: str
    active_dingtalk_todo_id: Optional[str] = None
    audit_trail: List[Any] = []
    is_imported: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
