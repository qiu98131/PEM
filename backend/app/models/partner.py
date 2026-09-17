from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class Customer(BaseModel):
    """
    客户主数据表 (Customer Master Data)
    对标 SAP KNA1/KNVV 客户主档：用于项目立项、合同履约与客户维度产值台账统计
    """
    __tablename__ = "mm_erp_customer"

    customer_code = Column(String(50), nullable=False, unique=True, index=True, comment="客户编码 (如 CUST-HT-01)")
    customer_name = Column(String(100), nullable=False, index=True, comment="客户全称 (如 北京航天某动力研究所)")
    short_name = Column(String(50), nullable=True, comment="客户简称 (如 航天五院)")
    industry = Column(String(50), nullable=True, comment="行业领域 (如 航空航天/汽车军工/核电压力)")
    contact_person = Column(String(50), nullable=True, comment="主要联系人")
    contact_phone = Column(String(50), nullable=True, comment="联系电话")
    email = Column(String(50), nullable=True, comment="联系邮箱")
    address = Column(String(200), nullable=True, comment="客户企业地址")
    version = Column(String(20), default="V1.0", nullable=False, comment="主档版本")
    sort_code = Column(Integer, default=10, nullable=False, comment="排序码")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="技术要求与商务备注")

    # 关联项目
    projects = relationship("Project", back_populates="customer_rel")


class Supplier(BaseModel):
    """
    供应商主数据表 (Supplier Master Data)
    对标 SAP LFA1/LFM1 供应商主档：用于原材料采购、标准件寻源与外协机加外包
    """
    __tablename__ = "mm_erp_supplier"

    supplier_code = Column(String(50), nullable=False, unique=True, index=True, comment="供应商编码 (如 SUP-MAXPRO-01)")
    supplier_name = Column(String(100), nullable=False, index=True, comment="供应商全称 (如 德国MAXPRO高压流体技术有限公司)")
    short_name = Column(String(50), nullable=True, comment="供应商简称 (如 MAXPRO)")
    supplier_type = Column(String(30), default="STANDARD_PARTS", nullable=False, comment="类别: RAW_MATERIAL, STANDARD_PARTS, OUTSOURCE_MACHINING, EQUIPMENT")
    contact_person = Column(String(50), nullable=True, comment="对接联系人")
    contact_phone = Column(String(50), nullable=True, comment="联系电话")
    email = Column(String(50), nullable=True, comment="联系邮箱")
    address = Column(String(200), nullable=True, comment="供应商经营地址")
    version = Column(String(20), default="V1.0", nullable=False, comment="主档版本")
    sort_code = Column(Integer, default=10, nullable=False, comment="排序码")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="供货资质与质量评价备注")

    @property
    def name(self):
        return self.supplier_name


class Warehouse(BaseModel):
    """
    仓库主数据表 (Warehouse / Plant Master Data)
    对标 SAP Plant/Warehouse 空间维度：单厂区环境下预留总厂主库与外协暂存库
    """
    __tablename__ = "mm_erp_warehouse"

    warehouse_code = Column(String(50), nullable=False, unique=True, index=True, comment="仓库编码 (如 WH-MAIN, WH-OUTSOURCE)")
    warehouse_name = Column(String(100), nullable=False, comment="仓库名称 (如 总厂装配中心主库)")
    warehouse_type = Column(String(30), default="RAW_AND_FINISHED", nullable=False, comment="仓库类型: RAW, FINISHED, SPARE, COMPREHENSIVE")
    is_default = Column(Boolean, default=True, nullable=False, comment="是否默认主库")
    manager_name = Column(String(50), nullable=True, comment="库管负责人")
    location_desc = Column(String(200), nullable=True, comment="厂区地理位置 (如 1号厂房西区)")
    version = Column(String(20), default="V1.0", nullable=False, comment="主档版本")
    sort_code = Column(Integer, default=10, nullable=False, comment="排序码")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="仓储温湿度与防爆管理要求")

    # 关联下属具体库位
    storage_locations = relationship("StorageLocation", back_populates="warehouse", cascade="all, delete-orphan")


class StorageLocation(BaseModel):
    """
    库位/储位主数据表 (Storage Location)
    对标 SAP Storage Location：精确定位零件存放货架与物理区域
    """
    __tablename__ = "mm_erp_storage_location"

    warehouse_id = Column(BigInteger, ForeignKey("mm_erp_warehouse.id", ondelete="CASCADE"), nullable=False, index=True, comment="所属仓库ID")
    location_code = Column(String(50), nullable=False, index=True, comment="库位编码 (如 LOC-A01-01, LOC-RAW-STEEL)")
    location_name = Column(String(100), nullable=False, comment="库位名称 (如 高压标准件立体仓A区01架)")
    is_default = Column(Boolean, default=False, nullable=False, comment="是否默认推荐储位")
    sort_code = Column(Integer, default=10, nullable=False, comment="排序码")
    status = Column(Integer, default=1, nullable=False, comment="状态: 1有效 0停用")
    notes = Column(Text, nullable=True, comment="承重与规格限制")

    warehouse = relationship("Warehouse", back_populates="storage_locations")
