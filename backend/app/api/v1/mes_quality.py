from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.mes_m3 import (
    AsBuiltAssembleRequest,
    QualityInspectionCreateRequest,
)
from app.services.mes_quality_genealogy_service import mes_quality_service

router = APIRouter(prefix="/mes", tags=["MES-工序质量门禁与装配谱系追溯"])


# ==================== 1. 工序质量门禁 (Quality Gate) ====================
@router.post("/quality/inspect", summary="录入工序质量检验与门禁放行判定")
def create_quality_inspection(
    req: QualityInspectionCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:quality:inspect")),
):
    inspection = mes_quality_service.create_quality_inspection(
        db=db, req=req, inspector=current_user
    )
    out = mes_quality_service._to_inspection_out(inspection)
    msg = f"检验单 [{inspection.inspection_no}] 录入成功！结论: {inspection.check_result}"
    if inspection.check_result == "PASS":
        msg += "，质量门禁已放行过站"
    elif inspection.check_result == "FAIL":
        msg += "，工序已被质量锁定拦截"
    return success_response(data=out, msg=msg)


@router.get("/quality/inspections", summary="查询车间质量检验台账列表")
def list_quality_inspections(
    traveler_id: Optional[int] = Query(None, description="流转卡ID"),
    operation_execution_id: Optional[int] = Query(None, description="工步执行ID"),
    inspection_type: Optional[str] = Query(None, description="检验类型: FIRST_PIECE, IN_PROCESS, FINAL"),
    check_result: Optional[str] = Query(None, description="结论: PASS, FAIL, CONCESSION"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:quality:view")),
):
    res = mes_quality_service.list_quality_inspections(
        db=db,
        traveler_id=traveler_id,
        operation_execution_id=operation_execution_id,
        inspection_type=inspection_type,
        check_result=check_result,
        page=page,
        size=size,
    )
    return success_response(data=res)


# ==================== 2. 装配谱系 (As-Built Genealogy) ====================
@router.post("/genealogy/assemble", summary="整机装配扫码上件录入 (防重装防混料)")
def record_component_assembly(
    req: AsBuiltAssembleRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:genealogy:assemble")),
):
    genealogy = mes_quality_service.record_assembly_component(
        db=db, req=req, operator=current_user
    )
    return success_response(
        data=genealogy,
        msg=f"零部件 [{genealogy.component_code} {genealogy.component_name}] 已成功装配绑定至成台 [{genealogy.parent_serial_no}]",
    )


@router.get("/genealogy/{traveler_id}", summary="查询流转卡当前实际装配零部件谱系清单")
def get_traveler_genealogy(
    traveler_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:genealogy:view")),
):
    items = mes_quality_service.get_traveler_genealogy(db=db, traveler_id=traveler_id)
    return success_response(data=items)


# ==================== 3. 全息产品履历正反向追溯 ====================
@router.get("/genealogy/trace/query", summary="全息正反向质量履历追溯 (按机台SN/流转卡/零件SN/批次号)")
def trace_product_history(
    query_code: str = Query(..., min_length=2, description="成台序列号/流转卡号/工单号/零件序列号/批次号"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:genealogy:view")),
):
    trace_data = mes_quality_service.trace_product_history(db=db, query_code=query_code)
    return success_response(data=trace_data)
