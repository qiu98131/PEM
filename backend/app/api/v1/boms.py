from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.bom import BOMHeader, BOMItem
from app.models.document import Document
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.schemas.bom import (
    BOMAddItemRequest,
    BOMApprovalRequest,
    BOMDeriveMBOMRequest,
    BOMHeaderCreate,
    BOMHeaderOut,
    BOMHeaderUpdate,
    BOMItemUpdateRequest,
    BOMReleaseRequest,
    BOMReverseImportRequest,
    BOMReviseRequest,
    SuperBOMConfigureRequest,
    SuperBOMRuleCreate,
    SuperBOMRuleOut,
    VariantFeatureCreate,
    VariantFeatureOut,
    VariantFeatureUpdate,
    VariantOptionCreate,
    VariantOptionOut,
    VariantOptionUpdate,
)
from app.services.bom_service import BOMService
from app.services.super_bom_service import SuperBOMService

router = APIRouter(prefix="/boms", tags=["多级BOM与家族谱系(PLM)"])


def _serialize_bom(bom: BOMHeader) -> dict:
    data = BOMHeaderOut.model_validate(bom).model_dump()
    if bom.source_bom:
        data["source_bom_code"] = bom.source_bom.bom_code
    if "items" in data and data["items"]:
        data["items"] = [it for it in data["items"] if not it.get("is_deleted")]
    return data


