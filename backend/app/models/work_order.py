from sqlalchemy import Column, String, Float, Integer, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.models.base import BaseModel

class WorkOrder(BaseModel):
    __tablename__ = "work_orders"

    order_no = Column(String(50), unique=True, index=True, nullable=False) # e.g. WO-2026-0801
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=True)
    material_id = Column(Integer, ForeignKey("materials.id"), nullable=False)
    plan_qty = Column(Float, default=1.0)
    completed_qty = Column(Float, default=0.0)
    scrap_qty = Column(Float, default=0.0)
    current_step = Column(String(50), default="下料") # 下料, CNC机加, 焊接前处理, 机械总装, PLC/电气接线, 组态联调, 打压测试
    status = Column(String(30), default="IN_PROGRESS") # PENDING, IN_PROGRESS, COMPLETED, CANCELLED
    priority = Column(String(20), default="NORMAL") # HIGH, NORMAL, URGENT
    start_time = Column(DateTime, default=datetime.utcnow)
    due_time = Column(DateTime, nullable=True)

    project = relationship("Project", back_populates="work_orders")
    material = relationship("Material", foreign_keys=[material_id])
    reports = relationship("WorkReport", back_populates="work_order", cascade="all, delete-orphan")

class WorkReport(BaseModel):
    __tablename__ = "work_reports"

    work_order_id = Column(Integer, ForeignKey("work_orders.id"), nullable=False)
    step_name = Column(String(50), nullable=False)
    worker_id = Column(String(50), nullable=True) # 钉钉userid或工号
    worker_name = Column(String(50), nullable=False)
    report_qty = Column(Float, default=1.0)
    scrap_qty = Column(Float, default=0.0)
    hours_spent = Column(Float, default=0.0)
    notes = Column(Text, nullable=True)

    work_order = relationship("WorkOrder", back_populates="reports")
