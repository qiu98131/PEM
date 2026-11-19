import csv
import io
import logging
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from app.core.exceptions import ERPException
from app.models.organize import Organize
from app.models.user import User
from app.models.vehicle import Vehicle, VehicleApply
from app.schemas.vehicle import (
    DeptApproveRequest,
    GuardCheckRequest,
    LogisticsDispatchRequest,
    PartyOfficeApproveRequest,
    SpecialExplainRequest,
    VehicleApplyCreate,
    VehicleApplyImportItem,
    VehicleApplyUpdate,
    VehicleCreate,
    VehicleUpdate,
)
from app.services.dingtalk_service import dingtalk_service
from app.services.message_service import message_service

logger = logging.getLogger(__name__)

# 默认车辆档案种子（公司现有 3 辆货车 + 3 辆小车）
DEFAULT_VEHICLES = [
    {
        "vehicle_code": "VEH-TRUCK-01",
        "vehicle_name": "货车(5吨)",
        "vehicle_category": "TRUCK",
        "vehicle_type_label": "货车(5吨)",
        "capacity_spec": "核载 5 吨厢式/栏板货车",
        "default_driver_name": "张书涛",
        "exempt_guard_explain": False,
        "notes": "用于常规物料采购、外协件送取与中型设备配送",
    },
    {
        "vehicle_code": "VEH-TRUCK-02",
        "vehicle_name": "货车(10吨)",
        "vehicle_category": "TRUCK",
        "vehicle_type_label": "货车(10吨)",
        "capacity_spec": "核载 10 吨重型货车",
        "default_driver_name": "黄勇",
        "exempt_guard_explain": False,
        "notes": "用于大型成套打压装备出厂专车交付与重型毛坯运输",
    },
    {
        "vehicle_code": "VEH-TRUCK-03",
        "vehicle_name": "微货",
        "vehicle_category": "TRUCK",
        "vehicle_type_label": "微货",
        "capacity_spec": "核载 1.5 吨微型货车",
        "default_driver_name": "张书涛",
        "exempt_guard_explain": False,
        "notes": "用于零星外协加工送取件、五金紧固件急采自提",
    },
    {
        "vehicle_code": "VEH-CAR-01",
        "vehicle_name": "比亚迪-秦",
        "vehicle_category": "CAR",
        "vehicle_type_label": "小车",
        "capacity_spec": "5 座新能源轿车",
        "default_driver_name": "张书涛",
        "exempt_guard_explain": False,
        "notes": "用于市区及周边行政公差、客户接送与短期调试出行",
    },
    {
        "vehicle_code": "VEH-CAR-02",
        "vehicle_name": "理想-ONE",
        "vehicle_category": "CAR",
        "vehicle_type_label": "小车",
        "capacity_spec": "6 座增程式商务 SUV",
        "default_driver_name": "陈斌",
        "exempt_guard_explain": True,
        "notes": "长途/高管商务接待专用；门卫无外出或未归记录免填特殊说明",
    },
    {
        "vehicle_code": "VEH-CAR-03",
        "vehicle_name": "奥迪-A6L",
        "vehicle_category": "CAR",
        "vehicle_type_label": "小车",
        "capacity_spec": "5 座商务行政轿车",
        "default_driver_name": "陈斌",
        "exempt_guard_explain": False,
        "notes": "用于重要客户接待、技术交流与重要商务会议出行",
    },
]

# 历史样例数据（接续氚云编号至 CG202611844，保证新单从 CG202611845 起步）
SAMPLE_IMPORTED_APPLIES = [
    {
        "apply_no": "CG202611829",
        "applicant_name": "张家林",
        "department_name": "生产制造部",
        "passenger_count": "1人",
        "apply_reason": "产品配送",
        "trip_type": "单程",
        "requested_car_type": "货车(10吨)",
        "planned_start_time": "2026-11-16 08:30:00",
        "destination_region": "四川省-成都市-龙泉驿区",
        "detailed_address": "见定位（成套设备送货交付）",
        "dept_opinion": "同意按计划发车交付",
        "urgency_level": "常规用车（预约固定，按时发车）",
        "logistics_opinion": "安排黄勇驾驶10吨货车专车配送",
        "driver_name": "黄勇",
        "vehicle_name": "货车(10吨)",
        "dispatch_mode": "单独用车",
        "actual_out_time": "2026-11-17 09:50:00",
        "no_return_record": "当日未返回公司",
        "special_explanation": "跨市专车发运，次日返程入厂",
        "status": "EFFECTIVE",
    },
    {
        "apply_no": "CG202611840",
        "applicant_name": "陈超",
        "department_name": "技术中心",
        "passenger_count": "1人",
        "apply_reason": "行政公差",
        "trip_type": "往返",
        "requested_car_type": "小车",
        "planned_start_time": "2026-11-13 09:00:00",
        "planned_return_time": "2026-11-13 13:30:00",
        "destination_region": "四川省-成都市-简阳市",
        "detailed_address": "简阳川力，中测院",
        "dept_opinion": "同意外出测试检定",
        "urgency_level": "弹性用车（可拼可改，灵活调配）",
        "party_office_opinion": "同意派小车，可与同方向任务拼车",
        "logistics_opinion": "安排与上午同向行程合并用车",
        "driver_name": "黄勇",
        "vehicle_name": "比亚迪-秦",
        "dispatch_mode": "合并用车",
        "actual_out_time": "2026-11-13 08:44:00",
        "actual_return_time": "2026-11-13 13:08:00",
        "status": "EFFECTIVE",
    },
    {
        "apply_no": "CG202611843",
        "applicant_name": "廖永飞",
        "department_name": "行政人事部",
        "passenger_count": "2人",
        "apply_reason": "行政公差",
        "trip_type": "单程",
        "requested_car_type": "小车",
        "planned_start_time": "2026-11-17 10:00:00",
        "destination_region": "四川省-成都市-龙泉驿区",
        "detailed_address": "成都龙泉驿火车站",
        "dept_opinion": "同意派车接站",
        "urgency_level": "常规用车（预约固定，按时发车）",
        "party_office_opinion": "同意",
        "logistics_opinion": "同意派比亚迪-秦",
        "driver_name": "张书涛",
        "vehicle_name": "比亚迪-秦",
        "dispatch_mode": "单独用车",
        "actual_out_time": "2026-11-17 10:02:00",
        "actual_return_time": "2026-11-17 11:17:00",
        "status": "EFFECTIVE",
    },
    {
        "apply_no": "CG202611844",
        "applicant_name": "郑艳丽",
        "department_name": "采购与物控部",
        "passenger_count": "1人",
        "apply_reason": "采购外协",
        "trip_type": "往返",
        "requested_car_type": "微货",
        "planned_start_time": "2026-11-17 13:30:00",
        "planned_return_time": "2026-11-17 15:30:00",
        "destination_region": "四川省-成都市-简阳市",
        "detailed_address": "贾家工业园外协点",
        "dept_opinion": "同意拉运外协加工件",
        "urgency_level": "常规用车（预约固定，按时发车）",
        "logistics_opinion": "微货配合拉货",
        "driver_name": "张书涛",
        "vehicle_name": "微货",
        "dispatch_mode": "单独用车",
        "actual_out_time": "2026-11-17 13:56:00",
        "actual_return_time": "2026-11-17 14:54:00",
        "status": "EFFECTIVE",
    },
]

