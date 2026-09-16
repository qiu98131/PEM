from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Date,
    ForeignKey,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.models.base import BaseModel


class ShippingOrder(BaseModel):
    """
    ERP 包装发货与出库交付单主表 (mm_erp_shipping_order)
    对标非标大型装备出厂包装验收与发货流转闭环：
    - 装箱清单 Packing List：整机成台设备、随机专用工具、随带高压软管、备品备件包、纸质合格证与使用说明书
    - 承运发运出库：登记物流公司、运单号/车牌号，确认出库后自动扣减库存并推进销售订单与作业号状态为 DELIVERED
    - 钉钉协同：精准通知销售总监(谭洪明)与经办业务员发货单号与预计交付时间
    """
    __tablename__ = "mm_erp_shipping_order"

    shipping_no = Column(String(50), unique=True, index=True, nullable=False, comment="发货单编号 (如 SHIP-T26012-01)")
    job_no = Column(String(20), index=True, nullable=False, comment="所属非标作业号 (如 T26012)")
    order_id = Column(BigInteger, ForeignKey("mm_erp_sales_order.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联销售订单ID")
    project_id = Column(BigInteger, ForeignKey("mm_erp_project.id", ondelete="SET NULL"), nullable=True, index=True, comment="关联项目台账ID")

    customer_name = Column(String(100), nullable=False, comment="客户名称快照")
    contact_person = Column(String(50), nullable=True, comment="收货联系人")
    contact_phone = Column(String(30), nullable=True, comment="收货联系电话")
    shipping_address = Column(String(255), nullable=True, comment="目的发运地址")

    # 结构化装箱清单快照
    packing_items = Column(JSON, default=list, nullable=False, comment="装箱清单明细 [{item_name, item_code, unit, qty, box_no, package_size, gross_weight}]")

    # 物流承运信息
    carrier_name = Column(String(100), nullable=True, comment="承运物流公司/专车车牌")
    tracking_no = Column(String(100), nullable=True, index=True, comment="货运单号/运单号")
    driver_phone = Column(String(30), nullable=True, comment="随车司机联系方式")
    ship_date = Column(Date, nullable=True, comment="实际装车发运日期")
    estimated_arrival_date = Column(Date, nullable=True, comment="预计到达签收日期")

    # 经办与放行质检签章
    packager_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="包装经办人ID")
    packager_name = Column(String(50), nullable=True, comment="包装经办人姓名")
    inspector_id = Column(BigInteger, ForeignKey("mm_base_user.id", ondelete="SET NULL"), nullable=True, comment="质检出厂放行确认人ID")
    inspector_name = Column(String(50), nullable=True, comment="质检放行确认人姓名")

    status = Column(String(30), default="DRAFT", nullable=False, comment="状态: DRAFT(草稿), PACKED(已打包备妥), SHIPPED(已出库装运), ARRIVED(已到货签收)")
    dingtalk_notice_sent = Column(Boolean, default=False, nullable=False, comment="是否已推送钉钉发货动态")
    notes = Column(Text, nullable=True, comment="发货出库装箱备注与运输注意事项")

    order = relationship("SalesOrder", foreign_keys=[order_id])
    project = relationship("Project", foreign_keys=[project_id])
    packager = relationship("User", foreign_keys=[packager_id])
    inspector = relationship("User", foreign_keys=[inspector_id])
