from sqlalchemy import BigInteger, Column, Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Project(BaseModel):
    """ERP 项目立项与非标作业号台账主表 (mm_erp_project，三期升级支持 T26xxx/P26xxx 作业台账)"""
    __tablename__ = "mm_erp_project"

    project_no = Column(String(50), unique=True, index=True, nullable=False, comment="项目编号") # e.g. PRJ-2026-001 或 T26012
    name = Column(String(100), nullable=False, comment="项目名称") # e.g. 某航天客户70MPa爆破水压试验台
    customer_id = Column(BigInteger, ForeignKey("mm_erp_customer.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联客户主档ID")
    customer = Column(String(100), nullable=False, comment="客户名称 (兼容快照)")
    delivery_date = Column(Date, nullable=True, comment="交付交期")
    status = Column(String(30), default="IN_PRODUCTION", comment="状态: PLANNING, IN_PRODUCTION, COMMISSIONING, TESTING, DELIVERED, CLOSED")
    total_amount = Column(Float, default=0.0, comment="项目总金额")
    target_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=True, comment="对应整机物料ID") # 对应的整机物料
    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id"), nullable=True, comment="关联BOM主表ID")
    manager_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="项目负责人用户ID")
    manager_name = Column(String(50), nullable=True, comment="项目负责人姓名")
    notes = Column(Text, nullable=True, comment="技术备注说明")

    # ================= 三期扩展：非标作业号唯一台账属性 =================
    job_no = Column(String(20), unique=True, index=True, nullable=True, comment="非标作业号 (T26012/P26012，全局唯一)")
    job_type = Column(String(10), default="T", nullable=True, comment="作业号类型: T(整机), P(配件)")
    seq_no = Column(Integer, nullable=True, comment="当年度自增流水序号 (如 12)")
    yy = Column(Integer, nullable=True, comment="两位年份 (如 26 代表 2026 年)")
    sales_order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联销售订单ID")
    pnl_close_date = Column(Date, nullable=True, comment="成本与损益结项关账日期")

    customer_rel = relationship("Customer", foreign_keys=[customer_id], back_populates="projects")
    target_material = relationship("Material", foreign_keys=[target_material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])
    manager = relationship("User", foreign_keys=[manager_id])
    work_orders = relationship("WorkOrder", back_populates="project")
    sales_order = relationship("SalesOrder", foreign_keys=[sales_order_id])


# 别名导出，支持语义化引用 Job
Job = Project
