import enum

from sqlalchemy import BigInteger, Column, DateTime, Float, ForeignKey, Integer, String, Text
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

    # 四川杰特现行纸质单据规范字段 (JT/QR（7.5）-J05)
    doc_form_no = Column(String(50), default="JT/QR（7.5）-J05", nullable=True, comment="表单代号 (如 JT/QR（7.5）-J05)")
    initiator_dept = Column(String(50), default="技术部", nullable=True, comment="编制部门 (如 技术部)")
    distribution_depts = Column(String(255), default="质保部、物保部、生计部、总装、综合、金工、技术部、资料室", nullable=True, comment="发放单位")
    product_model = Column(String(100), nullable=True, comment="产品型号 (如 CZS.0 车载式箱体、3DY750.0)")
    change_finish_time = Column(DateTime, nullable=True, comment="更改完成时间")

    # 申请人与审批人
    applicant_id = Column(BigInteger, nullable=True, comment="申请人/编制人用户ID")
    applicant_name = Column(String(50), nullable=True, comment="申请人/编制人姓名 (对应编制栏)")
    reviewer_id = Column(BigInteger, nullable=True, comment="签审人用户ID")
    reviewer_name = Column(String(50), nullable=True, comment="签审人姓名 (对应审核栏)")
    review_opinion = Column(Text, nullable=True, comment="主管/总工审批意见")

    # 会签人与审定人快照 (对应杰特更改单底部签署栏: 工艺、定额、标准化、审核、审定)
    craft_signer = Column(String(50), nullable=True, comment="工艺会签人")
    quota_signer = Column(String(50), nullable=True, comment="定额会签人")
    standard_signer = Column(String(50), nullable=True, comment="标准化会签人")
    audit_signer = Column(String(50), nullable=True, comment="审核人")
    approve_signer = Column(String(50), nullable=True, comment="审定人 (技术总监/副总)")

    # 关联工作流实例
    flow_instance_id = Column(BigInteger, nullable=True, index=True, comment="关联工作流实例ID")

    # 关键生命周期时间点
    apply_time = Column(DateTime, nullable=True, comment="提交审批时间/编制时间")
    review_time = Column(DateTime, nullable=True, comment="审批完成时间")
    effective_time = Column(DateTime, nullable=True, comment="最终生效发布时间")

    notes = Column(Text, nullable=True, comment="技术备注与实施说明")

    # 关联受影响对象明细
    affected_items = relationship(
        "ECNAffectedItem",
        back_populates="ecn",
        cascade="all, delete-orphan",
        order_by="ECNAffectedItem.sort_order.asc(), ECNAffectedItem.id.asc()"
    )
    redline_items = relationship(
        "ECNBOMRedlineItem",
        back_populates="ecn",
        cascade="all, delete-orphan",
        order_by="ECNBOMRedlineItem.id.asc()"
    )


