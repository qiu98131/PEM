import enum

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ECNStatus(str, enum.Enum):
    DRAFT = "DRAFT"              # 1. 申请编制 (草稿)
    IN_REVIEW = "IN_REVIEW"      # 2. 签审审批中
    EXECUTING = "EXECUTING"      # 3. 审批通过，改版执行中
    EFFECTIVE = "EFFECTIVE"      # 4. 终验通过，已批量发布生效闭环
    REJECTED = "REJECTED"        # 审批驳回


class ECNChangeType(str, enum.Enum):
    DESIGN = "DESIGN"            # 设计改版/图纸升版
    PROCESS = "PROCESS"          # 工艺路线/装配工序变更
    QUALITY = "QUALITY"          # 质量异常纠错
    COST = "COST"                # 降本/材质优化
    SUBSTITUTE = "SUBSTITUTE"    # 替代料变更


class UrgencyLevel(str, enum.Enum):
    NORMAL = "NORMAL"            # 普通变更
    URGENT = "URGENT"            # 紧急变更
    CRITICAL = "CRITICAL"        # 特急/停线级变更


class AffectedObjectType(str, enum.Enum):
    MATERIAL = "MATERIAL"        # 物料主档 (Item)
    BOM = "BOM"                  # 装配 BOM
    DOCUMENT = "DOCUMENT"        # 图文档 (Document)


class ChangeAction(str, enum.Enum):
    REVISE_UPGRADE = "REVISE_UPGRADE"  # 改版升版 (A -> B, V1.0 -> V2.0)
    REPLACE = "REPLACE"                # 替换替代
    OBSOLETE = "OBSOLETE"              # 废弃停用
    ADD = "ADD"                        # 新增导入


class ExecutionStatus(str, enum.Enum):
    PENDING = "PENDING"          # 待执行
    IN_PROGRESS = "IN_PROGRESS"  # 执行中 (草稿已派生)
    COMPLETED = "COMPLETED"      # 改版执行完成


class ECN(BaseModel):
    """
    工程变更主单表 (Engineering Change Notice)
    对标 Teamcenter CMII 最小四步闭环模型: 申请 -> 审批 -> 执行 -> 生效
    """
    __tablename__ = "mm_plm_ecn"

    ecn_no = Column(String(50), nullable=False, unique=True, index=True, comment="工程变更单号 (如 ECN-20260901-0001)")
    title = Column(String(150), nullable=False, index=True, comment="变更主题/标题")
    change_type = Column(String(30), default=ECNChangeType.DESIGN.value, nullable=False, comment="变更类型: DESIGN, PROCESS, QUALITY, COST, SUBSTITUTE")
    change_reason = Column(Text, nullable=False, comment="变更原因及背景详细说明")
    urgency_level = Column(String(20), default=UrgencyLevel.NORMAL.value, nullable=False, comment="紧急程度: NORMAL, URGENT, CRITICAL")
    status = Column(String(30), default=ECNStatus.DRAFT.value, nullable=False, index=True, comment="状态: DRAFT, IN_REVIEW, EXECUTING, EFFECTIVE, REJECTED")

    # 申请人与审批人
    applicant_id = Column(BigInteger, nullable=True, comment="申请人用户ID")
    applicant_name = Column(String(50), nullable=True, comment="申请人姓名")
    reviewer_id = Column(BigInteger, nullable=True, comment="签审人用户ID")
    reviewer_name = Column(String(50), nullable=True, comment="签审人姓名")
    review_opinion = Column(Text, nullable=True, comment="主管/总工审批意见")

    # 关键生命周期时间点
    apply_time = Column(DateTime, nullable=True, comment="提交审批时间")
    review_time = Column(DateTime, nullable=True, comment="审批完成时间")
    effective_time = Column(DateTime, nullable=True, comment="最终生效发布时间")

    notes = Column(Text, nullable=True, comment="技术备注与实施说明")

    # 关联受影响对象明细
    affected_items = relationship(
        "ECNAffectedItem",
        back_populates="ecn",
        cascade="all, delete-orphan",
        order_by="ECNAffectedItem.id.asc()"
    )


class ECNAffectedItem(BaseModel):
    """
    工程变更受影响对象明细表 (Affected Objects)
    记录受 ECN 影响需要改版的物料、BOM 或图文档及其变更前后版本映射
    """
    __tablename__ = "mm_plm_ecn_affected_item"

    ecn_id = Column(BigInteger, ForeignKey("mm_plm_ecn.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属ECN主单ID")
    object_type = Column(String(30), nullable=False, comment="对象类型: MATERIAL, BOM, DOCUMENT")
    object_id = Column(BigInteger, nullable=False, comment="关联源对象主档ID (Material.id / BOMHeader.id / Document.id)")
    object_code = Column(String(50), nullable=False, comment="对象编码 (物料编码/BOM编号/图纸编号)")
    object_name = Column(String(100), nullable=False, comment="对象名称")

    before_revision = Column(String(20), nullable=True, comment="变更前基准版本 (如 Rev A, V1.0)")
    before_revision_id = Column(BigInteger, nullable=True, comment="变更前基准版本行ID")
    after_revision = Column(String(20), nullable=True, comment="拟升级目标版本 (如 Rev B, V2.0)")
    after_revision_id = Column(BigInteger, nullable=True, comment="改版执行生成的新版本行ID")

    change_action = Column(String(30), default=ChangeAction.REVISE_UPGRADE.value, nullable=False, comment="变更动作: REVISE_UPGRADE, REPLACE, OBSOLETE, ADD")
    execution_status = Column(String(30), default=ExecutionStatus.PENDING.value, nullable=False, comment="执行状态: PENDING, IN_PROGRESS, COMPLETED")
    change_desc = Column(Text, nullable=True, comment="具体改版要点说明")

    ecn = relationship("ECN", back_populates="affected_items")
