from sqlalchemy import Column, String, Float, Integer, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class BOMHeader(BaseModel):
    __tablename__ = "bom_headers"

    bom_code = Column(String(50), unique=True, index=True, nullable=False) # e.g. BOM-HYD-70MPA-V1.0
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False) # 所属顶层物料/部件
    version = Column(String(20), default="V1.0")
    status = Column(String(20), default="RELEASED") # DRAFT, PENDING_REVIEW, RELEASED, OBSOLETE
    notes = Column(Text, nullable=True)

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    items = relationship("BOMItem", back_populates="bom", cascade="all, delete-orphan")

class BOMItem(BaseModel):
    __tablename__ = "bom_items"

    bom_id = Column(Integer, ForeignKey("bom_headers.id"), nullable=False)
    child_material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    quantity = Column(Float, default=1.0, nullable=False)
    position_no = Column(String(50), nullable=True) # 位号/序号 e.g. 10, A-01
    process_notes = Column(String(255), nullable=True) # 装配注意事项 / 工艺要求

    bom = relationship("BOMHeader", back_populates="items")
    child_material = relationship("Material", foreign_keys=[child_material_id])
