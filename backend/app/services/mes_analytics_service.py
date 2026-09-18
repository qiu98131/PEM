import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.material import Material
from app.models.mes_m1 import (
    OperationExecution,
    OperationExecutionStatus,
    Traveler,
    TravelerStatus,
    WorkCenter,
)
from app.models.mes_m2 import AndonEvent, AndonEventType, AndonStatus
from app.models.work_order import WorkOrder
from app.schemas.mes_m4 import (
    CockpitKpiOut,
    CockpitSummaryOut,
    DailyProductionTrendOut,
    DowntimeParetoOut,
    JobTrackingOut,
    OeeSummaryOut,
    OperatorRankingOut,
    ParetoItem,
    WorkCenterOeeOut,
)

logger = logging.getLogger(__name__)

EVENT_TYPE_LABELS: Dict[str, str] = {
    AndonEventType.EQUIPMENT.value: "设备电气/机械故障",
    AndonEventType.QUALITY.value: "质量检验与尺寸超差",
    AndonEventType.MATERIAL.value: "缺料缺件与配套受阻",
    AndonEventType.TECHNICAL.value: "工艺图纸与BOP疑问",
    AndonEventType.SAFETY.value: "安全防护与隐患整改",
}


class MesAnalyticsService:
    """
    MES 车间统计分析与数字化运营驾驶舱服务
    提供对标西门子 Opcenter Execution Discrete 标准的 OEE 综合设备效率计算、
    机台停机根因帕累托 80/20 分析，以及全息车间运营驾驶舱指标聚合。
    """

    @staticmethod
    def calculate_oee(
        db: Session,
        work_center_id: Optional[int] = None,
        days: int = 7
    ) -> OeeSummaryOut:
        """
        计算 OEE 综合设备效率 = 时间可用率 (Availability) * 性能表现率 (Performance) * 质量合格率 (Quality)
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)

        # 1. 获取目标工作中心
        query = db.query(WorkCenter).filter(WorkCenter.status == 1)
        if work_center_id:
            query = query.filter(WorkCenter.id == work_center_id)
        work_centers = query.order_by(WorkCenter.sort_code.asc(), WorkCenter.id.asc()).all()

        wc_oee_list: List[WorkCenterOeeOut] = []
        total_avail = 0.0
        total_perf = 0.0
        total_qual = 0.0
        total_oee = 0.0

        for wc in work_centers:
            # 1.1 查询工序执行与工时数据
            executions = db.query(OperationExecution).filter(
                OperationExecution.work_center_id == wc.id,
                OperationExecution.created_at >= cutoff_date
            ).all()

            # 1.2 查询安灯停机故障数据
            andon_events = db.query(AndonEvent).filter(
                AndonEvent.work_center_id == wc.id,
                AndonEvent.created_at >= cutoff_date
            ).all()

            # 实际生产加工工时与安灯停机时长 (分钟)
            actual_work_mins = sum(op.runtime_mins + op.setup_time_mins for op in executions)
            downtime_mins = sum(ae.downtime_minutes for ae in andon_events)

            # Availability: 运行时间 / 计划时间
            planned_time_mins = actual_work_mins + downtime_mins
            if planned_time_mins > 0:
                availability = (actual_work_mins / planned_time_mins) * 100.0
            else:
                availability = 100.0 if downtime_mins == 0 else 0.0
            availability = max(0.0, min(100.0, availability))

            # Performance: 理想工时 / 实际工时
            # standard_labor_hours 单位为小时，转换为分钟
            ideal_time_mins = sum(op.good_qty * (op.standard_labor_hours * 60.0) for op in executions)
            if actual_work_mins > 0 and ideal_time_mins > 0:
                performance = (ideal_time_mins / actual_work_mins) * 100.0
            else:
                performance = 100.0
            performance = max(0.0, min(120.0, performance))

            # Quality: 合格数量 / 生产总数
            good_qty_total = sum(op.good_qty for op in executions)
            defect_qty_total = sum(op.defect_qty for op in executions)
            produced_qty_total = good_qty_total + defect_qty_total
            if produced_qty_total > 0:
                quality = (good_qty_total / produced_qty_total) * 100.0
            else:
                quality = 100.0
            quality = max(0.0, min(100.0, quality))

            # OEE 综合效率
            oee = (availability * performance * quality) / 10000.0
            oee = max(0.0, min(100.0, oee))

            # 1.3 检测工作中心实时运行状态
            # 是否有未消除的安灯异常
            active_andon = db.query(AndonEvent).filter(
                AndonEvent.work_center_id == wc.id,
                AndonEvent.status.in_([AndonStatus.TRIGGERED.value, AndonStatus.RESPONDED.value])
            ).first()

            # 是否有加工中的工序
            running_op = db.query(OperationExecution).filter(
                OperationExecution.work_center_id == wc.id,
                OperationExecution.status == OperationExecutionStatus.IN_PROGRESS.value
            ).order_by(OperationExecution.id.desc()).first()

            status = "IDLE"
            current_traveler_no = None
            current_job_no = None
            current_item_name = None
            current_operator_name = None

            if active_andon:
                status = "FAULT"
            elif running_op:
                status = "RUNNING"
                current_operator_name = running_op.operator_name
                if running_op.traveler:
                    current_traveler_no = running_op.traveler.traveler_no
                    current_job_no = running_op.traveler.job_no
                    if running_op.traveler.material:
                        current_item_name = running_op.traveler.material.name

            item_out = WorkCenterOeeOut(
                work_center_id=wc.id,
                work_center_code=wc.center_code,
                work_center_name=wc.center_name,
                workshop=wc.workshop,
                status=status,
                availability=round(availability, 2),
                performance=round(performance, 2),
                quality=round(quality, 2),
                oee=round(oee, 2),
                current_traveler_no=current_traveler_no,
                current_job_no=current_job_no,
                current_item_name=current_item_name,
                current_operator_name=current_operator_name
            )
            wc_oee_list.append(item_out)

            total_avail += availability
            total_perf += performance
            total_qual += quality
            total_oee += oee

        n = len(wc_oee_list) or 1
        overall_oee = round(total_oee / n, 2)
        overall_avail = round(total_avail / n, 2)
        overall_perf = round(total_perf / n, 2)
        overall_qual = round(total_qual / n, 2)

        return OeeSummaryOut(
            overall_oee=overall_oee,
            overall_availability=overall_avail,
            overall_performance=overall_perf,
            overall_quality=overall_qual,
            work_centers=wc_oee_list
        )

    @staticmethod
    def get_downtime_pareto(db: Session, days: int = 30) -> DowntimeParetoOut:
        """
        停机根因帕累托 80/20 分析 (按照停机时间降序排列并计算累计百分比)
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        events = db.query(AndonEvent).filter(AndonEvent.created_at >= cutoff_date).all()

        group_map: Dict[str, Dict[str, float]] = {}
        for et in AndonEventType:
            group_map[et.value] = {"minutes": 0.0, "count": 0}

        for ev in events:
            t = ev.event_type if ev.event_type in group_map else AndonEventType.EQUIPMENT.value
            group_map[t]["minutes"] += ev.downtime_minutes or 0.0
            group_map[t]["count"] += 1

        total_downtime = sum(v["minutes"] for v in group_map.values())
        total_events = sum(int(v["count"]) for v in group_map.values())

        # 按停机时长从大到小排序
        sorted_types = sorted(group_map.items(), key=lambda x: x[1]["minutes"], reverse=True)

        items: List[ParetoItem] = []
        cumulative = 0.0

        for t_code, data in sorted_types:
            mins = data["minutes"]
            cnt = int(data["count"])
            pct = (mins / total_downtime * 100.0) if total_downtime > 0 else 0.0
            cumulative += pct
            cumulative_capped = min(100.0, cumulative) if cumulative > 0 else 0.0

            items.append(ParetoItem(
                reason_type=t_code,
                reason_label=EVENT_TYPE_LABELS.get(t_code, t_code),
                event_count=cnt,
                downtime_minutes=round(mins, 1),
                percentage=round(pct, 2),
                cumulative_percentage=round(cumulative_capped, 2)
            ))

        return DowntimeParetoOut(
            total_downtime_minutes=round(total_downtime, 1),
            total_events_count=total_events,
            items=items
        )

    @staticmethod
    def get_cockpit_summary(db: Session) -> CockpitSummaryOut:
        """
        全息车间数字化运营驾驶舱聚合大屏数据
        """
        # 1. 核心 KPI 卡片
        active_wo_count = db.query(WorkOrder).filter(
            WorkOrder.status.in_(["RELEASED", "IN_PROGRESS"])
        ).count()

        active_trv_count = db.query(Traveler).filter(
            Traveler.status.in_([TravelerStatus.RELEASED.value, TravelerStatus.IN_PROGRESS.value])
        ).count()

        active_andon_count = db.query(AndonEvent).filter(
            AndonEvent.status.in_([AndonStatus.TRIGGERED.value, AndonStatus.RESPONDED.value])
        ).count()

        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_output = db.query(func.coalesce(func.sum(OperationExecution.good_qty), 0.0)).filter(
            OperationExecution.status == OperationExecutionStatus.COMPLETED.value,
            OperationExecution.clock_out_time >= today_start
        ).scalar() or 0.0

        # 按期交付率：针对已完工的工单
        total_completed_wo = db.query(WorkOrder).filter(WorkOrder.status == "COMPLETED").count()
        if total_completed_wo > 0:
            on_time_wo = db.query(WorkOrder).filter(
                WorkOrder.status == "COMPLETED",
                WorkOrder.due_time != None,
                WorkOrder.updated_at <= WorkOrder.due_time
            ).count()
            on_time_rate = round((on_time_wo / total_completed_wo) * 100.0, 2)
        else:
            on_time_rate = 100.0

        # OEE Summary
        oee_summary = MesAnalyticsService.calculate_oee(db, days=7)
        kpis = CockpitKpiOut(
            active_work_orders_count=active_wo_count,
            active_travelers_count=active_trv_count,
            active_andon_count=active_andon_count,
            today_output_qty=float(today_output),
            overall_oee=oee_summary.overall_oee,
            on_time_delivery_rate=on_time_rate
        )

        # 2. 停机帕累托
        pareto = MesAnalyticsService.get_downtime_pareto(db, days=30)

        # 3. 近 7 日生产产出与不良趋势
        trend_dates: List[str] = []
        qualified_series: List[float] = []
        scrap_series: List[float] = []
        planned_series: List[float] = []

        for d in range(6, -1, -1):
            day_dt = datetime.utcnow() - timedelta(days=d)
            d_str = day_dt.strftime("%m-%d")
            trend_dates.append(d_str)

            d_start = day_dt.replace(hour=0, minute=0, second=0, microsecond=0)
            next_day = d_start + timedelta(days=1)


            # 该日良品数与废品数
            q_sum = db.query(func.coalesce(func.sum(OperationExecution.good_qty), 0.0)).filter(
                OperationExecution.status == OperationExecutionStatus.COMPLETED.value,
                OperationExecution.created_at >= d_start,
                OperationExecution.created_at < next_day
            ).scalar() or 0.0

            s_sum = db.query(func.coalesce(func.sum(OperationExecution.defect_qty), 0.0)).filter(
                OperationExecution.status == OperationExecutionStatus.COMPLETED.value,
                OperationExecution.created_at >= d_start,
                OperationExecution.created_at < next_day
            ).scalar() or 0.0

            p_sum = db.query(func.coalesce(func.sum(Traveler.planned_qty), 0.0)).filter(
                Traveler.created_at >= d_start,
                Traveler.created_at < next_day
            ).scalar() or 0.0

            qualified_series.append(round(float(q_sum), 1))
            scrap_series.append(round(float(s_sum), 1))
            planned_series.append(round(float(p_sum), 1))

        production_trend = DailyProductionTrendOut(
            dates=trend_dates,
            qualified_series=qualified_series,
            scrap_series=scrap_series,
            planned_series=planned_series
        )

        # 4. 班组工人工时与绩效排行 Top 5
        op_records = db.query(
            OperationExecution.operator_name,
            func.count(OperationExecution.id).label("completed_cnt"),
            func.coalesce(func.sum(OperationExecution.runtime_mins), 0.0).label("total_mins"),
            func.coalesce(func.sum(OperationExecution.good_qty), 0.0).label("sum_good"),
            func.coalesce(func.sum(OperationExecution.defect_qty), 0.0).label("sum_defect")
        ).filter(
            OperationExecution.operator_name != None,
            OperationExecution.status == OperationExecutionStatus.COMPLETED.value
        ).group_by(OperationExecution.operator_name).order_by(
            func.sum(OperationExecution.runtime_mins).desc()
        ).limit(5).all()

        operator_rankings: List[OperatorRankingOut] = []
        rank_idx = 1
        for row in op_records:
            name, cnt, total_m, g_sum, d_sum = row
            produced = g_sum + d_sum
            q_rate = (g_sum / produced * 100.0) if produced > 0 else 100.0
            operator_rankings.append(OperatorRankingOut(
                rank=rank_idx,
                operator_name=name,
                completed_ops_count=int(cnt),
                total_work_minutes=round(float(total_m), 1),
                qualified_rate=round(q_rate, 1)
            ))
            rank_idx += 1

        # 5. 非标作业号在制进度监控
        travelers = db.query(Traveler).join(
            Material, Traveler.material_id == Material.id
        ).filter(
            Traveler.status.in_([
                TravelerStatus.CREATED.value,
                TravelerStatus.RELEASED.value,
                TravelerStatus.IN_PROGRESS.value,
                TravelerStatus.PAUSED.value
            ])
        ).order_by(Traveler.id.desc()).limit(8).all()

        job_trackings: List[JobTrackingOut] = []
        for trv in travelers:
            total_ops = len(trv.executions)
            completed_ops = sum(1 for e in trv.executions if e.status == OperationExecutionStatus.COMPLETED.value)
            progress_pct = (completed_ops / total_ops * 100.0) if total_ops > 0 else 0.0

            current_step_name = "待开工"
            current_wc_name = trv.current_work_center.center_name if trv.current_work_center else "未指派"

            for e in trv.executions:
                if e.status in [OperationExecutionStatus.IN_PROGRESS.value, OperationExecutionStatus.PENDING.value]:
                    current_step_name = e.operation_name
                    if e.work_center:
                        current_wc_name = e.work_center.center_name
                    break

            is_delayed = False
            due_str = None
            if trv.work_order and trv.work_order.due_time:
                due_str = trv.work_order.due_time.strftime("%Y-%m-%d")
                if datetime.utcnow() > trv.work_order.due_time:
                    is_delayed = True

            job_trackings.append(JobTrackingOut(
                job_no=trv.job_no,
                work_order_no=trv.work_order.order_no if trv.work_order else "-",
                item_name=trv.material.name if trv.material else "-",
                item_code=trv.material.code if trv.material else "-",
                total_ops=total_ops,
                completed_ops=completed_ops,
                progress_percent=round(progress_pct, 1),
                current_step=current_step_name,
                current_work_center=current_wc_name,
                status=trv.status,
                due_time=due_str,
                is_delayed=is_delayed
            ))

        return CockpitSummaryOut(
            kpis=kpis,
            oee_summary=oee_summary,
            downtime_pareto=pareto,
            production_trend=production_trend,
            operator_rankings=operator_rankings,
            job_trackings=job_trackings
        )


mes_analytics_service = MesAnalyticsService()