NODE_LABELS = {
    "DRAFT": "草稿",
    "DEPT_APPROVAL": "申请部门主管",
    "PARTY_OFFICE": "党政办-小车",
    "LOGISTICS_DISPATCH": "物保部派车",
    "GUARD_CHECK": "门卫核签",
    "SPECIAL_EXPLAIN": "特殊情况说明",
    "COMPLETED": "已办结",
    "REJECTED": "已驳回",
    "CANCELLED": "已取消",
}

CSV_HEADER_MAP = {
    "申请单号": "apply_no",
    "数据标题": "data_title",
    "用车人": "applicant_name",
    "用车部门": "department_name",
    "用车人数": "passenger_count",
    "随车人员": "companions",
    "用车事由": "apply_reason",
    "其它事由": "other_reason",
    "行程类型": "trip_type",
    "拟申请车型": "requested_car_type",
    "计划用车时间": "planned_start_time",
    "计划返回时间": "planned_return_time",
    "目的地": "destination_region",
    "详细地址": "detailed_address",
    "用车部门意见": "dept_opinion",
    "用车等级": "urgency_level",
    "党政办意见": "party_office_opinion",
    "物保部意见": "logistics_opinion",
    "驾驶员": "driver_name",
    "车辆": "vehicle_name",
    "车辆调配": "dispatch_mode",
    "车辆外出时间": "actual_out_time",
    "无外出记录": "no_out_record",
    "车辆返回时间": "actual_return_time",
    "无返回记录": "no_return_record",
    "临时情况": "temp_situation",
    "特殊情况说明（理想-ONE除外）": "special_explanation",
    "特殊情况说明": "special_explanation",
    "单据状态": "status",
    "状态": "status",
    "创建时间": "created_at",
    "申请时间": "created_at",
}


