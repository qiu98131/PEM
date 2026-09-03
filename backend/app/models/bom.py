from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class BOMHeader(BaseModel):
    """
    PLM 多级 BOM 单据主表与家族谱系 (BOM Header & Lineage)
    对标西门子 Teamcenter 与 SAP ERP 架构：
    1. 同一母件所有改版共享家族键 bom_family_id；
    2. (material_id, version) 唯一约束，禁止重复版本；
    3. is_current_effective 标识当前生效的发布版本，无需字符串解析；
    4. 发布后锁定只读，升版需派生新版本。
    """
    __tablename__ = "mm_plm_bom_header"
    __table_args__ = (
        UniqueConstraint("material_id", "version", "is_deleted", name="uq_material_bom_version"),
    )

    bom_family_id = Column(String(64), index=True, nullable=False, comment="BOM家族谱系标识 (如 BOM-FAM-VALVE-001)")
    bom_code = Column(String(50), unique=True, index=True, nullable=False, comment="BOM单据编号 (如 BOM-VALVE-001-V1.0)")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=False, index=True, comment="母件物料ID")
    item_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id"), nullable=True, comment="母件版本ID")
    bom_type = Column(String(20), default="MBOM", comment="BOM类型: EBOM(工程), MBOM(制造), PBOM(工艺), TYPICAL(典型结构)")
    version = Column(String(20), default="V1.0", nullable=False, comment="BOM版本号 (如 V1.0, V2.0)")
    status = Column(String(20), default="DRAFT", comment="状态: DRAFT, IN_REVIEW, RELEASED, OBSOLETE")
    is_current_effective = Column(Boolean, default=False, index=True, comment="是否为家族当前生效版本")
    effective_from = Column(DateTime, nullable=True, comment="生效起始时间")
    effective_to = Column(DateTime, nullable=True, comment="生效截止时间")
    change_order_no = Column(String(50), nullable=True, comment="关联变更单号 (ECO/ECN)")
    flow_instance_id = Column(BigInteger, index=True, nullable=True, comment="关联工作流审批实例ID")
    notes = Column(Text, nullable=True, comment="改版履历与备注说明")

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    item_revision = relationship("ItemRevision", foreign_keys=[item_revision_id])
    items = relationship("BOMItem", back_populates="bom", cascade="all, delete-orphan")


class BOMItem(BaseModel):
    """
    PLM BOM 结构明细子项行 (BOM Item Line)
    对标 SAP 行项目与 Teamcenter 结构行，支持精确版本装配与替代料机制。
    """
    __tablename__ = "mm_plm_bom_item"

    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id"), nullable=False, index=True, comment="所属BOM主表ID")
    child_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=False, index=True, comment="子项物料ID")
    child_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id"), nullable=True, comment="子项版本ID")
    quantity = Column(Float, default=1.0, nullable=False, comment="单机主用定额 (装配主用数量)")
    spare_qty = Column(Float, default=0.0, nullable=False, comment="备件数量 (附录B方案一同行登记)")
    unit = Column(String(20), default="件", comment="单位")
    position_no = Column(String(50), nullable=True, comment="工位号/位号/SAP行项目号 (如 0010, A-01)")
    process_notes = Column(String(255), nullable=True, comment="装配工艺注意事项")
    is_substitute = Column(Boolean, default=False, comment="是否为替代件")
    substitute_group = Column(String(50), nullable=True, comment="替代料组编号")

    bom = relationship("BOMHeader", back_populates="items")
    child_material = relationship("Material", foreign_keys=[child_material_id])
    child_revision = relationship("ItemRevision", foreign_keys=[child_revision_id])
