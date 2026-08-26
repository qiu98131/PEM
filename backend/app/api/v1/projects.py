from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectOut

router = APIRouter(prefix="/projects", tags=["项目与生产订单(ERP)"])

@router.get("/", response_model=List[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.query(Project).order_by(Project.created_at.desc()).all()

@router.post("/", response_model=ProjectOut)
def create_project(item: ProjectCreate, db: Session = Depends(get_db)):
    exist = db.query(Project).filter(Project.project_no == item.project_no).first()
    if exist:
        raise HTTPException(status_code=400, detail="项目编号已存在")
    p = Project(**item.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p
