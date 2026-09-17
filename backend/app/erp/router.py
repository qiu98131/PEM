"""ERP 业务模块路由聚合"""
from fastapi import APIRouter

from app.api.v1 import (
    cost,
    mps,
    mrp,
    orders,
    partners,
    projects,
    purchase,
    shipping,
    stock_movements,
    subcontract,
)

router = APIRouter()

router.include_router(orders.router)
router.include_router(projects.router)
router.include_router(partners.router)
router.include_router(stock_movements.router)
router.include_router(shipping.router)
router.include_router(mps.router, prefix="/mps")
router.include_router(mrp.router, prefix="/mrp")
router.include_router(purchase.router, prefix="/purchase")
router.include_router(subcontract.router, prefix="/subcontract")
router.include_router(cost.router, prefix="/cost")