class ECNAffectedItem(BaseModel):
    """
    工程变更受影响对象明细表 (Affected Objects)
    对标四川杰特纸质更改通知单明细栏: 代号、名称及规格、原为、更改标记、更改处数、应改为、更改原因、在制品和库存品处理要求
    """
    __tablename__ = "mm_plm_ecn_affected_item"

    ecn_id = Column(BigInteger, ForeignKey("mm_plm_ecn.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属ECN主单ID")
    sort_order = Column(Integer, default=1, nullable=True, comment="明细序号 (1, 2, 3...)")

    object_type = Column(String(30), nullable=False, comment="对象类型: MATERIAL, BOM, DOCUMENT")
    object_id = Column(BigInteger, nullable=False, comment="关联源对象主档ID (Material.id / BOMHeader.id / Document.id)")
    object_code = Column(String(50), nullable=False, comment="代号 (物料编码/BOM编号/图纸编号)")
    object_name = Column(String(100), nullable=False, comment="名称及规格")

    # 纸质单据核心业务项
    before_content = Column(Text, nullable=True, comment="原为 (如 新增图纸, 2021年4月底图作废, Φ25X350)")
    change_mark = Column(String(20), default="——", nullable=True, comment="更改标记 (如 ——, a, b)")
    change_places = Column(String(20), default="1", nullable=True, comment="更改处数 (如 1, 2)")
    after_content = Column(Text, nullable=True, comment="应改为 (如 执行2026年6月底图, Φ25X500)")
    change_item_reason = Column(String(255), default="设计调整", nullable=True, comment="更改原因 (如 设计调整)")
    disposition_req = Column(String(100), default="用完为止", nullable=True, comment="在制品和库存品处理要求 (如 用完为止, 报废, 返工)")

    before_revision = Column(String(20), nullable=True, comment="变更前基准版本 (如 Rev A, V1.0)")
    before_revision_id = Column(BigInteger, nullable=True, comment="变更前基准版本行ID")
    after_revision = Column(String(20), nullable=True, comment="拟升级目标版本 (如 Rev B, V2.0)")
    after_revision_id = Column(BigInteger, nullable=True, comment="改版执行生成的新版本行ID")

    change_action = Column(String(30), default=ChangeAction.REVISE_UPGRADE.value, nullable=False, comment="变更动作: REVISE_UPGRADE, REPLACE, OBSOLETE, ADD")
    execution_status = Column(String(30), default=ExecutionStatus.PENDING.value, nullable=False, comment="执行状态: PENDING, IN_PROGRESS, COMPLETED")
    change_desc = Column(Text, nullable=True, comment="具体改版要点说明")

    ecn = relationship("ECN", back_populates="affected_items")
    redline_items = relationship(
        "ECNBOMRedlineItem",
        back_populates="affected_item",
        cascade="all, delete-orphan",
        order_by="ECNBOMRedlineItem.id.asc()"
    )


class RedlineAction(str, enum.Enum):
    ADD = "ADD"          # 新增零件
    DELETE = "DELETE"    # 移除零件
    MODIFY = "MODIFY"    # 修改用量/位号
    REPLACE = "REPLACE"  # 替换替代零件


class ECNBOMRedlineItem(BaseModel):
    """
    ECN BOM 变更红线明细表 (Redline BOM Item)
    用于精确记录工程变更对装配 BOM 子项的差异变更（增删改替）
    """
    __tablename__ = "mm_plm_ecn_bom_redline"

    ecn_id = Column(BigInteger, ForeignKey("mm_plm_ecn.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属ECN主单ID")
    affected_item_id = Column(BigInteger, ForeignKey("mm_plm_ecn_affected_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属受影响项明细ID")
    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id", ondelete="RESTRICT"), nullable=False, index=True, comment="所属原BOM主档ID")

    action = Column(String(20), nullable=False, comment="红线动作: ADD, DELETE, MODIFY, REPLACE")
    bom_item_id = Column(BigInteger, ForeignKey("mm_plm_bom_item.id", ondelete="SET NULL"), nullable=True, comment="原BOM子项行ID (针对 DELETE, MODIFY, REPLACE)")

    # 零件信息 (被变更零件 / ADD 零件 / REPLACE 旧零件)
    child_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="子件物料ID")
    child_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id", ondelete="SET NULL"), nullable=True, comment="子件物料版本ID")

    # 替代料信息 (针对 REPLACE 替换后的新零件)
    replace_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=True, index=True, comment="替换后的新物料ID")
    replace_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id", ondelete="SET NULL"), nullable=True, comment="替换后的新物料版本ID")

    before_qty = Column(Float, default=0.0, nullable=False, comment="变更前单台用量")
    after_qty = Column(Float, default=0.0, nullable=False, comment="变更后单台用量")
    unit = Column(String(20), default="件", nullable=False, comment="计量单位")
    position_no = Column(String(100), nullable=True, comment="装配位号/图纸标记")
    process_notes = Column(Text, nullable=True, comment="装配工艺说明与变更要点")
    disposition_req = Column(String(100), default="用完为止", nullable=True, comment="在制品与库存处置要求: 用完为止, 报废, 返工")

    # 关系映射
    ecn = relationship("ECN", back_populates="redline_items")
    affected_item = relationship("ECNAffectedItem", back_populates="redline_items")
    child_material = relationship("Material", foreign_keys=[child_material_id])
    replace_material = relationship("Material", foreign_keys=[replace_material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])

