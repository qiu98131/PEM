from sqlalchemy import JSON, BigInteger, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class SalesOrder(BaseModel):
    """
    销售订单抬头表 (mm_erp_sales_order)
    对标 SAP SD 销售订单 Header 模型：
    - 统领客户、合同金额、交期与非标作业号（T26xxx/P26xxx）；
    - 状态机：DRAFT(草稿) -> IN_REVIEW(评审中) -> CONFIRMED(已确认/已签发T号) -> IN_PRODUCTION(生产中) -> DELIVERED(已发货) -> CLOSED(已关闭)
    """
    __tablename__ = "mm_erp_sales_order"

    order_no = Column(String(50), unique=True, index=True, nullable=False, comment="订单编号 (如 SO-2026-001)")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="客户主档ID")
    customer_name = Column(String(100), nullable=False, comment="客户名称快照")
    job_no = Column(String(20), index=True, nullable=True, comment="非标作业号 (T26012/P26012，confirm原子签发)")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联作业号台账/项目ID")
    order_type = Column(String(20), default="T", nullable=False, comment="订单类型: T(非标整机), P(非标配件), STD(标准品), PROTOTYPE(样机试制)")
    status = Column(String(30), default="DRAFT", nullable=False, comment="状态: DRAFT, IN_REVIEW, CONFIRMED, IN_PRODUCTION, DELIVERED, CLOSED, CANCELLED")
    sign_date = Column(Date, nullable=True, comment="合同签订日期")
    promise_date = Column(Date, nullable=True, comment="整体承诺交期")
    total_amount = Column(Float, default=0.0, nullable=False, comment="合同总金额(含税)")
    tax_rate = Column(Float, default=0.13, nullable=False, comment="增值税税率")
    flow_instance_id = Column(BigInteger, nullable=True, comment="关联审批流实例ID")
    notes = Column(Text, nullable=True, comment="订单技术与商务备注")

    # ================= 商务合同与自评风险信息 =================
    contract_no = Column(String(100), nullable=True, index=True, comment="合同编号")
    contract_type = Column(String(20), default="A", nullable=False, comment="合同类型: A, B, C")
    risk_level = Column(String(20), default="LOW", nullable=False, comment="销售自评风险等级: LOW, MEDIUM, HIGH")
    risk_attachments = Column(JSON, nullable=True, default=list, comment="风险评估依据多附件列表 [{name, url, size, uploaded_at}]")
    contract_attachments = Column(JSON, nullable=True, default=list, comment="合同多附件列表 [{name, url, size, uploaded_at}]")
    salesperson_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="销售员用户ID")
    salesperson_name = Column(String(50), nullable=True, comment="销售员姓名")

    # ================= 市场部审核把关与风险识别 =================
    market_adoption_opinion = Column(Text, nullable=True, comment="市场部意见采纳汇总")
    market_risk_identification = Column(Text, nullable=True, comment="市场部专业风险识别")

    # ================= 领导终审意见与推送交底 =================
    leadership_opinion_receivers = Column(JSON, nullable=True, default=list, comment="领导意见接收人员配置 [{user_id, username, real_name, is_read, read_at}]")
    leadership_vp_comment = Column(Text, nullable=True, comment="分管副总意见")
    leadership_gm_comment = Column(Text, nullable=True, comment="总经理意见")

    # ================= 销售通知单与技术派工协同 =================
    has_automation = Column(Boolean, default=False, nullable=False, comment="是否包含自动化/电气控制设计")
    sales_notice_no = Column(String(50), nullable=True, index=True, comment="销售通知单号 (如 SN-2026-001)")
    sales_notice_issued = Column(Boolean, default=False, nullable=False, comment="是否已出具销售通知转技术")
    sales_notice_time = Column(DateTime, nullable=True, comment="销售通知出具时间")
    sales_notice_notes = Column(Text, nullable=True, comment="销售通知交底与特殊技术协议说明")
    mech_designer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="技术部(机械)主责设计师ID")
    mech_designer_name = Column(String(50), nullable=True, comment="技术部(机械)主责设计师姓名")
    auto_designer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="技术中心(自动化)主责设计师ID")
    auto_designer_name = Column(String(50), nullable=True, comment="技术中心(自动化)主责设计师姓名")

    # ================= 关联技术协议 =================
    technical_agreement_id = Column(BigInteger, ForeignKey("mm_erp_technical_agreement.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联合同技术协议ID")
    technical_agreement_no = Column(String(50), nullable=True, comment="技术协议编号快照")

    customer = relationship("Customer", foreign_keys=[customer_id])
    project = relationship("Project", foreign_keys=[project_id])
    salesperson = relationship("User", foreign_keys=[salesperson_id])
    mech_designer = relationship("User", foreign_keys=[mech_designer_id])
    auto_designer = relationship("User", foreign_keys=[auto_designer_id])
    technical_agreement = relationship("TechnicalAgreement", foreign_keys=[technical_agreement_id])
    lines = relationship("SalesOrderLine", back_populates="order", cascade="all, delete-orphan", order_by="SalesOrderLine.line_no")
    schedules = relationship("SalesOrderSchedule", back_populates="order", cascade="all, delete-orphan")


class SalesOrderLine(BaseModel):
    """
    销售订单行项目表 (mm_erp_sales_order_line)
    对标 SAP SD 行项目 Item：
    - 严格绑定物料与当前生效制造 BOM (bom_type == MBOM 且 is_current_effective == True)
    """
    __tablename__ = "mm_erp_sales_order_line"

    order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属销售订单ID")
    line_no = Column(Integer, default=1, nullable=False, comment="行项目序号 (如 1, 2, 3)")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="物料主档ID")
    material_code = Column(String(50), nullable=False, comment="物料编码快照")
    material_name = Column(String(100), nullable=False, comment="物料名称快照")
    spec = Column(String(100), nullable=True, comment="规格型号快照")
    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id", ondelete="SET NULL"), nullable=True, comment="关联绑定的制造BOM ID")
    qty = Column(Float, default=1.0, nullable=False, comment="订购数量")
    unit = Column(String(20), default="台", nullable=False, comment="单位")
    unit_price = Column(Float, default=0.0, nullable=False, comment="含税单价")
    tax_rate = Column(Float, default=0.13, nullable=False, comment="增值税税率")
    amount = Column(Float, default=0.0, nullable=False, comment="行含税总金额")
    is_closed = Column(Boolean, default=False, nullable=False, comment="行是否关闭")
    notes = Column(Text, nullable=True, comment="行备注说明")

    order = relationship("SalesOrder", back_populates="lines")
    material = relationship("Material", foreign_keys=[material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])
    schedules = relationship("SalesOrderSchedule", back_populates="line", cascade="all, delete-orphan")


