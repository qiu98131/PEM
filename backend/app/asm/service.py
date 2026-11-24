import calendar
import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.asm.errors import ASMBusinessError, ASMErrorCode
from app.asm.model import (
    AsmDeviceTelemetryEvent,
    AsmInstallation,
    AsmTicket,
    AsmTicketLog,
)
from app.asm.schemas import (
    AsmInstallationCreate,
    AsmInstallationPassRequest,
    AsmInstallationUpdate,
    AsmTicketCloseRequest,
    AsmTicketCreate,
    AsmTicketDispatchRequest,
    AsmTicketLiabilityRequest,
    AsmTicketLogCreate,
    AsmTicketRetestRequest,
    AsmTicketVehicleRequest,
    AssetFromShippingCreate,
)
from app.models.bom import BOMHeader, BOMItem
from app.models.document import ItemDocument
from app.models.material import Material
from app.models.mes_m1 import Traveler
from app.models.mes_m3 import AsBuiltGenealogy
from app.models.order import SalesOrder
from app.models.organize import Role, UserRole
from app.models.pressure_test import PressureTestRecord
from app.models.project import Project
from app.models.sales_proposal import TechnicalAgreement
from app.models.service_kit import EquipmentAsset
from app.models.shipping import ShippingOrder
from app.models.user import User
from app.models.vehicle import VehicleApply
from app.schemas.vehicle import VehicleApplyCreate
from app.services.dingtalk_service import dingtalk_service
from app.services.equipment_asset_service import EquipmentAssetService
from app.services.vehicle_service import vehicle_service

logger = logging.getLogger(__name__)


