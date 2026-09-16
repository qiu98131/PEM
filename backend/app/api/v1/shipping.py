from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.shipping import (
    ShippingConfirm,
    ShippingCreate,
    ShippingOut,
    ShippingUpdate,
)
from app.services.shipping_service import ShippingService

router = APIRouter(prefix="/erp/shipping", tags=["ERP 包装发货与出库交付"])


@router.get("", summary="获取包装发货单列表")
def list_shippings(
    job_no: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:shipping:view")),
):
    items, total = ShippingService.list_shippings(
        db, job_no=job_no, status=status, page=page, size=size
    )
    return success_response(
        data={
            "items": [ShippingOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("", summary="编制包装发货单")
def create_shipping(
    payload: ShippingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:shipping:create")),
):
    record = ShippingService.create_shipping(db, payload, current_user)
    return success_response(
        data=ShippingOut.model_validate(record).model_dump(),
        msg="发货包装单已建立",
    )


@router.get("/{shipping_id}", summary="获取发货单详情")
def get_shipping(
    shipping_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:shipping:view")),
):
    record = ShippingService.get_shipping(db, shipping_id)
    return success_response(data=ShippingOut.model_validate(record).model_dump())


@router.put("/{shipping_id}", summary="更新包装发货单")
def update_shipping(
    shipping_id: int,
    payload: ShippingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:shipping:edit")),
):
    record = ShippingService.update_shipping(db, shipping_id, payload, current_user)
    return success_response(
        data=ShippingOut.model_validate(record).model_dump(),
        msg="发货单已更新",
    )


@router.post("/{shipping_id}/confirm", summary="出厂放行确认发运出库")
def confirm_shipping(
    shipping_id: int,
    payload: ShippingConfirm,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:shipping:confirm")),
):
    record = ShippingService.confirm_shipping(db, shipping_id, payload, current_user)
    return success_response(
        data=ShippingOut.model_validate(record).model_dump(),
        msg="发货出库成功，已生成出库凭证并推进订单状态为已交付",
    )
