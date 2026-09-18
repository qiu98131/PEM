"""MES 业务模块路由聚合"""
from fastapi import APIRouter

from app.api.v1 import (
    commissioning,
    mes_dispatch,
    pressure_test,
    work_orders,
)

router = APIRouter()

router.include_router(work_orders.router)
router.include_router(pressure_test.router)
router.include_router(commissioning.router)
router.include_router(mes_dispatch.router)


