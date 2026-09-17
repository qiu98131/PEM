from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.order import SalesOrder, SalesOrderSchedule
from app.models.plan import MpsLine, MpsVersion
from app.models.routing import RoutingHeader
from app.schemas.plan import (
    MpsBoardItemRow,
    MpsBoardOut,
    MpsBoardWeekSummary,
    MpsLineBatchUpdateRequest,
    MpsVersionCreate,
    MpsVersionDiffItem,
    MpsVersionDiffOut,
    MpsVersionOut,
    MpsVersionUpdate,
    WorkCenterLoad,
)


class MpsService:
    """
    主生产计划 (MPS) 领域业务逻辑服务
    对标 SAP PP-MPS 体系：
    - 周桶排产、需求归一汇集
    - 粗能力平衡核算 (RCCP, 总装与试压台瓶颈监控)
    - 版本状态机流转与发布只读锁定 (PIR 生成)
    - 新旧版本差异比对 (Diff)
    """

    @staticmethod
    def generate_next_version_no(db: Session) -> str:
        """自动按公历年与周次生成版本编号，如 MPS-2026-W38-V1"""
        today = date.today()
        year = today.year
        week = today.isocalendar()[1]
        prefix = f"MPS-{year}-W{week:02d}-V"

        existing_count = (
            db.query(MpsVersion)
            .filter(MpsVersion.version_no.like(f"{prefix}%"))
            .count()
        )
        return f"{prefix}{existing_count + 1}"

    @staticmethod
    def _align_to_monday(d: date) -> date:
        """对齐日期到所在周的周一"""
        return d - timedelta(days=d.weekday())

    def create_version(
        self, db: Session, data: MpsVersionCreate, user_id: Optional[int] = None, user_name: Optional[str] = None
    ) -> MpsVersion:
        """创建主生产计划版本"""
        version_no = data.version_no or self.generate_next_version_no(db)

        # 校验版本号唯一性
        existing = db.query(MpsVersion).filter(MpsVersion.version_no == version_no).first()
        if existing:
            raise ERPBusinessError(
                ERPErrorCode.COMMON_ERROR, f"MPS版本号 {version_no} 已存在，请使用其他版本号"
            )

        start_date = self._align_to_monday(data.start_date)
        end_date = start_date + timedelta(days=data.plan_weeks * 7 - 1)

        version = MpsVersion(
            version_no=version_no,
            title=data.title,
            plan_weeks=data.plan_weeks,
            start_date=start_date,
            end_date=end_date,
            status="DRAFT",
            notes=data.notes,
            created_by=user_name,
        )
        db.add(version)
        db.commit()
        db.refresh(version)
        return version

    def get_version(self, db: Session, version_id: int) -> MpsVersion:
        """获取 MPS 版本实体"""
        version = db.query(MpsVersion).filter(MpsVersion.id == version_id, MpsVersion.is_deleted.is_(False)).first()
        if not version:
            raise ERPBusinessError(ERPErrorCode.COMMON_ERROR, f"未找到ID为 {version_id} 的MPS主生产计划版本")
        return version

    def list_versions(
        self, db: Session, status: Optional[str] = None, page: int = 1, size: int = 20
    ) -> Tuple[List[MpsVersionOut], int]:
        """分页查询 MPS 版本列表，附带行项及汇总数据"""
        query = db.query(MpsVersion).filter(MpsVersion.is_deleted.is_(False))
        if status:
            query = query.filter(MpsVersion.status == status)

        total = query.count()
        records = query.order_by(MpsVersion.id.desc()).offset((page - 1) * size).limit(size).all()

        results: List[MpsVersionOut] = []
        for r in records:
            total_lines = len(r.lines)
            total_demand = sum(line.demand_qty for line in r.lines)
            total_produce = sum(line.produce_qty for line in r.lines)
            out = MpsVersionOut.model_validate(r)
            out.total_lines = total_lines
            out.total_demand_qty = total_demand
            out.total_produce_qty = total_produce
            results.append(out)

        return results, total

    def update_version(self, db: Session, version_id: int, data: MpsVersionUpdate) -> MpsVersion:
        """更新版本基础属性（发布后禁止修改）"""
        version = self.get_version(db, version_id)
        if version.status in ["RELEASED", "FROZEN"]:
            raise ERPBusinessError(
                ERPErrorCode.PLAN_VERSION_READONLY, "已发布或已冻结的MPS版本只读锁定，禁止修改"
            )

        if data.title is not None:
            version.title = data.title
        if data.notes is not None:
            version.notes = data.notes

        db.commit()
        db.refresh(version)
        return version

    def calculate_mps(
        self,
        db: Session,
        version_id: int,
        order_ids: Optional[List[int]] = None,
        job_no: Optional[str] = None,
    ) -> MpsVersion:
        """
        核心试算：需求汇集与周桶排产
        1. 扫描处于已确认状态且尚未被 MPS 排产的销售订单交付计划行（可按 order_ids 或 job_no 局部过滤）；
        2. 按 promise_date 计算归属的周桶及周次；
        3. 自动生成 MpsLine；
        4. 状态推进为 SIMULATED。
        """
        version = self.get_version(db, version_id)
        if version.status in ["RELEASED", "FROZEN"]:
            raise ERPBusinessError(
                ERPErrorCode.PLAN_VERSION_READONLY, "已发布或已冻结的MPS版本只读锁定，无法重新试算"
            )

        # 1. 扫描待排产的订单 Schedule
        query = (
            db.query(SalesOrderSchedule)
            .join(SalesOrder, SalesOrderSchedule.order_id == SalesOrder.id)
            .filter(
                SalesOrderSchedule.is_deleted.is_(False),
                SalesOrderSchedule.is_mps_planned.is_(False),
                SalesOrder.status.in_(["CONFIRMED", "IN_PRODUCTION"]),
                SalesOrder.is_deleted.is_(False),
            )
        )
        if order_ids:
            query = query.filter(SalesOrderSchedule.order_id.in_(order_ids))
        if job_no:
            query = query.filter(SalesOrder.job_no == job_no)

        schedules = query.order_by(SalesOrderSchedule.promise_date.asc()).all()

        # 2. 清理当前版本下旧的 DRAFT/SIMULATED 明细行（若为范围试算仅清理范围内的行，否则全清）
        del_query = db.query(MpsLine).filter(MpsLine.version_id == version.id)
        if order_ids:
            del_query = del_query.filter(MpsLine.order_id.in_(order_ids))
        if job_no:
            del_query = del_query.filter(MpsLine.job_no == job_no)
        del_query.delete(synchronize_session=False)

        # 3. 逐行分派周桶
        for sch in schedules:
            order = sch.order
            line = sch.line

            # 计算周次与周桶日期
            if sch.promise_date < version.start_date:
                week_num = 1
            else:
                delta_days = (sch.promise_date - version.start_date).days
                week_num = min(version.plan_weeks, (delta_days // 7) + 1)

            bucket_date = version.start_date + timedelta(days=(week_num - 1) * 7)

            mps_line = MpsLine(
                version_id=version.id,
                job_no=order.job_no,
                project_id=order.project_id,
                order_id=order.id,
                schedule_id=sch.id,
                material_id=line.material_id,
                material_code=line.material_code,
                material_name=line.material_name,
                bucket_date=bucket_date,
                week_num=week_num,
                source_type="ORDER",
                demand_qty=sch.qty,
                produce_qty=sch.qty,
                pir_qty=0.0,
                status="PLANNED",
                notes=f"来自销售订单 {order.order_no} 交付批次 {sch.set_no}",
            )
            db.add(mps_line)

        version.status = "SIMULATED"
        db.commit()
        db.refresh(version)
        return version

    def batch_update_lines(self, db: Session, version_id: int, request: MpsLineBatchUpdateRequest) -> MpsVersion:
        """调度员微调排产周次或计划产出量"""
        version = self.get_version(db, version_id)
        if version.status in ["RELEASED", "FROZEN"]:
            raise ERPBusinessError(
                ERPErrorCode.PLAN_VERSION_READONLY, "已发布或已冻结的MPS版本只读锁定，禁止微调行项"
            )

        for item in request.lines:
            line = db.query(MpsLine).filter(MpsLine.id == item.id, MpsLine.version_id == version.id).first()
            if not line:
                continue

            if item.produce_qty is not None:
                line.produce_qty = item.produce_qty
            if item.week_num is not None:
                line.week_num = item.week_num
                line.bucket_date = version.start_date + timedelta(days=(item.week_num - 1) * 7)
            elif item.bucket_date is not None:
                line.bucket_date = item.bucket_date
                delta = (item.bucket_date - version.start_date).days
                line.week_num = max(1, min(version.plan_weeks, (delta // 7) + 1))
            if item.notes is not None:
                line.notes = item.notes

        db.commit()
        db.refresh(version)
        return version

    def publish_version(
        self, db: Session, version_id: int, user_id: Optional[int] = None, user_name: Optional[str] = None
    ) -> MpsVersion:
        """
        正式发布 MPS 版本：
        1. 保证同一时间全公司只有唯一生效版本，前序已生效版本转为 FROZEN；
        2. 固化所有明细行 pir_qty = produce_qty；
        3. 回写销售订单计划行 is_mps_planned = True 与 mps_line_id；
        4. 记录发布人与生效时间，状态置为 RELEASED。
        """
        version = self.get_version(db, version_id)
        if version.status in ["RELEASED", "FROZEN"]:
            raise ERPBusinessError(
                ERPErrorCode.PLAN_VERSION_READONLY, "该版本已经发布或已冻结，无法重复发布"
            )

        if not version.lines:
            raise ERPBusinessError(
                ERPErrorCode.COMMON_ERROR, "版本明细行为空，无法发布空计划。请先执行排产试算"
            )

        # 1. 冻结前序已生效版本
        db.query(MpsVersion).filter(
            MpsVersion.status == "RELEASED",
            MpsVersion.id != version.id,
            MpsVersion.is_deleted.is_(False),
        ).update({"status": "FROZEN"})

        # 2. 固化 pir_qty 并回写 SalesOrderSchedule
        for line in version.lines:
            line.pir_qty = line.produce_qty
            line.status = "PLANNED"

            if line.schedule_id:
                sch = db.query(SalesOrderSchedule).filter(SalesOrderSchedule.id == line.schedule_id).first()
                if sch:
                    sch.is_mps_planned = True
                    sch.mps_line_id = line.id
                    sch.status = "PLANNED"

        # 3. 锁定版本
        version.status = "RELEASED"
        version.published_at = datetime.now()
        version.published_by_user_id = user_id
        version.published_by_name = user_name

        db.commit()
        db.refresh(version)
        return version

    def get_board_data(self, db: Session, version_id: int) -> MpsBoardOut:
        """
        输出 MPS 周桶排产看板：
        1. 周桶概览与粗产能负荷率（总装工位与试压台瓶颈）；
        2. 矩阵物料需求与排产计划。
        """
        version = self.get_version(db, version_id)

        # 缓存物料生效工艺路线的定额工时
        routing_cache: Dict[int, Dict[str, float]] = {}

        def get_material_routing_hours(material_id: int) -> Dict[str, float]:
            if material_id in routing_cache:
                return routing_cache[material_id]

            r = (
                db.query(RoutingHeader)
                .filter(
                    RoutingHeader.material_id == material_id,
                    RoutingHeader.is_current_effective.is_(True),
                    RoutingHeader.is_deleted.is_(False),
                )
                .first()
            )

            hours = {"assembly": 0.0, "pressure": 0.0}
            if r:
                for step in r.steps:
                    name_center = f"{step.work_center or ''} {step.op_name}".lower()
                    unit_time = step.run_time
                    if "总装" in name_center or "装配" in name_center:
                        hours["assembly"] += unit_time
                    elif "试压" in name_center or "打压" in name_center or "测试" in name_center:
                        hours["pressure"] += unit_time
            else:
                # 若无工艺路线，采用试压泵成套典型行业经验定额：总装16h，出厂打压测试4h
                hours = {"assembly": 16.0, "pressure": 4.0}

            routing_cache[material_id] = hours
            return hours

        # 1. 组织周桶统计
        weeks: List[MpsBoardWeekSummary] = []
        base_capacity = {"总装": 80.0, "试压台": 40.0}  # 每周可用基准工时

        for w in range(1, version.plan_weeks + 1):
            w_start = version.start_date + timedelta(days=(w - 1) * 7)
            w_end = w_start + timedelta(days=6)

            week_lines = [line for line in version.lines if line.week_num == w]
            tot_demand = sum(line.demand_qty for line in week_lines)
            tot_produce = sum(line.produce_qty for line in week_lines)

            req_assembly = sum(
                get_material_routing_hours(line.material_id)["assembly"] * line.produce_qty for line in week_lines
            )
            req_pressure = sum(
                get_material_routing_hours(line.material_id)["pressure"] * line.produce_qty for line in week_lines
            )

            load_assembly = req_assembly / base_capacity["总装"] if base_capacity["总装"] > 0 else 0.0
            load_pressure = req_pressure / base_capacity["试压台"] if base_capacity["试压台"] > 0 else 0.0

            loads = [
                WorkCenterLoad(
                    work_center="总装装配",
                    required_hours=round(req_assembly, 2),
                    available_hours=base_capacity["总装"],
                    load_rate=round(load_assembly, 3),
                    is_overload=load_assembly > 0.85,
                ),
                WorkCenterLoad(
                    work_center="超高压试压台",
                    required_hours=round(req_pressure, 2),
                    available_hours=base_capacity["试压台"],
                    load_rate=round(load_pressure, 3),
                    is_overload=load_pressure > 0.85,
                ),
            ]

            weeks.append(
                MpsBoardWeekSummary(
                    week_num=w,
                    bucket_date=w_start,
                    end_date=w_end,
                    total_demand=tot_demand,
                    total_produce=tot_produce,
                    loads=loads,
                    is_any_overload=any(ld.is_overload for ld in loads),
                )
            )

        # 2. 组织物料行矩阵
        matrix_map: Dict[Tuple[int, Optional[str], str], MpsBoardItemRow] = {}
        for line in version.lines:
            key = (line.material_id, line.job_no, line.source_type)
            if key not in matrix_map:
                matrix_map[key] = MpsBoardItemRow(
                    material_id=line.material_id,
                    material_code=line.material_code,
                    material_name=line.material_name,
                    job_no=line.job_no,
                    source_type=line.source_type,
                    weekly_demands={},
                    weekly_produces={},
                    line_ids={},
                )
            row = matrix_map[key]
            w_key = str(line.week_num)
            row.weekly_demands[w_key] = row.weekly_demands.get(w_key, 0.0) + line.demand_qty
            row.weekly_produces[w_key] = row.weekly_produces.get(w_key, 0.0) + line.produce_qty
            row.line_ids[w_key] = line.id

        out_version = MpsVersionOut.model_validate(version)
        out_version.total_lines = len(version.lines)
        out_version.total_demand_qty = sum(line.demand_qty for line in version.lines)
        out_version.total_produce_qty = sum(line.produce_qty for line in version.lines)

        return MpsBoardOut(
            version=out_version,
            weeks=weeks,
            matrix=list(matrix_map.values()),
        )

    def diff_versions(self, db: Session, base_id: int, compare_id: int) -> MpsVersionDiffOut:
        """
        版本差异比对 (Diff)：
        比对两版本间的行项差异（新增、删除、数量变更、交期周次挪动）
        """
        base = self.get_version(db, base_id)
        compare = self.get_version(db, compare_id)

        # 构建映射：(job_no, material_code, schedule_id) -> MpsLine
        base_dict = {(line.job_no, line.material_code, line.schedule_id): line for line in base.lines}
        comp_dict = {(line.job_no, line.material_code, line.schedule_id): line for line in compare.lines}

        all_keys = set(base_dict.keys()).union(set(comp_dict.keys()))
        diff_items: List[MpsVersionDiffItem] = []

        for key in sorted(all_keys, key=lambda x: (x[0] or "", x[1])):
            b_line = base_dict.get(key)
            c_line = comp_dict.get(key)

            if b_line and not c_line:
                diff_items.append(
                    MpsVersionDiffItem(
                        job_no=b_line.job_no,
                        material_code=b_line.material_code,
                        material_name=b_line.material_name,
                        diff_type="REMOVED",
                        base_week=b_line.week_num,
                        base_qty=b_line.produce_qty,
                        notes=f"在新版本中已移除排产 (基准周次: 第{b_line.week_num}周)",
                    )
                )
            elif not b_line and c_line:
                diff_items.append(
                    MpsVersionDiffItem(
                        job_no=c_line.job_no,
                        material_code=c_line.material_code,
                        material_name=c_line.material_name,
                        diff_type="ADDED",
                        compare_week=c_line.week_num,
                        compare_qty=c_line.produce_qty,
                        notes=f"新版本中新增排产 (排产周次: 第{c_line.week_num}周)",
                    )
                )
            elif b_line and c_line:
                qty_changed = abs(b_line.produce_qty - c_line.produce_qty) > 1e-4
                week_shifted = b_line.week_num != c_line.week_num

                if qty_changed and week_shifted:
                    diff_items.append(
                        MpsVersionDiffItem(
                            job_no=b_line.job_no,
                            material_code=b_line.material_code,
                            material_name=b_line.material_name,
                            diff_type="QTY_CHANGED",
                            base_week=b_line.week_num,
                            base_qty=b_line.produce_qty,
                            compare_week=c_line.week_num,
                            compare_qty=c_line.produce_qty,
                            notes=f"交期挪动(第{b_line.week_num}周->第{c_line.week_num}周)且产出量变更({b_line.produce_qty}->{c_line.produce_qty})",
                        )
                    )
                elif qty_changed:
                    diff_items.append(
                        MpsVersionDiffItem(
                            job_no=b_line.job_no,
                            material_code=b_line.material_code,
                            material_name=b_line.material_name,
                            diff_type="QTY_CHANGED",
                            base_week=b_line.week_num,
                            base_qty=b_line.produce_qty,
                            compare_week=c_line.week_num,
                            compare_qty=c_line.produce_qty,
                            notes=f"计划产出量调整: {b_line.produce_qty} -> {c_line.produce_qty}",
                        )
                    )
                elif week_shifted:
                    diff_items.append(
                        MpsVersionDiffItem(
                            job_no=b_line.job_no,
                            material_code=b_line.material_code,
                            material_name=b_line.material_name,
                            diff_type="WEEK_SHIFTED",
                            base_week=b_line.week_num,
                            base_qty=b_line.produce_qty,
                            compare_week=c_line.week_num,
                            compare_qty=c_line.produce_qty,
                            notes=f"排产周次挪动: 第{b_line.week_num}周 -> 第{c_line.week_num}周",
                        )
                    )

        return MpsVersionDiffOut(
            base_version_no=base.version_no,
            compare_version_no=compare.version_no,
            diff_items=diff_items,
            total_changes=len(diff_items),
        )


mps_service = MpsService()
