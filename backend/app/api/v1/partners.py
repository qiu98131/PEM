from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_any_permission, require_permission
from app.core.exceptions import ERPException
from app.core.response import success_response
from app.models.partner import Customer, StorageLocation, Supplier, Warehouse
from app.models.user import User
from app.schemas.partner import (
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    PartnerOptionOut,
    StorageLocationCreate,
    StorageLocationOut,
    StorageLocationUpdate,
    SupplierCreate,
    SupplierOut,
    SupplierUpdate,
    WarehouseCreate,
    WarehouseOut,
    WarehouseUpdate,
)

router = APIRouter(prefix="/partners", tags=["ERP 业务伙伴与仓库主数据"])


# ================== 1. 客户主数据 (Customer) ==================
@router.get("/customers", summary="分页查询客户主数据列表")
def list_customers(
    keyword: Optional[str] = None,
    industry: Optional[str] = None,
    status: Optional[int] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:view"))
):
    query = db.query(Customer).filter(Customer.is_deleted == False)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (Customer.customer_code.ilike(kw)) |
            (Customer.customer_name.ilike(kw)) |
            (Customer.short_name.ilike(kw)) |
            (Customer.contact_person.ilike(kw))
        )
    if industry:
        query = query.filter(Customer.industry == industry)
    if status is not None:
        query = query.filter(Customer.status == status)

    total = query.count()
    items = query.order_by(Customer.id.desc()).offset((page - 1) * size).limit(size).all()
    return success_response(data={
        "items": [CustomerOut.model_validate(c).model_dump() for c in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/customers/options", summary="获取客户快捷下拉选项")
def get_customer_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("erp:partner:view", "erp:order:view", "erp:order:edit"))
):
    customers = db.query(Customer).filter(Customer.is_deleted == False, Customer.status == 1).order_by(Customer.id.asc()).all()
    return success_response(data=[
        PartnerOptionOut(
            id=c.id,
            code=c.customer_code,
            name=c.customer_name,
            short_name=c.short_name,
            contact_person=c.contact_person,
            contact_phone=c.contact_phone
        ).model_dump() for c in customers
    ])


@router.post("/customers", summary="新建客户主档案")
def create_customer(
    cust_in: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_any_permission("erp:partner:edit", "erp:order:edit"))
):
    code = (cust_in.customer_code or "").strip()
    if not code:
        import datetime
        now = datetime.datetime.now()
        prefix = f"CUST-{now.strftime('%Y%m')}-"
        last_cust = (
            db.query(Customer)
            .filter(Customer.customer_code.like(f"{prefix}%"))
            .order_by(Customer.id.desc())
            .first()
        )
        seq = 1
        if last_cust and last_cust.customer_code.startswith(prefix):
            suffix = last_cust.customer_code[len(prefix):]
            if suffix.isdigit():
                seq = int(suffix) + 1
        candidate_code = f"{prefix}{seq:03d}"
        while db.query(Customer).filter(Customer.customer_code == candidate_code).first():
            seq += 1
            candidate_code = f"{prefix}{seq:03d}"
        code = candidate_code
    else:
        exists = db.query(Customer).filter(Customer.customer_code == code, Customer.is_deleted == False).first()
        if exists:
            raise ERPException(30003, f"客户编码 [{code}] 已存在")

    customer = Customer(
        customer_code=code,
        customer_name=cust_in.customer_name.strip(),
        short_name=cust_in.short_name,
        industry=cust_in.industry,
        contact_person=cust_in.contact_person,
        contact_phone=cust_in.contact_phone,
        email=cust_in.email,
        address=cust_in.address,
        status=cust_in.status if cust_in.status is not None else 1,
        notes=cust_in.notes,
        created_by=current_user.name
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return success_response(data=CustomerOut.model_validate(customer).model_dump(), msg="客户主档创建成功")


@router.put("/customers/{customer_id}", summary="更新客户主档案")
def update_customer(
    customer_id: int,
    cust_in: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    customer = db.query(Customer).filter(Customer.id == customer_id, Customer.is_deleted == False).first()
    if not customer:
        raise ERPException(30003, "指定的客户档案不存在")

    if cust_in.customer_name is not None:
        customer.customer_name = cust_in.customer_name.strip()
    if cust_in.short_name is not None:
        customer.short_name = cust_in.short_name
    if cust_in.industry is not None:
        customer.industry = cust_in.industry
    if cust_in.contact_person is not None:
        customer.contact_person = cust_in.contact_person
    if cust_in.contact_phone is not None:
        customer.contact_phone = cust_in.contact_phone
    if cust_in.email is not None:
        customer.email = cust_in.email
    if cust_in.address is not None:
        customer.address = cust_in.address
    if cust_in.status is not None:
        customer.status = cust_in.status
    if cust_in.notes is not None:
        customer.notes = cust_in.notes
    customer.updated_by = current_user.name

    db.commit()
    db.refresh(customer)
    return success_response(data=CustomerOut.model_validate(customer).model_dump(), msg="客户主档更新成功")


@router.delete("/customers/{customer_id}", summary="删除客户主档案")
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    customer = db.query(Customer).filter(Customer.id == customer_id, Customer.is_deleted == False).first()
    if not customer:
        raise ERPException(30003, "指定的客户档案不存在")

    customer.is_deleted = True
    customer.updated_by = current_user.name
    db.commit()
    return success_response(msg="客户主档已软删除")


# ================== 2. 供应商主数据 (Supplier) ==================
@router.get("/suppliers", summary="分页查询供应商主数据列表")
def list_suppliers(
    keyword: Optional[str] = None,
    supplier_type: Optional[str] = None,
    status: Optional[int] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:view"))
):
    query = db.query(Supplier).filter(Supplier.is_deleted == False)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (Supplier.supplier_code.ilike(kw)) |
            (Supplier.supplier_name.ilike(kw)) |
            (Supplier.short_name.ilike(kw)) |
            (Supplier.contact_person.ilike(kw))
        )
    if supplier_type:
        query = query.filter(Supplier.supplier_type == supplier_type)
    if status is not None:
        query = query.filter(Supplier.status == status)

    total = query.count()
    items = query.order_by(Supplier.id.desc()).offset((page - 1) * size).limit(size).all()
    return success_response(data={
        "items": [SupplierOut.model_validate(s).model_dump() for s in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.get("/suppliers/options", summary="获取供应商快捷下拉选项")
def get_supplier_options(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:view"))
):
    suppliers = db.query(Supplier).filter(Supplier.is_deleted == False, Supplier.status == 1).order_by(Supplier.id.asc()).all()
    return success_response(data=[
        PartnerOptionOut(
            id=s.id,
            code=s.supplier_code,
            name=s.supplier_name,
            short_name=s.short_name,
            contact_person=s.contact_person,
            contact_phone=s.contact_phone
        ).model_dump() for s in suppliers
    ])


@router.post("/suppliers", summary="新建供应商主档案")
def create_supplier(
    sup_in: SupplierCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    exists = db.query(Supplier).filter(Supplier.supplier_code == sup_in.supplier_code.strip(), Supplier.is_deleted == False).first()
    if exists:
        raise ERPException(30004, f"供应商编码 [{sup_in.supplier_code}] 已存在")

    supplier = Supplier(
        supplier_code=sup_in.supplier_code.strip(),
        supplier_name=sup_in.supplier_name.strip(),
        short_name=sup_in.short_name,
        supplier_type=sup_in.supplier_type or "STANDARD_PARTS",
        contact_person=sup_in.contact_person,
        contact_phone=sup_in.contact_phone,
        email=sup_in.email,
        address=sup_in.address,
        status=sup_in.status if sup_in.status is not None else 1,
        notes=sup_in.notes,
        created_by=current_user.name
    )
    db.add(supplier)
    db.commit()
    db.refresh(supplier)
    return success_response(data=SupplierOut.model_validate(supplier).model_dump(), msg="供应商主档创建成功")


@router.put("/suppliers/{supplier_id}", summary="更新供应商主档案")
def update_supplier(
    supplier_id: int,
    sup_in: SupplierUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.is_deleted == False).first()
    if not supplier:
        raise ERPException(30004, "指定的供应商档案不存在")

    if sup_in.supplier_name is not None:
        supplier.supplier_name = sup_in.supplier_name.strip()
    if sup_in.short_name is not None:
        supplier.short_name = sup_in.short_name
    if sup_in.supplier_type is not None:
        supplier.supplier_type = sup_in.supplier_type
    if sup_in.contact_person is not None:
        supplier.contact_person = sup_in.contact_person
    if sup_in.contact_phone is not None:
        supplier.contact_phone = sup_in.contact_phone
    if sup_in.email is not None:
        supplier.email = sup_in.email
    if sup_in.address is not None:
        supplier.address = sup_in.address
    if sup_in.status is not None:
        supplier.status = sup_in.status
    if sup_in.notes is not None:
        supplier.notes = sup_in.notes
    supplier.updated_by = current_user.name

    db.commit()
    db.refresh(supplier)
    return success_response(data=SupplierOut.model_validate(supplier).model_dump(), msg="供应商主档更新成功")


@router.delete("/suppliers/{supplier_id}", summary="删除供应商主档案")
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    supplier = db.query(Supplier).filter(Supplier.id == supplier_id, Supplier.is_deleted == False).first()
    if not supplier:
        raise ERPException(30004, "指定的供应商档案不存在")

    supplier.is_deleted = True
    supplier.updated_by = current_user.name
    db.commit()
    return success_response(msg="供应商主档已软删除")


# ================== 3. 仓库与库位主数据 (Warehouse & Location) ==================
@router.get("/warehouses", summary="查询仓库及下属库位列表")
def list_warehouses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:view"))
):
    from sqlalchemy.orm import joinedload

    from app.models.material import Material

    warehouses = db.query(Warehouse).filter(Warehouse.is_deleted == False).order_by(Warehouse.sort_code.asc(), Warehouse.id.asc()).all()
    res = []
    cat_map = {
        "CP": ["CP"],
        "LJ": ["LJ", "BJ", "WX"],
        "PT": ["WG", "BZ"]
    }

    for w in warehouses:
        w_out = WarehouseOut.model_validate(w)
        locs = db.query(StorageLocation).filter(StorageLocation.warehouse_id == w.id, StorageLocation.is_deleted == False).order_by(StorageLocation.sort_code.asc(), StorageLocation.id.asc()).all()
        w_out.storage_locations = [StorageLocationOut.model_validate(loc) for loc in locs]

        cats = cat_map.get(w.warehouse_code, [])
        if cats:
            mats = (
                db.query(Material)
                .options(joinedload(Material.current_revision))
                .filter(Material.category.in_(cats), Material.is_deleted == False)
                .all()
            )
            w_out.material_count = len(mats)
            w_out.total_stock_qty = sum(float(m.current_revision.stock_qty or 0.0) for m in mats if m.current_revision)
        else:
            w_out.material_count = 0
            w_out.total_stock_qty = 0.0

        res.append(w_out.model_dump())
    return success_response(data=res)


@router.post("/warehouses", summary="新建仓库主档")
def create_warehouse(
    wh_in: WarehouseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    exists = db.query(Warehouse).filter(Warehouse.warehouse_code == wh_in.warehouse_code.strip(), Warehouse.is_deleted == False).first()
    if exists:
        raise ERPException(30005, f"仓库编码 [{wh_in.warehouse_code}] 已存在")

    warehouse = Warehouse(
        warehouse_code=wh_in.warehouse_code.strip(),
        warehouse_name=wh_in.warehouse_name.strip(),
        warehouse_type=wh_in.warehouse_type or "RAW_AND_FINISHED",
        is_default=wh_in.is_default if wh_in.is_default is not None else True,
        manager_name=wh_in.manager_name,
        location_desc=wh_in.location_desc,
        status=wh_in.status if wh_in.status is not None else 1,
        notes=wh_in.notes,
        created_by=current_user.name
    )
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    return success_response(data=WarehouseOut.model_validate(warehouse).model_dump(), msg="仓库创建成功")


@router.put("/warehouses/{warehouse_id}", summary="更新仓库主档")
def update_warehouse(
    warehouse_id: int,
    wh_in: WarehouseUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id, Warehouse.is_deleted == False).first()
    if not warehouse:
        raise ERPException(30005, "指定的仓库不存在")

    if wh_in.warehouse_name is not None:
        warehouse.warehouse_name = wh_in.warehouse_name.strip()
    if wh_in.warehouse_type is not None:
        warehouse.warehouse_type = wh_in.warehouse_type
    if wh_in.is_default is not None:
        warehouse.is_default = wh_in.is_default
    if wh_in.manager_name is not None:
        warehouse.manager_name = wh_in.manager_name
    if wh_in.location_desc is not None:
        warehouse.location_desc = wh_in.location_desc
    if wh_in.status is not None:
        warehouse.status = wh_in.status
    if wh_in.notes is not None:
        warehouse.notes = wh_in.notes
    warehouse.updated_by = current_user.name

    db.commit()
    db.refresh(warehouse)
    return success_response(data=WarehouseOut.model_validate(warehouse).model_dump(), msg="仓库更新成功")


@router.delete("/warehouses/{warehouse_id}", summary="删除仓库主档")
def delete_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    warehouse = db.query(Warehouse).filter(Warehouse.id == warehouse_id, Warehouse.is_deleted == False).first()
    if not warehouse:
        raise ERPException(30005, "指定的仓库不存在")

    from app.models.stock_movement import StockMovement
    has_movements = db.query(StockMovement).filter(StockMovement.warehouse_id == warehouse_id, StockMovement.is_deleted == False).first()
    if has_movements:
        raise ERPException(30005, f"仓库 [{warehouse.warehouse_name}] 已存在收发存移动凭证流水，禁止删除。建议在编辑中将其状态设置为停用。")

    warehouse.is_deleted = True
    warehouse.updated_by = current_user.name

    # 级联软删除下属储位
    db.query(StorageLocation).filter(StorageLocation.warehouse_id == warehouse_id, StorageLocation.is_deleted == False).update({
        StorageLocation.is_deleted: True,
        StorageLocation.updated_by: current_user.name
    })

    db.commit()
    return success_response(msg="仓库及其下属储位已删除")


@router.post("/storage-locations", summary="在指定仓库下新建储位")
def create_storage_location(
    loc_in: StorageLocationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    warehouse = db.query(Warehouse).filter(Warehouse.id == loc_in.warehouse_id, Warehouse.is_deleted == False).first()
    if not warehouse:
        raise ERPException(30005, "关联的仓库不存在")

    loc = StorageLocation(
        warehouse_id=loc_in.warehouse_id,
        location_code=loc_in.location_code.strip(),
        location_name=loc_in.location_name.strip(),
        is_default=loc_in.is_default if loc_in.is_default is not None else False,
        status=loc_in.status if loc_in.status is not None else 1,
        notes=loc_in.notes,
        created_by=current_user.name
    )
    db.add(loc)
    db.commit()
    db.refresh(loc)
    return success_response(data=StorageLocationOut.model_validate(loc).model_dump(), msg="库位储位创建成功")


@router.put("/storage-locations/{location_id}", summary="更新库位储位信息")
def update_storage_location(
    location_id: int,
    loc_in: StorageLocationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    loc = db.query(StorageLocation).filter(StorageLocation.id == location_id, StorageLocation.is_deleted == False).first()
    if not loc:
        raise ERPException(30005, "指定的库位不存在")

    if loc_in.location_code is not None:
        loc.location_code = loc_in.location_code.strip()
    if loc_in.location_name is not None:
        loc.location_name = loc_in.location_name.strip()
    if loc_in.is_default is not None:
        loc.is_default = loc_in.is_default
    if loc_in.status is not None:
        loc.status = loc_in.status
    if loc_in.notes is not None:
        loc.notes = loc_in.notes
    loc.updated_by = current_user.name

    db.commit()
    db.refresh(loc)
    return success_response(data=StorageLocationOut.model_validate(loc).model_dump(), msg="库位储位更新成功")


@router.delete("/storage-locations/{location_id}", summary="删除储位")
def delete_storage_location(
    location_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:partner:edit"))
):
    loc = db.query(StorageLocation).filter(StorageLocation.id == location_id, StorageLocation.is_deleted == False).first()
    if not loc:
        raise ERPException(30005, "指定的库位不存在")
    loc.is_deleted = True
    loc.updated_by = current_user.name
    db.commit()
    return success_response(msg="库位储位已软删除")
