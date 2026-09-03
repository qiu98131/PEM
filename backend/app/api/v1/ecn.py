import asyncio
import logging
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.bom import BOMHeader, BOMItem
from app.models.document import Document, DocumentRevision
from app.models.ecn import (
    ECN,
    ECNAffectedItem,
    ECNChangeType,
    ECNStatus,
    ExecutionStatus,
    UrgencyLevel,
)
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.schemas.ecn import (
    CandidateObjectOut,
    ECNCreate,
    ECNExecuteItemRequest,
    ECNMakeEffectiveRequest,
    ECNOut,
    ECNReviewRequest,
    ECNSubmitRequest,
    ECNUpdate,
)
from app.services.dingtalk_service import DingTalkService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ecn", tags=["PLM 工程变更管理(ECN: 四川杰特四步闭环)"])


def _generate_ecn_no(db: Session) -> str:
    """
    现代 PLM 数字化工程变更单号生成规范: ECN-YYYYMMDD-XXXX (如 ECN-20260903-0001)
    """
    today_str = datetime.now().strftime("%Y%m%d")
    prefix = f"ECN-{today_str}-"
    count = db.query(ECN).filter(ECN.ecn_no.like(f"{prefix}%")).count()
    return f"{prefix}{count + 1:04d}"


def _safe_send_dingtalk_notice(title: str, markdown: str, user_id: Optional[str] = None):
    """安全触发钉钉 ActionCard 工作通知推送（带异常保护，在未配置外网微应用时平滑降级）"""
    try:
        dt = DingTalkService()
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(dt.send_work_notice(
                user_ids=[user_id] if user_id else None,
                to_all_user=user_id is None,
                title=title,
                text=markdown
            ))
        else:
            loop.run_until_complete(dt.send_work_notice(
                user_ids=[user_id] if user_id else None,
                to_all_user=user_id is None,
                title=title,
                text=markdown
            ))
    except Exception as e:
        logger.info(f"钉钉工作通知暂未投递 (离线或开发模式): {e}")


