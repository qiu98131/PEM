from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict


# ================= 交付计划行 Schedule Line =================
class SalesOrderScheduleBase(BaseModel):
    set_no: str = "-01"
    qty: float = 1.0
    promise_date: date
    shipped_qty: Optional[float] = 0.0
    status: Optional[str] = "PENDING"
    notes: Optional[str] = None


class SalesOrderScheduleCreate(SalesOrderScheduleBase):
    pass


class SalesOrderScheduleUpdate(BaseModel):
    set_no: Optional[str] = None
    qty: Optional[float] = None
    promise_date: Optional[date] = None
    shipped_qty: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class SalesOrderScheduleOut(SalesOrderScheduleBase):
    id: int
    order_id: int
    line_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= 销售订单行 Line Item =================
class SalesOrderLineBase(BaseModel):
    line_no: int = 1
    material_id: int
    material_code: Optional[str] = None
    material_name: Optional[str] = None
    spec: Optional[str] = None
    bom_id: Optional[int] = None
    qty: float = 1.0
    unit: str = "台"
    unit_price: Optional[float] = 0.0
    tax_rate: Optional[float] = 0.13
    amount: Optional[float] = 0.0
    is_closed: Optional[bool] = False
    notes: Optional[str] = None


class SalesOrderLineCreate(SalesOrderLineBase):
    schedules: Optional[List[SalesOrderScheduleCreate]] = None


class SalesOrderLineUpdate(BaseModel):
    material_id: Optional[int] = None
    bom_id: Optional[int] = None
    qty: Optional[float] = None
    unit: Optional[str] = None
    unit_price: Optional[float] = None
    tax_rate: Optional[float] = None
    is_closed: Optional[bool] = None
    notes: Optional[str] = None
    schedules: Optional[List[SalesOrderScheduleCreate]] = None


