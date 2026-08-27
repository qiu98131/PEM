from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import ERPException
from app.core.response import success_response
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["项目与生产订单(ERP)"])

@router.get("", summary="获取项目列表")
def list_projects(
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("erp:project:view"))
):
    query = db.query(Project).filter(Project.is_deleted == False)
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

    p = Project(
        **item.model_dump(),
        created_by=current_user.name
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return success_response(data=ProjectOut.model_validate(p).model_dump(), msg="项目创建成功")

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
