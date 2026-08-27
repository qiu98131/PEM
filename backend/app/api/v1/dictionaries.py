from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.dictionary import (
    DictionaryDataCreate,
    DictionaryDataPageResult,
    DictionaryDataUpdate,
    DictionaryOptionItem,
    DictionaryTypeCreate,
    DictionaryTypeUpdate,
)
from app.services.dictionary_service import dictionary_service

router = APIRouter(prefix="/dictionaries", tags=["系统管理-数据字典"])


# ==================== 1. 字典类型/分类接口 ====================
@router.get("/types/tree", summary="获取字典分类/类型树形列表")
def get_type_tree(
    keyword: Optional[str] = Query(None, description="搜索分类或字典名称/编码"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:view"))
):
    """获取字典分类树形列表（左侧导航树）"""
    tree = dictionary_service.get_type_tree(db, keyword=keyword)
    return success_response(data=tree)


@router.post("/types", summary="新建字典类型/分类")
def create_type(
    data: DictionaryTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:create"))
):
    """新建字典分类或字典类型"""
    try:
        t = dictionary_service.create_type(db, data)
        return success_response(data=t, msg="字典类型创建成功")
    except ValueError as e:
        raise BasePlatformException(10010, str(e))


@router.put("/types/{type_id}", summary="修改字典类型/分类")
def update_type(
    type_id: int,
    data: DictionaryTypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:edit"))
):
    """修改字典分类或字典类型"""
    try:
        t = dictionary_service.update_type(db, type_id, data)
        return success_response(data=t, msg="字典类型修改成功")
    except ValueError as e:
        raise BasePlatformException(10011, str(e))


@router.delete("/types/{type_id}", summary="删除字典类型/分类")
def delete_type(
    type_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:delete"))
):
    """删除字典类型（级联软删除下属字典数据项）"""
    try:
        dictionary_service.delete_type(db, type_id)
        return success_response(msg="字典类型已删除")
    except ValueError as e:
        raise BasePlatformException(10012, str(e))


# ==================== 2. 字典数据项接口 ====================
@router.get("/data", response_model=DictionaryDataPageResult, summary="分页获取字典数据项列表")
def get_data_page(
    type_id: Optional[int] = Query(None, description="字典类型ID"),
    type_code: Optional[str] = Query(None, description="字典类型编码"),
    keyword: Optional[str] = Query(None, description="搜索标签名称/存储值"),
    status: Optional[int] = Query(None, description="状态: 1启用 0停用"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=200, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:view"))
):
    """分页获取字典数据项列表"""
    res = dictionary_service.get_data_page(
        db=db,
        type_id=type_id,
        type_code=type_code,
        keyword=keyword,
        status=status,
        page=page,
        size=size
    )
    return res


@router.get("/data/tree", summary="获取树形字典数据项结构")
def get_data_tree(
    type_id: Optional[int] = Query(None, description="字典类型ID"),
    type_code: Optional[str] = Query(None, description="字典类型编码"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:view"))
):
    """获取多级树形字典数据项结构（用于树形字典）"""
    tree = dictionary_service.get_data_tree(db, type_id=type_id, type_code=type_code)
    return success_response(data=tree)


@router.post("/data", summary="新建字典数据项")
def create_data(
    data: DictionaryDataCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:create"))
):
    """新建字典数据项"""
    try:
        item = dictionary_service.create_data(db, data)
        return success_response(data=item, msg="字典数据项创建成功")
    except ValueError as e:
        raise BasePlatformException(10013, str(e))


@router.put("/data/{data_id}", summary="修改字典数据项")
def update_data(
    data_id: int,
    data: DictionaryDataUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:edit"))
):
    """修改字典数据项"""
    try:
        item = dictionary_service.update_data(db, data_id, data)
        return success_response(data=item, msg="字典数据项修改成功")
    except ValueError as e:
        raise BasePlatformException(10014, str(e))


@router.delete("/data/{data_id}", summary="删除字典数据项")
def delete_data(
    data_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:dictionary:delete"))
):
    """删除字典数据项（软删除）"""
    try:
        dictionary_service.delete_data(db, data_id)
        return success_response(msg="字典数据项已删除")
    except ValueError as e:
        raise BasePlatformException(10015, str(e))


# ==================== 3. 业务端下拉快速读取公共接口 ====================
@router.get("/options/{type_code}", response_model=List[DictionaryOptionItem], summary="根据字典编码快速获取下拉选项")
def get_options_by_type_code(
    type_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """供前端 Select 下拉框一键绑定的快速读取接口（仅返回启用的项）"""
    return dictionary_service.get_options_by_type_code(db, type_code)


@router.get("/batch-options", summary="批量获取多个字典的下拉选项")
def batch_get_options(
    codes: str = Query(..., description="逗号分隔的字典编码，如: plm_material_type,sys_unit"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """批量获取多个字典下拉项，减少前端并发请求"""
    code_list = [c.strip() for c in codes.split(",") if c.strip()]
    data = dictionary_service.batch_get_options(db, code_list)
    return success_response(data=data)