@router.get("", summary="获取BOM单据列表 (支持家族谱系、生效状态与类型筛选)")
def list_boms(
    material_id: Optional[int] = None,
    bom_family_id: Optional[str] = None,
    bom_type: Optional[str] = None,
    status: Optional[str] = None,
    is_current_effective: Optional[bool] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=1000),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    query = db.query(BOMHeader).filter(BOMHeader.is_deleted == False)
    if material_id:
        query = query.filter(BOMHeader.material_id == material_id)
    if bom_family_id:
        query = query.filter(BOMHeader.bom_family_id == bom_family_id)
    if bom_type:
        query = query.filter(BOMHeader.bom_type == bom_type)
    if status:
        query = query.filter(BOMHeader.status == status)
    if is_current_effective is not None:
        query = query.filter(BOMHeader.is_current_effective == is_current_effective)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (BOMHeader.bom_code.ilike(kw)) |
            (BOMHeader.bom_family_id.ilike(kw))
        )

    total = query.count()
    items = query.order_by(BOMHeader.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [_serialize_bom(b) for b in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/effective", summary="极速获取指定物料当前生效的已发布 BOM (对标 SAP ERP 生效BOM)")
def get_effective_bom(
    material_id: int = Query(..., description="母件物料ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    bom = db.query(BOMHeader).filter(
        BOMHeader.material_id == material_id,
        BOMHeader.status == "RELEASED",
        BOMHeader.is_current_effective == True,
        BOMHeader.is_deleted == False
    ).first()

    if not bom:
        # 降级尝试查找最新已发布的 BOM
        bom = db.query(BOMHeader).filter(
            BOMHeader.material_id == material_id,
            BOMHeader.status == "RELEASED",
            BOMHeader.is_deleted == False
        ).order_by(BOMHeader.id.desc()).first()

    if not bom:
        return success_response(data=None, msg="该物料暂无生效已发布的 BOM 单据")

    return success_response(data=_serialize_bom(bom))


# ==============================================================================
# 选配特征池 (Variant Features & Options) 维护接口
# ==============================================================================

@router.get("/features", summary="获取所有选配特征及取值字典列表")
def list_variant_features(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    features = SuperBOMService.list_features(db)
    data = [VariantFeatureOut.model_validate(f).model_dump() for f in features]
    return success_response(data=data)


@router.post("/features", summary="新建选配特征")
def create_variant_feature(
    req: VariantFeatureCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    feat = SuperBOMService.create_feature(db, req)
    return success_response(data=VariantFeatureOut.model_validate(feat).model_dump(), msg=f"成功创建特征 [{feat.feature_name}]")


@router.put("/features/{feature_id}", summary="更新选配特征定义")
def update_variant_feature(
    feature_id: int,
    req: VariantFeatureUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    feat = SuperBOMService.update_feature(db, feature_id, req)
    return success_response(data=VariantFeatureOut.model_validate(feat).model_dump(), msg="选配特征更新成功")


@router.delete("/features/{feature_id}", summary="删除选配特征")
def delete_variant_feature(
    feature_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    SuperBOMService.delete_feature(db, feature_id)
    return success_response(msg="选配特征已软删除")


@router.post("/features/{feature_id}/options", summary="为特征添加选项取值")
def create_variant_option(
    feature_id: int,
    req: VariantOptionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    opt = SuperBOMService.create_option(db, feature_id, req)
    return success_response(data=VariantOptionOut.model_validate(opt).model_dump(), msg=f"成功添加选项 [{opt.option_name}]")


@router.put("/features/options/{option_id}", summary="更新特征选项")
def update_variant_option(
    option_id: int,
    req: VariantOptionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    opt = SuperBOMService.update_option(db, option_id, req)
    return success_response(data=VariantOptionOut.model_validate(opt).model_dump(), msg="选项更新成功")


@router.delete("/features/options/{option_id}", summary="删除特征选项")
def delete_variant_option(
    option_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    SuperBOMService.delete_option(db, option_id)
    return success_response(msg="选项已软删除")


# ==============================================================================
# 超级 BOM 规则挂载与选配派生接口
# ==============================================================================

@router.post("/items/{bom_item_id}/super-rules", summary="为 BOM 子项挂载超级选配规则表达式")
def add_super_bom_rule(
    bom_item_id: int,
    req: SuperBOMRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    req.bom_item_id = bom_item_id
    rule = SuperBOMService.add_item_rule(db, req, user_id=current_user.username)
    return success_response(data=SuperBOMRuleOut.model_validate(rule).model_dump(), msg="选配规则挂载成功")


@router.delete("/super-rules/{rule_id}", summary="删除超级选配规则")
def delete_super_bom_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    SuperBOMService.delete_item_rule(db, rule_id)
    return success_response(msg="选配规则已删除")


@router.post("/{bom_id}/configure", summary="超级 BOM 特征参数选配试算与一键派生 100% 生产 MBOM")
def configure_super_bom(
    bom_id: int,
    req: SuperBOMConfigureRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    """
    根据选配参数（如 PRESSURE='70MPA', POWER='DIESEL'）：
    - preview_only=True: 返回裁减保留/剔除结果试算，供工程师界面比对
    - preview_only=False: 自动生成目标生产 MBOM 及专机唯一物料编码
    """
    result = SuperBOMService.configure_super_bom(db, bom_id, req, user_id=current_user.username)
    action_desc = "选配规则试算完成" if req.preview_only else f"成功派生制造BOM [{result.derived_bom_code}]"
    return success_response(data=result.model_dump(), msg=action_desc)


# ==============================================================================
# CAD / Excel 装配清单逆向导入与物料匹配接口
# ==============================================================================

@router.post("/reverse-import/parse", summary="装配清单逆向导入解析比对 (CAD/Excel 试算)")
def parse_reverse_assembly(
    req: BOMReverseImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    preview = SuperBOMService.parse_reverse_assembly_tree(db, req)
    return success_response(data=preview.model_dump(), msg=f"解析完成，匹配现有物料 {preview.existing_count} 项，新占位物料 {preview.new_placeholder_count} 项")


@router.post("/reverse-import/confirm", summary="确认逆向导入并自动构建产品 BOM")
def confirm_reverse_assembly(
    req: BOMReverseImportRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    result = SuperBOMService.confirm_reverse_assembly_tree(db, req, user_id=current_user.username)
    return success_response(data=result.model_dump(), msg=f"成功创建装配 BOM [{result.bom_code}]，包含 {result.items_count} 个子件")


@router.get("/{bom_id}", summary="获取BOM单据详情")
def get_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")
    return success_response(data=_serialize_bom(bom))


@router.get("/{bom_id}/lineage", summary="获取BOM所属家族全部版本谱系链 (Teamcenter BOM Lineage)")
def get_bom_lineage(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    base_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not base_bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    lineage = db.query(BOMHeader).filter(
        BOMHeader.bom_family_id == base_bom.bom_family_id,
        BOMHeader.is_deleted == False
    ).order_by(BOMHeader.id.asc()).all()

    return success_response(data=[_serialize_bom(b) for b in lineage])


def check_bom_circular_dependency(
    db: Session,
    parent_material_id: int,
    child_items: List[any],
    exclude_bom_id: Optional[int] = None
):
    """
    BOM 循环引用严格校验 (Direct Self-Reference & Ancestor Cycle Detection)
    规则：
    1. 禁止直接自引用：母件 material_id 不能作为自己的子项 child_material_id；
    2. 禁止祖先/间接循环引用：任何子项的下级子 BOM 展开树中不能包含当前母件 parent_material_id。
    """
    if not child_items:
        return

    parent_mat = db.query(Material).filter(Material.id == parent_material_id, Material.is_deleted == False).first()
    parent_code = parent_mat.code if parent_mat else f"ID:{parent_material_id}"

    # 1. 检查直接自引用
    for item in child_items:
        cid = getattr(item, "child_material_id", None) or (item.get("child_material_id") if isinstance(item, dict) else None)
        if cid is not None and cid == parent_material_id:
            raise PLMException(
                20006,
                f"BOM 装配校验失败：母件 [{parent_code}] 不能将自身添加为子项物料（禁止直接自引用）。"
            )

    # 2. 检查多级间接循环引用 (BFS 探测 parent_material_id 是否在任何 child 的下游)
    for item in child_items:
        cid = getattr(item, "child_material_id", None) or (item.get("child_material_id") if isinstance(item, dict) else None)
        if not cid:
            continue

        child_mat = db.query(Material).filter(Material.id == cid, Material.is_deleted == False).first()
        child_code = child_mat.code if child_mat else f"ID:{cid}"

        # 从该 child_material_id 向下遍历所有可达的子物料
        visited = set()
        queue = [cid]
        while queue:
            curr_mid = queue.pop(0)
            if curr_mid == parent_material_id:
                raise PLMException(
                    20006,
                    f"检测到 BOM 循环引用冲突：子项物料 [{child_code}] 的下级装配树中已包含当前母件 [{parent_code}]，禁止建立循环闭环！"
                )
            if curr_mid in visited:
                continue
            visited.add(curr_mid)

            # 查询 curr_mid 的所有有效 BOM
            query = db.query(BOMHeader).filter(
                BOMHeader.material_id == curr_mid,
                BOMHeader.is_deleted == False
            )
            if exclude_bom_id and curr_mid == parent_material_id:
                query = query.filter(BOMHeader.id != exclude_bom_id)
            sub_boms = query.all()

            for sb in sub_boms:
                if exclude_bom_id and sb.id == exclude_bom_id:
                    continue
                for bi in sb.items:
                    if not bi.is_deleted and bi.child_material_id:
                        if bi.child_material_id == parent_material_id:
                            raise PLMException(
                                20006,
                                f"检测到 BOM 循环引用冲突：子项物料 [{child_code}] 的下级装配结构 [{sb.bom_code}] "
                                f"中已包含当前母件 [{parent_code}]，禁止建立循环闭环！"
                            )
                        if bi.child_material_id not in visited:
                            queue.append(bi.child_material_id)


@router.post("", summary="创建BOM单据 (自动赋予家族谱系标识并校验版本唯一性)")
def create_bom(
    item_in: BOMHeaderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    mat = db.query(Material).filter(Material.id == item_in.material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的母件物料不存在")

    # 循环引用拦截校验
    if item_in.items:
        check_bom_circular_dependency(db, item_in.material_id, item_in.items)

    version_clean = (item_in.version or "V1.0").strip()
    bom_type_clean = (item_in.bom_type or "MBOM").strip().upper()

    # 1. 唯一性校验: (material_id, bom_type, version)
    exist_version = db.query(BOMHeader).filter(
        BOMHeader.material_id == item_in.material_id,
        BOMHeader.bom_type == bom_type_clean,
        BOMHeader.version == version_clean,
        BOMHeader.is_deleted == False
    ).first()
    if exist_version:
        raise PLMException(20004, f"母件 [{mat.code}] 已存在 [{bom_type_clean}] 版本 [{version_clean}] 的 BOM 单据，请勿重复创建")

    # 2. 自动生成家族标识与BOM单号
    family_id = item_in.bom_family_id or f"BOM-FAM-{mat.code}"
    bom_code = item_in.bom_code or f"BOM-{bom_type_clean}-{mat.code}-{version_clean}"

    exist_code = db.query(BOMHeader).filter(
        BOMHeader.bom_code == bom_code,
        BOMHeader.is_deleted == False
    ).first()
    if exist_code:
        bom_code = f"BOM-{bom_type_clean}-{mat.code}-{version_clean}-{datetime.now().strftime('%M%S')}"

    initial_status = item_in.status or "DRAFT"
    is_eff = item_in.is_current_effective or (initial_status == "RELEASED")

    # 若当前版本设为生效发布，先清空同家族其他版本的 is_current_effective
    if is_eff and initial_status == "RELEASED":
        db.query(BOMHeader).filter(
            BOMHeader.bom_family_id == family_id
        ).update({"is_current_effective": False})

    bom = BOMHeader(
        bom_family_id=family_id,
        bom_code=bom_code,
        material_id=item_in.material_id,
        item_revision_id=item_in.item_revision_id or mat.current_revision_id,
        bom_type=item_in.bom_type or "MBOM",
        version=version_clean,
        status=initial_status,
        is_current_effective=is_eff,
        effective_from=item_in.effective_from or (datetime.utcnow() if initial_status == "RELEASED" else None),
        effective_to=item_in.effective_to,
        change_order_no=item_in.change_order_no,
        notes=item_in.notes or "初始新建BOM",
        created_by=current_user.name
    )
    db.add(bom)
    db.flush()

    # 3. 插入子项零部件
    for child in item_in.items:
        bi = BOMItem(
            bom_id=bom.id,
            child_material_id=child.child_material_id,
            child_revision_id=child.child_revision_id,
            quantity=child.quantity,
            spare_qty=getattr(child, "spare_qty", 0.0) or 0.0,
            unit=child.unit or "件",
            position_no=child.position_no,
            process_notes=child.process_notes,
            is_substitute=child.is_substitute or False,
            substitute_group=child.substitute_group,
            created_by=current_user.name
        )
        db.add(bi)

    db.commit()
    db.refresh(bom)
    return success_response(data=_serialize_bom(bom), msg="BOM单据创建成功")


@router.put("/{bom_id}", summary="更新BOM单据 (已发布BOM物理锁定禁止修改)")
def update_bom(
    bom_id: int,
    item_in: BOMHeaderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    # 对标 Teamcenter/SAP 规则：已发布生效的BOM锁定禁写！
    if bom.status == "RELEASED":
        raise PLMException(
            20005,
            f"BOM [{bom.bom_code}] 已处于已发布(RELEASED)锁定状态，禁止直接修改！请使用'升版 (Revise)'功能派生新版本。"
        )

    if item_in.notes is not None:
        bom.notes = item_in.notes
    if item_in.bom_type is not None:
        bom.bom_type = item_in.bom_type
    if item_in.change_order_no is not None:
        bom.change_order_no = item_in.change_order_no

    # 更新明细行 (差异化比对更新，避免破坏已有 BOMItem.id 及外部引用)
    if item_in.items is not None:
        # 循环引用拦截校验 (排查自引用与多级祖先循环)
        check_bom_circular_dependency(db, bom.material_id, item_in.items, exclude_bom_id=bom.id)

        existing_items = db.query(BOMItem).filter(
            BOMItem.bom_id == bom.id,
            BOMItem.is_deleted == False
        ).all()
        existing_map = {item.child_material_id: item for item in existing_items}
        incoming_mids = set()

        for child in item_in.items:
            incoming_mids.add(child.child_material_id)
            if child.child_material_id in existing_map:
                bi = existing_map[child.child_material_id]
                bi.child_revision_id = child.child_revision_id
                bi.quantity = child.quantity
                bi.spare_qty = getattr(child, "spare_qty", 0.0) or 0.0
                bi.unit = child.unit or "件"
                bi.position_no = child.position_no
                bi.process_notes = child.process_notes
                bi.is_substitute = child.is_substitute or False
                bi.substitute_group = child.substitute_group
                bi.is_wear_part = getattr(child, "is_wear_part", False) or False
                bi.updated_by = current_user.name
                bi.updated_at = datetime.utcnow()
            else:
                bi = BOMItem(
                    bom_id=bom.id,
                    child_material_id=child.child_material_id,
                    child_revision_id=child.child_revision_id,
                    quantity=child.quantity,
                    spare_qty=getattr(child, "spare_qty", 0.0) or 0.0,
                    unit=child.unit or "件",
                    position_no=child.position_no,
                    process_notes=child.process_notes,
                    is_substitute=child.is_substitute or False,
                    substitute_group=child.substitute_group,
                    is_wear_part=getattr(child, "is_wear_part", False) or False,
                    created_by=current_user.name
                )
                db.add(bi)

        # 软删除未出现在传入列表中的已有子项
        for mid, old_item in existing_map.items():
            if mid not in incoming_mids:
                old_item.is_deleted = True
                old_item.updated_by = current_user.name
                old_item.updated_at = datetime.utcnow()

    bom.updated_by = current_user.name
    bom.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bom)

    return success_response(data=_serialize_bom(bom), msg="BOM结构与明细更新成功")


@router.post("/{bom_id}/items", summary="向BOM添加子项零部件 (支持指定当前BOM或树中任意子部件作为父装配)")
def add_bom_item(
    bom_id: int,
    item_in: BOMAddItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    current_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not current_bom:
        raise PLMException(20003, "指定的BOM单据不存在")

    target_parent_mid = item_in.parent_material_id or current_bom.material_id

    # 1. 查找或准备目标父装配 BOM
    if target_parent_mid == current_bom.material_id:
        target_bom = current_bom
    else:
        # 如果是在整机树下的子部件中添加子项
        target_bom = db.query(BOMHeader).filter(
            BOMHeader.material_id == target_parent_mid,
            BOMHeader.status == "DRAFT",
            BOMHeader.is_deleted == False
        ).first()

        if not target_bom:
            # 查找该子部件是否有其他版本（如已发布的有效版本）
            exist_eff = db.query(BOMHeader).filter(
                BOMHeader.material_id == target_parent_mid,
                BOMHeader.is_deleted == False
            ).order_by(BOMHeader.id.desc()).first()

            parent_mat = db.query(Material).filter(Material.id == target_parent_mid, Material.is_deleted == False).first()
            if not parent_mat:
                raise PLMException(20002, "指定的父装配物料不存在")

            if exist_eff and exist_eff.status == "RELEASED":
                # 如果已有发布的BOM，为该部件自动派生升版草稿
                next_v = f"V{float(exist_eff.version.replace('V', '')) + 1.0:.1f}" if exist_eff.version.startswith("V") else "V2.0"
                target_bom = BOMHeader(
                    bom_family_id=exist_eff.bom_family_id,
                    bom_code=f"BOM-{parent_mat.code}-{next_v}",
                    material_id=parent_mat.id,
                    item_revision_id=parent_mat.current_revision_id,
                    bom_type=current_bom.bom_type or "MBOM",
                    version=next_v,
                    status="DRAFT",
                    is_current_effective=False,
                    notes=f"配合整机 [{current_bom.bom_code}] 自动升版派生子装配 BOM",
                    created_by=current_user.name
                )
                db.add(target_bom)
                db.flush()
                # 克隆旧项
                for old_it in exist_eff.items:
                    if not old_it.is_deleted:
                        new_bi = BOMItem(
                            bom_id=target_bom.id,
                            child_material_id=old_it.child_material_id,
                            child_revision_id=old_it.child_revision_id,
                            quantity=old_it.quantity,
                            spare_qty=old_it.spare_qty,
                            unit=old_it.unit,
                            position_no=old_it.position_no,
                            process_notes=old_it.process_notes,
                            created_by=current_user.name
                        )
                        db.add(new_bi)
            else:
                # 全新为该部件创建初始草稿 BOM
                target_bom = BOMHeader(
                    bom_family_id=f"BOM-FAM-{parent_mat.code}",
                    bom_code=f"BOM-{parent_mat.code}-V1.0",
                    material_id=parent_mat.id,
                    item_revision_id=parent_mat.current_revision_id,
                    bom_type=current_bom.bom_type or "MBOM",
                    version="V1.0",
                    status="DRAFT",
                    is_current_effective=False,
                    notes=f"配合整机 [{current_bom.bom_code}] 自动创建子部件装配 BOM",
                    created_by=current_user.name
                )
                db.add(target_bom)
                db.flush()

    if target_bom.status == "RELEASED":
        raise PLMException(
            20005,
            f"目标父装配 [{target_bom.bom_code}] 处于已发布(RELEASED)锁定状态，禁止直接修改！请先对其进行升版。"
        )

    # 2. 检查循环依赖拦截 (自引用与间接祖先闭环)
    check_bom_circular_dependency(
        db,
        target_bom.material_id,
        [{"child_material_id": item_in.child_material_id}],
        exclude_bom_id=target_bom.id
    )

    # 3. 插入子项明细 (支持从物料继承易损件属性，或由表单显式指定)
    child_mat = db.query(Material).filter(Material.id == item_in.child_material_id).first()
    inferred_is_wear = bool(
        item_in.is_wear_part
        if item_in.is_wear_part is not None
        else (child_mat.is_wear_part if child_mat else False)
    )

    bi = BOMItem(
        bom_id=target_bom.id,
        child_material_id=item_in.child_material_id,
        child_revision_id=item_in.child_revision_id,
        source_bom_item_id=item_in.source_bom_item_id,
        item_category=item_in.item_category or "STANDARD",
        quantity=item_in.quantity,
        spare_qty=item_in.spare_qty or 0.0,
        unit=item_in.unit or "件",
        position_no=item_in.position_no,
        process_notes=item_in.process_notes,
        is_wear_part=inferred_is_wear,
        created_by=current_user.name
    )
    db.add(bi)
    target_bom.updated_by = current_user.name
    target_bom.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bi)

    return success_response(
        data={"item_id": bi.id, "target_bom_id": target_bom.id, "target_bom_code": target_bom.bom_code},
        msg="子项零部件已成功装配至指定父装配节点！"
    )


@router.put("/{bom_id}/items", summary="更新BOM子项装配信息 (支持修改用量、备件定额、位号、易损件与工艺说明)")
def update_bom_item(
    bom_id: int,
    item_in: BOMItemUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    current_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not current_bom:
        raise PLMException(20003, "指定的BOM单据不存在")

    if current_bom.status == "RELEASED":
        raise PLMException(20005, f"BOM [{current_bom.bom_code}] 已处于已发布锁定状态，禁止直接修改！请使用升版功能派生新版本。")

    if current_bom.status == "IN_REVIEW":
        raise PLMException(20005, f"BOM [{current_bom.bom_code}] 正在审批流会签中，结构已冻结，禁止修改！")

    target_parent_mid = item_in.parent_material_id or current_bom.material_id

    # 1. 查找目标父装配 BOM
    if target_parent_mid == current_bom.material_id:
        target_bom = current_bom
    else:
        target_bom = db.query(BOMHeader).filter(
            BOMHeader.material_id == target_parent_mid,
            BOMHeader.status == "DRAFT",
            BOMHeader.is_deleted == False
        ).first()

        if not target_bom:
            target_bom = db.query(BOMHeader).filter(
                BOMHeader.material_id == target_parent_mid,
                BOMHeader.is_deleted == False
            ).order_by(BOMHeader.id.desc()).first()

    if not target_bom:
        raise PLMException(20003, "未找到目标父装配BOM单据")

    if target_bom.status == "RELEASED":
        raise PLMException(20005, f"目标父装配 [{target_bom.bom_code}] 已处于已发布锁定状态，禁止直接修改！请先对其进行升版。")

    # 2. 定位子项记录
    bi = None
    if item_in.bom_item_id:
        bi = db.query(BOMItem).filter(
            BOMItem.id == item_in.bom_item_id,
            BOMItem.bom_id == target_bom.id,
            BOMItem.is_deleted == False
        ).first()

    if not bi:
        bi = db.query(BOMItem).filter(
            BOMItem.bom_id == target_bom.id,
            BOMItem.child_material_id == item_in.child_material_id,
            BOMItem.is_deleted == False
        ).first()

    if not bi:
        raise PLMException(20003, "未在目标装配中找到该子项零部件记录")

    # 3. 更新字段 (增量按需赋值，未传入字段保留已有值)
    if item_in.quantity is not None:
        bi.quantity = item_in.quantity
    if item_in.spare_qty is not None:
        bi.spare_qty = item_in.spare_qty
    if item_in.unit is not None:
        bi.unit = item_in.unit
    if item_in.position_no is not None:
        bi.position_no = item_in.position_no
    if item_in.process_notes is not None:
        bi.process_notes = item_in.process_notes
    if item_in.is_wear_part is not None:
        bi.is_wear_part = item_in.is_wear_part
    if item_in.is_substitute is not None:
        bi.is_substitute = item_in.is_substitute
    if item_in.substitute_group is not None:
        bi.substitute_group = item_in.substitute_group
    bi.updated_by = current_user.name
    bi.updated_at = datetime.utcnow()

    target_bom.updated_by = current_user.name
    target_bom.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bi)

    return success_response(
        data={"item_id": bi.id, "target_bom_id": target_bom.id, "target_bom_code": target_bom.bom_code},
        msg="子项装配信息已更新成功"
    )


@router.delete("/{bom_id}/items", summary="从指定父装配中移除子项零部件")
def remove_bom_item(
    bom_id: int,
    child_material_id: int = Query(..., description="子项物料ID"),
    parent_material_id: Optional[int] = Query(None, description="所属父装配物料ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    current_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not current_bom:
        raise PLMException(20003, "指定的BOM单据不存在")

    target_parent_mid = parent_material_id or current_bom.material_id

    # 如果是当前整机母件，直接操作当前单据；如果是下级部件，查找该部件的草稿BOM
    if target_parent_mid == current_bom.material_id:
        target_bom = current_bom
    else:
        target_bom = db.query(BOMHeader).filter(
            BOMHeader.material_id == target_parent_mid,
            BOMHeader.status == "DRAFT",
            BOMHeader.is_deleted == False
        ).first()

        if not target_bom:
            target_bom = db.query(BOMHeader).filter(
                BOMHeader.material_id == target_parent_mid,
                BOMHeader.is_deleted == False
            ).order_by(BOMHeader.id.desc()).first()

    if not target_bom:
        raise PLMException(20003, "未找到目标父装配BOM单据")

    if target_bom.status == "RELEASED":
        raise PLMException(20005, f"父装配 [{target_bom.bom_code}] 已处于已发布锁定状态，禁止移除零部件！请使用升版功能派生新版本。")

    del_count = db.query(BOMItem).filter(
        BOMItem.bom_id == target_bom.id,
        BOMItem.child_material_id == child_material_id,
        BOMItem.is_deleted == False
    ).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    target_bom.updated_by = current_user.name
    target_bom.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(target_bom)

    return success_response(data={"deleted": True, "count": del_count, "bom_id": target_bom.id}, msg="已成功从父装配中移除该零部件")



@router.post("/{bom_id}/revise", summary="对标 Teamcenter Revise: BOM升版派生新版本")
def revise_bom(
    bom_id: int,
    req: BOMReviseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    base_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not base_bom:
        raise PLMException(20003, "指定的基准BOM单据不存在")

    new_version = req.new_version.strip()
    mat = db.query(Material).filter(Material.id == base_bom.material_id).first()

    # 1. 唯一性约束校验: (material_id, version)
    exist = db.query(BOMHeader).filter(
        BOMHeader.material_id == base_bom.material_id,
        BOMHeader.version == new_version,
        BOMHeader.is_deleted == False
    ).first()
    if exist:
        raise PLMException(20004, f"版本 [{new_version}] 的 BOM 已存在，请勿重复创建")

    new_bom_code = f"BOM-{mat.code if mat else 'MAT'}-{new_version}"
    exist_c = db.query(BOMHeader).filter(BOMHeader.bom_code == new_bom_code, BOMHeader.is_deleted == False).first()
    if exist_c:
        new_bom_code = f"BOM-{mat.code if mat else 'MAT'}-{new_version}-{datetime.now().strftime('%M%S')}"

    # 2. 派生新版本BOM (继承家族键，初始状态 DRAFT)
    new_bom = BOMHeader(
        bom_family_id=base_bom.bom_family_id,
        bom_code=new_bom_code,
        material_id=base_bom.material_id,
        item_revision_id=req.item_revision_id or base_bom.item_revision_id,
        bom_type=base_bom.bom_type,
        version=new_version,
        status="DRAFT",
        is_current_effective=False,
        change_order_no=req.change_order_no or f"ECO-{datetime.now().strftime('%Y%m%d%H%M')}",
        notes=req.notes or f"基于版本 {base_bom.version} 升版派生",
        created_by=current_user.name
    )
    db.add(new_bom)
    db.flush()

    # 3. 完整克隆原 BOM 的所有装配明细行
    for item in base_bom.items:
        if not item.is_deleted:
            new_item = BOMItem(
                bom_id=new_bom.id,
                child_material_id=item.child_material_id,
                child_revision_id=item.child_revision_id,
                quantity=item.quantity,
                spare_qty=item.spare_qty or 0.0,
                unit=item.unit,
                position_no=item.position_no,
                process_notes=item.process_notes,
                is_substitute=item.is_substitute,
                substitute_group=item.substitute_group,
                created_by=current_user.name
            )
            db.add(new_item)

    db.commit()
    db.refresh(new_bom)

    return success_response(
        data=_serialize_bom(new_bom),
        msg=f"成功升版派生新版本 [{new_version}]！新版本当前处于草稿状态，可自由调整零部件后发布生效。"
    )


@router.post("/{bom_id}/release", summary="发布BOM版本 (生效锁定并切换为家族当前生效版本)")
def release_bom(
    bom_id: int,
    req: BOMReleaseRequest = BOMReleaseRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在")

    if bom.status == "RELEASED" and bom.is_current_effective:
        raise PLMException(20008, f"BOM [{bom.bom_code}] 已经是已发布生效状态，无需重复发布")

    # 1. 切换同家族其他版本为非当前生效
    db.query(BOMHeader).filter(
        BOMHeader.bom_family_id == bom.bom_family_id,
        BOMHeader.id != bom.id
    ).update({"is_current_effective": False})

    # 2. 锁定并激活当前版本
    bom.status = "RELEASED"
    bom.is_current_effective = True
    bom.effective_from = req.effective_from or datetime.utcnow()
    bom.effective_to = req.effective_to
    if req.change_order_no:
        bom.change_order_no = req.change_order_no
    bom.updated_by = current_user.name
    bom.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(bom)

    return success_response(
        data=_serialize_bom(bom),
        msg=f"BOM版本 [{bom.version}] 已成功发布生效！已自动设为当前家族唯一生效生产BOM。"
    )


@router.get("/compare/diff", summary="BOM版本差异对比 (BOM Diff: 对比两个版本间的零部件增删改)")
def compare_boms(
    base_bom_id: int = Query(..., description="基准版本BOM ID"),
    target_bom_id: int = Query(..., description="对比目标版本BOM ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    base_bom = db.query(BOMHeader).filter(BOMHeader.id == base_bom_id, BOMHeader.is_deleted == False).first()
    target_bom = db.query(BOMHeader).filter(BOMHeader.id == target_bom_id, BOMHeader.is_deleted == False).first()

    if not base_bom or not target_bom:
        raise PLMException(20003, "对比的BOM单据不存在")

    # 构建字典索引: child_material_id -> item
    base_map = {item.child_material_id: item for item in base_bom.items if not item.is_deleted}
    target_map = {item.child_material_id: item for item in target_bom.items if not item.is_deleted}

    all_mat_ids = set(base_map.keys()).union(set(target_map.keys()))
    diff_items: List[dict] = []

    for mid in all_mat_ids:
        b_item = base_map.get(mid)
        t_item = target_map.get(mid)
        mat = db.query(Material).filter(Material.id == mid).first()
        mat_code = mat.code if mat else f"MAT-{mid}"
        mat_name = mat.name if mat else "未知物料"

        if b_item and not t_item:
            # 被移除
            diff_items.append({
                "child_material_id": mid,
                "child_code": mat_code,
                "child_name": mat_name,
                "diff_type": "REMOVED",
                "old_quantity": b_item.quantity,
                "new_quantity": None,
                "old_position": b_item.position_no,
                "new_position": None,
                "old_revision": b_item.child_revision.revision if b_item.child_revision else None,
                "new_revision": None,
                "unit": b_item.unit or "件"
            })
        elif not b_item and t_item:
            # 新增项
            diff_items.append({
                "child_material_id": mid,
                "child_code": mat_code,
                "child_name": mat_name,
                "diff_type": "ADDED",
                "old_quantity": None,
                "new_quantity": t_item.quantity,
                "old_position": None,
                "new_position": t_item.position_no,
                "old_revision": None,
                "new_revision": t_item.child_revision.revision if t_item.child_revision else None,
                "unit": t_item.unit or "件"
            })
        else:
            # 两个版本均存在，比对数量或位号差异
            is_modified = (b_item.quantity != t_item.quantity) or (b_item.position_no != t_item.position_no)
            diff_items.append({
                "child_material_id": mid,
                "child_code": mat_code,
                "child_name": mat_name,
                "diff_type": "MODIFIED" if is_modified else "UNCHANGED",
                "old_quantity": b_item.quantity,
                "new_quantity": t_item.quantity,
                "old_position": b_item.position_no,
                "new_position": t_item.position_no,
                "old_revision": b_item.child_revision.revision if b_item.child_revision else None,
                "new_revision": t_item.child_revision.revision if t_item.child_revision else None,
                "unit": t_item.unit or "件"
            })

    return success_response(data={
        "base_bom_id": base_bom.id,
        "base_version": base_bom.version,
        "target_bom_id": target_bom.id,
        "target_version": target_bom.version,
        "diff_items": diff_items
    })


@router.delete("/{bom_id}", summary="软删除BOM单据")
def delete_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    bom.is_deleted = True
    bom.updated_by = current_user.name
    bom.updated_at = datetime.utcnow()
    for child in bom.items:
        child.is_deleted = True
        child.updated_by = current_user.name
        child.updated_at = datetime.utcnow()

    db.commit()
    return success_response(data={"deleted_id": bom_id}, msg="BOM单据已成功软删除")


@router.get("/{bom_id}/tree", summary="递归获取多级树形BOM (智能基于当前生效已发布版本级联展开)")
def get_bom_tree(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    root_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
    if not root_bom:
        raise PLMException(20003, "指定的BOM单据不存在或已被删除")

    def build_tree_node(
        material: Material,
        qty: float = 1.0,
        spare_qty: float = 0.0,
        pos: str = "",
        notes: str = "",
        child_rev: Optional[ItemRevision] = None,
        visited_path: Optional[set] = None,
        depth: int = 0,
        parent_material_id: Optional[int] = None,
        bom_item_id: Optional[int] = None,
        item_unit: Optional[str] = None,
        is_wear_part: bool = False
    ):
        if visited_path is None:
            visited_path = set()

        rev = child_rev or material.current_revision
        is_cycle = material.id in visited_path

        # 关联图文档检测 (doc_code == material.code)
        from app.services.document_service import DocumentService
        doc = db.query(Document).filter(
            Document.doc_code == material.code,
            Document.is_deleted == False
        ).first()
        doc_rev = doc.current_revision if doc else None
        drawing_info = {
            "doc_id": doc.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "revision": doc_rev.revision if doc_rev else "A",
            "preview_url": doc_rev.preview_url if doc_rev else None,
            "file_path": doc_rev.file_path if doc_rev else None,
            "is_previewable": bool(
                DocumentService.is_2d_preview_url(doc_rev.preview_url)
                or ((doc_rev.file_ext or "").lower() in DocumentService.PREVIEW_2D_EXTS)
            ) if doc_rev else False
        } if doc else None

        node = {
            "key": f"mat_{material.id}_{pos}_{depth}",
            "bom_item_id": bom_item_id,
            "material_id": material.id,
            "parent_material_id": parent_material_id,
            "code": material.code,
            "norm_code": material.norm_code,
            "name": material.name,
            "spec": rev.spec if rev else None,
            "category": material.category,
            "material_type": rev.material_type if rev else None,
            "unit": item_unit or material.unit or "件",
            "pressure_rating": rev.pressure_rating if rev else None,
            "revision": rev.revision if rev else "A",
            "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
            "quantity": qty,
            "spare_qty": spare_qty,
            "total_qty": round(qty + spare_qty, 3),
            "position_no": pos,
            "process_notes": (notes or "") + (" [循环引用已截断]" if is_cycle else ""),
            "is_wear_part": is_wear_part,
            "is_cycle": is_cycle,
            "has_drawing": drawing_info is not None,
            "drawing_info": drawing_info,
            "children": []
        }

        # 环路防御与最大递归深度截断 (防止 500 RecursionError)
        if is_cycle or depth >= 30:
            return node

        current_path = visited_path.copy()
        current_path.add(material.id)

        # 确定装配子项来源于哪张 BOM 单据：顶层必须严格采用当前请求的 root_bom (支持准确展示草稿与升版版本)
        if depth == 0:
            child_bom = root_bom
        else:
            # 优先匹配下级部件的草稿版本（支持整机协同编辑草稿部件）
            child_bom = db.query(BOMHeader).filter(
                BOMHeader.material_id == material.id,
                BOMHeader.status == "DRAFT",
                BOMHeader.is_deleted == False
            ).first()

            if not child_bom:
                child_bom = db.query(BOMHeader).filter(
                    BOMHeader.material_id == material.id,
                    BOMHeader.status == "RELEASED",
                    BOMHeader.is_current_effective == True,
                    BOMHeader.is_deleted == False
                ).first()

            if not child_bom:
                child_bom = db.query(BOMHeader).filter(
                    BOMHeader.material_id == material.id,
                    BOMHeader.is_deleted == False
                ).order_by(BOMHeader.id.desc()).first()

        if child_bom:
            for item in child_bom.items:
                if not item.is_deleted:
                    child_mat = db.query(Material).filter(
                        Material.id == item.child_material_id,
                        Material.is_deleted == False
                    ).first()
                    if child_mat:
                        node["children"].append(
                            build_tree_node(
                                child_mat,
                                item.quantity,
                                getattr(item, "spare_qty", 0.0) or 0.0,
                                item.position_no or "",
                                item.process_notes or "",
                                item.child_revision,
                                visited_path=current_path,
                                depth=depth + 1,
                                parent_material_id=material.id,
                                bom_item_id=item.id,
                                item_unit=item.unit,
                                is_wear_part=bool(item.is_wear_part)
                            )
                        )
        return node

    root_material = db.query(Material).filter(
        Material.id == root_bom.material_id,
        Material.is_deleted == False
    ).first()

    tree_data = {
        "bom_id": root_bom.id,
        "bom_family_id": root_bom.bom_family_id,
        "bom_code": root_bom.bom_code,
        "version": root_bom.version,
        "status": root_bom.status,
        "is_current_effective": root_bom.is_current_effective,
        "tree": build_tree_node(root_material, 1.0, 0.0, "0", "顶层整机", root_bom.item_revision) if root_material else None
    }
    return success_response(data=tree_data)


@router.get("/{bom_id}/aggregate", summary="多级卷积平铺汇总清单 (生产与采购总清单，支持备件方案一与图纸关联)")
def get_aggregated_bom(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    agg_data = BOMService.calculate_aggregated_bom(db, bom_id)
    return success_response(data=agg_data)


@router.post("/{bom_id}/submit-approval", summary="发起 BOM 会签审批流 (FLOW_PLM_BOM_RELEASE)")
def submit_bom_approval(
    bom_id: int,
    req: BOMApprovalRequest = BOMApprovalRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    result = BOMService.submit_for_approval(db, bom_id, current_user, req.notes)
    return success_response(data=result, msg="成功发起《PLM 工程 BOM 会签与发布审批流》")


@router.get("/{bom_id}/approval-status", summary="查询/同步 BOM 会签审批流状态")
def get_bom_approval_status(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    result = BOMService.sync_workflow_status(db, bom_id)
    return success_response(data=result)


@router.post("/{bom_id}/approve-flow", summary="会签审批节点推进 (PASS / REJECT)")
def approve_bom_flow(
    bom_id: int,
    action: str = Query(..., description="动作: PASS (同意推进) 或 REJECT (驳回草稿)"),
    comment: Optional[str] = Query(None, description="审查签署意见"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    result = BOMService.approve_node(db, bom_id, current_user, action, comment or "")
    return success_response(data=result, msg=result.get("msg", "审批操作成功"))


@router.post("/{bom_id}/derive-mbom", summary="从工程设计 EBOM 派生转化制造装配 MBOM")
def derive_mbom(
    bom_id: int,
    req: BOMDeriveMBOMRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    """
    对标西门子 Teamcenter：由设计 EBOM 一键派生转化生成制造装配 MBOM
    建立单据与行级来源双向追踪引用，初始为草稿状态，供工艺人员调整工位、添加辅料工装。
    """
    mbom = BOMService.derive_mbom_from_ebom(
        db=db,
        ebom_id=bom_id,
        current_user=current_user,
        new_version=req.new_version,
        notes=req.notes
    )
    return success_response(data=_serialize_bom(mbom), msg=f"成功由设计BOM派生制造BOM [{mbom.bom_code}]")


@router.get("/alignment/diff", summary="西门子 Multi-BOM Alignment: EBOM vs MBOM 结构全景对齐比对")
def get_bom_alignment_diff(
    ebom_id: int = Query(..., description="工程设计BOM (EBOM) ID"),
    mbom_id: int = Query(..., description="制造装配BOM (MBOM) ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    """
    西门子 Teamcenter 级多视图对齐比对：
    - 红灯 (MISSING_IN_MBOM): 设计已出图，制造BOM漏配未消耗（严重工艺漏料告警）
    - 黄灯 (QTY_MISMATCH): 用量不一致，工艺调整了消耗定额
    - 绿灯 (ALIGNED): 完全一致
    - 蓝灯 (MBOM_ONLY): 工艺辅料（螺纹胶、润滑脂、工装夹具等）
    """
    res = BOMService.get_ebom_mbom_alignment(db=db, ebom_id=ebom_id, mbom_id=mbom_id)
    return success_response(data=res)


@router.get("/{bom_id}/sbom-view", summary="SBOM 售后服务与备件清单专属视界")
def get_sbom_view(
    bom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    """
    提取整机多级结构中所有具备备件定额 (spare_qty > 0) 或易损密封件属性的零部件，供售后服务手册与备件采购参考。
    """
    res = BOMService.get_sbom_spare_parts_view(db=db, bom_id=bom_id)
    return success_response(data=res)


