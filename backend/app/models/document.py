import enum

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class DocumentType(str, enum.Enum):
    TWO_D_CAD = "2D_CAD"          # 二维工程图 (DWG, DXF, PDF)
    THREE_D_MODEL = "3D_MODEL"    # 三维数模 (STEP, IGES, SLDPRT)
    TECH_SPEC = "TECH_SPEC"        # 技术规范 / 设计计算书
    TEST_REPORT = "TEST_REPORT"    # 压力试验报告 / 检验记录
    PROCESS_CARD = "PROCESS_CARD"  # 工艺过程卡 / 装配规程


class SecurityLevel(str, enum.Enum):
    PUBLIC = "PUBLIC"              # 内部公开
    INTERNAL = "INTERNAL"          # 内部受控 (技术研发/质检限定)
    CONFIDENTIAL = "CONFIDENTIAL"  # 核心商密 (特权审批限定)


class DrawingStage(str, enum.Enum):
    STANDARD = "STANDARD"          # 定型图纸 (成熟量产，长期稳定受控)
    TEMPORARY = "TEMPORARY"        # 临时图纸 (非标订货，按单交付后休眠，再次来单可再启用)
    PROTOTYPE = "PROTOTYPE"        # 试制图纸 (研发小试样件，验证合格可申请转定型)


class TemporaryStatus(str, enum.Enum):
    ACTIVE = "ACTIVE"              # 执行生效中 (项目执行在制中)
    SHELVED = "SHELVED"            # 封存休眠 (已交付结项，非标归档备用)


class Document(BaseModel):
    """
    PLM 图文档对象主档 (Document Master)
    对标西门子 Teamcenter Document 一等公民对象：与 Item 平级，具有独立生命周期与密级管控。
    支持三大分类：定型图纸 (STANDARD)、临时非标订货图 (TEMPORARY)、试制图纸 (PROTOTYPE)。
    """
    __tablename__ = "mm_plm_document"

    doc_code = Column(String(50), unique=True, index=True, nullable=False, comment="文档/图纸编码 (如 DOC-DWG-2026-088)")
    doc_name = Column(String(100), index=True, nullable=False, comment="文档/图纸名称")
    doc_type = Column(String(30), default=DocumentType.TWO_D_CAD, nullable=False, comment="文档类型: 2D_CAD, 3D_MODEL, TECH_SPEC, TEST_REPORT, PROCESS_CARD")
    drawing_stage = Column(String(30), default=DrawingStage.STANDARD.value, nullable=False, index=True, comment="图样分类阶段: STANDARD(定型), TEMPORARY(临时非标), PROTOTYPE(试制)")
    temp_status = Column(String(30), default=TemporaryStatus.ACTIVE.value, nullable=True, index=True, comment="临时图状态: ACTIVE(生效中), SHELVED(封存休眠)")
    security_level = Column(String(20), default=SecurityLevel.INTERNAL, nullable=False, comment="密级: PUBLIC, INTERNAL, CONFIDENTIAL")
    status = Column(Integer, default=1, comment="状态: 1有效 0停用")
    current_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", use_alter=True, name="fk_doc_current_revision"), nullable=True, comment="当前生效的Revision ID")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联销售项目/订单ID")
    project_no = Column(String(50), nullable=True, index=True, comment="非标作业号快照 (T26012/P26012)")
    customer_name = Column(String(100), nullable=True, comment="客户名称快照")
    prototype_source_id = Column(BigInteger, nullable=True, comment="转定型来源: 记录原试制图文档ID")
    notes = Column(Text, nullable=True, comment="技术说明与备注")

    # 关联
    revisions = relationship("DocumentRevision", back_populates="document", foreign_keys="[DocumentRevision.document_id]", cascade="all, delete-orphan", order_by="DocumentRevision.id.desc()")
    current_revision = relationship("DocumentRevision", foreign_keys=[current_revision_id], post_update=True)
    project = relationship("Project", foreign_keys=[project_id])


