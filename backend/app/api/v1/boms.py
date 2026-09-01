from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material
from app.models.user import User
from app.schemas.bom import (
    BOMHeaderCreate,
    BOMHeaderOut,
    BOMHeaderUpdate,
    BOMReleaseRequest,
    BOMReviseRequest,
)

router = APIRouter(prefix="/boms", tags=["多级BOM与家族谱系(PLM)"])


def _serialize_bom(bom: BOMHeader) -> dict:
    return BOMHeaderOut.model_validate(bom).model_dump()


@router.get("", summary="获取BOM单据列表 (支持家族谱系、生效状态与类型筛选)")
def list_boms(
    material_id: Optional[int] = None,
    bom_family_id: Optional[str] = None,
    bom_type: Optional[str] = None,
    status: Optional[str] = None,
    is_current_effective: Optional[bool] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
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

    # 1. 唯一性校验: (material_id, version)
    exist_version = db.query(BOMHeader).filter(
        BOMHeader.material_id == item_in.material_id,
        BOMHeader.version == version_clean,
        BOMHeader.is_deleted == False
    ).first()
    if exist_version:
        raise PLMException(20004, f"母件 [{mat.code}] 已存在版本 [{version_clean}] 的 BOM 单据，请勿重复创建")

    # 2. 自动生成家族标识与BOM单号
    family_id = item_in.bom_family_id or f"BOM-FAM-{mat.code}"
    bom_code = item_in.bom_code or f"BOM-{mat.code}-{version_clean}"

    exist_code = db.query(BOMHeader).filter(
        BOMHeader.bom_code == bom_code,
        BOMHeader.is_deleted == False
    ).first()
    if exist_code:
        bom_code = f"BOM-{mat.code}-{version_clean}-{datetime.now().strftime('%M%S')}"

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

    # 更新明细行
    if item_in.items is not None:
        # 循环引用拦截校验 (排查自引用与多级祖先循环)
        check_bom_circular_dependency(db, bom.material_id, item_in.items, exclude_bom_id=bom.id)

        # 删除旧子项
        db.query(BOMItem).filter(BOMItem.bom_id == bom.id).delete()
        # 重新插入
        for child in item_in.items:
            bi = BOMItem(
                bom_id=bom.id,
                child_material_id=child.child_material_id,
                child_revision_id=child.child_revision_id,
                quantity=child.quantity,
                unit=child.unit or "件",
                position_no=child.position_no,
                process_notes=child.process_notes,
                is_substitute=child.is_substitute or False,
                substitute_group=child.substitute_group,
                created_by=current_user.name
            )
            db.add(bi)

    bom.updated_by = current_user.name
    bom.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(bom)

    return success_response(data=_serialize_bom(bom), msg="BOM结构与明细更新成功")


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
        pos: str = "",
        notes: str = "",
        child_rev: Optional[ItemRevision] = None,
        visited_path: Optional[set] = None,
        depth: int = 0
    ):
        if visited_path is None:
            visited_path = set()

        rev = child_rev or material.current_revision
        is_cycle = material.id in visited_path
        node = {
            "key": f"mat_{material.id}_{pos}_{depth}",
            "material_id": material.id,
            "code": material.code,
            "name": material.name,
            "spec": rev.spec if rev else None,
            "category": material.category,
            "material_type": rev.material_type if rev else None,
            "unit": material.unit,
            "pressure_rating": rev.pressure_rating if rev else None,
            "revision": rev.revision if rev else "A",
            "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
            "quantity": qty,
            "position_no": pos,
            "process_notes": (notes or "") + (" [循环引用已截断]" if is_cycle else ""),
            "is_cycle": is_cycle,
            "children": []
        }

        # 环路防御与最大递归深度截断 (防止 500 RecursionError)
        if is_cycle or depth >= 30:
            return node

        current_path = visited_path.copy()
        current_path.add(material.id)

        # 智能查找子物料当前生效的已发布 BOM（优先 RELEASED + is_current_effective）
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
                                item.position_no or "",
                                item.process_notes or "",
                                item.child_revision,
                                visited_path=current_path,
                                depth=depth + 1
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
        "tree": build_tree_node(root_material, 1.0, "0", "顶层整机", root_bom.item_revision) if root_material else None
    }
    return success_response(data=tree_data)
