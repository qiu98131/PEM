from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.codegen import CodegenGenerateRequest
from app.services.codegen_service import codegen_service

router = APIRouter(prefix="/codegen", tags=["系统底座-代码生成器"])


@router.get("/tables", summary="获取数据库所有物理表清单")
def get_tables(
    keyword: Optional[str] = Query(None, description="搜索表名或表中文注释"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:codegen:view"))
):
    """获取数据库所有物理表清单（供生成器选择）"""
    tables = codegen_service.get_database_tables(db, keyword=keyword)
    return success_response(data=tables)


@router.get("/table/{table_name}", summary="获取指定表的字段元数据与智能配置")
def get_table_meta(
    table_name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:codegen:view"))
):
    """获取指定表的字段元数据与智能配置"""
    try:
        meta = codegen_service.get_table_meta(db, table_name)
        return success_response(data=meta)
    except Exception as e:
        raise BasePlatformException(10020, f"解析表元数据失败: {str(e)}")


@router.post("/preview", summary="在线多文件代码生成预览")
def preview_codes(
    req: CodegenGenerateRequest,
    current_user: User = Depends(require_permission("system:codegen:view"))
):
    """在线多文件代码生成预览"""
    try:
        files = codegen_service.render_codes(req)
        return success_response(data=files)
    except Exception as e:
        raise BasePlatformException(10021, f"代码预览渲染失败: {str(e)}")


@router.post("/download", summary="打包下载生成的前后端代码 ZIP")
def download_codes(
    req: CodegenGenerateRequest,
    current_user: User = Depends(require_permission("system:codegen:generate"))
):
    """打包下载生成的前后端代码 ZIP 源码压缩包"""
    try:
        zip_buf = codegen_service.generate_zip(req)
        filename = f"{req.module_name}_codegen.zip"
        return Response(
            content=zip_buf.getvalue(),
            media_type="application/zip",
            headers={"Content-Disposition": f"attachment; filename={filename}"}
        )
    except Exception as e:
        raise BasePlatformException(10022, f"生成 ZIP 压缩包失败: {str(e)}")


@router.post("/apply", summary="一键直接将代码安全写入本地工程源码")
def apply_to_project(
    req: CodegenGenerateRequest,
    current_user: User = Depends(require_permission("system:codegen:generate"))
):
    """一键直接将代码安全写入本地工程源码（智能保护 CUSTOM 区域）"""
    try:
        # 获取项目根目录 (backend 的上层目录)
        project_root = Path(__file__).resolve().parent.parent.parent.parent.parent
        res = codegen_service.apply_to_project(req, str(project_root))
        return success_response(data=res, msg=res["msg"])
    except Exception as e:
        raise BasePlatformException(10023, f"应用生成代码失败: {str(e)}")
