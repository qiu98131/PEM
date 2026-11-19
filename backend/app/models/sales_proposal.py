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


class SolutionProposal(BaseModel):
    """
    售前方案制作主表 (mm_erp_solution_proposal)
    承载客户需求对接、技术规格与工况参数设定、核心拟选配置清单与方案附件。
    状态机: DRAFT(草稿) -> REVIEWING(评审中) -> APPROVED(评审通过) / REJECTED(驳回) -> QUOTED(已报价) -> CONVERTED(已转技术协议)
    """
    __tablename__ = "mm_erp_solution_proposal"

    proposal_no = Column(String(50), unique=True, index=True, nullable=False, comment="方案编号 (如 SOL-2026-001)")
    title = Column(String(150), nullable=False, comment="方案主题/名称")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联客户主档ID")
    customer_name = Column(String(100), nullable=False, comment="客户名称快照")
    version = Column(String(20), default="V1.0", nullable=False, comment="方案版本号")
    status = Column(
        String(30),
        default="DRAFT",
        nullable=False,
        index=True,
        comment="状态: DRAFT, REVIEWING, APPROVED, REJECTED, QUOTED, CONVERTED"
    )
    author_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="方案编制人ID")
    author_name = Column(String(50), nullable=True, comment="编制人姓名")
    lead_time_days = Column(Integer, default=45, nullable=True, comment="预估制造交期(天)")
    budget_amount = Column(Float, default=0.0, nullable=True, comment="客户预算/预估投资(元)")

    # ================= 核心工况参数与装备技术指标 =================
    target_device_type = Column(String(100), nullable=True, comment="目标装备型号/类别 (如 超高压气体增压试验机)")
    pressure_rating = Column(String(50), nullable=True, comment="额定/最高工作压力 (如 140MPa)")
    medium = Column(String(50), nullable=True, comment="工作介质 (如 洁净水/液压油/氮气)")
    flow_rate = Column(String(50), nullable=True, comment="额定流量 (如 5.5 L/min)")
    temperature_range = Column(String(50), nullable=True, comment="工作温度范围 (如 -40℃ ~ +120℃)")
    drive_mode = Column(String(50), nullable=True, comment="驱动方式 (如 气动驱动/伺服电动/液压驱动)")
    control_system = Column(String(50), nullable=True, comment="控制系统 (如 PLC+上位工控机/自动化触控屏)")
    explosion_proof = Column(Boolean, default=False, nullable=False, comment="是否防爆")
    technical_summary = Column(Text, nullable=True, comment="技术方案概述与工艺技术路线")

    # ================= 拟选核心配置与方案附件 =================
    # [{item_name, spec_model, qty, unit, estimated_cost, supplier_candidate, notes}]
    configurations = Column(JSON, nullable=True, default=list, comment="拟选核心组件配置清单")
    # [{name, url, size, uploaded_at}]
    attachments = Column(JSON, nullable=True, default=list, comment="技术方案附件列表")
    notes = Column(Text, nullable=True, comment="商务或特殊要求说明")

    customer = relationship("Customer", foreign_keys=[customer_id])
    author = relationship("User", foreign_keys=[author_id])
    reviews = relationship(
        "ProposalReview",
        back_populates="proposal",
        cascade="all, delete-orphan",
        order_by="ProposalReview.id.asc()"
    )
    quotations = relationship("Quotation", back_populates="proposal")
    agreements = relationship("TechnicalAgreement", back_populates="proposal")


