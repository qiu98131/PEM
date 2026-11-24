from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class AsmInstallation(BaseModel):
    """
    ASM 现场安装调试与终验收 (SAT) 单主表 (mm_asm_installation)
    通过后自动锁算双限质保到期日: min(SAT验收合格日 + 12个月, 发货出库日 + 18个月)
    """

    __tablename__ = "mm_asm_installation"

    sat_no = Column(String(50), unique=True, index=True, nullable=False, comment="现场验收单号 (SAT-YYMM-NNN)")
    asset_id = Column(BigInteger, ForeignKey("mm_plm_equipment_asset.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联出厂设备档案ID")
    shipping_order_id = Column(BigInteger, ForeignKey("mm_erp_shipping_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联发货单ID")
    job_no = Column(String(20), nullable=True, index=True, comment="关联非标作业号 (T26012)")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联客户主档ID")
    customer_name = Column(String(120), nullable=False, comment="客户单位名称快照")

    # 现场安装工程师与指定售后审批人
    engineer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="现场调试工程师ID")
    engineer_name = Column(String(50), nullable=True, comment="现场调试工程师姓名")
    engineer_dingtalk_userid = Column(String(100), nullable=True, comment="现场工程师钉钉UserID")

    approver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="指定售后服务审批人ID")
    approver_name = Column(String(50), nullable=True, comment="指定售后服务审批人姓名")
    approver_dingtalk_userid = Column(String(100), nullable=True, comment="指定售后审批人钉钉UserID")

    arrival_date = Column(Date, nullable=True, comment="设备现场开箱到货日期")
    install_start_date = Column(Date, nullable=True, comment="现场安装调试开始日期")
    sat_pass_date = Column(Date, nullable=True, comment="现场终验收(SAT)合格日期")

    site_conditions = Column(JSON, default=dict, nullable=True, comment="现场水/电/气/介质/地基等条件核查快照")
    commissioning_items = Column(JSON, default=list, nullable=False, comment="现场通水打压试运行逐项核验清单")
    pressure_retest_data = Column(JSON, default=dict, nullable=True, comment="现场复测保压结果与曲线快照")

    training_completed = Column(Boolean, default=False, server_default="false", nullable=False, comment="是否已完成操作及安全培训")
    trainee_names = Column(String(255), nullable=True, comment="参训客户操作人员姓名")
    customer_sign_image = Column(String(255), nullable=True, comment="客户代表手写签字图片路径")
    acceptance_report_files = Column(JSON, default=list, nullable=True, comment="盖章版终验收报告多附件列表")

    status = Column(String(30), default="DRAFT", server_default="DRAFT", nullable=False, index=True, comment="状态: DRAFT, IN_PROGRESS, PENDING_CONFIRM, PASSED, RECTIFYING")
    active_dingtalk_todo_id = Column(String(120), nullable=True, comment="当前激活的钉钉官方待办ID")
    active_todo_unionid = Column(String(120), nullable=True, comment="当前待办操作人UnionID")
    notes = Column(Text, nullable=True, comment="安装环境与验收备注")

    asset = relationship("EquipmentAsset", foreign_keys=[asset_id])
    shipping_order = relationship("ShippingOrder", foreign_keys=[shipping_order_id])
    customer = relationship("Customer", foreign_keys=[customer_id])
    engineer = relationship("User", foreign_keys=[engineer_id])
    approver = relationship("User", foreign_keys=[approver_id])


