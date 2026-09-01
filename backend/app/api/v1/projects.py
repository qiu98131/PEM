from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import ERPException
from app.core.response import success_response
from app.models.partner import Customer
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectOut, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["项目与生产订单(ERP)"])


@router.get("", summary="获取项目列表")
def list_projects(
    keyword: Optional[str] = None,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:view"))
):
    query = db.query(Project).filter(Project.is_deleted == False)
    if customer_id:
        query = query.filter(Project.customer_id == customer_id)
    if status:
        query = query.filter(Project.status == status)
    if keyword:
        kw = f"%{keyword.strip()}%"
        query = query.filter(
            (Project.project_no.ilike(kw)) |
            (Project.name.ilike(kw)) |
            (Project.customer.ilike(kw))
        )

    total = query.count()
    items = query.order_by(Project.id.desc()).offset((page - 1) * size).limit(size).all()

    return success_response(data={
        "items": [ProjectOut.model_validate(p).model_dump() for p in items],
        "total": total,
        "page": page,
        "size": size
    })


@router.post("", summary="创建项目")
def create_project(
    item: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:create"))
):
    exist = db.query(Project).filter(
        Project.project_no == item.project_no.strip(),
        Project.is_deleted == False
    ).first()
    if exist:
        raise ERPException(30001, f"项目编号 [{item.project_no}] 已存在，请勿重复创建")

    cust_name = item.customer
    if item.customer_id:
        cust = db.query(Customer).filter(Customer.id == item.customer_id, Customer.is_deleted == False).first()
        if cust:
            cust_name = cust.customer_name

    p = Project(
        project_no=item.project_no.strip(),
        name=item.name.strip(),
        customer_id=item.customer_id,
        customer=cust_name or "未指定客户",
        delivery_date=item.delivery_date,
        status=item.status or "IN_PRODUCTION",
        total_amount=item.total_amount or 0.0,
        target_material_id=item.target_material_id,
        bom_id=item.bom_id,
        manager_name=item.manager_name,
        notes=item.notes,
        created_by=current_user.name
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return success_response(data=ProjectOut.model_validate(p).model_dump(), msg="项目创建成功")


@router.put("/{project_id}", summary="更新项目信息")
def update_project(
    project_id: int,
    item: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:edit"))
):
    p = db.query(Project).filter(Project.id == project_id, Project.is_deleted == False).first()
    if not p:
        raise ERPException(30002, "指定的项目不存在或已被删除")

    if item.name is not None:
        p.name = item.name.strip()
    if item.customer_id is not None:
        p.customer_id = item.customer_id
        cust = db.query(Customer).filter(Customer.id == item.customer_id, Customer.is_deleted == False).first()
        if cust:
            p.customer = cust.customer_name
    elif item.customer is not None:
        p.customer = item.customer.strip()
    if item.delivery_date is not None:
        p.delivery_date = item.delivery_date
    if item.status is not None:
        p.status = item.status
    if item.total_amount is not None:
        p.total_amount = item.total_amount
    if item.target_material_id is not None:
        p.target_material_id = item.target_material_id
    if item.bom_id is not None:
        p.bom_id = item.bom_id
    if item.manager_name is not None:
        p.manager_name = item.manager_name
    if item.notes is not None:
        p.notes = item.notes

    p.updated_by = current_user.name
    p.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(p)
    return success_response(data=ProjectOut.model_validate(p).model_dump(), msg="项目信息更新成功")


@router.get("/{project_id}", summary="获取项目详情")
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:view"))
):
    p = db.query(Project).filter(Project.id == project_id, Project.is_deleted == False).first()
    if not p:
        raise ERPException(30002, "指定的项目不存在或已被删除")
    return success_response(data=ProjectOut.model_validate(p).model_dump())


@router.delete("/{project_id}", summary="软删除项目")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:delete"))
):
    p = db.query(Project).filter(Project.id == project_id, Project.is_deleted == False).first()
    if not p:
        raise ERPException(30002, "指定的项目不存在或已被删除")
    p.is_deleted = True
    p.updated_by = current_user.name
    p.updated_at = datetime.utcnow()
    db.commit()
    return success_response(data={"deleted_id": project_id}, msg="项目已成功软删除")