class ProposalReview(BaseModel):
    """
    方案多部门联合评审记录表 (mm_erp_proposal_review)
    覆盖技术工艺、制造交付、物保成本等多维度可行性打分与风险评估。
    """
    __tablename__ = "mm_erp_proposal_review"

    proposal_id = Column(
        BigInteger,
        ForeignKey("mm_erp_solution_proposal.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="关联方案ID"
    )
    reviewer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="评审人ID")
    reviewer_name = Column(String(50), nullable=False, comment="评审人姓名")
    dept_name = Column(String(50), nullable=False, comment="评审部门 (技术部/生产部/物保部/质保部/销售部)")
    review_result = Column(String(20), default="APPROVED", nullable=False, comment="评审结论: APPROVED, REJECTED, REVISE")
    feasibility_score = Column(Integer, default=90, nullable=False, comment="综合可行性评分 (0-100)")
    delivery_assessment = Column(String(50), default="FEASIBLE", nullable=True, comment="交期评估 (FEASIBLE/TIGHT/RISKY)")
    tech_risks = Column(Text, nullable=True, comment="技术与工艺难点及风险点")
    cost_risks = Column(Text, nullable=True, comment="采购与制造成本风险点")
    comment = Column(Text, nullable=True, comment="综合评审意见")
    reviewed_at = Column(DateTime, default=datetime.now, nullable=False, comment="评审签署时间")

    proposal = relationship("SolutionProposal", back_populates="reviews")
    reviewer = relationship("User", foreign_keys=[reviewer_id])


class Quotation(BaseModel):
    """
    方案销售报价单主表 (mm_erp_quotation)
    承载分项成本测算 (料/工/费/运/设计)、毛利率与总价联动、商务付款条款约定以及客户满意确认。
    状态机: DRAFT(草稿) -> SENT(已报客户) -> CUSTOMER_ACCEPTED(客户满意/接受) / CUSTOMER_REJECTED(客户驳回) -> CONVERTED(已转技术协议)
    """
    __tablename__ = "mm_erp_quotation"

    quotation_no = Column(String(50), unique=True, index=True, nullable=False, comment="报价单号 (如 QT-2026-001)")
    proposal_id = Column(BigInteger, ForeignKey("mm_erp_solution_proposal.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联方案ID")
    proposal_no = Column(String(50), nullable=True, comment="关联方案编号快照")
    title = Column(String(150), nullable=False, comment="报价单主题")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="客户主档ID")
    customer_name = Column(String(100), nullable=False, comment="客户名称快照")
    version = Column(String(20), default="V1.0", nullable=False, comment="报价版本")
    status = Column(
        String(30),
        default="DRAFT",
        nullable=False,
        index=True,
        comment="状态: DRAFT, SENT, CUSTOMER_ACCEPTED, CUSTOMER_REJECTED, CONVERTED, EXPIRED"
    )
    salesperson_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="销售负责人ID")
    salesperson_name = Column(String(50), nullable=True, comment="销售负责人姓名")
    validity_days = Column(Integer, default=30, nullable=False, comment="报价有效期(天)")
    expiry_date = Column(Date, nullable=True, comment="报价失效日期")
    delivery_cycle_days = Column(Integer, default=45, nullable=False, comment="承诺制造交期(天)")

    # ================= 分项成本构成测算 =================
    material_cost = Column(Float, default=0.0, nullable=False, comment="原材料及核心外购件成本")
    manufacturing_cost = Column(Float, default=0.0, nullable=False, comment="机加自制加工费")
    outsource_cost = Column(Float, default=0.0, nullable=False, comment="工序外协与热表处理费")
    assembly_test_cost = Column(Float, default=0.0, nullable=False, comment="装配调试与出厂检验费")
    dev_design_cost = Column(Float, default=0.0, nullable=False, comment="专项研发与设计费")
    shipping_cost = Column(Float, default=0.0, nullable=False, comment="包装运输与现场就位费")
    total_cost = Column(Float, default=0.0, nullable=False, comment="核算成本合计")

    # ================= 价格构成与毛利测算 =================
    profit_rate = Column(Float, default=0.25, nullable=False, comment="目标毛利率 (如 0.25 代表 25%)")
    tax_rate = Column(Float, default=0.13, nullable=False, comment="增值税税率 (0.13)")
    discount_amount = Column(Float, default=0.0, nullable=False, comment="商务让利优惠金额")
    total_quote_price = Column(Float, default=0.0, nullable=False, comment="最终含税总报价")

    # ================= 商务付款约定与客户反馈 =================
    payment_terms = Column(Text, nullable=True, comment="商务付款条件约定 (如: 预付30%, 发货前30%, 初验30%, 质保10%)")
    customer_feedback = Column(Text, nullable=True, comment="客户商务与技术反馈/谈判记录")
    accepted_at = Column(DateTime, nullable=True, comment="客户满意确认时间")

    # [{line_no, item_name, spec, qty, unit, unit_cost, unit_price, total_price, notes}]
    items = Column(JSON, nullable=True, default=list, comment="报价明细行列表")
    attachments = Column(JSON, nullable=True, default=list, comment="报价书及附件列表")
    notes = Column(Text, nullable=True, comment="备注说明")

    proposal = relationship("SolutionProposal", back_populates="quotations")
    customer = relationship("Customer", foreign_keys=[customer_id])
    salesperson = relationship("User", foreign_keys=[salesperson_id])
    agreements = relationship("TechnicalAgreement", back_populates="quotation")