class AsmTicket(BaseModel):
    """
    ASM 售后报修与服务工单主表 (mm_asm_ticket)
    单号规范: SR-YYMM-NNN
    """

    __tablename__ = "mm_asm_ticket"

    ticket_no = Column(String(50), unique=True, index=True, nullable=False, comment="售后工单号 (SR-YYMM-NNN)")
    asset_id = Column(BigInteger, ForeignKey("mm_plm_equipment_asset.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联出厂设备档案ID")
    serial_no = Column(String(64), nullable=False, index=True, comment="设备出厂序列号快照")
    job_no = Column(String(20), nullable=True, index=True, comment="所属非标作业号快照")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联客户主档ID")
    customer_name = Column(String(120), nullable=True, comment="客户单位名称快照")

    source_channel = Column(String(30), default="INTERNAL_CALL", nullable=False, comment="工单来源: INTERNAL_CALL, SALES_SUBMIT, DEVICE_ALARM, PM_PLAN, QR_PUBLIC")
    reporter_name = Column(String(50), nullable=False, comment="报修联系人/提报人姓名")
    reporter_phone = Column(String(30), nullable=True, comment="报修联系电话")

    fault_category = Column(String(40), nullable=False, index=True, comment="一级故障域: HYDRAULIC_END, POWER_END, PIPING_FITTING, PLC_CONTROL, SITE_CONDITION")
    fault_sub_type = Column(String(80), nullable=True, comment="二级故障现象")
    fault_desc = Column(Text, nullable=False, comment="故障现象与现场工况描述")
    fault_attachments = Column(JSON, default=list, nullable=True, comment="故障现场图片/视频附件列表")
    running_hours_at_report = Column(Float, nullable=True, comment="报修时设备累计运行工时")
    urgency_level = Column(String(20), default="NORMAL", nullable=False, comment="紧急等级: LOW, NORMAL, URGENT, CRITICAL_STOP")

    warranty_judgement = Column(String(30), default="PENDING_VERIFY", nullable=False, comment="质保判定: IN_WARRANTY, OUT_OF_WARRANTY, PENDING_VERIFY")
    liability_type = Column(String(30), default="MANUFACTURER_WARRANTY", nullable=False, comment="定责口径: MANUFACTURER_WARRANTY, WEAR_PART_NORMAL, CUSTOMER_MISUSE, OUT_OF_WARRANTY")
    liability_approver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="指定售后服务定责审批人ID")
    liability_approver_name = Column(String(50), nullable=True, comment="指定售后服务定责审批人姓名")

    service_mode = Column(String(30), default="REMOTE_SUPPORT", nullable=False, comment="服务方式: REMOTE_SUPPORT, ON_SITE, RETURN_RMA, SPARE_ONLY")

    receiver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="受理人用户ID")
    receiver_name = Column(String(50), nullable=True, comment="受理人姓名")
    assignee_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="主责售后工程师ID")
    assignee_name = Column(String(50), nullable=True, comment="主责售后工程师姓名")
    assignee_dingtalk_userid = Column(String(100), nullable=True, comment="主责售后工程师钉钉UserID")

    vehicle_apply_id = Column(BigInteger, ForeignKey("mm_erp_vehicle_apply.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联联动派车申请单ID")
    paid_order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, comment="保外关联收费销售订单ID")
    paid_job_no = Column(String(20), nullable=True, comment="保外关联非标配件作业号 (PYYNNN)")
    ecn_id = Column(BigInteger, ForeignKey("mm_plm_ecn.id", ondelete="SET NULL"), nullable=True, comment="触发的PLM工程变更单ID")

    site_retest_pressure_data = Column(JSON, nullable=True, comment="维修后现场打压保压复测数据与曲线")
    root_cause = Column(Text, nullable=True, comment="故障根因分析")
    solution_summary = Column(Text, nullable=True, comment="处理方案与修复结果摘要")

    sla_response_deadline = Column(DateTime, nullable=True, comment="SLA响应截止时间")
    sla_resolve_deadline = Column(DateTime, nullable=True, comment="SLA解决截止时间")
    responded_at = Column(DateTime, nullable=True, comment="首次响应派工时间")
    resolved_at = Column(DateTime, nullable=True, comment="现场/远程修复完成时间")
    closed_at = Column(DateTime, nullable=True, comment="工单关闭时间")
    escalation_level = Column(Integer, default=0, server_default="0", nullable=False, comment="超时升级梯级")
    satisfaction_score = Column(Integer, nullable=True, comment="客户回访满意度评分(1-5)")
    satisfaction_comment = Column(Text, nullable=True, comment="客户回访评价")

    active_dingtalk_todo_id = Column(String(120), nullable=True, comment="当前激活的钉钉官方待办ID")
    active_todo_unionid = Column(String(120), nullable=True, comment="当前激活待办操作人UnionID")
    status = Column(String(30), default="NEW", server_default="NEW", nullable=False, index=True, comment="状态: NEW, TRIAGING, DISPATCHED, IN_SERVICE, PENDING_PARTS, PENDING_VERIFY, CLOSED, CANCELLED")

    asset = relationship("EquipmentAsset", foreign_keys=[asset_id])
    customer = relationship("Customer", foreign_keys=[customer_id])
    receiver = relationship("User", foreign_keys=[receiver_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    liability_approver = relationship("User", foreign_keys=[liability_approver_id])
    vehicle_apply = relationship("VehicleApply", foreign_keys=[vehicle_apply_id])
    logs = relationship(
        "AsmTicketLog",
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="AsmTicketLog.id.asc()",
    )


class AsmTicketLog(BaseModel):
    """
    ASM 售后工单处理轨迹、远程诊断与外勤打卡记录表 (mm_asm_ticket_log)
    """

    __tablename__ = "mm_asm_ticket_log"

    ticket_id = Column(BigInteger, ForeignKey("mm_asm_ticket.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属售后工单ID")
    action_type = Column(String(30), nullable=False, comment="动作类型: CREATE, ACCEPT, REMOTE_DIAG, DISPATCH, CHECK_IN, WORK_LOG, RETEST_UPLOAD, LIABILITY_CHANGE, VEHICLE_LINK, CLOSE")
    operator_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="操作人ID")
    operator_name = Column(String(50), nullable=False, comment="操作人姓名")
    content = Column(Text, nullable=False, comment="轨迹内容/排查步骤/处理记录")
    location_text = Column(String(255), nullable=True, comment="外勤签到地点描述")
    work_hours = Column(Float, default=0.0, server_default="0", nullable=False, comment="本次服务工时(h)")
    attachments = Column(JSON, default=list, nullable=True, comment="轨迹附件列表")

    ticket = relationship("AsmTicket", back_populates="logs")
    operator = relationship("User", foreign_keys=[operator_id])


class AsmDeviceTelemetryEvent(BaseModel):
    """
    ASM 设备远程报警、打压采样曲线与涉密离线诊断包归档表 (mm_asm_device_telemetry_event)
    高频采样点与日志统一 JSONB 整包归档，严禁单点拆行
    """

    __tablename__ = "mm_asm_device_telemetry_event"

    asset_id = Column(BigInteger, ForeignKey("mm_plm_equipment_asset.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联设备档案ID")
    serial_no = Column(String(64), nullable=False, index=True, comment="设备出厂序列号快照")
    ingest_channel = Column(String(20), default="ONLINE_AGENT", nullable=False, index=True, comment="接入通道: ONLINE_AGENT, OFFLINE_PACKAGE")
    event_type = Column(String(30), default="ALARM", nullable=False, index=True, comment="事件类型: ALARM, ALARM_WITH_CURVE, PRESSURE_CURVE, DIAG_PACKAGE")
    severity = Column(String(20), default="INFO", nullable=False, index=True, comment="严重程度: INFO, MEDIUM, HIGH, CRITICAL")
    alarm_code = Column(String(50), nullable=True, index=True, comment="报警代码")
    alarm_message = Column(Text, nullable=True, comment="报警或事件摘要")
    occurred_at = Column(DateTime, default=datetime.now, nullable=False, index=True, comment="事件发生/导出时间")
    running_hours_snapshot = Column(Float, nullable=True, comment="事件发生时设备累计运行工时")
    payload_json = Column(JSON, default=dict, nullable=True, comment="完整报警上下文/打压曲线点阵/日志摘要JSONB")
    package_file_path = Column(String(255), nullable=True, comment="离线诊断包本地存档相对路径")
    package_sha256 = Column(String(64), nullable=True, comment="离线诊断包SHA-256防篡改校验和")
    linked_ticket_id = Column(BigInteger, ForeignKey("mm_asm_ticket.id", ondelete="SET NULL"), nullable=True, index=True, comment="已转入或关联的售后工单ID")

    asset = relationship("EquipmentAsset", foreign_keys=[asset_id])
    linked_ticket = relationship("AsmTicket", foreign_keys=[linked_ticket_id])
