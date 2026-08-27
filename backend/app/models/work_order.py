from datetime import datetime

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class WorkOrder(BaseModel):
    """MES 车间生产排产工单表"""
    __tablename__ = "mm_mes_work_order"

    order_no = Column(String(50), unique=True, index=True, nullable=False, comment="工单号") # e.g. WO-2026-0801
    project_id = Column(Integer, ForeignKey("mm_erp_project.id"), nullable=True, comment="关联项目ID")
    material_id = Column(Integer, ForeignKey("mm_plm_item.id"), nullable=False, comment="生产目标物料ID")
    plan_qty = Column(Float, default=1.0, comment="计划生产数量")
    completed_qty = Column(Float, default=0.0, comment="已完成良品数量")
    scrap_qty = Column(Float, default=0.0, comment="报废数量")
    current_step = Column(String(50), default="下料", comment="当前工序") # 下料, CNC机加, 焊接前处理, 机械总装, PLC/电气接线, 组态联调, 打压测试
    status = Column(String(30), default="IN_PROGRESS", comment="工单状态: PENDING, IN_PROGRESS, COMPLETED, CANCELLED") # PENDING, IN_PROGRESS, COMPLETED, CANCELLED
    priority = Column(String(20), default="NORMAL", comment="优先级: HIGH, NORMAL, URGENT") # HIGH, NORMAL, URGENT
    start_time = Column(DateTime, default=datetime.utcnow, comment="开工时间")
    due_time = Column(DateTime, nullable=True, comment="截止交期")

    project = relationship("Project", back_populates="work_orders")
    material = relationship("Material", foreign_keys=[material_id])
    reports = relationship("WorkReport", back_populates="work_order", cascade="all, delete-orphan")

class WorkReport(BaseModel):
    """MES 车间扫码报工记录明细表"""
    __tablename__ = "mm_mes_work_report"

    work_order_id = Column(Integer, ForeignKey("mm_mes_work_order.id"), nullable=False, comment="关联工单ID")
    step_name = Column(String(50), nullable=False, comment="报工工序名称")
    worker_id = Column(String(50), nullable=True, comment="报工人工号/UserID") # 钉钉userid或工号
    worker_name = Column(String(50), nullable=False, comment="报工人姓名")
    report_qty = Column(Float, default=1.0, comment="本次合格报工数")
    scrap_qty = Column(Float, default=0.0, comment="报废数")
    hours_spent = Column(Float, default=0.0, comment="报工工时(小时)")
    notes = Column(Text, nullable=True, comment="报工备注说明")

    work_order = relationship("WorkOrder", back_populates="reports")
