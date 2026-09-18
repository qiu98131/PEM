import enum
from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Column,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class InspectionType(str, enum.Enum):
    """检验阶段类型"""
    FIRST_PIECE = "FIRST_PIECE"     # 首件检验
    IN_PROCESS = "IN_PROCESS"       # 过程巡检
    FINAL = "FINAL"                 # 完工终检 / 门禁检验


class InspectionResult(str, enum.Enum):
    """检验判定结论"""
    PASS = "PASS"                   # 合格放行
    FAIL = "FAIL"                   # 不合格扣留
    CONCESSION = "CONCESSION"       # 特采让步放行


class QualityInspection(BaseModel):
    """
    MES 工序质量门禁与检验记录表 (Quality Gate & In-Process Inspection)
    对标西门子 Opcenter 质量门禁标准：记录实测公差、判定合格性并控制流转卡过站放行
    """
    __tablename__ = "mm_mes_quality_inspection"

    inspection_no = Column(String(50), nullable=False, unique=True, index=True, comment="质检单号 (如 QC20260918-0001)")
    traveler_id = Column(BigInteger, ForeignKey("mm_mes_traveler.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联流转卡ID")
    operation_execution_id = Column(BigInteger, ForeignKey("mm_mes_operation_execution.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联工步执行ID")
    work_center_id = Column(BigInteger, ForeignKey("mm_mes_work_center.id", ondelete="SET NULL"), nullable=True, comment="受检工位ID")

    inspection_type = Column(String(30), nullable=False, default=InspectionType.FINAL.value, comment="检验类型: FIRST_PIECE, IN_PROCESS, FINAL")
    check_result = Column(String(20), nullable=False, default=InspectionResult.PASS.value, comment="检验结论: PASS, FAIL, CONCESSION")

    measured_data = Column(JSON, nullable=True, comment="关键受压尺寸实测公差键值对JSONB")
    sample_qty = Column(Float, nullable=False, default=1.0, comment="抽样数量")
    good_qty = Column(Float, nullable=False, default=1.0, comment="合格数量")
    defect_qty = Column(Float, nullable=False, default=0.0, comment="次品不合格数量")

    defect_reason = Column(Text, nullable=True, comment="不良根因说明")
    disposition = Column(Text, nullable=True, comment="处置结论 (返工返修/报废/让步放行)")

    inspector_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="质检工程师用户ID")
    inspector_name = Column(String(50), nullable=False, comment="质检工程师姓名")
    inspection_time = Column(DateTime, default=datetime.utcnow, comment="检验放行时间戳")

    dingtalk_task_id = Column(String(100), nullable=True, comment="关联钉钉审批/待办ID")
    notes = Column(Text, nullable=True, comment="质检备忘与特别说明")

    # 关联
    traveler = relationship("Traveler", foreign_keys=[traveler_id])
    operation_execution = relationship("OperationExecution", foreign_keys=[operation_execution_id])
    work_center = relationship("WorkCenter", foreign_keys=[work_center_id])
    inspector = relationship("User", foreign_keys=[inspector_id])


class AsBuiltGenealogy(BaseModel):
    """
    MES 整机装配谱系与关键件追溯表 (As-Built Genealogy & Component Tracking)
    对标西门子离散制造装配谱系：记录每一台出厂整机实际装配的核心受压件批次与序列号，建立正反向追溯树
    """
    __tablename__ = "mm_mes_asbuilt_genealogy"

    traveler_id = Column(BigInteger, ForeignKey("mm_mes_traveler.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属装配流转卡ID")
    operation_execution_id = Column(BigInteger, ForeignKey("mm_mes_operation_execution.id", ondelete="SET NULL"), nullable=True, comment="装配工步执行ID")
    parent_serial_no = Column(String(50), nullable=False, index=True, comment="成台整机序列号/台号 (如 T26012-3DY400-60-01)")

    component_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="关键零部件物料ID")
    component_code = Column(String(50), nullable=False, index=True, comment="零部件物料编码 (如 T26012-JT75.1-1)")
    component_name = Column(String(100), nullable=False, comment="零部件名称")
    component_spec = Column(String(100), nullable=True, comment="规格型号")

    lot_no = Column(String(50), nullable=True, index=True, comment="投入零部件原材料/外购批次号")
    component_serial_no = Column(String(50), nullable=True, index=True, comment="关键件唯一序列号SN (如高压电机号/柱塞阀体号)")

    assembled_qty = Column(Float, nullable=False, default=1.0, comment="实际装配扣减数量")

    operator_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="装配工人用户ID")
    operator_name = Column(String(50), nullable=False, comment="装配工人姓名")
    assembly_time = Column(DateTime, default=datetime.utcnow, comment="装配上件时间戳")

    notes = Column(Text, nullable=True, comment="装配特征记录 (如预紧力矩/密封衬垫批号)")

    # 关联
    traveler = relationship("Traveler", foreign_keys=[traveler_id])
    operation_execution = relationship("OperationExecution", foreign_keys=[operation_execution_id])
    component_material = relationship("Material", foreign_keys=[component_material_id])
    operator = relationship("User", foreign_keys=[operator_id])
