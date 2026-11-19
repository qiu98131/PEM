from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Vehicle(BaseModel):
    """
    公司车辆主档案表 (mm_erp_vehicle)
    初始化公司现有 3 辆货车 + 3 辆小车，预留车牌号字段供后续在页面随时补充，
    并跟踪每辆车的当前在库/预约/外出/维保状态与证照到期日。
    """

    __tablename__ = "mm_erp_vehicle"

    vehicle_code = Column(String(50), unique=True, index=True, nullable=False, comment="车辆唯一编码 (如 VEH-TRUCK-01)")
    vehicle_name = Column(String(100), unique=True, index=True, nullable=False, comment="车辆名称 (如 货车(5吨)、比亚迪-秦)")
    plate_no = Column(String(30), index=True, nullable=True, comment="车牌号码 (预留可随时补充维护)")
    vehicle_category = Column(String(20), nullable=False, default="CAR", comment="车辆大类: TRUCK(货车), CAR(小车)")
    vehicle_type_label = Column(String(50), nullable=False, comment="拟申请车型分类: 小车, 微货, 货车(5吨), 货车(10吨)")
    capacity_spec = Column(String(100), nullable=True, comment="核定载重/座位数 (如 5吨, 5座)")

    default_driver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="默认责任驾驶员ID")
    default_driver_name = Column(String(50), nullable=True, comment="默认责任驾驶员姓名")

    current_status = Column(
        String(30),
        nullable=False,
        default="AVAILABLE",
        index=True,
        comment="实时状态: AVAILABLE(在库空闲), RESERVED(已派车待发), OUT(外出执行中), MAINTENANCE(维修保养中)",
    )
    current_apply_no = Column(String(50), nullable=True, comment="当前占用的用车申请单号")
    exempt_guard_explain = Column(
        Boolean,
        nullable=False,
        default=False,
        comment="是否免填未按时归队特殊说明 (如 理想-ONE 为 True)",
    )
    insurance_expire_date = Column(Date, nullable=True, comment="保险到期日")
    inspection_expire_date = Column(Date, nullable=True, comment="年检到期日")

    version = Column(String(20), nullable=False, default="V1.0", comment="主数据版本号")
    status = Column(String(20), nullable=False, default="ACTIVE", comment="启用状态: ACTIVE, INACTIVE")
    notes = Column(Text, nullable=True, comment="车辆备注说明")

    default_driver = relationship("User", foreign_keys=[default_driver_id])


