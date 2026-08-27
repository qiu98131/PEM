from sqlalchemy import Column, Date, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Project(BaseModel):
    """ERP 项目立项与销售订单主表"""
    __tablename__ = "mm_erp_project"

    project_no = Column(String(50), unique=True, index=True, nullable=False, comment="项目编号") # e.g. PRJ-2026-001
    name = Column(String(100), nullable=False, comment="项目名称") # e.g. 某航天客户70MPa爆破水压试验台
    customer = Column(String(100), nullable=False, comment="客户名称")
    delivery_date = Column(Date, nullable=True, comment="交付交期")
    status = Column(String(30), default="IN_PRODUCTION", comment="状态: PLANNING, IN_PRODUCTION, COMMISSIONING, TESTING, DELIVERED")
    total_amount = Column(Float, default=0.0, comment="项目总金额")
    target_material_id = Column(Integer, ForeignKey("mm_plm_item.id"), nullable=True, comment="对应整机物料ID") # 对应的整机物料
    bom_id = Column(Integer, ForeignKey("mm_plm_bom_header.id"), nullable=True, comment="关联BOM主表ID")
    manager_name = Column(String(50), nullable=True, comment="项目负责人") # 项目负责人
    notes = Column(Text, nullable=True, comment="技术备注说明")

    target_material = relationship("Material", foreign_keys=[target_material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])
    work_orders = relationship("WorkOrder", back_populates="project")