@router.get("", summary="分页获取工程变更 (ECN) 列表")
def list_ecns(
    status: Optional[str] = None,
    change_type: Optional[str] = None,
    urgency_level: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=1000, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    query = db.query(ECN).filter(ECN.is_deleted == False)
    if status:
        query = query.filter(ECN.status == status)
    if change_type:
        query = query.filter(ECN.change_type == change_type)
    if urgency_level:
        query = query.filter(ECN.urgency_level == urgency_level)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (ECN.ecn_no.ilike(kw)) |
            (ECN.title.ilike(kw)) |
            (ECN.product_model.ilike(kw)) |
            (ECN.applicant_name.ilike(kw))
        )

    total = query.count()
    items = query.order_by(ECN.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [ECNOut.model_validate(e).model_dump() for e in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/generate-no", summary="获取系统推荐的下一个杰特规范更改单号 (如 2026 设 08)")
def get_next_ecn_no(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:create"))
):
    next_no = _generate_ecn_no(db)
    return success_response(data={"ecn_no": next_no, "doc_form_no": "JT/QR（7.5）-J05"})


@router.get("/candidates", summary="获取可供添加的受影响候选对象列表 (物料/BOM/图文档)")
def get_candidate_objects(
    object_type: str = Query(..., description="MATERIAL / BOM / DOCUMENT"),
    keyword: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    results: List[CandidateObjectOut] = []
    kw = f"%{keyword.strip()}%" if keyword else None

    if object_type == "MATERIAL":
        query = db.query(Material).filter(Material.is_deleted == False)
        if kw:
            query = query.filter((Material.code.ilike(kw)) | (Material.name.ilike(kw)))
        materials = query.order_by(Material.id.desc()).limit(60).all()
        for m in materials:
            rev = m.current_revision
            results.append(CandidateObjectOut(
                object_type="MATERIAL",
                object_id=m.id,
                object_code=m.code,
                object_name=m.name,
                current_revision=rev.revision if rev else "A",
                current_revision_id=rev.id if rev else None,
                lifecycle_state=rev.lifecycle_state if rev else "DRAFT",
                spec=rev.spec if rev else m.category
            ))

    elif object_type == "BOM":
        query = db.query(BOMHeader).filter(BOMHeader.is_deleted == False)
        if kw:
            query = query.filter((BOMHeader.bom_code.ilike(kw)) | (BOMHeader.bom_family_id.ilike(kw)))
        boms = query.order_by(BOMHeader.id.desc()).limit(60).all()
        for b in boms:
            mat = b.material
            results.append(CandidateObjectOut(
                object_type="BOM",
                object_id=b.id,
                object_code=b.bom_code,
                object_name=f"{mat.name if mat else '装配BOM'} ({b.bom_type})",
                current_revision=b.version,
                current_revision_id=b.id,
                lifecycle_state=b.status,
                spec=f"适用机型: {mat.code if mat else '-'}"
            ))

    elif object_type == "DOCUMENT":
        query = db.query(Document).filter(Document.is_deleted == False)
        if kw:
            query = query.filter((Document.doc_code.ilike(kw)) | (Document.doc_name.ilike(kw)))
        docs = query.order_by(Document.id.desc()).limit(60).all()
        for d in docs:
            rev = d.current_revision
            results.append(CandidateObjectOut(
                object_type="DOCUMENT",
                object_id=d.id,
                object_code=d.doc_code,
                object_name=d.doc_name,
                current_revision=rev.revision if rev else "A",
                current_revision_id=rev.id if rev else None,
                lifecycle_state=rev.lifecycle_state if rev else "DRAFT",
                spec=f"{d.doc_type} ({rev.cad_software or 'CAD'})"
            ))

    return success_response(data=[r.model_dump() for r in results])


@router.post("", summary="第一步: 申请编制工程变更单 (ECN Draft - 对标四川杰特更改通知单)")
def create_ecn(
    ecn_in: ECNCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:create"))
):
    ecn_code = ecn_in.ecn_no.strip() if ecn_in.ecn_no else _generate_ecn_no(db)

    exist = db.query(ECN).filter(ECN.ecn_no == ecn_code, ECN.is_deleted == False).first()
    if exist:
        raise PLMException(20001, f"工程变更单号 [{ecn_code}] 已存在，请勿重复创建")

    ecn = ECN(
        ecn_no=ecn_code,
        title=ecn_in.title.strip(),
        change_type=ecn_in.change_type or ECNChangeType.DESIGN.value,
        change_reason=ecn_in.change_reason.strip(),
        urgency_level=ecn_in.urgency_level or UrgencyLevel.NORMAL.value,
        status=ECNStatus.DRAFT.value,
        # 杰特纸质单据字段
        doc_form_no=ecn_in.doc_form_no or "JT/QR（7.5）-J05",
        initiator_dept=ecn_in.initiator_dept or "技术部",
        distribution_depts=ecn_in.distribution_depts or "质保部、物保部、生计部、总装、综合、金工、技术部、资料室",
        product_model=ecn_in.product_model,
        change_finish_time=ecn_in.change_finish_time,
        applicant_id=current_user.id,
        applicant_name=current_user.name,
        notes=ecn_in.notes,
        created_by=current_user.name
    )
    db.add(ecn)
    db.flush()

    for idx, item in enumerate(ecn_in.affected_items, start=1):
        affected = ECNAffectedItem(
            ecn_id=ecn.id,
            sort_order=item.sort_order or idx,
            object_type=item.object_type,
            object_id=item.object_id,
            object_code=item.object_code,
            object_name=item.object_name,
            # 纸质单据明细核心项
            before_content=item.before_content,
            change_mark=item.change_mark or "——",
            change_places=item.change_places or "1",
            after_content=item.after_content,
            change_item_reason=item.change_item_reason or "设计调整",
            disposition_req=item.disposition_req or "用完为止",
            before_revision=item.before_revision,
            before_revision_id=item.before_revision_id,
            after_revision=item.after_revision,
            change_action=item.change_action or "REVISE_UPGRADE",
            execution_status=ExecutionStatus.PENDING.value,
            change_desc=item.change_desc,
            created_by=current_user.name
        )
        db.add(affected)

    db.commit()
    db.refresh(ecn)
    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg=f"工程变更单 [{ecn.ecn_no}] 申请编制成功")


@router.get("/{ecn_id}", summary="获取工程变更单详情及受影响对象列表")
def get_ecn(
    ecn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    return success_response(data=ECNOut.model_validate(ecn).model_dump())


@router.put("/{ecn_id}", summary="更新工程变更单 (仅草稿或已驳回状态允许编辑)")
def update_ecn(
    ecn_id: int,
    ecn_in: ECNUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status not in [ECNStatus.DRAFT.value, ECNStatus.REJECTED.value]:
        raise PLMException(20005, f"当前单据处于 [{ecn.status}] 状态，已进入审批/执行流程，禁止修改主档属性！")

    if ecn_in.title is not None:
        ecn.title = ecn_in.title.strip()
    if ecn_in.change_type is not None:
        ecn.change_type = ecn_in.change_type
    if ecn_in.change_reason is not None:
        ecn.change_reason = ecn_in.change_reason.strip()
    if ecn_in.urgency_level is not None:
        ecn.urgency_level = ecn_in.urgency_level
    if ecn_in.product_model is not None:
        ecn.product_model = ecn_in.product_model
    if ecn_in.distribution_depts is not None:
        ecn.distribution_depts = ecn_in.distribution_depts
    if ecn_in.change_finish_time is not None:
        ecn.change_finish_time = ecn_in.change_finish_time
    if ecn_in.notes is not None:
        ecn.notes = ecn_in.notes

    if ecn_in.affected_items is not None:
        db.query(ECNAffectedItem).filter(ECNAffectedItem.ecn_id == ecn_id).delete()
        for idx, item in enumerate(ecn_in.affected_items, start=1):
            affected = ECNAffectedItem(
                ecn_id=ecn.id,
                sort_order=item.sort_order or idx,
                object_type=item.object_type,
                object_id=item.object_id,
                object_code=item.object_code,
                object_name=item.object_name,
                before_content=item.before_content,
                change_mark=item.change_mark or "——",
                change_places=item.change_places or "1",
                after_content=item.after_content,
                change_item_reason=item.change_item_reason or "设计调整",
                disposition_req=item.disposition_req or "用完为止",
                before_revision=item.before_revision,
                before_revision_id=item.before_revision_id,
                after_revision=item.after_revision,
                change_action=item.change_action or "REVISE_UPGRADE",
                execution_status=ExecutionStatus.PENDING.value,
                change_desc=item.change_desc,
                created_by=current_user.name
            )
            db.add(affected)

    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg="工程变更单更新成功")


@router.post("/{ecn_id}/submit", summary="第二步: 提交工程变更单进入技术签审 (DRAFT -> IN_REVIEW，触达钉钉待办)")
def submit_ecn(
    ecn_id: int,
    req: ECNSubmitRequest = ECNSubmitRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status not in [ECNStatus.DRAFT.value, ECNStatus.REJECTED.value]:
        raise PLMException(20009, f"单据当前处于 [{ecn.status}] 状态，无需重复提交审批")

    if not ecn.affected_items:
        raise PLMException(20010, "变更单受影响对象列表不能为空，请至少添加一个受影响的物料、BOM或图文档！")

    ecn.status = ECNStatus.IN_REVIEW.value
    ecn.apply_time = datetime.utcnow()
    if req.notes:
        ecn.notes = (ecn.notes or "") + f"\n[提交说明]: {req.notes}"
    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    # 触达钉钉工作通知待办
    notice_text = (
        f"**单据编号**: {ecn.ecn_no}\n\n"
        f"**变更主题**: {ecn.title}\n\n"
        f"**产品型号**: {ecn.product_model or '未指定'}\n\n"
        f"**申请人**: {current_user.name}\n\n"
        f"**变更项数量**: {len(ecn.affected_items)} 项\n\n"
        f"请技术部主管及时进入系统完成签审。"
    )
    _safe_send_dingtalk_notice(f"【ECN 待办审批】{ecn.ecn_no} {ecn.title}", notice_text)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg=f"工程变更单 [{ecn.ecn_no}] 已成功提交审核")


@router.post("/{ecn_id}/review", summary="第二步: 技术部负责人审批 (IN_REVIEW -> EXECUTING / REJECTED)")
def review_ecn(
    ecn_id: int,
    req: ECNReviewRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:audit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status != ECNStatus.IN_REVIEW.value:
        raise PLMException(20009, f"单据当前处于 [{ecn.status}] 状态，非待签审状态，无法执行审批")

    ecn.reviewer_id = current_user.id
    ecn.reviewer_name = current_user.name
    ecn.audit_signer = current_user.name  # 记录审核栏签字
    ecn.review_opinion = req.review_opinion
    ecn.review_time = datetime.utcnow()

    if req.approved:
        ecn.status = ECNStatus.EXECUTING.value
        msg = f"变更单 [{ecn.ecn_no}] 审核通过！已授权进入改版执行阶段。"
        # 推送钉钉批准通知
        _safe_send_dingtalk_notice(
            f"【ECN 审批通过】{ecn.ecn_no} 准予改版",
            f"**单号**: {ecn.ecn_no}\n\n**审核人**: {current_user.name}\n\n**审核意见**: {req.review_opinion}\n\n请设计员立即执行改版派生新版本。"
        )
    else:
        ecn.status = ECNStatus.REJECTED.value
        msg = f"变更单 [{ecn.ecn_no}] 已被驳回，请申请人修改后重新提交。"
        _safe_send_dingtalk_notice(
            f"【ECN 审批驳回】{ecn.ecn_no}",
            f"**单号**: {ecn.ecn_no}\n\n**驳回意见**: {req.review_opinion}\n\n请核实后修改重新提交。"
        )

    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg=msg)


class ECNSignRequest(BaseModel):
    role: str  # craft(工艺), quota(定额), standard(标准化), audit(审核), approve(审定)
    signer_name: str
    opinion: Optional[str] = None


@router.post("/{ecn_id}/sign", summary="跨部门协同会签电子签名认证与意见记录 (Digital Sign-off)")
def sign_ecn(
    ecn_id: int,
    req: ECNSignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到")

    signer = req.signer_name.strip() if req.signer_name and req.signer_name.strip() else current_user.name
    if req.role == "craft":
        ecn.craft_signer = signer
    elif req.role == "quota":
        ecn.quota_signer = signer
    elif req.role == "standard":
        ecn.standard_signer = signer
    elif req.role == "audit":
        ecn.audit_signer = signer
    elif req.role == "approve":
        ecn.approve_signer = signer

    if req.opinion:
        ecn.notes = (ecn.notes or "") + f"\n[{req.role}会签意见]: {req.opinion} ({signer})"

    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg=f"已成功记录 [{req.role}] 岗位会签签字！")


@router.post("/{ecn_id}/affected-items/{item_id}/auto-revise", summary="第三步: 一键为受影响项派生新版实体并回写 change_order_no")
def auto_revise_affected_item(
    ecn_id: int,
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status != ECNStatus.EXECUTING.value:
        raise PLMException(20009, "变更单必须在【审批通过执行中 (EXECUTING)】状态下方可执行改版操作！")

    affected = db.query(ECNAffectedItem).filter(
        ECNAffectedItem.id == item_id,
        ECNAffectedItem.ecn_id == ecn_id,
        ECNAffectedItem.is_deleted == False
    ).first()
    if not affected:
        raise PLMException(20002, "指定的受影响明细项未找到")

    target_rev_code = affected.after_revision or "B"

    # 1. 物料改版派生
    if affected.object_type == "MATERIAL":
        mat = db.query(Material).filter(Material.id == affected.object_id, Material.is_deleted == False).first()
        if not mat:
            raise PLMException(20002, f"物料 [{affected.object_code}] 不存在")

        base_rev = mat.current_revision
        new_rev = ItemRevision(
            item_id=mat.id,
            revision=target_rev_code,
            lifecycle_state="DRAFT",
            spec=base_rev.spec if base_rev else None,
            material_type=base_rev.material_type if base_rev else None,
            pressure_rating=base_rev.pressure_rating if base_rev else None,
            drawing_no=base_rev.drawing_no if base_rev else None,
            drawing_url=base_rev.drawing_url if base_rev else None,
            document_id=base_rev.document_id if base_rev else None,
            doc_revision_id=base_rev.doc_revision_id if base_rev else None,
            cost_price=base_rev.cost_price if base_rev else 0.0,
            safety_stock=base_rev.safety_stock if base_rev else 0.0,
            stock_qty=base_rev.stock_qty if base_rev else 0.0,
            weight=base_rev.weight if base_rev else None,
            # 核心回写：回写 ECN 单号到 change_order_no
            change_order_no=ecn.ecn_no,
            notes=f"根据工程变更通知单 [{ecn.ecn_no}] 改版派生 (原为: {affected.before_content or '-'} -> 改为: {affected.after_content or '-'})",
            is_current=True,
            created_by=current_user.name
        )
        db.add(new_rev)
        db.flush()
        db.query(ItemRevision).filter(ItemRevision.item_id == mat.id, ItemRevision.id != new_rev.id).update({"is_current": False})
        mat.current_revision_id = new_rev.id

        affected.after_revision_id = new_rev.id
        affected.after_revision = target_rev_code
        affected.execution_status = ExecutionStatus.COMPLETED.value

    # 2. BOM 改版派生
    elif affected.object_type == "BOM":
        base_bom = db.query(BOMHeader).filter(BOMHeader.id == affected.object_id, BOMHeader.is_deleted == False).first()
        if not base_bom:
            raise PLMException(20002, f"BOM [{affected.object_code}] 不存在")

        new_bom = BOMHeader(
            bom_family_id=base_bom.bom_family_id,
            bom_code=f"{base_bom.bom_family_id.replace('BOM-FAM-', 'BOM-')}-{target_rev_code}",
            material_id=base_bom.material_id,
            bom_type=base_bom.bom_type,
            version=target_rev_code,
            status="DRAFT",
            is_current_effective=False,
            # 核心回写
            change_order_no=ecn.ecn_no,
            notes=f"根据工程变更通知单 [{ecn.ecn_no}] 改版派生",
            created_by=current_user.name
        )
        db.add(new_bom)
        db.flush()

        for old_item in base_bom.items:
            db.add(BOMItem(
                bom_id=new_bom.id,
                child_material_id=old_item.child_material_id,
                child_revision_id=old_item.child_revision_id,
                quantity=old_item.quantity,
                spare_qty=old_item.spare_qty,
                unit=old_item.unit,
                position_no=old_item.position_no,
                process_notes=old_item.process_notes,
                created_by=current_user.name
            ))

        affected.after_revision_id = new_bom.id
        affected.after_revision = target_rev_code
        affected.execution_status = ExecutionStatus.COMPLETED.value

    # 3. 图文档改版派生
    elif affected.object_type == "DOCUMENT":
        doc = db.query(Document).filter(Document.id == affected.object_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, f"图文档 [{affected.object_code}] 不存在")

        base_rev = doc.current_revision
        new_doc_rev = DocumentRevision(
            document_id=doc.id,
            revision=target_rev_code,
            lifecycle_state="DRAFT",
            file_name=base_rev.file_name if base_rev else None,
            file_path=base_rev.file_path if base_rev else None,
            file_size=base_rev.file_size if base_rev else 0,
            file_ext=base_rev.file_ext if base_rev else None,
            preview_url=base_rev.preview_url if base_rev else None,
            # 核心回写：对应现行图框“更改文件号”栏
            change_order_no=ecn.ecn_no,
            notes=f"根据工程图样更改单 [{ecn.ecn_no}] 改版 (标记: {affected.change_mark}, 处数: {affected.change_places})",
            is_current=True,
            created_by=current_user.name
        )
        db.add(new_doc_rev)
        db.flush()
        db.query(DocumentRevision).filter(DocumentRevision.document_id == doc.id, DocumentRevision.id != new_doc_rev.id).update({"is_current": False})
        doc.current_revision_id = new_doc_rev.id

        affected.after_revision_id = new_doc_rev.id
        affected.after_revision = target_rev_code
        affected.execution_status = ExecutionStatus.COMPLETED.value

    db.commit()
    db.refresh(ecn)

    return success_response(
        data=ECNOut.model_validate(ecn).model_dump(),
        msg=f"已成功为 [{affected.object_name}] 派生新版本 [{target_rev_code}]，并自动回写更改单号 [{ecn.ecn_no}]！"
    )


@router.post("/{ecn_id}/affected-items/{item_id}/execute", summary="第三步: 手动记录受影响项改版完成")
def execute_affected_item(
    ecn_id: int,
    item_id: int,
    req: ECNExecuteItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status != ECNStatus.EXECUTING.value:
        raise PLMException(20009, "变更单必须在【审批通过执行中 (EXECUTING)】状态下方可标记执行完成")

    affected = db.query(ECNAffectedItem).filter(
        ECNAffectedItem.id == item_id,
        ECNAffectedItem.ecn_id == ecn_id,
        ECNAffectedItem.is_deleted == False
    ).first()
    if not affected:
        raise PLMException(20002, "指定的受影响明细项未找到")

    if req.after_revision is not None:
        affected.after_revision = req.after_revision
    if req.after_revision_id is not None:
        affected.after_revision_id = req.after_revision_id
    if req.execution_status is not None:
        affected.execution_status = req.execution_status
    if req.change_desc is not None:
        affected.change_desc = req.change_desc

    affected.updated_by = current_user.name
    affected.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg="受影响对象执行状态已更新")


@router.post("/{ecn_id}/make-effective", summary="第四步: 终验生效 (EFFECTIVE) 批量激活新版、作废旧版，并触达发放单位")
def make_effective_ecn(
    ecn_id: int,
    req: ECNMakeEffectiveRequest = ECNMakeEffectiveRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:audit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status != ECNStatus.EXECUTING.value:
        raise PLMException(20009, f"变更单当前处于 [{ecn.status}] 状态，非执行中状态不可发布生效")

    effective_now = req.effective_time or datetime.utcnow()

    # 遍历受影响对象，原子化批量激活新版本并作废旧版本
    for affected in ecn.affected_items:
        if affected.after_revision_id:
            # 1. 物料发布生效
            if affected.object_type == "MATERIAL":
                rev = db.query(ItemRevision).filter(ItemRevision.id == affected.after_revision_id).first()
                if rev:
                    rev.lifecycle_state = "RELEASED"
                    rev.effective_date = effective_now
                    rev.is_current = True
                    rev.updated_by = current_user.name
                    rev.updated_at = effective_now
                    # 旧版本置为 OBSOLETE (作废)
                    db.query(ItemRevision).filter(
                        ItemRevision.item_id == rev.item_id,
                        ItemRevision.id != rev.id
                    ).update({"is_current": False, "lifecycle_state": "OBSOLETE"})
                    db.query(Material).filter(Material.id == rev.item_id).update({
                        "current_revision_id": rev.id,
                        "updated_by": current_user.name,
                        "updated_at": effective_now
                    })

            # 2. BOM 发布生效
            elif affected.object_type == "BOM":
                bom = db.query(BOMHeader).filter(BOMHeader.id == affected.after_revision_id).first()
                if bom:
                    bom.status = "RELEASED"
                    bom.is_current_effective = True
                    bom.effective_from = effective_now
                    bom.updated_by = current_user.name
                    bom.updated_at = effective_now
                    # 同家族旧 BOM 切换为非当前生效
                    db.query(BOMHeader).filter(
                        BOMHeader.bom_family_id == bom.bom_family_id,
                        BOMHeader.id != bom.id
                    ).update({"is_current_effective": False})

            # 3. 图文档发布生效
            elif affected.object_type == "DOCUMENT":
                doc_rev = db.query(DocumentRevision).filter(DocumentRevision.id == affected.after_revision_id).first()
                if doc_rev:
                    doc_rev.lifecycle_state = "RELEASED"
                    doc_rev.effective_date = effective_now
                    doc_rev.is_current = True
                    doc_rev.updated_by = current_user.name
                    doc_rev.updated_at = effective_now
                    # 旧版图纸置为 OBSOLETE (作废，对标用户单据“2021年4月底图作废，执行2026年6月底图”)
                    db.query(DocumentRevision).filter(
                        DocumentRevision.document_id == doc_rev.document_id,
                        DocumentRevision.id != doc_rev.id
                    ).update({"is_current": False, "lifecycle_state": "OBSOLETE"})
                    db.query(Document).filter(Document.id == doc_rev.document_id).update({
                        "current_revision_id": doc_rev.id,
                        "updated_by": current_user.name,
                        "updated_at": effective_now
                    })

        affected.execution_status = ExecutionStatus.COMPLETED.value

    ecn.status = ECNStatus.EFFECTIVE.value
    ecn.effective_time = effective_now
    if req.notes:
        ecn.notes = (ecn.notes or "") + f"\n[生效归档说明]: {req.notes}"
    ecn.updated_by = current_user.name
    ecn.updated_at = effective_now

    db.commit()
    db.refresh(ecn)

    # 触达钉钉向各发放部门广播生效通知
    broadcast_text = (
        f"### 【工程图样更改生效公告】\n\n"
        f"**单据编号**: {ecn.ecn_no} ({ecn.doc_form_no})\n\n"
        f"**变更主题**: {ecn.title}\n\n"
        f"**适用机型**: {ecn.product_model or '通用零件'}\n\n"
        f"**发放部门**: {ecn.distribution_depts}\n\n"
        f"**生效时间**: {effective_now.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
        f"**重要提示**: 所有旧版底图已置为作废失效，车间在制品与库存品请按单据要求执行！"
    )
    _safe_send_dingtalk_notice(f"【更改单生效】{ecn.ecn_no} {ecn.title}", broadcast_text)

    return success_response(
        data=ECNOut.model_validate(ecn).model_dump(),
        msg=f"工程变更单 [{ecn.ecn_no}] 终验生效成功！新版物料/图纸已激活发布，旧版已批量作废归档。"
    )


@router.delete("/{ecn_id}", summary="软删除工程变更单 (仅草稿或已驳回允许删除)")
def delete_ecn(
    ecn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:delete"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status not in [ECNStatus.DRAFT.value, ECNStatus.REJECTED.value]:
        raise PLMException(20005, f"当前单据处于 [{ecn.status}] 状态，禁止删除！")

    ecn.is_deleted = True
    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()

    db.query(ECNAffectedItem).filter(ECNAffectedItem.ecn_id == ecn_id).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    db.commit()
    return success_response(data={"deleted_id": ecn_id}, msg="工程变更单已软删除")
