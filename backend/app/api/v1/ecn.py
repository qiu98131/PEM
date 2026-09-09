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
    ChangeAction,
    ECNAffectedItem,
    ECNBOMRedlineItem,
    ECNChangeType,
    ECNStatus,
    ExecutionStatus,
    RedlineAction,
    UrgencyLevel,
)
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.models.work_order import WorkOrder
from app.schemas.ecn import (
    CandidateObjectOut,
    ECNApplyRedlineRequest,
    ECNBOMRedlineBatchSave,
    ECNBOMRedlineOut,
    ECNCreate,
    ECNExecuteItemRequest,
    ECNImpactAnalysisOut,
    ECNMakeEffectiveRequest,
    ECNOut,
    ECNReviewRequest,
    ECNSubmitRequest,
    ECNUpdate,
    ImpactMaterialSummary,
    ImpactWIPWorkOrder,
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


def _derive_next_revision(current_rev: Optional[str], change_type: str = "DESIGN") -> str:
    """根据变更类型与当前版本自动推导下一版本号"""
    if not current_rev:
        return "V1.1"
    cur = current_rev.strip().upper()
    if cur.startswith("V") and "." in cur:
        try:
            parts = cur[1:].split(".", 1)
            major = int(parts[0])
            minor = int(parts[1])
            if change_type == ECNChangeType.DESIGN.value:
                return f"V{major + 1}.0"
            else:
                return f"V{major}.{minor + 1}"
        except (ValueError, IndexError):
            pass
    if len(cur) == 1 and cur.isalpha():
        next_char = chr(ord(cur) + 1)
        if next_char <= 'Z':
            return next_char
    if cur.startswith("REV ") and len(cur) == 5 and cur[4].isalpha():
        next_char = chr(ord(cur[4]) + 1)
        if next_char <= 'Z':
            return f"REV {next_char}"
    return f"{cur}.1"


def _execute_apply_redline_to_bom(
    db: Session,
    ecn: ECN,
    affected: ECNAffectedItem,
    target_revision: Optional[str],
    current_user_name: str
) -> BOMHeader:
    """
    核心执行引擎：将受影响 BOM 的 Redline 差异清单精准合并，派生新版 BOM
    支持 ADD / DELETE / MODIFY / REPLACE
    """
    base_bom = db.query(BOMHeader).filter(BOMHeader.id == affected.object_id, BOMHeader.is_deleted == False).first()
    if not base_bom:
        raise PLMException(20002, f"受影响的原 BOM [{affected.object_code}] 不存在")

    target_rev_code = target_revision or affected.after_revision
    if not target_rev_code:
        target_rev_code = _derive_next_revision(base_bom.version, ecn.change_type)

    existing_target_bom = db.query(BOMHeader).filter(
        BOMHeader.material_id == base_bom.material_id,
        BOMHeader.bom_type == base_bom.bom_type,
        BOMHeader.version == target_rev_code,
        BOMHeader.is_deleted == False
    ).first()
    if existing_target_bom:
        if existing_target_bom.status == "RELEASED":
            raise PLMException(20005, f"目标派生版本 [{target_rev_code}] 已存在且已发布锁定，无法再次覆盖派生！")
        new_bom = existing_target_bom
        new_bom.change_order_no = ecn.ecn_no
        new_bom.notes = f"根据工程变更通知单 [{ecn.ecn_no}] 红线落地更新 (原版: {base_bom.version})"
        new_bom.updated_by = current_user_name
        new_bom.updated_at = datetime.utcnow()
    else:
        new_bom = BOMHeader(
            bom_family_id=base_bom.bom_family_id,
            bom_code=f"{base_bom.bom_family_id.replace('BOM-FAM-', 'BOM-')}-{target_rev_code}",
            material_id=base_bom.material_id,
            bom_type=base_bom.bom_type,
            version=target_rev_code,
            status="DRAFT",
            is_current_effective=False,
            change_order_no=ecn.ecn_no,
            notes=f"根据工程变更通知单 [{ecn.ecn_no}] 红线落地派生 (原版: {base_bom.version})",
            created_by=current_user_name
        )
        db.add(new_bom)
        db.flush()

    # 查询该受影响项绑定的 Redline 记录
    redlines = db.query(ECNBOMRedlineItem).filter(
        ECNBOMRedlineItem.ecn_id == ecn.id,
        ECNBOMRedlineItem.affected_item_id == affected.id,
        ECNBOMRedlineItem.is_deleted == False
    ).all()

    if not redlines:
        # 平滑兼容：若无 Redline 记录，则完整克隆原 BOM 子项
        for old_item in base_bom.items:
            if not old_item.is_deleted:
                db.add(BOMItem(
                    bom_id=new_bom.id,
                    child_material_id=old_item.child_material_id,
                    child_revision_id=old_item.child_revision_id,
                    quantity=old_item.quantity,
                    spare_qty=old_item.spare_qty,
                    unit=old_item.unit,
                    position_no=old_item.position_no,
                    process_notes=old_item.process_notes,
                    is_substitute=old_item.is_substitute,
                    substitute_group=old_item.substitute_group,
                    created_by=current_user_name
                ))
    else:
        # 精准差异合并引擎
        delete_item_ids = set()
        modify_map = {}
        replace_map = {}
        add_items = []

        for rl in redlines:
            if rl.action == RedlineAction.DELETE.value:
                if rl.bom_item_id:
                    delete_item_ids.add(rl.bom_item_id)
                else:
                    delete_item_ids.add(f"mat_{rl.child_material_id}")
            elif rl.action == RedlineAction.MODIFY.value:
                key = rl.bom_item_id if rl.bom_item_id else f"mat_{rl.child_material_id}"
                modify_map[key] = rl
            elif rl.action == RedlineAction.REPLACE.value:
                key = rl.bom_item_id if rl.bom_item_id else f"mat_{rl.child_material_id}"
                replace_map[key] = rl
            elif rl.action == RedlineAction.ADD.value:
                add_items.append(rl)

        # 遍历旧 BOM 子项
        for old_item in base_bom.items:
            if old_item.is_deleted:
                continue

            mat_key = f"mat_{old_item.child_material_id}"
            if old_item.id in delete_item_ids or mat_key in delete_item_ids:
                continue

            if old_item.id in replace_map or mat_key in replace_map:
                rl = replace_map.get(old_item.id) or replace_map.get(mat_key)
                db.add(BOMItem(
                    bom_id=new_bom.id,
                    child_material_id=rl.replace_material_id or rl.child_material_id,
                    child_revision_id=rl.replace_revision_id,
                    quantity=rl.after_qty if (rl.after_qty and rl.after_qty > 0) else old_item.quantity,
                    spare_qty=old_item.spare_qty,
                    unit=rl.unit or old_item.unit,
                    position_no=rl.position_no or old_item.position_no,
                    process_notes=rl.process_notes or old_item.process_notes,
                    is_substitute=False,
                    created_by=current_user_name
                ))
            elif old_item.id in modify_map or mat_key in modify_map:
                rl = modify_map.get(old_item.id) or modify_map.get(mat_key)
                db.add(BOMItem(
                    bom_id=new_bom.id,
                    child_material_id=old_item.child_material_id,
                    child_revision_id=old_item.child_revision_id,
                    quantity=rl.after_qty,
                    spare_qty=old_item.spare_qty,
                    unit=rl.unit or old_item.unit,
                    position_no=rl.position_no or old_item.position_no,
                    process_notes=rl.process_notes or old_item.process_notes,
                    is_substitute=old_item.is_substitute,
                    substitute_group=old_item.substitute_group,
                    created_by=current_user_name
                ))
            else:
                db.add(BOMItem(
                    bom_id=new_bom.id,
                    child_material_id=old_item.child_material_id,
                    child_revision_id=old_item.child_revision_id,
                    quantity=old_item.quantity,
                    spare_qty=old_item.spare_qty,
                    unit=old_item.unit,
                    position_no=old_item.position_no,
                    process_notes=old_item.process_notes,
                    is_substitute=old_item.is_substitute,
                    substitute_group=old_item.substitute_group,
                    created_by=current_user_name
                ))

        # 写入 ADD 动作的新增子项
        for add_rl in add_items:
            db.add(BOMItem(
                bom_id=new_bom.id,
                child_material_id=add_rl.child_material_id,
                child_revision_id=add_rl.child_revision_id,
                quantity=add_rl.after_qty if (add_rl.after_qty and add_rl.after_qty > 0) else 1.0,
                spare_qty=0.0,
                unit=add_rl.unit or "件",
                position_no=add_rl.position_no,
                process_notes=add_rl.process_notes,
                is_substitute=False,
                created_by=current_user_name
            ))

    affected.after_revision_id = new_bom.id
    affected.after_revision = target_rev_code
    affected.execution_status = ExecutionStatus.COMPLETED.value
    return new_bom


def _perform_impact_analysis(db: Session, ecn: ECN) -> ECNImpactAnalysisOut:
    """
    在制在途库存影响反查引擎 (Impact Analysis Engine)
    联动查询：在库实时库存 (ItemRevision.stock_qty)、车间在制工单 (WorkOrder)
    """
    material_actions = {}

    for affected in ecn.affected_items:
        if affected.is_deleted:
            continue
        if affected.object_type == "MATERIAL":
            material_actions[affected.object_id] = {
                "action": affected.change_action or "REVISE_UPGRADE",
                "change_role": "变更主物料",
                "before_qty": 1.0,
                "after_qty": 1.0,
                "diff_qty": 0.0,
                "disposition_req": affected.disposition_req or "用完为止"
            }
        elif affected.object_type == "BOM":
            for rl in affected.redline_items:
                if rl.is_deleted:
                    continue
                mat_id = rl.child_material_id
                diff = (rl.after_qty or 0.0) - (rl.before_qty or 0.0)
                role = "变更零件"
                if rl.action == RedlineAction.DELETE.value:
                    role = "被删除淘汰料"
                elif rl.action == RedlineAction.REPLACE.value:
                    role = "被替换淘汰料"
                elif rl.action == RedlineAction.MODIFY.value:
                    role = "用量核减料" if diff < 0 else "用量调增料"
                elif rl.action == RedlineAction.ADD.value:
                    role = "新导入零件"

                material_actions[mat_id] = {
                    "action": rl.action,
                    "change_role": role,
                    "before_qty": rl.before_qty,
                    "after_qty": rl.after_qty,
                    "diff_qty": diff,
                    "disposition_req": rl.disposition_req or affected.disposition_req or "用完为止"
                }

    items_out: List[ImpactMaterialSummary] = []
    total_stock = 0.0
    total_wip = 0.0
    total_orders = 0
    has_critical_risk = False

    for mat_id, info in material_actions.items():
        mat = db.query(Material).filter(Material.id == mat_id, Material.is_deleted == False).first()
        if not mat:
            continue

        rev = mat.current_revision
        stock_qty = rev.stock_qty if rev and rev.stock_qty else 0.0

        wos = db.query(WorkOrder).filter(
            WorkOrder.material_id == mat_id,
            WorkOrder.status.in_(["PENDING", "IN_PROGRESS"]),
            WorkOrder.is_deleted == False
        ).all()

        wip_orders_out: List[ImpactWIPWorkOrder] = []
        mat_wip_qty = 0.0
        for wo in wos:
            wip = max(0.0, (wo.plan_qty or 0.0) - (wo.completed_qty or 0.0) - (wo.scrap_qty or 0.0))
            mat_wip_qty += wip
            proj_name = wo.project.project_name if wo.project else None
            proj_no = wo.project.project_no if wo.project else None
            wip_orders_out.append(ImpactWIPWorkOrder(
                work_order_id=wo.id,
                order_no=wo.order_no,
                project_id=wo.project_id,
                project_no=proj_no,
                project_name=proj_name,
                plan_qty=wo.plan_qty or 0.0,
                completed_qty=wo.completed_qty or 0.0,
                wip_qty=wip,
                current_step=wo.current_step or "装配",
                manager_name=wo.manager_name or (wo.manager.name if wo.manager else "车间"),
                status=wo.status
            ))

        if mat_wip_qty > 0:
            recommend = "REWORK"
            reason = f"车间现有 {len(wos)} 张在制工单，累计在制 {mat_wip_qty} 件，建议在制品停工核实或返工！"
            has_critical_risk = True
        elif stock_qty > 0:
            recommend = "USE_UP"
            reason = f"车间无在制工单，仓库现有可用库存 {stock_qty} 件，建议自然消耗用完为止后再行切换。"
        else:
            recommend = "CUT_OFF"
            reason = "车间无在制工单且仓库实物零库存，可立即切换执行新设计版本！"

        total_stock += stock_qty
        total_wip += mat_wip_qty
        total_orders += len(wip_orders_out)

        items_out.append(ImpactMaterialSummary(
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            spec=rev.spec if rev else mat.category,
            action=info["action"],
            change_role=info["change_role"],
            before_qty=info["before_qty"],
            after_qty=info["after_qty"],
            diff_qty=info["diff_qty"],
            stock_qty=stock_qty,
            wip_qty=mat_wip_qty,
            on_order_qty=0.0,
            recommend_disposition=recommend,
            disposition_reason=reason,
            work_orders=wip_orders_out
        ))

    return ECNImpactAnalysisOut(
        ecn_id=ecn.id,
        ecn_no=ecn.ecn_no,
        total_affected_materials=len(items_out),
        total_stock_qty=total_stock,
        total_wip_qty=total_wip,
        total_wip_orders=total_orders,
        has_critical_wip_risk=has_critical_risk,
        items=items_out
    )


def _serialize_redline(rl: ECNBOMRedlineItem) -> ECNBOMRedlineOut:
    """序列化红线对象，补全物料编码与名称"""
    child_code = rl.child_material.code if rl.child_material else None
    child_name = rl.child_material.name if rl.child_material else None
    child_spec = rl.child_material.current_revision.spec if (rl.child_material and rl.child_material.current_revision) else None
    
    replace_code = rl.replace_material.code if rl.replace_material else None
    replace_name = rl.replace_material.name if rl.replace_material else None
    replace_spec = rl.replace_material.current_revision.spec if (rl.replace_material and rl.replace_material.current_revision) else None

    out = ECNBOMRedlineOut.model_validate(rl)
    out.child_material_code = child_code
    out.child_material_name = child_name
    out.child_material_spec = child_spec
    out.replace_material_code = replace_code
    out.replace_material_name = replace_name
    out.replace_material_spec = replace_spec
    return out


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
                object_name=f"{mat.name if mat else '装配总成'} ({b.version})",
                current_revision=b.version,
                current_revision_id=b.id,
                lifecycle_state=b.status,
                spec=f"类型: {b.bom_type}, 当前生效: {'是' if b.is_current_effective else '否'}"
            ))

    elif object_type == "DOCUMENT":
        query = db.query(Document).filter(Document.is_deleted == False)
        if kw:
            query = query.filter((Document.doc_code.ilike(kw)) | (Document.title.ilike(kw)))
        docs = query.order_by(Document.id.desc()).limit(60).all()
        for d in docs:
            rev = d.current_revision
            results.append(CandidateObjectOut(
                object_type="DOCUMENT",
                object_id=d.id,
                object_code=d.doc_code,
                object_name=d.title,
                current_revision=rev.revision if rev else "A",
                current_revision_id=rev.id if rev else None,
                lifecycle_state=rev.lifecycle_state if rev else "DRAFT",
                spec=f"格式: {rev.file_ext if rev else 'DWG'}, 类型: {d.doc_type}"
            ))

    return success_response(data=[r.model_dump() for r in results])


