from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class BOMHeader(BaseModel):
    """PLM 多级 BOM 单据主表"""
    __tablename__ = "mm_plm_bom_header"

    bom_code = Column(String(50), unique=True, index=True, nullable=False, comment="BOM编号") # e.g. BOM-HYD-70MPA-V1.0
    material_id = Column(Integer, ForeignKey("mm_plm_item.id"), nullable=False, comment="母件物料ID") # 所属顶层物料/部件
    version = Column(String(20), default="V1.0", comment="版本号")
    status = Column(String(20), default="RELEASED", comment="状态: DRAFT, PENDING_REVIEW, RELEASED, OBSOLETE")
    notes = Column(Text, nullable=True, comment="备注说明")

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    items = relationship("BOMItem", back_populates="bom", cascade="all, delete-orphan")

class BOMItem(BaseModel):
    """PLM BOM 结构明细子项表"""
    __tablename__ = "mm_plm_bom_item"

    bom_id = Column(Integer, ForeignKey("mm_plm_bom_header.id"), nullable=False, comment="所属BOM主表ID")
    child_material_id = Column(Integer, ForeignKey("mm_plm_item.id"), nullable=False, comment="子项物料ID")
    quantity = Column(Float, default=1.0, nullable=False, comment="单机用量")
    position_no = Column(String(50), nullable=True, comment="工位号/序号") # 位号/序号 e.g. 10, A-01
    process_notes = Column(String(255), nullable=True, comment="装配工艺要求") # 装配注意事项 / 工艺要求

    bom = relationship("BOMHeader", back_populates="items")
    child_material = relationship("Material", foreign_keys=[child_material_id])
