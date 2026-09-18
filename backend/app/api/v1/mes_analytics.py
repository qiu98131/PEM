from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.services.mes_analytics_service import mes_analytics_service

router = APIRouter(prefix="/mes", tags=["MES-车间运营驾驶舱与OEE分析"])


@router.get("/analytics/oee", summary="获取车间及各工位 OEE 综合设备稼动率")
def get_oee_metrics(
    work_center_id: Optional[int] = Query(None, description="工作中心ID (可选)"),
    days: int = Query(7, ge=1, le=365, description="统计时间跨度 (天)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:analytics:view")),
):
    """
    计算并获取车间整体及各工位的 OEE 三要素 (时间可用率 * 性能表现率 * 质量合格率)
    """
    res = mes_analytics_service.calculate_oee(
        db=db, work_center_id=work_center_id, days=days
    )
    return success_response(data=res)


@router.get("/analytics/downtime-pareto", summary="获取机台停机根因帕累托 80/20 分析")
def get_downtime_pareto(
    days: int = Query(30, ge=1, le=365, description="统计时间跨度 (天)"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:analytics:view")),
):
    """
    基于安灯异常停机数据，按故障类型聚合分析停机分钟数并生成帕累托 80/20 累计分布
    """
    res = mes_analytics_service.get_downtime_pareto(db=db, days=days)
    return success_response(data=res)


@router.get("/analytics/cockpit", summary="获取车间数字化运营驾驶舱全息大屏数据")
def get_cockpit_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:cockpit:view")),
):
    """
    聚合输出车间核心 KPI、实时 OEE、停机帕累托、产出趋势、班组工时排行榜与非标作业号在制监控
    """
    res = mes_analytics_service.get_cockpit_summary(db=db)
    return success_response(data=res)