class SalesOrderLineOut(SalesOrderLineBase):
    id: int
    order_id: int
    schedules: List[SalesOrderScheduleOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ================= 附件与审批相关模型 =================
class AttachmentItem(BaseModel):
    name: str
    url: str
    size: Optional[int] = 0
    uploaded_at: Optional[str] = None


class LeadershipOpinionReceiverItem(BaseModel):
    user_id: int
    username: Optional[str] = None
    real_name: Optional[str] = None
    is_read: bool = False
    read_at: Optional[str] = None


# ================= 销售订单抬头 Header =================
class SalesOrderBase(BaseModel):
    order_no: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: str
    order_type: str = "T"  # T, P, STD, PROTOTYPE
    sign_date: Optional[date] = None
    promise_date: Optional[date] = None
    total_amount: Optional[float] = 0.0
    tax_rate: Optional[float] = 0.13
    notes: Optional[str] = None

    # 商务合同与自评风险
    contract_no: Optional[str] = None
    contract_type: Optional[str] = "A"
    risk_level: Optional[str] = "LOW"
    risk_attachments: Optional[List[AttachmentItem]] = []
    contract_attachments: Optional[List[AttachmentItem]] = []
    salesperson_id: Optional[int] = None
    salesperson_name: Optional[str] = None

    # 市场部审核把关与风险识别
    market_adoption_opinion: Optional[str] = None
    market_risk_identification: Optional[str] = None

    # 领导终审意见与交底
    leadership_opinion_receivers: Optional[List[LeadershipOpinionReceiverItem]] = []
    leadership_vp_comment: Optional[str] = None
    leadership_gm_comment: Optional[str] = None

    # 销售通知单与技术派工协同
    has_automation: bool = False
    sales_notice_no: Optional[str] = None
    sales_notice_issued: bool = False
    sales_notice_time: Optional[datetime] = None
    sales_notice_notes: Optional[str] = None
    mech_designer_id: Optional[int] = None
    mech_designer_name: Optional[str] = None
    auto_designer_id: Optional[int] = None
    auto_designer_name: Optional[str] = None


class SalesOrderCreate(SalesOrderBase):
    lines: List[SalesOrderLineCreate] = []


class SalesOrderUpdate(BaseModel):
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    order_type: Optional[str] = None
    sign_date: Optional[date] = None
    promise_date: Optional[date] = None
    tax_rate: Optional[float] = None
    notes: Optional[str] = None
    lines: Optional[List[SalesOrderLineCreate]] = None

    # 扩展字段更新
    contract_no: Optional[str] = None
    contract_type: Optional[str] = None
    risk_level: Optional[str] = None
    risk_attachments: Optional[List[AttachmentItem]] = None
    contract_attachments: Optional[List[AttachmentItem]] = None
    salesperson_id: Optional[int] = None
    salesperson_name: Optional[str] = None
    market_adoption_opinion: Optional[str] = None
    market_risk_identification: Optional[str] = None
    leadership_opinion_receivers: Optional[List[LeadershipOpinionReceiverItem]] = None
    leadership_vp_comment: Optional[str] = None
    leadership_gm_comment: Optional[str] = None
    has_automation: Optional[bool] = None
    sales_notice_notes: Optional[str] = None
    mech_designer_id: Optional[int] = None
    mech_designer_name: Optional[str] = None
    auto_designer_id: Optional[int] = None
    auto_designer_name: Optional[str] = None


class SalesOrderListOut(BaseModel):
    id: int
    order_no: str
    customer_id: Optional[int] = None
    customer_name: str
    job_no: Optional[str] = None
    project_id: Optional[int] = None
    order_type: str
    status: str
    sign_date: Optional[date] = None
    promise_date: Optional[date] = None
    total_amount: Optional[float] = None  # 受控脱敏
    line_count: int = 0
    contract_no: Optional[str] = None
    contract_type: Optional[str] = None
    risk_level: Optional[str] = None
    salesperson_name: Optional[str] = None
    contract_attachments: Optional[List[Any]] = []
    risk_attachments: Optional[List[Any]] = []
    has_automation: bool = False
    sales_notice_no: Optional[str] = None
    sales_notice_issued: bool = False
    sales_notice_time: Optional[datetime] = None
    mech_designer_name: Optional[str] = None
    auto_designer_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SalesOrderOut(SalesOrderBase):
    id: int
    job_no: Optional[str] = None
    project_id: Optional[int] = None
    status: str
    flow_instance_id: Optional[int] = None
    lines: List[SalesOrderLineOut] = []
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ================= 审批流程请求与出参 =================
class OrderDepartmentReviewRequest(BaseModel):
    """六部门初审与再次确认请求"""
    dept_code: str  # dept_finance, dept_material, dept_tech, dept_tech_center, dept_production_planning, dept_qa
    action: str     # PASS 或 REJECT
    comment: Optional[str] = None
    is_reconfirm: bool = False  # 是否为第二阶段再次确认


class OrderMarketReviewRequest(BaseModel):
    """第三阶段：市场部经理审核请求"""
    action: str     # PASS 或 REJECT
    comment: Optional[str] = None
    adoption_opinion: Optional[str] = None  # 意见采纳汇总
    risk_identification: Optional[str] = None  # 市场部专业风险识别


class OrderLeadershipReviewRequest(BaseModel):
    """第四阶段：领导终审请求"""
    action: str     # PASS 或 REJECT
    vp_comment: Optional[str] = None
    gm_comment: Optional[str] = None
    receiver_user_ids: Optional[List[int]] = []  # 指定领导意见接收人员 User ID 列表


class OrderDepartmentTaskProgress(BaseModel):
    task_id: int
    dept_code: str
    dept_name: str
    stage: str  # INITIAL(初审), RECONFIRM(再次确认)
    status: str # PENDING, AGREED, REJECTED
    action: Optional[str] = None
    comment: Optional[str] = None
    sales_reply: Optional[str] = None  # 销售员处理意见 / 沟通答复说明
    assignee_name: Optional[str] = None  # 部门负责人/指定审批人姓名
    operator_name: Optional[str] = None
    updated_at: Optional[datetime] = None


class OrderReviewProgressOut(BaseModel):
    order_id: int
    order_no: str
    order_type: str
    current_status: str
    current_stage: str # S1_DEPT_INITIAL, S2_DEPT_RECONFIRM, S3_MARKET, S4_LEADERSHIP, S5_READ_OPINION, COMPLETED, FAST_SALES_MGR
    department_tasks: List[OrderDepartmentTaskProgress] = []
    market_adoption_opinion: Optional[str] = None
    market_risk_identification: Optional[str] = None
    leadership_vp_comment: Optional[str] = None
    leadership_gm_comment: Optional[str] = None
    leadership_receivers: List[LeadershipOpinionReceiverItem] = []


# ================= 确认签发与选配派生 =================
class OrderConfirmResponse(BaseModel):
    order_id: int
    order_no: str
    job_no: str
    project_id: int
    status: str
    msg: str


class OrderDeriveBomRequest(BaseModel):
    line_id: int
    super_bom_id: int
    selected_options: Dict[str, str]  # 特征编码 -> 选项值 (如 {"PRESSURE": "70MPA", "POWER": "DIESEL"})
    target_item_id: Optional[int] = None


# ================= 交付可用量 ATP 提示 =================
class OrderATPLineItem(BaseModel):
    line_id: int
    material_id: int
    material_code: str
    material_name: str
    demand_qty: float
    stock_available_qty: float  # 公共在库可用量
    in_production_qty: float     # 在制工单数量
    in_transit_qty: float        # 在途采购订单未到数量
    total_available_supply: float # 可用供应 = 在库 + 在制 + 在途
    is_sufficient: bool          # 供给是否大于需求
    earliest_available_date: Optional[date] = None
    notes: Optional[str] = None


class OrderATPCheckResponse(BaseModel):
    order_id: int
    order_no: str
    all_sufficient: bool
    atp_items: List[OrderATPLineItem]


# ================= 作业号全链视图 JobChainView 聚合数据 =================
class JobChainAggregateOut(BaseModel):
    job_no: str
    job_type: str
    project_name: str
    customer_name: str
    order_info: Optional[Dict[str, Any]] = None
    tech_notice_info: Optional[Dict[str, Any]] = None  # 技术通知单与长周期采购提报
    engineering_info: Optional[Dict[str, Any]] = None  # 图纸与 MBOM
    production_info: Optional[Dict[str, Any]] = None   # MES 工单与报工
    quality_info: Optional[Dict[str, Any]] = None      # 试压打压检测记录
    delivery_info: Optional[Dict[str, Any]] = None     # 发运交付与售后出厂一机一码


# ================= 销售通知单出具与技术派工模型 =================
class SalesNoticeCreateRequest(BaseModel):
    """出具销售通知单(转技术)请求"""
    has_automation: bool = False
    mech_designer_id: Optional[int] = None
    mech_designer_name: Optional[str] = None
    auto_designer_id: Optional[int] = None
    auto_designer_name: Optional[str] = None
    sales_notice_notes: Optional[str] = None


class TechTaskOut(BaseModel):
    """技术派工任务出参"""
    task_id: int
    task_type: str  # MECH(机械设计) 或 AUTO(自动化设计)
    dept_code: str
    dept_name: str
    node_name: str
    designer_id: Optional[int] = None
    designer_name: Optional[str] = None
    status: str
    dingtalk_todo_id: Optional[str] = None
    created_at: Optional[datetime] = None
    notes: Optional[str] = None


class SalesNoticeDetailOut(BaseModel):
    """销售通知单详情及技术派工闭环出参"""
    order_id: int
    order_no: str
    job_no: Optional[str] = None
    customer_id: Optional[int] = None
    customer_name: str
    order_type: str
    status: str
    contract_no: Optional[str] = None
    salesperson_name: Optional[str] = None
    total_amount: float = 0.0
    sign_date: Optional[date] = None
    promise_date: Optional[date] = None
    has_automation: bool = False
    sales_notice_no: Optional[str] = None
    sales_notice_issued: bool = False
    sales_notice_time: Optional[datetime] = None
    sales_notice_notes: Optional[str] = None
    mech_designer_id: Optional[int] = None
    mech_designer_name: Optional[str] = None
    auto_designer_id: Optional[int] = None
    auto_designer_name: Optional[str] = None
    tech_tasks: List[TechTaskOut] = []
    lines: List[SalesOrderLineOut] = []

