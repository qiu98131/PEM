from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import ERPException
from app.core.response import success_response
from app.models.material import Material
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.user import User
from app.schemas.stock_movement import (
    MaterialInventoryItemOut,
    MaterialStockSummaryOut,
    StockMovementCreate,
    StockMovementOut,
)
from app.services.stock_movement_service import stock_movement_service

router = APIRouter(prefix="/stock-movements", tags=["ERP 库存收发存移动凭证 (Goods Movement)"])


@router.post("", summary="出入库凭证过账 (唯一库存写入口: Goods Movement Post)")
def create_stock_movement(
    mov_in: StockMovementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:operate")),
):
    movement = stock_movement_service.record_movement_transaction(
        db=db,
        material_id=mov_in.material_id,
        movement_type=mov_in.movement_type,
        quantity=mov_in.quantity,
        unit=mov_in.unit or "件",
        source_doc_type=mov_in.source_doc_type,
        source_doc_no=mov_in.source_doc_no,
        warehouse_location=mov_in.warehouse_location,
        batch_no=mov_in.batch_no,
        operator=current_user,
        notes=mov_in.notes,
        commit=True,
    )
    return success_response(data=StockMovementOut.model_validate(movement), msg="出入库凭证过账成功")


@router.post("/batch-init-method-b", summary="按方式B执行主物料批量期初转入库存 (自制件入零件库/外购标准件入配套库/成品建成品库)")
def batch_init_stock_method_b(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:operate")),
):
    """
    按方式B规则批量将系统主物料转入库存：
    - 自制件 (LJ)、部件 (BJ)、外协件 (WX)：转入【零件库】(50件，库位 CW-A01-01)
    - 外购件 (WG)、标准件 (BZ)：转入【配套库】(200件，库位 CW-PT01-01)
    - 成品 (CP)：创建并转入【成品库】(10台，库位 CW-CP01-01)
    - 底层自动创建不可篡改 INITIAL_STOCK 移动凭证，并更新物料主档只读库存缓存
    """
    res = stock_movement_service.batch_initialize_stock_method_b(db=db, operator=current_user)
    return success_response(data=res, msg="主物料已成功按方式B转入各对应仓库！")


