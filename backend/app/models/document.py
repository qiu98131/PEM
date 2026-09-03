import enum

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    DateTime,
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


class Document(BaseModel):
    """
    PLM 图文档对象主档 (Document Master)
    对标西门子 Teamcenter Document 一等公民对象：与 Item 平级，具有独立生命周期与密级管控。
    """
    __tablename__ = "mm_plm_document"

    doc_code = Column(String(50), unique=True, index=True, nullable=False, comment="文档/图纸编码 (如 DOC-DWG-2026-088)")
    doc_name = Column(String(100), index=True, nullable=False, comment="文档/图纸名称")
    doc_type = Column(String(30), default=DocumentType.TWO_D_CAD, nullable=False, comment="文档类型: 2D_CAD, 3D_MODEL, TECH_SPEC, TEST_REPORT, PROCESS_CARD")
    security_level = Column(String(20), default=SecurityLevel.INTERNAL, nullable=False, comment="密级: PUBLIC, INTERNAL, CONFIDENTIAL")
    status = Column(Integer, default=1, comment="状态: 1有效 0停用")
    current_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", use_alter=True, name="fk_doc_current_revision"), nullable=True, comment="当前生效的Revision ID")
    notes = Column(Text, nullable=True, comment="技术说明与备注")

    # 关联
    revisions = relationship("DocumentRevision", back_populates="document", foreign_keys="[DocumentRevision.document_id]", cascade="all, delete-orphan", order_by="DocumentRevision.id.desc()")
    current_revision = relationship("DocumentRevision", foreign_keys=[current_revision_id], post_update=True)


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

    document = relationship("Document", back_populates="revisions", foreign_keys=[document_id])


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
