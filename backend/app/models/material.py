import enum

from sqlalchemy import Column, Float, Integer, String, Text

from app.models.base import BaseModel


class MaterialCategory(str, enum.Enum):
    PRODUCT = "PRODUCT"        # 压力试验机整机
    SELF_MADE = "SELF_MADE"    # 自制机加件/焊接件/阀块
    PURCHASED = "PURCHASED"    # 标准件/传感器/PLC/电磁阀/管接头
    OUTSOURCED = "OUTSOURCED"  # 外协热处理/电镀/精密磨加工

class Material(BaseModel):
    """PLM 主物料与零部件图号字典表"""
    __tablename__ = "mm_plm_item"

    code = Column(String(50), unique=True, index=True, nullable=False, comment="物料编码") # e.g. M-VALVE-001
    name = Column(String(100), index=True, nullable=False, comment="物料名称")            # e.g. 高压单向换向阀体
    spec = Column(String(100), nullable=True, comment="规格型号")                         # e.g. 70MPa DN6 G1/4
    category = Column(String(50), default=MaterialCategory.SELF_MADE, comment="类别")    # 类别
    unit = Column(String(20), default="件", comment="计量单位")                           # 计量单位
    material_type = Column(String(50), nullable=True, comment="材质")                    # 材质 e.g. 316L / 45#钢
    pressure_rating = Column(String(50), nullable=True, comment="压力等级")               # 压力等级 e.g. 100MPa
    drawing_no = Column(String(50), nullable=True, comment="图纸代号")                   # 图纸代号 e.g. DWG-2026-088
    drawing_url = Column(String(255), nullable=True, comment="图纸预览路径")              # 图纸存储路径/预览URL
    stock_qty = Column(Float, default=0.0, comment="在库库存")                            # 当前在库库存
    safety_stock = Column(Float, default=0.0, comment="安全库存预警")                     # 安全库存预警
    cost_price = Column(Float, default=0.0, comment="成本单价")                          # 成本单价
    status = Column(Integer, default=1, comment="状态: 1有效 0停用")                      # 状态
    version = Column(Integer, default=1, comment="版本号")                                # 版本号
    notes = Column(Text, nullable=True, comment="技术说明与备注")                        # 备注/技术说明
