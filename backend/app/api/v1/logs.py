from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.log import (
    LoginLogPageResult,
    LogStatsOut,
    OperationLogOut,
    OperationLogPageResult,
)
from app.services.log_service import log_service

router = APIRouter(prefix="/logs", tags=["系统底座-日志与审计"])


# ==================== 1. 业务操作日志接口 ====================
@router.get("/operations", response_model=OperationLogPageResult, summary="多维分页查询操作日志")
def get_operations(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=200, description="每页条数"),
    module: Optional[str] = Query(None, description="所属模块"),
    business_type: Optional[str] = Query(None, description="操作类型: INSERT, UPDATE, DELETE..."),
    status: Optional[int] = Query(None, description="状态: 1成功 0失败"),
    operator_name: Optional[str] = Query(None, description="操作人姓名"),
    keyword: Optional[str] = Query(None, description="模糊搜索关键字"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:view"))
):
    """多维分页查询业务操作日志"""
    return log_service.get_operations_page(
        db=db,
        page=page,
        size=size,
        module=module,
        business_type=business_type,
        status=status,
        operator_name=operator_name,
        keyword=keyword,
        start_time=start_time,
        end_time=end_time
    )


@router.get("/operations/{log_id}", response_model=OperationLogOut, summary="获取操作日志详情")
def get_operation_by_id(
    log_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:view"))
):
    """获取指定操作日志详情（查看完整请求与响应内容）"""
    try:
        data = log_service.get_operation_by_id(db, log_id)
        return data
    except ValueError as e:
        raise BasePlatformException(10030, str(e))


@router.post("/operations/batch-delete", summary="批量删除操作日志")
def batch_delete_operations(
    ids: List[int] = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:delete"))
):
    """批量软删除操作日志"""
    count = log_service.batch_delete_operations(db, ids)
    return success_response(data={"deleted_count": count}, msg=f"成功删除 {count} 条操作日志")


@router.delete("/operations/clear", summary="一键清空所有操作日志")
def clear_operations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:delete"))
):
    """一键清空历史操作日志"""
    count = log_service.clear_operations(db)
    return success_response(data={"cleared_count": count}, msg="历史操作日志已全部清空")


# ==================== 2. 登录与安全日志接口 ====================
@router.get("/logins", response_model=LoginLogPageResult, summary="分页查询系统登录日志")
def get_logins(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=200, description="每页条数"),
    username: Optional[str] = Query(None, description="登录账号/姓名"),
    login_type: Optional[str] = Query(None, description="登录方式"),
    status: Optional[int] = Query(None, description="登录状态: 1成功 0失败"),
    start_time: Optional[datetime] = Query(None, description="开始时间"),
    end_time: Optional[datetime] = Query(None, description="结束时间"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:view"))
):
    """分页查询系统登录与免登审计日志"""
    return log_service.get_logins_page(
        db=db,
        page=page,
        size=size,
        username=username,
        login_type=login_type,
        status=status,
        start_time=start_time,
        end_time=end_time
    )


@router.post("/logins/batch-delete", summary="批量删除登录日志")
def batch_delete_logins(
    ids: List[int] = Body(..., embed=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:delete"))
):
    """批量软删除登录日志"""
    count = log_service.batch_delete_logins(db, ids)
    return success_response(data={"deleted_count": count}, msg=f"成功删除 {count} 条登录日志")


@router.delete("/logins/clear", summary="一键清空所有登录日志")
def clear_logins(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:delete"))
):
    """一键清空历史登录日志"""
    count = log_service.clear_logins(db)
    return success_response(data={"cleared_count": count}, msg="历史登录日志已全部清空")


# ==================== 3. 统计看板汇总 ====================
@router.get("/stats", response_model=LogStatsOut, summary="获取今日日志统计指标")
def get_log_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:log:view"))
):
    """获取今日操作与登录指标统计"""
    data = log_service.get_log_stats(db)
    return data
