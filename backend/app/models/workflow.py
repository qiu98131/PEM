from datetime import datetime

from sqlalchemy import JSON, BigInteger, Column, DateTime, String, Text

from app.models.base import BaseModel


class ProcessDefinition(BaseModel):
    """流程定义模型（存储可视化工作流节点的 JSON 拓扑配置与关联表单）"""
    __tablename__ = "mm_base_flow_process"

    process_code = Column(String(100), unique=True, index=True, nullable=False, comment="流程唯一编码，如 FLOW_PLM_RD_APPLY")
    process_name = Column(String(200), nullable=False, comment="流程名称，如 PLM 非标研发立项审批流")
    category = Column(String(50), default="PLM", nullable=False, comment="所属子系统: PLM, ERP, MES, BASE")
    form_id = Column(String(50), nullable=True, comment="关联绑定的动态表单设计 ID")
    form_code = Column(String(100), nullable=True, comment="关联表单编码")
    form_name = Column(String(200), nullable=True, comment="关联表单名称快照")
    description = Column(Text, nullable=True, comment="流程功能说明与流转指南")
    flow_schema = Column(JSON, nullable=False, default=dict, comment="流程节点树状拓扑配置（包含各级审批人、条件分支、表单权限）")
    version = Column(String(20), default="V1.0", nullable=False, comment="流程版本号")
    status = Column(String(20), default="DRAFT", nullable=False, comment="状态: DRAFT(草稿), PUBLISHED(已发布), DISABLED(停用)")
    icon = Column(String(50), default="Operation", nullable=True, comment="流程图标")


class ProcessInstance(BaseModel):
    """流程流转实例表（记录每一笔具体发起的审批单据状态）"""
    __tablename__ = "mm_base_flow_instance"

    instance_code = Column(String(100), unique=True, index=True, nullable=False, comment="实例流水号，如 INST_20260828_1001")
    process_id = Column(BigInteger, index=True, nullable=False, comment="关联流程定义 ID")
    process_code = Column(String(100), nullable=False, comment="流程编码快照")
    process_name = Column(String(200), nullable=False, comment="流程名称快照")
    category = Column(String(50), default="PLM", nullable=False, comment="所属分类")
    form_data_id = Column(BigInteger, nullable=True, comment="关联的动态表单提交数据 ID (mm_base_form_data.id)")
    form_data = Column(JSON, nullable=False, default=dict, comment="表单实体数据快照")
    title = Column(String(250), nullable=False, comment="实例标题，如 张工 发起的《PLM 非标研发申请》")
    initiator_id = Column(BigInteger, index=True, nullable=False, comment="发起人 User ID")
    initiator_name = Column(String(100), nullable=False, comment="发起人姓名")
    initiator_dept = Column(String(100), nullable=True, comment="发起人部门")
    current_node_id = Column(String(100), nullable=True, comment="当前停留节点 ID")
    current_node_name = Column(String(100), nullable=True, comment="当前节点名称")
    status = Column(String(30), default="RUNNING", nullable=False, index=True, comment="状态: RUNNING(流转中), PASSED(审批通过), REJECTED(已驳回), CANCELLED(已撤销)")
    start_time = Column(DateTime, default=datetime.now, nullable=False, comment="发起时间")
    end_time = Column(DateTime, nullable=True, comment="办结归档时间")


class ProcessTask(BaseModel):
    """流程审批任务明细表（记录各节点待办审批人与历史签批意见）"""
    __tablename__ = "mm_base_flow_task"

    instance_id = Column(BigInteger, index=True, nullable=False, comment="关联流程实例 ID")
    process_id = Column(BigInteger, nullable=False, comment="流程定义 ID")
    node_id = Column(String(100), nullable=False, comment="节点 ID")
    node_name = Column(String(100), nullable=False, comment="节点名称，如 研发室主任审批")
    node_type = Column(String(50), default="APPROVER", nullable=False, comment="节点类型: START, APPROVER, COND_BRANCH, NOTIFIER, END")
    assignee_id = Column(BigInteger, index=True, nullable=False, comment="待办处理人 User ID")
    assignee_name = Column(String(100), nullable=False, comment="待办处理人姓名")
    status = Column(String(30), default="PENDING", nullable=False, index=True, comment="状态: PENDING(待审批), AGREED(已同意), REJECTED(已驳回), TRANSFERRED(已转办), CC_READ(抄送已阅)")
    action = Column(String(50), nullable=True, comment="审批动作: SUBMIT, PASS, REJECT, TRANSFER, CANCEL")
    comment = Column(Text, nullable=True, comment="审批意见或驳回原因")
    claim_time = Column(DateTime, nullable=True, comment="签收时间")
    finish_time = Column(DateTime, nullable=True, comment="完成时间")
    dingtalk_todo_id = Column(String(100), nullable=True, index=True, comment="绑定的钉钉待办任务ID (DingTalk Todo TaskID)")
