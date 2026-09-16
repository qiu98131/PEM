import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.order import (
    OrderDepartmentReviewRequest,
    OrderDeriveBomRequest,
    OrderLeadershipReviewRequest,
    OrderMarketReviewRequest,
    SalesNoticeCreateRequest,
    SalesOrderCreate,
    SalesOrderOut,
    SalesOrderUpdate,
)
from app.services.order_service import order_service
from app.services.permission_service import permission_service

router = APIRouter(tags=["ERP 非标销售订单与作业号"])

ORDER_UPLOAD_DIR = os.path.join(settings.UPLOAD_DIR, "erp", "orders")
os.makedirs(ORDER_UPLOAD_DIR, exist_ok=True)


class FastReviewRequest(BaseModel):
    action: str
    comment: Optional[str] = None


class AdoptOpinionRequest(BaseModel):
    dept_code: str
    reply_comment: str


def _can_view_price(db: Session, user: User) -> bool:
    """权限受控：判断当前用户是否具备查看价格/敏感合同金额的权限"""
    if user.role and user.role.upper() in ("ADMIN", "SUPERADMIN", "FINANCE", "MANAGER"):
        return True
    user_perms_data = permission_service.get_user_permissions(db, user.id)
    perms = set(user_perms_data.get("permissions", []))
    # 财务、核算、审批或管理权限具备金额查看权
    return bool({"erp:cost:view", "erp:cost:pnl:view", "erp:order:approve"} & perms)


@router.post("/erp/orders/upload-attachment", summary="上传销售订单合同或风险评估附件")
async def upload_order_attachment(
    file: UploadFile = File(...),
    category: str = Query("contract", description="附件分类: contract(合同), risk(风险依据)"),
    current_user: User = Depends(require_permission("erp:order:edit")),
):
    if category not in ("contract", "risk"):
        category = "contract"

    target_dir = os.path.join(ORDER_UPLOAD_DIR, category)
    os.makedirs(target_dir, exist_ok=True)

    original_name = file.filename or "attachment"
    _, ext = os.path.splitext(original_name)
    saved_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(target_dir, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)
    download_url = f"/api/v1/erp/orders/attachment-file/{category}/{saved_filename}"

    return success_response(data={
        "name": original_name,
        "url": download_url,
        "size": file_size,
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }, msg="附件上传成功")


@router.get("/erp/orders/attachment-file/{category}/{filename}", summary="下载或预览订单附件文件")
def download_order_attachment(
    category: str,
    filename: str,
    current_user: User = Depends(require_permission("erp:order:view")),
):
    safe_cat = "contract" if category == "contract" else "risk"
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(ORDER_UPLOAD_DIR, safe_cat, safe_filename)

    if not os.path.isfile(file_path):
        raise HTTPException(status_code=404, detail="附件文件不存在或已被删除")

    return FileResponse(
        path=file_path,
        filename=safe_filename,
        media_type="application/octet-stream"
    )


@router.post("/erp/orders", summary="创建销售订单草稿")
def create_sales_order(
    item: SalesOrderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:create")),
):
    order = order_service.create_order(db, item, current_user)
    can_view = _can_view_price(db, current_user)
    data = SalesOrderOut.model_validate(order).model_dump()
    if not can_view:
        data["total_amount"] = None
        for line in data.get("lines", []):
            line["unit_price"] = None
            line["amount"] = None
    return success_response(data=data, msg="销售订单草稿创建成功")


