from sqlalchemy import BigInteger, Column, Date, Float, ForeignKey, Index, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class SupplierPrice(BaseModel):
    """
    供应商报价价格库主表 (mm_erp_supplier_price)
    对标 SAP MM 信息记录 (Purchasing Info Record):
    1. 维护供应商 x 物料的基准含税单价与生效区间；
    2. 采购订单自动取价来源；
    3. 超过基准价 5% 自动触发附加会签审批流。
    """
    __tablename__ = "mm_erp_supplier_price"

    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联供应商ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联物料主档ID")
    unit_price = Column(Float, nullable=False, default=0.0, comment="含税采购单价")
    tax_rate = Column(Float, nullable=False, default=0.13, comment="增值税率 (如 0.13 代表 13%)")
    currency = Column(String(10), nullable=False, default="CNY", comment="币种 (CNY, USD, EUR)")
    valid_from = Column(Date, nullable=True, comment="价格生效起始日期")
    valid_to = Column(Date, nullable=True, comment="价格生效截止日期")
    min_pack_qty = Column(Float, nullable=False, default=1.0, comment="最小包装量/最小采购批量")
    lead_time_days = Column(BigInteger, nullable=True, comment="该供应商承诺交期(天)")
    source = Column(String(50), default="MANUAL", comment="价格来源: CONTRACT(合同锁定), HISTORICAL(近两年成交回填), MANUAL(手工录入), BID(比价中标)")
    status = Column(String(20), default="ACTIVE", comment="状态: ACTIVE(生效), EXPIRED(过期), DISABLED(停用)")
    notes = Column(Text, nullable=True, comment="报价说明与定价依据")

    supplier = relationship("Supplier", foreign_keys=[supplier_id])
    material = relationship("Material", foreign_keys=[material_id])

    __table_args__ = (
        Index("idx_supplier_material_active", "supplier_id", "material_id", "status"),
    )