@router.post("", summary="第一步: 申请编制并创建工程变更单 (ECN)")
def create_ecn(
    req: ECNCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:create"))
):
    ecn_no = req.ecn_no or _generate_ecn_no(db)
    existing = db.query(ECN).filter(ECN.ecn_no == ecn_no, ECN.is_deleted == False).first()
    if existing:
        raise PLMException(20005, f"工程变更单号 [{ecn_no}] 已存在，请更换或重新生成单号")

    ecn = ECN(
        ecn_no=ecn_no,
        title=req.title,
        change_type=req.change_type or ECNChangeType.DESIGN.value,
        change_reason=req.change_reason,
        urgency_level=req.urgency_level or UrgencyLevel.NORMAL.value,
        status=ECNStatus.DRAFT.value,
        doc_form_no=req.doc_form_no or "JT/QR（7.5）-J05",
        initiator_dept=req.initiator_dept or "技术部",
        distribution_depts=req.distribution_depts or "质保部、物保部、生计部、总装、综合、金工、技术部、资料室",
        product_model=req.product_model,
        change_finish_time=req.change_finish_time,
        applicant_id=current_user.id,
        applicant_name=current_user.name,
        notes=req.notes,
        created_by=current_user.name
    )
    db.add(ecn)
    db.flush()

    for idx, item_data in enumerate(req.affected_items, start=1):
        affected = ECNAffectedItem(
            ecn_id=ecn.id,
            sort_order=item_data.sort_order or idx,
            object_type=item_data.object_type,
            object_id=item_data.object_id,
            object_code=item_data.object_code,
            object_name=item_data.object_name,
            before_content=item_data.before_content,
            change_mark=item_data.change_mark or "——",
            change_places=item_data.change_places or "1",
            after_content=item_data.after_content,
            change_item_reason=item_data.change_item_reason or "设计调整",
            disposition_req=item_data.disposition_req or "用完为止",
            before_revision=item_data.before_revision,
            before_revision_id=item_data.before_revision_id,
            after_revision=item_data.after_revision,
            after_revision_id=item_data.after_revision_id,
            change_action=item_data.change_action or ChangeAction.REVISE_UPGRADE.value,
            execution_status=ExecutionStatus.PENDING.value,
            change_desc=item_data.change_desc,
            created_by=current_user.name
        )
        db.add(affected)

    db.commit()
    db.refresh(ecn)

    return success_response(data=ECNOut.model_validate(ecn).model_dump(), msg="工程变更单申请草稿已成功保存")


