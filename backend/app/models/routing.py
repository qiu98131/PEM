from typing import Optional

from sqlalchemy import BigInteger, Boolean, Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class RoutingHeader(BaseModel):
    """
    PLM CAPP 工艺路线主表 (Routing Header)
    对标西门子 Teamcenter Manufacturing 与 SAP CA01/CA02 标准：
    1. 对应特定自制件 (LJ)、部件 (BJ) 或整机 (CP) 母件；
    2. 支持多版本演进与 Revise 改版派生；同一母件同一时间仅允许唯一生效版本。
    """
    __tablename__ = "mm_plm_routing"
    __table_args__ = (
        UniqueConstraint("material_id", "version", "is_deleted", name="uq_routing_mat_version"),
    )

    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id"), nullable=False, index=True, comment="目标加工/装配母件物料ID")
    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id", ondelete="SET NULL"), nullable=True, index=True, comment="绑定的制造BOM (MBOM) ID")
    routing_code = Column(String(50), nullable=False, unique=True, index=True, comment="工艺路线单据编码 (如 RT-CP-JT75-120-35-V1.0)")
    routing_name = Column(String(100), nullable=False, index=True, comment="工艺路线名称 (如 JT75-120/35整机装配与试验工艺路线)")
    version = Column(String(20), default="V1.0", nullable=False, comment="工艺版本号 (V1.0, V1.1)")
    status = Column(String(30), default="DRAFT", nullable=False, comment="生命周期状态: DRAFT(草稿), IN_REVIEW(会签审批中), RELEASED(已发布生效), OBSOLETE(作废)")
    is_current_effective = Column(Boolean, default=False, nullable=False, index=True, comment="是否当前生产有效基准工艺路线")
    total_setup_time = Column(Float, default=0.0, nullable=False, comment="总准备工时合计 (小时)")
    total_run_time = Column(Float, default=0.0, nullable=False, comment="单件总加工/装配工时合计 (小时)")
    notes = Column(Text, nullable=True, comment="工艺编制总说明与指导要求")

    # 关联
    material = relationship("Material", foreign_keys=[material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])
    steps = relationship("RoutingStep", back_populates="routing", cascade="all, delete-orphan", order_by="RoutingStep.step_no")

    @property
    def material_code(self) -> Optional[str]:
        return self.material.code if self.material else None

    @property
    def material_name(self) -> Optional[str]:
        return self.material.name if self.material else None

    @property
    def material_category(self) -> Optional[str]:
        return self.material.category if self.material else None

    @property
    def bom_version(self) -> Optional[str]:
        return self.bom.version if self.bom else None

    @property
    def bom_type(self) -> Optional[str]:
        return self.bom.bom_type if self.bom else None


class RoutingStep(BaseModel):
    """
    PLM CAPP 工艺路线工序步骤表 (Routing Operation Step)
    表示加工/装配过程中按顺序执行的作业步骤 (如 OP10 下料, OP20 CNC, OP50 总装)
    """
    __tablename__ = "mm_plm_routing_step"

    routing_id = Column(BigInteger, ForeignKey("mm_plm_routing.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属工艺路线主表ID")
    step_no = Column(Integer, default=10, nullable=False, comment="工序步骤序号 (推荐 10, 20, 30... 递增)")
    operation_id = Column(BigInteger, ForeignKey("mm_mes_operation.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联标准工序库ID")
    op_code = Column(String(50), nullable=False, comment="工序编码快照 (如 OP-20-CNC)")
    op_name = Column(String(100), nullable=False, comment="工序名称快照 (如 主阀体CNC精密机加)")
    work_center = Column(String(50), nullable=True, comment="所属工段/工作中心/设备机台组")
    setup_time = Column(Float, default=0.0, nullable=False, comment="批次准备工时 (小时)")
    run_time = Column(Float, default=0.5, nullable=False, comment="单件定额工时 (小时/件)")
    is_quality_gate = Column(Boolean, default=False, nullable=False, comment="是否质量检验卡控门禁工序 (必须质检签字放行)")
    sop_document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="SET NULL"), nullable=True, comment="关联SOP标准作业指导书/工艺图纸ID")
    description = Column(Text, nullable=True, comment="工艺操作指导、公差技术要求与刀具夹具说明")

    # 关联
    routing = relationship("RoutingHeader", back_populates="steps")
    operation = relationship("Operation", foreign_keys=[operation_id])
    sop_document = relationship("Document", foreign_keys=[sop_document_id])
    materials = relationship("RoutingStepMaterial", back_populates="step", cascade="all, delete-orphan")


class RoutingStepMaterial(BaseModel):
    """
    PLM CAPP 工位物料分配表 (Component Allocation)
    西门子/SAP级核心能力：将 MBOM 中的零部件精确指派到具体的工步消耗
    实现工位级定点精准领料与防错装
    """
    __tablename__ = "mm_plm_routing_step_material"

    routing_step_id = Column(BigInteger, ForeignKey("mm_plm_routing_step.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属工序步骤ID")
    bom_item_id = Column(BigInteger, ForeignKey("mm_plm_bom_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="关联MBOM装配子项行ID")
    allocated_qty = Column(Float, default=1.0, nullable=False, comment="该工步装配消耗定额数量")
    notes = Column(String(255), nullable=True, comment="工位装配要点 (如 紧固预紧力矩、配合公差、涂胶要求)")

    # 关联
    step = relationship("RoutingStep", back_populates="materials")
    bom_item = relationship("BOMItem", foreign_keys=[bom_item_id])

    @property
    def child_material_id(self) -> Optional[int]:
        return self.bom_item.child_material_id if self.bom_item else None

    @property
    def child_material_code(self) -> Optional[str]:
        return self.bom_item.child_material.code if (self.bom_item and self.bom_item.child_material) else None

    @property
    def child_material_name(self) -> Optional[str]:
        return self.bom_item.child_material.name if (self.bom_item and self.bom_item.child_material) else None

    @property
    def child_material_spec(self) -> Optional[str]:
        if self.bom_item and self.bom_item.child_material:
            rev = self.bom_item.child_material.current_revision
            return rev.spec if rev else None
        return None

    @property
    def unit(self) -> Optional[str]:
        return self.bom_item.unit if self.bom_item else "件"

    @property
    def is_wear_part(self) -> bool:
        return bool(self.bom_item.is_wear_part) if self.bom_item else False
