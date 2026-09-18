import random
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session, joinedload

from app.mes.errors import MESBusinessError, MESErrorCode
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.mes_m1 import (
    OperationExecution,
    OperationExecutionStatus,
    Traveler,
    TravelerStatus,
    WorkCenter,
)
from app.models.routing import RoutingHeader
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.mes_m1 import (
    KittingCheckResultOut,
    KittingItemDetail,
    OperationClockInRequest,
    OperationReportRequest,
    TravelerCreateRequest,
    WorkCenterCreate,
    WorkCenterUpdate,
)


class MESDispatchService:
    """
    第四期 MES 派工调度、齐套性预检与电子流转卡服务引擎
    对标西门子 Opcenter Execution Discrete 核心执行引擎
    """

    # ==================== 1. 工作中心 / 工位建模 ====================
    def create_work_center(self, db: Session, wc_in: WorkCenterCreate, operator: User) -> WorkCenter:
        exist = db.query(WorkCenter).filter(
            WorkCenter.center_code == wc_in.center_code.strip().upper(),
            WorkCenter.is_deleted == False,
        ).first()
        if exist:
            raise MESBusinessError(MESErrorCode.WORK_CENTER_CODE_EXISTS, f"工作中心编码 [{wc_in.center_code}] 已存在")

        wc = WorkCenter(
            center_code=wc_in.center_code.strip().upper(),
            center_name=wc_in.center_name.strip(),
            workshop=wc_in.workshop,
            work_center_type=wc_in.work_center_type,
            capacity_hours_per_day=wc_in.capacity_hours_per_day,
            default_operator_id=wc_in.default_operator_id,
            default_operator_name=wc_in.default_operator_name,
            bound_equipment_ids=wc_in.bound_equipment_ids or [],
            location_desc=wc_in.location_desc,
            sort_code=wc_in.sort_code,
            status=wc_in.status,
            notes=wc_in.notes,
            created_by=operator.name,
        )
        db.add(wc)
        db.commit()
        db.refresh(wc)
        return wc

    def list_work_centers(
        self,
        db: Session,
        workshop: Optional[str] = None,
        center_type: Optional[str] = None,
        keyword: Optional[str] = None,
        status: Optional[int] = None,
    ) -> List[WorkCenter]:
        query = db.query(WorkCenter).filter(WorkCenter.is_deleted == False)
        if workshop:
            query = query.filter(WorkCenter.workshop == workshop)
        if center_type:
            query = query.filter(WorkCenter.work_center_type == center_type)
        if status is not None:
            query = query.filter(WorkCenter.status == status)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter((WorkCenter.center_code.ilike(kw)) | (WorkCenter.center_name.ilike(kw)))
        return query.order_by(WorkCenter.sort_code.asc(), WorkCenter.id.asc()).all()

    def update_work_center(self, db: Session, wc_id: int, wc_in: WorkCenterUpdate, operator: User) -> WorkCenter:
        wc = db.query(WorkCenter).filter(WorkCenter.id == wc_id, WorkCenter.is_deleted == False).first()
        if not wc:
            raise MESBusinessError(MESErrorCode.WORK_CENTER_NOT_FOUND, f"工作中心 [ID: {wc_id}] 不存在")

        for k, v in wc_in.model_dump(exclude_unset=True).items():
            setattr(wc, k, v)
        wc.updated_by = operator.name
        db.commit()
        db.refresh(wc)
        return wc

    def delete_work_center(self, db: Session, wc_id: int, operator: User) -> bool:
        wc = db.query(WorkCenter).filter(WorkCenter.id == wc_id, WorkCenter.is_deleted == False).first()
        if not wc:
            raise MESBusinessError(MESErrorCode.WORK_CENTER_NOT_FOUND, f"工作中心 [ID: {wc_id}] 不存在")
        wc.is_deleted = True
        wc.updated_by = operator.name
        db.commit()
        return True

    # ==================== 2. 齐套性预检引擎 (Kitting Readiness Check) ====================
    def check_work_order_kitting(self, db: Session, work_order_id: int) -> KittingCheckResultOut:
        """
        派工前核心防呆：严格检查物料毛坯库存、标准件配件以及工程图纸/工艺是否 100% 齐套
        """
        wo = db.query(WorkOrder).options(joinedload(WorkOrder.material)).filter(
            WorkOrder.id == work_order_id,
            WorkOrder.is_deleted == False,
        ).first()
        if not wo:
            raise MESBusinessError(MESErrorCode.WORK_ORDER_NOT_READY, f"生产工单 [ID: {work_order_id}] 不存在")

        mat = wo.material
        rev: Optional[ItemRevision] = mat.current_revision if mat else None

        # 1. 图纸受控状态检查
        doc_ready = False
        doc_code = None
        doc_url = None
        if rev and rev.document:
            doc_ready = True
            doc_code = rev.document.doc_code
            doc_url = rev.drawing_url or (rev.doc_revision.file_path if rev.doc_revision else None)
        elif rev and rev.drawing_no:
            doc_ready = True
            doc_code = rev.drawing_no
            doc_url = rev.drawing_url

        # 2. 工艺路线就绪检查
        routing = db.query(RoutingHeader).filter(
            RoutingHeader.material_id == wo.material_id,
            RoutingHeader.is_deleted == False,
            RoutingHeader.status.in_(["RELEASED", "ACTIVE"]),
        ).order_by(RoutingHeader.is_current_effective.desc(), RoutingHeader.id.desc()).first()
        if not routing:
            routing = db.query(RoutingHeader).filter(
                RoutingHeader.material_id == wo.material_id,
                RoutingHeader.is_deleted == False,
                RoutingHeader.status != "OBSOLETE",
            ).order_by(RoutingHeader.id.desc()).first()
        routing_ready = routing is not None
        routing_name = routing.routing_name if routing else None

        # 3. BOM 装配物料齐套比对
        bom = db.query(BOMHeader).options(joinedload(BOMHeader.items).joinedload(BOMItem.child_material)).filter(
            BOMHeader.material_id == wo.material_id,
            BOMHeader.is_deleted == False,
            BOMHeader.status.in_(["RELEASED", "ACTIVE"]),
        ).order_by(BOMHeader.is_current_effective.desc(), BOMHeader.id.desc()).first()
        if not bom:
            bom = db.query(BOMHeader).options(joinedload(BOMHeader.items).joinedload(BOMItem.child_material)).filter(
                BOMHeader.material_id == wo.material_id,
                BOMHeader.is_deleted == False,
                BOMHeader.status != "OBSOLETE",
            ).order_by(BOMHeader.id.desc()).first()

        kitting_items: List[KittingItemDetail] = []
        items_total = 0
        items_ready = 0

        plan_qty = float(getattr(wo, "plan_qty", None) or getattr(wo, "quantity", 1.0) or 1.0)

        if bom and bom.items:
            for b_item in bom.items:
                if b_item.is_deleted:
                    continue
                c_mat = getattr(b_item, "child_material", None) or getattr(b_item, "material", None)
                if not c_mat:
                    continue
                items_total += 1
                req_qty = float(b_item.quantity or 1.0) * plan_qty
                
                # 获取实时在库库存
                c_rev = c_mat.current_revision
                c_stock = float(c_rev.stock_qty or 0.0) if c_rev else 0.0
                is_suff = c_stock >= req_qty
                if is_suff:
                    items_ready += 1

                cat = (c_mat.category or "WG").upper()
                wh_name = "成品库" if cat == "CP" else ("零件库" if cat in ["LJ", "BJ", "WX"] else "配套库")

                kitting_items.append(
                    KittingItemDetail(
                        material_id=c_mat.id,
                        material_code=c_mat.code,
                        material_name=c_mat.name,
                        category=cat,
                        required_qty=req_qty,
                        current_stock=c_stock,
                        warehouse_name=wh_name,
                        is_sufficient=is_suff,
                    )
                )

        # 综合判定
        is_fully_kitted = True
        summary_reasons = []
        if not doc_ready:
            is_fully_kitted = False
            summary_reasons.append("图纸尚未归档发放")
        if not routing_ready:
            is_fully_kitted = False
            summary_reasons.append("缺少有效受控工艺路线")
        if items_total > 0 and items_ready < items_total:
            is_fully_kitted = False
            shortage_count = items_total - items_ready
            summary_reasons.append(f"尚有 {shortage_count} 种零部件缺料")

        if is_fully_kitted:
            msg = "物料与技术资料 100% 齐套，满足工位开工派工要求！"
        else:
            msg = "齐套预警：" + "；".join(summary_reasons)

        job_no = getattr(wo, "job_no", None) or "T26012"

        return KittingCheckResultOut(
            work_order_id=wo.id,
            work_order_no=getattr(wo, "order_no", None) or getattr(wo, "work_order_no", f"WO-{wo.id}"),
            job_no=job_no,
            material_id=wo.material_id,
            material_code=mat.code if mat else "-",
            material_name=mat.name if mat else "-",
            drawing_ready=doc_ready,
            drawing_url=doc_url,
            drawing_code=doc_code,
            routing_ready=routing_ready,
            routing_name=routing_name,
            items_total=items_total,
            items_ready=items_ready,
            is_fully_kitted=is_fully_kitted,
            kitting_details=kitting_items,
            summary_message=msg,
        )

    # ==================== 3. 电子工单流转卡 (Traveler) 派发与冻结 ====================
    def generate_traveler_from_work_order(
        self,
        db: Session,
        req: TravelerCreateRequest,
        operator: User,
    ) -> Traveler:
        wo = db.query(WorkOrder).options(joinedload(WorkOrder.material)).filter(
            WorkOrder.id == req.work_order_id,
            WorkOrder.is_deleted == False,
        ).first()
        if not wo:
            raise MESBusinessError(MESErrorCode.WORK_ORDER_NOT_READY, f"工单 [ID: {req.work_order_id}] 不存在")

        # 检查是否已派发流转卡
        existing_trv = db.query(Traveler).filter(
            Traveler.work_order_id == wo.id,
            Traveler.is_deleted == False,
        ).first()
        if existing_trv:
            return existing_trv

        # 执行齐套性预检
        kitting_res = self.check_work_order_kitting(db, wo.id)
        if not kitting_res.is_fully_kitted and not req.force_release:
            raise MESBusinessError(
                MESErrorCode.KITTING_SHORTAGE_FORBIDDEN,
                f"工单未齐套，严禁派工下达车间！原因：{kitting_res.summary_message}",
            )

        # 检索受控工艺路线
        routing = db.query(RoutingHeader).options(joinedload(RoutingHeader.steps)).filter(
            RoutingHeader.material_id == wo.material_id,
            RoutingHeader.is_deleted == False,
            RoutingHeader.status.in_(["RELEASED", "ACTIVE"]),
        ).order_by(RoutingHeader.is_current_effective.desc(), RoutingHeader.id.desc()).first()
        if not routing or not routing.steps:
            routing = db.query(RoutingHeader).options(joinedload(RoutingHeader.steps)).filter(
                RoutingHeader.material_id == wo.material_id,
                RoutingHeader.is_deleted == False,
                RoutingHeader.status != "OBSOLETE",
            ).order_by(RoutingHeader.id.desc()).first()
        if not routing or not routing.steps:
            raise MESBusinessError(MESErrorCode.ROUTING_SNAPSHOT_MISSING, "工单所属物料未维护标准工艺路线工序")

        # 生成防碰撞流转卡号 TRV-YYYYMMDD-XXXX
        today_str = datetime.utcnow().strftime("%Y%m%d")
        rand_code = f"{random.randint(1000, 9999)}"
        traveler_no = f"TRV-{today_str}-{rand_code}"

        # 派生序列号 SN
        job_no = getattr(wo, "job_no", None) or "T26012"
        serial_no = req.serial_no
        if not serial_no:
            serial_no = f"{job_no}-{wo.material.code}-01" if wo.material else f"{job_no}-01"

        # 冻结工艺路线快照 (BOP Freeze)
        steps_sorted = sorted(routing.steps, key=lambda s: s.step_no)
        frozen_routing = []
        for s in steps_sorted:
            op_code = getattr(s, "op_code", None) or getattr(s, "step_code", None) or f"OP-{s.step_no}"
            op_name = getattr(s, "op_name", None) or getattr(s, "step_name", None) or f"工序-{s.step_no}"
            run_time = getattr(s, "run_time", None) or getattr(s, "standard_hours", 1.0)
            frozen_routing.append({
                "sequence": s.step_no,
                "operation_no": op_code,
                "operation_name": op_name,
                "description": s.description or "",
                "work_center_name": s.work_center or "机加车间",
                "standard_labor_hours": float(run_time or 1.0),
            })

        first_step = steps_sorted[0] if steps_sorted else None
        first_wc = db.query(WorkCenter).filter(WorkCenter.is_deleted == False).first()

        traveler = Traveler(
            traveler_no=traveler_no,
            work_order_id=wo.id,
            job_no=job_no,
            material_id=wo.material_id,
            serial_no=serial_no,
            planned_qty=float(getattr(wo, "plan_qty", None) or getattr(wo, "quantity", 1.0) or 1.0),
            completed_qty=0.0,
            scrap_qty=0.0,
            current_operation_seq=first_step.step_no if first_step else 10,
            current_work_center_id=first_wc.id if first_wc else None,
            kitting_status="READY" if kitting_res.is_fully_kitted else "SHORTAGE",
            kitting_details=kitting_res.model_dump(),
            frozen_routing_snapshot=frozen_routing,
            status=TravelerStatus.RELEASED.value,
            notes=req.notes or "工单排产已下达并冻结BOP快照",
            created_by=operator.name,
        )
        db.add(traveler)
        db.flush()

        # 生成工序执行计划记录
        for idx, step in enumerate(steps_sorted):
            op_code = getattr(step, "op_code", None) or getattr(step, "step_code", None) or f"OP-{step.step_no}"
            op_name = getattr(step, "op_name", None) or getattr(step, "step_name", None) or f"工序-{step.step_no}"
            run_time = getattr(step, "run_time", None) or getattr(step, "standard_hours", 1.0)
            op_exec = OperationExecution(
                traveler_id=traveler.id,
                sequence=step.step_no,
                operation_no=op_code,
                operation_name=op_name,
                work_center_id=first_wc.id if first_wc else None,
                standard_labor_hours=float(run_time or 1.0),
                planned_qty=traveler.planned_qty,
                good_qty=0.0,
                defect_qty=0.0,
                is_quality_gate=bool(getattr(step, "is_quality_gate", False)),
                quality_inspected=False,
                status=OperationExecutionStatus.PENDING.value,
                created_by=operator.name,
            )
            db.add(op_exec)

        # 联动更新生产工单状态
        wo.status = "IN_PROGRESS"
        wo.updated_by = operator.name

        db.commit()
        db.refresh(traveler)
        return traveler

    def list_travelers(
        self,
        db: Session,
        job_no: Optional[str] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Dict[str, Any]:
        query = db.query(Traveler).options(
            joinedload(Traveler.material),
            joinedload(Traveler.work_order),
            joinedload(Traveler.current_work_center),
        ).filter(Traveler.is_deleted == False)

        if job_no:
            query = query.filter(Traveler.job_no == job_no.strip())
        if status:
            query = query.filter(Traveler.status == status)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                (Traveler.traveler_no.ilike(kw)) |
                (Traveler.serial_no.ilike(kw)) |
                (Traveler.job_no.ilike(kw))
            )

        total = query.count()
        items = query.order_by(Traveler.id.desc()).offset((page - 1) * size).limit(size).all()
        return {"items": items, "total": total, "page": page, "size": size}

    def get_traveler_detail(self, db: Session, traveler_id: int) -> Traveler:
        trv = db.query(Traveler).options(
            joinedload(Traveler.material).joinedload(Material.current_revision),
            joinedload(Traveler.work_order),
            joinedload(Traveler.current_work_center),
            joinedload(Traveler.executions),
        ).filter(Traveler.id == traveler_id, Traveler.is_deleted == False).first()
        if not trv:
            raise MESBusinessError(MESErrorCode.TRAVELER_NOT_FOUND, f"流转卡 [ID: {traveler_id}] 不存在")
        return trv

    # ==================== 4. 工序开工与完工报工过站 ====================
    def clock_in_operation(
        self,
        db: Session,
        execution_id: int,
        req: OperationClockInRequest,
        operator: User,
    ) -> OperationExecution:
        op_exec = db.query(OperationExecution).options(joinedload(OperationExecution.traveler)).filter(
            OperationExecution.id == execution_id,
            OperationExecution.is_deleted == False,
        ).first()
        if not op_exec:
            raise MESBusinessError(MESErrorCode.OPERATION_EXEC_NOT_FOUND, f"工序执行记录 [ID: {execution_id}] 不存在")

        op_exec.clock_in_time = datetime.utcnow()
        op_exec.status = OperationExecutionStatus.IN_PROGRESS.value
        op_exec.operator_id = req.operator_id or operator.id
        op_exec.operator_name = req.operator_name or operator.name
        if req.work_center_id:
            op_exec.work_center_id = req.work_center_id
        if req.equipment_id:
            op_exec.equipment_id = req.equipment_id

        # 推进流转卡状态
        trv = op_exec.traveler
        if trv:
            trv.status = TravelerStatus.IN_PROGRESS.value
            trv.current_operation_seq = op_exec.sequence

        db.commit()
        db.refresh(op_exec)
        return op_exec

    def report_operation_completion(
        self,
        db: Session,
        execution_id: int,
        req: OperationReportRequest,
        operator: User,
    ) -> OperationExecution:
        op_exec = db.query(OperationExecution).options(joinedload(OperationExecution.traveler)).filter(
            OperationExecution.id == execution_id,
            OperationExecution.is_deleted == False,
        ).first()
        if not op_exec:
            raise MESBusinessError(MESErrorCode.OPERATION_EXEC_NOT_FOUND, f"工序执行记录 [ID: {execution_id}] 不存在")

        # 质量门禁 (Quality Gate) 拦截校验：关键工序必须质检人员签署合格后方可放行过站
        if op_exec.is_quality_gate and not op_exec.quality_inspected:
            raise MESBusinessError(
                MESErrorCode.QUALITY_GATE_INTERLOCKED,
                f"工序 [{op_exec.operation_no} - {op_exec.operation_name}] 为关键质量门禁工序，必须质检人员签署检验合格后方可放行完工过站！"
            )

        now = datetime.utcnow()
        op_exec.clock_out_time = now

        # 计算实际工时
        if req.actual_runtime_mins is not None:
            op_exec.runtime_mins = req.actual_runtime_mins
        elif op_exec.clock_in_time:
            diff_mins = max(1.0, round((now - op_exec.clock_in_time).total_seconds() / 60.0, 1))
            op_exec.runtime_mins = diff_mins
        else:
            op_exec.runtime_mins = op_exec.standard_labor_hours * 60.0

        op_exec.setup_time_mins = req.setup_time_mins or 0.0
        op_exec.good_qty = req.good_qty
        op_exec.defect_qty = req.defect_qty
        op_exec.status = OperationExecutionStatus.COMPLETED.value
        if req.notes:
            op_exec.notes = req.notes

        trv = op_exec.traveler
        if trv:
            # 查找所有后续工序
            all_execs = db.query(OperationExecution).filter(
                OperationExecution.traveler_id == trv.id,
                OperationExecution.is_deleted == False,
            ).order_by(OperationExecution.sequence.asc()).all()

            # 寻找下一道待执行工序
            next_op = None
            all_done = True
            for it in all_execs:
                if it.sequence > op_exec.sequence:
                    if next_op is None:
                        next_op = it
                if it.status != OperationExecutionStatus.COMPLETED.value and it.id != op_exec.id:
                    all_done = False

            if all_done:
                trv.status = TravelerStatus.COMPLETED.value
                trv.completed_qty = req.good_qty
                # 工单完工联动
                wo = db.query(WorkOrder).filter(WorkOrder.id == trv.work_order_id).first()
                if wo:
                    wo.status = "COMPLETED"
            elif next_op:
                trv.current_operation_seq = next_op.sequence
                trv.current_work_center_id = next_op.work_center_id or trv.current_work_center_id

        db.commit()
        db.refresh(op_exec)
        return op_exec


mes_dispatch_service = MESDispatchService()
