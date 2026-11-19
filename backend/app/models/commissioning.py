
from sqlalchemy import (
    JSON,
    BigInteger,
    Column,
    DateTime,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class CommissioningRecord(BaseModel):
    """
    MES 机械与自动化协同联机调试单主表 (mm_mes_commissioning)
    对标非标成套装备装配后的现场联合试车规范：
    - 机械部（技术部/陈建）与自动化组（技术中心/邱富彬）共同参与现场联调与双签
    - 测试项覆盖电机转向绝缘、PLC/HMI通讯、变频器调速响应、管路通水打压试运行与急停保护
    - 双方均确认通过后，自动驱动流转作业号至质检打压阶段
    """
    __tablename__ = "mm_mes_commissioning"

    comm_no = Column(String(50), unique=True, index=True, nullable=False, comment="调试单编号 (如 COMM-T26012-01)")
    job_no = Column(String(20), index=True, nullable=False, comment="所属非标作业号 (如 T26012)")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联项目台账ID")
    work_order_id = Column(BigInteger, ForeignKey("mm_mes_work_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联装配工单ID")
    title = Column(String(150), nullable=False, comment="联机调试主题")

    # 调试项与实测数据快照
    test_items = Column(JSON, default=list, nullable=False, comment="调试测试项清单 [{item_name, category, standard, actual, result}]")

    # 机械工程师调试结论与签名
    mech_engineer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="机械工程师用户ID")
    mech_engineer_name = Column(String(50), nullable=True, comment="机械工程师姓名")
    mech_status = Column(String(20), default="PENDING", nullable=False, comment="机械调试结论: PENDING, PASS, FAIL")
    mech_notes = Column(Text, nullable=True, comment="机械调试实测记录与说明")
    mech_sign_time = Column(DateTime, nullable=True, comment="机械工程师签名时间")

    # 自动化/电气工程师调试结论与签名
    elec_engineer_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="自动化工程师用户ID")
    elec_engineer_name = Column(String(50), nullable=True, comment="自动化工程师姓名")
    elec_status = Column(String(20), default="PENDING", nullable=False, comment="电气调试结论: PENDING, PASS, FAIL")
    elec_notes = Column(Text, nullable=True, comment="电气自动化调试记录与说明")
    elec_sign_time = Column(DateTime, nullable=True, comment="自动化工程师签名时间")

    # 综合调试结论与状态机
    overall_result = Column(String(20), default="IN_DEBUGGING", nullable=False, comment="综合调试判定: IN_DEBUGGING, PASS, RETEST")
    status = Column(String(30), default="DRAFT", nullable=False, comment="状态: DRAFT, IN_PROGRESS, PASSED, REJECTED")
    notes = Column(Text, nullable=True, comment="调试环境与综合注意事项")
    attachments = Column(JSON, default=list, nullable=True, comment="现场调试照片与运行曲线附件")

    project = relationship("Project", foreign_keys=[project_id])
    work_order = relationship("WorkOrder", foreign_keys=[work_order_id])
    mech_engineer = relationship("User", foreign_keys=[mech_engineer_id])
    elec_engineer = relationship("User", foreign_keys=[elec_engineer_id])

    @property
    def mech_signed(self) -> bool:
        return self.mech_status in ("PASS", "APPROVED") or bool(self.mech_sign_time)

    @property
    def elec_signed(self) -> bool:
        return self.elec_status in ("PASS", "APPROVED") or bool(self.elec_sign_time)

