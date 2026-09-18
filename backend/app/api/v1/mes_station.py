from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.mes_m2 import (
    AndonResolveRequest,
    AndonRespondRequest,
    AndonTriggerRequest,
)
from app.services.mes_station_service import mes_station_service

router = APIRouter(prefix="/mes", tags=["MES-工位作业终端与安灯协同"])


# ==================== 1. 工位机作业台账上下文与 EWI ====================
@router.get("/stations/{station_id}/context", summary="获取工位当前在制作业上下文与安灯警报")
def get_station_context(
    station_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:station:view")),
):
    ctx = mes_station_service.get_work_center_context(db=db, work_center_id=station_id)
    return success_response(data=ctx)


@router.get("/stations/ewi/{execution_id}", summary="获取工序 EWI 电子作业指导与伴生 3D/PDF 图纸")
def get_ewi_detail(
    execution_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:station:view")),
):
    ewi = mes_station_service.get_ewi_detail(db=db, execution_id=execution_id)
    return success_response(data=ewi)


# ==================== 2. 现场安灯 (Andon) 呼叫与响应处置 ====================
@router.post("/andon/trigger", summary="工位现场发起安灯呼叫 (缺料/设备故障/图纸疑问)")
def trigger_andon(
    req: AndonTriggerRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:create")),
):
    andon = mes_station_service.trigger_andon_event(db=db, req=req, reporter=current_user)
    out = mes_station_service._to_andon_out(db, andon)
    return success_response(data=out, msg=f"安灯呼叫已发出！单号 [{andon.event_no}]，已同步推送一级钉钉责任人")


@router.post("/andon/{event_id}/respond", summary="现场安灯接单响应")
def respond_andon(
    event_id: int,
    req: AndonRespondRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:handle")),
):
    andon = mes_station_service.respond_andon_event(
        db=db, event_id=event_id, responder=current_user, req=req
    )
    out = mes_station_service._to_andon_out(db, andon)
    return success_response(data=out, msg="接单响应成功，正在处置排查现场异常")


@router.post("/andon/{event_id}/resolve", summary="现场安灯排除消警恢复运行")
def resolve_andon(
    event_id: int,
    req: AndonResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:handle")),
):
    andon = mes_station_service.resolve_andon_event(
        db=db, event_id=event_id, resolver=current_user, req=req
    )
    out = mes_station_service._to_andon_out(db, andon)
    return success_response(data=out, msg="安灯异常已排除，机台声光报警解除并恢复正常生产！")


@router.post("/andon/{event_id}/close", summary="安灯事件闭环归档")
def close_andon(
    event_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:handle")),
):
    andon = mes_station_service.close_andon_event(db=db, event_id=event_id, closer=current_user)
    out = mes_station_service._to_andon_out(db, andon)
    return success_response(data=out, msg="安灯记录已闭环归档")


@router.get("/andon/events", summary="查询车间安灯事件台账看板")
def list_andon_events(
    work_center_id: Optional[int] = Query(None, description="工作中心ID"),
    event_type: Optional[str] = Query(None, description="异常类别"),
    status: Optional[str] = Query(None, description="状态"),
    severity: Optional[str] = Query(None, description="紧急等级"),
    keyword: Optional[str] = Query(None, description="单号/标题/描述/上报人"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:view")),
):
    res = mes_station_service.list_andon_events(
        db=db,
        work_center_id=work_center_id,
        event_type=event_type,
        status=status,
        severity=severity,
        keyword=keyword,
        page=page,
        size=size,
    )
    return success_response(data=res)


@router.post("/andon/check-escalation", summary="安灯超时升级阶梯巡检")
def check_andon_escalation(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:andon:view")),
):
    escalated = mes_station_service.escalate_timed_out_andons(db=db)
    return success_response(
        data={"escalated_count": len(escalated), "escalated_items": escalated},
        msg=f"安灯升级巡检完毕，本次触发升级 {len(escalated)} 项",
    )
