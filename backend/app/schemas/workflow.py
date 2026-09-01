from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ================= 流程定义 Schemas =================
class ProcessDefinitionBase(BaseModel):
    process_code: str = Field(..., description="流程唯一编码")
    process_name: str = Field(..., description="流程名称")
    category: str = Field("PLM", description="所属子系统/分类: PLM, ERP, MES, BASE")
    form_id: Optional[str] = Field(None, description="关联绑定的动态表单设计 ID")
    form_code: Optional[str] = Field(None, description="关联表单编码")
    form_name: Optional[str] = Field(None, description="关联表单名称快照")
    description: Optional[str] = Field(None, description="流程说明")
    flow_schema: Dict[str, Any] = Field(default_factory=dict, description="流程拓扑节点配置")
    version: str = Field("V1.0", description="版本号")
    status: str = Field("DRAFT", description="状态: DRAFT, PUBLISHED, DISABLED")
    icon: Optional[str] = Field("Operation", description="图标")


class ProcessDefinitionCreate(ProcessDefinitionBase):
    pass


class ProcessDefinitionUpdate(BaseModel):
    process_name: Optional[str] = None
    category: Optional[str] = None
    form_id: Optional[str] = None
    form_code: Optional[str] = None
    form_name: Optional[str] = None
    description: Optional[str] = None
    flow_schema: Optional[Dict[str, Any]] = None
    version: Optional[str] = None
    status: Optional[str] = None
    icon: Optional[str] = None


class ProcessDefinitionOut(ProcessDefinitionBase):
    id: int
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    updated_by: Optional[str] = None

    class Config:
        from_attributes = True


class ProcessDefinitionPageResult(BaseModel):
    items: List[ProcessDefinitionOut]
    total: int
    page: int
    size: int


# ================= 流程流转实例 Schemas =================
class ProcessInstanceStart(BaseModel):
    process_id: int = Field(..., description="流程定义 ID")
    form_data: Dict[str, Any] = Field(default_factory=dict, description="填报的表单业务数据")
    title: Optional[str] = Field(None, description="实例自定义标题（为空时自动按规则生成）")


class ProcessInstanceOut(BaseModel):
    id: int
    instance_code: str
    process_id: int
    process_code: str
    process_name: str
    category: str
    form_data_id: Optional[int] = None
    form_data: Dict[str, Any]
    title: str
    initiator_id: int
    initiator_name: str
    initiator_dept: Optional[str] = None
    current_node_id: Optional[str] = None
    current_node_name: Optional[str] = None
    status: str
    start_time: datetime
    end_time: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class ProcessInstancePageResult(BaseModel):
    items: List[ProcessInstanceOut]
    total: int
    page: int
    size: int


# ================= 审批任务 Schemas =================
class ProcessTaskApprove(BaseModel):
    action: str = Field(..., description="审批动作: PASS(同意), REJECT(驳回), TRANSFER(转办), CANCEL(撤回)")
    comment: Optional[str] = Field(None, description="审批意见或驳回原因")
    transfer_user_id: Optional[int] = Field(None, description="转办目标人员 ID (当 action=TRANSFER 时必填)")
    updated_form_data: Optional[Dict[str, Any]] = Field(None, description="节点可编辑字段更新的数据")


class ProcessTaskOut(BaseModel):
    id: int
    instance_id: int
    process_id: int
    node_id: str
    node_name: str
    node_type: str
    assignee_id: int
    assignee_name: str
    status: str
    action: Optional[str] = None
    comment: Optional[str] = None
    claim_time: Optional[datetime] = None
    finish_time: Optional[datetime] = None
    created_at: datetime
    # 扩展包含流程信息方便列表展示
    instance_title: Optional[str] = None
    instance_code: Optional[str] = None
    initiator_name: Optional[str] = None
    process_name: Optional[str] = None
    category: Optional[str] = None

    class Config:
        from_attributes = True


class ProcessTaskPageResult(BaseModel):
    items: List[ProcessTaskOut]
    total: int
    page: int
    size: int


# ================= 实例详情与时间线 Schemas =================
class ProcessTimelineOut(BaseModel):
    instance: ProcessInstanceOut
    process: ProcessDefinitionOut
    tasks: List[ProcessTaskOut]
    current_task: Optional[ProcessTaskOut] = None
    node_permissions: Dict[str, str] = Field(default_factory=dict, description="当前用户在当前节点的字段权限字典: field -> READONLY/EDIT/HIDDEN")
