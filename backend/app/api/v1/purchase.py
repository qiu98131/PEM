from typing import Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.purchase import (
    PurchaseInvoiceCreate,
    PurchaseInvoiceOut,
    PurchaseOrderApproveRequest,
    PurchaseOrderCreate,
    PurchaseOrderOut,
    PurchaseReceiptCreate,
    PurchaseReceiptOut,
    PurchaseReceiptQcRequest,
    PurchaseReqConvertToPoRequest,
    PurchaseReqCreate,
    PurchaseReqOut,
    SupplierPriceCreate,
    SupplierPriceOut,
)
from app.services.purchase_service import purchase_service

router = APIRouter(tags=["ERP 采购管理与供应商协同"])


# ==================== 1. 采购请购单 (PR) API ====================

@router.get("/requisitions/next-no", summary="获取建议的下一个请购单号")
def get_next_pr_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    next_no = purchase_service.generate_pr_no(db)
    return success_response(data={"next_pr_no": next_no})


@router.post("/requisitions", summary="创建采购请购单 (支持手工新增与 MRP 建议转化)")
def create_requisition(
    data: PurchaseReqCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    req = purchase_service.create_requisition(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseReqOut.model_validate(req).model_dump(),
        msg="请购单创建成功",
    )


@router.get("/requisitions", summary="分页查询采购请购单列表")
def list_requisitions(
    status: Optional[str] = Query(None, description="状态过滤: DRAFT, PENDING_APPROVAL, APPROVED, CLOSED, REJECTED"),
    source_type: Optional[str] = Query(None, description="来源过滤: MRP, MANUAL, EMERGENCY"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    items, total = purchase_service.list_requisitions(
        db, status=status, source_type=source_type, page=page, size=size
    )
    return success_response(
        data={
            "items": [PurchaseReqOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/requisitions/{req_id}", summary="获取指定请购单详情")
def get_requisition(
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    req = purchase_service.get_requisition(db, req_id)
    return success_response(data=PurchaseReqOut.model_validate(req).model_dump())


@router.post("/requisitions/{req_id}/submit", summary="提交请购单进入审批")
def submit_requisition(
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    req = purchase_service.submit_requisition(db, req_id)
    return success_response(
        data=PurchaseReqOut.model_validate(req).model_dump(),
        msg="请购单已提交审批",
    )


@router.post("/requisitions/{req_id}/approve", summary="审批通过请购单")
def approve_requisition(
    req_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:approve")),
):
    req = purchase_service.approve_requisition(db, req_id, user_id=current_user.id)
    return success_response(
        data=PurchaseReqOut.model_validate(req).model_dump(),
        msg="请购单已批准，已进入待转采购订单池",
    )


@router.post("/requisitions/convert-to-po", summary="合并请购明细行并按供应商归集生成采购订单")
def convert_requisition_lines_to_po(
    data: PurchaseReqConvertToPoRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    pos = purchase_service.convert_reqs_to_po(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=[PurchaseOrderOut.model_validate(po).model_dump() for po in pos],
        msg=f"成功将请购行合并归集生成 {len(pos)} 张采购订单草案",
    )


# ==================== 2. 采购订单 (PO) API ====================

@router.get("/orders/next-no", summary="获取建议的下一个采购订单号")
def get_next_po_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    next_no = purchase_service.generate_po_no(db)
    return success_response(data={"next_po_no": next_no})


@router.post("/orders", summary="手动录入创建采购订单")
def create_order(
    data: PurchaseOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    po = purchase_service.create_purchase_order(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseOrderOut.model_validate(po).model_dump(),
        msg="采购订单创建成功" + (" (提示: 包含价格超限物料，需会签审批)" if po.price_over_limit else ""),
    )


@router.get("/orders", summary="分页查询采购订单列表")
def list_orders(
    supplier_id: Optional[int] = Query(None, description="按供应商ID过滤"),
    status: Optional[str] = Query(None, description="按订单状态过滤: DRAFT, PENDING_APPROVAL, IN_TRANSIT, PARTIALLY_RECEIVED, RECEIVED, CLOSED, CANCELLED"),
    price_over_limit: Optional[bool] = Query(None, description="按是否价格超限过滤"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    items, total = purchase_service.list_orders(
        db,
        supplier_id=supplier_id,
        status=status,
        price_over_limit=price_over_limit,
        page=page,
        size=size,
    )
    return success_response(
        data={
            "items": [PurchaseOrderOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/orders/{po_id}", summary="获取指定采购订单详情")
def get_order(
    po_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    po = purchase_service.get_order(db, po_id)
    return success_response(data=PurchaseOrderOut.model_validate(po).model_dump())


@router.post("/orders/{po_id}/approve", summary="审批通过采购订单 (入途生效)")
def approve_order(
    po_id: int,
    approve_data: PurchaseOrderApproveRequest = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:approve")),
):
    po = purchase_service.approve_purchase_order(
        db,
        po_id,
        approve_data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseOrderOut.model_validate(po).model_dump(),
        msg="采购订单已审批通过，正式进入入途 (IN_TRANSIT) 状态",
    )


# ==================== 3. 采购收货通知与质检 (GR & IQC) API ====================

@router.get("/receipts/next-no", summary="获取建议的下一个收货通知单号")
def get_next_receipt_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    next_no = purchase_service.generate_receipt_no(db)
    return success_response(data={"next_receipt_no": next_no})


@router.post("/receipts", summary="创建到货签收通知单 (严格执行 0% 超收硬拦截)")
def create_receipt(
    data: PurchaseReceiptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    receipt = purchase_service.create_receipt(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseReceiptOut.model_validate(receipt).model_dump(),
        msg="到货通知单创建成功，已进入待质检池",
    )


@router.get("/receipts", summary="分页查询收货通知单列表")
def list_receipts(
    po_id: Optional[int] = Query(None, description="按采购订单ID过滤"),
    status: Optional[str] = Query(None, description="按收货状态过滤: PENDING_INSPECTION, INSPECTING, POSTED, CANCELLED"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    items, total = purchase_service.list_receipts(
        db, po_id=po_id, status=status, page=page, size=size
    )
    return success_response(
        data={
            "items": [PurchaseReceiptOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/receipts/{receipt_id}", summary="获取指定收货通知单详情")
def get_receipt(
    receipt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    receipt = purchase_service.get_receipt(db, receipt_id)
    return success_response(data=PurchaseReceiptOut.model_validate(receipt).model_dump())


@router.post("/receipts/{receipt_id}/inspect", summary="IQC 质检录入与凭证驱动入库 (ADR-001)")
def execute_qc_and_post_stock(
    receipt_id: int,
    qc_data: PurchaseReceiptQcRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:qc")),
):
    receipt = purchase_service.execute_qc_and_post_stock(
        db,
        receipt_id,
        qc_data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseReceiptOut.model_validate(receipt).model_dump(),
        msg="IQC质检录入完成，合格/让步品已自动生成出入库凭证过账入库，并扣减采购订单未收敞口",
    )


# ==================== 4. 供应商报价价格库 API ====================

@router.get("/prices", summary="分页查询供应商报价价格库")
def list_prices(
    supplier_id: Optional[int] = Query(None, description="按供应商ID过滤"),
    material_id: Optional[int] = Query(None, description="按物料ID过滤"),
    status: Optional[str] = Query(None, description="按生效状态过滤: ACTIVE, INACTIVE, EXPIRED"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    items, total = purchase_service.list_prices(
        db, supplier_id=supplier_id, material_id=material_id, status=status, page=page, size=size
    )
    return success_response(
        data={
            "items": [SupplierPriceOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/prices", summary="登记/更新供应商基准单价")
def create_supplier_price(
    data: SupplierPriceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    price = purchase_service.create_supplier_price(db, data)
    return success_response(
        data=SupplierPriceOut.model_validate(price).model_dump(),
        msg="供应商基准单价登记成功",
    )


# ==================== 5. 采购发票与对账付款 API ====================

@router.get("/invoices/next-no", summary="获取建议的下一个发票登记单号")
def get_next_invoice_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    next_no = purchase_service.generate_invoice_no(db)
    return success_response(data={"next_invoice_no": next_no})


@router.post("/invoices", summary="登记采购发票与对账台账")
def create_invoice(
    data: PurchaseInvoiceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    invoice = purchase_service.create_invoice(
        db,
        data,
        user_id=current_user.id,
        user_name=current_user.name or current_user.username,
    )
    return success_response(
        data=PurchaseInvoiceOut.model_validate(invoice).model_dump(),
        msg="采购发票登记成功",
    )


@router.get("/invoices", summary="分页查询采购发票台账")
def list_invoices(
    supplier_id: Optional[int] = Query(None, description="按供应商ID过滤"),
    status: Optional[str] = Query(None, description="状态过滤: REGISTERED, PARTIALLY_PAID, PAID, CANCELLED"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:view")),
):
    items, total = purchase_service.list_invoices(
        db, supplier_id=supplier_id, status=status, page=page, size=size
    )
    return success_response(
        data={
            "items": [PurchaseInvoiceOut.model_validate(item).model_dump() for item in items],
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.post("/invoices/{invoice_id}/pay", summary="登记发票付款")
def pay_invoice(
    invoice_id: int,
    pay_amount: float = Query(..., gt=0, description="本次实付金额"),
    notes: Optional[str] = Query(None, description="付款备注"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:purchase:edit")),
):
    invoice = purchase_service.pay_invoice(db, invoice_id, pay_amount=pay_amount, notes=notes)
    return success_response(
        data=PurchaseInvoiceOut.model_validate(invoice).model_dump(),
        msg=f"发票付款登记成功，累计已付: {invoice.paid_amount}，当前状态: {invoice.status}",
    )