class DocumentRevision(BaseModel):
    """
    PLM 图文档工程版本行 (Document Revision)
    对标 Teamcenter 规范：版本唯一，发布后锁定只读，改版必须走 Revise 派生流程。
    """
    __tablename__ = "mm_plm_document_revision"
    __table_args__ = (
        UniqueConstraint("document_id", "revision", "is_deleted", name="uq_doc_revision"),
    )

    document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属图文档ID")
    revision = Column(String(20), default="A", nullable=False, comment="版本标识 (A, B, C, V1.0)")
    lifecycle_state = Column(String(30), default="DRAFT", nullable=False, comment="生命周期: DRAFT, IN_REVIEW, RELEASED, OBSOLETE")
    drawing_stage = Column(String(30), default=DrawingStage.STANDARD.value, nullable=False, comment="本版本图样阶段")
    temp_status = Column(String(30), default=TemporaryStatus.ACTIVE.value, nullable=True, comment="本版本临时图状态")
    project_no = Column(String(50), nullable=True, comment="非标作业号快照 (T26012/P26012)")
    customer_name = Column(String(100), nullable=True, comment="客户名称快照")
    file_name = Column(String(255), nullable=True, comment="原始文件名 (如 70MPa_Valve_Block.dwg)")
    file_path = Column(String(255), nullable=True, comment="文件物理相对路径或URL")
    file_size = Column(BigInteger, default=0, comment="文件字节大小")
    file_ext = Column(String(20), nullable=True, comment="文件扩展名 (.dwg, .pdf, .step)")
    file_hash = Column(String(64), nullable=True, comment="源文件 SHA256 哈希校验码")
    cad_software = Column(String(50), default="CAXA", nullable=True, comment="CAD设计软件: CAXA, SOLIDWORKS, AUTOCAD, OTHER")
    cad_drawing_type = Column(String(50), default="PART_DRAWING", nullable=True, comment="图纸分类: PART_DRAWING, ASSEMBLY_DRAWING, SCHEMATIC")
    preview_url = Column(String(255), nullable=True, comment="轻量预览路径 (如转换后的PNG/PDF)")
    flow_instance_id = Column(BigInteger, nullable=True, index=True, comment="关联工作流审批实例ID")
    change_order_no = Column(String(50), nullable=True, comment="关联工程变更单号 (ECO/ECN)")
    effective_date = Column(DateTime, nullable=True, comment="发布生效时间")
    notes = Column(Text, nullable=True, comment="本版本改版履历说明")
    is_current = Column(Boolean, default=False, comment="是否当前生效版本")

    # 阶段 2.3: CAD 客户端独占检出锁定控制与伴生 3D 轻量化支持
    is_locked = Column(Boolean, default=False, nullable=False, comment="是否被 CAD 客户端独占检出锁定")
    locked_by = Column(String(50), nullable=True, comment="检出锁定人用户名/工号")
    locked_at = Column(DateTime, nullable=True, comment="检出锁定时间")
    companion_3d_url = Column(String(255), nullable=True, comment="伴生 3D 轻量化模型文件路径或 URL (.glb/.gltf)")

    # 阶段 2.4: 图纸受控发放部门与电子会签签章记录
    distribute_depts = Column(JSON, nullable=True, comment="受控发放部门列表快照 (JSON Array)")
    sign_records = Column(JSON, nullable=True, comment="电子签署与受控印章快照元数据 (编制/审核会签/批准/发放)")

    document = relationship("Document", back_populates="revisions", foreign_keys=[document_id])
    annotations = relationship(
        "DocumentAnnotation",
        back_populates="doc_revision",
        cascade="all, delete-orphan",
        order_by="DocumentAnnotation.id.asc()"
    )


class AnnotationType(str, enum.Enum):
    RECT = "RECT"          # 矩形框选
    CLOUD = "CLOUD"        # 审图云线
    ARROW = "ARROW"        # 尺寸/指示箭头
    TEXT = "TEXT"          # 文字批注
    STAMP = "STAMP"        # 签审工程图章


class DocumentAnnotation(BaseModel):
    """
    PLM 图纸在线审图标注标记表 (Drawing Markup / Annotation)
    支持审查人员在图纸任意位置画圈、框选、标箭头并记录技术整改意见
    """
    __tablename__ = "mm_plm_document_annotation"

    document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属图文档ID")
    doc_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属图纸版本ID")

    annotation_type = Column(String(30), default=AnnotationType.RECT.value, nullable=False, comment="标注类型: RECT, CLOUD, ARROW, TEXT, STAMP")
    coord_x = Column(Float, default=0.0, nullable=False, comment="图面归一化坐标 X (0.0 ~ 1.0)")
    coord_y = Column(Float, default=0.0, nullable=False, comment="图面归一化坐标 Y (0.0 ~ 1.0)")
    width = Column(Float, default=0.1, nullable=False, comment="标注归一化宽度比例")
    height = Column(Float, default=0.05, nullable=False, comment="标注归一化高度比例")
    content = Column(Text, nullable=False, comment="审图意见或技术要求批注内容")
    color = Column(String(20), default="#F56C6C", nullable=False, comment="标注呈现颜色 (默认红色 #F56C6C)")
    status = Column(String(20), default="OPEN", nullable=False, index=True, comment="状态: OPEN (待处理), RESOLVED (已整改闭环)")

    # 关系
    document = relationship("Document", foreign_keys=[document_id])
    doc_revision = relationship("DocumentRevision", back_populates="annotations", foreign_keys=[doc_revision_id])


class ItemDocument(BaseModel):
    """
    PLM 物料与图文档多对多关联表 (Item Document Relationship)
    支持一个物料挂载多个图文档 (如: 主工程图、3D数模、装配工艺卡)。
    """
    __tablename__ = "mm_plm_item_document"

    item_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="物料ID")
    document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="CASCADE"), nullable=False, index=True, comment="图文档ID")
    doc_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", ondelete="SET NULL"), nullable=True, comment="具体关联的图文档版本ID")
    relation_type = Column(String(50), default="PRIMARY_DRAWING", comment="关联关系: PRIMARY_DRAWING, 3D_MODEL, TECH_SPEC, ATTACHMENT")

    item = relationship("Material", foreign_keys=[item_id])
    document = relationship("Document", foreign_keys=[document_id])
    doc_revision = relationship("DocumentRevision", foreign_keys=[doc_revision_id])