class SalesOrderSchedule(BaseModel):
    """
    销售订单交付计划行表 (mm_erp_so_schedule)
    对标 SAP SD 计划行 Schedule Line：
    - 支持同一订单多台套分批交付（如 -01, -02）并承载具体交付承诺日期；
    - 作为三期主生产计划 MPS 的毛需求直通来源。
    """
    __tablename__ = "mm_erp_so_schedule"

    order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属销售订单ID")
    line_id = Column(BigInteger, ForeignKey("mm_erp_sales_order_line.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属订单行ID")
    set_no = Column(String(20), default="-01", nullable=False, comment="台套序号: -01, -02 等")
    qty = Column(Float, default=1.0, nullable=False, comment="本批计划交付数量")
    promise_date = Column(Date, nullable=False, comment="本批承诺交期")
    shipped_qty = Column(Float, default=0.0, nullable=False, comment="已发货交付数量")
    status = Column(String(30), default="PENDING", nullable=False, comment="状态: PENDING(待排产), PLANNED(已纳入MPS), IN_PRODUCTION(生产中), SHIPPED(已发货)")
    is_mps_planned = Column(Boolean, default=False, nullable=False, comment="是否已被MPS主生产计划排产纳入")
    mps_line_id = Column(BigInteger, ForeignKey("mm_erp_mps_line.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联MPS明细行ID")
    notes = Column(Text, nullable=True, comment="分批发运说明")

    order = relationship("SalesOrder", back_populates="schedules")
    line = relationship("SalesOrderLine", back_populates="schedules")
