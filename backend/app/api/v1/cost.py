from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.cost import (
    CostRateCreate,
    CostRateOut,
    CostRateUpdate,
    JobCostCardCreate,
    JobCostCardOut,
    JobCostItemOut,
    JobCostSettlementRequest,
    MonthEndCloseCheckRequest,
    MonthEndCloseRequest,
    StdCostRollupRequest,
)
from app.services.cost_service import CostService

router = APIRouter(tags=["ERP 制造成本核算与作业损益 (ERP-CO)"])


# =============================================================================
# 1. 工时与制造费用费率基准
# =============================================================================

@router.get("/rates", summary="查询各工段工时与制造费用基准费率")
def list_cost_rates(
    year_month: Optional[str] = Query(None, description="年月过滤 (如 2026-09)"),
    work_center: Optional[str] = Query(None, description="工段过滤"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:view")),
):
    rates = CostService.list_cost_rates(db, year_month=year_month, work_center=work_center)
    data = [CostRateOut.model_validate(r).model_dump() for r in rates]
    return success_response(data=data)


@router.post("/rates", summary="新增工段工时与制造费用基准费率")
def create_cost_rate(
    data: CostRateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:rollup")),
):
    rate = CostService.create_cost_rate(db, data, current_user=current_user)
    return success_response(
        data=CostRateOut.model_validate(rate).model_dump(),
        msg="费率基准创建成功",
    )


@router.put("/rates/{rate_id}", summary="修改工段工时与制造费用基准费率")
def update_cost_rate(
    rate_id: int,
    data: CostRateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:rollup")),
):
    rate = CostService.update_cost_rate(db, rate_id, data, current_user=current_user)
    return success_response(
        data=CostRateOut.model_validate(rate).model_dump(),
        msg="费率基准更新成功",
    )


# =============================================================================
# 2. 标准成本多级卷积 (Standard Cost Rollup)
# =============================================================================

@router.post("/rollup", summary="基于有效 MBOM 与工艺路线递归卷积计算标准成本")
def rollup_standard_cost(
    data: StdCostRollupRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:rollup")),
):
    res = CostService.calculate_standard_cost(
        db,
        material_id=data.material_id,
        quantity=data.quantity,
        year_month=data.effective_year_month,
    )
    return success_response(data=res.model_dump(), msg="标准成本卷积试算完成")


# =============================================================================
# 3. 非标作业成本卡片管理 (Job Cost Card)
# =============================================================================

@router.get("/cards", summary="分页查询非标作业成本卡片台账")
def list_job_cards(
    job_no: Optional[str] = Query(None, description="非标作业号模糊查询 (T26xxx/P26xxx)"),
    settlement_status: Optional[str] = Query(None, description="结算状态过滤 (IN_PROGRESS, SETTLED, CLOSED)"),
    material_id: Optional[int] = Query(None, description="产成品物料ID过滤"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:view")),
):
    skip = (page - 1) * size
    cards, total = CostService.list_job_cards(
        db,
        skip=skip,
        limit=size,
        job_no=job_no,
        settlement_status=settlement_status,
        material_id=material_id,
    )
    items = [JobCostCardOut.model_validate(c).model_dump() for c in cards]
    return success_response(
        data={
            "items": items,
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/cards", summary="创建并初始化非标作业成本卡片台账")
def create_job_card(
    data: JobCostCardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:rollup")),
):
    card = CostService.create_job_card(db, data, current_user=current_user)
    return success_response(
        data=JobCostCardOut.model_validate(card).model_dump(),
        msg="非标作业成本卡片创建成功，标准成本已自动卷积计算",
    )


@router.get("/cards/{job_no}", summary="查询非标作业成本卡片详情与流水凭证")
def get_job_card_detail(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:view")),
):
    card = CostService.get_job_card(db, job_no=job_no)
    items = [JobCostItemOut.model_validate(it).model_dump() for it in card.items if not it.is_deleted]
    card_dict = JobCostCardOut.model_validate(card).model_dump()
    card_dict["items"] = items
    card_dict["items_count"] = len(items)
    return success_response(data=card_dict)


# =============================================================================
# 4. 凭证归集、完工结算与月结控制
# =============================================================================

@router.post("/cards/{job_no}/collect", summary="触发非标作业四维实际成本凭证自动归集")
def collect_job_costs(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:close")),
):
    res = CostService.collect_job_costs(db, job_no=job_no, current_user=current_user)
    return success_response(data=res.model_dump(), msg=f"作业 {job_no} 实际成本凭证归集完成")


@router.post("/cards/{job_no}/settle", summary="工单完工结转实际成本")
def settle_job_card(
    job_no: str,
    data: Optional[JobCostSettlementRequest] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:close")),
):
    completed_qty = data.completed_qty if data else None
    notes = data.notes if data else None
    card = CostService.settle_job_card(
        db,
        job_no=job_no,
        completed_qty=completed_qty,
        notes=notes,
        current_user=current_user,
    )
    return success_response(
        data=JobCostCardOut.model_validate(card).model_dump(),
        msg=f"作业 {job_no} 完工结算完成",
    )


@router.post("/month-end/check", summary="月结封账前置健康度检查 (阻断校验)")
def check_month_end_close(
    data: MonthEndCloseCheckRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:close")),
):
    res = CostService.check_month_end_close(db, year_month=data.year_month)
    return success_response(data=res.model_dump(), msg="月结前置校验执行完成")


@router.post("/month-end/close", summary="执行月结封账与成本归档")
def execute_month_end_close(
    data: MonthEndCloseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:close")),
):
    res = CostService.execute_month_end_close(
        db,
        year_month=data.year_month,
        force=data.force,
        current_user=current_user,
    )
    return success_response(data=res.model_dump(), msg=f"期间 {data.year_month} 月结封账归档成功")


# =============================================================================
# 5. 非标作业获利分析损益表 (Job PnL Statement)
# =============================================================================

@router.get("/cards/{job_no}/pnl", summary="查询非标作业获利分析损益表 (毛利与四维差异分解)")
def get_job_pnl(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:cost:pnl:view")),
):
    statement = CostService.get_job_pnl_statement(db, job_no=job_no)
    return success_response(data=statement.model_dump())
