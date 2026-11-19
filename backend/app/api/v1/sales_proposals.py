import os
import shutil
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.response import success_response
from app.models.user import User
from app.schemas.sales_proposal import (
    AgreementConvertToOrderRequest,
    ProposalReviewCreate,
    QuotationCreate,
    QuotationFeedbackRequest,
    QuotationUpdate,
    SolutionProposalCreate,
    SolutionProposalUpdate,
    TechnicalAgreementSignRequest,
    TechnicalAgreementUpdate,
)
from app.services.sales_proposal_service import sales_proposal_service

router = APIRouter(tags=["ERP 售前方案制作、评审、报价与技术协议"])

PROPOSAL_UPLOAD_DIR = os.path.join(settings.UPLOAD_DIR, "erp", "proposals")
os.makedirs(PROPOSAL_UPLOAD_DIR, exist_ok=True)


# ==================== 0. 附件统一上传 ====================

@router.post("/erp/proposals/upload-attachment", summary="上传方案或技术协议相关附件/图纸")
async def upload_proposal_attachment(
    file: UploadFile = File(...),
    category: str = Query("proposal", description="附件类型: proposal(方案书), agreement(技术协议), quotation(报价清单)"),
    current_user: User = Depends(get_current_user),
):
    target_dir = os.path.join(PROPOSAL_UPLOAD_DIR, category)
    os.makedirs(target_dir, exist_ok=True)

    original_name = file.filename or "attachment"
    _, ext = os.path.splitext(original_name)
    saved_filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = os.path.join(target_dir, saved_filename)

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(dest_path)
    download_url = f"/api/v1/erp/orders/attachment-file/{category}/{saved_filename}"

    return success_response(
        data={
            "name": original_name,
            "url": download_url,
            "size": file_size,
            "category": category,
            "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        msg="文件上传成功",
    )


# ==================== 1. 方案制作 API ====================

@router.post("/erp/proposals", summary="创建售前方案")
def create_proposal(
    data: SolutionProposalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    proposal = sales_proposal_service.create_proposal(db, data, current_user)
    return success_response(data={"id": proposal.id, "proposal_no": proposal.proposal_no}, msg="方案创建成功")


@router.get("/erp/proposals", summary="分页查询方案列表")
def list_proposals(
    keyword: Optional[str] = Query(None, description="搜索方案号/主题/客户/装备类型"),
    status: Optional[str] = Query(None, description="状态"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = sales_proposal_service.list_proposals(db, keyword, status, customer_id, page, size)
    data = []
    for p in items:
        data.append({
            "id": p.id,
            "proposal_no": p.proposal_no,
            "title": p.title,
            "customer_id": p.customer_id,
            "customer_name": p.customer_name,
            "version": p.version,
            "status": p.status,
            "author_id": p.author_id,
            "author_name": p.author_name,
            "lead_time_days": p.lead_time_days,
            "budget_amount": p.budget_amount,
            "target_device_type": p.target_device_type,
            "pressure_rating": p.pressure_rating,
            "medium": p.medium,
            "flow_rate": p.flow_rate,
            "temperature_range": p.temperature_range,
            "drive_mode": p.drive_mode,
            "control_system": p.control_system,
            "explosion_proof": p.explosion_proof,
            "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
            "reviews_count": len(p.reviews) if p.reviews else 0,
        })
    return success_response(data={"items": data, "total": total, "page": page, "size": size})


@router.get("/erp/proposals/{proposal_id}", summary="获取方案详情及评审记录")
def get_proposal_detail(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    p = sales_proposal_service.get_proposal(db, proposal_id)
    reviews_data = []
    for r in p.reviews or []:
        reviews_data.append({
            "id": r.id,
            "reviewer_name": r.reviewer_name,
            "dept_name": r.dept_name,
            "review_result": r.review_result,
            "feasibility_score": r.feasibility_score,
            "delivery_assessment": r.delivery_assessment,
            "tech_risks": r.tech_risks,
            "cost_risks": r.cost_risks,
            "comment": r.comment,
            "reviewed_at": r.reviewed_at.strftime("%Y-%m-%d %H:%M:%S") if r.reviewed_at else None,
        })

    return success_response(
        data={
            "id": p.id,
            "proposal_no": p.proposal_no,
            "title": p.title,
            "customer_id": p.customer_id,
            "customer_name": p.customer_name,
            "version": p.version,
            "status": p.status,
            "author_id": p.author_id,
            "author_name": p.author_name,
            "lead_time_days": p.lead_time_days,
            "budget_amount": p.budget_amount,
            "target_device_type": p.target_device_type,
            "pressure_rating": p.pressure_rating,
            "medium": p.medium,
            "flow_rate": p.flow_rate,
            "temperature_range": p.temperature_range,
            "drive_mode": p.drive_mode,
            "control_system": p.control_system,
            "explosion_proof": p.explosion_proof,
            "technical_summary": p.technical_summary,
            "configurations": p.configurations or [],
            "attachments": p.attachments or [],
            "notes": p.notes,
            "reviews": reviews_data,
            "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
        }
    )


@router.put("/erp/proposals/{proposal_id}", summary="修改方案")
def update_proposal(
    proposal_id: int,
    data: SolutionProposalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    p = sales_proposal_service.update_proposal(db, proposal_id, data, current_user)
    return success_response(data={"id": p.id, "proposal_no": p.proposal_no}, msg="方案修改成功")


@router.delete("/erp/proposals/{proposal_id}", summary="删除方案")
def delete_proposal(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sales_proposal_service.delete_proposal(db, proposal_id, current_user)
    return success_response(msg="方案删除成功")


@router.post("/erp/proposals/{proposal_id}/submit-review", summary="提交方案进入多部门评审")
def submit_proposal_review(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    p = sales_proposal_service.submit_for_review(db, proposal_id, current_user)
    return success_response(data={"id": p.id, "status": p.status}, msg="方案已成功提交联合评审")


@router.post("/erp/proposals/{proposal_id}/clone-version", summary="方案升版派生 (克隆新版本)")
def clone_proposal_version(
    proposal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    new_p = sales_proposal_service.clone_new_version(db, proposal_id, current_user)
    return success_response(
        data={"id": new_p.id, "proposal_no": new_p.proposal_no, "version": new_p.version},
        msg="方案升版创建成功",
    )


# ==================== 2. 方案评审 API ====================

@router.post("/erp/proposals/{proposal_id}/reviews", summary="提交方案部门评审意见")
def add_proposal_review(
    proposal_id: int,
    data: ProposalReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = sales_proposal_service.add_review(db, proposal_id, data, current_user)
    return success_response(
        data={"id": r.id, "dept_name": r.dept_name, "review_result": r.review_result},
        msg="评审意见签署提交成功",
    )


# ==================== 3. 方案报价 API ====================

@router.post("/erp/quotations", summary="编制方案报价单")
def create_quotation(
    data: QuotationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    quotation = sales_proposal_service.create_quotation(db, data, current_user)
    return success_response(
        data={"id": quotation.id, "quotation_no": quotation.quotation_no},
        msg="报价单编制创建成功",
    )


@router.get("/erp/quotations", summary="分页查询报价单列表")
def list_quotations(
    keyword: Optional[str] = Query(None, description="搜索报价单号/主题/客户/方案号"),
    status: Optional[str] = Query(None, description="状态"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = sales_proposal_service.list_quotations(db, keyword, status, customer_id, page, size)
    data = []
    for q in items:
        data.append({
            "id": q.id,
            "quotation_no": q.quotation_no,
            "proposal_id": q.proposal_id,
            "proposal_no": q.proposal_no,
            "title": q.title,
            "customer_id": q.customer_id,
            "customer_name": q.customer_name,
            "version": q.version,
            "status": q.status,
            "salesperson_name": q.salesperson_name,
            "total_cost": q.total_cost,
            "profit_rate": q.profit_rate,
            "total_quote_price": q.total_quote_price,
            "validity_days": q.validity_days,
            "expiry_date": q.expiry_date.strftime("%Y-%m-%d") if q.expiry_date else None,
            "delivery_cycle_days": q.delivery_cycle_days,
            "accepted_at": q.accepted_at.strftime("%Y-%m-%d %H:%M:%S") if q.accepted_at else None,
            "created_at": q.created_at.strftime("%Y-%m-%d %H:%M:%S") if q.created_at else None,
        })
    return success_response(data={"items": data, "total": total, "page": page, "size": size})


@router.get("/erp/quotations/{quotation_id}", summary="获取报价单详情")
def get_quotation_detail(
    quotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = sales_proposal_service.get_quotation(db, quotation_id)
    return success_response(
        data={
            "id": q.id,
            "quotation_no": q.quotation_no,
            "proposal_id": q.proposal_id,
            "proposal_no": q.proposal_no,
            "title": q.title,
            "customer_id": q.customer_id,
            "customer_name": q.customer_name,
            "version": q.version,
            "status": q.status,
            "salesperson_name": q.salesperson_name,
            "validity_days": q.validity_days,
            "expiry_date": q.expiry_date.strftime("%Y-%m-%d") if q.expiry_date else None,
            "delivery_cycle_days": q.delivery_cycle_days,
            "material_cost": q.material_cost,
            "manufacturing_cost": q.manufacturing_cost,
            "outsource_cost": q.outsource_cost,
            "assembly_test_cost": q.assembly_test_cost,
            "dev_design_cost": q.dev_design_cost,
            "shipping_cost": q.shipping_cost,
            "total_cost": q.total_cost,
            "profit_rate": q.profit_rate,
            "tax_rate": q.tax_rate,
            "discount_amount": q.discount_amount,
            "total_quote_price": q.total_quote_price,
            "payment_terms": q.payment_terms,
            "customer_feedback": q.customer_feedback,
            "accepted_at": q.accepted_at.strftime("%Y-%m-%d %H:%M:%S") if q.accepted_at else None,
            "items": q.items or [],
            "attachments": q.attachments or [],
            "notes": q.notes,
            "created_at": q.created_at.strftime("%Y-%m-%d %H:%M:%S") if q.created_at else None,
        }
    )


@router.put("/erp/quotations/{quotation_id}", summary="修改报价单")
def update_quotation(
    quotation_id: int,
    data: QuotationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = sales_proposal_service.update_quotation(db, quotation_id, data, current_user)
    return success_response(data={"id": q.id, "quotation_no": q.quotation_no}, msg="报价单修改成功")


@router.post("/erp/quotations/{quotation_id}/send", summary="发送报价给客户")
def send_quotation(
    quotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = sales_proposal_service.send_quotation(db, quotation_id, current_user)
    return success_response(data={"id": q.id, "status": q.status}, msg="报价单已成功发送客户")


@router.post("/erp/quotations/{quotation_id}/feedback", summary="录入客户满意反馈 (满意接受/驳回)")
def record_customer_feedback(
    quotation_id: int,
    feedback: QuotationFeedbackRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = sales_proposal_service.record_customer_feedback(db, quotation_id, feedback, current_user)
    msg = "客户已确认满意接受！现在可以一键转化为技术协议！" if feedback.is_accepted else "客户反馈已记录，待进一步沟通调价"
    return success_response(data={"id": q.id, "status": q.status}, msg=msg)


# ==================== 4. 用户满意后转化为技术协议 API ====================

@router.post("/erp/quotations/{quotation_id}/convert-to-agreement", summary="用户满意后转化为技术协议")
def convert_quotation_to_agreement(
    quotation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    agreement = sales_proposal_service.convert_to_technical_agreement(db, quotation_id, current_user)
    return success_response(
        data={
            "id": agreement.id,
            "agreement_no": agreement.agreement_no,
            "title": agreement.title,
            "status": agreement.status,
        },
        msg="恭喜！已成功根据客户满意报价与技术方案生成正式《技术协议书》！",
    )


# ==================== 5. 技术协议台账与签署生效 API ====================

@router.get("/erp/agreements", summary="分页查询技术协议列表")
def list_agreements(
    keyword: Optional[str] = Query(None, description="搜索协议号/名称/客户/报价单号/方案号"),
    status: Optional[str] = Query(None, description="协议状态"),
    customer_id: Optional[int] = Query(None, description="客户ID"),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items, total = sales_proposal_service.list_agreements(db, keyword, status, customer_id, page, size)
    data = []
    for a in items:
        data.append({
            "id": a.id,
            "agreement_no": a.agreement_no,
            "title": a.title,
            "customer_id": a.customer_id,
            "customer_name": a.customer_name,
            "proposal_id": a.proposal_id,
            "proposal_no": a.proposal_no,
            "quotation_id": a.quotation_id,
            "quotation_no": a.quotation_no,
            "sales_order_id": a.sales_order_id,
            "sales_order_no": a.sales_order_no,
            "version": a.version,
            "status": a.status,
            "sign_date": a.sign_date.strftime("%Y-%m-%d") if a.sign_date else None,
            "effective_date": a.effective_date.strftime("%Y-%m-%d") if a.effective_date else None,
            "our_signatory": a.our_signatory,
            "customer_signatory": a.customer_signatory,
            "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
        })
    return success_response(data={"items": data, "total": total, "page": page, "size": size})


@router.get("/erp/agreements/{agreement_id}", summary="获取技术协议详情")
def get_agreement_detail(
    agreement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    a = sales_proposal_service.get_agreement(db, agreement_id)
    return success_response(
        data={
            "id": a.id,
            "agreement_no": a.agreement_no,
            "title": a.title,
            "customer_id": a.customer_id,
            "customer_name": a.customer_name,
            "proposal_id": a.proposal_id,
            "proposal_no": a.proposal_no,
            "quotation_id": a.quotation_id,
            "quotation_no": a.quotation_no,
            "sales_order_id": a.sales_order_id,
            "sales_order_no": a.sales_order_no,
            "version": a.version,
            "status": a.status,
            "technical_params": a.technical_params or {},
            "acceptance_criteria": a.acceptance_criteria,
            "scope_of_supply": a.scope_of_supply or [],
            "doc_deliverables": a.doc_deliverables,
            "warranty_period_months": a.warranty_period_months,
            "service_commitment": a.service_commitment,
            "sign_date": a.sign_date.strftime("%Y-%m-%d") if a.sign_date else None,
            "effective_date": a.effective_date.strftime("%Y-%m-%d") if a.effective_date else None,
            "our_signatory": a.our_signatory,
            "customer_signatory": a.customer_signatory,
            "attachments": a.attachments or [],
            "notes": a.notes,
            "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
        }
    )


@router.put("/erp/agreements/{agreement_id}", summary="更新技术协议条款")
def update_agreement(
    agreement_id: int,
    data: TechnicalAgreementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    a = sales_proposal_service.update_agreement(db, agreement_id, data, current_user)
    return success_response(data={"id": a.id, "agreement_no": a.agreement_no}, msg="技术协议更新成功")


@router.post("/erp/agreements/{agreement_id}/sign", summary="签署并生效技术协议")
def sign_agreement(
    agreement_id: int,
    sign_data: TechnicalAgreementSignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    a = sales_proposal_service.sign_agreement(db, agreement_id, sign_data, current_user)
    return success_response(
        data={"id": a.id, "status": a.status, "effective_date": str(a.effective_date)},
        msg="技术协议已正式双方签署生效！",
    )


@router.post("/erp/agreements/{agreement_id}/convert-to-order", summary="技术协议一键转化/创建销售订单")
def convert_agreement_to_sales_order(
    agreement_id: int,
    order_data: AgreementConvertToOrderRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = sales_proposal_service.convert_to_sales_order(db, agreement_id, order_data, current_user)
    return success_response(
        data={
            "sales_order_id": order.id,
            "sales_order_no": order.order_no,
            "technical_agreement_no": order.technical_agreement_no,
        },
        msg="销售订单创建成功！技术协议技术交底已同步带入订单！",
    )
