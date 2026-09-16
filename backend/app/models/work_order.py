from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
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


class Operation(BaseModel):
    """
    MES 标准工序/工艺工步主数据表 (Process Operation Master Data)
    用于解决工序自由文本统计分裂问题，规范车间排产与报工工步
    """
    __tablename__ = "mm_mes_operation"

    op_code = Column(String(50), nullable=False, unique=True, index=True, comment="工序编码 (如 OP-10-CUT, OP-20-CNC)")
    op_name = Column(String(100), nullable=False, index=True, comment="工序名称 (如 下料工步, CNC精密机加, 水压打压测试)")
    work_center = Column(String(50), nullable=True, comment="所属工段/工作中心 (如 机加工段, 装配工段, 打压测试站)")
    standard_hours = Column(Float, default=1.0, nullable=False, comment="标准参考工时 (小时)")
    is_quality_check_point = Column(Boolean, default=False, nullable=False, comment="是否质量关键卡控点")
    sort_order = Column(Integer, default=1, nullable=False, comment="工艺顺序序号")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="工艺要求与技术指导备注")


class WorkOrder(BaseModel):
    """MES 车间生产排产工单表"""
    __tablename__ = "mm_mes_work_order"

    order_no = Column(String(50), unique=True, index=True, nullable=False, comment="工单号") # e.g. WO-2026-0801
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id"), nullable=True, comment="关联项目ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=False, comment="生产目标物料ID")
    plan_qty = Column(Float, default=1.0, comment="计划生产数量")
    completed_qty = Column(Float, default=0.0, comment="已完成良品数量")
    scrap_qty = Column(Float, default=0.0, comment="报废数量")

    # 规范工序与双存
    operation_id = Column(BigInteger, ForeignKey("mm_mes_operation.id", ondelete="SET NULL"), nullable=True, index=True, comment="当前标准工序ID")
    current_step = Column(String(50), default="下料", comment="当前工序名称快照")
    manager_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="车间负责人用户ID")
    manager_name = Column(String(50), nullable=True, comment="车间负责人姓名")
    dingtalk_manager_id = Column(String(50), nullable=True, comment="负责人钉钉UserID")

    status = Column(String(30), default="IN_PROGRESS", comment="工单状态: PENDING, IN_PROGRESS, COMPLETED, CANCELLED")
    priority = Column(String(20), default="NORMAL", comment="优先级: HIGH, NORMAL, URGENT")
    start_time = Column(DateTime, default=datetime.utcnow, comment="开工时间")
    due_time = Column(DateTime, nullable=True, comment="截止交期")

    # 贯通技术资料受控发放与车间加工装配
    job_no = Column(String(20), index=True, nullable=True, comment="非标作业号 (T26012/P26012)")
    doc_code = Column(String(50), nullable=True, comment="关联工程图纸代号 (如 T26012-JT75.1-1)")
    doc_revision = Column(String(20), nullable=True, comment="关联工程图纸版本 (如 A)")
    drawing_url = Column(String(255), nullable=True, comment="伴生轻量化预览链接 (PDF/GLB)")
    dist_id = Column(BigInteger, ForeignKey("mm_plm_doc_distribution.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联技术资料受控发放单ID")

    project = relationship("Project", back_populates="work_orders")
    material = relationship("Material", foreign_keys=[material_id])
    operation = relationship("Operation", foreign_keys=[operation_id])
    manager = relationship("User", foreign_keys=[manager_id])
    distribution = relationship("DocDistribution", back_populates="work_orders", foreign_keys=[dist_id])
    reports = relationship("WorkReport", back_populates="work_order", cascade="all, delete-orphan")


class WorkReport(BaseModel):
    """MES 车间扫码报工记录明细表 (支持人名与 user_id / 钉钉UserID 双存审计)"""
    __tablename__ = "mm_mes_work_report"

    work_order_id = Column(BigInteger, ForeignKey("mm_mes_work_order.id"), nullable=False, comment="关联工单ID")
    operation_id = Column(BigInteger, ForeignKey("mm_mes_operation.id", ondelete="SET NULL"), nullable=True, index=True, comment="报工标准工序ID")
    step_name = Column(String(50), nullable=False, comment="报工工序名称快照")
    user_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="系统用户ID (审计外键)")
    worker_id = Column(String(50), nullable=True, comment="报工人工号/编码")
    dingtalk_userid = Column(String(50), nullable=True, comment="钉钉UserID (免登匹配)")
    worker_name = Column(String(50), nullable=False, comment="报工人姓名")
    report_qty = Column(Float, default=1.0, comment="本次合格报工数")
    scrap_qty = Column(Float, default=0.0, comment="报废数")
    hours_spent = Column(Float, default=0.0, comment="报工工时(小时)")
    notes = Column(Text, nullable=True, comment="报工备注说明")

    work_order = relationship("WorkOrder", back_populates="reports")
    operation = relationship("Operation", foreign_keys=[operation_id])
    user = relationship("User", foreign_keys=[user_id])
