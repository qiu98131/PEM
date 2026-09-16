"""ERP 业务模块路由聚合"""
from fastapi import APIRouter

from app.api.v1 import (
    orders,
    partners,
    projects,
    shipping,
    stock_movements,
)

router = APIRouter()

router.include_router(orders.router)
router.include_router(projects.router)
router.include_router(partners.router)
router.include_router(stock_movements.router)
router.include_router(shipping.router)


