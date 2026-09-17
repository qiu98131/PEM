import uuid
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import ERPException
from app.models.material import Material
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.user import User


class StockMovementService:
    @staticmethod
    def generate_movement_no() -> str:
        """生成唯一库存移动凭证单号: MOV-YYYYMMDD-XXXX"""
        date_str = datetime.now().strftime("%Y%m%d")
        rand_str = uuid.uuid4().hex[:4].upper()
        return f"MOV-{date_str}-{rand_str}"

    @staticmethod
    def record_movement_transaction(
        db: Session,
        material_id: int,
        movement_type: str,
        quantity: float,
        unit: str = "件",
        source_doc_type: Optional[str] = "MANUAL",
        source_doc_no: Optional[str] = None,
        warehouse_id: Optional[int] = None,
        storage_location_id: Optional[int] = None,
        warehouse_location: Optional[str] = "A-01-01",
        batch_no: Optional[str] = None,
        operator: Optional[User] = None,
        notes: Optional[str] = None,
        custom_movement_no: Optional[str] = None,
        commit: bool = True
    ) -> StockMovement:
        """
        底层核心原子事务：过账库存移动凭证并更新物料主档只读缓存 (Service 事务边界控制)
        """
        mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
        if not mat:
            raise ERPException(30002, "指定的物料主档不存在")

        rev = mat.current_revision
        if not rev:
            raise ERPException(30002, "物料无有效工程设计版本")

        # 规范变动数量符号 (出库类/调减类强制为负数，入库类强制为正数)
        qty = quantity
        outgoing_types = [
            StockMovementType.OUT_WORK_ORDER.value,
            StockMovementType.OUT_SCRAP.value,
            StockMovementType.ADJUST_OUT.value,
            StockMovementType.OUT_SUBCONTRACT.value,
        ]
        if movement_type in outgoing_types:
            qty = -abs(quantity)
        elif movement_type in [
            StockMovementType.IN_PURCHASE.value,
            StockMovementType.IN_FINISH_GOODS.value,
            StockMovementType.IN_RETURN.value,
            StockMovementType.ADJUST_IN.value,
            StockMovementType.INITIAL_STOCK.value,
            StockMovementType.IN_SUBCONTRACT.value,
        ]:
            qty = abs(quantity)

        # 获取当前实时结存
        before_stock = float(rev.stock_qty or 0.0)
        after_stock = before_stock + qty

        if after_stock < 0 and movement_type in outgoing_types:
            raise ERPException(
                30001,
                f"库存不足！当前实时结存为 [{before_stock} {unit}]，请求出库 [{abs(qty)} {unit}]，禁止透支负库存。"
            )

        # 1. 写入不可篡改的库存移动凭证流水
        mov_no = custom_movement_no or StockMovementService.generate_movement_no()
        movement = StockMovement(
            movement_no=mov_no,
            material_id=material_id,
            movement_type=movement_type,
            quantity=qty,
            unit=unit or mat.unit or "件",
            before_stock=before_stock,
            after_stock=after_stock,
            source_doc_type=source_doc_type,
            source_doc_no=source_doc_no,
            warehouse_location=warehouse_location,
            batch_no=batch_no,
            operator_id=operator.id if operator else None,
            operator_name=operator.name if operator else "系统任务",
            movement_time=datetime.utcnow(),
            notes=notes,
            created_by=operator.name if operator else "system"
        )
        db.add(movement)

        # 2. 原子更新物料主档只读缓存
        rev.stock_qty = after_stock
        rev.updated_at = datetime.utcnow()
        mat.updated_at = datetime.utcnow()

        if commit:
            db.commit()
            db.refresh(movement)
        else:
            db.flush()

        return movement

    @staticmethod
    def get_material_stock_summary(db: Session, material_id: int) -> Dict[str, Any]:
        """获取指定物料的收发存实时统计与流水"""
        mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
        if not mat:
            raise ERPException(30002, "指定的物料主档不存在")

        rev = mat.current_revision
        current_stock = float(rev.stock_qty or 0.0) if rev else 0.0

        movements = db.query(StockMovement).filter(
            StockMovement.material_id == material_id,
            StockMovement.is_deleted == False
        ).order_by(StockMovement.id.desc()).limit(20).all()

        total_in = 0.0
        total_out = 0.0
        for m in db.query(StockMovement).filter(StockMovement.material_id == material_id, StockMovement.is_deleted == False).all():
            if m.quantity > 0:
                total_in += float(m.quantity)
            else:
                total_out += float(abs(m.quantity))

        return {
            "material_id": mat.id,
            "material_code": mat.code,
            "material_name": mat.name,
            "current_revision": rev.revision if rev else "A",
            "current_stock": current_stock,
            "total_inbound": total_in,
            "total_outbound": total_out,
            "recent_movements": movements
        }


stock_movement_service = StockMovementService()
