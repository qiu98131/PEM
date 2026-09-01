import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.material import Material
from app.models.stock_movement import StockMovement, StockMovementType
from app.models.user import User
from app.schemas.stock_movement import (
    MaterialStockSummaryOut,
    StockMovementCreate,
    StockMovementOut,
)

router = APIRouter(prefix="/stock-movements", tags=["ERP 库存收发存移动凭证 (Goods Movement)"])


def _generate_movement_no() -> str:
    """生成唯一库存移动凭证单号: MOV-YYYYMMDD-XXXX"""
    date_str = datetime.now().strftime("%Y%m%d")
    rand_str = uuid.uuid4().hex[:4].upper()
    return f"MOV-{date_str}-{rand_str}"


def record_movement_transaction(
    db: Session,
    material_id: int,
    movement_type: str,
    quantity: float,
    unit: str = "件",
    source_doc_type: Optional[str] = None,
    source_doc_no: Optional[str] = None,
    warehouse_location: Optional[str] = "A-01-01",
    batch_no: Optional[str] = None,
    operator: Optional[User] = None,
    notes: Optional[str] = None,
    custom_movement_no: Optional[str] = None
) -> StockMovement:
    """
    底层核心原子事务：过账库存移动凭证并更新物料主档只读缓存 (唯一写入口)
    """
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料主档不存在")

    rev = mat.current_revision
    if not rev:
        raise PLMException(20002, "物料无有效工程设计版本")

    # 规范变动数量符号 (出库类/调减类强制为负数，入库类强制为正数)
    qty = quantity
    outgoing_types = [StockMovementType.OUT_WORK_ORDER.value, StockMovementType.OUT_SCRAP.value, StockMovementType.ADJUST_OUT.value]
    if movement_type in outgoing_types:
        qty = -abs(quantity)
    elif movement_type in [StockMovementType.IN_PURCHASE.value, StockMovementType.IN_FINISH_GOODS.value, StockMovementType.IN_RETURN.value, StockMovementType.ADJUST_IN.value, StockMovementType.INITIAL_STOCK.value]:
        qty = abs(quantity)

    # 获取当前实时结存
    before_stock = float(rev.stock_qty or 0.0)
    after_stock = before_stock + qty

    if after_stock < 0 and movement_type in outgoing_types:
        raise PLMException(
            30001,
            f"库存不足！当前实时结存为 [{before_stock} {unit}]，请求出库 [{abs(qty)} {unit}]，禁止透支负库存。"
        )

    # 1. 写入不可篡改的库存移动凭证流水
    mov_no = custom_movement_no or _generate_movement_no()
    movement = StockMovement(
        movement_no=mov_no,
        material_id=material_id,
        movement_type=movement_type,
        quantity=qty,
        unit=unit or mat.unit or "件",
        before_stock=before_stock,
        after_stock=after_stock,
        source_doc_type=source_doc_type,
        source_doc_no=source_doc_no,
        warehouse_location=warehouse_location,
        batch_no=batch_no,
        operator_id=operator.id if operator else None,
        operator_name=operator.name if operator else "系统任务",
        movement_time=datetime.utcnow(),
        notes=notes,
        created_by=operator.name if operator else "system"
    )
    db.add(movement)

    # 2. 原子更新物料主档只读缓存
    rev.stock_qty = after_stock
    rev.updated_at = datetime.utcnow()
    mat.updated_at = datetime.utcnow()
    db.flush()

    return movement


@router.post("", summary="出入库凭证过账 (唯一库存写入口: Goods Movement Post)")
def create_stock_movement(
    mov_in: StockMovementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:operate"))
):
    movement = record_movement_transaction(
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
        custom_movement_no=mov_in.movement_no
    )
    db.commit()
    db.refresh(movement)

    out = StockMovementOut.model_validate(movement)
    mat = movement.material
    if mat:
        out.material_code = mat.code
        out.material_name = mat.name

    return success_response(data=out.model_dump(), msg=f"出入库凭证 [{movement.movement_no}] 过账成功，实时库存已更新！")


@router.get("", summary="分页查询收发存出入库台账流水")
def list_stock_movements(
    material_id: Optional[int] = None,
    movement_type: Optional[str] = None,
    source_doc_no: Optional[str] = None,
    keyword: Optional[str] = None,
    page: int = Query(1, ge=1, description="当前页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:view"))
):
    query = db.query(StockMovement).filter(StockMovement.is_deleted == False)
    if material_id:
        query = query.filter(StockMovement.material_id == material_id)
    if movement_type:
        query = query.filter(StockMovement.movement_type == movement_type)
    if source_doc_no:
        query = query.filter(StockMovement.source_doc_no.ilike(f"%{source_doc_no.strip()}%"))
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.join(Material, StockMovement.material_id == Material.id).filter(
            (StockMovement.movement_no.ilike(kw)) |
            (Material.code.ilike(kw)) |
            (Material.name.ilike(kw)) |
            (StockMovement.operator_name.ilike(kw))
        )

    total = query.count()
    items = query.order_by(StockMovement.id.desc()).offset((page - 1) * size).limit(size).all()

    result_list = []
    for item in items:
        out = StockMovementOut.model_validate(item)
        mat = item.material
        if mat:
            out.material_code = mat.code
            out.material_name = mat.name
        result_list.append(out.model_dump())

    return success_response(data={
        "items": result_list,
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/material/{material_id}/summary", summary="获取指定物料的收发存汇总与最近流水")
def get_material_stock_summary(
    material_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:stock:view"))
):
    mat = db.query(Material).filter(Material.id == material_id, Material.is_deleted == False).first()
    if not mat:
        raise PLMException(20002, "指定的物料档案未找到")

    rev = mat.current_revision
    current_stock = float(rev.stock_qty if rev else 0.0)

    movements = db.query(StockMovement).filter(
        StockMovement.material_id == material_id,
        StockMovement.is_deleted == False
    ).order_by(StockMovement.id.desc()).limit(20).all()

    total_in = 0.0
    total_out = 0.0
    for m in db.query(StockMovement).filter(StockMovement.material_id == material_id, StockMovement.is_deleted == False).all():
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

    return success_response(data=MaterialStockSummaryOut(
        material_id=mat.id,
        material_code=mat.code,
        material_name=mat.name,
        unit=mat.unit or "件",
        current_stock=current_stock,
        total_in=total_in,
        total_out=total_out,
        recent_movements=mov_outs
    ).model_dump())
