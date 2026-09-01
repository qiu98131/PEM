from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user, require_permission
from app.core.exceptions import BasePlatformException
from app.core.response import success_response
from app.models.user import User
from app.schemas.workflow import (
    ProcessDefinitionCreate,
    ProcessDefinitionOut,
    ProcessDefinitionUpdate,
    ProcessInstanceOut,
    ProcessInstanceStart,
    ProcessTaskApprove,
    ProcessTaskOut,
)
from app.services.workflow_service import workflow_service

router = APIRouter(prefix="/workflow", tags=["系统底座-工作流引擎"])


# ================= 1. 流程定义管理 =================
@router.get("/process", summary="多维分页查询流程定义")
def get_processes(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    category: Optional[str] = Query(None, description="所属子系统: PLM, ERP, MES, BASE"),
    status: Optional[str] = Query(None, description="状态: DRAFT, PUBLISHED, DISABLED"),
    keyword: Optional[str] = Query(None, description="搜索名称/编码/描述"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:view"))
):
    res = workflow_service.get_process_list(db, page, size, category, status, keyword)
    items_out = [ProcessDefinitionOut.model_validate(item).model_dump() for item in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.get("/process/{process_id}", summary="获取流程定义详情")
def get_process_detail(
    process_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:view"))
):
    obj = workflow_service.get_process_by_id(db, process_id)
    if not obj:
        raise BasePlatformException(10040, "流程定义不存在")
    return success_response(data=ProcessDefinitionOut.model_validate(obj).model_dump())


@router.post("/process", summary="创建流程定义")
def create_process(
    data: ProcessDefinitionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:create"))
):
    try:
        obj = workflow_service.create_process(db, data, current_user)
        return success_response(data=ProcessDefinitionOut.model_validate(obj).model_dump(), msg="流程定义创建成功")
    except ValueError as e:
        raise BasePlatformException(10041, str(e))


@router.put("/process/{process_id}", summary="更新流程定义")
def update_process(
    process_id: int,
    data: ProcessDefinitionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:edit"))
):
    try:
        obj = workflow_service.update_process(db, process_id, data, current_user)
        return success_response(data=ProcessDefinitionOut.model_validate(obj).model_dump(), msg="流程定义更新成功")
    except ValueError as e:
        raise BasePlatformException(10042, str(e))


@router.delete("/process/{process_id}", summary="删除流程定义")
def delete_process(
    process_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:delete"))
):
    try:
        workflow_service.delete_process(db, process_id)
        return success_response(msg="流程定义已删除")
    except ValueError as e:
        raise BasePlatformException(10043, str(e))


@router.post("/process/{process_id}/publish", summary="发布/停用流程定义")
def publish_process(
    process_id: int,
    publish: bool = Query(True, description="True为发布上线，False为停用草稿"),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:publish"))
):
    try:
        obj = workflow_service.publish_process(db, process_id, publish)
        msg = "流程已成功发布上线！" if publish else "流程已设为草稿停用"
        return success_response(data=ProcessDefinitionOut.model_validate(obj).model_dump(), msg=msg)
    except ValueError as e:
        raise BasePlatformException(10044, str(e))


@router.post("/process/{process_id}/duplicate", summary="复制流程副本")
def duplicate_process(
    process_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission("workflow:process:create"))
):
    try:
        obj = workflow_service.duplicate_process(db, process_id, current_user)
        return success_response(data=ProcessDefinitionOut.model_validate(obj).model_dump(), msg="已成功复制流程副本")
    except ValueError as e:
        raise BasePlatformException(10045, str(e))


# ================= 2. 流程实例发起与流转 =================
@router.post("/instance/start", summary="发起新的流程审批实例")
def start_instance(
    data: ProcessInstanceStart,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        obj = workflow_service.start_instance(db, data, current_user)
        return success_response(data=ProcessInstanceOut.model_validate(obj).model_dump(), msg="流程申请已成功发起！")
    except ValueError as e:
        raise BasePlatformException(10046, str(e))


@router.post("/instance/{instance_id}/cancel", summary="发起人撤销流程实例")
def cancel_instance(
    instance_id: int,
    comment: Optional[str] = Query(None, description="撤销原因"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        workflow_service.cancel_instance(db, instance_id, current_user, comment)
        return success_response(msg="流程实例已成功撤回")
    except ValueError as e:
        raise BasePlatformException(10047, str(e))


@router.get("/instance/{instance_id}/timeline", summary="获取实例详情与流转时间轴")
def get_instance_timeline(
    instance_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        res = workflow_service.get_instance_timeline(db, instance_id, current_user)
        return success_response(data={
            "instance": ProcessInstanceOut.model_validate(res["instance"]).model_dump(),
            "process": ProcessDefinitionOut.model_validate(res["process"]).model_dump(),
            "tasks": [ProcessTaskOut.model_validate(t).model_dump() for t in res["tasks"]],
            "current_task": ProcessTaskOut.model_validate(res["current_task"]).model_dump() if res["current_task"] else None,
            "node_permissions": res["node_permissions"]
        })
    except ValueError as e:
        raise BasePlatformException(10048, str(e))


# ================= 3. 审批工作台任务中心 =================
@router.get("/tasks/todo", summary="获取待我审批的任务列表")
def get_todo_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None, description="搜索标题/流程名/发起人/节点名"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    res = workflow_service.get_todo_tasks(db, current_user.id, page, size, keyword)
    items_out = [ProcessTaskOut.model_validate(t).model_dump() for t in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.get("/tasks/done", summary="获取我已处理的审批任务")
def get_done_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None, description="搜索标题/流程名/发起人/节点名"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    res = workflow_service.get_done_tasks(db, current_user.id, page, size, keyword)
    items_out = [ProcessTaskOut.model_validate(t).model_dump() for t in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.get("/tasks/my-instances", summary="获取我发起的流程列表")
def get_my_instances(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    status: Optional[str] = Query(None, description="实例状态: RUNNING, PASSED, REJECTED, CANCELLED"),
    keyword: Optional[str] = Query(None, description="搜索标题/编码/流程名称"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    res = workflow_service.get_my_instances(db, current_user.id, page, size, status, keyword)
    items_out = [ProcessInstanceOut.model_validate(i).model_dump() for i in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.get("/tasks/cc", summary="获取抄送给我的待阅任务")
def get_cc_tasks(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = Query(None, description="搜索标题/流程名/发起人"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    res = workflow_service.get_cc_tasks(db, current_user.id, page, size, keyword)
    items_out = [ProcessTaskOut.model_validate(t).model_dump() for t in res["items"]]
    return success_response(data={
        "items": items_out,
        "total": res["total"],
        "page": res["page"],
        "size": res["size"]
    })


@router.post("/tasks/{task_id}/approve", summary="执行审批流转操作（同意/驳回/转办）")
def approve_task(
    task_id: int,
    data: ProcessTaskApprove,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        res = workflow_service.approve_task(
            db=db,
            task_id=task_id,
            data=data,
            user=current_user
        )
        return success_response(data=res, msg=res["msg"])
    except ValueError as e:
        raise BasePlatformException(10049, str(e))