class VehicleService:
    """公司车辆档案与用车申请审批全流程业务服务"""

    @staticmethod
    def _raise_erp(code_name: str, msg: Optional[str] = None) -> None:
        from app.erp.errors import ERPBusinessError, ERPErrorCode

        code_enum = getattr(ERPErrorCode, code_name, ERPErrorCode.COMMON_ERROR)
        raise ERPBusinessError(code_enum, msg=msg)

    @staticmethod
    def _parse_dt(value: Any) -> Optional[datetime]:
        if value is None:
            return None
        if isinstance(value, datetime):
            return value
        text = str(value).strip()
        if not text:
            return None
        text = text.replace("T", " ").replace("/", "-")
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
            try:
                return datetime.strptime(text[:19], fmt)
            except ValueError:
                continue
        return None

    @staticmethod
    def _build_data_title(
        planned_start_time: datetime,
        applicant_name: str,
        vehicle_or_type: Optional[str],
    ) -> str:
        dt_str = planned_start_time.strftime("%Y-%m-%d %H:%M") if planned_start_time else ""
        return f"{dt_str} · {applicant_name} · {vehicle_or_type or ''}".strip(" ·")

    @staticmethod
    def _append_trail(
        apply: VehicleApply,
        node_code: str,
        operator_name: str,
        action: str,
        comment: str = "",
    ) -> None:
        trail = list(apply.audit_trail or [])
        trail.append(
            {
                "node": node_code,
                "node_label": NODE_LABELS.get(node_code, node_code),
                "operator": operator_name,
                "action": action,
                "comment": comment,
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
        apply.audit_trail = trail

    @staticmethod
    def _close_active_todo(db: Session, apply: VehicleApply) -> None:
        """流转至下一节点或结束时关闭上一节点激活的钉钉官方待办"""
        if apply.active_dingtalk_todo_id and apply.active_todo_unionid:
            try:
                dingtalk_service.finish_todo_task_sync(
                    operator_union_id=apply.active_todo_unionid,
                    todo_task_id=apply.active_dingtalk_todo_id,
                )
            except Exception as exc:
                logger.warning(f"[VehicleService] 关闭钉钉待办异常: {exc}")
        apply.active_dingtalk_todo_id = None
        apply.active_todo_unionid = None

    @staticmethod
    def _resolve_users_by_names(db: Session, names: List[str]) -> List[User]:
        cleaned = [n.strip() for n in names if n and n.strip()]
        if not cleaned:
            return []
        return (
            db.query(User)
            .filter(User.name.in_(cleaned), User.is_deleted == False, User.is_active == True)
            .all()
        )

    @classmethod
    def _dispatch_todo_and_notice(
        cls,
        db: Session,
        apply: VehicleApply,
        node_code: str,
        target_users: List[User],
        subject: str,
        description: str,
    ) -> None:
        """向目标审批人发送站内消息、工作通知并创建钉钉官方待办任务"""
        if not target_users:
            return
        target_ids = [u.id for u in target_users]
        try:
            message_service.send_notification(
                db=db,
                title=subject,
                content=description,
                user_ids=target_ids,
                msg_type="TASK",
                priority="URGENT",
                link_url=f"/erp/vehicles?apply_no={apply.apply_no}",
                push_dingtalk=True,
                sender_name="车辆调度引擎",
            )
        except Exception as exc:
            logger.warning(f"[VehicleService] 推送站内/钉钉通知异常: {exc}")

        try:
            initiator = (
                db.query(User).filter(User.id == apply.applicant_id).first()
                if apply.applicant_id
                else None
            )
            op_union_id = dingtalk_service.get_or_sync_user_unionid(db, initiator) if initiator else None
            exec_union_ids = []
            for u in target_users:
                uid = dingtalk_service.get_or_sync_user_unionid(db, u)
                if uid and uid not in exec_union_ids:
                    exec_union_ids.append(uid)
            if exec_union_ids:
                creator_uid = op_union_id or exec_union_ids[0]
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=creator_uid,
                    executor_union_ids=exec_union_ids,
                    subject=subject,
                    description=description,
                    detail_url=f"/erp/vehicles?apply_no={apply.apply_no}",
                    source_id=f"ERP_VEH_{apply.id}_{node_code}",
                    priority=30,
                )
                if todo_id:
                    apply.active_dingtalk_todo_id = todo_id
                    apply.active_todo_unionid = creator_uid
        except Exception as exc:
            logger.warning(f"[VehicleService] 创建钉钉官方待办异常: {exc}")

    @classmethod
    def ensure_seed_data(cls, db: Session) -> None:
        """确保 6 辆基准车辆与接续至 CG202611844 的历史样例记录已就绪"""
        # 1. 车辆档案播种 (3 辆货车 + 3 辆小车)
        existing_names = {
            v.vehicle_name
            for v in db.query(Vehicle).filter(Vehicle.is_deleted == False).all()
        }
        changed = False
        for item in DEFAULT_VEHICLES:
            if item["vehicle_name"] not in existing_names:
                driver_id = None
                if item.get("default_driver_name"):
                    driver = (
                        db.query(User)
                        .filter(User.name == item["default_driver_name"], User.is_deleted == False)
                        .first()
                    )
                    driver_id = driver.id if driver else None
                db.add(
                    Vehicle(
                        vehicle_code=item["vehicle_code"],
                        vehicle_name=item["vehicle_name"],
                        plate_no=None,
                        vehicle_category=item["vehicle_category"],
                        vehicle_type_label=item["vehicle_type_label"],
                        capacity_spec=item["capacity_spec"],
                        default_driver_id=driver_id,
                        default_driver_name=item["default_driver_name"],
                        current_status="AVAILABLE",
                        exempt_guard_explain=item["exempt_guard_explain"],
                        notes=item["notes"],
                        created_by="system",
                        updated_by="system",
                    )
                )
                changed = True
        if changed:
            db.commit()

        # 2. 若申请表尚无记录，播种从氚云迁移的代表性历史记录 (至 CG202611844)
        total_applies = db.query(func.count(VehicleApply.id)).scalar() or 0
        if total_applies == 0:
            vehicles_by_name = {
                v.vehicle_name: v
                for v in db.query(Vehicle).filter(Vehicle.is_deleted == False).all()
            }
            for row in SAMPLE_IMPORTED_APPLIES:
                planned_start = cls._parse_dt(row["planned_start_time"]) or datetime.now()
                planned_return = cls._parse_dt(row.get("planned_return_time"))
                veh = vehicles_by_name.get(row.get("vehicle_name", ""))
                apply_obj = VehicleApply(
                    apply_no=row["apply_no"],
                    data_title=cls._build_data_title(
                        planned_start, row["applicant_name"], row.get("vehicle_name") or row["requested_car_type"]
                    ),
                    applicant_name=row["applicant_name"],
                    department_name=row.get("department_name"),
                    passenger_count=row.get("passenger_count", "1人"),
                    companions=[],
                    apply_reason=row["apply_reason"],
                    trip_type=row["trip_type"],
                    requested_car_type=row["requested_car_type"],
                    planned_start_time=planned_start,
                    planned_return_time=planned_return,
                    destination_region=row.get("destination_region"),
                    detailed_address=row.get("detailed_address"),
                    dept_opinion=row.get("dept_opinion"),
                    urgency_level=row.get("urgency_level"),
                    party_office_opinion=row.get("party_office_opinion"),
                    logistics_opinion=row.get("logistics_opinion"),
                    driver_name=row.get("driver_name"),
                    vehicle_id=veh.id if veh else None,
                    vehicle_name=row.get("vehicle_name"),
                    dispatch_mode=row.get("dispatch_mode"),
                    cc_records=[
                        {"name": row.get("driver_name"), "role": "驾驶员", "read": True},
                        {"name": "谭洪明", "role": "副总", "read": True},
                        {"name": "缪铭", "role": "副总", "read": True},
                    ]
                    if row.get("driver_name")
                    else [],
                    actual_out_time=cls._parse_dt(row.get("actual_out_time")),
                    actual_return_time=cls._parse_dt(row.get("actual_return_time")),
                    no_return_record=row.get("no_return_record"),
                    special_explanation=row.get("special_explanation"),
                    current_node="COMPLETED",
                    status="EFFECTIVE",
                    is_imported=True,
                    audit_trail=[
                        {
                            "node": "IMPORT",
                            "node_label": "氚云历史台账同步",
                            "operator": "系统初始化",
                            "action": "IMPORTED",
                            "comment": "同步钉钉氚云存量记录，接续流水号基准",
                            "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        }
                    ],
                    created_by="system",
                    updated_by="system",
                )
                db.add(apply_obj)
            db.commit()

    @classmethod
    def get_next_apply_no(cls, db: Session) -> str:
        """
        生成下一个用车申请单号：
        固定前缀 CG + 当前年月 YYYYMM + 流水号（不重置，接续氚云 844，自 845 起步）。
        """
        existing_nos = [r[0] for r in db.query(VehicleApply.apply_no).all() if r[0]]
        max_seq = 844
        for code in existing_nos:
            m = re.match(r"^CG\d{6}(\d+)$", code.strip().upper())
            if m:
                seq = int(m.group(1))
                if seq > max_seq:
                    max_seq = seq
            else:
                tail = re.search(r"(\d+)$", code.strip())
                if tail:
                    seq = int(tail.group(1))
                    if seq < 100000 and seq > max_seq:
                        max_seq = seq
        ym = datetime.now().strftime("%Y%m")
        return f"CG{ym}{max_seq + 1:03d}"

    # ==================== 1. 车辆档案管理 ====================
    @classmethod
    def list_vehicles(cls, db: Session) -> List[Dict[str, Any]]:
        cls.ensure_seed_data(db)
        vehicles = (
            db.query(Vehicle)
            .filter(Vehicle.is_deleted == False)
            .order_by(Vehicle.vehicle_category.desc(), Vehicle.id.asc())
            .all()
        )
        # 附带当前正在执行或预约中的最近一条单据摘要
        active_applies = (
            db.query(VehicleApply)
            .filter(
                VehicleApply.is_deleted == False,
                VehicleApply.status == "IN_PROGRESS",
                VehicleApply.vehicle_id.isnot(None),
            )
            .order_by(VehicleApply.id.desc())
            .all()
        )
        active_map: Dict[int, VehicleApply] = {}
        for ap in active_applies:
            if ap.vehicle_id not in active_map:
                active_map[ap.vehicle_id] = ap

        results = []
        for v in vehicles:
            ap = active_map.get(v.id)
            active_summary = (
                {
                    "id": ap.id,
                    "apply_no": ap.apply_no,
                    "applicant_name": ap.applicant_name,
                    "driver_name": ap.driver_name,
                    "destination": ap.detailed_address or ap.destination_region,
                    "planned_start_time": ap.planned_start_time.strftime("%Y-%m-%d %H:%M"),
                    "planned_return_time": (
                        ap.planned_return_time.strftime("%Y-%m-%d %H:%M") if ap.planned_return_time else None
                    ),
                    "current_node": ap.current_node,
                }
                if ap
                else None
            )
            results.append(
                {
                    "id": v.id,
                    "vehicle_code": v.vehicle_code,
                    "vehicle_name": v.vehicle_name,
                    "plate_no": v.plate_no,
                    "vehicle_category": v.vehicle_category,
                    "vehicle_type_label": v.vehicle_type_label,
                    "capacity_spec": v.capacity_spec,
                    "default_driver_id": v.default_driver_id,
                    "default_driver_name": v.default_driver_name,
                    "current_status": v.current_status,
                    "current_apply_no": v.current_apply_no,
                    "exempt_guard_explain": v.exempt_guard_explain,
                    "insurance_expire_date": v.insurance_expire_date,
                    "inspection_expire_date": v.inspection_expire_date,
                    "version": v.version,
                    "status": v.status,
                    "notes": v.notes,
                    "active_apply": active_summary,
                    "created_at": v.created_at,
                    "updated_at": v.updated_at,
                }
            )
        return results

    @classmethod
    def create_vehicle(cls, db: Session, payload: VehicleCreate, current_user: User) -> Vehicle:
        cls.ensure_seed_data(db)
        dup = (
            db.query(Vehicle)
            .filter(
                or_(
                    Vehicle.vehicle_code == payload.vehicle_code.strip(),
                    Vehicle.vehicle_name == payload.vehicle_name.strip(),
                ),
                Vehicle.is_deleted == False,
            )
            .first()
        )
        if dup:
            cls._raise_erp("COMMON_ERROR", "车辆编码或车辆名称已存在")
        obj = Vehicle(
            **payload.model_dump(),
            current_status="AVAILABLE",
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def update_vehicle(cls, db: Session, vehicle_id: int, payload: VehicleUpdate, current_user: User) -> Vehicle:
        obj = (
            db.query(Vehicle)
            .filter(Vehicle.id == vehicle_id, Vehicle.is_deleted == False)
            .first()
        )
        if not obj:
            cls._raise_erp("VEHICLE_NOT_FOUND")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(obj, k, v)
        if payload.default_driver_name and not payload.default_driver_id:
            drv = (
                db.query(User)
                .filter(User.name == payload.default_driver_name, User.is_deleted == False)
                .first()
            )
            if drv:
                obj.default_driver_id = drv.id
        obj.updated_by = current_user.username
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def get_dashboard_summary(cls, db: Session) -> Dict[str, Any]:
        cls.ensure_seed_data(db)
        vehicles = db.query(Vehicle).filter(Vehicle.is_deleted == False).all()
        trucks = [v for v in vehicles if v.vehicle_category == "TRUCK"]
        cars = [v for v in vehicles if v.vehicle_category == "CAR"]
        available_count = sum(1 for v in vehicles if v.current_status == "AVAILABLE")
        out_count = sum(1 for v in vehicles if v.current_status in ("OUT", "RESERVED"))

        in_progress_applies = (
            db.query(func.count(VehicleApply.id))
            .filter(VehicleApply.is_deleted == False, VehicleApply.status == "IN_PROGRESS")
            .scalar()
            or 0
        )
        pending_guard_count = (
            db.query(func.count(VehicleApply.id))
            .filter(
                VehicleApply.is_deleted == False,
                VehicleApply.current_node == "GUARD_CHECK",
            )
            .scalar()
            or 0
        )
        total_applies = (
            db.query(func.count(VehicleApply.id))
            .filter(VehicleApply.is_deleted == False)
            .scalar()
            or 0
        )
        return {
            "total_vehicles": len(vehicles),
            "truck_count": len(trucks),
            "car_count": len(cars),
            "available_count": available_count,
            "busy_count": out_count,
            "in_progress_applies": in_progress_applies,
            "pending_guard_count": pending_guard_count,
            "total_applies": total_applies,
            "next_apply_no": cls.get_next_apply_no(db),
        }

    # ==================== 2. 用车申请台账与发起 ====================
    @classmethod
    def list_applies(
        cls,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        current_node: Optional[str] = None,
        requested_car_type: Optional[str] = None,
        apply_reason: Optional[str] = None,
        vehicle_name: Optional[str] = None,
        driver_name: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[VehicleApply], int]:
        cls.ensure_seed_data(db)
        query = db.query(VehicleApply).filter(VehicleApply.is_deleted == False)

        if keyword and keyword.strip():
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    VehicleApply.apply_no.ilike(kw),
                    VehicleApply.data_title.ilike(kw),
                    VehicleApply.applicant_name.ilike(kw),
                    VehicleApply.detailed_address.ilike(kw),
                    VehicleApply.driver_name.ilike(kw),
                    VehicleApply.vehicle_name.ilike(kw),
                    VehicleApply.job_no.ilike(kw),
                )
            )
        if status:
            query = query.filter(VehicleApply.status == status)
        if current_node:
            query = query.filter(VehicleApply.current_node == current_node)
        if requested_car_type:
            query = query.filter(VehicleApply.requested_car_type == requested_car_type)
        if apply_reason:
            query = query.filter(VehicleApply.apply_reason == apply_reason)
        if vehicle_name:
            query = query.filter(VehicleApply.vehicle_name == vehicle_name)
        if driver_name:
            query = query.filter(VehicleApply.driver_name.ilike(f"%{driver_name.strip()}%"))

        total = query.count()
        items = (
            query.order_by(VehicleApply.id.desc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    @classmethod
    def get_apply(cls, db: Session, apply_id: int) -> VehicleApply:
        obj = (
            db.query(VehicleApply)
            .filter(VehicleApply.id == apply_id, VehicleApply.is_deleted == False)
            .first()
        )
        if not obj:
            cls._raise_erp("VEHICLE_APPLY_NOT_FOUND")
        return obj

    @classmethod
    def check_dispatch_conflicts(
        cls,
        db: Session,
        planned_start_time: datetime,
        planned_return_time: Optional[datetime] = None,
        exclude_apply_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        """检测目标时段车辆/司机排班冲突，并推荐可拼车的弹性用车单据"""
        window_end = planned_return_time or planned_start_time
        candidates = (
            db.query(VehicleApply)
            .filter(
                VehicleApply.is_deleted == False,
                VehicleApply.status == "IN_PROGRESS",
                VehicleApply.current_node.in_(["LOGISTICS_DISPATCH", "GUARD_CHECK", "PARTY_OFFICE", "DEPT_APPROVAL"]),
            )
            .all()
        )
        busy_vehicles: Dict[str, str] = {}
        busy_drivers: Dict[str, str] = {}
        carpool_candidates: List[Dict[str, Any]] = []

        for ap in candidates:
            if exclude_apply_id and ap.id == exclude_apply_id:
                continue
            ap_start = ap.planned_start_time
            ap_end = ap.planned_return_time or ap.planned_start_time
            same_day = ap_start.date() == planned_start_time.date()
            overlaps = (ap_start <= window_end) and (ap_end >= planned_start_time)

            if overlaps and ap.dispatch_mode == "单独用车":
                if ap.vehicle_name:
                    busy_vehicles[ap.vehicle_name] = f"{ap.apply_no} ({ap.applicant_name})"
                if ap.driver_name:
                    busy_drivers[ap.driver_name] = f"{ap.apply_no} ({ap.applicant_name})"

            if same_day:
                carpool_candidates.append(
                    {
                        "id": ap.id,
                        "apply_no": ap.apply_no,
                        "applicant_name": ap.applicant_name,
                        "requested_car_type": ap.requested_car_type,
                        "vehicle_name": ap.vehicle_name,
                        "driver_name": ap.driver_name,
                        "urgency_level": ap.urgency_level,
                        "destination": ap.detailed_address or ap.destination_region,
                        "planned_start_time": ap.planned_start_time.strftime("%Y-%m-%d %H:%M"),
                        "current_node": ap.current_node,
                    }
                )

        return {
            "busy_vehicles": busy_vehicles,
            "busy_drivers": busy_drivers,
            "carpool_candidates": carpool_candidates,
        }

    @classmethod
    def _dispatch_to_dept_manager(cls, db: Session, apply: VehicleApply, applicant: Optional[User]) -> None:
        managers: List[User] = []
        if applicant and applicant.organize_id:
            org = (
                db.query(Organize)
                .filter(Organize.id == applicant.organize_id, Organize.is_deleted == False)
                .first()
            )
            if org and org.manager_id:
                mgr = (
                    db.query(User)
                    .filter(User.id == org.manager_id, User.is_deleted == False, User.is_active == True)
                    .first()
                )
                if mgr:
                    managers.append(mgr)
        if not managers:
            admin = (
                db.query(User)
                .filter(User.role == "ADMIN", User.is_deleted == False, User.is_active == True)
                .first()
            )
            if admin:
                managers.append(admin)

        cls._dispatch_todo_and_notice(
            db,
            apply,
            "DEPT_APPROVAL",
            managers,
            subject=f"【用车审批】{apply.applicant_name} 申请 {apply.requested_car_type} ({apply.apply_no})",
            description=(
                f"用车事由：{apply.apply_reason}\n"
                f"计划出发：{apply.planned_start_time.strftime('%Y-%m-%d %H:%M')}\n"
                f"目的地：{apply.destination_region or ''} {apply.detailed_address or ''}\n"
                f"请部门主管填写审批意见与用车等级。"
            ),
        )

    @classmethod
    def create_apply(cls, db: Session, payload: VehicleApplyCreate, current_user: User) -> VehicleApply:
        cls.ensure_seed_data(db)

        applicant = (
            db.query(User).filter(User.id == payload.applicant_id, User.is_deleted == False).first()
            if payload.applicant_id
            else current_user
        )
        applicant_name = payload.applicant_name or (applicant.name if applicant else current_user.name)

        dept_id = payload.department_id or (applicant.organize_id if applicant else None)
        dept_name = payload.department_name
        if not dept_name and dept_id:
            org = db.query(Organize).filter(Organize.id == dept_id).first()
            dept_name = org.name if org else None
        if not dept_name and applicant:
            dept_name = applicant.department

        if not payload.save_as_draft and payload.trip_type == "往返" and not payload.planned_return_time:
            cls._raise_erp("COMMON_ERROR", "往返行程必须填写计划返回时间")

        apply_no = cls.get_next_apply_no(db)
        data_title = cls._build_data_title(
            payload.planned_start_time, applicant_name, payload.requested_car_type
        )
        is_draft = bool(payload.save_as_draft)

        obj = VehicleApply(
            apply_no=apply_no,
            data_title=data_title,
            applicant_id=applicant.id if applicant else current_user.id,
            applicant_name=applicant_name,
            department_id=dept_id,
            department_name=dept_name,
            passenger_count=payload.passenger_count,
            companions=payload.companions or [],
            apply_reason=payload.apply_reason,
            other_reason=payload.other_reason,
            trip_type=payload.trip_type,
            requested_car_type=payload.requested_car_type,
            planned_start_time=payload.planned_start_time,
            planned_return_time=payload.planned_return_time,
            destination_region=payload.destination_region,
            detailed_address=payload.detailed_address,
            job_no=payload.job_no.strip().upper() if payload.job_no else None,
            related_doc_no=payload.related_doc_no,
            urgency_level=payload.urgency_level,
            current_node="DRAFT" if is_draft else "DEPT_APPROVAL",
            status="DRAFT" if is_draft else "IN_PROGRESS",
            created_by=current_user.username,
            updated_by=current_user.username,
        )
        cls._append_trail(
            obj,
            "START",
            current_user.name,
            "SAVE_DRAFT" if is_draft else "SUBMIT",
            "暂存草稿" if is_draft else f"提交用车申请（{payload.requested_car_type} · {payload.apply_reason}）",
        )
        db.add(obj)
        db.flush()

        if not is_draft:
            cls._dispatch_to_dept_manager(db, obj, applicant)

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def update_apply(cls, db: Session, apply_id: int, payload: VehicleApplyUpdate, current_user: User) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node not in ("DRAFT", "REJECTED", "DEPT_APPROVAL"):
            cls._raise_erp("VEHICLE_NODE_INVALID", "仅草稿、已驳回或待初审单据可修改基本信息")
        for k, v in payload.model_dump(exclude_unset=True).items():
            setattr(obj, k, v)
        obj.data_title = cls._build_data_title(
            obj.planned_start_time, obj.applicant_name, obj.vehicle_name or obj.requested_car_type
        )
        obj.updated_by = current_user.username
        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def submit_draft(cls, db: Session, apply_id: int, current_user: User) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node not in ("DRAFT", "REJECTED"):
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前单据不是草稿或退回状态，无法提交")
        if obj.trip_type == "往返" and not obj.planned_return_time:
            cls._raise_erp("COMMON_ERROR", "往返行程必须填写计划返回时间")
        obj.current_node = "DEPT_APPROVAL"
        obj.status = "IN_PROGRESS"
        obj.updated_by = current_user.username
        cls._append_trail(obj, "START", current_user.name, "SUBMIT", "提交用车申请进入部门审批")
        applicant = db.query(User).filter(User.id == obj.applicant_id).first() if obj.applicant_id else current_user
        cls._dispatch_to_dept_manager(db, obj, applicant)
        db.commit()
        db.refresh(obj)
        return obj

    # ==================== 3. 节点流转：主管 -> 党政办 -> 物保部 -> 门卫 -> 特殊情况 ====================
    @classmethod
    def dept_approve(cls, db: Session, apply_id: int, payload: DeptApproveRequest, current_user: User) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node != "DEPT_APPROVAL":
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前不在【申请部门主管】审批节点")

        cls._close_active_todo(db, obj)
        obj.dept_opinion = payload.dept_opinion
        obj.urgency_level = payload.urgency_level
        obj.dept_approver_name = current_user.name
        obj.dept_approve_time = datetime.now()
        obj.updated_by = current_user.username

        if not payload.approved:
            obj.current_node = "REJECTED"
            obj.status = "REJECTED"
            cls._append_trail(obj, "DEPT_APPROVAL", current_user.name, "REJECT", payload.dept_opinion)
        elif obj.requested_car_type == "小车":
            obj.current_node = "PARTY_OFFICE"
            cls._append_trail(
                obj,
                "DEPT_APPROVAL",
                current_user.name,
                "APPROVE",
                f"{payload.dept_opinion}（{payload.urgency_level}）-> 转党政办审批",
            )
            targets = cls._resolve_users_by_names(db, ["汪胜"])
            cls._dispatch_todo_and_notice(
                db,
                obj,
                "PARTY_OFFICE",
                targets,
                subject=f"【党政办小车审批】{obj.applicant_name} 申请小车 ({obj.apply_no})",
                description=f"部门意见：{payload.dept_opinion}\n用车等级：{payload.urgency_level}\n计划时间：{obj.planned_start_time.strftime('%Y-%m-%d %H:%M')}",
            )
        else:
            obj.current_node = "LOGISTICS_DISPATCH"
            cls._append_trail(
                obj,
                "DEPT_APPROVAL",
                current_user.name,
                "APPROVE",
                f"{payload.dept_opinion}（{payload.urgency_level}）-> 直转物保部派车",
            )
            targets = cls._resolve_users_by_names(db, ["唐波"])
            cls._dispatch_todo_and_notice(
                db,
                obj,
                "LOGISTICS_DISPATCH",
                targets,
                subject=f"【物保部派车】{obj.applicant_name} 申请 {obj.requested_car_type} ({obj.apply_no})",
                description=f"部门意见：{payload.dept_opinion}\n用车等级：{payload.urgency_level}\n目的地：{obj.detailed_address or ''}",
            )

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def party_approve(
        cls, db: Session, apply_id: int, payload: PartyOfficeApproveRequest, current_user: User
    ) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node != "PARTY_OFFICE":
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前不在【党政办-小车】审批节点")

        cls._close_active_todo(db, obj)
        obj.party_office_opinion = payload.party_office_opinion
        obj.party_approver_name = current_user.name
        obj.party_approve_time = datetime.now()
        obj.updated_by = current_user.username

        if not payload.approved:
            obj.current_node = "REJECTED"
            obj.status = "REJECTED"
            cls._append_trail(obj, "PARTY_OFFICE", current_user.name, "REJECT", payload.party_office_opinion)
        else:
            obj.current_node = "LOGISTICS_DISPATCH"
            cls._append_trail(obj, "PARTY_OFFICE", current_user.name, "APPROVE", payload.party_office_opinion)
            targets = cls._resolve_users_by_names(db, ["唐波"])
            cls._dispatch_todo_and_notice(
                db,
                obj,
                "LOGISTICS_DISPATCH",
                targets,
                subject=f"【物保部派车】{obj.applicant_name} 小车已获党政办批复 ({obj.apply_no})",
                description=f"党政办意见：{payload.party_office_opinion}\n请指派车辆、驾驶员及调配方式。",
            )

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def logistics_dispatch(
        cls, db: Session, apply_id: int, payload: LogisticsDispatchRequest, current_user: User
    ) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node != "LOGISTICS_DISPATCH":
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前不在【物保部】派车审批节点")

        cls._close_active_todo(db, obj)
        obj.logistics_opinion = payload.logistics_opinion
        obj.logistics_approver_name = current_user.name
        obj.logistics_approve_time = datetime.now()
        obj.updated_by = current_user.username

        if not payload.approved:
            obj.current_node = "REJECTED"
            obj.status = "REJECTED"
            cls._append_trail(obj, "LOGISTICS_DISPATCH", current_user.name, "REJECT", payload.logistics_opinion)
            db.commit()
            db.refresh(obj)
            return obj

        if not payload.driver_name and not payload.driver_id:
            cls._raise_erp("COMMON_ERROR", "物保部同意派车时必须指派驾驶员")
        if not payload.vehicle_name and not payload.vehicle_id:
            cls._raise_erp("COMMON_ERROR", "物保部同意派车时必须指派具体车辆")
        if payload.dispatch_mode not in ("单独用车", "合并用车"):
            cls._raise_erp("COMMON_ERROR", "车辆调配方式必须为【单独用车】或【合并用车】")

        # 解析车辆与驾驶员
        veh = None
        if payload.vehicle_id:
            veh = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id, Vehicle.is_deleted == False).first()
        elif payload.vehicle_name:
            veh = db.query(Vehicle).filter(Vehicle.vehicle_name == payload.vehicle_name, Vehicle.is_deleted == False).first()
        if not veh:
            cls._raise_erp("VEHICLE_NOT_FOUND")

        drv = None
        if payload.driver_id:
            drv = db.query(User).filter(User.id == payload.driver_id, User.is_deleted == False).first()
        elif payload.driver_name:
            drv = db.query(User).filter(User.name == payload.driver_name, User.is_deleted == False).first()

        driver_name = payload.driver_name or (drv.name if drv else "")
        obj.vehicle_id = veh.id
        obj.vehicle_name = veh.vehicle_name
        obj.driver_id = drv.id if drv else None
        obj.driver_name = driver_name
        obj.dispatch_mode = payload.dispatch_mode

        # 允许物保部微调人数、随车人员及计划时间
        if payload.passenger_count is not None:
            obj.passenger_count = payload.passenger_count
        if payload.companions is not None:
            obj.companions = payload.companions
        if payload.planned_start_time is not None:
            obj.planned_start_time = payload.planned_start_time
        if payload.planned_return_time is not None:
            obj.planned_return_time = payload.planned_return_time

        obj.data_title = cls._build_data_title(obj.planned_start_time, obj.applicant_name, obj.vehicle_name)

        # 无条件抄送：驾驶员 + 谭洪明 + 缪铭
        cc_names = []
        for n in [driver_name, "谭洪明", "缪铭"]:
            if n and n not in cc_names:
                cc_names.append(n)
        obj.cc_records = [
            {
                "name": n,
                "role": "驾驶员" if n == driver_name else "副总",
                "read": False,
                "read_time": None,
            }
            for n in cc_names
        ]

        cc_users = cls._resolve_users_by_names(db, cc_names)
        if cc_users:
            try:
                message_service.send_notification(
                    db=db,
                    title=f"【派车通知抄送】{obj.vehicle_name} · {obj.applicant_name} ({obj.apply_no})",
                    content=(
                        f"物保部已派车：{obj.vehicle_name}（驾驶员：{driver_name}，调配：{obj.dispatch_mode}）。\n"
                        f"计划出发：{obj.planned_start_time.strftime('%Y-%m-%d %H:%M')}，目的地：{obj.detailed_address or ''}"
                    ),
                    user_ids=[u.id for u in cc_users],
                    msg_type="NOTICE",
                    priority="NORMAL",
                    link_url=f"/erp/vehicles?apply_no={obj.apply_no}",
                    push_dingtalk=True,
                    sender_name="物保部调度",
                )
            except Exception as exc:
                logger.warning(f"[VehicleService] 抄送通知发送异常: {exc}")

        if obj.dispatch_mode == "合并用车":
            obj.current_node = "COMPLETED"
            obj.status = "EFFECTIVE"
            cls._append_trail(
                obj,
                "LOGISTICS_DISPATCH",
                current_user.name,
                "APPROVE",
                f"指派 {obj.vehicle_name} / 驾驶员 {driver_name}（合并用车，直接办结）",
            )
        else:
            obj.current_node = "GUARD_CHECK"
            obj.status = "IN_PROGRESS"
            veh.current_status = "RESERVED"
            veh.current_apply_no = obj.apply_no
            cls._append_trail(
                obj,
                "LOGISTICS_DISPATCH",
                current_user.name,
                "APPROVE",
                f"指派 {obj.vehicle_name} / 驾驶员 {driver_name}（单独用车 -> 转门卫核签）",
            )
            guards = cls._resolve_users_by_names(db, ["陈良富", "王文斌"])
            cls._dispatch_todo_and_notice(
                db,
                obj,
                "GUARD_CHECK",
                guards,
                subject=f"【门卫核签】{obj.vehicle_name} 即将出厂 ({obj.apply_no})",
                description=f"用车人：{obj.applicant_name}，驾驶员：{driver_name}\n计划出发：{obj.planned_start_time.strftime('%Y-%m-%d %H:%M')}\n请门卫室登记车辆外出与返回时间。",
            )

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def guard_check(cls, db: Session, apply_id: int, payload: GuardCheckRequest, current_user: User) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node != "GUARD_CHECK":
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前不在【门卫核签】节点")

        now = datetime.now()
        action = (payload.action or "RECORD").upper()
        veh = (
            db.query(Vehicle).filter(Vehicle.id == obj.vehicle_id, Vehicle.is_deleted == False).first()
            if obj.vehicle_id
            else None
        )

        should_finalize = bool(payload.finalize)
        note_parts = []

        if action == "OUT" or payload.actual_out_time is not None:
            obj.actual_out_time = payload.actual_out_time or now
            obj.no_out_record = None
            obj.temp_situation = None
            if veh:
                veh.current_status = "OUT"
                veh.current_apply_no = obj.apply_no
            note_parts.append(f"外出时间 {obj.actual_out_time.strftime('%Y-%m-%d %H:%M')}")

        if action == "NO_OUT" or payload.no_out_record:
            obj.no_out_record = payload.no_out_record or "当日未从公司出发"
            obj.actual_out_time = None
            should_finalize = True
            note_parts.append(obj.no_out_record)

        if action == "TEMP_CANCEL" or payload.temp_situation:
            obj.temp_situation = payload.temp_situation or "当日未按计划出行"
            obj.no_out_record = obj.no_out_record or "当日未从公司出发"
            obj.actual_out_time = None
            should_finalize = True
            note_parts.append(obj.temp_situation)

        if action == "RETURN" or payload.actual_return_time is not None:
            obj.actual_return_time = payload.actual_return_time or now
            obj.no_return_record = None
            should_finalize = True
            note_parts.append(f"返回时间 {obj.actual_return_time.strftime('%Y-%m-%d %H:%M')}")

        if action == "NO_RETURN" or payload.no_return_record:
            obj.no_return_record = payload.no_return_record or "当日未返回公司"
            obj.actual_return_time = None
            should_finalize = True
            note_parts.append(obj.no_return_record)

        if action == "COMPLETE":
            should_finalize = True

        obj.guard_signer_name = current_user.name
        obj.guard_sign_time = now
        obj.updated_by = current_user.username

        if not should_finalize:
            cls._append_trail(obj, "GUARD_CHECK", current_user.name, action, "；".join(note_parts) or "门卫登记外出")
            db.commit()
            db.refresh(obj)
            return obj

        # 核签完结：释放车辆占用状态（恢复 AVAILABLE）
        cls._close_active_todo(db, obj)
        if veh and veh.current_apply_no == obj.apply_no:
            veh.current_status = "AVAILABLE"
            veh.current_apply_no = None

        is_exempt = (obj.vehicle_name == "理想-ONE") or bool(veh and veh.exempt_guard_explain)
        has_missing_record = (
            obj.no_out_record == "当日未从公司出发" or obj.no_return_record == "当日未返回公司"
        )

        if has_missing_record and not is_exempt:
            obj.current_node = "SPECIAL_EXPLAIN"
            obj.status = "IN_PROGRESS"
            cls._append_trail(
                obj,
                "GUARD_CHECK",
                current_user.name,
                action,
                f"{'；'.join(note_parts)} -> 触发特殊情况说明（非理想-ONE）",
            )
            targets = cls._resolve_users_by_names(db, ["唐波"])
            cls._dispatch_todo_and_notice(
                db,
                obj,
                "SPECIAL_EXPLAIN",
                targets,
                subject=f"【特殊情况说明】{obj.vehicle_name} 无外出/返回记录 ({obj.apply_no})",
                description=f"门卫核签标记：{'；'.join(note_parts)}，请物保部补充特殊情况说明后闭环。",
            )
        else:
            obj.current_node = "COMPLETED"
            obj.status = "EFFECTIVE"
            exempt_tip = "（理想-ONE 免填特殊说明）" if (has_missing_record and is_exempt) else ""
            cls._append_trail(
                obj,
                "GUARD_CHECK",
                current_user.name,
                action,
                f"{'；'.join(note_parts) or '门卫核签完成'}{exempt_tip} -> 办结生效",
            )

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def special_explain(
        cls, db: Session, apply_id: int, payload: SpecialExplainRequest, current_user: User
    ) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.current_node != "SPECIAL_EXPLAIN":
            cls._raise_erp("VEHICLE_NODE_INVALID", "当前不在【特殊情况】节点")

        cls._close_active_todo(db, obj)
        obj.special_explanation = payload.special_explanation
        obj.special_explainer_name = current_user.name
        obj.special_explain_time = datetime.now()
        obj.current_node = "COMPLETED"
        obj.status = "EFFECTIVE"
        obj.updated_by = current_user.username
        cls._append_trail(obj, "SPECIAL_EXPLAIN", current_user.name, "COMPLETE", payload.special_explanation)

        db.commit()
        db.refresh(obj)
        return obj

    @classmethod
    def cancel_apply(cls, db: Session, apply_id: int, reason: str, current_user: User) -> VehicleApply:
        obj = cls.get_apply(db, apply_id)
        if obj.status in ("EFFECTIVE", "CANCELLED"):
            cls._raise_erp("VEHICLE_NODE_INVALID", "已生效或已取消的申请单不可再取消")

        cls._close_active_todo(db, obj)
        if obj.vehicle_id:
            veh = db.query(Vehicle).filter(Vehicle.id == obj.vehicle_id, Vehicle.is_deleted == False).first()
            if veh and veh.current_apply_no == obj.apply_no:
                veh.current_status = "AVAILABLE"
                veh.current_apply_no = None

        obj.current_node = "CANCELLED"
        obj.status = "CANCELLED"
        obj.updated_by = current_user.username
        cls._append_trail(obj, "CANCEL", current_user.name, "CANCEL", reason or "申请人/管理员取消用车")
        db.commit()
        db.refresh(obj)
        return obj

    # ==================== 4. 氚云历史数据导入与台账导出 ====================
    @classmethod
    def _normalize_row_dict(cls, raw_row: Dict[str, Any]) -> Dict[str, Any]:
        mapped: Dict[str, Any] = {}
        for k, v in raw_row.items():
            if k is None:
                continue
            key = str(k).strip().lstrip("\ufeff")
            target_key = CSV_HEADER_MAP.get(key, key)
            mapped[target_key] = v.strip() if isinstance(v, str) else v
        return mapped

    @classmethod
    def parse_uploaded_file(cls, filename: str, content: bytes) -> List[VehicleApplyImportItem]:
        """解析氚云导出的 CSV 或 XLSX 文件，零额外重型依赖"""
        lower_name = (filename or "").lower()
        rows: List[Dict[str, Any]] = []

        if lower_name.endswith(".xlsx"):
            rows = cls._parse_xlsx_bytes(content)
        else:
            decoded = None
            for enc in ("utf-8-sig", "utf-8", "gb18030", "gbk"):
                try:
                    decoded = content.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
            if decoded is None:
                cls._raise_erp("VEHICLE_IMPORT_ERROR", "文件编码不支持，请使用 UTF-8 或 GBK CSV")
            reader = csv.DictReader(io.StringIO(decoded))
            rows = [dict(r) for r in reader if any(str(val or "").strip() for val in r.values())]

        items: List[VehicleApplyImportItem] = []
        for raw in rows:
            norm = cls._normalize_row_dict(raw)
            if not (norm.get("applicant_name") or norm.get("data_title") or norm.get("apply_no")):
                continue
            items.append(VehicleApplyImportItem(**{k: v for k, v in norm.items() if k in VehicleApplyImportItem.model_fields}))
        return items

    @staticmethod
    def _parse_xlsx_bytes(content: bytes) -> List[Dict[str, Any]]:
        """轻量 stdlib 解析标准 XLSX 第一张工作表"""
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                shared_strings: List[str] = []
                if "xl/sharedStrings.xml" in zf.namelist():
                    ss_root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                    ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
                    for si in ss_root.findall("a:si", ns):
                        parts = [t.text or "" for t in si.findall(".//a:t", ns)]
                        shared_strings.append("".join(parts))

                sheet_name = "xl/worksheets/sheet1.xml"
                if sheet_name not in zf.namelist():
                    candidates = [n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml")]
                    if not candidates:
                        VehicleService._raise_erp("VEHICLE_IMPORT_ERROR", "未在 XLSX 中找到工作表")
                    sheet_name = sorted(candidates)[0]

                ws_root = ET.fromstring(zf.read(sheet_name))
                ns = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

                def col_idx(cell_ref: str) -> int:
                    letters = "".join(ch for ch in cell_ref if ch.isalpha())
                    idx = 0
                    for ch in letters:
                        idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
                    return max(0, idx - 1)

                matrix: List[List[str]] = []
                for row_el in ws_root.findall(".//a:sheetData/a:row", ns):
                    row_vals: Dict[int, str] = {}
                    max_col = -1
                    for c_el in row_el.findall("a:c", ns):
                        ref = c_el.attrib.get("r", "A1")
                        c_i = col_idx(ref)
                        max_col = max(max_col, c_i)
                        c_type = c_el.attrib.get("t")
                        v_el = c_el.find("a:v", ns)
                        is_el = c_el.find("a:is", ns)
                        val = ""
                        if c_type == "s" and v_el is not None and v_el.text is not None:
                            s_idx = int(v_el.text)
                            val = shared_strings[s_idx] if s_idx < len(shared_strings) else ""
                        elif c_type == "inlineStr" and is_el is not None:
                            val = "".join(t.text or "" for t in is_el.findall(".//a:t", ns))
                        elif v_el is not None and v_el.text is not None:
                            val = v_el.text
                        row_vals[c_i] = val
                    if max_col >= 0:
                        matrix.append([row_vals.get(i, "") for i in range(max_col + 1)])

                if len(matrix) < 2:
                    return []
                headers = [h.strip() for h in matrix[0]]
                records: List[Dict[str, Any]] = []
                for row_arr in matrix[1:]:
                    if not any(cell.strip() for cell in row_arr):
                        continue
                    rec = {headers[i]: (row_arr[i] if i < len(row_arr) else "") for i in range(len(headers)) if headers[i]}
                    records.append(rec)
                return records
        except ERPException:
            raise
        except Exception as exc:
            VehicleService._raise_erp("VEHICLE_IMPORT_ERROR", f"XLSX 解析失败: {exc}")

    @classmethod
    def import_applies(
        cls,
        db: Session,
        items: List[VehicleApplyImportItem],
        skip_duplicates: bool,
        current_user: User,
    ) -> Dict[str, Any]:
        cls.ensure_seed_data(db)
        vehicles_by_name = {
            v.vehicle_name: v
            for v in db.query(Vehicle).filter(Vehicle.is_deleted == False).all()
        }
        existing_nos = {r[0] for r in db.query(VehicleApply.apply_no).all() if r[0]}
        existing_titles = {r[0] for r in db.query(VehicleApply.data_title).all() if r[0]}

        imported_count = 0
        skipped_count = 0
        imported_nos: List[str] = []

        status_map = {
            "已生效": ("EFFECTIVE", "COMPLETED"),
            "EFFECTIVE": ("EFFECTIVE", "COMPLETED"),
            "进行中": ("IN_PROGRESS", "GUARD_CHECK"),
            "IN_PROGRESS": ("IN_PROGRESS", "GUARD_CHECK"),
            "草稿": ("DRAFT", "DRAFT"),
            "DRAFT": ("DRAFT", "DRAFT"),
            "已取消": ("CANCELLED", "CANCELLED"),
            "CANCELLED": ("CANCELLED", "CANCELLED"),
            "已驳回": ("REJECTED", "REJECTED"),
            "REJECTED": ("REJECTED", "REJECTED"),
        }

        for row in items:
            raw_no = (row.apply_no or "").strip()
            planned_start = cls._parse_dt(row.planned_start_time) or cls._parse_dt(row.created_at) or datetime.now()
            planned_return = cls._parse_dt(row.planned_return_time)
            applicant_name = (row.applicant_name or "").strip() or "未知员工"
            vehicle_name = (row.vehicle_name or "").strip() or None
            req_car_type = (row.requested_car_type or "").strip() or (
                vehicle_name if vehicle_name in ("微货", "货车(5吨)", "货车(10吨)") else "小车"
            )
            data_title = (row.data_title or "").strip() or cls._build_data_title(
                planned_start, applicant_name, vehicle_name or req_car_type
            )

            if skip_duplicates and ((raw_no and raw_no in existing_nos) or (not raw_no and data_title in existing_titles)):
                skipped_count += 1
                continue

            apply_no = raw_no if (raw_no and raw_no not in existing_nos) else cls.get_next_apply_no(db)
            existing_nos.add(apply_no)
            existing_titles.add(data_title)

            st_val, node_val = status_map.get((row.status or "已生效").strip(), ("EFFECTIVE", "COMPLETED"))
            veh = vehicles_by_name.get(vehicle_name or "")

            companions_val: List[Any] = []
            if isinstance(row.companions, list):
                companions_val = row.companions
            elif isinstance(row.companions, str) and row.companions.strip():
                companions_val = [c.strip() for c in re.split(r"[,，、;；]+", row.companions) if c.strip()]

            apply_obj = VehicleApply(
                apply_no=apply_no,
                data_title=data_title,
                applicant_name=applicant_name,
                department_name=row.department_name,
                passenger_count=row.passenger_count or "1人",
                companions=companions_val,
                apply_reason=row.apply_reason or "行政公差",
                other_reason=row.other_reason,
                trip_type=row.trip_type or "往返",
                requested_car_type=req_car_type,
                planned_start_time=planned_start,
                planned_return_time=planned_return,
                destination_region=row.destination_region,
                detailed_address=row.detailed_address,
                dept_opinion=row.dept_opinion,
                urgency_level=row.urgency_level,
                party_office_opinion=row.party_office_opinion,
                logistics_opinion=row.logistics_opinion,
                driver_name=row.driver_name,
                vehicle_id=veh.id if veh else None,
                vehicle_name=vehicle_name,
                dispatch_mode=row.dispatch_mode or "单独用车",
                actual_out_time=cls._parse_dt(row.actual_out_time),
                no_out_record=row.no_out_record or None,
                actual_return_time=cls._parse_dt(row.actual_return_time),
                no_return_record=row.no_return_record or None,
                temp_situation=row.temp_situation or None,
                special_explanation=row.special_explanation or None,
                current_node=node_val,
                status=st_val,
                is_imported=True,
                audit_trail=[
                    {
                        "node": "IMPORT",
                        "node_label": "氚云历史导入",
                        "operator": current_user.name,
                        "action": "IMPORTED",
                        "comment": f"从氚云台账导入 ({apply_no})",
                        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    }
                ],
                created_by=current_user.username,
                updated_by=current_user.username,
            )
            db.add(apply_obj)
            imported_count += 1
            imported_nos.append(apply_no)

        db.commit()
        return {
            "imported_count": imported_count,
            "skipped_count": skipped_count,
            "imported_nos": imported_nos,
        }

    @classmethod
    def export_applies_csv(cls, db: Session, status: Optional[str] = None) -> str:
        """导出带 UTF-8 BOM 的 CSV 台账（兼容 Excel 直接打开不乱码）"""
        items, _ = cls.list_applies(db, status=status, page=1, size=5000)
        buf = io.StringIO()
        headers = [
            "申请单号",
            "数据标题",
            "单据状态",
            "当前节点",
            "用车人",
            "用车部门",
            "用车人数",
            "随车人员",
            "用车事由",
            "其它事由",
            "行程类型",
            "拟申请车型",
            "计划用车时间",
            "计划返回时间",
            "目的地",
            "详细地址",
            "关联作业号",
            "用车部门意见",
            "用车等级",
            "党政办意见",
            "物保部意见",
            "驾驶员",
            "车辆",
            "车辆调配",
            "车辆外出时间",
            "无外出记录",
            "车辆返回时间",
            "无返回记录",
            "临时情况",
            "特殊情况说明（理想-ONE除外）",
        ]
        writer = csv.writer(buf)
        writer.writerow(headers)

        st_label = {
            "EFFECTIVE": "已生效",
            "IN_PROGRESS": "进行中",
            "DRAFT": "草稿",
            "CANCELLED": "已取消",
            "REJECTED": "已驳回",
        }
        for ap in items:
            companions_str = "、".join(
                c.get("name", str(c)) if isinstance(c, dict) else str(c) for c in (ap.companions or [])
            )
            writer.writerow(
                [
                    ap.apply_no,
                    ap.data_title,
                    st_label.get(ap.status, ap.status),
                    NODE_LABELS.get(ap.current_node, ap.current_node),
                    ap.applicant_name,
                    ap.department_name or "",
                    ap.passenger_count,
                    companions_str,
                    ap.apply_reason,
                    ap.other_reason or "",
                    ap.trip_type,
                    ap.requested_car_type,
                    ap.planned_start_time.strftime("%Y-%m-%d %H:%M:%S") if ap.planned_start_time else "",
                    ap.planned_return_time.strftime("%Y-%m-%d %H:%M:%S") if ap.planned_return_time else "",
                    ap.destination_region or "",
                    ap.detailed_address or "",
                    ap.job_no or "",
                    ap.dept_opinion or "",
                    ap.urgency_level or "",
                    ap.party_office_opinion or "",
                    ap.logistics_opinion or "",
                    ap.driver_name or "",
                    ap.vehicle_name or "",
                    ap.dispatch_mode or "",
                    ap.actual_out_time.strftime("%Y-%m-%d %H:%M:%S") if ap.actual_out_time else "",
                    ap.no_out_record or "",
                    ap.actual_return_time.strftime("%Y-%m-%d %H:%M:%S") if ap.actual_return_time else "",
                    ap.no_return_record or "",
                    ap.temp_situation or "",
                    ap.special_explanation or "",
                ]
            )
        return "\ufeff" + buf.getvalue()


vehicle_service = VehicleService()