@router.get("/{ecn_id}", summary="获取工程变更单详细信息 (包含影响矩阵与红线列表)")
def get_ecn_detail(
    ecn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    out = ECNOut.model_validate(ecn)
    # 丰富 redline_items 物料展示字段
    out.redline_items = [_serialize_redline(rl) for rl in ecn.redline_items if not rl.is_deleted]
    return success_response(data=out.model_dump())


@router.put("/{ecn_id}", summary="编辑修改工程变更单 (仅草稿阶段或驳回阶段允许修改)")
def update_ecn(
    ecn_id: int,
    req: ECNUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status not in [ECNStatus.DRAFT.value, ECNStatus.REJECTED.value]:
        raise PLMException(20005, f"变更单处于 [{ecn.status}] 状态，已锁定禁止直接修改基本属性！")

    if req.title is not None:
        ecn.title = req.title
    if req.change_type is not None:
        ecn.change_type = req.change_type
    if req.change_reason is not None:
        ecn.change_reason = req.change_reason
    if req.urgency_level is not None:
        ecn.urgency_level = req.urgency_level
    if req.notes is not None:
        ecn.notes = req.notes

    if req.affected_items is not None:
        existing_items = db.query(ECNAffectedItem).filter(
            ECNAffectedItem.ecn_id == ecn.id,
            ECNAffectedItem.is_deleted == False
        ).all()
        existing_map = {(item.object_type, item.object_id): item for item in existing_items}
        incoming_keys = set()

        for idx, item_data in enumerate(req.affected_items, start=1):
            key = (item_data.object_type, item_data.object_id)
            incoming_keys.add(key)
            if key in existing_map:
                affected = existing_map[key]
                affected.sort_order = item_data.sort_order or idx
                affected.object_code = item_data.object_code
                affected.object_name = item_data.object_name
                affected.before_content = item_data.before_content
                affected.change_mark = item_data.change_mark or "——"
                affected.change_places = item_data.change_places or "1"
                affected.after_content = item_data.after_content
                affected.change_item_reason = item_data.change_item_reason or "设计调整"
                affected.disposition_req = item_data.disposition_req or "用完为止"
                affected.before_revision = item_data.before_revision
                affected.before_revision_id = item_data.before_revision_id
                affected.after_revision = item_data.after_revision
                affected.after_revision_id = item_data.after_revision_id
                affected.change_action = item_data.change_action or ChangeAction.REVISE_UPGRADE.value
                affected.change_desc = item_data.change_desc
                affected.updated_by = current_user.name
                affected.updated_at = datetime.utcnow()
            else:
                affected = ECNAffectedItem(
                    ecn_id=ecn.id,
                    sort_order=item_data.sort_order or idx,
                    object_type=item_data.object_type,
                    object_id=item_data.object_id,
                    object_code=item_data.object_code,
                    object_name=item_data.object_name,
                    before_content=item_data.before_content,
                    change_mark=item_data.change_mark or "——",
                    change_places=item_data.change_places or "1",
                    after_content=item_data.after_content,
                    change_item_reason=item_data.change_item_reason or "设计调整",
                    disposition_req=item_data.disposition_req or "用完为止",
                    before_revision=item_data.before_revision,
                    before_revision_id=item_data.before_revision_id,
                    after_revision=item_data.after_revision,
                    after_revision_id=item_data.after_revision_id,
                    change_action=item_data.change_action or ChangeAction.REVISE_UPGRADE.value,
                    execution_status=ExecutionStatus.PENDING.value,
                    change_desc=item_data.change_desc,
                    created_by=current_user.name
                )
                db.add(affected)

        for key, old_item in existing_map.items():
            if key not in incoming_keys:
                old_item.is_deleted = True
                old_item.updated_by = current_user.name
                old_item.updated_at = datetime.utcnow()

    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

    ecn_dict = ECNOut.model_validate(ecn).model_dump()
    if "affected_items" in ecn_dict and ecn_dict["affected_items"]:
        ecn_dict["affected_items"] = [it for it in ecn_dict["affected_items"] if not it.get("is_deleted")]
    return success_response(data=ecn_dict, msg="工程变更单已更新")


@router.post("/{ecn_id}/submit", summary="第一步完成: 提交工程变更单进入签审流程 (DRAFT/REJECTED -> IN_REVIEW)")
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
        raise PLMException(20009, f"单据当前处于 [{ecn.status}] 状态，不允许重复提交审核")

    if not ecn.affected_items:
        raise PLMException(20008, "工程变更单受影响对象清单为空，至少需关联一个受控物料/BOM或图文档！")

    ecn.status = ECNStatus.IN_REVIEW.value
    ecn.apply_time = datetime.utcnow()
    if req.notes:
        ecn.notes = (ecn.notes or "") + f"\n[提交说明]: {req.notes}"
    ecn.updated_by = current_user.name
    ecn.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(ecn)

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
    ecn.audit_signer = current_user.name
    ecn.review_opinion = req.review_opinion
    ecn.review_time = datetime.utcnow()

    if req.approved:
        ecn.status = ECNStatus.EXECUTING.value
        msg = f"变更单 [{ecn.ecn_no}] 审核通过！已授权进入改版执行阶段。"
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
    role: str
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


# ==================== 阶段 2.2 核心深化：Redline BOM 变更红线比对与管理 ====================

@router.get("/{ecn_id}/redlines", summary="获取工程变更单 BOM 红线明细比对列表")
def list_ecn_redlines(
    ecn_id: int,
    affected_item_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到")

    query = db.query(ECNBOMRedlineItem).filter(
        ECNBOMRedlineItem.ecn_id == ecn_id,
        ECNBOMRedlineItem.is_deleted == False
    )
    if affected_item_id:
        query = query.filter(ECNBOMRedlineItem.affected_item_id == affected_item_id)

    redlines = query.order_by(ECNBOMRedlineItem.id.asc()).all()
    results = [_serialize_redline(rl).model_dump() for rl in redlines]

    return success_response(data=results, msg=f"查询成功，共获取 {len(results)} 条红线变更明细")


@router.post("/{ecn_id}/redlines", summary="批量保存/更新 BOM 变更红线明细 (覆盖式批量同步)")
def batch_save_ecn_redlines(
    ecn_id: int,
    req: ECNBOMRedlineBatchSave,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到")

    affected = db.query(ECNAffectedItem).filter(
        ECNAffectedItem.id == req.affected_item_id,
        ECNAffectedItem.ecn_id == ecn_id,
        ECNAffectedItem.is_deleted == False
    ).first()
    if not affected or affected.object_type != "BOM":
        raise PLMException(20002, "未找到对应的受影响 BOM 对象明细")

    # 删除旧的红线项
    db.query(ECNBOMRedlineItem).filter(
        ECNBOMRedlineItem.ecn_id == ecn_id,
        ECNBOMRedlineItem.affected_item_id == req.affected_item_id
    ).delete()

    created_items = []
    for item_data in req.items:
        rl = ECNBOMRedlineItem(
            ecn_id=ecn.id,
            affected_item_id=req.affected_item_id,
            bom_id=req.bom_id,
            action=item_data.action,
            bom_item_id=item_data.bom_item_id,
            child_material_id=item_data.child_material_id,
            child_revision_id=item_data.child_revision_id,
            replace_material_id=item_data.replace_material_id,
            replace_revision_id=item_data.replace_revision_id,
            before_qty=item_data.before_qty or 0.0,
            after_qty=item_data.after_qty or 0.0,
            unit=item_data.unit or "件",
            position_no=item_data.position_no,
            process_notes=item_data.process_notes,
            disposition_req=item_data.disposition_req or "用完为止",
            created_by=current_user.name
        )
        db.add(rl)
        created_items.append(rl)

    db.commit()
    # 刷新查询输出
    saved = db.query(ECNBOMRedlineItem).filter(
        ECNBOMRedlineItem.ecn_id == ecn_id,
        ECNBOMRedlineItem.affected_item_id == req.affected_item_id,
        ECNBOMRedlineItem.is_deleted == False
    ).order_by(ECNBOMRedlineItem.id.asc()).all()

    return success_response(
        data=[_serialize_redline(r).model_dump() for r in saved],
        msg=f"已成功保存 {len(saved)} 项 BOM 变更红线明细！"
    )


@router.delete("/{ecn_id}/redlines/{redline_id}", summary="删除单条 BOM 红线明细")
def delete_ecn_redline(
    ecn_id: int,
    redline_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    rl = db.query(ECNBOMRedlineItem).filter(
        ECNBOMRedlineItem.id == redline_id,
        ECNBOMRedlineItem.ecn_id == ecn_id,
        ECNBOMRedlineItem.is_deleted == False
    ).first()
    if not rl:
        raise PLMException(20002, "指定的 BOM 红线明细未找到")

    db.delete(rl)
    db.commit()
    return success_response(data={"deleted_id": redline_id}, msg="红线明细项已删除")


# ==================== 阶段 2.2 核心深化：在制在途库存影响反查 Impact Analysis ====================

@router.get("/{ecn_id}/impact-analysis", summary="在制在途库存影响反查引擎 (Impact Analysis)")
def get_ecn_impact_analysis(
    ecn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:view"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到")

    analysis_result = _perform_impact_analysis(db, ecn)
    return success_response(
        data=analysis_result.model_dump(),
        msg=f"工程变更在制在途库存反查完成！共涉及 {analysis_result.total_affected_materials} 项关键零件，车间在制 {analysis_result.total_wip_qty} 件。"
    )


# ==================== 阶段 2.2 核心深化：一键应用红线生成新版实物 BOM ====================

@router.post("/{ecn_id}/apply-redline", summary="第三步核心: 一键应用红线差异并生成新版 BOM (Apply Redline to BOM)")
def apply_redline_to_bom(
    ecn_id: int,
    req: ECNApplyRedlineRequest = ECNApplyRedlineRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:ecn:edit"))
):
    ecn = db.query(ECN).filter(ECN.id == ecn_id, ECN.is_deleted == False).first()
    if not ecn:
        raise PLMException(20002, "指定的工程变更单未找到或已被删除")

    if ecn.status != ECNStatus.EXECUTING.value:
        raise PLMException(20009, "变更单必须在【审批通过执行中 (EXECUTING)】状态下方可执行红线应用！")

    # 确定要处理的受影响 BOM 列表
    query = db.query(ECNAffectedItem).filter(
        ECNAffectedItem.ecn_id == ecn_id,
        ECNAffectedItem.object_type == "BOM",
        ECNAffectedItem.is_deleted == False
    )
    if req.affected_item_id:
        query = query.filter(ECNAffectedItem.id == req.affected_item_id)

    affected_boms = query.all()
    if not affected_boms:
        raise PLMException(20002, "当前变更单下未找到待处理的受影响 BOM 对象")

    created_boms = []
    for aff in affected_boms:
        new_bom = _execute_apply_redline_to_bom(
            db=db,
            ecn=ecn,
            affected=aff,
            target_revision=req.target_revision,
            current_user_name=current_user.name
        )
        created_boms.append({
            "affected_item_id": aff.id,
            "bom_code": new_bom.bom_code,
            "new_bom_id": new_bom.id,
            "version": new_bom.version,
            "total_items": len(new_bom.items)
        })

    db.commit()
    db.refresh(ecn)

    return success_response(
        data={
            "ecn": ECNOut.model_validate(ecn).model_dump(),
            "applied_boms": created_boms
        },
        msg=f"已成功应用变更红线！共自动生成 {len(created_boms)} 个新版 BOM 实物草稿，单号已自动回写！"
    )


# ==================== 原单项派生与终验生效 ====================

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

    # 2. BOM 改版派生 (复用精准红线应用引擎)
    elif affected.object_type == "BOM":
        new_bom = _execute_apply_redline_to_bom(
            db=db,
            ecn=ecn,
            affected=affected,
            target_revision=target_rev_code,
            current_user_name=current_user.name
        )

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
    db.query(ECNBOMRedlineItem).filter(ECNBOMRedlineItem.ecn_id == ecn_id).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    db.commit()
    return success_response(data={"deleted_id": ecn_id}, msg="工程变更单已软删除")
