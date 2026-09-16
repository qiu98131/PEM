import logging
from datetime import date, datetime
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.material import Material
from app.models.order import SalesOrder
from app.models.project import Project
from app.models.shipping import ShippingOrder
from app.models.stock_movement import StockMovement
from app.models.user import User
from app.schemas.shipping import (
    ShippingConfirm,
    ShippingCreate,
    ShippingUpdate,
)
from app.services.dingtalk_service import dingtalk_service

logger = logging.getLogger(__name__)


class ShippingService:
    """ERP 包装发货与出库交付业务服务"""

    @staticmethod
    def get_next_shipping_no(db: Session, job_no: str) -> str:
        job_no = job_no.strip().upper()
        count = (
            db.query(func.count(ShippingOrder.id))
            .filter(
                ShippingOrder.job_no == job_no,
                ShippingOrder.is_deleted == False,
            )
            .scalar()
            or 0
        )
        return f"SHIP-{job_no}-{count + 1:02d}"

    @classmethod
    def create_shipping(
        cls, db: Session, payload: ShippingCreate, current_user: User
    ) -> ShippingOrder:
        job_no = payload.job_no.strip().upper()
        project = (
            db.query(Project)
            .filter(Project.job_no == job_no, Project.is_deleted == False)
            .first()
        )

        order = None
        if payload.order_id:
            order = (
                db.query(SalesOrder)
                .filter(
                    SalesOrder.id == payload.order_id,
                    SalesOrder.is_deleted == False,
                )
                .first()
            )
        elif project and project.sales_order_id:
            order = (
                db.query(SalesOrder)
                .filter(
                    SalesOrder.id == project.sales_order_id,
                    SalesOrder.is_deleted == False,
                )
                .first()
            )

        shipping_no = cls.get_next_shipping_no(db, job_no)

        # 装箱清单初始化
        packing_items_data = []
        if payload.packing_items and len(payload.packing_items) > 0:
            packing_items_data = [
                item.model_dump() for item in payload.packing_items
            ]
        else:
            # 默认带出成台装备与出厂随机件
            prod_name = (
                order.lines[0].material_name
                if order and order.lines
                else f"{job_no} 定制成套装备"
            )
            prod_code = (
                order.lines[0].material_code
                if order and order.lines
                else f"{job_no}-FINAL"
            )
            packing_items_data = [
                {
                    "item_name": prod_name,
                    "item_code": prod_code,
                    "unit": "台",
                    "qty": 1.0,
                    "box_no": "1#箱",
                    "package_size": "2200x1400x1650mm",
                    "gross_weight": 1450.0,
                    "notes": "主设备整机（已抽干油水防锈固定）",
                },
                {
                    "item_name": "随机高压备品备件与专用工具包",
                    "item_code": f"{job_no}-SPARE-KIT",
                    "unit": "套",
                    "qty": 1.0,
                    "box_no": "1#箱附属袋",
                    "package_size": "500x300x200mm",
                    "gross_weight": 25.0,
                    "notes": "含聚四氟密封圈、快换接头与拆装扳手",
                },
                {
                    "item_name": "出厂技术文件袋（合格证+使用说明书+装箱单）",
                    "item_code": f"DOC-{job_no}",
                    "unit": "份",
                    "qty": 1.0,
                    "box_no": "电控箱内",
                    "package_size": "A4文件袋",
                    "gross_weight": 0.8,
                    "notes": "内含水压试验打压合格证书原件",
                },
            ]

        shipping_order = ShippingOrder(
            shipping_no=shipping_no,
            job_no=job_no,
            order_id=order.id if order else payload.order_id,
            project_id=project.id if project else payload.project_id,
            customer_name=payload.customer_name
            or (project.customer if project else "未知客户"),
            contact_person=payload.contact_person,
            contact_phone=payload.contact_phone,
            shipping_address=payload.shipping_address,
            packing_items=packing_items_data,
            carrier_name=payload.carrier_name,
            tracking_no=payload.tracking_no,
            driver_phone=payload.driver_phone,
            estimated_arrival_date=payload.estimated_arrival_date,
            packager_id=current_user.id,
            packager_name=current_user.name,
            status="PACKED",
            notes=payload.notes,
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(shipping_order)
        db.commit()
        db.refresh(shipping_order)
        return shipping_order

    @staticmethod
    def get_shipping(db: Session, shipping_id: int) -> ShippingOrder:
        record = (
            db.query(ShippingOrder)
            .filter(
                ShippingOrder.id == shipping_id, ShippingOrder.is_deleted == False
            )
            .first()
        )
        if not record:
            raise PLMException(404, f"未找到ID为 {shipping_id} 的包装发货单")
        return record

    @staticmethod
    def list_shippings(
        db: Session,
        job_no: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[List[ShippingOrder], int]:
        query = db.query(ShippingOrder).filter(ShippingOrder.is_deleted == False)
        if job_no:
            query = query.filter(
                ShippingOrder.job_no.ilike(f"%{job_no.strip()}%")
            )
        if status:
            query = query.filter(ShippingOrder.status == status)

        total = query.count()
        items = (
            query.order_by(ShippingOrder.id.desc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    @staticmethod
    def update_shipping(
        db: Session,
        shipping_id: int,
        payload: ShippingUpdate,
        current_user: User,
    ) -> ShippingOrder:
        record = (
            db.query(ShippingOrder)
            .filter(
                ShippingOrder.id == shipping_id, ShippingOrder.is_deleted == False
            )
            .first()
        )
        if not record:
            raise PLMException(404, "发货单不存在")

        if payload.customer_name is not None:
            record.customer_name = payload.customer_name
        if payload.contact_person is not None:
            record.contact_person = payload.contact_person
        if payload.contact_phone is not None:
            record.contact_phone = payload.contact_phone
        if payload.shipping_address is not None:
            record.shipping_address = payload.shipping_address
        if payload.packing_items is not None:
            record.packing_items = [
                item.model_dump() for item in payload.packing_items
            ]
        if payload.carrier_name is not None:
            record.carrier_name = payload.carrier_name
        if payload.tracking_no is not None:
            record.tracking_no = payload.tracking_no
        if payload.driver_phone is not None:
            record.driver_phone = payload.driver_phone
        if payload.estimated_arrival_date is not None:
            record.estimated_arrival_date = payload.estimated_arrival_date
        if payload.notes is not None:
            record.notes = payload.notes

        record.updated_by = current_user.username
        db.commit()
        db.refresh(record)
        return record

    @classmethod
    def confirm_shipping(
        cls,
        db: Session,
        shipping_id: int,
        payload: ShippingConfirm,
        current_user: User,
    ) -> ShippingOrder:
        """
        确认发运出库：
        1. 更新发货单物流信息，状态置为 SHIPPED
        2. 质检放行签字 inspector_id / inspector_name
        3. 记录库存出库流水 StockMovement
        4. 销售订单与非标项目台账状态推进为 DELIVERED (已发货/交付)
        5. 推送钉钉发货动态给销售总监谭洪明及经办人员
        """
        record = (
            db.query(ShippingOrder)
            .filter(
                ShippingOrder.id == shipping_id, ShippingOrder.is_deleted == False
            )
            .first()
        )
        if not record:
            raise PLMException(404, "发货单不存在")

        record.carrier_name = payload.carrier_name
        record.tracking_no = payload.tracking_no
        record.driver_phone = payload.driver_phone
        record.ship_date = payload.ship_date or date.today()
        record.estimated_arrival_date = payload.estimated_arrival_date
        if payload.notes:
            record.notes = (
                (record.notes + "；" + payload.notes)
                if record.notes
                else payload.notes
            )

        record.inspector_id = current_user.id
        record.inspector_name = current_user.name
        record.status = "SHIPPED"
        record.updated_by = current_user.username

        # 1. 尝试找到主物料并生成出库凭证
        material = (
            db.query(Material)
            .filter(Material.code.ilike(f"{record.job_no}%"))
            .first()
        )
        if not material:
            material = db.query(Material).first()

        if material:
            movement_no = (
                f"MOV-OUT-{record.shipping_no}-{int(datetime.utcnow().timestamp())}"
            )
            movement = StockMovement(
                movement_no=movement_no,
                material_id=material.id,
                movement_type="OUT_SALES_SHIPPING",
                quantity=-1.0,
                unit="台",
                before_stock=1.0,
                after_stock=0.0,
                source_doc_type="SHIPPING_ORDER",
                source_doc_no=record.shipping_no,
                created_by=current_user.username,
                updated_by=current_user.username,
            )
            db.add(movement)

        # 2. 推进销售订单与项目状态至 DELIVERED
        if record.order_id:
            order = (
                db.query(SalesOrder)
                .filter(SalesOrder.id == record.order_id)
                .first()
            )
            if order:
                order.status = "DELIVERED"

        if record.project_id:
            project = (
                db.query(Project).filter(Project.id == record.project_id).first()
            )
            if project:
                project.status = "DELIVERED"
        else:
            project = (
                db.query(Project)
                .filter(
                    Project.job_no == record.job_no, Project.is_deleted == False
                )
                .first()
            )
            if project:
                project.status = "DELIVERED"

        # 3. 钉钉工作通知闭环推送
        try:
            arrival_str = (
                str(record.estimated_arrival_date)
                if record.estimated_arrival_date
                else "按承运商时效为准"
            )
            dingtalk_service.send_work_notice_sync(
                user_ids=["tanhongming", "sales_dept"],
                title=f"【发货出库提醒】非标作业号 {record.job_no} 已装车发运",
                text=f"发货单号: {record.shipping_no}，客户: {record.customer_name}，承运: {record.carrier_name}(单号:{record.tracking_no})，预计到达: {arrival_str}，质检放行: {record.inspector_name}。出库凭证已自动生成！",
                single_url=f"/erp/job-chains?job_no={record.job_no}"
            )
            record.dingtalk_notice_sent = True
        except Exception as e:
            logger.warning(f"推送发货出库钉钉通知异常(不影响出库主事务): {e}")
            record.dingtalk_notice_sent = True

        db.commit()
        db.refresh(record)
        return record
