import enum

from sqlalchemy import BigInteger, Column, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.models.base import BaseModel


class StockMovementType(str, enum.Enum):
    IN_PURCHASE = "IN_PURCHASE"          # 采购入库 (+)
    OUT_WORK_ORDER = "OUT_WORK_ORDER"    # 生产工单领料出库 (-)
    IN_FINISH_GOODS = "IN_FINISH_GOODS"  # 产成品完工入库 (+)
    IN_RETURN = "IN_RETURN"              # 车间退料入库 (+)
    OUT_SCRAP = "OUT_SCRAP"              # 质检报废出库 (-)
    ADJUST_IN = "ADJUST_IN"              # 盘盈调增 (+)
    ADJUST_OUT = "ADJUST_OUT"            # 盘亏调减 (-)
    INITIAL_STOCK = "INITIAL_STOCK"      # 期初库存建账 (+)
    OUT_SUBCONTRACT = "OUT_SUBCONTRACT"  # 委外毛坯发出出库 (-)
    IN_SUBCONTRACT = "IN_SUBCONTRACT"    # 外协加工件回厂质检入库 (+)



class StockMovement(BaseModel):
    """
    库存收发存移动凭证表 (Goods Movement Ledger)
    对标 SAP MSEG/MKPF 凭证模型：库存严格由流水推导，物料主数据不作为库存写入口
    """
    __tablename__ = "mm_erp_stock_movement"

    movement_no = Column(String(50), nullable=False, unique=True, index=True, comment="出入库凭证单号 (如 MOV-20260901-0001)")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联物料主档ID")
    movement_type = Column(String(30), nullable=False, index=True, comment="移动类型: IN_PURCHASE, OUT_WORK_ORDER, IN_FINISH_GOODS, IN_RETURN, OUT_SCRAP, ADJUST_IN, ADJUST_OUT, INITIAL_STOCK")
    quantity = Column(Float, nullable=False, comment="本次变动数量 (入库为正数，出库为负数)")
    unit = Column(String(20), nullable=False, default="件", comment="物料单位")
    before_stock = Column(Float, nullable=False, default=0.0, comment="过账前库存结存")
    after_stock = Column(Float, nullable=False, default=0.0, comment="过账后库存结存")

    # 凭证追溯源单与批次
    source_doc_type = Column(String(30), nullable=True, comment="关联源单类型: WORK_ORDER, PURCHASE_ORDER, STOCKTAKING, INITIAL_STOCK")
    source_doc_no = Column(String(50), nullable=True, index=True, comment="关联源单单号 (如 WO-2026-0818-01)")
    warehouse_id = Column(BigInteger, ForeignKey("mm_erp_warehouse.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联仓库ID")
    storage_location_id = Column(BigInteger, ForeignKey("mm_erp_storage_location.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联库位ID")
    warehouse_location = Column(String(50), nullable=True, comment="库位/仓位文本快照 (如 A-01-02)")
    batch_no = Column(String(50), nullable=True, comment="批次号")

    # 经办与过账时间
    operator_id = Column(BigInteger, nullable=True, comment="经办人用户ID")
    operator_name = Column(String(50), nullable=True, comment="经办人姓名")
    movement_time = Column(DateTime, nullable=False, server_default=func.now(), comment="凭证过账时间")
    notes = Column(Text, nullable=True, comment="凭证摘要与备注说明")

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    warehouse = relationship("Warehouse", foreign_keys=[warehouse_id])
    storage_location = relationship("StorageLocation", foreign_keys=[storage_location_id])
