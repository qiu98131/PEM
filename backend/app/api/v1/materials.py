from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.bom import BOMHeader, BOMItem
from app.models.material import ItemRevision, Material, MaterialCategory
from app.models.partner import StorageLocation, Warehouse
from app.models.user import User
from app.schemas.material import (
    ItemRevisionOut,
    MaterialCodeValidateRequest,
    MaterialCreate,
    MaterialPlanningParamsUpdate,
    MaterialReleaseRequest,
    MaterialReviseRequest,
    MaterialUpdate,
    StandardCodeFormatRequest,
)
from app.services.material_coding_service import (
    check_code_unique,
    format_standard_part_code,
    generate_next_purchased_code,
    get_registered_part_families,
    get_registered_standard_suffixes,
    normalize_code,
    to_half_width,
    validate_item_code,
)
from app.services.stock_movement_service import stock_movement_service

router = APIRouter(prefix="/materials", tags=["物料主数据与版本链(PLM)"])


def _serialize_material(mat: Material) -> dict:
    """辅助序列化 Material 对象及其当前生效 Revision 属性"""
    rev = mat.current_revision
    doc = rev.document if rev else None
    doc_rev = rev.doc_revision if rev else None

    # 优先使用受控 Document 属性
    resolved_drawing_no = doc.doc_code if doc else (rev.drawing_no if rev else None)
    resolved_drawing_url = (doc_rev.file_path if doc_rev else (doc.current_revision.file_path if doc and doc.current_revision else None)) if doc else (rev.drawing_url if rev else None)

    return {
        "id": mat.id,
        "code": mat.code,
        "norm_code": mat.norm_code or normalize_code(mat.code),
        "sort_code": mat.sort_code if mat.sort_code is not None else 100,
        "name": mat.name,
        "category": mat.category,
        "unit": mat.unit,
        "status": mat.status,
        "notes": mat.notes,
        "current_revision_id": mat.current_revision_id,
        "current_revision": ItemRevisionOut.model_validate(rev).model_dump() if rev else None,
        "document_id": rev.document_id if rev else None,
        "doc_revision_id": rev.doc_revision_id if rev else None,
        "document": {
            "id": doc.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "doc_type": doc.doc_type,
            "security_level": doc.security_level,
            "file_path": resolved_drawing_url
        } if doc else None,
        # 兼容性扁平工程字段
        "spec": rev.spec if rev else None,
        "material_type": rev.material_type if rev else None,
        "pressure_rating": rev.pressure_rating if rev else None,
        "drawing_no": resolved_drawing_no,
        "drawing_url": resolved_drawing_url,
        "cost_price": rev.cost_price if rev else 0.0,
        "standard_cost": rev.cost_price if rev else 0.0,
        "safety_stock": rev.safety_stock if rev else 0.0,
        "stock_qty": rev.stock_qty if rev else 0.0,
        "weight": rev.weight if rev else None,
        "revision": rev.revision if rev else "A",
        "version": rev.revision if rev else "A",
        "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
        "is_wear_part": rev.is_wear_part if rev else False,
        "rated_lifespan_hours": rev.rated_lifespan_hours if rev else 0.0,
        "failure_mode": rev.failure_mode if rev else None,
        "maintenance_guide": rev.maintenance_guide if rev else None,
        # ERP 三期计划参数
        "purch_lead_time_days": rev.purch_lead_time_days if rev else 7,
        "prod_lead_time_days": rev.prod_lead_time_days if rev else 3,
        "moq": rev.moq if rev else 1.0,
        "lot_increment": rev.lot_increment if rev else 1.0,
        "loss_rate": rev.loss_rate if rev else 0.0,
        "is_common": rev.is_common if rev else False,
        "created_at": mat.created_at,
        "updated_at": mat.updated_at,
        "created_by": mat.created_by,
        "updated_by": mat.updated_by,
        "is_deleted": mat.is_deleted,
    }


