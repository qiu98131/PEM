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
        """生成唯一库存移动凭证单号: MOV-YYYYMMDD-XXXXXXXX (8位16进制防碰撞)"""
        date_str = datetime.now().strftime("%Y%m%d")
        rand_str = uuid.uuid4().hex[:8].upper()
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
            warehouse_id=warehouse_id,
            storage_location_id=storage_location_id,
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
    def batch_initialize_stock_method_b(db: Session, operator: Optional[User] = None) -> Dict[str, Any]:
        """
        按方式B规则批量将系统主物料转入库存：
        - 自制件 (LJ)、部件 (BJ)、外协件 (WX)：转入【零件库】(50件，库位 CW-A01-01)
        - 外购件 (WG)、标准件 (BZ)：转入【配套库】(200件，库位 CW-PT01-01)
        - 成品 (CP)：创建并转入【成品库】(10台，库位 CW-CP01-01)
        - 自动补全 135 种缺失版本的历史物料为首版 Revision A
        - 严格生成不可篡改 INITIAL_STOCK 凭证与物料结存更新
        """
        from sqlalchemy.orm import joinedload

        from app.models.material import ItemRevision
        from app.models.partner import StorageLocation, Warehouse

        # 1. 确保三大仓库与储位就绪
        # 1.1 成品库 (CP)
        wh_cp = db.query(Warehouse).filter(Warehouse.warehouse_code == "CP", Warehouse.is_deleted == False).first()
        if not wh_cp:
            wh_cp = Warehouse(
                warehouse_code="CP",
                warehouse_name="成品库",
                warehouse_type="FINISHED",
                is_default=False,
                manager_name="成品库管员",
                location_desc="1号厂房成品出货区",
                sort_code=1,
                status=1,
                notes="成台整机与成品包装存放区",
                created_by=operator.name if operator else "system"
            )
            db.add(wh_cp)
            db.flush()
        loc_cp = db.query(StorageLocation).filter(StorageLocation.warehouse_id == wh_cp.id, StorageLocation.is_deleted == False).first()
        if not loc_cp:
            loc_cp = StorageLocation(
                warehouse_id=wh_cp.id,
                location_code="CW-CP01-01",
                location_name="成品整机待发区A架",
                is_default=True,
                created_by=operator.name if operator else "system"
            )
            db.add(loc_cp)
            db.flush()

        # 1.2 零件库 (LJ)
        wh_lj = db.query(Warehouse).filter(Warehouse.warehouse_code == "LJ", Warehouse.is_deleted == False).first()
        if not wh_lj:
            wh_lj = Warehouse(
                warehouse_code="LJ",
                warehouse_name="零件库",
                warehouse_type="RAW_AND_FINISHED",
                is_default=False,
                manager_name="零件库管员",
                location_desc="金工车间自制零件与部件库",
                sort_code=2,
                status=1,
                notes="自制零件、部件与毛坯存放区",
                created_by=operator.name if operator else "system"
            )
            db.add(wh_lj)
            db.flush()
        loc_lj = db.query(StorageLocation).filter(StorageLocation.warehouse_id == wh_lj.id, StorageLocation.is_deleted == False).first()
        if not loc_lj:
            loc_lj = StorageLocation(
                warehouse_id=wh_lj.id,
                location_code="CW-A01-01",
                location_name="自制零件区A架",
                is_default=True,
                created_by=operator.name if operator else "system"
            )
            db.add(loc_lj)
            db.flush()

        # 1.3 配套库 (PT)
        wh_pt = db.query(Warehouse).filter(Warehouse.warehouse_code == "PT", Warehouse.is_deleted == False).first()
        if not wh_pt:
            wh_pt = Warehouse(
                warehouse_code="PT",
                warehouse_name="配套库",
                warehouse_type="RAW_AND_FINISHED",
                is_default=False,
                manager_name="配套库管员",
                location_desc="标准件与外购配套件库",
                sort_code=3,
                status=1,
                notes="外购件与五金标准件配套存放区",
                created_by=operator.name if operator else "system"
            )
            db.add(wh_pt)
            db.flush()
        loc_pt = db.query(StorageLocation).filter(StorageLocation.warehouse_id == wh_pt.id, StorageLocation.is_deleted == False).first()
        if not loc_pt:
            loc_pt = StorageLocation(
                warehouse_id=wh_pt.id,
                location_code="CW-PT01-01",
                location_name="配套标准件区A架",
                is_default=True,
                created_by=operator.name if operator else "system"
            )
            db.add(loc_pt)
            db.flush()

        # 2. 查询全部有效物料并预加载版本关系
        materials = db.query(Material).options(
            joinedload(Material.revisions)
        ).filter(Material.is_deleted == False).order_by(Material.id.asc()).all()

        total_initialized = 0
        total_skipped = 0
        by_warehouse = {
            "成品库": 0,
            "零件库": 0,
            "配套库": 0
        }
        by_category: Dict[str, int] = {}
        total_pieces = 0.0

        batch_movements = []
        now = datetime.utcnow()

        for mat in materials:
            # 自动检查并补齐缺失版本
            rev = mat.current_revision
            if not rev:
                if mat.revisions:
                    rev = mat.revisions[0]
                    mat.current_revision_id = rev.id
                else:
                    rev = ItemRevision(
                        item_id=mat.id,
                        revision="A",
                        lifecycle_state="RELEASED",
                        spec="",
                        notes="主物料转库存自动生成初始工程版本",
                        is_current=True,
                        stock_qty=0.0,
                        cost_price=10.0,
                        safety_stock=5.0,
                        created_by=operator.name if operator else "system"
                    )
                    db.add(rev)
                    db.flush()
                    mat.current_revision_id = rev.id

            current_stock = float(rev.stock_qty or 0.0)
            # 仅对零库存或无库存物料建账，已有测试实绩库存的物料予以保留
            if current_stock > 0:
                total_skipped += 1
                continue

            # 方式B规则映射
            cat = (mat.category or "WG").upper()
            if cat == "CP":
                target_wh = wh_cp
                target_loc = loc_cp
                qty = 10.0
                if not rev.cost_price or rev.cost_price <= 0:
                    rev.cost_price = 50000.0
                if not rev.safety_stock or rev.safety_stock <= 0:
                    rev.safety_stock = 2.0
            elif cat in ["LJ", "BJ", "WX"]:
                target_wh = wh_lj
                target_loc = loc_lj
                qty = 50.0
                if not rev.cost_price or rev.cost_price <= 0:
                    rev.cost_price = 100.0
                if not rev.safety_stock or rev.safety_stock <= 0:
                    rev.safety_stock = 10.0
            else:
                # WG (外购件), BZ (标准件) 及未分类配套件
                target_wh = wh_pt
                target_loc = loc_pt
                qty = 200.0
                if not rev.cost_price or rev.cost_price <= 0:
                    rev.cost_price = 20.0
                if not rev.safety_stock or rev.safety_stock <= 0:
                    rev.safety_stock = 30.0

            mov_no = StockMovementService.generate_movement_no()
            movement = StockMovement(
                movement_no=mov_no,
                material_id=mat.id,
                movement_type=StockMovementType.INITIAL_STOCK.value,
                quantity=qty,
                unit=mat.unit or "件",
                before_stock=0.0,
                after_stock=qty,
                source_doc_type="INITIAL_STOCK",
                source_doc_no="INIT-METHOD-B",
                warehouse_id=target_wh.id,
                storage_location_id=target_loc.id,
                warehouse_location=f"{target_wh.warehouse_name}/{target_loc.location_code}",
                batch_no=None,
                operator_id=operator.id if operator else None,
                operator_name=operator.name if operator else "系统初始化",
                movement_time=now,
                notes=f"主物料期初转入库存 (方式B: {mat.category or '未分类'}入{target_wh.warehouse_name})",
                created_by=operator.name if operator else "system"
            )
            batch_movements.append(movement)

            rev.stock_qty = qty
            rev.updated_at = now
            mat.updated_at = now

            total_initialized += 1
            total_pieces += qty
            by_warehouse[target_wh.warehouse_name] += 1
            by_category[cat] = by_category.get(cat, 0) + 1

            # 每 500 条批量持久化一次
            if len(batch_movements) >= 500:
                db.add_all(batch_movements)
                db.flush()
                batch_movements.clear()

        if batch_movements:
            db.add_all(batch_movements)
            db.flush()
            batch_movements.clear()

        db.commit()

        return {
            "total_materials": len(materials),
            "total_initialized": total_initialized,
            "total_skipped": total_skipped,
            "total_pieces": round(total_pieces, 2),
            "by_warehouse": by_warehouse,
            "by_category": by_category,
        }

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
