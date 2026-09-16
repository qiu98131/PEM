from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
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


class PressureTestRecord(BaseModel):
    """MES PLC 压力检测与保压测试主记录表 (支持操作员/检验员用户外键与钉钉ID双存)"""
    __tablename__ = "mm_mes_pressure_test"

    sn_code = Column(String(50), index=True, nullable=False, comment="被测工件/试验机SN")
    job_no = Column(String(20), index=True, nullable=True, comment="所属非标作业号 (如 T26012)")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id"), nullable=True, comment="关联项目ID")
    work_order_id = Column(BigInteger, ForeignKey("mm_mes_work_order.id"), nullable=True, comment="关联工单ID")
    stage = Column(String(30), default="FINAL_ACCEPTANCE", nullable=False, comment="检验阶段: IN_PROCESS(过程首检/件试), FINAL_ACCEPTANCE(出厂验收终检)")
    test_type = Column(String(50), default="水压耐压/爆破试验", comment="测试类型: 气密性试验, 水压耐压试验, 爆破极限试验")
    target_pressure_mpa = Column(Float, nullable=False, comment="目标保压压力MPa")
    hold_time_seconds = Column(Integer, default=300, comment="设定保压时长(秒)")
    allow_drop_mpa = Column(Float, default=0.5, comment="允许最大压降MPa")
    actual_max_pressure = Column(Float, nullable=False, comment="实际最高峰值MPa")
    actual_drop_mpa = Column(Float, default=0.0, comment="实际降压值MPa")
    result = Column(String(20), default="PASS", comment="测试结论: PASS, FAIL")
    curve_data = Column(JSON, nullable=True, comment="打压时序采样曲线JSONB")

    # 人员双存
    operator_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="试验操作员用户ID")
    operator_name = Column(String(50), nullable=False, comment="试验操作员姓名")
    inspector_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, index=True, comment="终检验收员用户ID")
    inspector_name = Column(String(50), nullable=True, comment="终检验收员姓名")
    dingtalk_userid = Column(String(50), nullable=True, comment="操作员钉钉UserID")

    test_time = Column(DateTime, default=datetime.utcnow, comment="测试时间")
    cert_no = Column(String(50), unique=True, nullable=True, comment="合格证编号")
    notes = Column(Text, nullable=True, comment="备注说明")

    project = relationship("Project", foreign_keys=[project_id])
    work_order = relationship("WorkOrder", foreign_keys=[work_order_id])
    operator = relationship("User", foreign_keys=[operator_id])
    inspector = relationship("User", foreign_keys=[inspector_id])
