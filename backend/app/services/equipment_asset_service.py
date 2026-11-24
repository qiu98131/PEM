import uuid
from datetime import datetime
from typing import Dict, List, Optional, Set

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.bom import BOMHeader, BOMItem
from app.models.material import Material
from app.models.service_kit import EquipmentAsset
from app.schemas.equipment import (
    EquipmentAssetCreate,
    EquipmentAssetUpdate,
    EquipmentHealthAnalysisResponse,
    EquipmentPublicProfileResponse,
    RecommendedServiceKit,
    WearPartHealthStatus,
)
from app.schemas.service_kit import ServiceKitOut
from app.services.service_kit_service import ServiceKitService


class EquipmentAssetService:
    """
    PLM/ERP 出厂机台与一机一码数字孪生业务服务
    """

    @classmethod
    def list_assets(
        cls,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        material_id: Optional[int] = None
    ) -> List[EquipmentAsset]:
        query = db.query(EquipmentAsset).filter(EquipmentAsset.is_deleted == False)
        if status:
            query = query.filter(EquipmentAsset.status == status)
        if material_id:
            query = query.filter(EquipmentAsset.material_id == material_id)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                (EquipmentAsset.serial_no.ilike(kw)) |
                (EquipmentAsset.asset_name.ilike(kw)) |
                (EquipmentAsset.customer_name.ilike(kw))
            )
        return query.order_by(EquipmentAsset.id.desc()).all()

    @classmethod
    def get_asset(cls, db: Session, asset_id: int) -> Optional[EquipmentAsset]:
        return db.query(EquipmentAsset).filter(
            EquipmentAsset.id == asset_id,
            EquipmentAsset.is_deleted == False
        ).first()

    @classmethod
    def get_asset_by_qr_token(cls, db: Session, qr_token: str) -> Optional[EquipmentAsset]:
        return db.query(EquipmentAsset).filter(
            EquipmentAsset.qr_token == qr_token.strip(),
            EquipmentAsset.is_deleted == False
        ).first()

    @classmethod
    def create_asset(cls, db: Session, data: EquipmentAssetCreate, user_id: Optional[str] = None) -> EquipmentAsset:
        sn_clean = data.serial_no.strip().upper()
        existing = db.query(EquipmentAsset).filter(
            EquipmentAsset.serial_no == sn_clean,
            EquipmentAsset.is_deleted == False
        ).first()
        if existing:
            raise PLMException(code=20510, msg=f"出厂设备序列号 [{sn_clean}] 已存在")

        # 检查物料与 BOM 是否存在
        mat = db.query(Material).filter(Material.id == data.material_id, Material.is_deleted == False).first()
        if not mat:
            raise PLMException(code=20511, msg=f"整机物料 [ID: {data.material_id}] 不存在")

        bom = db.query(BOMHeader).filter(BOMHeader.id == data.bom_id, BOMHeader.is_deleted == False).first()
        if not bom:
            raise PLMException(code=20512, msg=f"绑定的出厂生产 BOM [ID: {data.bom_id}] 不存在")

        token = str(uuid.uuid4()).replace("-", "")

        asset = EquipmentAsset(
            serial_no=sn_clean,
            asset_name=data.asset_name.strip(),
            material_id=data.material_id,
            bom_id=data.bom_id,
            customer_name=data.customer_name,
            manufacture_date=data.manufacture_date,
            commissioning_date=data.commissioning_date,
            running_hours=data.running_hours or 0.0,
            qr_token=token,
            status=data.status or "RUNNING",
            contact_person=data.contact_person,
            contact_phone=data.contact_phone,
            notes=data.notes,
            job_no=data.job_no.strip().upper() if data.job_no else None,
            sales_order_id=data.sales_order_id,
            customer_id=data.customer_id,
            shipping_order_id=data.shipping_order_id,
            technical_agreement_id=data.technical_agreement_id,
            install_address=data.install_address,
            ship_date=data.ship_date,
            warranty_months=data.warranty_months if data.warranty_months is not None else 12,
            warranty_ship_cap_months=data.warranty_ship_cap_months if data.warranty_ship_cap_months is not None else 18,
            control_mode=data.control_mode,
            control_os=data.control_os or "WINDOWS",
            local_db_type=data.local_db_type or "MYSQL",
            created_by=user_id,
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)
        return asset

    @classmethod
    def update_asset(cls, db: Session, asset_id: int, data: EquipmentAssetUpdate, user_id: Optional[str] = None) -> EquipmentAsset:
        asset = cls.get_asset(db, asset_id)
        if not asset:
            raise PLMException(code=20513, msg="出厂设备档案不存在")

        update_dict = data.model_dump(exclude_unset=True)
        for k, v in update_dict.items():
            setattr(asset, k, v)
        asset.updated_by = user_id
        db.commit()
        db.refresh(asset)
        return asset

    @classmethod
    def update_running_hours(cls, db: Session, asset_id: int, running_hours: float, notes: Optional[str] = None, user_id: Optional[str] = None) -> EquipmentAsset:
        asset = db.query(EquipmentAsset).filter(
            EquipmentAsset.id == asset_id,
            EquipmentAsset.is_deleted == False
        ).with_for_update().first()
        if not asset:
            raise PLMException(code=20513, msg="出厂设备档案不存在")
        if running_hours < 0:
            raise PLMException(code=20514, msg="累计运行工时不能为负数")

        asset.running_hours = float(running_hours)
        if notes:
            now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
            old_notes = asset.notes or ""
            asset.notes = f"{old_notes}\n[{now_str}] 运行工时更新至 {running_hours}h: {notes}".strip()
        asset.updated_by = user_id
        db.commit()
        db.refresh(asset)
        return asset

    @classmethod
    def delete_asset(cls, db: Session, asset_id: int) -> bool:
        asset = cls.get_asset(db, asset_id)
        if not asset:
            raise PLMException(code=20513, msg="出厂设备档案不存在")
        asset.is_deleted = True
        db.commit()
        return True

    @classmethod
    def _collect_wear_parts_from_bom(cls, db: Session, root_bom_id: int) -> List[Dict]:
        """
        递归遍历出厂 MBOM 下所有零部件，归集所有标记为易损件或设置了额定寿命的零件
        """
        collected_map: Dict[int, Dict] = {}  # mat_id -> dict
        visited_boms: Set[int] = set()

        def _traverse(bom_id: int, multiplier: float):
            if bom_id in visited_boms:
                return
            visited_boms.add(bom_id)

            items = (
                db.query(BOMItem)
                .filter(BOMItem.bom_id == bom_id, BOMItem.is_deleted == False)
                .all()
            )
            for item in items:
                mat = item.child_material
                if not mat:
                    continue

                total_qty = float(item.quantity or 1.0) * multiplier
                mid = mat.id

                # 读取易损属性与额定寿命
                is_wear = bool(mat.is_wear_part)
                lifespan = float(mat.rated_lifespan_hours or 0.0)

                # 如果既是易损件或者有明确寿命定额
                if is_wear or lifespan > 0:
                    if mid in collected_map:
                        collected_map[mid]["assembly_qty"] += total_qty
                    else:
                        collected_map[mid] = {
                            "material_id": mid,
                            "code": mat.code,
                            "name": mat.name,
                            "category": mat.category,
                            "spec": mat.spec,
                            "assembly_qty": total_qty,
                            "unit": item.unit or mat.unit or "件",
                            "is_wear_part": is_wear,
                            "rated_lifespan_hours": lifespan if lifespan > 0 else 500.0,  # 默认兜底 500h
                            "failure_mode": mat.failure_mode or "摩擦磨损/高压冲刷",
                            "maintenance_guide": mat.maintenance_guide or "关机卸压后拆卸清洗，检查密封面划痕，涂抹高压硅脂后成套装回并按规定力矩预紧。",
                        }

                # 若子项本身是部件 (BJ) 且有下级 BOM，递归深入
                if mat.category in ("BJ", "CP"):
                    sub_bom = (
                        db.query(BOMHeader)
                        .filter(
                            BOMHeader.material_id == mid,
                            BOMHeader.is_deleted == False
                        )
                        .order_by(BOMHeader.is_current_effective.desc(), BOMHeader.id.desc())
                        .first()
                    )
                    if sub_bom:
                        _traverse(sub_bom.id, total_qty)

        _traverse(root_bom_id, 1.0)
        return list(collected_map.values())

    @classmethod
    def get_health_analysis(cls, db: Session, asset_id: int) -> EquipmentHealthAnalysisResponse:
        """
        核心分析引擎：计算设备各易损件磨损比率、健康度状态、推荐保养包与整机健康评分
        """
        asset = cls.get_asset(db, asset_id)
        if not asset:
            raise PLMException(code=20513, msg="出厂设备档案不存在")

        mat = asset.material
        mat_code = mat.code if mat else "UNKNOWN"
        mat_name = mat.name if mat else "未知整机"
        running = float(asset.running_hours or 0.0)

        wear_raw_list = cls._collect_wear_parts_from_bom(db, asset.bom_id)

        wear_part_results: List[WearPartHealthStatus] = []
        healthy_count = 0
        warning_count = 0
        expired_count = 0

        for row in wear_raw_list:
            lifespan = float(row["rated_lifespan_hours"])
            if lifespan <= 0:
                lifespan = 500.0

            ratio = round(min(200.0, (running / lifespan) * 100.0), 1)
            remaining = max(0.0, round(lifespan - running, 1))

            if ratio >= 100.0:
                status = "EXPIRED"
                expired_count += 1
            elif ratio >= 70.0:
                status = "WARNING"
                warning_count += 1
            else:
                status = "HEALTHY"
                healthy_count += 1

            wear_part_results.append(
                WearPartHealthStatus(
                    material_id=row["material_id"],
                    code=row["code"],
                    name=row["name"],
                    category=row["category"],
                    spec=row["spec"],
                    assembly_qty=row["assembly_qty"],
                    unit=row["unit"],
                    is_wear_part=row["is_wear_part"],
                    rated_lifespan_hours=lifespan,
                    current_running_hours=running,
                    remaining_hours=remaining,
                    wear_ratio=ratio,
                    health_status=status,
                    failure_mode=row["failure_mode"],
                    maintenance_guide=row["maintenance_guide"],
                )
            )

        # 排序：超期的排在最前，其次临近预警，最后健康
        status_priority = {"EXPIRED": 0, "WARNING": 1, "HEALTHY": 2}
        wear_part_results.sort(key=lambda x: (status_priority[x.health_status], -x.wear_ratio))

        # 综合健康分计算: 100 - (expired * 35 + warning * 15)
        deduction = (expired_count * 35) + (warning_count * 15)
        health_score = max(10, min(100, 100 - deduction))

        if expired_count > 0 or health_score < 60:
            overall_status = "CRITICAL"
        elif warning_count > 0 or health_score < 80:
            overall_status = "WARNING"
        else:
            overall_status = "HEALTHY"

        # 匹配推荐维保包
        recommended_kits: List[RecommendedServiceKit] = []
        all_kits = ServiceKitService.list_service_kits(db, target_material_id=asset.material_id)

        for kit in all_kits:
            # 判定条件：若当前工时接近该保养包周期，或包内零件含有超期/预警件
            kit_part_names = [it.material.name if it.material else f"零件-{it.material_id}" for it in kit.items]
            need_recommend = False
            reason = ""

            if expired_count > 0 and kit.interval_hours <= running:
                need_recommend = True
                reason = f"设备累计运行 {running}h 已超过此维保包周期 ({kit.interval_hours}h)，且机组存在超期密封构件，强烈建议成套更换"
            elif warning_count > 0 and (kit.interval_hours - running) <= 100 and (kit.interval_hours - running) >= -100:
                need_recommend = True
                reason = f"设备运行 {running}h 临近此维保包周期 ({kit.interval_hours}h)，提前储备保养耗材防范停机"
            elif not recommended_kits and kit.interval_hours <= 500:
                need_recommend = True
                reason = f"常规基础小修标准配件包 (建议每 {kit.interval_hours}h 定期更替)"

            if need_recommend:
                recommended_kits.append(
                    RecommendedServiceKit(
                        kit_id=kit.id,
                        kit_code=kit.kit_code,
                        kit_name=kit.kit_name,
                        maintenance_level=kit.maintenance_level,
                        interval_hours=kit.interval_hours,
                        suggested_price=float(kit.suggested_price or 0.0),
                        match_reason=reason,
                        included_parts=kit_part_names[:5],
                    )
                )

        return EquipmentHealthAnalysisResponse(
            asset_id=asset.id,
            serial_no=asset.serial_no,
            asset_name=asset.asset_name,
            material_code=mat_code,
            material_name=mat_name,
            running_hours=running,
            health_score=health_score,
            overall_status=overall_status,
            total_wear_parts=len(wear_part_results),
            healthy_count=healthy_count,
            warning_count=warning_count,
            expired_count=expired_count,
            wear_parts=wear_part_results,
            recommended_kits=recommended_kits,
        )

    @classmethod
    def get_public_profile(cls, db: Session, qr_token: str) -> EquipmentPublicProfileResponse:
        """
        对外公开扫码免登查看设备出厂铭牌、健康雷达与维保配件清单
        """
        asset = cls.get_asset_by_qr_token(db, qr_token)
        if not asset:
            raise PLMException(code=20515, msg="无效的出厂二维码凭据或设备档案已归档")

        analysis = cls.get_health_analysis(db, asset.id)
        mat = asset.material
        all_kits = ServiceKitService.list_service_kits(db, target_material_id=asset.material_id)

        return EquipmentPublicProfileResponse(
            serial_no=asset.serial_no,
            asset_name=asset.asset_name,
            material_code=mat.code if mat else "UNKNOWN",
            material_name=mat.name if mat else "未知产品",
            spec=mat.spec if mat else None,
            customer_name=asset.customer_name,
            manufacture_date=str(asset.manufacture_date) if asset.manufacture_date else None,
            commissioning_date=str(asset.commissioning_date) if asset.commissioning_date else None,
            running_hours=float(asset.running_hours or 0.0),
            status=asset.status,
            contact_person=asset.contact_person,
            contact_phone=asset.contact_phone,
            health_score=analysis.health_score,
            overall_status=analysis.overall_status,
            wear_parts_count=len(analysis.wear_parts),
            wear_parts=analysis.wear_parts,
            available_kits=[ServiceKitOut.model_validate(k) for k in all_kits],
        )
