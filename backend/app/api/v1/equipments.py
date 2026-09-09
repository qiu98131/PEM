from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import PLMException
from app.core.response import success_response
from app.models.user import User
from app.schemas.equipment import (
    EquipmentAssetCreate,
    EquipmentAssetOut,
    EquipmentAssetUpdate,
    EquipmentRunningHoursUpdate,
)
from app.services.equipment_asset_service import EquipmentAssetService

router = APIRouter(prefix="/equipments", tags=["出厂机台一机一码与寿命预警(PLM)"])


def _serialize_asset(asset) -> dict:
    data = EquipmentAssetOut.model_validate(asset).model_dump()
    if asset.bom:
        data["bom_code"] = asset.bom.bom_code
    return data


# ==============================================================================
# 公开外链免登扫码接口 (置于前面，防止被动态路径匹配)
# ==============================================================================

@router.get("/public/qr/{qr_token}", summary="对外免登扫码查询设备出厂铭牌与备件手册")
def get_public_equipment_profile(
    qr_token: str,
    db: Session = Depends(get_db)
):
    """
    供移动端、微信/钉钉扫码枪、售后客户直接扫描机台二维码查看，无需系统 Token 鉴权
    """
    profile = EquipmentAssetService.get_public_profile(db, qr_token)
    return success_response(data=profile.model_dump())


# ==============================================================================
# 受控设备出厂台账接口
# ==============================================================================

@router.get("", summary="获取出厂机台台账列表")
def list_equipment_assets(
    keyword: Optional[str] = Query(None, description="按机台序列号、名称或客户搜索"),
    status: Optional[str] = Query(None, description="按运行状态筛选"),
    material_id: Optional[int] = Query(None, description="按整机物料筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    assets = EquipmentAssetService.list_assets(
        db, keyword=keyword, status=status, material_id=material_id
    )
    data = [_serialize_asset(a) for a in assets]
    return success_response(data=data)


@router.post("", summary="登记出厂实物机台 (一键绑定生产MBOM并生成二维码Token)")
def create_equipment_asset(
    req: EquipmentAssetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:create"))
):
    asset = EquipmentAssetService.create_asset(db, req, user_id=current_user.username)
    return success_response(data=_serialize_asset(asset), msg=f"成功登记机台 [{asset.serial_no}]")


@router.get("/{asset_id}", summary="获取出厂机台详情")
def get_equipment_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    asset = EquipmentAssetService.get_asset(db, asset_id)
    if not asset:
        raise PLMException(code=20513, msg="出厂设备档案不存在")
    return success_response(data=_serialize_asset(asset))


@router.put("/{asset_id}", summary="更新机台档案信息")
def update_equipment_asset(
    asset_id: int,
    req: EquipmentAssetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    asset = EquipmentAssetService.update_asset(db, asset_id, req, user_id=current_user.username)
    return success_response(data=_serialize_asset(asset), msg="设备档案已更新")


@router.post("/{asset_id}/running-hours", summary="更新机台当前累计运行工时 (小时)")
def update_equipment_running_hours(
    asset_id: int,
    req: EquipmentRunningHoursUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:edit"))
):
    asset = EquipmentAssetService.update_running_hours(
        db, asset_id, req.running_hours, notes=req.notes, user_id=current_user.username
    )
    return success_response(data=_serialize_asset(asset), msg=f"工时已更新至 {asset.running_hours} 小时")


@router.get("/{asset_id}/health-analysis", summary="获取机台易损件寿命预警与维保雷达分析")
def get_equipment_health_analysis(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:view"))
):
    """
    递归展开出厂 MBOM 易损耗材，结合累计运行工时，实时计算磨损百分比、剩余安全寿命与推荐维保包
    """
    analysis = EquipmentAssetService.get_health_analysis(db, asset_id)
    return success_response(data=analysis.model_dump())


@router.delete("/{asset_id}", summary="删除/归档设备档案")
def delete_equipment_asset(
    asset_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("plm:bom:delete"))
):
    EquipmentAssetService.delete_asset(db, asset_id)
    return success_response(msg="设备档案已归档")
