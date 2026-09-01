from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.response import success_response
from app.models.user import User
from app.schemas.form_design import (
    FormDataRecordResponse,
    FormDataSubmitRequest,
    FormDesignCreate,
    FormDesignResponse,
    FormDesignUpdate,
)
from app.services.form_design_service import form_design_service

router = APIRouter(prefix="/forms", tags=["系统底座-动态表单设计器"])


@router.get("/templates/presets", summary="获取系统预置制造行业表单模板")
def get_preset_templates(
    current_user: User = Depends(get_current_user)
):
    """获取系统预置的典型制造表单模板（PLM 研发申请、ECN 工程变更、MES 打压质检）"""
    presets = form_design_service.get_preset_templates()
    return success_response(data=presets)


@router.get("", summary="获取表单设计列表（带搜索与分页）")
def get_form_list(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    keyword: Optional[str] = Query(None, description="搜索表单编码或名称"),
    category: Optional[str] = Query(None, description="所属分类: PLM, ERP, MES, BASE"),
    status: Optional[str] = Query(None, description="状态: DRAFT, PUBLISHED, ARCHIVED"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:view"))
):
    """获取表单设计列表"""
    res = form_design_service.get_form_list(
        db, page=page, size=size, keyword=keyword, category=category, status=status
    )
    items_out = [FormDesignResponse.model_validate(item).model_dump() for item in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.get("/{form_id}", summary="根据 ID 获取表单设计详情")
def get_form_detail(
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:view"))
):
    """获取指定表单的完整 JSON Schema 与配置"""
    form = form_design_service.get_form_by_id(db, form_id)
    return success_response(data=FormDesignResponse.model_validate(form).model_dump())


@router.get("/code/{form_code}", summary="根据编码获取表单设计详情")
def get_form_by_code(
    form_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """根据唯一编码获取表单配置"""
    form = form_design_service.get_form_by_code(db, form_code)
    return success_response(data=FormDesignResponse.model_validate(form).model_dump())


@router.post("", summary="创建新表单设计")
def create_form(
    req: FormDesignCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:create"))
):
    """创建新表单设计"""
    form = form_design_service.create_form(db, req, current_user=current_user.name or current_user.username)
    return success_response(data=FormDesignResponse.model_validate(form).model_dump(), msg="表单设计创建成功")


@router.put("/{form_id}", summary="更新表单设计配置")
def update_form(
    form_id: int,
    req: FormDesignUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:edit"))
):
    """更新已有表单设计配置"""
    form = form_design_service.update_form(db, form_id, req, current_user=current_user.name or current_user.username)
    return success_response(data=FormDesignResponse.model_validate(form).model_dump(), msg="表单设计保存成功")


@router.delete("/{form_id}", summary="删除表单设计（软删除）")
def delete_form(
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:delete"))
):
    """删除表单设计"""
    form_design_service.delete_form(db, form_id, current_user=current_user.name or current_user.username)
    return success_response(msg="表单已删除")


@router.post("/{form_id}/publish", summary="发布或下线表单设计")
def toggle_publish(
    form_id: int,
    publish: bool = Query(True, description="True 为发布，False 为撤回到草稿"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:publish"))
):
    """发布或下线表单"""
    form = form_design_service.publish_form(db, form_id, publish=publish, current_user=current_user.name or current_user.username)
    action_text = "发布" if publish else "下线撤回"
    return success_response(data=FormDesignResponse.model_validate(form).model_dump(), msg=f"表单已成功{action_text}")


@router.post("/{form_id}/copy", summary="复制表单为新副本")
def copy_form(
    form_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:create"))
):
    """快速复制表单副本"""
    new_form = form_design_service.copy_form(db, form_id, current_user=current_user.name or current_user.username)
    return success_response(data=FormDesignResponse.model_validate(new_form).model_dump(), msg="表单副本已生成")


@router.post("/{form_id}/data", summary="提交动态表单实体数据")
def submit_form_data(
    form_id: int,
    req: FormDataSubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:data"))
):
    """提交并收集动态表单填报数据"""
    record = form_design_service.submit_form_data(
        db, form_id, req, current_user=current_user.name or current_user.username
    )
    return success_response(data=FormDataRecordResponse.model_validate(record).model_dump(), msg="表单数据提交成功")


@router.get("/{form_id}/data", summary="获取指定表单已收集的历史填报数据")
def get_form_data_list(
    form_id: int,
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页条数"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("system:form:data"))
):
    """获取表单历史收集数据"""
    res = form_design_service.get_form_data_list(db, form_id, page=page, size=size)
    items_out = [FormDataRecordResponse.model_validate(item).model_dump() for item in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })
