import enum

from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class WorkCenterType(str, enum.Enum):
    MACHINING = "MACHINING"        # 数控机加中心
    ASSEMBLY = "ASSEMBLY"          # 机械/液压装配
    WELDING = "WELDING"            # 组焊焊接
    ELECTRICAL = "ELECTRICAL"      # 电气接线与控制柜
    TESTING = "TESTING"            # 试压与联机调试
    COMPREHENSIVE = "COMPREHENSIVE"  # 综合车间


class TravelerStatus(str, enum.Enum):
    CREATED = "CREATED"          # 已生成派工卡
    RELEASED = "RELEASED"        # 已下达车间
    IN_PROGRESS = "IN_PROGRESS"  # 加工装配中
    PAUSED = "PAUSED"            # 暂停 (如等待物料/技术处置)
    COMPLETED = "COMPLETED"      # 完工交验
    SCRAPPED = "SCRAPPED"        # 报废终止


class OperationExecutionStatus(str, enum.Enum):
    PENDING = "PENDING"          # 待开工
    IN_PROGRESS = "IN_PROGRESS"  # 加工中 (打卡计时中)
    PAUSED = "PAUSED"            # 暂停中
    COMPLETED = "COMPLETED"      # 工序完工已报工
    INTERRUPTED = "INTERRUPTED"  # 异常中断


class WorkCenter(BaseModel):
    """
    车间工作中心与工位主数据表 (ISA-95 Work Center / Station)
    对标西门子 Opcenter 物理工厂建模：连接车间、工段、设备与责任班组
    """
    __tablename__ = "mm_mes_work_center"

    center_code = Column(String(50), nullable=False, unique=True, index=True, comment="工作中心/工位编码 (如 WC-MACH-01)")
    center_name = Column(String(100), nullable=False, comment="工作中心名称 (如 数控卧加单元-01)")
    workshop = Column(String(50), nullable=False, default="机加车间", comment="所属车间 (机加一车间/总装车间/试验中心)")
    work_center_type = Column(String(30), nullable=False, default=WorkCenterType.MACHINING.value, comment="工作中心类型")
    capacity_hours_per_day = Column(Float, nullable=False, default=16.0, comment="额定单日产能工时 (两班倒默认16h)")
    default_operator_id = Column(BigInteger, nullable=True, comment="默认工位长/班组长用户ID")
    default_operator_name = Column(String(50), nullable=True, comment="默认工位长姓名")
    bound_equipment_ids = Column(JSON, nullable=True, comment="绑定机台设备ID列表 [1, 2]")
    location_desc = Column(String(200), nullable=True, comment="车间物理位置标识 (如 1号厂房A区3号位)")
    sort_code = Column(Integer, nullable=False, default=10, comment="排序码")
    status = Column(Integer, nullable=False, default=1, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="工作中心说明与技能资质要求")

    # 关联
    executions = relationship("OperationExecution", back_populates="work_center")


class Traveler(BaseModel):
    """
    电子工单流转卡 / 派工卡表 (Shopfloor Traveler / Route Sheet)
    对标西门子 Opcenter Traveler 核心概念：一机一码序列化追溯卡，派发时冻结工艺快照
    """
    __tablename__ = "mm_mes_traveler"

    traveler_no = Column(String(50), nullable=False, unique=True, index=True, comment="电子流转卡号 (如 TRV-20260918-0001)")
    work_order_id = Column(BigInteger, ForeignKey("mm_mes_work_order.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关联生产工单ID")
    job_no = Column(String(20), nullable=False, index=True, comment="非标作业号 (如 T26012)")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="加工物料主档ID")
    serial_no = Column(String(50), nullable=True, index=True, comment="单件序列号 (对标SN，如 T26012-3DY400-60-01)")
    
    planned_qty = Column(Float, nullable=False, default=1.0, comment="计划生产数量")
    completed_qty = Column(Float, nullable=False, default=0.0, comment="合格完工入库数量")
    scrap_qty = Column(Float, nullable=False, default=0.0, comment="工序报废数量")
    
    current_operation_seq = Column(Integer, nullable=False, default=10, comment="当前正在执行工序序号")
    current_work_center_id = Column(BigInteger, ForeignKey("mm_mes_work_center.id", ondelete="SET NULL"), nullable=True, comment="当前所在工作中心ID")
    
    # 齐套性预检与防呆控制
    kitting_status = Column(String(20), nullable=False, default="READY", comment="齐套状态: READY齐套, SHORTAGE缺料, NOT_CHECKED未校验")
    kitting_details = Column(JSON, nullable=True, comment="齐套性检查快照数据 (外购件/毛坯/图纸状态)")
    
    # BOP 工艺路线只读快照 (发布冻结，防止 PLM 在线更改导致车间加工出错)
    frozen_routing_snapshot = Column(JSON, nullable=True, comment="下发时冻结的工序清单与工艺参数快照")
    
    status = Column(String(30), nullable=False, default=TravelerStatus.CREATED.value, comment="流转卡生命周期状态")
    notes = Column(Text, nullable=True, comment="现场派工与流转说明")

    # 关联
    work_order = relationship("WorkOrder", foreign_keys=[work_order_id])
    material = relationship("Material", foreign_keys=[material_id])
    current_work_center = relationship("WorkCenter", foreign_keys=[current_work_center_id])
    executions = relationship("OperationExecution", back_populates="traveler", cascade="all, delete-orphan", order_by="OperationExecution.sequence.asc()")


class OperationExecution(BaseModel):
    """
    流转卡各工序实际过站执行与工时采集记录表 (Operation Execution & Time Recording)
    对标西门子工序步进控制：记录开工打卡、实际加工工时、定额对比、质量合格数与EWI查阅确认
    """
    __tablename__ = "mm_mes_operation_execution"

    traveler_id = Column(BigInteger, ForeignKey("mm_mes_traveler.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属流转卡ID")
    sequence = Column(Integer, nullable=False, default=10, comment="工序步序号 (10, 20, 30)")
    operation_no = Column(String(50), nullable=False, comment="工序编号 (如 OP-10, OP-20)")
    operation_name = Column(String(100), nullable=False, comment="工序名称 (如 卧加车铣复合, 柱塞阀块装配)")
    
    work_center_id = Column(BigInteger, ForeignKey("mm_mes_work_center.id", ondelete="SET NULL"), nullable=True, index=True, comment="指派工作中心ID")
    operator_id = Column(BigInteger, nullable=True, comment="执行工人用户ID")
    operator_name = Column(String(50), nullable=True, comment="执行工人姓名")
    equipment_id = Column(BigInteger, nullable=True, comment="加工机台设备ID")
    equipment_name = Column(String(100), nullable=True, comment="加工机台名称")

    # 工时与打卡计时
    clock_in_time = Column(DateTime, nullable=True, comment="开工打卡时间")
    clock_out_time = Column(DateTime, nullable=True, comment="完工打卡时间")
    setup_time_mins = Column(Float, nullable=False, default=0.0, comment="准备工时 (分钟)")
    runtime_mins = Column(Float, nullable=False, default=0.0, comment="实际加工工时 (分钟)")
    standard_labor_hours = Column(Float, nullable=False, default=0.0, comment="工艺定额标准工时 (小时)")
    
    # 产量与质量合格数
    planned_qty = Column(Float, nullable=False, default=1.0, comment="本工序计划加工数")
    good_qty = Column(Float, nullable=False, default=0.0, comment="合格品数量")
    defect_qty = Column(Float, nullable=False, default=0.0, comment="次品不合格数量")
    
    # 无纸化电子作业指导书确认
    ewi_viewed = Column(Boolean, nullable=False, default=False, comment="是否已查阅并确认该工序电子图纸与EWI指导书")
    
    # 质量门禁 (Quality Gate) 拦截控制
    is_quality_gate = Column(Boolean, nullable=False, default=False, comment="是否质量检验卡控门禁工序 (必须质检签字放行)")
    quality_inspected = Column(Boolean, nullable=False, default=False, comment="质量门禁是否已完成检验放行")

    status = Column(String(20), nullable=False, default=OperationExecutionStatus.PENDING.value, comment="工序过站状态")
    notes = Column(Text, nullable=True, comment="工序报工说明与现场记录")

    # 关联
    traveler = relationship("Traveler", back_populates="executions")
    work_center = relationship("WorkCenter", back_populates="executions")
