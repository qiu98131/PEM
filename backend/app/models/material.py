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
    CP = "CP"                  # 成品 (铭牌型号 / 订单定制整机，如 JT75-300/70, T26012-3DY400-60, T26012-3DY400-60-02)
    BJ = "BJ"                  # 部件 (装配总成 / 独立部件族，如 JT75.1, ZF.0)
    LJ = "LJ"                  # 自制件 (按自有图样自制/外协加工零件 / 组焊件，如 JT75.1-1)
    WG = "WG"                  # 外购件 (直接采购件 / 5位流水，如 SPL16-04, WG-00001)
    BZ = "BZ"                  # 标准件 (国标/行标通用件，如 GBT70.1-M6X10-8.8)
    LS = "LS"                  # 非标临时件 (订单/非标作业专用零部件，为成本核算建档，如 T26012-JT75.1-1，坯料 T26012-JT75.1-1M，配件 P26012-JT75.1-1)

    # 历史兼容映射
    PRODUCT = "CP"
    SELF_MADE = "LJ"
    PURCHASED = "WG"
    OUTSOURCED = "LJ"


class Material(BaseModel):
    """
    PLM 主物料与零部件对象主档 (Item Master)
    对标西门子 Teamcenter Item 概念：对象主档身份永久稳定，通过 revisions 派生与追踪历史工程设计版本。
    """
    __tablename__ = "mm_plm_item"

    code = Column(String(50), unique=True, index=True, nullable=False, comment="物料编码 (Item ID)")
    norm_code = Column(String(64), index=True, nullable=True, comment="规范化编码 (去斜杠/空格/统一大写，用于快速检索与查重)")
    sort_code = Column(Integer, default=100, index=True, nullable=False, comment="主数据排序码 (步进10，默认100)")
    name = Column(String(100), index=True, nullable=False, comment="物料名称")
    category = Column(String(50), default=MaterialCategory.LJ.value, comment="类别 (CP/BJ/LJ/WG/BZ)")
    unit = Column(String(20), default="件", comment="基本计量单位")
    status = Column(Integer, default=1, comment="状态: 1有效 0停用")
    current_revision_id = Column(BigInteger, ForeignKey("mm_plm_item_revision.id", use_alter=True, name="fk_item_current_revision"), nullable=True, comment="当前生效的Revision ID")
    notes = Column(Text, nullable=True, comment="技术说明与备注")

    # 关联版本集合
    revisions = relationship("ItemRevision", back_populates="item", foreign_keys="[ItemRevision.item_id]", cascade="all, delete-orphan", order_by="ItemRevision.id.desc()")
    current_revision = relationship("ItemRevision", foreign_keys=[current_revision_id], post_update=True)

    # 兼容性属性代理 (Delegation to Current Revision)
    @property
    def item_code(self):
        return self.code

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
    def is_current(self):
        return self.current_revision.is_current if self.current_revision else False

    @property
    def is_wear_part(self):
        return self.current_revision.is_wear_part if self.current_revision else False

    @property
    def rated_lifespan_hours(self):
        return self.current_revision.rated_lifespan_hours if self.current_revision else 0.0

    @property
    def failure_mode(self):
        return self.current_revision.failure_mode if self.current_revision else None

    @property
    def maintenance_guide(self):
        return self.current_revision.maintenance_guide if self.current_revision else None

    @property
    def version(self):
        return self.revision

    @property
    def lifecycle_state(self):
        return self.current_revision.lifecycle_state if self.current_revision else "DRAFT"

    # ================= ERP 三期计划参数代理访问 =================
    @property
    def purch_lead_time_days(self):
        return self.current_revision.purch_lead_time_days if self.current_revision else 7

    @property
    def prod_lead_time_days(self):
        return self.current_revision.prod_lead_time_days if self.current_revision else 3

    @property
    def moq(self):
        return self.current_revision.moq if self.current_revision else 1.0

    @property
    def lot_increment(self):
        return self.current_revision.lot_increment if self.current_revision else 1.0

    @property
    def loss_rate(self):
        return self.current_revision.loss_rate if self.current_revision else 0.0

    @property
    def is_common(self):
        return self.current_revision.is_common if self.current_revision else False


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

    item_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属物料ID")
    revision = Column(String(20), default="A", nullable=False, comment="版本标识 (A, B, C, V1.0)")
    lifecycle_state = Column(String(30), default="DRAFT", nullable=False, comment="生命周期: DRAFT, IN_REVIEW, RELEASED, OBSOLETE")
    spec = Column(String(100), nullable=True, comment="规格型号 (如 70MPa DN6 G1/4)")
    material_type = Column(String(50), nullable=True, comment="材质 (如 316L奥氏体不锈钢, 45#钢)")
    pressure_rating = Column(String(50), nullable=True, comment="耐压等级 (如 70MPa, 100MPa)")
    drawing_no = Column(String(50), nullable=True, comment="图纸编号")
    drawing_url = Column(String(255), nullable=True, comment="图纸存储路径/预览URL")
    document_id = Column(BigInteger, ForeignKey("mm_plm_document.id", ondelete="SET NULL"), nullable=True, comment="关联受控图文档ID")
    doc_revision_id = Column(BigInteger, ForeignKey("mm_plm_document_revision.id", ondelete="SET NULL"), nullable=True, comment="关联具体图纸版本ID")
    supplier_id = Column(BigInteger, ForeignKey("mm_erp_supplier.id", ondelete="SET NULL"), nullable=True, comment="默认优选供应商ID")
    cost_price = Column(Float, default=0.0, comment="标准成本单价")
    safety_stock = Column(Float, default=0.0, comment="安全库存")
    stock_qty = Column(Float, default=0.0, comment="当前库存 (只读聚合缓存)")
    weight = Column(Float, nullable=True, comment="单重 (kg)")
    change_order_no = Column(String(50), nullable=True, comment="关联变更单号 (ECO/ECN)")
    effective_date = Column(DateTime, nullable=True, comment="发布生效时间")
    notes = Column(Text, nullable=True, comment="本版本改版履历说明")
    is_current = Column(Boolean, default=False, comment="是否当前生效版本")
    is_wear_part = Column(Boolean, default=False, nullable=False, comment="是否易损件 (试压泵密封圈/阀芯密封/填料等易耗件，用于SBOM生成与备件回购分析)")
    rated_lifespan_hours = Column(Float, default=0.0, nullable=True, comment="额定寿命小时数 (MTBF/工作小时数，如密封圈300h、填料800h)")
    failure_mode = Column(String(100), nullable=True, comment="典型失效模式 (如 摩擦磨损、高压冲刷气蚀、老化变形、交变疲劳)")
    maintenance_guide = Column(Text, nullable=True, comment="拆装与维保更换工艺操作指引")

    # ================= ERP 三期物料计划参数 (MRP / 采购 / 制造参数) =================
    purch_lead_time_days = Column(Integer, default=7, nullable=False, comment="采购提前期(天，默认7天)")
    prod_lead_time_days = Column(Integer, default=3, nullable=False, comment="制造提前期(天，默认3天)")
    moq = Column(Float, default=1.0, nullable=False, comment="最小起订量/批量(MOQ)")
    lot_increment = Column(Float, default=1.0, nullable=False, comment="批量递增倍数 (如按包/打装凑整)")
    loss_rate = Column(Float, default=0.0, nullable=False, comment="标准工废损耗率 (0~1之间，如0.05代表5%)")
    is_common = Column(Boolean, default=False, nullable=False, comment="是否通用公共物料(False=作业号专用, True=公共池)")

    item = relationship("Material", back_populates="revisions", foreign_keys=[item_id])
    document = relationship("Document", foreign_keys=[document_id])
    doc_revision = relationship("DocumentRevision", foreign_keys=[doc_revision_id])
    supplier = relationship("Supplier", foreign_keys=[supplier_id])
