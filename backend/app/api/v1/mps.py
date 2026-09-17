from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.plan import (
    MpsLineBatchUpdateRequest,
    MpsVersionCreate,
    MpsVersionOut,
    MpsVersionUpdate,
)
from app.services.mps_service import mps_service

router = APIRouter(tags=["ERP 主生产计划 MPS"])


@router.get("/versions/next-no", summary="获取建议的下一个MPS版本号")
def get_next_version_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:view")),
):
    next_no = mps_service.generate_next_version_no(db)
    return success_response(data={"next_version_no": next_no})


@router.post("/versions", summary="创建MPS主生产计划版本")
def create_mps_version(
    data: MpsVersionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:create")),
):
    version = mps_service.create_version(
        db, data, user_id=current_user.id, user_name=current_user.name or current_user.username
    )
    return success_response(
        data=MpsVersionOut.model_validate(version),
        msg="MPS主生产计划版本创建成功",
    )


@router.get("/versions", summary="分页获取MPS版本列表")
def list_mps_versions(
    status: Optional[str] = Query(None, description="按状态过滤: DRAFT, SIMULATED, RELEASED, FROZEN"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:view")),
):
    items, total = mps_service.list_versions(db, status=status, page=page, size=size)
    return success_response(
        data={
            "items": [item.model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/versions/diff", summary="两版本MPS排产差异比对")
def diff_mps_versions(
    base_id: int = Query(..., description="基准版本ID"),
    compare_id: int = Query(..., description="对比版本ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:view")),
):
    diff_result = mps_service.diff_versions(db, base_id=base_id, compare_id=compare_id)
    return success_response(data=diff_result.model_dump())


@router.get("/versions/{version_id}", summary="获取MPS版本详情")
def get_mps_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:view")),
):
    version = mps_service.get_version(db, version_id)
    out = MpsVersionOut.model_validate(version)
    out.total_lines = len(version.lines)
    out.total_demand_qty = sum(line.demand_qty for line in version.lines)
    out.total_produce_qty = sum(line.produce_qty for line in version.lines)
    return success_response(data=out.model_dump())


@router.put("/versions/{version_id}", summary="更新MPS版本基础信息")
def update_mps_version(
    version_id: int,
    data: MpsVersionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:edit")),
):
    version = mps_service.update_version(db, version_id, data)
    return success_response(data=MpsVersionOut.model_validate(version), msg="MPS版本更新成功")


@router.post("/versions/{version_id}/calculate", summary="执行MPS排产试算与需求归集")
def calculate_mps(
    version_id: int,
    order_ids: Optional[list[int]] = Query(None, description="指定订单ID列表过滤"),
    job_no: Optional[str] = Query(None, description="指定非标作业号过滤"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:calc")),
):
    version = mps_service.calculate_mps(db, version_id, order_ids=order_ids, job_no=job_no)
    return success_response(
        data=MpsVersionOut.model_validate(version),
        msg=f"MPS排产试算完成，成功汇集生成 {len(version.lines)} 条周桶计划明细",
    )


@router.put("/versions/{version_id}/lines", summary="批量微调MPS周桶明细行")
def batch_update_mps_lines(
    version_id: int,
    request: MpsLineBatchUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:edit")),
):
    version = mps_service.batch_update_lines(db, version_id, request)
    return success_response(
        data=MpsVersionOut.model_validate(version),
        msg="MPS周桶明细调整保存成功",
    )


@router.post("/versions/{version_id}/publish", summary="正式发布MPS版本并锁定PIR")
def publish_mps_version(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:publish")),
):
    version = mps_service.publish_version(
        db, version_id, user_id=current_user.id, user_name=current_user.name or current_user.username
    )
    return success_response(
        data=MpsVersionOut.model_validate(version),
        msg="MPS主生产计划发布成功，计划独立需求(PIR)已固化，前序生效版本已自动归档冻结",
    )


@router.get("/versions/{version_id}/board", summary="获取MPS周桶排产看板数据")
def get_mps_board(
    version_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:mps:view")),
):
    board = mps_service.get_board_data(db, version_id)
    return success_response(data=board.model_dump())
