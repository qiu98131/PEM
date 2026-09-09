from typing import Optional

from sqlalchemy import (
    BigInteger,
    Boolean,
    Column,
    Date,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ServiceKit(BaseModel):
    """
    PLM 售后标准化维保服务配件包主表 (Service Kit Master)
    如：KIT-JT75-300H (300小时密封小修包)、KIT-JT75-800H (800小时动力端中修包)
    """
    __tablename__ = "mm_plm_service_kit"

    kit_code = Column(String(50), unique=True, index=True, nullable=False, comment="维保包编码")
    kit_name = Column(String(100), index=True, nullable=False, comment="维保包名称")
    target_material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="SET NULL"), nullable=True, index=True, comment="适用整机或部件主档ID")
    maintenance_level = Column(String(20), default="MINOR", nullable=False, comment="维保级别: MINOR(一级小修), MEDIUM(二级中修), MAJOR(三级大修), SPECIAL(专项包)")
    interval_hours = Column(Float, default=300.0, nullable=False, comment="建议保养工时周期(小时)")
    suggested_price = Column(Float, default=0.0, comment="官方建议售价(元)")
    status = Column(String(20), default="RELEASED", nullable=False, comment="状态: DRAFT, RELEASED, OBSOLETE")
    description = Column(Text, nullable=True, comment="维保包配置说明与工况适用建议")

    target_material = relationship("Material", foreign_keys=[target_material_id])
    items = relationship("ServiceKitItem", back_populates="kit", cascade="all, delete-orphan", order_by="ServiceKitItem.id.asc()")


class ServiceKitItem(BaseModel):
    """
    PLM 维保服务配件包明细子项表 (Service Kit Item)
    """
    __tablename__ = "mm_plm_service_kit_item"

    kit_id = Column(BigInteger, ForeignKey("mm_plm_service_kit.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属维保包ID")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="包含零部件物料ID")
    quantity = Column(Float, default=1.0, nullable=False, comment="配套数量")
    unit = Column(String(20), default="件", comment="计量单位")
    is_critical = Column(Boolean, default=True, comment="是否关键必换件")
    notes = Column(String(255), nullable=True, comment="更换装配指引或说明")

    kit = relationship("ServiceKit", back_populates="items")
    material = relationship("Material", foreign_keys=[material_id])


class EquipmentAsset(BaseModel):
    """
    PLM/ERP 出厂实物机台与一机一码数字孪生档案 (Equipment Asset / Digital Twin Profile)
    建立出厂设备物理序列号与制造 MBOM、全寿命易损件健康的闭环绑定
    """
    __tablename__ = "mm_plm_equipment_asset"
    __table_args__ = (
        UniqueConstraint("serial_no", "is_deleted", name="uq_equipment_serial_no"),
    )

    serial_no = Column(String(64), nullable=False, index=True, comment="专机唯一出厂编号/铭牌序列号 (如 SN-202609-JT75-001)")
    asset_name = Column(String(120), nullable=False, comment="设备资产名称")
    material_id = Column(BigInteger, ForeignKey("mm_plm_item.id", ondelete="RESTRICT"), nullable=False, index=True, comment="所属产品整机物料ID")
    bom_id = Column(BigInteger, ForeignKey("mm_plm_bom_header.id", ondelete="RESTRICT"), nullable=False, index=True, comment="绑定的出厂实物生产MBOM ID")
    customer_name = Column(String(120), nullable=True, index=True, comment="交付客户单位名称")
    manufacture_date = Column(Date, nullable=True, comment="出厂制造日期")
    commissioning_date = Column(Date, nullable=True, comment="现场投运启动日期")
    running_hours = Column(Float, default=0.0, nullable=False, comment="当前累计运行工时 (小时)")
    qr_token = Column(String(64), unique=True, index=True, nullable=False, comment="防伪查询专属Token/二维码凭据")
    status = Column(String(30), default="RUNNING", nullable=False, comment="设备状态: RUNNING(运行中), MAINTENANCE(维保中), RETIRED(已退役)")
    contact_person = Column(String(60), nullable=True, comment="现场联系人/设备主管")
    contact_phone = Column(String(30), nullable=True, comment="联系电话")
    notes = Column(Text, nullable=True, comment="特型工况说明与备注")

    material = relationship("Material", foreign_keys=[material_id])
    bom = relationship("BOMHeader", foreign_keys=[bom_id])

    @property
    def bom_code(self) -> Optional[str]:
        return self.bom.bom_code if self.bom else None