class VehicleApply(BaseModel):
    """
    用车申请与派车核签主表 (mm_erp_vehicle_apply)
    1:1 复刻钉钉氚云《用车申请》27 个表单字段、动态显隐逻辑与 6 阶段流转闭环，
    并支持关联非标作业号及钉钉官方待办自动派发与消项。
    """

    __tablename__ = "mm_erp_vehicle_apply"

    # 1. 基础与申请单字段
    apply_no = Column(String(50), unique=True, index=True, nullable=False, comment="申请单号 (CG + YYYYMM + 流水号，自 CG202611845 起步)")
    data_title = Column(String(255), nullable=False, comment="数据标题 ({计划用车时间} · {用车人} · {车辆})")

    applicant_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="用车人ID")
    applicant_name = Column(String(50), nullable=False, comment="用车人姓名")
    department_id = Column(BigInteger, ForeignKey("mm_base_organize.id", ondelete="SET NULL"), nullable=True, comment="用车部门ID")
    department_name = Column(String(100), nullable=True, comment="用车部门名称")

    passenger_count = Column(String(30), nullable=False, default="1人", comment="用车人数: 1人..5人以上, 仅驾驶员")
    companions = Column(JSON, nullable=False, default=list, comment="随车人员列表")
    apply_reason = Column(String(50), nullable=False, comment="用车事由: 行政公差/采购外协/会议学习/人员接送/维修调试/产品配送/其它")
    other_reason = Column(Text, nullable=True, comment="其它事由说明")
    trip_type = Column(String(20), nullable=False, default="往返", comment="行程类型: 单程, 往返")
    requested_car_type = Column(String(30), nullable=False, comment="拟申请车型: 小车, 微货, 货车(5吨), 货车(10吨)")
    planned_start_time = Column(DateTime, nullable=False, index=True, comment="计划用车时间")
    planned_return_time = Column(DateTime, nullable=True, comment="计划返回时间")
    destination_region = Column(String(150), nullable=True, comment="目的地 (省-市-县/区)")
    detailed_address = Column(Text, nullable=True, comment="详细地址")

    # 制造系统增强关联字段
    job_no = Column(String(30), index=True, nullable=True, comment="关联非标作业号 (如 T26012)")
    related_doc_no = Column(String(80), nullable=True, comment="关联ERP发货单或外协单号")

    # 2. 各级审批意见与车辆分配
    dept_opinion = Column(Text, nullable=True, comment="用车部门意见")
    urgency_level = Column(String(60), nullable=True, comment="用车等级: 常规用车/紧急用车/弹性用车")
    dept_approver_name = Column(String(50), nullable=True, comment="申请部门主管签批人")
    dept_approve_time = Column(DateTime, nullable=True, comment="申请部门主管签批时间")

    party_office_opinion = Column(Text, nullable=True, comment="党政办意见 (小车专属节点)")
    party_approver_name = Column(String(50), nullable=True, comment="党政办审批人 (如 汪胜)")
    party_approve_time = Column(DateTime, nullable=True, comment="党政办审批时间")

    logistics_opinion = Column(Text, nullable=True, comment="物保部意见")
    logistics_approver_name = Column(String(50), nullable=True, comment="物保部派车审批人 (如 唐波)")
    logistics_approve_time = Column(DateTime, nullable=True, comment="物保部派车时间")

    driver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="指派驾驶员ID")
    driver_name = Column(String(50), nullable=True, comment="指派驾驶员姓名 (如 张书涛/黄勇/陈斌)")
    vehicle_id = Column(BigInteger, ForeignKey("mm_erp_vehicle.id", ondelete="SET NULL"), nullable=True, index=True, comment="指派车辆ID")
    vehicle_name = Column(String(100), nullable=True, comment="指派车辆名称 (6选1)")
    dispatch_mode = Column(String(30), nullable=True, comment="车辆调配方式: 单独用车, 合并用车")
    cc_records = Column(JSON, nullable=False, default=list, comment="抄送明细 [{name, role, read, read_time}]")

    # 3. 门卫室核签与特殊情况
    actual_out_time = Column(DateTime, nullable=True, comment="车辆外出时间")
    no_out_record = Column(String(50), nullable=True, comment="无外出记录 (如 当日未从公司出发)")
    actual_return_time = Column(DateTime, nullable=True, comment="车辆返回时间")
    no_return_record = Column(String(50), nullable=True, comment="无返回记录 (如 当日未返回公司)")
    temp_situation = Column(String(50), nullable=True, comment="临时情况 (如 当日未按计划出行)")
    guard_signer_name = Column(String(50), nullable=True, comment="门卫核签人员")
    guard_sign_time = Column(DateTime, nullable=True, comment="门卫核签时间")

    special_explanation = Column(Text, nullable=True, comment="特殊情况说明（理想-ONE除外）")
    special_explainer_name = Column(String(50), nullable=True, comment="特殊情况说明填写人")
    special_explain_time = Column(DateTime, nullable=True, comment="特殊情况说明提交时间")

    # 4. 流程状态机与钉钉待办协同
    current_node = Column(
        String(40),
        nullable=False,
        default="DEPT_APPROVAL",
        index=True,
        comment="当前节点: DRAFT, DEPT_APPROVAL, PARTY_OFFICE, LOGISTICS_DISPATCH, GUARD_CHECK, SPECIAL_EXPLAIN, COMPLETED, CANCELLED, REJECTED",
    )
    status = Column(
        String(30),
        nullable=False,
        default="IN_PROGRESS",
        index=True,
        comment="单据状态: DRAFT(草稿), IN_PROGRESS(进行中), EFFECTIVE(已生效), CANCELLED(已取消), REJECTED(已驳回)",
    )
    active_dingtalk_todo_id = Column(String(120), nullable=True, comment="当前激活的钉钉待办任务ID")
    active_todo_unionid = Column(String(120), nullable=True, comment="当前激活待办所属操作人的UnionID")
    audit_trail = Column(JSON, nullable=False, default=list, comment="流程审批与核签全轨迹日志")
    is_imported = Column(Boolean, nullable=False, default=False, comment="是否从钉钉氚云历史台账导入")

    applicant = relationship("User", foreign_keys=[applicant_id])
    department = relationship("Organize", foreign_keys=[department_id])
    driver = relationship("User", foreign_keys=[driver_id])
    vehicle = relationship("Vehicle", foreign_keys=[vehicle_id])
