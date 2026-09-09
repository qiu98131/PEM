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
        UniqueConstraint("material_id", "bom_type", "version", "is_deleted", name="uq_mat_bom_type_version"),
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
    source_bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id", ondelete="SET NULL"), nullable=True, index=True, comment="来源BOM ID (如MBOM源自哪一版EBOM)")
    change_order_no = Column(String(50), nullable=True, comment="关联变更单号 (ECO/ECN)")
    flow_instance_id = Column(BigInteger, index=True, nullable=True, comment="关联工作流审批实例ID")
    notes = Column(Text, nullable=True, comment="改版履历与备注说明")

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    item_revision = relationship("ItemRevision", foreign_keys=[item_revision_id])
    source_bom = relationship("BOMHeader", remote_side="BOMHeader.id", foreign_keys=[source_bom_id])
    items = relationship("BOMItem", back_populates="bom", cascade="all, delete-orphan", foreign_keys="[BOMItem.bom_id]")


class BOMItem(BaseModel):
    """
    PLM BOM 结构明细子项行 (BOM Item Line)
    对标 SAP 行项目与 Teamcenter 结构行，支持精确版本装配与替代料机制。
    """
    __tablename__ = "mm_plm_bom_item"

    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id"), nullable=False, index=True, comment="所属BOM主表ID")
    child_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=False, index=True, comment="子项物料ID")
    child_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id"), nullable=True, comment="子项版本ID")
    source_bom_item_id = Column(BigInteger, ForeignKey("mm_plm_bom_item.id", ondelete="SET NULL"), nullable=True, index=True, comment="来源EBOM行ID (用于EBOM-MBOM精确行对齐追溯)")
    item_category = Column(String(30), default="STANDARD", nullable=False, comment="行项目类别: STANDARD(设计标准件), AUXILIARY(工艺辅料/胶水/润滑脂), TOOLING(工装夹具), VIRTUAL(工艺虚零件)")
    quantity = Column(Float, default=1.0, nullable=False, comment="单机主用定额 (装配主用数量)")
    spare_qty = Column(Float, default=0.0, nullable=False, comment="备件数量 (附录B方案一同行登记)")
    unit = Column(String(20), default="件", comment="单位")
    position_no = Column(String(50), nullable=True, comment="工位号/位号/SAP行项目号 (如 0010, A-01)")
    process_notes = Column(String(255), nullable=True, comment="装配工艺注意事项")
    is_substitute = Column(Boolean, default=False, comment="是否为替代件")
    substitute_group = Column(String(50), nullable=True, comment="替代料组编号")
    is_wear_part = Column(Boolean, default=False, nullable=False, comment="是否易损件 (装配行级易损耗件标记)")

    bom = relationship("BOMHeader", back_populates="items", foreign_keys=[bom_id])
    child_material = relationship("Material", foreign_keys=[child_material_id])
    child_revision = relationship("ItemRevision", foreign_keys=[child_revision_id])
    source_item = relationship("BOMItem", remote_side="BOMItem.id", foreign_keys=[source_bom_item_id])
    super_rules = relationship("SuperBOMRule", back_populates="bom_item", cascade="all, delete-orphan", order_by="SuperBOMRule.id.asc()")


class VariantFeature(BaseModel):
    """
    PLM 模块化选配特征定义表 (Variant Feature)
    如：PRESSURE_LEVEL (工作压力等级), POWER_SOURCE (动力单元), CHASSIS_MOUNT (移动底盘)
    """
    __tablename__ = "mm_plm_variant_feature"

    feature_code = Column(String(50), unique=True, index=True, nullable=False, comment="特征编码 (如 PRESSURE, POWER)")
    feature_name = Column(String(100), nullable=False, comment="特征名称 (如 工作压力等级, 动力源类型)")
    data_type = Column(String(20), default="STRING", comment="数据类型: STRING, NUMBER, BOOLEAN")
    is_required = Column(Boolean, default=True, comment="选配时是否必选")
    sort_order = Column(Float, default=0.0, comment="界面展示排序")
    description = Column(String(255), nullable=True, comment="特征说明")

    options = relationship("VariantOption", back_populates="feature", cascade="all, delete-orphan", order_by="VariantOption.sort_order.asc()")


class VariantOption(BaseModel):
    """
    PLM 选配特征取值选项表 (Variant Option)
    如：70MPA (70MPa超高压), DIESEL (柴油机动力组)
    """
    __tablename__ = "mm_plm_variant_option"
    __table_args__ = (
        UniqueConstraint("feature_id", "option_code", "is_deleted", name="uq_variant_feature_option"),
    )

    feature_id = Column(BigInteger, ForeignKey("mm_plm_variant_feature.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属特征ID")
    option_code = Column(String(50), nullable=False, index=True, comment="选项代码 (如 70MPA, DIESEL)")
    option_name = Column(String(100), nullable=False, comment="选项名称 (如 70MPa超高压级, 康明斯柴油机组)")
    spec_value = Column(String(100), nullable=True, comment="参数物理值 (如 70, DIESEL_110KW)")
    cost_factor = Column(Float, default=1.0, comment="成本/报价加价系数")
    sort_order = Column(Float, default=0.0, comment="选项排序")
    description = Column(String(255), nullable=True, comment="选项详细说明")

    feature = relationship("VariantFeature", back_populates="options")


class SuperBOMRule(BaseModel):
    """
    PLM 超级 BOM 子项选配规则表 (Super BOM Rule)
    挂载在 BOMItem 上的条件规则表达式与互斥组
    """
    __tablename__ = "mm_plm_super_bom_rule"

    bom_item_id = Column(BigInteger, ForeignKey("mm_plm_bom_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属BOM子项行ID")
    rule_type = Column(String(20), default="INCLUDE", nullable=False, comment="规则类型: INCLUDE(满足时包含), EXCLUDE(满足时排除)")
    rule_expression = Column(String(500), nullable=False, comment="布尔规则表达式 (如 PRESSURE == '70MPA' and POWER == 'DIESEL')")
    mutex_group = Column(String(50), nullable=True, index=True, comment="互斥组标识 (同组选项互斥)")
    description = Column(String(255), nullable=True, comment="规则业务说明")

    bom_item = relationship("BOMItem", back_populates="super_rules")
