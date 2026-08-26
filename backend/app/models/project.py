from sqlalchemy import Column, String, Float, Integer, ForeignKey, Text, Date
from sqlalchemy.orm import relationship
from app.models.base import BaseModel

class Project(BaseModel):
    __tablename__ = "projects"

    project_no = Column(String(50), unique=True, index=True, nullable=False) # e.g. PRJ-2026-001
    name = Column(String(100), nullable=False) # e.g. 某航天客户70MPa爆破水压试验台
    customer = Column(String(100), nullable=False)
    delivery_date = Column(Date, nullable=True)
    status = Column(String(30), default="IN_PRODUCTION") # PLANNING, IN_PRODUCTION, COMMISSIONING, TESTING, DELIVERED
    total_amount = Column(Float, default=0.0)
    target_material_id = Column(Integer, ForeignKey("materials.id"), nullable=True) # 对应的整机物料
    bom_id = Column(Integer, ForeignKey("bom_headers.id"), nullable=True)
    manager_name = Column(String(50), nullable=True) # 项目负责人
    notes = Column(Text, nullable=True)

    target_material = relationship("Material", foreign_keys=[target_material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])
    work_orders = relationship("WorkOrder", back_populates="project")
