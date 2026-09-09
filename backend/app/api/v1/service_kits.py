from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.user import User
from app.schemas.service_kit import ServiceKitCreate, ServiceKitOut, ServiceKitUpdate
from app.services.service_kit_service import ServiceKitService

router = APIRouter(prefix="/service-kits", tags=["售后维保配件包(PLM)"])


@router.get("", summary="获取标准化维保服务配件包列表")
def list_service_kits(
    target_material_id: Optional[int] = Query(None, description="按适用整机或部件筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    kits = ServiceKitService.list_service_kits(db, target_material_id=target_material_id)
    data = [ServiceKitOut.model_validate(k).model_dump() for k in kits]
    return success_response(data=data)


@router.get("/{kit_id}", summary="获取维保服务配件包详情")
def get_service_kit(
    kit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    kit = ServiceKitService.get_service_kit(db, kit_id)
    if not kit:
        raise PLMException(code=20502, msg=f"维保服务包 [ID: {kit_id}] 不存在")
    return success_response(data=ServiceKitOut.model_validate(kit).model_dump())


@router.post("", summary="新建标准化维保配件包")
def create_service_kit(
    req: ServiceKitCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    kit = ServiceKitService.create_service_kit(db, req, user_id=current_user.username)
    return success_response(data=ServiceKitOut.model_validate(kit).model_dump(), msg=f"成功创建维保包 [{kit.kit_name}]")


@router.put("/{kit_id}", summary="更新维保配件包")
def update_service_kit(
    kit_id: int,
    req: ServiceKitUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    kit = ServiceKitService.update_service_kit(db, kit_id, req, user_id=current_user.username)
    return success_response(data=ServiceKitOut.model_validate(kit).model_dump(), msg="维保配件包已更新")


@router.delete("/{kit_id}", summary="删除维保配件包")
def delete_service_kit(
    kit_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    ServiceKitService.delete_service_kit(db, kit_id)
    return success_response(msg="维保配件包已删除")
