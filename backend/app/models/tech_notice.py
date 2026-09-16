from sqlalchemy import JSON, BigInteger, Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class TechNotice(BaseModel):
    """
    技术通知单主表 (mm_plm_tech_notice)
    支持非标作业号多批次长周期关键件提前采购提报与技术交底：
    - 编号固定规则: {job_no}J-{seq:02d} (如 T26012J-01, P26012J-01)
    - 编制主体: 技术部 (机械设计组 MECH) 或 技术中心 (自动化设计组 AUTO)
    - 状态机: DRAFT(草稿) -> IN_REVIEW(审核中) -> APPROVED(已核准/下发采购) -> REJECTED(已驳回)
    - 协同闭环: 审核通过后自动生成物保部采购任务，并推送钉钉官方待办任务至唐波
    """
    __tablename__ = "mm_plm_tech_notice"

    notice_no = Column(String(50), unique=True, index=True, nullable=False, comment="技术通知单编号 (如 T26012J-01, P26012J-01)")
    job_no = Column(String(20), index=True, nullable=False, comment="所属非标作业号 (如 T26012, P26012)")
    order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联销售订单ID")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联项目台账ID")
    dept_type = Column(String(20), default="MECH", nullable=False, comment="出具部门类型: MECH(技术部机械设计), AUTO(技术中心自动化设计)")
    dept_name = Column(String(50), default="技术部", nullable=False, comment="部门名称快照")
    designer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="编制/主责设计师ID")
    designer_name = Column(String(50), nullable=True, comment="设计师姓名快照")
    title = Column(String(200), nullable=False, comment="技术通知单标题")
    notice_type = Column(String(30), default="LONG_LEAD", nullable=False, comment="通知类型: LONG_LEAD(长周期物品采购), DESIGN_CHANGE(设计答疑变更), SPECIAL_CRAFT(特种工艺外协)")
    seq_no = Column(Integer, default=1, nullable=False, comment="当前作业号下流水批次序号 (如 1 对应 J-01)")
    status = Column(String(30), default="DRAFT", nullable=False, comment="状态: DRAFT(草稿), IN_REVIEW(审核中), APPROVED(已核准/已下发采购), REJECTED(已驳回)")
    urgency_level = Column(String(20), default="NORMAL", nullable=False, comment="紧急程度: NORMAL(普通), URGENT(紧迫), TOP_URGENT(特急/瓶颈件)")
    description = Column(Text, nullable=True, comment="技术通知说明与工艺交底")
    attachments = Column(JSON, default=list, nullable=True, comment="技术规格书与草图附件 [{name, url, size, uploaded_at}]")
    approver_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="审核人ID")
    approver_name = Column(String(50), nullable=True, comment="审核人姓名")
    approval_time = Column(DateTime, nullable=True, comment="审核通过/驳回时间")
    approval_comment = Column(Text, nullable=True, comment="审核审批意见")
    dingtalk_todo_id = Column(String(100), nullable=True, index=True, comment="主管审批钉钉待办任务ID")
    purchase_dingtalk_todo_id = Column(String(100), nullable=True, index=True, comment="物保部采购钉钉待办任务ID")

    items = relationship("TechNoticeItem", back_populates="notice", cascade="all, delete-orphan", order_by="TechNoticeItem.item_no")
    order = relationship("SalesOrder", foreign_keys=[order_id])
    project = relationship("Project", foreign_keys=[project_id])
    designer = relationship("User", foreign_keys=[designer_id])
    approver = relationship("User", foreign_keys=[approver_id])


class TechNoticeItem(BaseModel):
    """
    技术通知单长周期采购物品明细表 (mm_plm_tech_notice_item)
    对标非标装备敏捷采购交底：
    - 零部件编码遵从 AGENTS.md 规范: {job_no}-{原始零件码}[M]
    - 承载供货周期、要求到货日期、建议品牌/供应商与技术协议关键参数
    """
    __tablename__ = "mm_plm_tech_notice_item"

    notice_id = Column(BigInteger, ForeignKey("mm_plm_tech_notice.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属技术通知单ID")
    item_no = Column(Integer, default=1, nullable=False, comment="行序号 (1, 2, 3...)")
    item_code = Column(String(50), nullable=False, comment="物料/零件编码 (如 T26012-JT75.1-1, T26012-JT75.1-1M)")
    item_name = Column(String(100), nullable=False, comment="物品名称")
    spec = Column(String(200), nullable=True, comment="规格型号/材质快照")
    qty = Column(Float, default=1.0, nullable=False, comment="提报采购数量")
    unit = Column(String(20), default="台", nullable=False, comment="计量单位")
    is_long_lead = Column(Boolean, default=True, nullable=False, comment="是否属于长周期物资")
    lead_time_days = Column(Integer, default=30, nullable=True, comment="预计供货采购周期(天)")
    required_date = Column(Date, nullable=True, comment="要求到货日期")
    suggested_supplier = Column(String(100), nullable=True, comment="建议供应商/推荐品牌")
    technical_requirement = Column(Text, nullable=True, comment="采购技术协议关键参数/质量标准")
    item_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联物料主档ID(可选)")
    status = Column(String(30), default="PENDING", nullable=False, comment="采购流转状态: PENDING(待采购), IN_PURCHASE(采购中/已订货), ARRIVED(已到货入库)")
    purchase_order_no = Column(String(50), nullable=True, comment="关联采购订单号(如有)")

    notice = relationship("TechNotice", back_populates="items")
    material = relationship("Material", foreign_keys=[item_material_id])
