from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DocDistribution(BaseModel):
    """
    PLM 成套技术资料受控发放单主表 (mm_plm_doc_distribution)
    对标非标装备制造核心流程：
    在非标作业号 (T26012/P26012) 下，汇总机械设计(技术部)与自动化控制(技术中心)出具的
    全部受控图纸与技术资料，成套或分批受控定向发放至机加车间、装配车间、生计部、物保部、质保部，
    并无缝驱动车间加工和装配工单 (WorkOrder)。
    """
    __tablename__ = "mm_plm_doc_distribution"

    dist_no = Column(String(50), unique=True, index=True, nullable=False, comment="受控发放单编号 (如 DIST-T26012-01)")
    job_no = Column(String(20), index=True, nullable=False, comment="非标作业号 (T26012/P26012)")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联项目台账ID")
    title = Column(String(150), nullable=False, comment="发放单主题")
    distribute_type = Column(String(30), default="COMPLETE", nullable=False, comment="发放类别: COMPLETE(全套首次), BATCH(分批出具), REVISED(改版重发)")
    target_depts = Column(JSON, default=list, nullable=False, comment="受控发放目标部门列表 [机加车间, 装配车间, 生计部...]")
    target_user_ids = Column(JSON, default=list, nullable=True, comment="精准接收用户ID列表")
    doc_revisions = Column(JSON, default=list, nullable=False, comment="包含的受控图文档版本快照清单")
    doc_count = Column(Integer, default=0, nullable=False, comment="所含图纸份数")
    distributor_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="发放人用户ID")
    distributor_name = Column(String(50), nullable=True, comment="发放人姓名")
    distribute_time = Column(DateTime, default=datetime.utcnow, nullable=False, comment="发放时间")
    notes = Column(Text, nullable=True, comment="工艺交底与车间加工装配注意事项")
    status = Column(String(30), default="DISTRIBUTED", nullable=False, comment="状态: DISTRIBUTED(已发放受控), ACKNOWLEDGED(已签收确认)")
    work_orders_generated = Column(Boolean, default=False, nullable=False, comment="是否已触发生成车间工单")
    dingtalk_notice_sent = Column(Boolean, default=False, nullable=False, comment="是否已推送钉钉工作通知")

    project = relationship("Project", foreign_keys=[project_id])
    distributor = relationship("User", foreign_keys=[distributor_id])
    work_orders = relationship("WorkOrder", back_populates="distribution")

    # 兼容性属性别名
    @property
    def items(self):
        return self.doc_revisions

    @property
    def dist_type(self):
        return self.distribute_type

    @property
    def distributed_by(self):
        return self.distributor_name

    @property
    def distributed_at(self):
        return self.distribute_time

    @property
    def remark(self):
        return self.notes

    @property
    def stamp_info(self):
        return {
            "stamp_no": f"STAMP-{self.dist_no}",
            "stamp_text": "受控文件 严禁扩散",
            "distributor": self.distributor_name,
            "dist_time": self.distribute_time.strftime("%Y-%m-%d %H:%M:%S") if self.distribute_time else None,
            "target_depts": self.target_depts or [],
            "job_no": self.job_no
        }

    @property
    def ding_task_ids(self):
        return []
