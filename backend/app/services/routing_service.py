from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import PLMException
from app.models.bom import BOMHeader, BOMItem
from app.models.material import Material
from app.models.routing import RoutingHeader, RoutingStep, RoutingStepMaterial
from app.schemas.routing import (
    RoutingAllocationCheckItem,
    RoutingAllocationCheckResult,
    RoutingHeaderCreate,
    RoutingHeaderUpdate,
    RoutingReviseRequest,
    RoutingStepCreate,
    RoutingStepMaterialAssignRequest,
    RoutingStepUpdate,
)


class RoutingService:
    """
    PLM CAPP 工艺路线与工时定额服务类
    负责工艺路线生命周期、工序排布、工位物料分配与工时定额汇总
    """

    @classmethod
    def recalculate_totals(cls, db: Session, routing_id: int) -> Tuple[float, float]:
        """重新汇总计算工艺路线的准备工时总计与单件加工工时总计"""
        res = db.execute(
            select(
                func.coalesce(func.sum(RoutingStep.setup_time), 0.0),
                func.coalesce(func.sum(RoutingStep.run_time), 0.0),
            ).where(
                RoutingStep.routing_id == routing_id,
                RoutingStep.is_deleted.is_(False),
            )
        ).first()
        setup_total, run_total = (res[0], res[1]) if res else (0.0, 0.0)

        routing = db.get(RoutingHeader, routing_id)
        if routing:
            routing.total_setup_time = round(float(setup_total), 2)
            routing.total_run_time = round(float(run_total), 2)
            db.flush()
        return routing.total_setup_time, routing.total_run_time

    @classmethod
    def get_routing_list(
        cls,
        db: Session,
        page: int = 1,
        size: int = 20,
        material_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        is_current_effective: Optional[bool] = None,
    ) -> Tuple[List[Dict[str, Any]], int]:
        """分页查询工艺路线列表"""
        stmt = (
            select(RoutingHeader)
            .options(selectinload(RoutingHeader.material), selectinload(RoutingHeader.bom))
            .where(RoutingHeader.is_deleted.is_(False))
        )

        if material_id:
            stmt = stmt.where(RoutingHeader.material_id == material_id)
        if status:
            stmt = stmt.where(RoutingHeader.status == status)
        if is_current_effective is not None:
            stmt = stmt.where(RoutingHeader.is_current_effective == is_current_effective)
        if keyword:
            kw = f"%{keyword.strip()}%"
            stmt = stmt.where(
                (RoutingHeader.routing_code.ilike(kw))
                | (RoutingHeader.routing_name.ilike(kw))
            )

        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        stmt = stmt.order_by(RoutingHeader.is_current_effective.desc(), RoutingHeader.id.desc())
        stmt = stmt.offset((page - 1) * size).limit(size)

        rows = db.execute(stmt).scalars().all()
        results = [cls._serialize_header(r) for r in rows]
        return results, total

    @classmethod
    def get_routing_detail(cls, db: Session, routing_id: int) -> Dict[str, Any]:
        """获取工艺路线全貌 (包含工序步骤与各工序已分配物料)"""
        stmt = (
            select(RoutingHeader)
            .options(
                selectinload(RoutingHeader.material),
                selectinload(RoutingHeader.bom),
                selectinload(RoutingHeader.steps)
                .selectinload(RoutingStep.materials)
                .selectinload(RoutingStepMaterial.bom_item)
                .selectinload(BOMItem.child_material),
            )
            .where(RoutingHeader.id == routing_id, RoutingHeader.is_deleted.is_(False))
        )
        routing = db.execute(stmt).scalars().first()
        if not routing:
            raise PLMException(code=20002, message=f"未找到ID为 {routing_id} 的工艺路线记录")

        return cls._serialize_header(routing, include_steps=True)

    @classmethod
    def create_routing(cls, db: Session, req: RoutingHeaderCreate, operator: str = "system") -> Dict[str, Any]:
        """创建新工艺路线 (初始状态为 DRAFT)"""
        mat = db.get(Material, req.material_id)
        if not mat or mat.is_deleted:
            raise PLMException(code=20001, message=f"指定的加工/装配母件物料ID {req.material_id} 不存在")

        # 校验同一母件下版本唯一性
        exist_ver = db.scalar(
            select(RoutingHeader).where(
                RoutingHeader.material_id == req.material_id,
                RoutingHeader.version == req.version,
                RoutingHeader.is_deleted.is_(False),
            )
        )
        if exist_ver:
            raise PLMException(code=20003, message=f"母件物料 [{mat.code}] 已存在版本为 {req.version} 的工艺路线，禁止重复创建")

        exist_code = db.scalar(
            select(RoutingHeader).where(
                RoutingHeader.routing_code == req.routing_code,
                RoutingHeader.is_deleted.is_(False),
            )
        )
        if exist_code:
            raise PLMException(code=20003, message=f"工艺路线编号 [{req.routing_code}] 已被占用，请更换")

        if req.bom_id:
            bom = db.get(BOMHeader, req.bom_id)
            if not bom or bom.is_deleted:
                raise PLMException(code=20002, message=f"指定的关联BOM ID {req.bom_id} 不存在")

        routing = RoutingHeader(
            material_id=req.material_id,
            bom_id=req.bom_id,
            routing_code=req.routing_code,
            routing_name=req.routing_name,
            version=req.version,
            status="DRAFT",
            is_current_effective=False,
            total_setup_time=0.0,
            total_run_time=0.0,
            notes=req.notes,
            created_by=operator,
            updated_by=operator,
        )
        db.add(routing)
        db.flush()

        # 录入初始工步
        if req.steps:
            for s_in in req.steps:
                step = RoutingStep(
                    routing_id=routing.id,
                    step_no=s_in.step_no,
                    operation_id=s_in.operation_id,
                    op_code=s_in.op_code,
                    op_name=s_in.op_name,
                    work_center=s_in.work_center,
                    setup_time=s_in.setup_time,
                    run_time=s_in.run_time,
                    is_quality_gate=s_in.is_quality_gate,
                    sop_document_id=s_in.sop_document_id,
                    description=s_in.description,
                    created_by=operator,
                    updated_by=operator,
                )
                db.add(step)
            db.flush()

        cls.recalculate_totals(db, routing.id)
        db.commit()
        return cls.get_routing_detail(db, routing.id)

    @classmethod
    def update_routing(cls, db: Session, routing_id: int, req: RoutingHeaderUpdate, operator: str = "system") -> Dict[str, Any]:
        """修改工艺路线基本信息 (已发布不可修改关联BOM)"""
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")

        if routing.status == "RELEASED" and req.bom_id and req.bom_id != routing.bom_id:
            raise PLMException(code=20005, message="已发布生效的工艺路线不允许变更绑定的BOM；如需调整请执行【改版升版】")

        if req.routing_name is not None:
            routing.routing_name = req.routing_name
        if req.bom_id is not None:
            if req.bom_id > 0:
                bom = db.get(BOMHeader, req.bom_id)
                if not bom or bom.is_deleted:
                    raise PLMException(code=20002, message="指定绑定的BOM不存在")
                routing.bom_id = req.bom_id
            else:
                routing.bom_id = None
        if req.notes is not None:
            routing.notes = req.notes

        routing.updated_by = operator
        db.commit()
        return cls.get_routing_detail(db, routing.id)

    @classmethod
    def add_routing_step(cls, db: Session, routing_id: int, req: RoutingStepCreate, operator: str = "system") -> Dict[str, Any]:
        """添加工序步骤"""
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")
        if routing.status == "RELEASED":
            raise PLMException(code=20005, message="已发布生效的工艺路线已物理锁定，禁止直接新增工步；请走【改版升版】流程")

        step = RoutingStep(
            routing_id=routing.id,
            step_no=req.step_no,
            operation_id=req.operation_id,
            op_code=req.op_code,
            op_name=req.op_name,
            work_center=req.work_center,
            setup_time=req.setup_time,
            run_time=req.run_time,
            is_quality_gate=req.is_quality_gate,
            sop_document_id=req.sop_document_id,
            description=req.description,
            created_by=operator,
            updated_by=operator,
        )
        db.add(step)
        db.flush()
        cls.recalculate_totals(db, routing.id)
        db.commit()
        return cls.get_routing_detail(db, routing.id)

    @classmethod
    def update_routing_step(cls, db: Session, routing_id: int, step_id: int, req: RoutingStepUpdate, operator: str = "system") -> Dict[str, Any]:
        """修改工序步骤"""
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")
        if routing.status == "RELEASED":
            raise PLMException(code=20005, message="已发布生效的工艺路线已物理锁定，禁止直接修改工序参数；请执行【改版升版】")

        step = db.get(RoutingStep, step_id)
        if not step or step.is_deleted or step.routing_id != routing_id:
            raise PLMException(code=20002, message="指定的工步不存在")

        if req.step_no is not None:
            step.step_no = req.step_no
        if req.operation_id is not None:
            step.operation_id = req.operation_id
        if req.op_code is not None:
            step.op_code = req.op_code
        if req.op_name is not None:
            step.op_name = req.op_name
        if req.work_center is not None:
            step.work_center = req.work_center
        if req.setup_time is not None:
            step.setup_time = req.setup_time
        if req.run_time is not None:
            step.run_time = req.run_time
        if req.is_quality_gate is not None:
            step.is_quality_gate = req.is_quality_gate
        if req.sop_document_id is not None:
            step.sop_document_id = req.sop_document_id
        if req.description is not None:
            step.description = req.description

        step.updated_by = operator
        db.flush()
        cls.recalculate_totals(db, routing_id)
        db.commit()
        return cls.get_routing_detail(db, routing_id)

    @classmethod
    def delete_routing_step(cls, db: Session, routing_id: int, step_id: int) -> Dict[str, Any]:
        """删除工序步骤"""
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")
        if routing.status == "RELEASED":
            raise PLMException(code=20005, message="已发布生效的工艺路线已物理锁定，禁止删除工序")

        step = db.get(RoutingStep, step_id)
        if not step or step.is_deleted or step.routing_id != routing_id:
            raise PLMException(code=20002, message="指定的工序步骤不存在")

        step.is_deleted = True
        # 软删除该工步上的所有物料分配
        for mat_alloc in step.materials:
            mat_alloc.is_deleted = True

        db.flush()
        cls.recalculate_totals(db, routing_id)
        db.commit()
        return cls.get_routing_detail(db, routing_id)

    @classmethod
    def assign_step_materials(
        cls,
        db: Session,
        routing_id: int,
        step_id: int,
        req: RoutingStepMaterialAssignRequest,
        operator: str = "system",
    ) -> Dict[str, Any]:
        """
        工步物料分配 (Component Allocation)
        支持批量更新该工步所装配消耗的 MBOM 零部件
        """
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")
        if routing.status == "RELEASED":
            raise PLMException(code=20005, message="已发布生效的工艺路线禁止直接修改装配物料指派")

        step = db.get(RoutingStep, step_id)
        if not step or step.is_deleted or step.routing_id != routing_id:
            raise PLMException(code=20002, message="工序步骤不存在")

        if not routing.bom_id:
            raise PLMException(code=20004, message="当前工艺路线未绑定任何MBOM，无法执行工位物料分配")

        # 验证所有 bom_item_id 确实归属于当前绑定的 BOM
        valid_bom_items = {
            item.id: item
            for item in db.execute(
                select(BOMItem).where(
                    BOMItem.bom_id == routing.bom_id,
                    BOMItem.is_deleted.is_(False),
                )
            ).scalars().all()
        }

        # 清理当前工步现存的分配
        existing_allocs = db.execute(
            select(RoutingStepMaterial).where(
                RoutingStepMaterial.routing_step_id == step_id,
                RoutingStepMaterial.is_deleted.is_(False),
            )
        ).scalars().all()
        for ea in existing_allocs:
            ea.is_deleted = True
        db.flush()

        # 插入新的分配行
        for item_in in req.materials:
            if item_in.bom_item_id not in valid_bom_items:
                raise PLMException(code=20001, message=f"BOM装配行ID {item_in.bom_item_id} 不属于当前工艺路线绑定的BOM")
            b_item = valid_bom_items[item_in.bom_item_id]
            if item_in.allocated_qty > b_item.quantity:
                raise PLMException(
                    code=20001,
                    message=f"工位分配数量 ({item_in.allocated_qty}) 超出MBOM总装定额 ({b_item.quantity})",
                )

            alloc = RoutingStepMaterial(
                routing_step_id=step_id,
                bom_item_id=item_in.bom_item_id,
                allocated_qty=item_in.allocated_qty,
                notes=item_in.notes,
                created_by=operator,
                updated_by=operator,
            )
            db.add(alloc)

        db.commit()
        return cls.get_routing_detail(db, routing_id)

    @classmethod
    def get_bom_allocation_status(cls, db: Session, routing_id: int) -> RoutingAllocationCheckResult:
        """
        核对当前工艺路线针对所绑定 MBOM 的【工位物料装配分配完整度】
        输出各子件装配分配率与未分配项矩阵
        """
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")
        if not routing.bom_id:
            return RoutingAllocationCheckResult(
                routing_id=routing_id,
                bom_id=None,
                total_bom_items=0,
                fully_allocated_items=0,
                partially_allocated_items=0,
                unallocated_items=0,
                allocation_rate=0.0,
                items=[],
            )

        # 查出 MBOM 所有行
        bom_items = db.execute(
            select(BOMItem)
            .options(selectinload(BOMItem.child_material))
            .where(BOMItem.bom_id == routing.bom_id, BOMItem.is_deleted.is_(False))
        ).scalars().all()

        # 查出当前工艺路线所有工步已分配物料
        step_materials = db.execute(
            select(RoutingStepMaterial, RoutingStep)
            .join(RoutingStep, RoutingStep.id == RoutingStepMaterial.routing_step_id)
            .where(
                RoutingStep.routing_id == routing_id,
                RoutingStep.is_deleted.is_(False),
                RoutingStepMaterial.is_deleted.is_(False),
            )
        ).all()

        alloc_map: Dict[int, List[dict]] = {}
        alloc_sum: Dict[int, float] = {}
        for sm, step in step_materials:
            alloc_map.setdefault(sm.bom_item_id, []).append({
                "step_id": step.id,
                "step_no": step.step_no,
                "op_code": step.op_code,
                "op_name": step.op_name,
                "allocated_qty": sm.allocated_qty,
                "notes": sm.notes,
            })
            alloc_sum[sm.bom_item_id] = alloc_sum.get(sm.bom_item_id, 0.0) + sm.allocated_qty

        items_res = []
        fully_cnt = 0
        partial_cnt = 0
        unalloc_cnt = 0

        for bi in bom_items:
            mat = bi.child_material
            cur_alloc = round(alloc_sum.get(bi.id, 0.0), 3)
            mbom_qty = round(bi.quantity, 3)
            rem_qty = round(max(0.0, mbom_qty - cur_alloc), 3)
            is_full = cur_alloc >= mbom_qty

            if is_full:
                fully_cnt += 1
            elif cur_alloc > 0:
                partial_cnt += 1
            else:
                unalloc_cnt += 1

            items_res.append(
                RoutingAllocationCheckItem(
                    bom_item_id=bi.id,
                    material_id=bi.child_material_id,
                    material_code=mat.code if mat else "",
                    material_name=mat.name if mat else "",
                    material_spec=mat.spec if mat else "",
                    unit=mat.unit if mat else "件",
                    mbom_qty=mbom_qty,
                    allocated_qty=cur_alloc,
                    remaining_qty=rem_qty,
                    is_fully_allocated=is_full,
                    assigned_steps=alloc_map.get(bi.id, []),
                )
            )

        total_cnt = len(bom_items)
        rate = round((fully_cnt / total_cnt * 100.0), 1) if total_cnt > 0 else 100.0

        return RoutingAllocationCheckResult(
            routing_id=routing_id,
            bom_id=routing.bom_id,
            total_bom_items=total_cnt,
            fully_allocated_items=fully_cnt,
            partially_allocated_items=partial_cnt,
            unallocated_items=unalloc_cnt,
            allocation_rate=rate,
            items=items_res,
        )

    @classmethod
    def release_routing(cls, db: Session, routing_id: int, operator: str = "system") -> Dict[str, Any]:
        """
        发布生效工艺路线 (Status ➔ RELEASED, is_current_effective ➔ True)
        自动将该母件物料的历史工艺路线设为非生效，维护唯一当前生效原则
        """
        routing = db.get(RoutingHeader, routing_id)
        if not routing or routing.is_deleted:
            raise PLMException(code=20002, message="工艺路线不存在")

        # 检查是否至少包含 1 道工序
        step_cnt = db.scalar(
            select(func.count(RoutingStep.id)).where(
                RoutingStep.routing_id == routing_id,
                RoutingStep.is_deleted.is_(False),
            )
        ) or 0
        if step_cnt == 0:
            raise PLMException(code=20004, message="该工艺路线尚未录入任何工序步骤，无法发布生效")

        # 自动切换同母件其他版本为历史
        old_actives = db.execute(
            select(RoutingHeader).where(
                RoutingHeader.material_id == routing.material_id,
                RoutingHeader.id != routing_id,
                RoutingHeader.is_current_effective.is_(True),
                RoutingHeader.is_deleted.is_(False),
            )
        ).scalars().all()
        for old in old_actives:
            old.is_current_effective = False

        routing.status = "RELEASED"
        routing.is_current_effective = True
        routing.updated_by = operator
        cls.recalculate_totals(db, routing_id)
        db.commit()
        return cls.get_routing_detail(db, routing_id)

    @classmethod
    def revise_routing(cls, db: Session, routing_id: int, req: RoutingReviseRequest, operator: str = "system") -> Dict[str, Any]:
        """
        改版升级工艺路线 (Revise)
        克隆原版所有工步与工位物料分配，生成新版本 (状态初始为 DRAFT)
        """
        orig = db.execute(
            select(RoutingHeader)
            .options(
                selectinload(RoutingHeader.steps)
                .selectinload(RoutingStep.materials),
            )
            .where(RoutingHeader.id == routing_id, RoutingHeader.is_deleted.is_(False))
        ).scalars().first()
        if not orig:
            raise PLMException(code=20002, message="原工艺路线记录不存在")

        # 检查新版本号唯一性
        exist = db.scalar(
            select(RoutingHeader).where(
                RoutingHeader.material_id == orig.material_id,
                RoutingHeader.version == req.new_version,
                RoutingHeader.is_deleted.is_(False),
            )
        )
        if exist:
            raise PLMException(code=20003, message=f"该物料已存在版本为 {req.new_version} 的工艺路线，不可重复创建")

        # 生成新工艺编号
        new_code = f"{orig.routing_code.rsplit('-', 1)[0]}-{req.new_version}"
        code_exist = db.scalar(
            select(RoutingHeader).where(
                RoutingHeader.routing_code == new_code,
                RoutingHeader.is_deleted.is_(False),
            )
        )
        if code_exist:
            new_code = f"{orig.routing_code}-{req.new_version}"

        new_routing = RoutingHeader(
            material_id=orig.material_id,
            bom_id=orig.bom_id,
            routing_code=new_code,
            routing_name=orig.routing_name,
            version=req.new_version,
            status="DRAFT",
            is_current_effective=False,
            total_setup_time=orig.total_setup_time,
            total_run_time=orig.total_run_time,
            notes=req.notes or f"由版本 {orig.version} 改版派生",
            created_by=operator,
            updated_by=operator,
        )
        db.add(new_routing)
        db.flush()

        # 克隆工步及物料指派
        for old_step in orig.steps:
            if old_step.is_deleted:
                continue
            new_step = RoutingStep(
                routing_id=new_routing.id,
                step_no=old_step.step_no,
                operation_id=old_step.operation_id,
                op_code=old_step.op_code,
                op_name=old_step.op_name,
                work_center=old_step.work_center,
                setup_time=old_step.setup_time,
                run_time=old_step.run_time,
                is_quality_gate=old_step.is_quality_gate,
                sop_document_id=old_step.sop_document_id,
                description=old_step.description,
                created_by=operator,
                updated_by=operator,
            )
            db.add(new_step)
            db.flush()

            for old_alloc in old_step.materials:
                if old_alloc.is_deleted:
                    continue
                new_alloc = RoutingStepMaterial(
                    routing_step_id=new_step.id,
                    bom_item_id=old_alloc.bom_item_id,
                    allocated_qty=old_alloc.allocated_qty,
                    notes=old_alloc.notes,
                    created_by=operator,
                    updated_by=operator,
                )
                db.add(new_alloc)

        cls.recalculate_totals(db, new_routing.id)
        db.commit()
        return cls.get_routing_detail(db, new_routing.id)

    @classmethod
    def _serialize_header(cls, r: RoutingHeader, include_steps: bool = False) -> Dict[str, Any]:
        """内部数据序列化"""
        data = {
            "id": r.id,
            "material_id": r.material_id,
            "bom_id": r.bom_id,
            "routing_code": r.routing_code,
            "routing_name": r.routing_name,
            "version": r.version,
            "status": r.status,
            "is_current_effective": r.is_current_effective,
            "total_setup_time": r.total_setup_time,
            "total_run_time": r.total_run_time,
            "notes": r.notes,
            "material_code": r.material.code if r.material else None,
            "material_name": r.material.name if r.material else None,
            "material_category": r.material.category if r.material else None,
            "bom_version": r.bom.version if r.bom else None,
            "bom_type": r.bom.bom_type if r.bom else None,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
            "updated_at": r.updated_at.strftime("%Y-%m-%d %H:%M:%S") if r.updated_at else None,
            "steps": [],
        }

        if include_steps and r.steps:
            for s in sorted(r.steps, key=lambda x: x.step_no):
                if s.is_deleted:
                    continue
                step_dict = {
                    "id": s.id,
                    "routing_id": s.routing_id,
                    "step_no": s.step_no,
                    "operation_id": s.operation_id,
                    "op_code": s.op_code,
                    "op_name": s.op_name,
                    "work_center": s.work_center,
                    "setup_time": s.setup_time,
                    "run_time": s.run_time,
                    "is_quality_gate": s.is_quality_gate,
                    "sop_document_id": s.sop_document_id,
                    "description": s.description,
                    "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else None,
                    "materials": [],
                }
                if s.materials:
                    for sm in s.materials:
                        if sm.is_deleted:
                            continue
                        bi = sm.bom_item
                        child = bi.child_material if bi else None
                        step_dict["materials"].append({
                            "id": sm.id,
                            "routing_step_id": sm.routing_step_id,
                            "bom_item_id": sm.bom_item_id,
                            "allocated_qty": sm.allocated_qty,
                            "notes": sm.notes,
                            "child_material_id": bi.child_material_id if bi else None,
                            "child_material_code": child.code if child else None,
                            "child_material_name": child.name if child else None,
                            "child_material_spec": child.spec if child else None,
                            "unit": child.unit if child else "件",
                            "is_wear_part": child.is_wear_part if child else False,
                            "created_at": sm.created_at.strftime("%Y-%m-%d %H:%M:%S") if sm.created_at else None,
                        })
                data["steps"].append(step_dict)

        return data
