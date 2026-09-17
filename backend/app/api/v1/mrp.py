from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.plan import (
    MrpConvertRequest,
    MrpRunCreate,
    MrpRunOut,
    MrpSuggestionOut,
)
from app.services.mrp_service import mrp_service

router = APIRouter(tags=["ERP 物料需求计划 MRP"])


@router.get("/runs/next-no", summary="获取建议的下一个MRP批次号")
def get_next_run_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:view")),
):
    next_no = mrp_service.generate_next_run_no(db)
    return success_response(data={"next_run_no": next_no})


@router.post("/runs", summary="发起并执行MRP物料需求计划计算")
def create_and_run_mrp(
    data: MrpRunCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:run")),
):
    run = mrp_service.run_mrp(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=MrpRunOut.model_validate(run),
        msg=f"MRP运算成功，已生成 {run.total_suggestions} 条计划建议，耗时 {run.duration_ms}ms",
    )


@router.get("/runs", summary="分页查询MRP运行批次历史")
def list_mrp_runs(
    scope: Optional[str] = Query(None, description="按运算范围过滤: ALL, JOB"),
    job_no: Optional[str] = Query(None, description="按作业号过滤"),
    status: Optional[str] = Query(None, description="按运行状态过滤: RUNNING, SUCCESS, FAILED"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:view")),
):
    items, total = mrp_service.list_runs(
        db, page=page, size=size, scope=scope, job_no=job_no, status=status
    )
    return success_response(
        data={
            "items": [MrpRunOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/runs/{run_id}", summary="获取指定MRP批次详情")
def get_mrp_run(
    run_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:view")),
):
    run = mrp_service.get_run_by_id(db, run_id)
    return success_response(data=MrpRunOut.model_validate(run).model_dump())


@router.get("/runs/{run_id}/suggestions", summary="查询MRP批次生成的物料需求建议清单")
def list_mrp_suggestions(
    run_id: int,
    suggest_type: Optional[str] = Query(None, description="建议类型: PUR, PRO"),
    job_no: Optional[str] = Query(None, description="作业号"),
    material_code: Optional[str] = Query(None, description="物料编码模糊匹配"),
    is_firm: Optional[bool] = Query(None, description="是否锁定"),
    status: Optional[str] = Query(None, description="状态: PENDING, CONVERTED"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(50, ge=1, le=200, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:view")),
):
    items, total = mrp_service.list_suggestions(
        db,
        run_id=run_id,
        suggest_type=suggest_type,
        job_no=job_no,
        material_code=material_code,
        is_firm=is_firm,
        status=status,
        page=page,
        size=size,
    )
    out_items = []
    for item in items:
        out = MrpSuggestionOut.model_validate(item)
        if item.parent_material:
            out.parent_material_code = item.parent_material.code
            out.parent_material_name = item.parent_material.name
        out_items.append(out.model_dump())

    return success_response(
        data={
            "items": out_items,
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/suggestions/{suggestion_id}/pegging", summary="根据建议ID获取Pegging需求追溯树")
def get_suggestion_pegging(
    suggestion_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:view")),
):
    tree = mrp_service.get_pegging_tree(db, suggestion_id)
    return success_response(data=tree.model_dump())


@router.post("/suggestions/{suggestion_id}/firm", summary="切换MRP建议的人工锁定状态")
def firm_suggestion(
    suggestion_id: int,
    is_firm: bool = Query(..., description="是否锁定: true锁定, false解锁"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:edit")),
):
    sug = mrp_service.firm_suggestion(db, suggestion_id, is_firm=is_firm)
    return success_response(
        data=MrpSuggestionOut.model_validate(sug).model_dump(),
        msg="人工锁定状态已成功变更",
    )


@router.post("/suggestions/convert", summary="批量将计划建议转化为车间工单或采购请购")
def convert_suggestions(
    request: MrpConvertRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mrp:convert")),
):
    result = mrp_service.convert_suggestions(
        db,
        request,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=result.model_dump(),
        msg=f"批量转化完成：成功 {result.success_count} 笔，失败/跳过 {result.failed_count} 笔",
    )
