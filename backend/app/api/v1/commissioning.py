from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.commissioning import (
    CommissioningCreate,
    CommissioningElecSign,
    CommissioningMechSign,
    CommissioningOut,
    CommissioningUpdate,
)
from app.services.commissioning_service import CommissioningService

router = APIRouter(prefix="/mes/commissioning", tags=["MES 机械与自动化协同联机调试"])


@router.get("", summary="获取联机调试单列表")
def list_commissionings(
    job_no: Optional[str] = None,
    status: Optional[str] = None,
    overall_result: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:view")),
):
    items, total = CommissioningService.list_commissionings(
        db, job_no=job_no, status=status, overall_result=overall_result, page=page, size=size
    )
    return success_response(
        data={
            "items": [CommissioningOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("", summary="创建联机调试单")
def create_commissioning(
    payload: CommissioningCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:create")),
):
    record = CommissioningService.create_commissioning(db, payload, current_user)
    return success_response(
        data=CommissioningOut.model_validate(record).model_dump(),
        msg="联机调试单已创建",
    )


@router.get("/{comm_id}", summary="获取联机调试单详情")
def get_commissioning(
    comm_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:view")),
):
    record = CommissioningService.get_commissioning(db, comm_id)
    return success_response(data=CommissioningOut.model_validate(record).model_dump())


@router.put("/{comm_id}", summary="更新联机调试单")
def update_commissioning(
    comm_id: int,
    payload: CommissioningUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:edit")),
):
    record = CommissioningService.update_commissioning(db, comm_id, payload, current_user)
    return success_response(
        data=CommissioningOut.model_validate(record).model_dump(),
        msg="调试记录已更新",
    )


@router.post("/{comm_id}/sign-mech", summary="机械工程师签署联机调试结论")
def sign_mech_commissioning(
    comm_id: int,
    payload: CommissioningMechSign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:sign")),
):
    record = CommissioningService.sign_mech(db, comm_id, payload, current_user)
    return success_response(
        data=CommissioningOut.model_validate(record).model_dump(),
        msg="机械调试结论与签名已提交",
    )


@router.post("/{comm_id}/sign-elec", summary="自动化工程师签署联机调试结论")
def sign_elec_commissioning(
    comm_id: int,
    payload: CommissioningElecSign,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("mes:commissioning:sign")),
):
    record = CommissioningService.sign_elec(db, comm_id, payload, current_user)
    return success_response(
        data=CommissioningOut.model_validate(record).model_dump(),
        msg="自动化调试结论与签名已提交",
    )
