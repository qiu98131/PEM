"""ERP 业务领域业务逻辑服务聚合导出"""
from app.services.partner_service import PartnerService, partner_service
from app.services.project_service import ProjectService, project_service
from app.services.stock_movement_service import (
    StockMovementService,
    stock_movement_service,
)

__all__ = [
    "ProjectService",
    "project_service",
    "PartnerService",
    "partner_service",
    "StockMovementService",
    "stock_movement_service",
]
