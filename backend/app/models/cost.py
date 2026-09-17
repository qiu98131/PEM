from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class CostRate(BaseModel):
    """
    工时与制造费用费率基准表 (Cost Rate Master Data)
    用于将 MES 车间报工工时换算为直接人工费用与制造费用分摊
    """
    __tablename__ = "mm_erp_cost_rate"

    work_center = Column(String(50), nullable=False, index=True, comment="所属工段/工作中心 (MACHINING, ASSEMBLY, PRESSURE_TEST, WELDING)")
    labor_rate_per_hour = Column(Float, default=60.0, nullable=False, comment="综合人工工时费率 (元/工时)")
    overhead_rate_per_hour = Column(Float, default=40.0, nullable=False, comment="制造费用分摊率 (元/工时)")
    effective_year_month = Column(String(10), nullable=False, index=True, comment="生效年月 (如 2026-09)")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="费率制定依据与备注")


class JobCostCard(BaseModel):
    """
    非标作业号生产成本卡片 / 成本核算台账主表 (Job Cost Ledger)
    对标 SAP CO-PC 生产成本控制与 CO-PA 获利能力分析：
    围绕非标作业号 (T26xxx/P26xxx) 归集四维实际制造成本，并与标准成本对账，核算合同制造毛利
    """
    __tablename__ = "mm_erp_job_cost_card"

    job_no = Column(String(20), nullable=False, unique=True, index=True, comment="非标作业号 (T26012/P26012)")
    order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联销售订单ID")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联项目台账ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="主产成品物料ID")
    material_code = Column(String(50), nullable=False, comment="主产成品物料编码快照")
    material_name = Column(String(100), nullable=False, comment="主产成品物料名称快照")
    plan_qty = Column(Float, default=1.0, nullable=False, comment="计划生产台数/件数")
    completed_qty = Column(Float, default=0.0, nullable=False, comment="实际完工入库数量")

    # 合同收入
    revenue_amount = Column(Float, default=0.0, nullable=False, comment="销售合同不含税收入 (元)")

    # 四维标准成本 (MBOM 递归卷积快照)
    std_material_cost = Column(Float, default=0.0, nullable=False, comment="标准直接材料成本")
    std_subcontract_cost = Column(Float, default=0.0, nullable=False, comment="标准委外加工成本")
    std_labor_cost = Column(Float, default=0.0, nullable=False, comment="标准直接人工成本")
    std_overhead_cost = Column(Float, default=0.0, nullable=False, comment="标准制造费用分摊")
    std_total_cost = Column(Float, default=0.0, nullable=False, comment="标准总制造成本")

    # 四维实际制造成本 (凭证流水归集)
    actual_material_cost = Column(Float, default=0.0, nullable=False, comment="实际直接材料成本 (车间领料凭证)")
    actual_subcontract_cost = Column(Float, default=0.0, nullable=False, comment="实际委外加工成本 (外协入库台账)")
    actual_labor_cost = Column(Float, default=0.0, nullable=False, comment="实际直接人工成本 (车间报工工时换算)")
    actual_overhead_cost = Column(Float, default=0.0, nullable=False, comment="实际制造费用分摊 (工时分摊)")
    actual_total_cost = Column(Float, default=0.0, nullable=False, comment="实际总制造成本")

    # 成本差异与毛利分析
    variance_amount = Column(Float, default=0.0, nullable=False, comment="成本差异金额 (实际 - 标准，正数代表超支)")
    variance_rate = Column(Float, default=0.0, nullable=False, comment="成本差异率 (%)")
    gross_profit = Column(Float, default=0.0, nullable=False, comment="制造毛利额 (不含税收入 - 实际总成本)")
    gross_margin = Column(Float, default=0.0, nullable=False, comment="制造毛利率 (%)")

    # 结算状态与闭环
    settlement_status = Column(String(30), default="IN_PROGRESS", nullable=False, index=True, comment="状态: IN_PROGRESS 生产归集中, SETTLED 完工已结, CLOSED 月结冻结")
    settled_at = Column(DateTime, nullable=True, comment="完工结算结转时间")
    closed_at = Column(DateTime, nullable=True, comment="月结冻结归档时间")
    notes = Column(Text, nullable=True, comment="核算说明与差异原因剖析")

    # 关联
    order = relationship("SalesOrder", foreign_keys=[order_id])
    project = relationship("Project", foreign_keys=[project_id])
    material = relationship("Material", foreign_keys=[material_id])
    cost_items = relationship("JobCostItem", back_populates="cost_card", cascade="all, delete-orphan", order_by="JobCostItem.id.desc()")


class JobCostItem(BaseModel):
    """
    作业成本归集凭证明细流水表 (Job Cost Item Ledger)
    每一笔计入作业成本的凭证来源明细（领料出库、外协回厂、车间报工工时）
    """
    __tablename__ = "mm_erp_job_cost_item"

    job_card_id = Column(BigInteger, ForeignKey("mm_erp_job_cost_card.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属成本卡片ID")
    job_no = Column(String(20), nullable=False, index=True, comment="非标作业号")
    cost_category = Column(String(30), nullable=False, index=True, comment="成本要素分类: DIRECT_MATERIAL, SUBCONTRACT, DIRECT_LABOR, OVERHEAD")
    source_doc_type = Column(String(30), nullable=False, comment="源凭证类型: STOCK_MOVEMENT, SUBCONTRACT_ORDER, WORK_REPORT, OVERHEAD_ALLOCATION")
    source_doc_id = Column(BigInteger, nullable=True, comment="源单主键ID")
    source_doc_no = Column(String(50), nullable=True, index=True, comment="源单凭证号 (如 MOV-xxx, SCO-xxx)")

    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="SET NULL"), nullable=True, comment="关联物料ID (针对材料与外协)")
    material_code = Column(String(50), nullable=True, comment="物料编码快照")
    material_name = Column(String(100), nullable=True, comment="物料名称快照")
    work_order_id = Column(BigInteger, ForeignKey("mm_mes_work_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联合同/车间工单ID")
    work_order_no = Column(String(50), nullable=True, comment="工单号快照")

    quantity = Column(Float, nullable=False, default=1.0, comment="数量/工时 (领料量/外协量/报工工时)")
    unit = Column(String(20), nullable=False, default="件", comment="单位 (件/KG/小时)")
    unit_price = Column(Float, nullable=False, default=0.0, comment="单价/工时费率 (元)")
    total_cost = Column(Float, nullable=False, default=0.0, comment="计入成本金额 (元)")
    occurred_at = Column(DateTime, nullable=False, default=datetime.utcnow, comment="业务凭证实际发生时间")
    notes = Column(Text, nullable=True, comment="费用说明与凭证摘要")

    cost_card = relationship("JobCostCard", back_populates="cost_items")
    material = relationship("Material", foreign_keys=[material_id])
    work_order = relationship("WorkOrder", foreign_keys=[work_order_id])
