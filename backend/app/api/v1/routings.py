from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.routing import (
    RoutingHeaderCreate,
    RoutingHeaderUpdate,
    RoutingReviseRequest,
    RoutingStepCreate,
    RoutingStepMaterialAssignRequest,
    RoutingStepUpdate,
)
from app.services.routing_service import RoutingService

router = APIRouter(prefix="/routings", tags=["CAPP工艺路线与工时定额(PLM)"])


@router.get("", summary="分页查询工艺路线列表")
def list_routings(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    material_id: Optional[int] = Query(None, description="母件物料ID"),
    status: Optional[str] = Query(None, description="状态: DRAFT, RELEASED, OBSOLETE"),
    is_current_effective: Optional[bool] = Query(None, description="是否当前生效"),
    keyword: Optional[str] = Query(None, description="编码或名称模糊搜索"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:view")),
):
    items, total = RoutingService.get_routing_list(
        db=db,
        page=page,
        size=size,
        material_id=material_id,
        status=status,
        keyword=keyword,
        is_current_effective=is_current_effective,
    )
    return success_response(data={"items": items, "total": total, "page": page, "size": size})


@router.get("/{id}", summary="获取工艺路线详情")
def get_routing_detail(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:view")),
):
    detail = RoutingService.get_routing_detail(db, routing_id=id)
    return success_response(data=detail)


@router.post("", summary="创建新工艺路线 (草稿)")
def create_routing(
    req: RoutingHeaderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.create_routing(db, req=req, operator=operator)
    return success_response(data=detail, msg="工艺路线创建成功")


@router.put("/{id}", summary="修改工艺路线基本信息")
def update_routing(
    id: int,
    req: RoutingHeaderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.update_routing(db, routing_id=id, req=req, operator=operator)
    return success_response(data=detail, msg="工艺路线更新成功")


@router.post("/{id}/steps", summary="添加工序步骤")
def add_routing_step(
    id: int,
    req: RoutingStepCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.add_routing_step(db, routing_id=id, req=req, operator=operator)
    return success_response(data=detail, msg="工步添加成功")


@router.put("/{id}/steps/{step_id}", summary="修改工序步骤与定额工时")
def update_routing_step(
    id: int,
    step_id: int,
    req: RoutingStepUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.update_routing_step(db, routing_id=id, step_id=step_id, req=req, operator=operator)
    return success_response(data=detail, msg="工步更新成功")


@router.delete("/{id}/steps/{step_id}", summary="删除工序步骤")
def delete_routing_step(
    id: int,
    step_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    detail = RoutingService.delete_routing_step(db, routing_id=id, step_id=step_id)
    return success_response(data=detail, msg="工步已删除")


@router.post("/{id}/steps/{step_id}/materials", summary="工步装配物料分配 (Component Allocation)")
def assign_step_materials(
    id: int,
    step_id: int,
    req: RoutingStepMaterialAssignRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.assign_step_materials(db, routing_id=id, step_id=step_id, req=req, operator=operator)
    return success_response(data=detail, msg="工位物料分配更新成功")


@router.get("/{id}/allocation-check", summary="检查MBOM工位装配物料分配完整度")
def check_bom_allocation(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:view")),
):
    result = RoutingService.get_bom_allocation_status(db, routing_id=id)
    return success_response(data=result.model_dump())


@router.post("/{id}/release", summary="发布生效工艺路线 (设为当前生效基准)")
def release_routing(
    id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:approve")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.release_routing(db, routing_id=id, operator=operator)
    return success_response(data=detail, msg="工艺路线已成功发布生效")


@router.post("/{id}/revise", summary="改版升级工艺路线 (Revise克隆新版)")
def revise_routing(
    id: int,
    req: RoutingReviseRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:routing:edit")),
):
    operator = current_user.name or current_user.username
    detail = RoutingService.revise_routing(db, routing_id=id, req=req, operator=operator)
    return success_response(data=detail, msg="工艺路线改版成功")