class TechnicalAgreement(BaseModel):
    """
    技术协议表 (mm_erp_technical_agreement)
    用户满意后由报价单转化生成，锁定技术规格、工况指标、供货范围与验收标准，作为后续签发非标订单与排产的技术交底法定凭据。
    状态机: DRAFT(草稿) -> UNDER_SIGNING(签署中) -> SIGNED_EFFECTIVE(已签署生效) -> SUPERSEDED(已升版) -> TERMINATED(已终止)
    """
    __tablename__ = "mm_erp_technical_agreement"

    agreement_no = Column(String(50), unique=True, index=True, nullable=False, comment="技术协议编号 (如 TA-2026-001)")
    title = Column(String(150), nullable=False, comment="技术协议名称")
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="客户主档ID")
    customer_name = Column(String(100), nullable=False, comment="客户名称快照")
    proposal_id = Column(BigInteger, ForeignKey("mm_erp_solution_proposal.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联方案ID")
    proposal_no = Column(String(50), nullable=True, comment="方案编号快照")
    quotation_id = Column(BigInteger, ForeignKey("mm_erp_quotation.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联报价单ID")
    quotation_no = Column(String(50), nullable=True, comment="报价单号快照")
    sales_order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联后续生成的销售订单ID")
    sales_order_no = Column(String(50), nullable=True, comment="销售订单编号快照")
    version = Column(String(20), default="V1.0", nullable=False, comment="协议版本号")
    status = Column(
        String(30),
        default="DRAFT",
        nullable=False,
        index=True,
        comment="状态: DRAFT, UNDER_SIGNING, SIGNED_EFFECTIVE, SUPERSEDED, TERMINATED"
    )

    # ================= 技术条款与工况指标规范 =================
    technical_params = Column(JSON, nullable=True, default=dict, comment="核心工况与设计技术参数集快照")
    acceptance_criteria = Column(Text, nullable=True, comment="验收标准与检测试验规范 (如保压测试要求/泄漏率指标)")
    # [{item_name, spec, qty, unit, category, is_wear_part}]
    scope_of_supply = Column(JSON, nullable=True, default=list, comment="供货范围与备件清单")
    doc_deliverables = Column(Text, nullable=True, comment="随机交付技术文件清单")
    warranty_period_months = Column(Integer, default=12, nullable=False, comment="质量保证期(月)")
    service_commitment = Column(Text, nullable=True, comment="售后服务承诺与故障响应时限")

    # ================= 签署与生效信息 =================
    sign_date = Column(Date, nullable=True, comment="双方签署日期")
    effective_date = Column(Date, nullable=True, comment="协议正式生效日期")
    our_signatory = Column(String(50), nullable=True, comment="我方签署代表姓名")
    customer_signatory = Column(String(50), nullable=True, comment="客户签署代表姓名")
    attachments = Column(JSON, nullable=True, default=list, comment="协议正式签字盖章件附件列表")
    notes = Column(Text, nullable=True, comment="补充协议说明")

    proposal = relationship("SolutionProposal", back_populates="agreements")
    quotation = relationship("Quotation", back_populates="agreements")
    customer = relationship("Customer", foreign_keys=[customer_id])
    sales_order = relationship("SalesOrder", foreign_keys=[sales_order_id])
