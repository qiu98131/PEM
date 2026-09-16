"""PLM 业务模块路由聚合"""
from fastapi import APIRouter

from app.api.v1 import (
    boms,
    documents,
    ecn,
    equipments,
    materials,
    routings,
    service_kits,
    tech_notices,
)

router = APIRouter()

router.include_router(materials.router)
router.include_router(documents.router)
router.include_router(boms.router)
router.include_router(routings.router)
router.include_router(ecn.router)
router.include_router(service_kits.router)
router.include_router(equipments.router)
router.include_router(tech_notices.router)
