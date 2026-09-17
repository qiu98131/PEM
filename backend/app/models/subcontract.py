from typing import Optional

from sqlalchemy import (
    BigInteger,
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


class SubcontractOrder(BaseModel):
    """
    外协委外加工订单主表 (Subcontract Order Header)
    对标 SAP MM-SUB 委外工序与委外加工管理体系：
    1. 贯穿非标作业号与零件毛坯（Blank: M）
    2. 支持 MRP SUB 建议转化、车间工单工序外协与手工建单
    3. 严格遵循 ADR-001 凭证驱动毛坯发料出库与完工入库
    """
    __tablename__ = "mm_erp_subcontract_order"

    order_no = Column(String(50), nullable=False, unique=True, index=True, comment="外协委外订单号 (如 SCO-20260917-001)")
    title = Column(String(150), nullable=False, comment="外协加工主题")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="RESTRICT"), nullable=False, index=True, comment="外协加工商ID")
    status = Column(String(30), default="DRAFT", nullable=False, index=True, comment="状态: DRAFT, PENDING_APPROVAL, APPROVED, ISSUED, PARTIALLY_RECEIVED, COMPLETED, CANCELLED")
    source_type = Column(String(30), default="MANUAL", nullable=False, comment="来源类型: MRP, WORK_ORDER, MANUAL")
    source_id = Column(BigInteger, nullable=True, comment="关联需求源ID (如 MrpSuggestion ID)")
    total_processing_fee = Column(Float, default=0.0, nullable=False, comment="委外加工费总金额 (含税)")
    total_tax_amount = Column(Float, default=0.0, nullable=False, comment="加工费税额")
    currency = Column(String(10), default="CNY", nullable=False, comment="币种")
    order_date = Column(Date, nullable=False, comment="外协开单日期")
    buyer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="经办采购/外协员ID")
    buyer_name = Column(String(50), nullable=True, comment="经办人姓名")
    approved_at = Column(DateTime, nullable=True, comment="审批通过时间")
    notes = Column(Text, nullable=True, comment="外协工艺要求与检验技术标准说明")

    # 关联
    supplier = relationship("Supplier", foreign_keys=[supplier_id])
    buyer = relationship("User", foreign_keys=[buyer_id])
    lines = relationship("SubcontractLine", back_populates="order", cascade="all, delete-orphan", order_by="SubcontractLine.line_no")
    components = relationship("SubcontractComponent", back_populates="order", cascade="all, delete-orphan")

    @property
    def supplier_name(self) -> Optional[str]:
        return self.supplier.supplier_name if self.supplier else None


class SubcontractLine(BaseModel):
    """
    外协加工产出明细行 (Subcontract Item Line)
    记录外协的目标产出品、非标作业号、加工费单价及交期
    """
    __tablename__ = "mm_erp_subcontract_line"

    order_id = Column(BigInteger, ForeignKey("mm_erp_subcontract_order.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属外协订单ID")
    line_no = Column(Integer, default=1, nullable=False, comment="行号")
    target_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="加工目标零件物料ID")
    target_material_code = Column(String(50), nullable=False, comment="加工目标零件编码快照")
    target_material_name = Column(String(100), nullable=False, comment="加工目标零件名称快照")
    job_no = Column(String(20), nullable=True, index=True, comment="非标作业号 (T26xxx/P26xxx，贯穿主物料)")
    plan_qty = Column(Float, default=1.0, nullable=False, comment="外协加工计划数量")
    completed_qty = Column(Float, default=0.0, nullable=False, comment="已回厂质检合格入库数量")
    unit = Column(String(20), default="件", nullable=False, comment="物料单位")
    unit_processing_fee = Column(Float, default=0.0, nullable=False, comment="加工费单价(含税)")
    tax_rate = Column(Float, default=0.13, nullable=False, comment="增值税率")
    total_fee = Column(Float, default=0.0, nullable=False, comment="该行加工费总计")
    need_date = Column(Date, nullable=False, comment="要求完工交期")
    work_order_id = Column(BigInteger, nullable=True, comment="关联车间工单ID")
    routing_step_id = Column(BigInteger, nullable=True, comment="关联外协工序ID")
    process_requirement = Column(Text, nullable=True, comment="外协工序要求与公差标准 (如: 调质处理 HB240-280, 粗车留余量2mm)")
    drawing_doc_id = Column(BigInteger, nullable=True, comment="受控工程图纸ID")
    notes = Column(Text, nullable=True, comment="行备注")

    # 关联
    order = relationship("SubcontractOrder", back_populates="lines")
    target_material = relationship("Material", foreign_keys=[target_material_id])
    components = relationship("SubcontractComponent", back_populates="line", cascade="all, delete-orphan")

    @property
    def open_qty(self) -> float:
        """未完工敞口数量"""
        return max(0.0, self.plan_qty - self.completed_qty)


class SubcontractComponent(BaseModel):
    """
    外协发料/供料明细表 (Subcontract Material Component Issue)
    记录需发往外协厂加工的原材料/毛坯件 (如带 M 后缀毛坯 T26012-JT75.1-1M)
    执行发料时严格调用 StockMovement 凭证出库 (ADR-001)
    """
    __tablename__ = "mm_erp_subcontract_component"

    order_id = Column(BigInteger, ForeignKey("mm_erp_subcontract_order.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属外协订单ID")
    line_id = Column(BigInteger, ForeignKey("mm_erp_subcontract_line.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属加工行ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="发料毛坯/原材料ID")
    material_code = Column(String(50), nullable=False, comment="毛坯/原材料编码快照")
    material_name = Column(String(100), nullable=False, comment="毛坯/原材料名称快照")
    job_no = Column(String(20), nullable=True, index=True, comment="非标作业号")
    required_qty = Column(Float, default=1.0, nullable=False, comment="定额需发料数量")
    issued_qty = Column(Float, default=0.0, nullable=False, comment="实际已发料数量")
    unit = Column(String(20), default="件", nullable=False, comment="单位")
    warehouse_id = Column(BigInteger, ForeignKey("mm_erp_warehouse.id", ondelete="SET NULL"), nullable=True, comment="发料仓库ID")
    stock_movement_id = Column(BigInteger, nullable=True, comment="发料调拨出库凭证ID")
    status = Column(String(30), default="PENDING", nullable=False, comment="发料状态: PENDING(待发料), ISSUED(已发出)")
    notes = Column(Text, nullable=True, comment="发料备注")

    # 关联
    order = relationship("SubcontractOrder", back_populates="components")
    line = relationship("SubcontractLine", back_populates="components")
    material = relationship("Material", foreign_keys=[material_id])
    warehouse = relationship("Warehouse", foreign_keys=[warehouse_id])
