from typing import List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.material import Material
from app.models.service_kit import ServiceKit, ServiceKitItem
from app.schemas.service_kit import ServiceKitCreate, ServiceKitUpdate


class ServiceKitService:
    """
    PLM 售后标准化维保服务配件包业务服务
    """

    @classmethod
    def init_default_service_kits(cls, db: Session) -> None:
        """
        初始化高压试压机领域标准化维保配件包
        """

        # 查找或挑选系统中已有作为自制/成品的物料
        materials = db.query(Material).filter(Material.is_deleted == False).limit(20).all()
        mat_map = {m.code: m for m in materials}

        preset_kits = [
            {
                "kit_code": "KIT-SEAL-300H",
                "kit_name": "70MPa超高压全套密封小修保养包 (300小时周期)",
                "maintenance_level": "MINOR",
                "interval_hours": 300.0,
                "suggested_price": 1850.0,
                "status": "RELEASED",
                "description": "包含高压柱塞V型水封填料、高压单向阀O型圈/挡圈、导压管锥面垫片。建议设备累计运行满300小时或试验打压打不上去时成套更换。",
                "items": [
                    {"code_match": "SEAL", "default_name": "高压柱塞V型密封圈", "qty": 6.0, "unit": "件", "notes": "高压水压端主密封"},
                    {"code_match": "VALVE", "default_name": "单向截止阀垫", "qty": 4.0, "unit": "件", "notes": "单向阀阀口密封垫"},
                    {"code_match": "O-RING", "default_name": "氟橡胶高压O型密封圈", "qty": 12.0, "unit": "件", "notes": "管路接头接合面静密封"},
                ],
            },
            {
                "kit_code": "KIT-POWER-800H",
                "kit_name": "试压泵液力端柱塞与阀组中修包 (800小时周期)",
                "maintenance_level": "MEDIUM",
                "interval_hours": 800.0,
                "suggested_price": 6800.0,
                "status": "RELEASED",
                "description": "包含特种陶瓷/高硬合金柱塞体、吸排水阀芯总成、弹簧座、调压阀针。用于恢复泵组额定排量与消除水击振颤。",
                "items": [
                    {"code_match": "PLUNGER", "default_name": "超硬合金柱塞体", "qty": 3.0, "unit": "件", "notes": "高压往复摩擦主运动件"},
                    {"code_match": "VALVE_CORE", "default_name": "碳化钨高压单向阀芯", "qty": 4.0, "unit": "件", "notes": "高速启闭防冲刷阀芯"},
                    {"code_match": "SPRING", "default_name": "耐疲劳琴钢丝阀弹簧", "qty": 4.0, "unit": "件", "notes": "阀门复位预紧弹簧"},
                ],
            },
            {
                "kit_code": "KIT-OVERHAUL-2000H",
                "kit_name": "整机综合大修再制造备件包 (2000小时大修)",
                "maintenance_level": "MAJOR",
                "interval_hours": 2000.0,
                "suggested_price": 18500.0,
                "status": "RELEASED",
                "description": "成套包含传动轴承、铜滑块、曲轴连杆副、全套密封与传感器校准配件。用于整机深度返厂再制造或现场全面翻新。",
                "items": [
                    {"code_match": "BEARING", "default_name": "重型调心滚子轴承", "qty": 2.0, "unit": "套", "notes": "曲轴主动轴承"},
                    {"code_match": "ROD", "default_name": "球墨铸铁连杆总成", "qty": 3.0, "unit": "件", "notes": "曲柄摇杆传动连杆"},
                    {"code_match": "SENSOR", "default_name": "0.1级耐震压力变送器", "qty": 1.0, "unit": "只", "notes": "出厂原装传感主变送器"},
                ],
            },
        ]

        for kit_data in preset_kits:
            existing = db.query(ServiceKit).filter(
                ServiceKit.kit_code == kit_data["kit_code"],
                ServiceKit.is_deleted == False
            ).first()
            if existing:
                continue

            items_data = kit_data.pop("items")
            kit = ServiceKit(**kit_data)
            db.add(kit)
            db.flush()

            for item_info in items_data:
                # 寻找匹配物料或第一个物料
                matched_mat = None
                for m in materials:
                    if item_info["code_match"] in m.code or item_info["code_match"] in m.name:
                        matched_mat = m
                        break
                if not matched_mat and materials:
                    matched_mat = materials[0]

                if matched_mat:
                    item = ServiceKitItem(
                        kit_id=kit.id,
                        material_id=matched_mat.id,
                        quantity=item_info["qty"],
                        unit=item_info["unit"],
                        is_critical=True,
                        notes=item_info["notes"],
                    )
                    db.add(item)

        db.commit()

    @classmethod
    def list_service_kits(cls, db: Session, target_material_id: Optional[int] = None) -> List[ServiceKit]:
        cls.init_default_service_kits(db)
        query = db.query(ServiceKit).filter(ServiceKit.is_deleted == False)
        if target_material_id:
            query = query.filter(
                (ServiceKit.target_material_id == target_material_id) | (ServiceKit.target_material_id.is_(None))
            )
        return query.order_by(ServiceKit.interval_hours.asc(), ServiceKit.id.asc()).all()

    @classmethod
    def get_service_kit(cls, db: Session, kit_id: int) -> Optional[ServiceKit]:
        return db.query(ServiceKit).filter(ServiceKit.id == kit_id, ServiceKit.is_deleted == False).first()

    @classmethod
    def create_service_kit(cls, db: Session, data: ServiceKitCreate, user_id: Optional[str] = None) -> ServiceKit:
        code_clean = data.kit_code.strip().upper()
        existing = db.query(ServiceKit).filter(
            ServiceKit.kit_code == code_clean,
            ServiceKit.is_deleted == False
        ).first()
        if existing:
            raise PLMException(code=20501, msg=f"维保包编码 [{code_clean}] 已存在")

        kit = ServiceKit(
            kit_code=code_clean,
            kit_name=data.kit_name.strip(),
            target_material_id=data.target_material_id,
            maintenance_level=data.maintenance_level or "MINOR",
            interval_hours=data.interval_hours or 300.0,
            suggested_price=data.suggested_price or 0.0,
            status=data.status or "RELEASED",
            description=data.description,
            created_by=user_id,
        )
        db.add(kit)
        db.flush()

        if data.items:
            for item_in in data.items:
                item = ServiceKitItem(
                    kit_id=kit.id,
                    material_id=item_in.material_id,
                    quantity=item_in.quantity,
                    unit=item_in.unit or "件",
                    is_critical=item_in.is_critical if item_in.is_critical is not None else True,
                    notes=item_in.notes,
                    created_by=user_id,
                )
                db.add(item)

        db.commit()
        db.refresh(kit)
        return kit

    @classmethod
    def update_service_kit(cls, db: Session, kit_id: int, data: ServiceKitUpdate, user_id: Optional[str] = None) -> ServiceKit:
        kit = cls.get_service_kit(db, kit_id)
        if not kit:
            raise PLMException(code=20502, msg=f"维保服务包 [ID: {kit_id}] 不存在")

        update_dict = data.model_dump(exclude_unset=True)
        items_data = update_dict.pop("items", None)

        for k, v in update_dict.items():
            setattr(kit, k, v)
        kit.updated_by = user_id

        if items_data is not None:
            # 清理旧项重新写入
            db.query(ServiceKitItem).filter(ServiceKitItem.kit_id == kit.id).delete()
            for item_in in items_data:
                item = ServiceKitItem(
                    kit_id=kit.id,
                    material_id=item_in["material_id"],
                    quantity=item_in.get("quantity", 1.0),
                    unit=item_in.get("unit", "件"),
                    is_critical=item_in.get("is_critical", True),
                    notes=item_in.get("notes"),
                    created_by=user_id,
                )
                db.add(item)

        db.commit()
        db.refresh(kit)
        return kit

    @classmethod
    def delete_service_kit(cls, db: Session, kit_id: int) -> bool:
        kit = cls.get_service_kit(db, kit_id)
        if not kit:
            raise PLMException(code=20502, msg=f"维保服务包 [ID: {kit_id}] 不存在")
        kit.is_deleted = True
        for item in kit.items:
            item.is_deleted = True
        db.commit()
        return True