@router.get("/erp/orders", summary="分页查询销售订单列表")
def list_sales_orders(
    keyword: Optional[str] = None,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    order_type: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    orders, total = order_service.list_orders(
        db=db,
        keyword=keyword,
        customer_id=customer_id,
        status=status,
        order_type=order_type,
        page=page,
        size=size,
    )
    can_view = _can_view_price(db, current_user)

    items = []
    for o in orders:
        items.append({
            "id": o.id,
            "order_no": o.order_no,
            "customer_id": o.customer_id,
            "customer_name": o.customer_name,
            "job_no": o.job_no,
            "project_id": o.project_id,
            "order_type": o.order_type,
            "status": o.status,
            "sign_date": o.sign_date,
            "promise_date": o.promise_date,
            "total_amount": o.total_amount if can_view else None,
            "line_count": len(o.lines) if o.lines else 0,
            "contract_no": o.contract_no,
            "contract_type": o.contract_type,
            "risk_level": o.risk_level,
            "salesperson_name": o.salesperson_name,
            "contract_attachments": o.contract_attachments or [],
            "risk_attachments": o.risk_attachments or [],
            "created_at": o.created_at,
            "updated_at": o.updated_at,
        })

    return success_response(data={
        "items": items,
        "total": total,
        "page": page,
        "size": size,
    })


@router.get("/erp/orders/{id}", summary="获取销售订单详情")
def get_sales_order_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    order = order_service.get_order(db, id)
    can_view = _can_view_price(db, current_user)
    data = SalesOrderOut.model_validate(order).model_dump()
    if not can_view:
        data["total_amount"] = None
        for line in data.get("lines", []):
            line["unit_price"] = None
            line["amount"] = None
    return success_response(data=data)


@router.put("/erp/orders/{id}", summary="编辑修改销售订单")
def update_sales_order(
    id: int,
    item: SalesOrderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:edit")),
):
    order = order_service.update_order(db, id, item, current_user)
    can_view = _can_view_price(db, current_user)
    data = SalesOrderOut.model_validate(order).model_dump()
    if not can_view:
        data["total_amount"] = None
        for line in data.get("lines", []):
            line["unit_price"] = None
            line["amount"] = None
    return success_response(data=data, msg="销售订单已成功更新")


@router.delete("/erp/orders/{id}", summary="作废与删除销售订单")
def delete_sales_order(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:delete")),
):
    order_service.delete_order(db, id, current_user)
    return success_response(msg="销售订单已成功作废删除")


@router.post("/erp/orders/{id}/submit-review", summary="发起合同评审流程")
def submit_order_review(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:submit")),
):
    order = order_service.submit_for_review(db, id, current_user)
    can_view = _can_view_price(db, current_user)
    data = SalesOrderOut.model_validate(order).model_dump()
    if not can_view:
        data["total_amount"] = None
        for line in data.get("lines", []):
            line["unit_price"] = None
            line["amount"] = None
    return success_response(
        data=data,
        msg="合同评审与交期会签流程已成功发起！"
    )


@router.post("/erp/orders/{id}/confirm", summary="确认订单并签发非标作业号(T/P)")
def confirm_order_and_sign_job(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:approve")),
):
    res = order_service.confirm_order_and_sign_job(db, id, current_user)
    return success_response(data=res.model_dump(), msg=res.msg)


@router.post("/erp/orders/{id}/derive-bom", summary="基于超级BOM选配派生制造MBOM")
def derive_bom_for_order(
    id: int,
    req: OrderDeriveBomRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:edit")),
):
    bom = order_service.derive_mbom_for_order_line(
        db=db,
        order_id=id,
        line_id=req.line_id,
        super_bom_id=req.super_bom_id,
        selected_options=req.selected_options,
        current_user=current_user,
    )
    return success_response(
        data={"bom_id": bom.id, "bom_code": bom.bom_code, "version": bom.version},
        msg="超级 BOM 规则选配完成，已成功派生 100% 制造 MBOM 并绑定至订单行！"
    )


@router.get("/erp/orders/{id}/atp", summary="订单交付承诺可用量(ATP)试算")
def check_order_atp(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    res = order_service.check_atp(db, id)
    return success_response(data=res.model_dump())


@router.get("/erp/jobs/{job_no}/chain", summary="作业号全链时间线聚合看板")
def get_job_chain_view(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:job:view")),
):
    chain_data = order_service.get_job_chain(db, job_no)
    return success_response(data=chain_data)


@router.get("/erp/jobs/{job_no}/gantt", summary="作业号全生命周期进度计划甘特图")
def get_job_gantt_view(
    job_no: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:job:view")),
):
    gantt_data = order_service.get_job_gantt_schedule(db, job_no)
    return success_response(data=gantt_data)


@router.get("/erp/projects/gantt", summary="全厂非标项目排产全局甘特图")
def get_all_projects_gantt_view(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:view")),
):
    projects_gantt = order_service.get_all_projects_gantt(db)
    return success_response(data=projects_gantt)


# ==================== 销售订单审批流与六部门会签接口 ====================

@router.post("/erp/orders/{id}/review/fast", summary="常规品(STD)与配件(P)销售经理快速审核")
def review_order_fast(
    id: int,
    req: FastReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:approve")),
):
    res = order_service.review_fast_sales_mgr(
        db=db,
        order_id=id,
        action=req.action,
        comment=req.comment,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.post("/erp/orders/{id}/review/dept", summary="六部门并行初审与再次确认(行级隔离防覆盖)")
def review_order_department(
    id: int,
    req: OrderDepartmentReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:approve")),
):
    res = order_service.review_department_node(
        db=db,
        order_id=id,
        req=req,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.post("/erp/orders/{id}/review/adopt", summary="发起人采纳答复被驳回部门意见并提请复核")
def adopt_dept_review_opinion(
    id: int,
    req: AdoptOpinionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:edit")),
):
    res = order_service.adopt_dept_opinion(
        db=db,
        order_id=id,
        dept_code=req.dept_code,
        reply_comment=req.reply_comment,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.post("/erp/orders/{id}/review/market", summary="第三阶段：市场部经理审核(意见采纳汇总与专业风险识别)")
def review_order_market(
    id: int,
    req: OrderMarketReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:approve")),
):
    res = order_service.review_market_node(
        db=db,
        order_id=id,
        req=req,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.post("/erp/orders/{id}/review/leadership", summary="第四阶段：领导终审(批注、指定接收人、签发T号并派发钉钉待办)")
def review_order_leadership(
    id: int,
    req: OrderLeadershipReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:approve")),
):
    res = order_service.review_leadership_node(
        db=db,
        order_id=id,
        req=req,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.post("/erp/orders/{id}/review/read-opinion", summary="第五阶段：指定人员查阅领导意见并签收(闭环关闭钉钉待办)")
def confirm_order_leadership_opinion_read(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    res = order_service.confirm_leader_opinion_read(
        db=db,
        order_id=id,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.get("/erp/orders/{id}/review-progress", summary="获取销售订单全景审批流进度看板")
def get_order_review_progress(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    progress = order_service.get_review_progress(db=db, order_id=id)
    return success_response(data=progress.model_dump())


@router.post("/erp/orders/{id}/sales-notice", summary="出具销售通知单(转技术派工与钉钉官方待办闭环)")
def issue_order_sales_notice(
    id: int,
    req: SalesNoticeCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:edit")),
):
    res = order_service.issue_sales_notice(
        db=db,
        order_id=id,
        req=req,
        current_user=current_user,
    )
    return success_response(data=res, msg=res["msg"])


@router.get("/erp/orders/{id}/sales-notice", summary="获取销售通知单与技术派工详情")
def get_order_sales_notice(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:order:view")),
):
    detail = order_service.get_sales_notice_detail(db=db, order_id=id)
    return success_response(data=detail.model_dump())