@router.get("/part-families", summary="获取已登记的常用独立部件族字典 (规则 4.1(5))")
def list_part_families(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    families = get_registered_part_families(db)
    return success_response(data=families)


@router.get("/generate-purchased-code", summary="自动生成下一个外购件5位流水号 (规则 4.2(3))")
def get_next_purchased_code(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:create"))
):
    next_code = generate_next_purchased_code(db)
    return success_response(data={"code": next_code, "category": "WG"})


@router.get("/standard-suffixes", summary="获取已登记的标准件受控性能等级与材质后缀字典 (规则 4.3(3))")
def list_standard_suffixes(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    suffixes = sorted(get_registered_standard_suffixes(db))
    return success_response(data=suffixes)


@router.post("/format-standard-code", summary="生成标准件规范三段式编码 (规则 4.3)")
def format_standard_code(
    req: StandardCodeFormatRequest,
    current_user: User = Depends(require_permission("plm:item:create"))
):
    formatted = format_standard_part_code(req.standard_no, req.spec, req.grade_or_material)
    return success_response(data={"code": formatted, "category": "BZ"})


@router.post("/validate-code", summary="拟定物料编码即时校验与查重 (规则 6(1))")
def validate_code(
    req: MaterialCodeValidateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    # 1. 结构规则校验
    is_valid, msg, meta = validate_item_code(db, req.code, req.category)
    if not is_valid:
        return success_response(data={
            "is_valid": False,
            "msg": msg,
            "norm_code": meta.get("norm_code", ""),
            "meta": meta
        })

    # 2. 全局唯一性校验
    is_unique, uniq_msg = check_code_unique(db, req.code, req.item_id)
    if not is_unique:
        return success_response(data={
            "is_valid": False,
            "msg": uniq_msg,
            "norm_code": meta.get("norm_code", ""),
            "meta": meta
        })

    return success_response(data={
        "is_valid": True,
        "msg": "编码格式规范且系统全局唯一！",
        "norm_code": meta.get("norm_code", ""),
        "meta": meta
    })


@router.get("", summary="分页获取物料主数据列表 (支持sort_code排序与规范化编码检索)")
def list_materials(
    category: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=1000, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    query = db.query(Material).filter(Material.is_deleted == False)

    # 兼容历史分类映射
    if category:
        cat_upper = category.upper()
        if cat_upper in [MaterialCategory.CP.value, "PRODUCT"]:
            query = query.filter(or_(Material.category == MaterialCategory.CP.value, Material.category == "PRODUCT"))
        elif cat_upper in [MaterialCategory.LJ.value, "SELF_MADE", "OUTSOURCED"]:
            query = query.filter(or_(Material.category == MaterialCategory.LJ.value, Material.category == "SELF_MADE", Material.category == "OUTSOURCED"))
        elif cat_upper in [MaterialCategory.WG.value, "PURCHASED"]:
            query = query.filter(or_(Material.category == MaterialCategory.WG.value, Material.category == "PURCHASED"))
        elif cat_upper in [MaterialCategory.BJ.value, MaterialCategory.BZ.value]:
            query = query.filter(Material.category == cat_upper)
        else:
            query = query.filter(Material.category == category)

    if keyword:
        kw = f"%{keyword.strip()}%"
        kw_norm = f"%{normalize_code(keyword.strip())}%"
        # 图号、规格型号存在物料版本行 (ItemRevision) 中，不在 Material 主档上，
        # 搜图号必须用子查询覆盖，否则物料页搜图号永远返回 0 条。
        rev_sub = select(ItemRevision.item_id).where(
            ItemRevision.is_deleted == False,
            or_(ItemRevision.drawing_no.ilike(kw), ItemRevision.spec.ilike(kw)),
        )
        query = query.filter(
            or_(
                Material.code.ilike(kw),
                Material.norm_code.ilike(kw_norm),
                Material.name.ilike(kw),
                Material.id.in_(rev_sub),
            )
        )

    total = query.count()
    # 规则 6(5)：sort_code 升序，code 升序为稳定次键
    items = query.order_by(Material.sort_code.asc(), Material.code.asc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [_serialize_material(item) for item in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.post("", summary="创建物料主数据 (自动初始化首版 Revision A)")
def create_material(
    item_in: MaterialCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:create"))
):
    raw_code = item_in.code.strip()
    # 强制全角转半角、乘号统一归一化为大写X、去除所有无意义空格并转大写，杜绝全角字符与特殊乘号入库
    code_clean = to_half_width(raw_code).strip().upper().replace("×", "X")
    category_clean = item_in.category or MaterialCategory.LJ.value

    # 1. 业务格式合规性检查 (第四次送审稿)
    is_valid, val_msg, meta = validate_item_code(db, code_clean, category_clean)
    if not is_valid:
        raise PLMException(20010, val_msg)

    # 2. 全局唯一性校验 (含软删除和停用记录)
    is_unique, uniq_msg = check_code_unique(db, code_clean)
    if not is_unique:
        raise PLMException(20001, uniq_msg)

    norm = meta.get("norm_code") or normalize_code(code_clean)

    # 规则 6(5)：排序码推荐映射（CP:10, BJ:20, LJ:30, BZ:40, WG:50）
    category_sort_defaults = {
        MaterialCategory.CP.value: 10, "PRODUCT": 10,
        MaterialCategory.BJ.value: 20, "ASSEMBLY": 20,
        MaterialCategory.LJ.value: 30, "SELF_MADE": 30, "OUTSOURCED": 30,
        MaterialCategory.BZ.value: 40, "STANDARD": 40,
        MaterialCategory.WG.value: 50, "PURCHASED": 50,
    }
    assigned_sort_code = item_in.sort_code
    if assigned_sort_code is None or assigned_sort_code == 100:
        assigned_sort_code = category_sort_defaults.get(category_clean, 100)

    # 3. 创建物料对象主档 (Item Master)
    mat = Material(
        code=code_clean,
        norm_code=norm,
        sort_code=assigned_sort_code,
        name=item_in.name.strip(),
        category=category_clean,
        unit=item_in.unit or "件",
        status=item_in.status if item_in.status is not None else 1,
        notes=item_in.notes,
        created_by=current_user.name
    )
    db.add(mat)
    db.flush()

    # 4. 自动生成首版工程设计版本 (Item Revision A)
    initial_rev_code = item_in.revision or "A"
    initial_state = item_in.lifecycle_state or "DRAFT"
    init_stock = float(item_in.stock_qty or 0.0)
    rev = ItemRevision(
        item_id=mat.id,
        revision=initial_rev_code,
        lifecycle_state=initial_state,
        spec=item_in.spec,
        material_type=item_in.material_type,
        pressure_rating=item_in.pressure_rating,
        drawing_no=item_in.drawing_no,
        drawing_url=item_in.drawing_url,
        document_id=item_in.document_id,
        doc_revision_id=item_in.doc_revision_id,
        cost_price=item_in.cost_price or 0.0,
        safety_stock=item_in.safety_stock or 0.0,
        stock_qty=0.0,
        weight=item_in.weight,
        change_order_no=item_in.change_order_no,
        effective_date=item_in.effective_date or (datetime.utcnow() if initial_state == "RELEASED" else None),
        notes="首发初始版本",
        is_current=True,
        is_wear_part=bool(item_in.is_wear_part),
        rated_lifespan_hours=float(item_in.rated_lifespan_hours or 0.0),
        failure_mode=item_in.failure_mode,
        maintenance_guide=item_in.maintenance_guide,
        created_by=current_user.name
    )
    db.add(rev)
    db.flush()

    mat.current_revision_id = rev.id
    db.flush()

    # 如果录入了期初库存，按方式B规则精准映射到对应仓库并过账初始库存移动凭证
    if init_stock > 0:
        cat = (mat.category or "WG").upper()
        if cat == "CP":
            wh_name = "成品库"
            loc_code = "CW-CP01-01"
        elif cat in ["LJ", "BJ", "WX"]:
            wh_name = "零件库"
            loc_code = "CW-A01-01"
        else:
            wh_name = "配套库"
            loc_code = "CW-PT01-01"

        wh_obj = db.query(Warehouse).filter(Warehouse.warehouse_name == wh_name, Warehouse.is_deleted == False).first()
        loc_obj = (
            db.query(StorageLocation).filter(StorageLocation.location_code == loc_code, StorageLocation.is_deleted == False).first()
            if wh_obj
            else None
        )

        stock_movement_service.record_movement_transaction(
            db=db,
            material_id=mat.id,
            movement_type="INITIAL_STOCK",
            quantity=init_stock,
            unit=mat.unit or "件",
            source_doc_type="INITIAL_STOCK",
            source_doc_no="INIT",
            warehouse_location=f"{wh_name}/{loc_code}",
            warehouse_id=wh_obj.id if wh_obj else None,
            storage_location_id=loc_obj.id if loc_obj else None,
            operator=current_user,
            notes="创建物料时录入的期初建账库存",
            commit=False
        )

    db.commit()
    db.refresh(mat)

    return success_response(data=_serialize_material(mat), msg="物料主档及初始工程版本创建成功")


class BatchPlanningParamsRequest(BaseModel):
    material_ids: Optional[List[int]] = None
    category: Optional[str] = None
    purch_lead_time_days: Optional[int] = None
    prod_lead_time_days: Optional[int] = None
    moq: Optional[float] = None
    lot_increment: Optional[float] = None
    loss_rate: Optional[float] = None
    is_common: Optional[bool] = None


@router.get("/planning-readiness", summary="物料计划参数齐套度看板 (三期 Gate-M1 80%齐套率核心度量)")
def get_planning_readiness_dashboard(
    category: Optional[str] = Query(None, description="按物料分类过滤: CP, BJ, LJ, WG, BZ, LS"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    query = db.query(Material).filter(Material.is_deleted == False)
    if category:
        query = query.filter(Material.category == category.upper())

    materials = query.all()
    total_materials = len(materials)

    category_names = {
        "CP": "成品 (整机/成台)",
        "BJ": "部件 (总成族)",
        "LJ": "自制件 (图样零件)",
        "WG": "外购件 (标准外购)",
        "BZ": "标准件 (国标/行标)",
        "LS": "临时非标件 (非标专用)",
    }

    # 按分类聚合
    category_map = {}
    for cat_code, cat_name in category_names.items():
        category_map[cat_code] = {
            "category": cat_code,
            "category_name": cat_name,
            "total_count": 0,
            "ready_count": 0,
            "readiness_rate": 100.0
        }

    ready_materials = 0
    blocked_items = []

    for m in materials:
        cat = m.category if m.category in category_map else "LJ"
        if cat not in category_map:
            category_map[cat] = {
                "category": cat,
                "category_name": f"分类 ({cat})",
                "total_count": 0,
                "ready_count": 0,
                "readiness_rate": 100.0
            }

        category_map[cat]["total_count"] += 1
        rev = m.current_revision

        missing_reasons = []
        if not rev:
            missing_reasons.append("缺失工程版本(Revision)")
        else:
            if rev.purch_lead_time_days is None or rev.purch_lead_time_days < 0:
                missing_reasons.append("采购提前期缺失或非法")
            if rev.prod_lead_time_days is None or rev.prod_lead_time_days < 0:
                missing_reasons.append("制造提前期缺失或非法")
            if rev.moq is None or rev.moq <= 0:
                missing_reasons.append("最小起订量(MOQ)缺失或非法")
            if rev.lot_increment is None or rev.lot_increment <= 0:
                missing_reasons.append("批量增量缺失或非法")
            if rev.loss_rate is None or rev.loss_rate < 0 or rev.loss_rate >= 1:
                missing_reasons.append("工废损耗率缺失或超出0~1区间")

        if len(missing_reasons) == 0:
            ready_materials += 1
            category_map[cat]["ready_count"] += 1
        else:
            if len(blocked_items) < 100:  # 限制前100条输出
                blocked_items.append({
                    "material_id": m.id,
                    "material_code": m.code,
                    "material_name": m.name,
                    "category": m.category,
                    "revision": rev.revision if rev else "无",
                    "missing_params": missing_reasons
                })

    for cat_data in category_map.values():
        if cat_data["total_count"] > 0:
            cat_data["readiness_rate"] = round(cat_data["ready_count"] / cat_data["total_count"] * 100.0, 2)
        else:
            cat_data["readiness_rate"] = 100.0

    overall_rate = round(ready_materials / total_materials * 100.0, 2) if total_materials > 0 else 100.0

    return success_response(data={
        "total_materials": total_materials,
        "ready_materials": ready_materials,
        "overall_readiness_rate": overall_rate,
        "target_rate": 80.0,
        "is_gate_m1_ready": overall_rate >= 80.0,
        "category_stats": list(category_map.values()),
        "blocked_items": blocked_items
    })


@router.post("/batch-planning-params", summary="批量初始化或维护物料计划参数")
def batch_update_planning_params(
    req: BatchPlanningParamsRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    query = db.query(Material).filter(Material.is_deleted == False)
    if req.material_ids:
        query = query.filter(Material.id.in_(req.material_ids))
    elif req.category:
        query = query.filter(Material.category == req.category.upper())
    else:
        raise PLMException(20001, "必须指定 material_ids 列表或 category 分类以进行批量设置")

    materials = query.all()
    updated_count = 0
    now = datetime.utcnow()

    for m in materials:
        rev = m.current_revision
        if not rev:
            continue
        if req.purch_lead_time_days is not None:
            rev.purch_lead_time_days = req.purch_lead_time_days
        if req.prod_lead_time_days is not None:
            rev.prod_lead_time_days = req.prod_lead_time_days
        if req.moq is not None:
            rev.moq = req.moq
        if req.lot_increment is not None:
            rev.lot_increment = req.lot_increment
        if req.loss_rate is not None:
            rev.loss_rate = req.loss_rate
        if req.is_common is not None:
            rev.is_common = req.is_common
        rev.updated_by = current_user.name
        rev.updated_at = now
        m.updated_by = current_user.name
        m.updated_at = now
        updated_count += 1

    db.commit()
    return success_response(
        data={"updated_count": updated_count},
        msg=f"已成功批量更新 {updated_count} 个物料的计划参数"
    )


@router.put("/{material_id}/planning-params", summary="单个物料计划参数维护 (提前期/MOQ/批量增量/损耗率/通用性)")
def update_single_material_planning_params(
    material_id: int,
    params_in: MaterialPlanningParamsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    rev = mat.current_revision
    if not rev:
        raise PLMException(20003, "该物料未建立任何工程版本，无法维护计划参数")

    if params_in.purch_lead_time_days is not None:
        if params_in.purch_lead_time_days < 0:
            raise ERPBusinessError(ERPErrorCode.PLANNING_PARAMS_MISSING, "采购提前期必须 >= 0 天")
        rev.purch_lead_time_days = params_in.purch_lead_time_days

    if params_in.prod_lead_time_days is not None:
        if params_in.prod_lead_time_days < 0:
            raise ERPBusinessError(ERPErrorCode.PLANNING_PARAMS_MISSING, "制造提前期必须 >= 0 天")
        rev.prod_lead_time_days = params_in.prod_lead_time_days

    if params_in.moq is not None:
        if params_in.moq <= 0:
            raise ERPBusinessError(ERPErrorCode.PLANNING_PARAMS_MISSING, "最小起订量(MOQ)必须 > 0")
        rev.moq = params_in.moq

    if params_in.lot_increment is not None:
        if params_in.lot_increment <= 0:
            raise ERPBusinessError(ERPErrorCode.PLANNING_PARAMS_MISSING, "批量增量倍数必须 > 0")
        rev.lot_increment = params_in.lot_increment

    if params_in.loss_rate is not None:
        if not (0.0 <= params_in.loss_rate < 1.0):
            raise ERPBusinessError(ERPErrorCode.PLANNING_PARAMS_MISSING, "工废损耗率必须在 0.0 到 1.0 之间")
        rev.loss_rate = params_in.loss_rate

    if params_in.is_common is not None:
        rev.is_common = params_in.is_common

    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(data=_serialize_material(mat), msg="物料计划参数已更新")


@router.get("/{material_id}", summary="获取指定物料详情 (含当前工程版本与版本列表)")
def get_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    data = _serialize_material(mat)
    revisions = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).order_by(ItemRevision.id.desc()).all()
    data["revisions"] = [ItemRevisionOut.model_validate(r).model_dump() for r in revisions]

    return success_response(data=data)


@router.get("/{material_id}/revisions", summary="获取物料全生命周期版本链列表")
def list_material_revisions(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    revisions = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).order_by(ItemRevision.id.desc()).all()

    return success_response(data=[ItemRevisionOut.model_validate(r).model_dump() for r in revisions])


@router.get("/{material_id}/where-used", summary="零部件多层使用清单反查 (Where-Used共用件影响分析，规则 4.4(3))")
def get_material_where_used(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    # 查询所有引用当前物料作为子项的有效 BOM 项
    bom_items = db.query(BOMItem).join(
        BOMHeader, BOMItem.bom_id == BOMHeader.id
    ).join(
        Material, BOMHeader.material_id == Material.id
    ).filter(
        BOMItem.child_material_id == material_id,
        BOMItem.is_deleted == False,
        BOMHeader.is_deleted == False
    ).all()

    results: List[dict] = []
    for bi in bom_items:
        parent_hdr = bi.bom
        parent_mat = parent_hdr.material if parent_hdr else None
        if not parent_mat:
            continue

        results.append({
            "bom_id": parent_hdr.id,
            "bom_code": parent_hdr.bom_code,
            "bom_family_id": parent_hdr.bom_family_id,
            "parent_material_id": parent_mat.id,
            "parent_code": parent_mat.code,
            "parent_name": parent_mat.name,
            "parent_category": parent_mat.category,
            "parent_revision": parent_hdr.version,
            "position_no": bi.position_no,
            "quantity": float(bi.quantity or 1.0),
            "spare_qty": float(bi.spare_qty or 0.0),
            "unit": bi.unit or parent_mat.unit or "件",
            "process_notes": bi.process_notes,
            "is_substitute": bi.is_substitute,
        })

    return success_response(data={
        "material_id": mat.id,
        "material_code": mat.code,
        "material_name": mat.name,
        "usages": results,
        "total_usages": len(results)
    })


@router.put("/{material_id}", summary="更新物料主数据 (若当前版本已发布则锁定工程字段)")
def update_material(
    material_id: int,
    item_in: MaterialUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    # 1. 更新主档身份属性
    if item_in.name is not None:
        mat.name = item_in.name.strip()
    if item_in.category is not None:
        mat.category = item_in.category
    if item_in.unit is not None:
        mat.unit = item_in.unit
    if item_in.status is not None:
        mat.status = item_in.status
    if item_in.sort_code is not None:
        mat.sort_code = item_in.sort_code
    if item_in.notes is not None:
        mat.notes = item_in.notes

    rev = mat.current_revision

    # 对标 SAP 约束：拦截直接向主档篡改库存
    if item_in.stock_qty is not None and rev and abs(float(item_in.stock_qty) - float(rev.stock_qty or 0.0)) > 1e-4:
        raise PLMException(
            30002,
            "对标 SAP 规范：物料当前库存为收发存凭证派生属性，禁止直接编辑！请通过【出入库移动凭证】过账维护。"
        )

    # 2. 检查工程属性更新
    engineering_fields_changed = any([
        item_in.spec is not None,
        item_in.material_type is not None,
        item_in.pressure_rating is not None,
        item_in.drawing_no is not None,
        item_in.drawing_url is not None,
        item_in.cost_price is not None,
        item_in.safety_stock is not None,
        item_in.weight is not None,
        item_in.change_order_no is not None,
        item_in.is_wear_part is not None,
        item_in.rated_lifespan_hours is not None,
        item_in.failure_mode is not None,
        item_in.maintenance_guide is not None,
    ])

    if engineering_fields_changed or item_in.document_id is not None or item_in.doc_revision_id is not None:
        if not rev:
            rev = ItemRevision(
                item_id=mat.id,
                revision="A",
                lifecycle_state="DRAFT",
                is_current=True,
                created_by=current_user.name
            )
            db.add(rev)
            db.flush()
            db.query(ItemRevision).filter(
                ItemRevision.item_id == mat.id,
                ItemRevision.id != rev.id
            ).update({"is_current": False})
            mat.current_revision_id = rev.id

        # Teamcenter 规则：已发布锁定
        if rev.lifecycle_state == "RELEASED":
            raise PLMException(
                20005,
                f"当前版本 [Rev {rev.revision}] 已发布锁定，禁止原地修改！请使用'改版 (Revise)'派生新版本。"
            )

        if item_in.spec is not None:
            rev.spec = item_in.spec
        if item_in.material_type is not None:
            rev.material_type = item_in.material_type
        if item_in.pressure_rating is not None:
            rev.pressure_rating = item_in.pressure_rating
        if item_in.drawing_no is not None:
            rev.drawing_no = item_in.drawing_no
        if item_in.drawing_url is not None:
            rev.drawing_url = item_in.drawing_url
        if item_in.document_id is not None:
            rev.document_id = item_in.document_id
        if item_in.doc_revision_id is not None:
            rev.doc_revision_id = item_in.doc_revision_id
        if item_in.cost_price is not None:
            rev.cost_price = item_in.cost_price
        if item_in.safety_stock is not None:
            rev.safety_stock = item_in.safety_stock
        if item_in.weight is not None:
            rev.weight = item_in.weight
        if item_in.change_order_no is not None:
            rev.change_order_no = item_in.change_order_no
        if item_in.is_wear_part is not None:
            rev.is_wear_part = item_in.is_wear_part
        if item_in.rated_lifespan_hours is not None:
            rev.rated_lifespan_hours = item_in.rated_lifespan_hours
        if item_in.failure_mode is not None:
            rev.failure_mode = item_in.failure_mode
        if item_in.maintenance_guide is not None:
            rev.maintenance_guide = item_in.maintenance_guide
        rev.updated_by = current_user.name
        rev.updated_at = datetime.utcnow()

    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(data=_serialize_material(mat), msg="物料数据更新成功")


@router.post("/{material_id}/revise", summary="对标 Teamcenter Revise: 物料改版派生新版本")
def revise_material(
    material_id: int,
    req: MaterialReviseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    new_rev_code = req.new_revision.strip()

    # 检查版本号唯一性
    exist_rev = db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.revision == new_rev_code,
        ItemRevision.is_deleted == False
    ).first()
    if exist_rev:
        raise PLMException(20006, f"版本 [{new_rev_code}] 已存在，请勿重复创建相同版本号")

    base_rev = mat.current_revision

    # 基于基准版本派生新版本 (图纸代号不携带版次号)
    new_rev = ItemRevision(
        item_id=mat.id,
        revision=new_rev_code,
        lifecycle_state="DRAFT",
        spec=req.spec if req.spec is not None else (base_rev.spec if base_rev else None),
        material_type=req.material_type if req.material_type is not None else (base_rev.material_type if base_rev else None),
        pressure_rating=req.pressure_rating if req.pressure_rating is not None else (base_rev.pressure_rating if base_rev else None),
        drawing_no=req.drawing_no if req.drawing_no is not None else (base_rev.drawing_no if base_rev else None),
        drawing_url=req.drawing_url if req.drawing_url is not None else (base_rev.drawing_url if base_rev else None),
        document_id=req.document_id if req.document_id is not None else (base_rev.document_id if base_rev else None),
        doc_revision_id=req.doc_revision_id if req.doc_revision_id is not None else (base_rev.doc_revision_id if base_rev else None),
        cost_price=req.cost_price if req.cost_price is not None else (base_rev.cost_price if base_rev else 0.0),
        safety_stock=base_rev.safety_stock if base_rev else 0.0,
        stock_qty=base_rev.stock_qty if base_rev else 0.0,
        weight=base_rev.weight if base_rev else None,
        change_order_no=req.change_order_no or (f"ECO-{datetime.now().strftime('%Y%m%d%H%M')}"),
        notes=req.notes or f"基于版本 {base_rev.revision if base_rev else 'A'} 改版派生",
        is_current=True,
        created_by=current_user.name
    )
    db.add(new_rev)
    db.flush()

    db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.id != new_rev.id
    ).update({"is_current": False})

    mat.current_revision_id = new_rev.id
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(
        data=_serialize_material(mat),
        msg=f"成功派生新版本 [Rev {new_rev_code}]！新版本当前处于草稿状态，编辑完成后可发布生效。"
    )


@router.post("/{material_id}/revisions/{rev_id}/release", summary="发布物料版本 (冻结锁定为生效版本)")
def release_material_revision(
    material_id: int,
    rev_id: int,
    req: MaterialReleaseRequest = MaterialReleaseRequest(),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:edit"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    rev = db.query(ItemRevision).filter(
        ItemRevision.id == rev_id,
        ItemRevision.item_id == material_id,
        ItemRevision.is_deleted == False
    ).first()
    if not rev:
        raise PLMException(20007, "指定的物料版本未找到")

    if rev.lifecycle_state == "RELEASED":
        raise PLMException(20008, f"版本 [Rev {rev.revision}] 已经是已发布状态，无需重复发布")

    rev.lifecycle_state = "RELEASED"
    rev.effective_date = req.effective_date or datetime.utcnow()
    if req.change_order_no:
        rev.change_order_no = req.change_order_no
    rev.is_current = True
    rev.updated_by = current_user.name
    rev.updated_at = datetime.utcnow()

    db.query(ItemRevision).filter(
        ItemRevision.item_id == material_id,
        ItemRevision.id != rev.id
    ).update({"is_current": False})

    mat.current_revision_id = rev.id
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(mat)

    return success_response(
        data=_serialize_material(mat),
        msg=f"版本 [Rev {rev.revision}] 已成功发布生效并已锁定！"
    )


@router.delete("/{material_id}", summary="软删除物料主数据及其全部版本")
def delete_material(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:item:delete"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到或已被删除")

    mat.is_deleted = True
    mat.updated_by = current_user.name
    mat.updated_at = datetime.utcnow()

    db.query(ItemRevision).filter(ItemRevision.item_id == material_id).update({
        "is_deleted": True,
        "updated_by": current_user.name,
        "updated_at": datetime.utcnow()
    })

    db.commit()
    return success_response(data={"deleted_id": material_id}, msg="物料主数据已成功软删除")