@router.get("", summary="分页查询收发存移动凭证流水")
def list_stock_movements(
    material_id: Optional[int] = Query(None, description="物料主档ID过滤"),
    movement_type: Optional[str] = Query(None, description="移动类型过滤"),
    type_group: Optional[str] = Query(None, description="出入库类型分组: IN(入库类), OUT(出库类)"),
    source_doc_type: Optional[str] = Query(None, description="关联源单类型过滤"),
    source_doc_no: Optional[str] = Query(None, description="关联源单单号过滤"),
    keyword: Optional[str] = Query(None, description="凭证单号/源单号/经办人关键字模糊检索"),
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:view")),
):
    query = db.query(StockMovement).filter(StockMovement.is_deleted == False)

    if material_id:
        query = query.filter(StockMovement.material_id == material_id)

    if movement_type:
        query = query.filter(StockMovement.movement_type == movement_type)
    elif type_group:
        tg = type_group.upper()
        if tg == "IN":
            query = query.filter(
                StockMovement.movement_type.in_(
                    [
                        StockMovementType.IN_PURCHASE.value,
                        StockMovementType.IN_FINISH_GOODS.value,
                        StockMovementType.IN_RETURN.value,
                        StockMovementType.ADJUST_IN.value,
                        StockMovementType.INITIAL_STOCK.value,
                        StockMovementType.IN_SUBCONTRACT.value,
                    ]
                )
            )
        elif tg == "OUT":
            query = query.filter(
                StockMovement.movement_type.in_(
                    [
                        StockMovementType.OUT_WORK_ORDER.value,
                        StockMovementType.OUT_SCRAP.value,
                        StockMovementType.ADJUST_OUT.value,
                        StockMovementType.OUT_SUBCONTRACT.value,
                    ]
                )
            )

    if source_doc_type:
        query = query.filter(StockMovement.source_doc_type == source_doc_type)

    if source_doc_no:
        query = query.filter(StockMovement.source_doc_no.ilike(f"%{source_doc_no.strip()}%"))

    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (StockMovement.movement_no.ilike(kw))
            | (StockMovement.source_doc_no.ilike(kw))
            | (StockMovement.operator_name.ilike(kw))
            | (StockMovement.notes.ilike(kw))
        )

    total = query.count()
    movements = (
        query.order_by(StockMovement.id.desc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )

    mat_ids = [m.material_id for m in movements]
    materials_map = {
        m.id: m for m in db.query(Material).filter(Material.id.in_(mat_ids)).all()
    } if mat_ids else {}

    items = []
    for m in movements:
        item = StockMovementOut.model_validate(m)
        mat = materials_map.get(m.material_id)
        if mat:
            item.material_code = mat.code
            item.material_name = mat.name
        items.append(item)

    return success_response(
        data={
            "items": items,
            "total": total,
            "page": page,
            "size": size,
        }
    )


@router.get("/inventory", summary="分页查询全厂物料实时库存台账与低库存预警")
def list_material_inventory(
    keyword: Optional[str] = Query(None, description="物料编码/名称模糊检索"),
    category: Optional[str] = Query(None, description="物料类别过滤 (CP/BJ/LJ/WG/BZ)"),
    warehouse: Optional[str] = Query(None, description="仓库过滤 (成品库/零件库/配套库)"),
    warning_status: Optional[str] = Query(None, description="预警状态过滤: ALL, LOW(低于安全库存), EMPTY(零库存)"),
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:view")),
):
    """
    全厂实时物料库存台账：
    基于物料主档及其当前生效版本 ItemRevision.stock_qty 计算实时结存与预警状态，
    同时统计全厂库存宏观 KPI（品类数、库存总量、预警物料数、缺料零库存数）。
    """
    mat_query = db.query(Material).options(joinedload(Material.current_revision)).filter(Material.is_deleted == False)

    if category:
        mat_query = mat_query.filter(Material.category == category)

    if keyword:
        kw = f"%{keyword.strip()}%"
        mat_query = mat_query.filter((Material.code.ilike(kw)) | (Material.name.ilike(kw)))

    all_materials = mat_query.order_by(Material.id.asc()).all()

    inventory_items = []
    total_stock_count = 0.0
    low_stock_count = 0
    empty_stock_count = 0

    for mat in all_materials:
        rev = mat.current_revision
        c_stock = float(rev.stock_qty or 0.0) if rev else 0.0
        s_stock = float(rev.safety_stock or 0.0) if rev else 0.0
        c_price = float(rev.cost_price or 0.0) if rev else 0.0
        t_val = round(c_stock * c_price, 2)

        # 方式B仓库映射
        cat = (mat.category or "WG").upper()
        if cat == "CP":
            wh_name = "成品库"
            wh_loc = "成品库/CW-CP01-01"
        elif cat in ["LJ", "BJ", "WX"]:
            wh_name = "零件库"
            wh_loc = "零件库/CW-A01-01"
        else:
            wh_name = "配套库"
            wh_loc = "配套库/CW-PT01-01"

        if warehouse and warehouse != wh_name:
            continue

        if c_stock <= 0:
            st = "EMPTY"
            empty_stock_count += 1
        elif c_stock < s_stock:
            st = "LOW"
            low_stock_count += 1
        else:
            st = "NORMAL"

        total_stock_count += c_stock

        if warning_status == "LOW" and st != "LOW":
            continue
        if warning_status == "EMPTY" and st != "EMPTY":
            continue

        inventory_items.append(
            MaterialInventoryItemOut(
                material_id=mat.id,
                material_code=mat.code,
                material_name=mat.name,
                category=mat.category,
                spec=rev.spec if rev else None,
                unit=mat.unit or "件",
                current_stock=c_stock,
                safety_stock=s_stock,
                stock_status=st,
                cost_price=c_price,
                total_value=t_val,
                warehouse_name=wh_name,
                warehouse_location=wh_loc,
            ).model_dump()
        )

    total_filtered = len(inventory_items)
    start_idx = (page - 1) * size
    paged_items = inventory_items[start_idx : start_idx + size]

    return success_response(
        data={
            "items": paged_items,
            "total": total_filtered,
            "page": page,
            "size": size,
            "summary": {
                "total_categories": len(all_materials),
                "total_stock_count": round(total_stock_count, 2),
                "low_stock_count": low_stock_count,
                "empty_stock_count": empty_stock_count,
            },
        }
    )


@router.get("/material/{material_id}/summary", summary="获取指定物料的收发存汇总与最近流水")
def get_material_stock_summary(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:view")),
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise ERPException(30002, "指定的物料档案未找到")

    rev = mat.current_revision
    current_stock = float(rev.stock_qty if rev else 0.0)

    movements = (
        db.query(StockMovement)
        .filter(StockMovement.material_id == material_id, StockMovement.is_deleted == False)
        .order_by(StockMovement.id.desc())
        .limit(20)
        .all()
    )

    total_in = 0.0
    total_out = 0.0
    for m in (
        db.query(StockMovement)
        .filter(StockMovement.material_id == material_id, StockMovement.is_deleted == False)
        .all()
    ):
        if m.quantity > 0:
            total_in += m.quantity
        else:
            total_out += abs(m.quantity)

    mov_outs = []
    for m in movements:
        item_out = StockMovementOut.model_validate(m)
        item_out.material_code = mat.code
        item_out.material_name = mat.name
        mov_outs.append(item_out)

    return success_response(
        data=MaterialStockSummaryOut(
            material_id=mat.id,
            material_code=mat.code,
            material_name=mat.name,
            unit=mat.unit or "件",
            current_stock=current_stock,
            total_in=total_in,
            total_out=total_out,
            recent_movements=mov_outs,
        ).model_dump()
    )
