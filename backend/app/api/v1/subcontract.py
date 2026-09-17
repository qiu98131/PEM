from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.subcontract import (
    MrpSubConvertToOrderRequest,
    SubcontractInspectRequest,
    SubcontractIssueRequest,
    SubcontractOrderCreate,
    SubcontractOrderOut,
    SubcontractOrderUpdate,
)
from app.services.subcontract_service import subcontract_service

router = APIRouter(tags=["ERP 工序外协与机加委外管理 (ERP-MM-SUB)"])


@router.get("/orders/next-no", summary="获取建议的下一个外协订单号")
def get_next_order_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:view")),
):
    next_no = subcontract_service.generate_order_no(db)
    return success_response(data={"next_order_no": next_no})


@router.post("/orders", summary="创建外协委外订单 (SCO)")
def create_subcontract_order(
    data: SubcontractOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:edit")),
):
    order = subcontract_service.create_order(db, data, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="外协委外订单创建成功",
    )


@router.get("/orders", summary="分页查询外协委外订单列表")
def list_subcontract_orders(
    order_no: Optional[str] = Query(None, description="外协订单号模糊过滤"),
    supplier_id: Optional[int] = Query(None, description="供应商ID过滤"),
    status: Optional[str] = Query(None, description="状态过滤"),
    job_no: Optional[str] = Query(None, description="非标作业号过滤 (T26xxx/P26xxx)"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:view")),
):
    items, total = subcontract_service.list_orders(
        db,
        order_no=order_no,
        supplier_id=supplier_id,
        status=status,
        job_no=job_no,
        page=page,
        size=size,
    )
    return success_response(
        data={
            "items": [SubcontractOrderOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/orders/{order_id}", summary="获取指定外协委外订单详情")
def get_subcontract_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:view")),
):
    order = subcontract_service.get_order_by_id(db, order_id)
    return success_response(data=SubcontractOrderOut.model_validate(order).model_dump())


@router.put("/orders/{order_id}", summary="修改外协委外订单基本信息 (限草案)")
def update_subcontract_order(
    order_id: int,
    data: SubcontractOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:edit")),
):
    order = subcontract_service.update_order(db, order_id, data, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="外协订单修改成功",
    )


@router.post("/orders/{order_id}/approve", summary="审批通过外协委外订单")
def approve_subcontract_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:approve")),
):
    order = subcontract_service.approve_order(db, order_id, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="外协订单审批通过",
    )


@router.post("/orders/convert-from-mrp", summary="承接 MRP 建议一键转化为外协委外订单")
def convert_from_mrp_suggestions(
    data: MrpSubConvertToOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:edit")),
):
    order = subcontract_service.convert_from_mrp_suggestions(db, data, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="MRP 外协建议转化订单成功",
    )


@router.post("/orders/{order_id}/issue", summary="委外加工毛坯/原材料发出调拨 (扣减库存)")
def issue_subcontract_components(
    order_id: int,
    data: SubcontractIssueRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:issue")),
):
    data.order_id = order_id
    order = subcontract_service.issue_components(db, data, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="外协毛坯发料调拨出库成功",
    )


@router.post("/orders/{order_id}/inspect", summary="外协加工件回厂质检与入库过账 (增加库存)")
def inspect_and_receive_subcontract(
    order_id: int,
    data: SubcontractInspectRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:inspect")),
):
    data.order_id = order_id
    order = subcontract_service.inspect_and_receive(db, data, current_user=current_user)
    return success_response(
        data=SubcontractOrderOut.model_validate(order).model_dump(),
        msg="外协回厂质检入库成功",
    )


@router.get("/orders/{order_id}/settlement", summary="获取外协委外加工费结算对账汇总")
def get_subcontract_settlement(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:subcontract:view")),
):
    summary = subcontract_service.get_settlement_summary(db, order_id)
    return success_response(data=summary.model_dump())
