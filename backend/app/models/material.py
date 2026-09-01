import enum

from sqlalchemy import (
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


class MaterialCategory(str, enum.Enum):
    PRODUCT = "PRODUCT"        # 压力试验机整机 / 成品
    SELF_MADE = "SELF_MADE"    # 自制机加件 / 焊接件 / 阀块
    PURCHASED = "PURCHASED"    # 标准件 / 传感器 / PLC / 电磁阀 / 管接头
    OUTSOURCED = "OUTSOURCED"  # 外协热处理 / 电镀 / 精密磨加工


class Material(BaseModel):
    """
    PLM 主物料与零部件对象主档 (Item Master)
    对标西门子 Teamcenter Item 概念：对象主档身份永久稳定，通过 revisions 派生与追踪历史工程设计版本。
    """
    __tablename__ = "mm_plm_item"

    code = Column(String(50), unique=True, index=True, nullable=False, comment="物料编码 (Item ID)")
    name = Column(String(100), index=True, nullable=False, comment="物料名称")
    category = Column(String(50), default=MaterialCategory.SELF_MADE, comment="类别")
    unit = Column(String(20), default="件", comment="基本计量单位")
    status = Column(Integer, default=1, comment="状态: 1有效 0停用")
    current_revision_id = Column(Integer, ForeignKey("mm_plm_item_revision.id", use_alter=True, name="fk_item_current_revision"), nullable=True, comment="当前生效的Revision ID")
    notes = Column(Text, nullable=True, comment="技术说明与备注")

    # 关联版本集合
    revisions = relationship("ItemRevision", back_populates="item", foreign_keys="[ItemRevision.item_id]", cascade="all, delete-orphan", order_by="ItemRevision.id.desc()")
    current_revision = relationship("ItemRevision", foreign_keys=[current_revision_id], post_update=True)

    # 兼容性属性代理 (Delegation to Current Revision)
    @property
    def document_id(self):
        return self.current_revision.document_id if self.current_revision else None

    @property
    def document(self):
        return self.current_revision.document if self.current_revision else None

    @property
    def spec(self):
        return self.current_revision.spec if self.current_revision else None

    @property
    def drawing_no(self):
        if self.current_revision:
            if self.current_revision.document:
                return self.current_revision.document.doc_code
            return self.current_revision.drawing_no
        return None

    @property
    def drawing_url(self):
        if self.current_revision:
            if self.current_revision.doc_revision and self.current_revision.doc_revision.file_path:
                return self.current_revision.doc_revision.file_path
            return self.current_revision.drawing_url
        return None

    @property
    def pressure_rating(self):
        return self.current_revision.pressure_rating if self.current_revision else None

    @property
    def material_type(self):
        return self.current_revision.material_type if self.current_revision else None

    @property
    def cost_price(self):
        return self.current_revision.cost_price if self.current_revision else 0.0

    @property
    def standard_cost(self):
        return self.cost_price

    @property
    def stock_qty(self):
        return self.current_revision.stock_qty if self.current_revision else 0.0

    @property
    def safety_stock(self):
        return self.current_revision.safety_stock if self.current_revision else 0.0

    @property
    def revision(self):
        return self.current_revision.revision if self.current_revision else "A"

    @property
    def version(self):
        return self.revision

    @property
    def lifecycle_state(self):
        return self.current_revision.lifecycle_state if self.current_revision else "DRAFT"


class ItemRevision(BaseModel):
    """
    PLM 物料工程设计版本行 (Item Revision)
    对标西门子 Teamcenter ItemRevision 概念：
    1. (item_id, revision) 唯一约束，禁止重复版本；
    2. 发布后 (RELEASED) 物理锁定禁写，改版必须走 Revise 派生流程。
    """
    __tablename__ = "mm_plm_item_revision"
    __table_args__ = (
        UniqueConstraint("item_id", "revision", "is_deleted", name="uq_item_revision"),
    )

    item_id = Column(Integer, ForeignKey("mm_plm_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属物料ID")
    revision = Column(String(20), default="A", nullable=False, comment="版本标识 (A, B, C, V1.0)")
    lifecycle_state = Column(String(30), default="DRAFT", nullable=False, comment="生命周期: DRAFT, IN_REVIEW, RELEASED, OBSOLETE")
    spec = Column(String(100), nullable=True, comment="规格型号 (如 70MPa DN6 G1/4)")
    material_type = Column(String(50), nullable=True, comment="材质 (如 316L奥氏体不锈钢, 45#钢)")
    pressure_rating = Column(String(50), nullable=True, comment="耐压等级 (如 70MPa, 100MPa)")
    drawing_no = Column(String(50), nullable=True, comment="图纸编号")
    drawing_url = Column(String(255), nullable=True, comment="图纸存储路径/预览URL")
    document_id = Column(Integer, ForeignKey("mm_plm_document.id", ondelete="SET NULL"), nullable=True, comment="关联受控图文档ID")
    doc_revision_id = Column(Integer, ForeignKey("mm_plm_document_revision.id", ondelete="SET NULL"), nullable=True, comment="关联具体图纸版本ID")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="SET NULL"), nullable=True, comment="默认优选供应商ID")
    cost_price = Column(Float, default=0.0, comment="标准成本单价")
    safety_stock = Column(Float, default=0.0, comment="安全库存")
    stock_qty = Column(Float, default=0.0, comment="当前库存 (只读聚合缓存)")
    weight = Column(Float, nullable=True, comment="单重 (kg)")
    change_order_no = Column(String(50), nullable=True, comment="关联变更单号 (ECO/ECN)")
    effective_date = Column(DateTime, nullable=True, comment="发布生效时间")
    notes = Column(Text, nullable=True, comment="本版本改版履历说明")
    is_current = Column(Boolean, default=False, comment="是否当前生效版本")

    item = relationship("Material", back_populates="revisions", foreign_keys=[item_id])
    document = relationship("Document", foreign_keys=[document_id])
    doc_revision = relationship("DocumentRevision", foreign_keys=[doc_revision_id])
    supplier = relationship("Supplier", foreign_keys=[supplier_id])
