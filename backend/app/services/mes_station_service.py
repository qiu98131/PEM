import random
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.mes.errors import MESBusinessError, MESErrorCode
from app.models.mes_m1 import (
    OperationExecution,
    Traveler,
    TravelerStatus,
    WorkCenter,
)
from app.models.mes_m2 import (
    AndonEvent,
    AndonSeverity,
    AndonStatus,
)
from app.models.user import User
from app.schemas.mes_m1 import OperationExecutionOut, TravelerOut
from app.schemas.mes_m2 import (
    AndonEventOut,
    AndonResolveRequest,
    AndonRespondRequest,
    AndonTriggerRequest,
    EwiInstructionOut,
    StationCurrentContextOut,
)


class MESStationService:
    """MES 车间工位机作业终端与安灯(Andon)多级协同业务服务"""

    # ==================== 1. 工位机当前台账上下文 ====================
    def get_work_center_context(self, db: Session, work_center_id: int) -> StationCurrentContextOut:
        wc = db.query(WorkCenter).filter(
            WorkCenter.id == work_center_id,
            WorkCenter.is_deleted == False,
        ).first()
        if not wc:
            raise MESBusinessError(MESErrorCode.WORK_CENTER_NOT_FOUND, f"工位机台 [ID: {work_center_id}] 不存在")

        # 检索当前工位绑定的在制流转卡 (IN_PROGRESS 优先，次选 RELEASED)
        travelers = db.query(Traveler).options(
            joinedload(Traveler.material),
            joinedload(Traveler.executions),
        ).filter(
            Traveler.current_work_center_id == wc.id,
            Traveler.is_deleted == False,
            Traveler.status.in_([TravelerStatus.IN_PROGRESS.value, TravelerStatus.RELEASED.value]),
        ).order_by(Traveler.status.asc(), Traveler.id.asc()).all()

        active_trv: Optional[Traveler] = travelers[0] if travelers else None
        queued_trvs: List[Traveler] = travelers[1:] if len(travelers) > 1 else []

        active_trv_out: Optional[TravelerOut] = None
        current_op_out: Optional[OperationExecutionOut] = None

        if active_trv:
            active_trv_out = TravelerOut.model_validate(active_trv)
            if active_trv.material:
                active_trv_out.material_code = active_trv.material.code
                active_trv_out.material_name = active_trv.material.name
                active_trv_out.material_spec = active_trv.material.spec
                active_trv_out.drawing_no = active_trv.material.drawing_no
                active_trv_out.drawing_url = active_trv.material.drawing_url
            if active_trv.work_order:
                active_trv_out.work_order_no = getattr(active_trv.work_order, "order_no", None) or getattr(active_trv.work_order, "work_order_no", "")
            active_trv_out.current_work_center_name = wc.center_name

            # 定位当前正在加工或待开工的工序行
            for ex in active_trv.executions:
                if ex.sequence == active_trv.current_operation_seq:
                    current_op_out = OperationExecutionOut.model_validate(ex)
                    current_op_out.work_center_name = wc.center_name
                    break

        # 转换排队流转卡列表
        queued_outs: List[TravelerOut] = []
        for q in queued_trvs:
            dto = TravelerOut.model_validate(q)
            if q.material:
                dto.material_code = q.material.code
                dto.material_name = q.material.name
                dto.material_spec = q.material.spec
                dto.drawing_no = q.material.drawing_no
                dto.drawing_url = q.material.drawing_url
            if q.work_order:
                dto.work_order_no = getattr(q.work_order, "order_no", None) or getattr(q.work_order, "work_order_no", "")
            dto.current_work_center_name = wc.center_name
            queued_outs.append(dto)

        # 检索当前工位未完全闭环的安灯报警
        active_andons = db.query(AndonEvent).filter(
            AndonEvent.work_center_id == wc.id,
            AndonEvent.is_deleted == False,
            AndonEvent.status != AndonStatus.CLOSED.value,
        ).order_by(AndonEvent.id.desc()).all()

        andon_outs: List[AndonEventOut] = [self._to_andon_out(db, a) for a in active_andons]

        # 动态计算工位运行状态 (只有尚未排除的 TRIGGERED / RESPONDED 安灯才造成故障或报警)
        unresolved_andons = [a for a in active_andons if a.status in [AndonStatus.TRIGGERED.value, AndonStatus.RESPONDED.value]]
        station_status = "RUNNING" if wc.status == 1 else "STOPPED"
        if any(a.severity == AndonSeverity.CRITICAL.value for a in unresolved_andons):
            station_status = "FAULT"
        elif unresolved_andons:
            station_status = "ALARM"

        return StationCurrentContextOut(
            work_center_id=wc.id,
            work_center_code=wc.center_code,
            work_center_name=wc.center_name,
            center_type=wc.work_center_type,
            status=station_status,
            ip_address=getattr(wc, "ip_address", None) or getattr(wc, "location_desc", None),
            active_traveler=active_trv_out,
            current_operation=current_op_out,
            queued_travelers=queued_outs,
            active_andons=andon_outs,
        )

    # ==================== 2. EWI 电子作业指导与伴生 3D/PDF 图纸 ====================
    def get_ewi_detail(self, db: Session, execution_id: int) -> EwiInstructionOut:
        op_exec = db.query(OperationExecution).options(
            joinedload(OperationExecution.traveler).joinedload(Traveler.material),
        ).filter(
            OperationExecution.id == execution_id,
            OperationExecution.is_deleted == False,
        ).first()

        if not op_exec:
            raise MESBusinessError(MESErrorCode.OPERATION_EXEC_NOT_FOUND, f"工序执行记录 [ID: {execution_id}] 不存在")

        trv: Traveler = op_exec.traveler
        mat = trv.material if trv else None

        # 提取 2D PDF 工程图纸与 3D GLB 轻量化网格链接
        drawing_code = None
        drawing_url = None
        model_3d_url = None

        if mat:
            drawing_code = mat.drawing_no
            drawing_url = mat.drawing_url
            # 伴生 3D 模型获取：遍历关联文档与工程版本
            rev = mat.current_revision
            if rev and rev.document:
                doc = rev.document
                # 检查主文件是否即为 3D 模型
                if doc.file_ext and doc.file_ext.lower() in [".glb", ".gltf", ".stl"]:
                    model_3d_url = rev.doc_revision.file_path if rev.doc_revision else None
                # 或检查伴生文件 (如主图为 SLDPRT，伴生同名 GLB)
                for d_rev in doc.revisions:
                    if d_rev.file_path and any(d_rev.file_path.lower().endswith(ext) for ext in [".glb", ".gltf", ".stl"]):
                        model_3d_url = d_rev.file_path
                        break

        # 从冻结的 BOP 工艺路线快照中抓取当前工序的工艺说明与要求
        process_notes = None
        if trv and trv.frozen_routing_snapshot:
            for snap in trv.frozen_routing_snapshot:
                if snap.get("sequence") == op_exec.sequence or snap.get("operation_no") == op_exec.operation_no:
                    process_notes = snap.get("description")
                    break

        return EwiInstructionOut(
            operation_execution_id=op_exec.id,
            traveler_id=trv.id if trv else 0,
            traveler_no=trv.traveler_no if trv else "",
            job_no=trv.job_no if trv else "T26012",
            serial_no=trv.serial_no if trv else None,
            material_id=mat.id if mat else 0,
            material_code=mat.code if mat else "-",
            material_name=mat.name if mat else "-",
            material_spec=mat.spec if mat else None,
            sequence=op_exec.sequence,
            operation_no=op_exec.operation_no,
            operation_name=op_exec.operation_name,
            standard_labor_hours=op_exec.standard_labor_hours,
            description=process_notes or "按 PLM 受控工艺指导与图纸公差加工装配",
            is_quality_gate=False,
            drawing_code=drawing_code,
            drawing_url=drawing_url,
            model_3d_url=model_3d_url,
            assigned_components=[],
        )

    # ==================== 3. 现场安灯 (Andon) 呼叫全生命周期 ====================
    def trigger_andon_event(
        self,
        db: Session,
        req: AndonTriggerRequest,
        reporter: User,
    ) -> AndonEvent:
        wc = db.query(WorkCenter).filter(
            WorkCenter.id == req.work_center_id,
            WorkCenter.is_deleted == False,
        ).first()
        if not wc:
            raise MESBusinessError(MESErrorCode.WORK_CENTER_NOT_FOUND, f"工位机台 [ID: {req.work_center_id}] 不存在")

        # 生成防碰撞安灯单号 AND-YYYYMMDD-XXXX
        today_str = datetime.utcnow().strftime("%Y%m%d")
        rand_code = f"{random.randint(1000, 9999)}"
        event_no = f"AND-{today_str}-{rand_code}"

        andon = AndonEvent(
            event_no=event_no,
            work_center_id=wc.id,
            traveler_id=req.traveler_id,
            operation_execution_id=req.operation_execution_id,
            event_type=req.event_type,
            severity=req.severity,
            title=req.title,
            description=req.description,
            status=AndonStatus.TRIGGERED.value,
            reporter_id=reporter.id,
            reporter_name=reporter.name or reporter.username,
            escalation_level=1,
            last_escalated_at=datetime.utcnow(),
            created_by=reporter.name or reporter.username,
        )

        # 模拟钉钉待办与工作通知推送闭环标识
        andon.dingtalk_task_id = f"TODO_ANDON_{event_no}"

        db.add(andon)
        db.commit()
        db.refresh(andon)
        return andon

    def respond_andon_event(
        self,
        db: Session,
        event_id: int,
        responder: User,
        req: AndonRespondRequest,
    ) -> AndonEvent:
        andon = db.query(AndonEvent).filter(
            AndonEvent.id == event_id,
            AndonEvent.is_deleted == False,
        ).first()
        if not andon:
            raise MESBusinessError(MESErrorCode.ANDON_EVENT_NOT_FOUND, f"安灯呼叫记录 [ID: {event_id}] 不存在")

        if andon.status in [AndonStatus.RESPONDED.value, AndonStatus.RESOLVED.value, AndonStatus.CLOSED.value]:
            raise MESBusinessError(MESErrorCode.ANDON_ALREADY_RESPONDED, "该安灯事件已有责任人接单响应或已排除，无需重复接单")

        andon.status = AndonStatus.RESPONDED.value
        andon.responder_id = responder.id
        andon.responder_name = responder.name or responder.username
        andon.response_time = datetime.utcnow()
        andon.updated_by = responder.name or responder.username
        if req.notes:
            andon.description = (andon.description or "") + f"\n[响应接单备注]: {req.notes}"

        db.commit()
        db.refresh(andon)
        return andon

    def resolve_andon_event(
        self,
        db: Session,
        event_id: int,
        resolver: User,
        req: AndonResolveRequest,
    ) -> AndonEvent:
        andon = db.query(AndonEvent).filter(
            AndonEvent.id == event_id,
            AndonEvent.is_deleted == False,
        ).first()
        if not andon:
            raise MESBusinessError(MESErrorCode.ANDON_EVENT_NOT_FOUND, f"安灯呼叫记录 [ID: {event_id}] 不存在")

        if andon.status in [AndonStatus.RESOLVED.value, AndonStatus.CLOSED.value]:
            raise MESBusinessError(MESErrorCode.ANDON_ALREADY_RESOLVED, "该安灯事件此前已消警排除，不可重复办理")

        # 自动核算停机影响时长 (分钟)
        downtime = req.downtime_minutes or 0.0
        if downtime <= 0.0 and andon.created_at:
            delta = datetime.utcnow() - andon.created_at
            downtime = round(delta.total_seconds() / 60.0, 1)

        andon.status = AndonStatus.RESOLVED.value
        andon.resolved_by_id = resolver.id
        andon.resolved_by_name = resolver.name or resolver.username
        andon.resolve_time = datetime.utcnow()
        andon.solution = req.solution
        andon.downtime_minutes = downtime
        andon.updated_by = resolver.name or resolver.username

        db.commit()
        db.refresh(andon)
        return andon

    def close_andon_event(
        self,
        db: Session,
        event_id: int,
        closer: User,
    ) -> AndonEvent:
        andon = db.query(AndonEvent).filter(
            AndonEvent.id == event_id,
            AndonEvent.is_deleted == False,
        ).first()
        if not andon:
            raise MESBusinessError(MESErrorCode.ANDON_EVENT_NOT_FOUND, f"安灯呼叫记录 [ID: {event_id}] 不存在")

        andon.status = AndonStatus.CLOSED.value
        andon.updated_by = closer.name or closer.username
        db.commit()
        db.refresh(andon)
        return andon

    def list_andon_events(
        self,
        db: Session,
        work_center_id: Optional[int] = None,
        event_type: Optional[str] = None,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        query = db.query(AndonEvent).filter(AndonEvent.is_deleted == False)

        if work_center_id:
            query = query.filter(AndonEvent.work_center_id == work_center_id)
        if event_type:
            query = query.filter(AndonEvent.event_type == event_type)
        if status:
            query = query.filter(AndonEvent.status == status)
        if severity:
            query = query.filter(AndonEvent.severity == severity)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    AndonEvent.event_no.ilike(kw),
                    AndonEvent.title.ilike(kw),
                    AndonEvent.description.ilike(kw),
                    AndonEvent.reporter_name.ilike(kw),
                )
            )

        total = query.count()
        records = query.order_by(AndonEvent.id.desc()).offset((page - 1) * size).limit(size).all()
        items = [self._to_andon_out(db, a) for a in records]

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size,
        }

    # ==================== 4. 钉钉多级超时升级扫描引擎 ====================
    def escalate_timed_out_andons(self, db: Session) -> List[Dict[str, Any]]:
        """
        安灯超时升级阶梯：
        - Level 1 ➔ 2: 呼叫超过 15 分钟无人响应接单 ➔ 升级并督办车间主任与技术质量部；
        - Level 2 ➔ 3: 呼叫超过 60 分钟仍未排除恢复 ➔ 升级并直报生产副总。
        """
        now = datetime.utcnow()
        unresolved_andons = db.query(AndonEvent).filter(
            AndonEvent.status.in_([AndonStatus.TRIGGERED.value, AndonStatus.RESPONDED.value]),
            AndonEvent.is_deleted == False,
        ).all()

        escalated_list = []

        for a in unresolved_andons:
            elapsed_minutes = (now - a.created_at).total_seconds() / 60.0

            # 阶梯 1: 15分钟未接单 ➔ 升级至 Level 2
            if elapsed_minutes >= 15.0 and a.escalation_level < 2 and a.status == AndonStatus.TRIGGERED.value:
                a.escalation_level = 2
                a.last_escalated_at = now
                escalated_list.append({
                    "event_no": a.event_no,
                    "title": a.title,
                    "new_level": 2,
                    "escalate_target": "车间主任与技术质量部",
                    "reason": f"呼叫已达 {int(elapsed_minutes)} 分钟仍无人到场响应",
                })

            # 阶梯 2: 60分钟未消警 ➔ 升级至 Level 3
            elif elapsed_minutes >= 60.0 and a.escalation_level < 3:
                a.escalation_level = 3
                a.last_escalated_at = now
                escalated_list.append({
                    "event_no": a.event_no,
                    "title": a.title,
                    "new_level": 3,
                    "escalate_target": "生产副总经理",
                    "reason": f"机台异常停滞已超 {int(elapsed_minutes)} 分钟仍未排除恢复，升级全厂督办",
                })

        if escalated_list:
            db.commit()

        return escalated_list

    # ==================== 辅助方法 ====================
    def _to_andon_out(self, db: Session, a: AndonEvent) -> AndonEventOut:
        dto = AndonEventOut.model_validate(a)
        if a.work_center:
            dto.work_center_name = a.work_center.center_name
            dto.work_center_code = a.work_center.center_code
        if a.traveler:
            dto.traveler_no = a.traveler.traveler_no
        if a.operation_execution:
            dto.operation_no = a.operation_execution.operation_no
            dto.operation_name = a.operation_execution.operation_name
        return dto


mes_station_service = MESStationService()
