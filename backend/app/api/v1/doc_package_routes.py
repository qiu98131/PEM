from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.doc_distribution import (
    DocDistributionCreate,
    GenerateWorkOrdersRequest,
)
from app.services.document_service import DocumentService

router = APIRouter()

# ==================== 成套技术资料编制受控发放与车间工单联动 ====================

@router.get("/tech-packages/seq/next-dist-no", summary="获取建议成套发放单号 DIST-(T|P)YYNNN-XX")
def get_next_distribution_no(
    job_no: str = Query(..., description="非标作业号，例如 T26012"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    next_no = DocumentService.get_next_dist_no(db=db, job_no=job_no)
    return success_response(data={"job_no": job_no.strip().upper(), "next_dist_no": next_no})


@router.post("/tech-packages/distribute", summary="成套技术资料受控发放（加盖受控章并联动车间工单）")
def batch_distribute_tech_package(
    req: DocDistributionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:distribute"))
):
    res = DocumentService.batch_distribute_tech_package(
        db=db,
        user=current_user,
        job_no=req.job_no,
        title=req.title,
        target_depts=req.target_depts,
        items=[it.model_dump() for it in req.items],
        dist_no=req.dist_no,
        dist_type=req.dist_type or "TECH_PACKAGE",
        remark=req.remark,
        auto_generate_work_orders=req.auto_generate_work_orders
    )
    return success_response(data=res, msg=res.get("msg", "技术资料成套受控发放成功"))


@router.post("/tech-packages/generate-work-orders", summary="根据受控发放单明细联动生成车间工单")
def generate_work_orders_from_distribution(
    req: GenerateWorkOrdersRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:order:create"))
):
    res = DocumentService.generate_work_orders_from_distribution(
        db=db,
        dist_id=req.dist_id,
        user=current_user,
        target_depts=req.target_depts
    )
    return success_response(data=res, msg=f"成功根据发放单生成/更新 {len(res)} 笔生产工单")


@router.get("/tech-packages/distributions/list", summary="分页查询成套技术资料发放单台账")
def list_doc_distributions(
    job_no: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.list_distributions(
        db=db,
        job_no=job_no,
        status=status,
        page=page,
        size=size
    )
    return success_response(data=res)


@router.get("/tech-packages/distributions/{dist_id}", summary="获取成套技术资料发放单详情与关联工单")
def get_doc_distribution_detail(
    dist_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.get_distribution_detail(db=db, dist_id=dist_id)
    return success_response(data=res)


@router.get("/tech-packages/{job_no}", summary="获取某非标作业号成套技术资料包（图纸与技术通知单）")
def get_tech_data_package(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:doc:view"))
):
    res = DocumentService.get_tech_data_package(db=db, job_no=job_no)
    return success_response(data=res)