def add_months(base_date: date, months: int) -> date:
    """精确日历月加法，妥善处理月末日期(如 1月31日+1个月 -> 2月28/29日)"""
    total_month = (base_date.month - 1) + months
    target_year = base_date.year + (total_month // 12)
    target_month = (total_month % 12) + 1
    max_day = calendar.monthrange(target_year, target_month)[1]
    return date(target_year, target_month, min(base_date.day, max_day))


def calculate_dual_warranty(
    ship_date: Optional[date],
    sat_pass_date: Optional[date],
    warranty_months: int = 12,
    ship_cap_months: int = 18,
    today: Optional[date] = None,
) -> Tuple[Optional[date], Optional[date], str]:
    """
    质保期双限规则计算：
    现场终验收(SAT)合格起 12 个月，或发货出库日起 18 个月，以先到者为准。
    返回: (warranty_start_date, warranty_end_date, warranty_status)
    """
    ref_today = today or date.today()
    w_months = warranty_months or 12
    cap_months = ship_cap_months or (w_months + 6)

    if sat_pass_date:
        sat_end = add_months(sat_pass_date, w_months)
        ship_cap_end = add_months(ship_date, cap_months) if ship_date else sat_end
        end_date = min(sat_end, ship_cap_end)
        days_left = (end_date - ref_today).days
        if days_left < 0:
            w_status = "OUT_OF_WARRANTY"
        elif days_left <= 60:
            w_status = "EXPIRING_SOON"
        else:
            w_status = "IN_WARRANTY"
        return sat_pass_date, end_date, w_status

    if ship_date:
        end_date = add_months(ship_date, cap_months)
        days_left = (end_date - ref_today).days
        w_status = "OUT_OF_WARRANTY" if days_left < 0 else "PRE_ACTIVATED"
        return ship_date, end_date, w_status

    return None, None, "PRE_ACTIVATED"


class AsmService:
    """第五期 ASM 售后服务业务主服务"""

    @staticmethod
    def _next_yymm_code(db: Session, model_cls: Any, col_attr: Any, prefix: str) -> str:
        yymm = datetime.now().strftime("%y%m")
        code_prefix = f"{prefix}-{yymm}-"
        existing = (
            db.query(col_attr)
            .filter(col_attr.like(f"{code_prefix}%"))
            .all()
        )
        max_seq = 0
        for (val,) in existing:
            if not val:
                continue
            try:
                seq = int(str(val).split("-")[-1])
                if seq > max_seq:
                    max_seq = seq
            except (ValueError, IndexError):
                continue
        return f"{code_prefix}{max_seq + 1:03d}"

    @staticmethod
    def _close_active_todo(record: Any) -> None:
        todo_id = getattr(record, "active_dingtalk_todo_id", None)
        unionid = getattr(record, "active_todo_unionid", None)
        if todo_id and unionid:
            try:
                dingtalk_service.finish_todo_task_sync(
                    operator_union_id=unionid,
                    todo_task_id=todo_id,
                )
            except Exception as exc:
                logger.warning(f"[AsmService] 关闭钉钉待办失败(不影响主事务): {exc}")
        record.active_dingtalk_todo_id = None
        record.active_todo_unionid = None

    @classmethod
    def _dispatch_dingtalk_todo(
        cls,
        db: Session,
        record: Any,
        operator: Optional[User],
        target_user: Optional[User],
        subject: str,
        description: str,
        detail_url: str,
        source_id: str,
        priority: int = 20,
    ) -> None:
        cls._close_active_todo(record)
        if not target_user:
            return
        target_unionid = dingtalk_service.get_or_sync_user_unionid(db, target_user)
        if not target_unionid:
            return
        op_unionid = dingtalk_service.get_or_sync_user_unionid(db, operator) or target_unionid
        try:
            todo_id = dingtalk_service.create_todo_task_sync(
                operator_union_id=op_unionid,
                executor_union_ids=[target_unionid],
                subject=subject,
                description=description,
                detail_url=detail_url,
                source_id=source_id,
                priority=priority,
            )
            if todo_id:
                record.active_dingtalk_todo_id = todo_id
                record.active_todo_unionid = target_unionid
        except Exception as exc:
            logger.warning(f"[AsmService] 创建钉钉待办失败(不影响主事务): {exc}")

    @staticmethod
    def _resolve_default_after_sales_user(db: Session) -> Optional[User]:
        role = db.query(Role).filter(Role.code == "AFTER_SALES", Role.is_deleted == False).first()
        if role:
            u = (
                db.query(User)
                .join(UserRole, User.id == UserRole.user_id)
                .filter(
                    UserRole.role_id == role.id,
                    User.is_deleted == False,
                    User.is_active == True,
                )
                .order_by(User.id.asc())
                .first()
            )
            if u:
                return u

        u_dept = (
            db.query(User)
            .filter(
                User.is_deleted == False,
                User.is_active == True,
                User.department.ilike("%售后%"),
            )
            .order_by(User.id.asc())
            .first()
        )
        if u_dept:
            return u_dept

        return (
            db.query(User)
            .filter(User.role == "ADMIN", User.is_deleted == False, User.is_active == True)
            .order_by(User.id.asc())
            .first()
        )

    @staticmethod
    def list_service_staff(db: Session) -> List[Dict[str, Any]]:
        """获取售后服务审批/处理候选人员列表（优先排序 AFTER_SALES 角色与售后部门人员）"""
        after_sales_ids = set()
        role = db.query(Role).filter(Role.code == "AFTER_SALES", Role.is_deleted == False).first()
        if role:
            rows = db.query(UserRole.user_id).filter(UserRole.role_id == role.id).all()
            after_sales_ids = {r[0] for r in rows}

        users = (
            db.query(User)
            .filter(User.is_deleted == False, User.is_active == True)
            .order_by(User.id.asc())
            .all()
        )
        result = []
        for u in users:
            dept_name = u.organize.name if u.organize else (u.department or "")
            pos_name = u.position.name if u.position else ""
            is_after_sales = (
                u.id in after_sales_ids
                or "售后" in dept_name
                or "售后" in pos_name
            )
            result.append(
                {
                    "id": u.id,
                    "username": u.username,
                    "name": u.name,
                    "department": dept_name or None,
                    "position_name": pos_name or None,
                    "mobile": u.mobile,
                    "dingtalk_userid": u.dingtalk_userid,
                    "is_after_sales_role": is_after_sales,
                }
            )
        result.sort(key=lambda x: (not x["is_after_sales_role"], x["id"]))
        return result

    # ==================== 1. 发货一键建出厂设备档案 ====================

    @classmethod
    def create_asset_from_shipping(
        cls,
        db: Session,
        shipping_id: int,
        payload: AssetFromShippingCreate,
        current_user: User,
    ) -> EquipmentAsset:
        shipping = (
            db.query(ShippingOrder)
            .filter(ShippingOrder.id == shipping_id, ShippingOrder.is_deleted == False)
            .first()
        )
        if not shipping:
            raise ASMBusinessError(ASMErrorCode.SHIPPING_NOT_FOUND, f"未找到发货单 ID={shipping_id}")

        existing = (
            db.query(EquipmentAsset)
            .filter(
                EquipmentAsset.shipping_order_id == shipping.id,
                EquipmentAsset.is_deleted == False,
            )
            .first()
        )
        if existing:
            raise ASMBusinessError(
                ASMErrorCode.ASSET_ALREADY_CREATED_FROM_SHIPPING,
                f"发货单 [{shipping.shipping_no}] 已关联出厂设备 [{existing.serial_no}]",
            )

        order: Optional[SalesOrder] = None
        if shipping.order_id:
            order = (
                db.query(SalesOrder)
                .filter(SalesOrder.id == shipping.order_id, SalesOrder.is_deleted == False)
                .first()
            )
        project: Optional[Project] = None
        if shipping.project_id:
            project = (
                db.query(Project)
                .filter(Project.id == shipping.project_id, Project.is_deleted == False)
                .first()
            )
        elif shipping.job_no:
            project = (
                db.query(Project)
                .filter(Project.job_no == shipping.job_no, Project.is_deleted == False)
                .first()
            )

        ta: Optional[TechnicalAgreement] = None
        if order and order.technical_agreement_id:
            ta = (
                db.query(TechnicalAgreement)
                .filter(
                    TechnicalAgreement.id == order.technical_agreement_id,
                    TechnicalAgreement.is_deleted == False,
                )
                .first()
            )

        material_id = payload.material_id
        bom_id = payload.bom_id
        asset_name = payload.asset_name

        if not material_id and order and order.lines:
            material_id = order.lines[0].material_id
            bom_id = bom_id or order.lines[0].bom_id
            asset_name = asset_name or order.lines[0].material_name

        if not material_id and project:
            material_id = project.target_material_id
            bom_id = bom_id or project.bom_id
            asset_name = asset_name or project.name

        if not material_id and shipping.job_no:
            mat_match = (
                db.query(Material)
                .filter(Material.code.ilike(f"{shipping.job_no}%"), Material.is_deleted == False)
                .order_by(Material.id.asc())
                .first()
            )
            if mat_match:
                material_id = mat_match.id
                asset_name = asset_name or mat_match.name

        if not material_id:
            fallback_mat = (
                db.query(Material)
                .filter(Material.category == "CP", Material.is_deleted == False)
                .order_by(Material.id.asc())
                .first()
            )
            if fallback_mat:
                material_id = fallback_mat.id
                asset_name = asset_name or fallback_mat.name

        if not material_id:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, "无法自动匹配整机物料，请手工指定 material_id")

        if not bom_id:
            bom = (
                db.query(BOMHeader)
                .filter(BOMHeader.material_id == material_id, BOMHeader.is_deleted == False)
                .order_by(
                    BOMHeader.is_current_effective.desc(),
                    (BOMHeader.bom_type == "MBOM").desc(),
                    BOMHeader.id.desc(),
                )
                .first()
            )
            if not bom:
                bom = (
                    db.query(BOMHeader)
                    .filter(BOMHeader.is_deleted == False)
                    .order_by(BOMHeader.is_current_effective.desc(), BOMHeader.id.desc())
                    .first()
                )
            if bom:
                bom_id = bom.id

        if not bom_id:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, "无法自动匹配出厂 MBOM，请手工指定 bom_id")

        serial_no = (payload.serial_no or "").strip().upper()
        if not serial_no:
            base_sn = f"SN-{shipping.job_no or 'EQUIP'}-{shipping.id:03d}"
            serial_no = base_sn
            suffix = 1
            while (
                db.query(EquipmentAsset)
                .filter(EquipmentAsset.serial_no == serial_no, EquipmentAsset.is_deleted == False)
                .first()
            ):
                suffix += 1
                serial_no = f"{base_sn}-{suffix:02d}"
        else:
            dup = (
                db.query(EquipmentAsset)
                .filter(EquipmentAsset.serial_no == serial_no, EquipmentAsset.is_deleted == False)
                .first()
            )
            if dup:
                raise ASMBusinessError(ASMErrorCode.COMMON_ERROR, f"出厂序列号 [{serial_no}] 已存在")

        ship_date = shipping.ship_date or date.today()
        warranty_months = ta.warranty_period_months if ta and ta.warranty_period_months else 12
        warranty_ship_cap = warranty_months + 6
        w_start, w_end, w_status = calculate_dual_warranty(
            ship_date=ship_date,
            sat_pass_date=None,
            warranty_months=warranty_months,
            ship_cap_months=warranty_ship_cap,
        )

        import uuid

        asset = EquipmentAsset(
            serial_no=serial_no,
            asset_name=(asset_name or f"{shipping.job_no} 成套压力检测设备").strip(),
            material_id=material_id,
            bom_id=bom_id,
            customer_id=order.customer_id if order else (project.customer_id if project else None),
            customer_name=shipping.customer_name,
            job_no=shipping.job_no,
            sales_order_id=order.id if order else shipping.order_id,
            shipping_order_id=shipping.id,
            technical_agreement_id=ta.id if ta else None,
            install_address=payload.install_address or shipping.shipping_address,
            manufacture_date=payload.manufacture_date or ship_date,
            ship_date=ship_date,
            warranty_months=warranty_months,
            warranty_ship_cap_months=warranty_ship_cap,
            warranty_start_date=w_start,
            warranty_end_date=w_end,
            warranty_status=w_status,
            running_hours=0.0,
            qr_token=uuid.uuid4().hex,
            status="RUNNING",
            contact_person=payload.contact_person or shipping.contact_person,
            contact_phone=payload.contact_phone or shipping.contact_phone,
            control_mode=payload.control_mode or "PYTHON_DESKTOP",
            control_os=payload.control_os or "WINDOWS",
            local_db_type=payload.local_db_type or "MYSQL",
            notes=payload.notes or f"由发货单 {shipping.shipping_no} 自动建档",
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(asset)
        db.commit()
        db.refresh(asset)
        return asset

    # ==================== 2. 现场安装调试与终验收 (SAT) ====================

    @classmethod
    def list_installations(
        cls,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[AsmInstallation], int]:
        q = db.query(AsmInstallation).filter(AsmInstallation.is_deleted == False)
        if status:
            q = q.filter(AsmInstallation.status == status)
        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            q = q.filter(
                or_(
                    AsmInstallation.sat_no.ilike(kw),
                    AsmInstallation.job_no.ilike(kw),
                    AsmInstallation.customer_name.ilike(kw),
                )
            )
        total = q.count()
        items = q.order_by(AsmInstallation.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    @classmethod
    def get_installation(cls, db: Session, inst_id: int) -> AsmInstallation:
        obj = (
            db.query(AsmInstallation)
            .filter(AsmInstallation.id == inst_id, AsmInstallation.is_deleted == False)
            .first()
        )
        if not obj:
            raise ASMBusinessError(ASMErrorCode.SAT_NOT_FOUND, f"未找到现场终验收单 ID={inst_id}")
        return obj

    @classmethod
    def create_installation(
        cls, db: Session, payload: AsmInstallationCreate, current_user: User
    ) -> AsmInstallation:
        asset = (
            db.query(EquipmentAsset)
            .filter(EquipmentAsset.id == payload.asset_id, EquipmentAsset.is_deleted == False)
            .first()
        )
        if not asset:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, f"出厂设备档案 ID={payload.asset_id} 不存在")

        engineer = (
            db.query(User).filter(User.id == payload.engineer_id, User.is_deleted == False).first()
            if payload.engineer_id
            else current_user
        )
        approver = (
            db.query(User).filter(User.id == payload.approver_id, User.is_deleted == False).first()
            if payload.approver_id
            else cls._resolve_default_after_sales_user(db)
        )

        default_items = payload.commissioning_items or [
            {"item_name": "现场供电/进水/气源安全核查", "standard": "电压稳压/洁净水无杂质", "actual": "待检", "result": "PENDING"},
            {"item_name": "空载试车与电机转向核验", "standard": "转向正确/无异响温升正常", "actual": "待检", "result": "PENDING"},
            {"item_name": "额定压力保压试运行与泄漏检查", "standard": "保压压降<=0.5MPa/无渗漏", "actual": "待检", "result": "PENDING"},
            {"item_name": "超压联锁与急停安全保护验证", "standard": "触动急停瞬时卸压停机", "actual": "待检", "result": "PENDING"},
        ]

        sat_no = cls._next_yymm_code(db, AsmInstallation, AsmInstallation.sat_no, "SAT")
        obj = AsmInstallation(
            sat_no=sat_no,
            asset_id=asset.id,
            shipping_order_id=payload.shipping_order_id or asset.shipping_order_id,
            job_no=asset.job_no,
            customer_id=asset.customer_id,
            customer_name=asset.customer_name or "未知客户",
            engineer_id=engineer.id if engineer else None,
            engineer_name=engineer.name if engineer else None,
            engineer_dingtalk_userid=engineer.dingtalk_userid if engineer else None,
            approver_id=approver.id if approver else None,
            approver_name=approver.name if approver else None,
            approver_dingtalk_userid=approver.dingtalk_userid if approver else None,
            arrival_date=payload.arrival_date,
            install_start_date=payload.install_start_date or date.today(),
            site_conditions=payload.site_conditions or {},
            commissioning_items=default_items,
            pressure_retest_data=payload.pressure_retest_data or {},
            training_completed=payload.training_completed,
            trainee_names=payload.trainee_names,
            status="IN_PROGRESS",
            notes=payload.notes,
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def update_installation(
        cls, db: Session, inst_id: int, payload: AsmInstallationUpdate, current_user: User
    ) -> AsmInstallation:
        obj = cls.get_installation(db, inst_id)
        if obj.status == "PASSED":
            raise ASMBusinessError(ASMErrorCode.SAT_ALREADY_PASSED, "该现场终验收单已核准通过，不能再修改")
        data = payload.model_dump(exclude_unset=True)
        if "engineer_id" in data and data["engineer_id"]:
            eng = db.query(User).filter(User.id == data["engineer_id"], User.is_deleted == False).first()
            if eng:
                obj.engineer_name = eng.name
                obj.engineer_dingtalk_userid = eng.dingtalk_userid
        if "approver_id" in data and data["approver_id"]:
            ap = db.query(User).filter(User.id == data["approver_id"], User.is_deleted == False).first()
            if ap:
                obj.approver_name = ap.name
                obj.approver_dingtalk_userid = ap.dingtalk_userid
        for k, v in data.items():
            setattr(obj, k, v)
        obj.updated_by = current_user.username
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def submit_installation(
        cls, db: Session, inst_id: int, approver_id: Optional[int], current_user: User
    ) -> AsmInstallation:
        """提交现场终验收审核，向指定售后服务人员派发钉钉官方待办"""
        obj = cls.get_installation(db, inst_id)
        if obj.status == "PASSED":
            raise ASMBusinessError(ASMErrorCode.SAT_ALREADY_PASSED, "终验收单已通过，无需重复提交")

        target_user: Optional[User] = None
        if approver_id:
            target_user = db.query(User).filter(User.id == approver_id, User.is_deleted == False).first()
            if not target_user:
                raise ASMBusinessError(ASMErrorCode.TICKET_APPROVER_NOT_FOUND, "指定的售后审批人不存在")
        elif obj.approver_id:
            target_user = db.query(User).filter(User.id == obj.approver_id, User.is_deleted == False).first()
        if not target_user:
            target_user = cls._resolve_default_after_sales_user(db)

        if target_user:
            obj.approver_id = target_user.id
            obj.approver_name = target_user.name
            obj.approver_dingtalk_userid = target_user.dingtalk_userid

        obj.status = "PENDING_CONFIRM"
        obj.updated_by = current_user.username

        cls._dispatch_dingtalk_todo(
            db,
            obj,
            operator=current_user,
            target_user=target_user,
            subject=f"【SAT现场终验收审批】{obj.sat_no} · {obj.customer_name}",
            description=f"设备 {obj.asset.serial_no if obj.asset else obj.asset_id} 已完成现场安装试车，请售后服务审核并锁定质保期。",
            detail_url=f"/asm/installations?sat_id={obj.id}",
            source_id=f"ASM_SAT_{obj.id}",
        )
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def pass_installation(
        cls, db: Session, inst_id: int, payload: AsmInstallationPassRequest, current_user: User
    ) -> AsmInstallation:
        """终验收合格通过：消项钉钉待办 + 锁定双限质保日期 min(SAT+12M, 发货+18M)"""
        obj = cls.get_installation(db, inst_id)
        if obj.status == "PASSED":
            raise ASMBusinessError(ASMErrorCode.SAT_ALREADY_PASSED, "该现场终验收单已核准通过")

        if payload.approver_id:
            ap = db.query(User).filter(User.id == payload.approver_id, User.is_deleted == False).first()
            if ap:
                obj.approver_id = ap.id
                obj.approver_name = ap.name
                obj.approver_dingtalk_userid = ap.dingtalk_userid

        pass_date = payload.sat_pass_date or date.today()
        obj.sat_pass_date = pass_date
        if payload.pressure_retest_data is not None:
            obj.pressure_retest_data = payload.pressure_retest_data
        if payload.training_completed is not None:
            obj.training_completed = payload.training_completed
        if payload.trainee_names is not None:
            obj.trainee_names = payload.trainee_names
        if payload.customer_sign_image is not None:
            obj.customer_sign_image = payload.customer_sign_image
        if payload.acceptance_report_files is not None:
            obj.acceptance_report_files = payload.acceptance_report_files
        if payload.notes is not None:
            obj.notes = payload.notes

        obj.status = "PASSED"
        obj.updated_by = current_user.username
        cls._close_active_todo(obj)

        asset = obj.asset
        if asset:
            ship_ref = asset.ship_date or asset.manufacture_date
            w_start, w_end, w_status = calculate_dual_warranty(
                ship_date=ship_ref,
                sat_pass_date=pass_date,
                warranty_months=asset.warranty_months or 12,
                ship_cap_months=asset.warranty_ship_cap_months or 18,
            )
            asset.commissioning_date = pass_date
            asset.warranty_start_date = w_start
            asset.warranty_end_date = w_end
            asset.warranty_status = w_status
            asset.status = "RUNNING"
            asset.updated_by = current_user.username

            try:
                dingtalk_service.send_work_notice_sync(
                    user_ids=[u for u in [obj.engineer_dingtalk_userid, obj.approver_dingtalk_userid] if u] or ["sales_dept"],
                    title=f"【SAT终验收完成】{obj.sat_no} ({asset.serial_no}) 质保已锁定",
                    text=f"客户 {obj.customer_name} 终验收合格日: {pass_date}，双限质保截止: {w_end} ({w_status})，请跟进验收款项与服务交接。",
                    single_url=f"/asm/installations?sat_id={obj.id}",
                )
            except Exception as exc:
                logger.warning(f"[AsmService] 推送 SAT 完成钉钉通知异常: {exc}")

        db.commit()
        db.refresh(obj)
        return obj

    # ==================== 3. 售后报修与服务工单 (SR-YYMM-NNN) ====================

    @classmethod
    def list_tickets(
        cls,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        fault_category: Optional[str] = None,
        assignee_id: Optional[int] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[AsmTicket], int]:
        q = db.query(AsmTicket).filter(AsmTicket.is_deleted == False)
        if status:
            q = q.filter(AsmTicket.status == status)
        if fault_category:
            q = q.filter(AsmTicket.fault_category == fault_category)
        if assignee_id:
            q = q.filter(AsmTicket.assignee_id == assignee_id)
        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            q = q.filter(
                or_(
                    AsmTicket.ticket_no.ilike(kw),
                    AsmTicket.serial_no.ilike(kw),
                    AsmTicket.job_no.ilike(kw),
                    AsmTicket.customer_name.ilike(kw),
                    AsmTicket.fault_desc.ilike(kw),
                )
            )
        total = q.count()
        items = q.order_by(AsmTicket.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    @classmethod
    def get_ticket(cls, db: Session, ticket_id: int) -> AsmTicket:
        obj = (
            db.query(AsmTicket)
            .filter(AsmTicket.id == ticket_id, AsmTicket.is_deleted == False)
            .first()
        )
        if not obj:
            raise ASMBusinessError(ASMErrorCode.TICKET_NOT_FOUND, f"未找到售后工单 ID={ticket_id}")
        return obj

    @classmethod
    def create_ticket(
        cls, db: Session, payload: AsmTicketCreate, current_user: User
    ) -> AsmTicket:
        asset = (
            db.query(EquipmentAsset)
            .filter(EquipmentAsset.id == payload.asset_id, EquipmentAsset.is_deleted == False)
            .first()
        )
        if not asset:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, f"出厂设备档案 ID={payload.asset_id} 不存在")

        # 实时刷新一次双限质保状态以做精准判定
        _, _, live_w_status = calculate_dual_warranty(
            ship_date=asset.ship_date or asset.manufacture_date,
            sat_pass_date=asset.commissioning_date,
            warranty_months=asset.warranty_months or 12,
            ship_cap_months=asset.warranty_ship_cap_months or 18,
        )
        if live_w_status in ("IN_WARRANTY", "EXPIRING_SOON", "PRE_ACTIVATED"):
            w_judgement = "IN_WARRANTY"
            default_liability = "MANUFACTURER_WARRANTY"
        else:
            w_judgement = "OUT_OF_WARRANTY"
            default_liability = "OUT_OF_WARRANTY"

        now = datetime.now()
        sla_resp_hours = 2 if payload.urgency_level in ("URGENT", "CRITICAL_STOP") else 4
        sla_resolve_hours = 24 if payload.urgency_level == "CRITICAL_STOP" else 48

        assignee = None
        if payload.assignee_id:
            assignee = db.query(User).filter(User.id == payload.assignee_id, User.is_deleted == False).first()
            if not assignee:
                raise ASMBusinessError(ASMErrorCode.TICKET_APPROVER_NOT_FOUND, "指定的售后处理人员不存在")

        liab_approver = None
        if payload.liability_approver_id:
            liab_approver = db.query(User).filter(User.id == payload.liability_approver_id, User.is_deleted == False).first()
        else:
            liab_approver = cls._resolve_default_after_sales_user(db)

        ticket_no = cls._next_yymm_code(db, AsmTicket, AsmTicket.ticket_no, "SR")
        ticket = AsmTicket(
            ticket_no=ticket_no,
            asset_id=asset.id,
            serial_no=asset.serial_no,
            job_no=asset.job_no,
            customer_id=asset.customer_id,
            customer_name=asset.customer_name,
            source_channel=payload.source_channel,
            reporter_name=payload.reporter_name.strip(),
            reporter_phone=payload.reporter_phone,
            fault_category=payload.fault_category,
            fault_sub_type=payload.fault_sub_type,
            fault_desc=payload.fault_desc.strip(),
            fault_attachments=payload.fault_attachments or [],
            running_hours_at_report=payload.running_hours_at_report if payload.running_hours_at_report is not None else asset.running_hours,
            urgency_level=payload.urgency_level,
            warranty_judgement=w_judgement,
            liability_type=default_liability,
            liability_approver_id=liab_approver.id if liab_approver else None,
            liability_approver_name=liab_approver.name if liab_approver else None,
            service_mode=payload.service_mode,
            receiver_id=current_user.id,
            receiver_name=current_user.name,
            assignee_id=assignee.id if assignee else None,
            assignee_name=assignee.name if assignee else None,
            assignee_dingtalk_userid=assignee.dingtalk_userid if assignee else None,
            sla_response_deadline=now + timedelta(hours=sla_resp_hours),
            sla_resolve_deadline=now + timedelta(hours=sla_resolve_hours),
            responded_at=now if assignee else None,
            status="DISPATCHED" if assignee else "NEW",
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(ticket)
        db.flush()

        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="CREATE",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"新建售后工单 [{ticket_no}]，质保状态={w_judgement}，故障域={payload.fault_category}",
                created_by=current_user.username,
            )
        )

        if assignee:
            cls._dispatch_dingtalk_todo(
                db,
                ticket,
                operator=current_user,
                target_user=assignee,
                subject=f"【售后派工】{ticket.ticket_no} · {ticket.serial_no}",
                description=f"客户: {ticket.customer_name or '-'} | 故障: {ticket.fault_desc[:100]}",
                detail_url=f"/asm/tickets?ticket_id={ticket.id}",
                source_id=f"ASM_TICKET_{ticket.id}",
                priority=30 if ticket.urgency_level in ("URGENT", "CRITICAL_STOP") else 20,
            )

        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def dispatch_ticket(
        cls,
        db: Session,
        ticket_id: int,
        payload: AsmTicketDispatchRequest,
        current_user: User,
    ) -> AsmTicket:
        ticket = cls.get_ticket(db, ticket_id)
        if ticket.status in ("CLOSED", "CANCELLED"):
            raise ASMBusinessError(ASMErrorCode.TICKET_INVALID_TRANSITION, "已关闭或取消的工单不能派工")

        assignee = (
            db.query(User)
            .filter(User.id == payload.assignee_id, User.is_deleted == False, User.is_active == True)
            .first()
        )
        if not assignee:
            raise ASMBusinessError(ASMErrorCode.TICKET_APPROVER_NOT_FOUND, f"指定的售后服务人员 ID={payload.assignee_id} 不存在")

        ticket.assignee_id = assignee.id
        ticket.assignee_name = assignee.name
        ticket.assignee_dingtalk_userid = assignee.dingtalk_userid
        if payload.service_mode:
            ticket.service_mode = payload.service_mode
        if payload.urgency_level:
            ticket.urgency_level = payload.urgency_level
        if not ticket.responded_at:
            ticket.responded_at = datetime.now()
        ticket.status = "DISPATCHED"
        ticket.updated_by = current_user.username

        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="DISPATCH",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"指派售后服务工程师 [{assignee.name}] 处理" + (f"：{payload.notes}" if payload.notes else ""),
                created_by=current_user.username,
            )
        )

        cls._dispatch_dingtalk_todo(
            db,
            ticket,
            operator=current_user,
            target_user=assignee,
            subject=f"【售后派工】{ticket.ticket_no} · {ticket.serial_no}",
            description=f"客户: {ticket.customer_name or '-'} | 服务方式: {ticket.service_mode} | 故障: {ticket.fault_desc[:100]}",
            detail_url=f"/asm/tickets?ticket_id={ticket.id}",
            source_id=f"ASM_TICKET_{ticket.id}",
            priority=30 if ticket.urgency_level in ("URGENT", "CRITICAL_STOP") else 20,
        )

        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def add_ticket_log(
        cls, db: Session, ticket_id: int, payload: AsmTicketLogCreate, current_user: User
    ) -> AsmTicket:
        ticket = cls.get_ticket(db, ticket_id)
        if ticket.status in ("CLOSED", "CANCELLED"):
            raise ASMBusinessError(ASMErrorCode.TICKET_INVALID_TRANSITION, "已关闭工单不可再追加处理轨迹")

        if ticket.status in ("NEW", "TRIAGING", "DISPATCHED"):
            ticket.status = "IN_SERVICE"
        ticket.updated_by = current_user.username

        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type=payload.action_type,
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=payload.content,
                location_text=payload.location_text,
                work_hours=payload.work_hours,
                attachments=payload.attachments or [],
                created_by=current_user.username,
            )
        )
        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def upload_site_retest(
        cls, db: Session, ticket_id: int, payload: AsmTicketRetestRequest, current_user: User
    ) -> AsmTicket:
        ticket = cls.get_ticket(db, ticket_id)
        if ticket.status in ("CLOSED", "CANCELLED"):
            raise ASMBusinessError(ASMErrorCode.TICKET_INVALID_TRANSITION, "已关闭工单不可更新复测曲线")

        is_pass = (payload.actual_max_pressure >= payload.target_pressure_mpa * 0.99) and (
            payload.actual_drop_mpa <= payload.allow_drop_mpa
        )
        final_result = payload.result or ("PASS" if is_pass else "FAIL")
        retest_data = {
            "target_pressure_mpa": payload.target_pressure_mpa,
            "actual_max_pressure": payload.actual_max_pressure,
            "hold_time_seconds": payload.hold_time_seconds,
            "allow_drop_mpa": payload.allow_drop_mpa,
            "actual_drop_mpa": payload.actual_drop_mpa,
            "result": final_result,
            "curve_data": payload.curve_data or [],
            "tested_by": current_user.name,
            "tested_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "notes": payload.notes,
        }
        ticket.site_retest_pressure_data = retest_data
        if final_result == "PASS":
            ticket.status = "PENDING_VERIFY"
            ticket.resolved_at = datetime.now()
        else:
            ticket.status = "IN_SERVICE"
        ticket.updated_by = current_user.username

        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="RETEST_UPLOAD",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"录入现场复测打压记录：目标 {payload.target_pressure_mpa}MPa，最高 {payload.actual_max_pressure}MPa，压降 {payload.actual_drop_mpa}MPa，结论={final_result}",
                created_by=current_user.username,
            )
        )
        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def update_liability(
        cls, db: Session, ticket_id: int, payload: AsmTicketLiabilityRequest, current_user: User
    ) -> AsmTicket:
        """超期或客户原因定责，支持指定售后服务审批人并派发钉钉待办"""
        ticket = cls.get_ticket(db, ticket_id)
        ticket.liability_type = payload.liability_type
        if payload.paid_job_no:
            ticket.paid_job_no = payload.paid_job_no.strip().upper()

        approver = None
        if payload.liability_approver_id:
            approver = (
                db.query(User)
                .filter(User.id == payload.liability_approver_id, User.is_deleted == False)
                .first()
            )
            if not approver:
                raise ASMBusinessError(ASMErrorCode.TICKET_APPROVER_NOT_FOUND, "指定的售后服务定责审批人不存在")
        elif ticket.liability_approver_id:
            approver = db.query(User).filter(User.id == ticket.liability_approver_id).first()
        if not approver:
            approver = cls._resolve_default_after_sales_user(db)

        if approver:
            ticket.liability_approver_id = approver.id
            ticket.liability_approver_name = approver.name

        ticket.updated_by = current_user.username
        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="LIABILITY_CHANGE",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"更新售后定责为 [{payload.liability_type}]，指定售后审批人: {approver.name if approver else '-'}"
                + (f"，备注: {payload.notes}" if payload.notes else ""),
                created_by=current_user.username,
            )
        )

        if payload.liability_type in ("CUSTOMER_MISUSE", "OUT_OF_WARRANTY") and approver:
            cls._dispatch_dingtalk_todo(
                db,
                ticket,
                operator=current_user,
                target_user=approver,
                subject=f"【售后定责复核】{ticket.ticket_no} ({payload.liability_type})",
                description=f"设备 {ticket.serial_no} 判定为 {payload.liability_type}，关联 P 号: {ticket.paid_job_no or '待定'}，请售后服务人员核准。",
                detail_url=f"/asm/tickets?ticket_id={ticket.id}",
                source_id=f"ASM_TICKET_LIAB_{ticket.id}",
            )

        db.commit()
        db.refresh(ticket)
        return ticket

    @classmethod
    def create_linked_vehicle_apply(
        cls,
        db: Session,
        ticket_id: int,
        payload: AsmTicketVehicleRequest,
        current_user: User,
    ) -> Tuple[AsmTicket, VehicleApply]:
        ticket = cls.get_ticket(db, ticket_id)
        v_payload = VehicleApplyCreate(
            applicant_id=ticket.assignee_id or current_user.id,
            applicant_name=ticket.assignee_name or current_user.name,
            passenger_count=payload.passenger_count,
            companions=payload.companions,
            apply_reason="维修调试",
            trip_type=payload.trip_type,
            requested_car_type=payload.requested_car_type,
            planned_start_time=payload.planned_start_time,
            planned_return_time=payload.planned_return_time,
            destination_region=payload.destination_region,
            detailed_address=payload.detailed_address,
            job_no=ticket.job_no,
            related_doc_no=ticket.ticket_no,
            urgency_level=payload.urgency_level,
            save_as_draft=False,
        )
        apply = vehicle_service.create_apply(db, v_payload, current_user)
        ticket.vehicle_apply_id = apply.id
        ticket.updated_by = current_user.username
        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="VEHICLE_LINK",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"联动发起“维修调试”派车单 [{apply.apply_no}]，目的地: {payload.detailed_address}",
                created_by=current_user.username,
            )
        )
        db.commit()
        db.refresh(ticket)
        return ticket, apply

    @classmethod
    def close_ticket(
        cls, db: Session, ticket_id: int, payload: AsmTicketCloseRequest, current_user: User
    ) -> AsmTicket:
        ticket = cls.get_ticket(db, ticket_id)
        if ticket.status == "CLOSED":
            raise ASMBusinessError(ASMErrorCode.TICKET_INVALID_TRANSITION, "工单已关闭，无需重复关闭")

        now = datetime.now()
        ticket.root_cause = payload.root_cause
        ticket.solution_summary = payload.solution_summary
        ticket.satisfaction_score = payload.satisfaction_score
        ticket.satisfaction_comment = payload.satisfaction_comment
        if not ticket.resolved_at:
            ticket.resolved_at = now
        ticket.closed_at = now
        ticket.status = "CLOSED"
        ticket.updated_by = current_user.username

        cls._close_active_todo(ticket)

        db.add(
            AsmTicketLog(
                ticket_id=ticket.id,
                action_type="CLOSE",
                operator_id=current_user.id,
                operator_name=current_user.name,
                content=f"工单结案关闭。根因: {payload.root_cause}；方案: {payload.solution_summary}",
                created_by=current_user.username,
            )
        )
        db.commit()
        db.refresh(ticket)
        return ticket

    # ==================== 4. 上下文穿透（出厂数字出生证明） ====================

    @classmethod
    def get_ticket_context(cls, db: Session, ticket_id: int) -> Dict[str, Any]:
        ticket = cls.get_ticket(db, ticket_id)
        asset = ticket.asset
        if not asset:
            raise ASMBusinessError(ASMErrorCode.ASSET_NOT_FOUND, "工单关联设备档案不存在")

        # 1. 易损件雷达
        health_data: Dict[str, Any] = {}
        try:
            health_data = EquipmentAssetService.get_health_analysis(db, asset.id).model_dump()
        except Exception as exc:
            logger.warning(f"[AsmService] 获取设备健康雷达异常: {exc}")

        # 2. 出厂 MBOM 明细及伴生 3D GLB / 2D PDF 预览地址
        bom_parts: List[Dict[str, Any]] = []
        if asset.bom_id:
            items = (
                db.query(BOMItem)
                .filter(BOMItem.bom_id == asset.bom_id, BOMItem.is_deleted == False)
                .all()
            )
            for item in items:
                mat = item.child_material
                if not mat:
                    continue
                companion_3d_url = None
                preview_url = mat.drawing_url
                if mat.current_revision and mat.current_revision.doc_revision:
                    companion_3d_url = mat.current_revision.doc_revision.companion_3d_url
                    preview_url = mat.current_revision.doc_revision.preview_url or preview_url
                if not companion_3d_url:
                    idoc = (
                        db.query(ItemDocument)
                        .filter(ItemDocument.item_id == mat.id, ItemDocument.is_deleted == False)
                        .order_by(ItemDocument.id.desc())
                        .first()
                    )
                    if idoc and idoc.doc_revision:
                        companion_3d_url = idoc.doc_revision.companion_3d_url
                        preview_url = preview_url or idoc.doc_revision.preview_url
                bom_parts.append(
                    {
                        "material_id": mat.id,
                        "code": mat.code,
                        "name": mat.name,
                        "spec": mat.spec,
                        "category": mat.category,
                        "quantity": item.quantity,
                        "unit": item.unit or mat.unit,
                        "is_wear_part": bool(item.is_wear_part or mat.is_wear_part),
                        "companion_3d_url": companion_3d_url,
                        "preview_url": preview_url,
                    }
                )

        # 3. 整机装配谱系 (AsBuiltGenealogy)
        genealogy_q = db.query(AsBuiltGenealogy).filter(AsBuiltGenealogy.is_deleted == False)
        if asset.job_no:
            genealogy_q = genealogy_q.outerjoin(Traveler, AsBuiltGenealogy.traveler_id == Traveler.id).filter(
                or_(
                    AsBuiltGenealogy.parent_serial_no == asset.serial_no,
                    Traveler.job_no == asset.job_no,
                )
            )
        else:
            genealogy_q = genealogy_q.filter(AsBuiltGenealogy.parent_serial_no == asset.serial_no)
        genealogy_rows = genealogy_q.order_by(AsBuiltGenealogy.id.asc()).limit(50).all()
        genealogy = [
            {
                "component_code": g.component_code,
                "component_name": g.component_name,
                "component_spec": g.component_spec,
                "lot_no": g.lot_no,
                "component_serial_no": g.component_serial_no,
                "operator_name": g.operator_name,
                "assembly_time": g.assembly_time.strftime("%Y-%m-%d %H:%M:%S") if g.assembly_time else None,
            }
            for g in genealogy_rows
        ]

        # 4. 出厂 PLC 打压基线曲线 (PressureTestRecord)
        pt_q = db.query(PressureTestRecord).filter(PressureTestRecord.is_deleted == False)
        if asset.job_no:
            pt_q = pt_q.filter(
                or_(PressureTestRecord.sn_code == asset.serial_no, PressureTestRecord.job_no == asset.job_no)
            )
        else:
            pt_q = pt_q.filter(PressureTestRecord.sn_code == asset.serial_no)
        pt_rows = pt_q.order_by(PressureTestRecord.id.desc()).limit(10).all()
        factory_pressure_tests = [
            {
                "id": p.id,
                "cert_no": p.cert_no,
                "test_type": p.test_type,
                "target_pressure_mpa": p.target_pressure_mpa,
                "actual_max_pressure": p.actual_max_pressure,
                "hold_time_seconds": p.hold_time_seconds,
                "actual_drop_mpa": p.actual_drop_mpa,
                "result": p.result,
                "test_time": p.test_time.strftime("%Y-%m-%d %H:%M:%S") if p.test_time else None,
                "curve_data": p.curve_data or [],
            }
            for p in pt_rows
        ]

        # 5. 技术协议与原设计师
        ta_info = None
        if asset.technical_agreement_id:
            ta = db.query(TechnicalAgreement).filter(TechnicalAgreement.id == asset.technical_agreement_id).first()
            if ta:
                ta_info = {
                    "agreement_no": ta.agreement_no,
                    "warranty_period_months": ta.warranty_period_months,
                    "service_commitment": ta.service_commitment,
                    "acceptance_criteria": ta.acceptance_criteria,
                    "technical_params": ta.technical_params or {},
                }

        design_owners = {}
        if asset.sales_order_id:
            so = db.query(SalesOrder).filter(SalesOrder.id == asset.sales_order_id).first()
            if so:
                design_owners = {
                    "order_no": so.order_no,
                    "salesperson_name": so.salesperson_name,
                    "mech_designer_name": so.mech_designer_name,
                    "auto_designer_name": so.auto_designer_name,
                }

        # 6. 最近 10 条遥测报警 / 离线诊断包事件
        tele_rows = (
            db.query(AsmDeviceTelemetryEvent)
            .filter(
                AsmDeviceTelemetryEvent.asset_id == asset.id,
                AsmDeviceTelemetryEvent.is_deleted == False,
            )
            .order_by(AsmDeviceTelemetryEvent.id.desc())
            .limit(10)
            .all()
        )
        recent_events = [
            {
                "id": e.id,
                "ingest_channel": e.ingest_channel,
                "event_type": e.event_type,
                "severity": e.severity,
                "alarm_code": e.alarm_code,
                "alarm_message": e.alarm_message,
                "occurred_at": e.occurred_at.strftime("%Y-%m-%d %H:%M:%S") if e.occurred_at else None,
                "running_hours_snapshot": e.running_hours_snapshot,
                "payload_json": e.payload_json or {},
            }
            for e in tele_rows
        ]

        return {
            "asset": {
                "id": asset.id,
                "serial_no": asset.serial_no,
                "asset_name": asset.asset_name,
                "job_no": asset.job_no,
                "customer_name": asset.customer_name,
                "install_address": asset.install_address,
                "ship_date": str(asset.ship_date) if asset.ship_date else None,
                "commissioning_date": str(asset.commissioning_date) if asset.commissioning_date else None,
                "warranty_months": asset.warranty_months,
                "warranty_ship_cap_months": asset.warranty_ship_cap_months,
                "warranty_start_date": str(asset.warranty_start_date) if asset.warranty_start_date else None,
                "warranty_end_date": str(asset.warranty_end_date) if asset.warranty_end_date else None,
                "warranty_status": asset.warranty_status,
                "running_hours": asset.running_hours,
                "online_status": asset.online_status,
                "control_os": asset.control_os,
                "local_db_type": asset.local_db_type,
                "control_sw_version": asset.control_sw_version,
                "last_telemetry_snapshot": asset.last_telemetry_snapshot,
            },
            "health_analysis": health_data,
            "bom_parts": bom_parts,
            "genealogy": genealogy,
            "factory_pressure_tests": factory_pressure_tests,
            "technical_agreement": ta_info,
            "design_owners": design_owners,
            "recent_telemetry_events": recent_events,
        }

    # ==================== 5. 驾驶舱统计汇总 ====================

    @classmethod
    def get_dashboard_summary(cls, db: Session) -> Dict[str, Any]:
        total_assets = db.query(func.count(EquipmentAsset.id)).filter(EquipmentAsset.is_deleted == False).scalar() or 0
        online_devices = (
            db.query(func.count(EquipmentAsset.id))
            .filter(
                EquipmentAsset.is_deleted == False,
                EquipmentAsset.remote_enabled == True,
                EquipmentAsset.online_status == "ONLINE",
            )
            .scalar()
            or 0
        )
        remote_enabled_count = (
            db.query(func.count(EquipmentAsset.id))
            .filter(EquipmentAsset.is_deleted == False, EquipmentAsset.remote_enabled == True)
            .scalar()
            or 0
        )
        open_tickets = (
            db.query(func.count(AsmTicket.id))
            .filter(AsmTicket.is_deleted == False, AsmTicket.status.notin_(["CLOSED", "CANCELLED"]))
            .scalar()
            or 0
        )
        pending_sat = (
            db.query(func.count(AsmInstallation.id))
            .filter(AsmInstallation.is_deleted == False, AsmInstallation.status != "PASSED")
            .scalar()
            or 0
        )
        high_alarms = (
            db.query(func.count(AsmDeviceTelemetryEvent.id))
            .filter(
                AsmDeviceTelemetryEvent.is_deleted == False,
                AsmDeviceTelemetryEvent.severity.in_(["HIGH", "CRITICAL"]),
                AsmDeviceTelemetryEvent.linked_ticket_id.is_(None),
            )
            .scalar()
            or 0
        )

        # 质保状态分布
        warranty_rows = (
            db.query(EquipmentAsset.warranty_status, func.count(EquipmentAsset.id))
            .filter(EquipmentAsset.is_deleted == False)
            .group_by(EquipmentAsset.warranty_status)
            .all()
        )
        warranty_dist = {k or "PRE_ACTIVATED": int(v) for k, v in warranty_rows}

        # 故障分类分布
        fault_rows = (
            db.query(AsmTicket.fault_category, func.count(AsmTicket.id))
            .filter(AsmTicket.is_deleted == False)
            .group_by(AsmTicket.fault_category)
            .all()
        )
        fault_dist = [{"category": k, "count": int(v)} for k, v in fault_rows]

        recent_alarms = (
            db.query(AsmDeviceTelemetryEvent)
            .filter(AsmDeviceTelemetryEvent.is_deleted == False)
            .order_by(AsmDeviceTelemetryEvent.id.desc())
            .limit(8)
            .all()
        )

        return {
            "total_assets": total_assets,
            "remote_enabled_count": remote_enabled_count,
            "online_devices": online_devices,
            "open_tickets": open_tickets,
            "pending_sat": pending_sat,
            "unlinked_high_alarms": high_alarms,
            "warranty_distribution": warranty_dist,
            "fault_distribution": fault_dist,
            "recent_events": [
                {
                    "id": e.id,
                    "serial_no": e.serial_no,
                    "ingest_channel": e.ingest_channel,
                    "event_type": e.event_type,
                    "severity": e.severity,
                    "alarm_code": e.alarm_code,
                    "alarm_message": e.alarm_message,
                    "occurred_at": e.occurred_at.strftime("%Y-%m-%d %H:%M:%S") if e.occurred_at else None,
                    "linked_ticket_id": e.linked_ticket_id,
                }
                for e in recent_alarms
            ],
        }
