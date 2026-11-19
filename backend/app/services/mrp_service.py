import math
import time
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.bom import BOMHeader
from app.models.material import Material
from app.models.plan import LlcSnapshot, MpsLine, MpsVersion, MrpRun, MrpSuggestion
from app.models.stock_movement import StockMovement
from app.models.work_order import WorkOrder
from app.schemas.plan import (
    MrpConvertRequest,
    MrpConvertResult,
    MrpConvertResultItem,
    MrpPeggingNode,
    MrpRunCreate,
)


class MrpService:
    """
    物料需求计划 (MRP) 核心计算引擎与建议管理服务
    对标 SAP PP-MRP 工业级规范：
    1. LLC 低层码拓扑计算 (避免同一物料在不同层级被重复不完全展开)
    2. 基于有效制造 BOM (MBOM) 进行单阶/多阶展开 (严禁使用 EBOM)
    3. 凭证流水推导在手可用库存 (遵循 ADR-001)
    4. 净需求与三种批量规则 (LFL / MOQ / INCREMENT)
    5. 外购件与自制件提前期偏置 (倒排开工/下单日)
    6. Pegging 追溯链路生成
    7. 人工锁定建议保护与批量转化为 MES 工单 / 采购请购
    """

    @staticmethod
    def generate_next_run_no(db: Session) -> str:
        """按公历日期自增生成 MRP 批次号，如 MRP-20260916-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"MRP-{today_str}-"
        count = (
            db.query(MrpRun)
            .filter(MrpRun.run_no.like(f"{prefix}%"))
            .count()
        )
        return f"{prefix}{count + 1:03d}"

    def calculate_llc(self, db: Session, run_id: Optional[int] = None) -> Dict[int, int]:
        """
        计算全库物料的低层码 (Low-Level Code, LLC)
        算法：遍历全库当前生效的制造 BOM (MBOM)，对母件-子件有向无环图执行层级松弛算法，
        确保子项的 LLC = max(child.llc, parent.llc + 1)。
        计算结果持久化至 mm_erp_llc_snapshot。
        """
        # 1. 查找所有生效 MBOM
        effective_mboms = (
            db.query(BOMHeader)
            .filter(
                BOMHeader.bom_type == "MBOM",
                BOMHeader.is_current_effective.is_(True),
                BOMHeader.is_deleted.is_(False),
            )
            .all()
        )

        # 2. 建立父子依赖图与物料编码字典
        graph: Dict[int, List[int]] = {}
        all_materials: Dict[int, str] = {}

        for bom in effective_mboms:
            all_materials[bom.material_id] = bom.material.code if bom.material else ""
            child_ids = []
            for item in bom.items:
                if not item.is_deleted:
                    child_ids.append(item.child_material_id)
                    all_materials[item.child_material_id] = (
                        item.child_material.code if item.child_material else ""
                    )
            graph[bom.material_id] = child_ids

        # 3. 初始化所有涉及物料的 LLC = 0
        llc_map: Dict[int, int] = dict.fromkeys(all_materials, 0)

        # 4. 松弛算法 (Bellman-Ford 迭代式拓扑层级计算，最大迭代 50 次防循环)
        max_iterations = 50
        changed = True
        iterations = 0

        while changed and iterations < max_iterations:
            changed = False
            for parent_id, children in graph.items():
                p_level = llc_map.get(parent_id, 0)
                for child_id in children:
                    target_level = p_level + 1
                    if llc_map.get(child_id, 0) < target_level:
                        llc_map[child_id] = target_level
                        changed = True
            iterations += 1

        # 5. 若指定了 run_id，批量落快照表
        if run_id:
            now = datetime.utcnow()
            snapshots = []
            for mat_id, code in all_materials.items():
                snapshots.append(
                    LlcSnapshot(
                        run_id=run_id,
                        material_id=mat_id,
                        material_code=code,
                        llc_level=llc_map.get(mat_id, 0),
                        calculated_at=now,
                    )
                )
            if snapshots:
                db.bulk_save_objects(snapshots)
                db.flush()

        return llc_map

    def _get_stock_available_map(self, db: Session) -> Dict[int, float]:
        """从库存凭证流水汇总推导当前各物料在手可用库存 (遵循 ADR-001)"""
        stock_records = (
            db.query(
                StockMovement.material_id,
                func.sum(StockMovement.quantity).label("total_qty"),
            )
            .filter(StockMovement.is_deleted.is_(False))
            .group_by(StockMovement.material_id)
            .all()
        )
        return {rec.material_id: max(0.0, float(rec.total_qty or 0.0)) for rec in stock_records}

    def run_mrp(
        self,
        db: Session,
        data: MrpRunCreate,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> MrpRun:
        """
        执行物料需求计划 (MRP) 全流程运算
        """
        start_time = time.time()
        as_of_date = data.as_of_date or date.today()
        run_no = self.generate_next_run_no(db)

        # 1. 确定运行范围与来源 MPS 版本
        mps_version: Optional[MpsVersion] = None
        if data.mps_version_id:
            mps_version = (
                db.query(MpsVersion)
                .filter(MpsVersion.id == data.mps_version_id, MpsVersion.is_deleted.is_(False))
                .first()
            )
            if not mps_version:
                raise ERPBusinessError(
                    ERPErrorCode.COMMON_ERROR,
                    f"指定的 MPS 版本不存在: ID {data.mps_version_id}",
                )
        else:
            # 自动寻找最新已发布的 MPS 版本
            mps_version = (
                db.query(MpsVersion)
                .filter(MpsVersion.status == "RELEASED", MpsVersion.is_deleted.is_(False))
                .order_by(MpsVersion.id.desc())
                .first()
            )
            if not mps_version:
                # 尝试寻找模拟完成的最新版本
                mps_version = (
                    db.query(MpsVersion)
                    .filter(MpsVersion.status == "SIMULATED", MpsVersion.is_deleted.is_(False))
                    .order_by(MpsVersion.id.desc())
                    .first()
                )

        if not mps_version:
            raise ERPBusinessError(
                ERPErrorCode.MRP_BLOCKED_BY_MISSING_PARAMS,
                "未找到可用或已发布的有效主生产计划 (MPS)，无法执行物料需求计划试算",
            )

        # 创建运行记录
        mrp_run = MrpRun(
            run_no=run_no,
            mps_version_id=mps_version.id,
            scope=data.scope,
            job_no=data.job_no,
            as_of_date=as_of_date,
            param_json=data.param_json or {},
            status="RUNNING",
            total_suggestions=0,
            duration_ms=0,
            triggered_by_user_id=user_id,
            triggered_by_name=user_name,
        )
        db.add(mrp_run)
        db.flush()

        try:
            # 2. 计算低层码快照
            llc_map = self.calculate_llc(db, mrp_run.id)

            # 3. 汇总独立需求 (PIR)
            lines_query = (
                db.query(MpsLine)
                .filter(MpsLine.version_id == mps_version.id, MpsLine.is_deleted.is_(False))
            )
            if data.scope == "JOB" and data.job_no:
                lines_query = lines_query.filter(MpsLine.job_no == data.job_no)

            mps_lines = lines_query.all()

            # 4. 获取在手库存动态池
            stock_pool = self._get_stock_available_map(db)

            # 5. 组装逐层需求队列
            demands_by_level: Dict[int, List[Dict[str, Any]]] = {}
            for line in mps_lines:
                gross_demand = float(
                    line.pir_qty
                    if line.pir_qty > 0
                    else (line.produce_qty if line.produce_qty > 0 else line.demand_qty)
                )
                if gross_demand <= 0:
                    continue

                level = llc_map.get(line.material_id, 0)
                demands_by_level.setdefault(level, []).append({
                    "material_id": line.material_id,
                    "gross_demand": gross_demand,
                    "need_date": line.bucket_date,
                    "job_no": line.job_no,
                    "project_id": line.project_id,
                    "order_id": line.order_id,
                    "parent_material_id": None,
                    "parent_suggestion_id": None,
                    "bom_level": 0,
                    "source_type": "MPS_PIR",
                    "source_id": line.id,
                })

            max_level = max(llc_map.values()) if llc_map else 0
            created_suggestions: List[MrpSuggestion] = []
            material_cache: Dict[int, Material] = {}
            seq_counter = 1

            # 6. 按 LLC 层级由低到高逐层遍历求解
            current_level = 0
            while current_level <= max_level:
                current_demands = demands_by_level.get(current_level, [])
                if not current_demands:
                    current_level += 1
                    continue

                # 按需用日期由近及远排序
                current_demands.sort(key=lambda item: item["need_date"])

                for req in current_demands:
                    mat_id = req["material_id"]
                    mat = material_cache.get(mat_id)
                    if not mat:
                        mat = db.query(Material).filter(Material.id == mat_id).first()
                        if mat:
                            material_cache[mat_id] = mat
                    if not mat:
                        continue

                    gross = req["gross_demand"]
                    cat = (mat.category or "LJ").upper()
                    is_purchase = cat in ("WG", "BZ")
                    suggest_type = "PUR" if is_purchase else "PRO"

                    # 计划参数
                    lead_time = mat.purch_lead_time_days if is_purchase else mat.prod_lead_time_days
                    moq = mat.moq if (mat.moq and mat.moq > 0) else 1.0
                    increment = mat.lot_increment if (mat.lot_increment and mat.lot_increment > 0) else 1.0
                    loss_rate = mat.loss_rate if (mat.loss_rate and mat.loss_rate > 0) else 0.0
                    safety = mat.safety_stock if (data.consider_safety_stock and mat.safety_stock) else 0.0
                    lot_rule = data.lot_rule or "LFL"

                    # 净需求推导
                    avail_stock = stock_pool.get(mat_id, 0.0)
                    if avail_stock >= gross:
                        stock_pool[mat_id] = avail_stock - gross
                        net_demand = 0.0
                        suggest_qty = 0.0
                    else:
                        shortage = gross - avail_stock
                        stock_pool[mat_id] = 0.0
                        # 净需求加上损耗率
                        net_demand = shortage * (1.0 + loss_rate)

                        # 批量规则
                        if lot_rule == "MOQ":
                            suggest_qty = max(net_demand, moq)
                        elif lot_rule == "INCREMENT":
                            base_q = max(net_demand, moq)
                            suggest_qty = math.ceil(base_q / increment) * increment
                        else:  # LFL
                            suggest_qty = net_demand

                        net_demand = round(net_demand, 4)
                        suggest_qty = round(suggest_qty, 4)

                    need_date = req["need_date"]
                    start_date = need_date - timedelta(days=lead_time)

                    suggest_no = f"SUG-{mrp_run.run_no}-{seq_counter:04d}"
                    seq_counter += 1

                    suggestion = MrpSuggestion(
                        run_id=mrp_run.id,
                        suggest_no=suggest_no,
                        job_no=req.get("job_no"),
                        project_id=req.get("project_id"),
                        order_id=req.get("order_id"),
                        material_id=mat.id,
                        material_code=mat.code,
                        material_name=mat.name,
                        suggest_type=suggest_type,
                        bom_level=req.get("bom_level", 0),
                        parent_material_id=req.get("parent_material_id"),
                        parent_suggestion_id=req.get("parent_suggestion_id"),
                        gross_demand=round(gross, 4),
                        stock_available=round(avail_stock, 4),
                        stock_reserved=0.0,
                        stock_in_transit=0.0,
                        safety_stock=round(safety, 4),
                        net_demand=net_demand,
                        suggest_qty=suggest_qty,
                        lot_rule=lot_rule,
                        need_date=need_date,
                        start_date=start_date,
                        lead_time_days=lead_time,
                        source_type=req.get("source_type", "MPS_PIR"),
                        source_id=req.get("source_id"),
                        is_firm=False,
                        conflict_flag=False,
                        status="PENDING",
                    )
                    db.add(suggestion)
                    db.flush()  # 拿到 suggestion.id
                    created_suggestions.append(suggestion)

                    # 若为制造工单建议且有建议产出量，向下展开生效 MBOM
                    if suggest_type == "PRO" and suggest_qty > 0:
                        active_mbom = (
                            db.query(BOMHeader)
                            .filter(
                                BOMHeader.material_id == mat.id,
                                BOMHeader.bom_type == "MBOM",
                                BOMHeader.is_current_effective.is_(True),
                                BOMHeader.is_deleted.is_(False),
                            )
                            .first()
                        )
                        if active_mbom:
                            for b_item in active_mbom.items:
                                if b_item.is_deleted:
                                    continue
                                child_gross = round(
                                    suggest_qty * (b_item.quantity or 1.0) + (b_item.spare_qty or 0.0), 4
                                )
                                child_need_date = start_date  # 母项开工日即子项需用日

                                child_llc = llc_map.get(b_item.child_material_id, current_level + 1)
                                if child_llc <= current_level:
                                    child_llc = current_level + 1
                                if child_llc > max_level:
                                    max_level = child_llc

                                child_req = {
                                    "material_id": b_item.child_material_id,
                                    "gross_demand": child_gross,
                                    "need_date": child_need_date,
                                    "job_no": req.get("job_no"),
                                    "project_id": req.get("project_id"),
                                    "order_id": req.get("order_id"),
                                    "parent_material_id": mat.id,
                                    "parent_suggestion_id": suggestion.id,
                                    "bom_level": req.get("bom_level", 0) + 1,
                                    "source_type": "BOM_EXPLODE",
                                    "source_id": active_mbom.id,
                                }
                                demands_by_level.setdefault(child_llc, []).append(child_req)

                current_level += 1

            # 7. 人工锁定建议 (is_firm) 冲突复核
            firm_suggestions = (
                db.query(MrpSuggestion)
                .join(MrpRun, MrpSuggestion.run_id == MrpRun.id)
                .filter(
                    MrpRun.mps_version_id == mps_version.id,
                    MrpSuggestion.is_firm.is_(True),
                    MrpSuggestion.status == "PENDING",
                    MrpSuggestion.run_id != mrp_run.id,
                    MrpSuggestion.is_deleted.is_(False),
                )
                .all()
            )

            for firm_sug in firm_suggestions:
                matched_new = [
                    new_sug
                    for new_sug in created_suggestions
                    if new_sug.material_id == firm_sug.material_id
                    and new_sug.job_no == firm_sug.job_no
                ]
                for new_sug in matched_new:
                    if abs(new_sug.suggest_qty - firm_sug.suggest_qty) > 0.001:
                        new_sug.conflict_flag = True
                        new_sug.notes = (
                            f"锁定冲突：前序锁定批次 {firm_sug.suggest_no} 锁定数量 {firm_sug.suggest_qty}，"
                            f"本次试算数量 {new_sug.suggest_qty}"
                        )

            # 8. 成功归档
            duration_ms = int((time.time() - start_time) * 1000)
            mrp_run.status = "SUCCESS"
            mrp_run.total_suggestions = len(created_suggestions)
            mrp_run.duration_ms = duration_ms

            db.commit()
            db.refresh(mrp_run)
            return mrp_run

        except Exception as exc:
            db.rollback()
            duration_ms = int((time.time() - start_time) * 1000)
            mrp_run.status = "FAILED"
            mrp_run.duration_ms = duration_ms
            mrp_run.error_msg = str(exc)
            db.commit()
            raise exc

    def get_run_by_id(self, db: Session, run_id: int) -> MrpRun:
        """获取指定 MRP 运行批次详情"""
        run = db.query(MrpRun).filter(MrpRun.id == run_id, MrpRun.is_deleted.is_(False)).first()
        if not run:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"MRP 批次不存在: ID {run_id}")
        return run

    def list_runs(
        self,
        db: Session,
        page: int = 1,
        size: int = 20,
        scope: Optional[str] = None,
        job_no: Optional[str] = None,
        status: Optional[str] = None,
    ) -> Tuple[List[MrpRun], int]:
        """分页查询 MRP 运行历史记录"""
        query = db.query(MrpRun).filter(MrpRun.is_deleted.is_(False))
        if scope:
            query = query.filter(MrpRun.scope == scope)
        if job_no:
            query = query.filter(MrpRun.job_no == job_no)
        if status:
            query = query.filter(MrpRun.status == status)

        total = query.count()
        items = query.order_by(MrpRun.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def list_suggestions(
        self,
        db: Session,
        run_id: int,
        suggest_type: Optional[str] = None,
        job_no: Optional[str] = None,
        material_code: Optional[str] = None,
        is_firm: Optional[bool] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 50,
    ) -> Tuple[List[MrpSuggestion], int]:
        """多维筛选指定批次的物料建议列表"""
        query = (
            db.query(MrpSuggestion)
            .filter(MrpSuggestion.run_id == run_id, MrpSuggestion.is_deleted.is_(False))
        )
        if suggest_type:
            query = query.filter(MrpSuggestion.suggest_type == suggest_type)
        if job_no:
            query = query.filter(MrpSuggestion.job_no == job_no)
        if material_code:
            query = query.filter(MrpSuggestion.material_code.ilike(f"%{material_code}%"))
        if is_firm is not None:
            query = query.filter(MrpSuggestion.is_firm.is_(is_firm))
        if status:
            query = query.filter(MrpSuggestion.status == status)

        total = query.count()
        items = (
            query.order_by(MrpSuggestion.bom_level.asc(), MrpSuggestion.id.asc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    def get_pegging_tree(self, db: Session, suggestion_id: int) -> MrpPeggingNode:
        """
        根据建议 ID 自底向上递归生成 Pegging 追溯链路
        让计划员和车间一眼看清“该零件是为哪台专机或上层总成而采购/生产”
        """
        suggestion = (
            db.query(MrpSuggestion)
            .filter(MrpSuggestion.id == suggestion_id, MrpSuggestion.is_deleted.is_(False))
            .first()
        )
        if not suggestion:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"计划建议不存在: ID {suggestion_id}")

        curr_node = MrpPeggingNode(
            suggestion_id=suggestion.id,
            suggest_no=suggestion.suggest_no,
            material_id=suggestion.material_id,
            material_code=suggestion.material_code,
            material_name=suggestion.material_name,
            suggest_type=suggestion.suggest_type,
            bom_level=suggestion.bom_level,
            suggest_qty=suggestion.suggest_qty,
            need_date=suggestion.need_date,
            start_date=suggestion.start_date,
            job_no=suggestion.job_no,
            source_type=suggestion.source_type,
            parent=None,
        )

        root_leaf = curr_node
        current_sug = suggestion
        visited_ids = {suggestion.id}
        while current_sug.parent_suggestion_id:
            parent_id = current_sug.parent_suggestion_id
            if parent_id in visited_ids:
                break
            visited_ids.add(parent_id)

            parent_sug = (
                db.query(MrpSuggestion)
                .filter(MrpSuggestion.id == parent_id, MrpSuggestion.is_deleted.is_(False))
                .first()
            )
            if not parent_sug:
                break

            parent_node = MrpPeggingNode(
                suggestion_id=parent_sug.id,
                suggest_no=parent_sug.suggest_no,
                material_id=parent_sug.material_id,
                material_code=parent_sug.material_code,
                material_name=parent_sug.material_name,
                suggest_type=parent_sug.suggest_type,
                bom_level=parent_sug.bom_level,
                suggest_qty=parent_sug.suggest_qty,
                need_date=parent_sug.need_date,
                start_date=parent_sug.start_date,
                job_no=parent_sug.job_no,
                source_type=parent_sug.source_type,
                parent=None,
            )
            curr_node.parent = parent_node
            curr_node = parent_node
            current_sug = parent_sug

        return root_leaf

    def firm_suggestion(self, db: Session, suggestion_id: int, is_firm: bool) -> MrpSuggestion:
        """人工锁定或解锁计划建议"""
        suggestion = (
            db.query(MrpSuggestion)
            .filter(MrpSuggestion.id == suggestion_id, MrpSuggestion.is_deleted.is_(False))
            .first()
        )
        if not suggestion:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"计划建议不存在: ID {suggestion_id}")

        if suggestion.status == "CONVERTED":
            raise ERPBusinessError(
                ERPErrorCode.COMMON_ERROR, "已转化的建议无法修改锁定状态"
            )

        suggestion.is_firm = is_firm
        if not is_firm:
            suggestion.conflict_flag = False
        db.commit()
        db.refresh(suggestion)
        return suggestion

    def convert_suggestions(
        self,
        db: Session,
        request: MrpConvertRequest,
        user_id: Optional[int] = None,
        user_name: Optional[str] = None,
    ) -> MrpConvertResult:
        """
        批量转化计划建议：
        - PRO 生产建议 -> 创建 MES WorkOrder 生产工单草案
        - PUR 采购建议 -> 生成采购请购单号 (PR) 并置为已转化
        """
        suggestions = (
            db.query(MrpSuggestion)
            .filter(
                MrpSuggestion.id.in_(request.suggestion_ids),
                MrpSuggestion.is_deleted.is_(False),
            )
            .all()
        )

        result_items: List[MrpConvertResultItem] = []
        success_count = 0
        failed_count = 0
        now_str = datetime.now().strftime("%Y%m%d")

        for sug in suggestions:
            if sug.status == "CONVERTED":
                result_items.append(
                    MrpConvertResultItem(
                        suggestion_id=sug.id,
                        suggest_no=sug.suggest_no,
                        target_type=sug.converted_to or "UNKNOWN",
                        converted_doc_id=sug.converted_doc_id,
                        converted_doc_no=sug.converted_doc_no or "",
                        status="SKIPPED",
                        notes="该建议此前已转化，跳过重复转化",
                    )
                )
                continue

            target = request.target_type or ("WORK_ORDER" if sug.suggest_type == "PRO" else "PR")

            if target == "WORK_ORDER":
                # 生成 MES 车间生产工单
                wo_no = f"WO-{now_str}-{sug.id:04d}"
                start_dt = datetime.combine(sug.start_date, datetime.min.time())
                due_dt = datetime.combine(sug.need_date, datetime.max.time())

                work_order = WorkOrder(
                    order_no=wo_no,
                    project_id=sug.project_id,
                    material_id=sug.material_id,
                    plan_qty=sug.suggest_qty,
                    completed_qty=0.0,
                    scrap_qty=0.0,
                    current_step="待下料",
                    manager_id=user_id,
                    manager_name=user_name,
                    status="PENDING",
                    priority="NORMAL",
                    start_time=start_dt,
                    due_time=due_dt,
                    job_no=sug.job_no,
                )
                db.add(work_order)
                db.flush()

                sug.converted_to = "WORK_ORDER"
                sug.converted_doc_id = work_order.id
                sug.converted_doc_no = work_order.order_no
                sug.status = "CONVERTED"

                result_items.append(
                    MrpConvertResultItem(
                        suggestion_id=sug.id,
                        suggest_no=sug.suggest_no,
                        target_type="WORK_ORDER",
                        converted_doc_id=work_order.id,
                        converted_doc_no=work_order.order_no,
                        status="SUCCESS",
                        notes="已成功转化为车间生产工单",
                    )
                )
                success_count += 1

            elif target == "PR":
                from app.models.purchase import PurchaseRequisition, PurchaseRequisitionLine
                from app.services.purchase_service import purchase_service

                pr_no = purchase_service.generate_pr_no(db)
                mat_price = getattr(sug.material, "price", 0.0) or 0.0
                total_estimated = round(sug.suggest_qty * mat_price, 2)
                pr_req = PurchaseRequisition(
                    req_no=pr_no,
                    title=f"MRP采购建议 - {sug.material_name}",
                    source_type="MRP",
                    source_id=sug.id,
                    applicant_id=user_id,
                    applicant_name=user_name or "MRP计划运算",
                    applied_at=datetime.utcnow(),
                    total_estimated_amount=total_estimated,
                    status="DRAFT",
                    notes=f"由MRP运算建议[{sug.suggest_no}]自动转化生成 (作业号: {sug.job_no or '公共库'})",
                )
                db.add(pr_req)
                db.flush()

                pr_line = PurchaseRequisitionLine(
                    req_id=pr_req.id,
                    line_no=1,
                    material_id=sug.material_id,
                    material_code=sug.material_code,
                    material_name=sug.material_name,
                    job_no=sug.job_no,
                    qty=sug.suggest_qty,
                    unit=getattr(sug.material, "unit", "件") or "件",
                    estimated_price=mat_price,
                    need_date=sug.need_date,
                    suggested_supplier_id=None,
                    status="PENDING",
                    notes=f"MRP净需求={sug.net_demand}, 提前期={sug.lead_time_days}天",
                )
                db.add(pr_line)
                db.flush()

                sug.converted_to = "PR"
                sug.converted_doc_id = pr_req.id
                sug.converted_doc_no = pr_no
                sug.status = "CONVERTED"

                result_items.append(
                    MrpConvertResultItem(
                        suggestion_id=sug.id,
                        suggest_no=sug.suggest_no,
                        target_type="PR",
                        converted_doc_id=pr_req.id,
                        converted_doc_no=pr_no,
                        status="SUCCESS",
                        notes=f"已成功转化为采购请购单 [{pr_no}]",
                    )
                )
                success_count += 1
            else:
                failed_count += 1
                result_items.append(
                    MrpConvertResultItem(
                        suggestion_id=sug.id,
                        suggest_no=sug.suggest_no,
                        target_type=target,
                        converted_doc_id=None,
                        converted_doc_no="",
                        status="FAILED",
                        notes=f"不支持的转化目标类型: {target}",
                    )
                )

        db.commit()
        return MrpConvertResult(
            success_count=success_count,
            failed_count=failed_count,
            items=result_items,
        )


mrp_service = MrpService()

