import json
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.organize import Organize, Role, UserRole
from app.models.user import User
from app.models.workflow import ProcessDefinition, ProcessInstance, ProcessTask
from app.schemas.workflow import (
    ProcessDefinitionCreate,
    ProcessDefinitionUpdate,
    ProcessInstanceStart,
    ProcessTaskApprove,
)
from app.services.dingtalk_service import dingtalk_service
from app.services.message_service import message_service

logger = logging.getLogger(__name__)


class WorkflowService:
    # ================= 1. 流程定义管理 =================
    @staticmethod
    def get_process_list(
        db: Session,
        page: int = 1,
        size: int = 20,
        category: Optional[str] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """多维分页查询流程模型列表"""
        query = db.query(ProcessDefinition).filter(ProcessDefinition.is_deleted == False)

        if category:
            query = query.filter(ProcessDefinition.category == category)
        if status:
            query = query.filter(ProcessDefinition.status == status)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    ProcessDefinition.process_name.ilike(kw),
                    ProcessDefinition.process_code.ilike(kw),
                    ProcessDefinition.description.ilike(kw),
                    ProcessDefinition.form_name.ilike(kw)
                )
            )

        total = query.count()
        items = query.order_by(ProcessDefinition.id.desc()).offset((page - 1) * size).limit(size).all()
        return {"items": items, "total": total, "page": page, "size": size}

    @staticmethod
    def get_process_by_id(db: Session, process_id: int) -> Optional[ProcessDefinition]:
        """获取流程定义详情"""
        return db.query(ProcessDefinition).filter(
            ProcessDefinition.id == process_id,
            ProcessDefinition.is_deleted == False
        ).first()

    @staticmethod
    def create_process(db: Session, data: ProcessDefinitionCreate, user: Optional[User] = None) -> ProcessDefinition:
        """创建新流程模型"""
        exists = db.query(ProcessDefinition).filter(
            ProcessDefinition.process_code == data.process_code,
            ProcessDefinition.is_deleted == False
        ).first()
        if exists:
            raise ValueError(f"流程编码 [{data.process_code}] 已存在，请更换编码")

        obj = ProcessDefinition(
            process_code=data.process_code,
            process_name=data.process_name,
            category=data.category,
            form_id=data.form_id,
            form_code=data.form_code,
            form_name=data.form_name,
            description=data.description,
            flow_schema=data.flow_schema or {},
            version=data.version or "V1.0",
            status=data.status or "DRAFT",
            icon=data.icon or "Operation",
            created_by=user.name if user else "admin"
        )
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @staticmethod
    def update_process(db: Session, process_id: int, data: ProcessDefinitionUpdate, user: Optional[User] = None) -> ProcessDefinition:
        """修改流程模型"""
        obj = WorkflowService.get_process_by_id(db, process_id)
        if not obj:
            raise ValueError("流程定义不存在")

        update_data = data.model_dump(exclude_unset=True)
        for k, v in update_data.items():
            setattr(obj, k, v)
        obj.updated_by = user.name if user else "admin"
        obj.updated_at = datetime.now()

        db.commit()
        db.refresh(obj)
        return obj

    @staticmethod
    def delete_process(db: Session, process_id: int) -> bool:
        """软删除流程模型"""
        obj = WorkflowService.get_process_by_id(db, process_id)
        if not obj:
            raise ValueError("流程定义不存在")
        obj.is_deleted = True
        db.commit()
        return True

    @staticmethod
    def publish_process(db: Session, process_id: int, publish: bool = True) -> ProcessDefinition:
        """发布或下线流程模型"""
        obj = WorkflowService.get_process_by_id(db, process_id)
        if not obj:
            raise ValueError("流程定义不存在")
        obj.status = "PUBLISHED" if publish else "DRAFT"
        obj.updated_at = datetime.now()
        db.commit()
        db.refresh(obj)
        return obj

    @staticmethod
    def duplicate_process(db: Session, process_id: int, user: Optional[User] = None) -> ProcessDefinition:
        """复制流程模型副本"""
        src = WorkflowService.get_process_by_id(db, process_id)
        if not src:
            raise ValueError("源流程定义不存在")

        timestamp = int(datetime.now().timestamp() * 1000)
        new_code = f"{src.process_code}_COPY_{timestamp % 10000}"

        copied = ProcessDefinition(
            process_code=new_code,
            process_name=f"{src.process_name} (副本)",
            category=src.category,
            form_id=src.form_id,
            form_code=src.form_code,
            form_name=src.form_name,
            description=src.description,
            flow_schema=json.loads(json.dumps(src.flow_schema)),
            version="V1.0",
            status="DRAFT",
            icon=src.icon,
            created_by=user.name if user else "admin"
        )
        db.add(copied)
        db.commit()
        db.refresh(copied)
        return copied

    # ================= 2. 流程流转执行引擎 =================
    @staticmethod
    def _evaluate_condition(cond: Dict[str, Any], form_data: Dict[str, Any]) -> bool:
        """评估单个条件分支是否成立"""
        field = cond.get("field")
        op = cond.get("operator", "==")
        target_val = cond.get("value")

        if not field:
            return True

        actual_val = form_data.get(field)
        if actual_val is None:
            return False

        try:
            # 数值类型比较转换
            if isinstance(target_val, (int, float)) or (isinstance(target_val, str) and target_val.replace('.', '', 1).isdigit()):
                num_actual = float(actual_val)
                num_target = float(target_val)
                if op == ">=":
                    return num_actual >= num_target
                elif op == "<=":
                    return num_actual <= num_target
                elif op == ">":
                    return num_actual > num_target
                elif op == "<":
                    return num_actual < num_target
                elif op in ("==", "="):
                    return num_actual == num_target
                elif op in ("!=", "<>"):
                    return num_actual != num_target
            
            # 字符串比较
            str_actual = str(actual_val).strip()
            str_target = str(target_val).strip()
            if op in ("==", "="):
                return str_actual == str_target
            elif op in ("!=", "<>"):
                return str_actual != str_target
            elif op == "contains":
                return str_target in str_actual
        except Exception as e:
            logger.warning(f"条件评估异常: {field} {op} {target_val}, actual={actual_val}, error={e}")
            return False

        return False

    @staticmethod
    def _find_node_in_schema(schema: Dict[str, Any], target_nid: str) -> Optional[Dict[str, Any]]:
        """在流程 Schema 中查找指定 ID 的节点定义（兼容 Graph 与 Tree）"""
        if not schema:
            return None
        # 1. Graph 结构 (JNPF 2D)
        if "nodes" in schema:
            for n in schema.get("nodes") or []:
                if n.get("id") == target_nid or n.get("nodeId") == target_nid:
                    node_copy = dict(n)
                    node_copy["nodeId"] = n.get("id") or n.get("nodeId")
                    node_copy["nodeName"] = n.get("name") or n.get("nodeName")
                    return node_copy
            return None

        # 2. Tree 树状结构
        def _rec(root: Dict[str, Any]) -> Optional[Dict[str, Any]]:
            if not root:
                return None
            if root.get("nodeId") == target_nid or root.get("id") == target_nid:
                return root
            for branch in root.get("conditionNodes") or []:
                found = _rec(branch) or _rec(branch.get("childNode"))
                if found:
                    return found
            return _rec(root.get("childNode"))

        return _rec(schema)

    @staticmethod
    def _find_next_node(schema: Dict[str, Any], current_node: Optional[Dict[str, Any]], form_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """根据当前节点与表单数据，寻找下一个生效节点（兼容 Graph 连线与 Tree 条件分支）"""
        if not schema:
            return None

        # 1. Graph 结构 (JNPF 2D)
        if "nodes" in schema and "lines" in schema:
            current_id = current_node.get("id") or current_node.get("nodeId") if current_node else "node_start"
            nodes = { (n.get("id") or n.get("nodeId")): n for n in schema.get("nodes", []) }
            lines = schema.get("lines", [])

            # 寻找从 current_node 出发的所有连线
            outgoing_lines = [line for line in lines if (line.get("from") == current_id or line.get("fromNodeId") == current_id)]
            if not outgoing_lines:
                return None

            first_target_id = outgoing_lines[0].get("to") or outgoing_lines[0].get("toNodeId")
            target_node = nodes.get(first_target_id)

            # 若连到 DECISION 决策节点
            if target_node and target_node.get("type") == "DECISION":
                dec_outgoing = [line for line in lines if (line.get("from") == target_node.get("id") or line.get("fromNodeId") == target_node.get("id"))]
                matched_line = None
                default_line = None
                for line in dec_outgoing:
                    if line.get("isDefault"):
                        default_line = line
                    conditions = line.get("conditions") or []
                    if conditions:
                        match_all = True
                        for c in conditions:
                            if not WorkflowService._evaluate_condition(c, form_data):
                                match_all = False
                                break
                        if match_all:
                            matched_line = line
                            break
                selected_line = matched_line or default_line or (dec_outgoing[0] if dec_outgoing else None)
                if selected_line:
                    next_id = selected_line.get("to") or selected_line.get("toNodeId")
                    next_raw = nodes.get(next_id)
                    if next_raw:
                        n_copy = dict(next_raw)
                        n_copy["nodeId"] = next_raw.get("id") or next_raw.get("nodeId")
                        n_copy["nodeName"] = next_raw.get("name") or next_raw.get("nodeName")
                        return n_copy
                return None

            # 多连线带条件评估
            if len(outgoing_lines) > 1:
                matched_line = None
                default_line = None
                for line in outgoing_lines:
                    if line.get("isDefault"):
                        default_line = line
                    conditions = line.get("conditions") or []
                    if conditions:
                        match_all = True
                        for c in conditions:
                            if not WorkflowService._evaluate_condition(c, form_data):
                                match_all = False
                                break
                        if match_all:
                            matched_line = line
                            break
                selected_line = matched_line or default_line or outgoing_lines[0]
                next_id = selected_line.get("to") or selected_line.get("toNodeId")
            else:
                next_id = outgoing_lines[0].get("to") or outgoing_lines[0].get("toNodeId")

            next_raw = nodes.get(next_id)
            if next_raw:
                n_copy = dict(next_raw)
                n_copy["nodeId"] = next_raw.get("id") or next_raw.get("nodeId")
                n_copy["nodeName"] = next_raw.get("name") or next_raw.get("nodeName")
                return n_copy
            return None

        # 2. Tree 树状结构
        if not current_node:
            return None
        condition_nodes = current_node.get("conditionNodes") or []
        if condition_nodes:
            sorted_branches = sorted(condition_nodes, key=lambda b: b.get("properties", {}).get("priority", 99))
            for branch in sorted_branches:
                props = branch.get("properties") or {}
                if props.get("isDefault"):
                    return branch.get("childNode") or current_node.get("childNode")

                conditions = props.get("conditions") or []
                match_all = True
                for cond in conditions:
                    if not WorkflowService._evaluate_condition(cond, form_data):
                        match_all = False
                        break
                if match_all and len(conditions) > 0:
                    return branch.get("childNode") or current_node.get("childNode")

        return current_node.get("childNode")

    @staticmethod
    def _resolve_node_assignees(node: Dict[str, Any], initiator_user: User, db: Session) -> List[Tuple[int, str]]:
        """解析节点的审批人名单 [(user_id, user_name)]"""
        props = node.get("properties") or {}
        approver_type = props.get("approverType", "USER")
        results: List[Tuple[int, str]] = []

        if approver_type == "USER":
            user_ids = props.get("userIds") or []
            if user_ids:
                users = db.query(User).filter(User.id.in_(user_ids), User.is_deleted == False).all()
                for u in users:
                    results.append((u.id, u.name))

        elif approver_type == "ROLE":
            role_code = props.get("roleCode")
            role_id = props.get("roleId")
            query = db.query(User).join(UserRole, User.id == UserRole.user_id).join(Role, UserRole.role_id == Role.id)
            if role_id:
                query = query.filter(Role.id == role_id)
            elif role_code:
                query = query.filter(Role.code == role_code)
            users = query.filter(User.is_deleted == False, Role.is_deleted == False).all()
            if not users and role_code:
                users = db.query(User).filter(User.role == role_code, User.is_deleted == False, User.is_active == True).all()
            for u in users:
                results.append((u.id, u.name))

        elif approver_type == "LEADER":
            # 直属部门主管
            if initiator_user.organize_id:
                org = db.query(Organize).filter(Organize.id == initiator_user.organize_id, Organize.is_deleted == False).first()
                if org and org.manager_id:
                    mgr = db.query(User).filter(User.id == org.manager_id, User.is_deleted == False).first()
                    if mgr:
                        results.append((mgr.id, mgr.name))

        elif approver_type == "INITIATOR":
            results.append((initiator_user.id, initiator_user.name))

        # 兜底：若未找到任何审批人，默认指派当前用户或管理员，防止流程死锁
        if not results:
            admin = db.query(User).filter(User.is_deleted == False, User.is_active == True).first()
            if admin:
                results.append((admin.id, admin.name))
            else:
                results.append((initiator_user.id, initiator_user.name))

        return list(set(results))

    # ================= 3. 流程发起与审批动作 =================
    @staticmethod
    def start_instance(
        db: Session,
        data: ProcessInstanceStart,
        user: User
    ) -> ProcessInstance:
        """发起新的流程审批实例"""
        process = WorkflowService.get_process_by_id(db, data.process_id)
        if not process:
            raise ValueError("流程定义不存在")
        if process.status != "PUBLISHED":
            raise ValueError("该流程尚未发布上线，暂无法发起申请")

        flow_schema = process.flow_schema or {}
        if not flow_schema:
            raise ValueError("流程拓扑未配置节点")

        # 寻找发起节点
        if "nodes" in flow_schema:
            root_node = next((n for n in flow_schema.get("nodes", []) if n.get("type") == "START"), None)
            if not root_node and flow_schema.get("nodes"):
                root_node = flow_schema.get("nodes")[0]
        else:
            root_node = flow_schema

        if not root_node:
            raise ValueError("未找到流程发起节点")

        root_id = root_node.get("id") or root_node.get("nodeId") or "root"
        root_name = root_node.get("name") or root_node.get("nodeName") or "发起申请"

        timestamp = int(datetime.now().timestamp() * 1000)
        inst_code = f"INST_{datetime.now().strftime('%Y%m%d')}_{timestamp % 100000:05d}"
        inst_title = data.title or f"{user.name} 发起的《{process.process_name}》"

        instance = ProcessInstance(
            instance_code=inst_code,
            process_id=process.id,
            process_code=process.process_code,
            process_name=process.process_name,
            category=process.category,
            form_data=data.form_data or {},
            title=inst_title,
            initiator_id=user.id,
            initiator_name=user.name,
            initiator_dept=user.organize.name if user.organize else "技术中心",
            status="RUNNING",
            start_time=datetime.now()
        )
        db.add(instance)
        db.flush()

        # 记录发起节点的通过记录
        start_task = ProcessTask(
            instance_id=instance.id,
            process_id=process.id,
            node_id=root_id,
            node_name=root_name,
            node_type="START",
            assignee_id=user.id,
            assignee_name=user.name,
            status="AGREED",
            action="SUBMIT",
            comment="提交申请并启动流程",
            claim_time=datetime.now(),
            finish_time=datetime.now()
        )
        db.add(start_task)

        # 寻找第一个审批节点
        first_node = WorkflowService._find_next_node(flow_schema, root_node, data.form_data)
        if not first_node or first_node.get("type") == "END":
            # 无审批节点，直接通过归档
            instance.status = "PASSED"
            instance.end_time = datetime.now()
            instance.current_node_id = "end"
            instance.current_node_name = "流程办结"
        else:
            WorkflowService._activate_node(db, instance, first_node, user, flow_schema)

        db.commit()
        db.refresh(instance)
        return instance

    @staticmethod
    def _activate_node(db: Session, instance: ProcessInstance, node: Dict[str, Any], initiator_user: User, flow_schema: Optional[Dict[str, Any]] = None):
        """激活并生成目标节点的审批/抄送任务"""
        node_type = node.get("type", "APPROVER")
        node_id = node.get("id") or node.get("nodeId", "node_next")
        node_name = node.get("name") or node.get("nodeName", "审批节点")

        instance.current_node_id = node_id
        instance.current_node_name = node_name

        if node_type == "END":
            instance.status = "PASSED"
            instance.end_time = datetime.now()
            instance.current_node_name = "流程办结"
            try:
                message_service.send_notification(
                    db=db,
                    title=f"流程审批通过：{instance.title}",
                    content=f"您发起的【{instance.process_name}】已全部审批通过并归档办结！",
                    user_ids=[instance.initiator_id],
                    msg_type="SYSTEM",
                    priority="NORMAL",
                    link_url="/workflow",
                    push_dingtalk=True,
                    sender_name="流程引擎"
                )
            except Exception as e:
                logger.warning(f"发送办结通知异常: {e}")
            return

        if node_type == "NOTIFIER":
            # 抄送节点：记录已阅/抄送任务并立即自动推进下一节点
            assignees = WorkflowService._resolve_node_assignees(node, initiator_user, db)
            for uid, uname in assignees:
                cc_task = ProcessTask(
                    instance_id=instance.id,
                    process_id=instance.process_id,
                    node_id=node_id,
                    node_name=node_name,
                    node_type="NOTIFIER",
                    assignee_id=uid,
                    assignee_name=uname,
                    status="CC_READ",
                    action="CC",
                    comment="抄送待阅通知",
                    claim_time=datetime.now(),
                    finish_time=datetime.now()
                )
                db.add(cc_task)
            # 自动推进抄送节点的下一个节点
            schema = flow_schema or {}
            next_node = WorkflowService._find_next_node(schema, node, instance.form_data)
            if next_node:
                WorkflowService._activate_node(db, instance, next_node, initiator_user, schema)
            else:
                instance.status = "PASSED"
                instance.end_time = datetime.now()
            return

        # 正常审批节点
        assignees = WorkflowService._resolve_node_assignees(node, initiator_user, db)
        created_task_ids = []
        for uid, uname in assignees:
            task = ProcessTask(
                instance_id=instance.id,
                process_id=instance.process_id,
                node_id=node_id,
                node_name=node_name,
                node_type="APPROVER",
                assignee_id=uid,
                assignee_name=uname,
                status="PENDING",
                claim_time=datetime.now()
            )
            db.add(task)
            db.flush()
            created_task_ids.append(task.id)

        # 触发待办消息通知与钉钉 Action Card 待办推送
        try:
            props = node.get("properties", {}) if isinstance(node, dict) else {}
            notice_station = props.get("noticeStation", True)
            notice_dingtalk = props.get("noticeDingTalk", True)
            target_uids = [uid for uid, _ in assignees]
            if notice_station and target_uids:
                message_service.send_notification(
                    db=db,
                    title=f"待办审批：{instance.title}",
                    content=f"您有一笔新的待办审批任务【{node_name}】需要处理。\n- 流程名称：{instance.process_name}\n- 发起人：{instance.initiator_name}\n- 发起时间：{instance.start_time.strftime('%Y-%m-%d %H:%M')}",
                    user_ids=target_uids,
                    msg_type="TASK",
                    priority="URGENT",
                    link_url="/workflow/tasks",
                    push_dingtalk=bool(notice_dingtalk),
                    sender_name="流程引擎"
                )

            # 同步向审批人派发钉钉官方待办任务 (DingTalk Todo OpenAPI)
            initiator = db.query(User).filter(User.id == instance.initiator_id).first() if instance.initiator_id else None
            op_union_id = dingtalk_service.get_or_sync_user_unionid(db, initiator) if initiator else None

            for tid in created_task_ids:
                t = db.query(ProcessTask).filter(ProcessTask.id == tid).first()
                if not t:
                    continue
                assignee_u = db.query(User).filter(User.id == t.assignee_id).first()
                a_union_id = dingtalk_service.get_or_sync_user_unionid(db, assignee_u) if assignee_u else None
                if a_union_id:
                    todo_id = dingtalk_service.create_todo_task_sync(
                        operator_union_id=op_union_id or a_union_id,
                        executor_union_ids=[a_union_id],
                        subject=f"待办审批：{instance.title}",
                        description=f"流程名称：{instance.process_name}\n节点名称：{node_name}\n发起人：{instance.initiator_name}\n发起时间：{instance.start_time.strftime('%Y-%m-%d %H:%M')}",
                        detail_url=f"/workflow/tasks?instance_id={instance.id}&task_id={t.id}",
                        source_id=f"wf_task_{t.id}",
                        priority=30
                    )
                    if todo_id:
                        t.dingtalk_todo_id = todo_id
            db.commit()
        except Exception as e:
            logger.warning(f"工作流触发待办推送与钉钉待办创建异常: {e}")

    @staticmethod
    def approve_task(
        db: Session,
        task_id: int,
        data: ProcessTaskApprove,
        user: User
    ) -> Dict[str, Any]:
        """执行审批动作（同意、驳回、转办、撤回）"""
        task = db.query(ProcessTask).filter(ProcessTask.id == task_id, ProcessTask.is_deleted == False).first()
        if not task:
            raise ValueError("审批任务不存在")
        if task.status != "PENDING":
            raise ValueError(f"该任务当前状态为 [{task.status}]，不可重复处理")
        if task.assignee_id != user.id:
            raise ValueError("您不是该任务的当前待办处理人，无权审批")

        instance = db.query(ProcessInstance).filter(ProcessInstance.id == task.instance_id).first()
        if not instance or instance.status != "RUNNING":
            raise ValueError("流程实例已结束或已撤销")

        process = WorkflowService.get_process_by_id(db, instance.process_id)
        if not process:
            raise ValueError("关联流程模型已失效")

        # 1. 更新表单可编辑字段
        if data.updated_form_data:
            merged = { **(instance.form_data or {}), **data.updated_form_data }
            instance.form_data = merged

        action = data.action.upper()
        now = datetime.now()

        # 0. 自动完成并消项当前任务在钉钉客户端的待办 (DingTalk Todo Done)
        if task.dingtalk_todo_id:
            try:
                op_union_id = user.dingtalk_unionid
                if op_union_id:
                    dingtalk_service.finish_todo_task_sync(operator_union_id=op_union_id, todo_task_id=task.dingtalk_todo_id)
            except Exception as e:
                logger.warning(f"[WorkflowService] 钉钉待办消项异常: {e}")

        # 2. 处理转办
        if action == "TRANSFER":
            if not data.transfer_user_id:
                raise ValueError("转办操作必须指定目标处理人")
            target_user = db.query(User).filter(User.id == data.transfer_user_id, User.is_deleted == False).first()
            if not target_user:
                raise ValueError("指定的转办用户不存在")

            task.status = "TRANSFERRED"
            task.action = "TRANSFER"
            task.comment = data.comment or f"转办给 {target_user.name}"
            task.finish_time = now
            if task.dingtalk_todo_id:
                try:
                    op_union_id = dingtalk_service.get_or_sync_user_unionid(db, user)
                    dingtalk_service.finish_todo_task_sync(operator_union_id=op_union_id or "", todo_task_id=task.dingtalk_todo_id)
                except Exception:
                    pass

            # 创建新的待办任务
            new_task = ProcessTask(
                instance_id=instance.id,
                process_id=instance.process_id,
                node_id=task.node_id,
                node_name=task.node_name,
                node_type=task.node_type,
                assignee_id=target_user.id,
                assignee_name=target_user.name,
                status="PENDING",
                claim_time=now
            )
            db.add(new_task)
            db.flush()

            # 向转办目标人派发钉钉待办
            tgt_unionid = dingtalk_service.get_or_sync_user_unionid(db, target_user)
            if tgt_unionid:
                op_u = dingtalk_service.get_or_sync_user_unionid(db, user) or tgt_unionid
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=op_u,
                    executor_union_ids=[tgt_unionid],
                    subject=f"转办待办审批：{instance.title}",
                    description=f"流程名称：{instance.process_name}\n节点名称：{task.node_name}\n由 {user.name} 转办\n转办说明：{data.comment or '无'}",
                    detail_url=f"/workflow/tasks?instance_id={instance.id}&task_id={new_task.id}",
                    source_id=f"wf_task_{new_task.id}",
                    priority=30
                )
                if todo_id:
                    new_task.dingtalk_todo_id = todo_id

            db.commit()
            return {"msg": f"已成功转办给 {target_user.name}", "instance_status": instance.status}

        # 3. 处理驳回
        if action == "REJECT":
            task.status = "REJECTED"
            task.action = "REJECT"
            task.comment = data.comment or "审批驳回"
            task.finish_time = now
            if task.dingtalk_todo_id:
                try:
                    op_union_id = dingtalk_service.get_or_sync_user_unionid(db, user)
                    dingtalk_service.finish_todo_task_sync(operator_union_id=op_union_id or "", todo_task_id=task.dingtalk_todo_id)
                except Exception:
                    pass

            # 将同一节点其他人的待办任务自动作废
            other_tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.node_id == task.node_id,
                ProcessTask.id != task.id,
                ProcessTask.status == "PENDING"
            ).all()
            for ot in other_tasks:
                ot.status = "REJECTED"
                ot.action = "AUTO_CANCEL"
                ot.comment = "同节点已被他人驳回"
                ot.finish_time = now
                if ot.dingtalk_todo_id:
                    try:
                        dingtalk_service.finish_todo_task_sync(operator_union_id=user.dingtalk_unionid or "", todo_task_id=ot.dingtalk_todo_id)
                    except Exception:
                        pass

            instance.status = "REJECTED"
            instance.end_time = now

            # 通知发起人被驳回
            try:
                message_service.send_notification(
                    db=db,
                    title=f"流程已被驳回：{instance.title}",
                    content=f"您发起的【{instance.process_name}】在节点【{task.node_name}】被 {user.name} 驳回。\n驳回原因：{task.comment}",
                    user_ids=[instance.initiator_id],
                    msg_type="NOTICE",
                    priority="URGENT",
                    link_url="/workflow",
                    push_dingtalk=True,
                    sender_name="流程引擎"
                )
            except Exception as e:
                logger.warning(f"发送驳回通知异常: {e}")

            db.commit()
            return {"msg": "审批已驳回，流程结束", "instance_status": instance.status}

        # 4. 处理同意 (PASS)
        if action == "PASS":
            task.status = "AGREED"
            task.action = "PASS"
            task.comment = data.comment or "同意"
            task.finish_time = now
            if task.dingtalk_todo_id:
                try:
                    op_union_id = dingtalk_service.get_or_sync_user_unionid(db, user)
                    dingtalk_service.finish_todo_task_sync(operator_union_id=op_union_id or "", todo_task_id=task.dingtalk_todo_id)
                except Exception:
                    pass

            current_node_def = WorkflowService._find_node_in_schema(process.flow_schema, task.node_id)
            approval_mode = current_node_def.get("properties", {}).get("approvalMode", "ANY") if current_node_def else "ANY"

            # 判断是否满足节点通过条件
            node_passed = True
            if approval_mode == "ALL":
                # 会签：检查该节点是否还有其他人未审批
                unresolved = db.query(ProcessTask).filter(
                    ProcessTask.instance_id == instance.id,
                    ProcessTask.node_id == task.node_id,
                    ProcessTask.status == "PENDING"
                ).count()
                if unresolved > 0:
                    node_passed = False
            else:
                # 或签：一人同意即可，将该节点其余 PENDING 任务自动结束
                other_pending = db.query(ProcessTask).filter(
                    ProcessTask.instance_id == instance.id,
                    ProcessTask.node_id == task.node_id,
                    ProcessTask.status == "PENDING"
                ).all()
                for op in other_pending:
                    op.status = "AGREED"
                    op.action = "AUTO_SKIP"
                    op.comment = f"同节点已由 {user.name} 审批通过"
                    op.finish_time = now
                    if op.dingtalk_todo_id:
                        try:
                            dingtalk_service.finish_todo_task_sync(operator_union_id=user.dingtalk_unionid or "", todo_task_id=op.dingtalk_todo_id)
                        except Exception:
                            pass

            if node_passed:
                # 推进到下一个节点
                initiator = db.query(User).filter(User.id == instance.initiator_id).first() or user
                next_node = WorkflowService._find_next_node(process.flow_schema, current_node_def, instance.form_data)
                if next_node:
                    WorkflowService._activate_node(db, instance, next_node, initiator, process.flow_schema)
                else:
                    instance.status = "PASSED"
                    instance.end_time = now
                    instance.current_node_name = "流程办结"

            db.commit()
            return {"msg": "审批成功", "instance_status": instance.status}

        raise ValueError(f"不支持的审批动作 [{action}]")

    @staticmethod
    def cancel_instance(db: Session, instance_id: int, user: User, comment: Optional[str] = None) -> bool:
        """发起人撤回未办结的流程实例"""
        instance = db.query(ProcessInstance).filter(ProcessInstance.id == instance_id).first()
        if not instance:
            raise ValueError("流程实例不存在")
        if instance.initiator_id != user.id and user.role != "ADMIN":
            raise ValueError("只有流程发起人或系统管理员可以撤回该流程")
        if instance.status != "RUNNING":
            raise ValueError(f"流程当前状态为 [{instance.status}]，不可撤回")

        now = datetime.now()
        instance.status = "CANCELLED"
        instance.end_time = now

        # 取消所有未完成的待办任务
        pending_tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id,
            ProcessTask.status == "PENDING"
        ).all()
        for t in pending_tasks:
            t.status = "CANCELLED"
            t.action = "CANCEL"
            t.comment = comment or "发起人主动撤回流程"
            t.finish_time = now
            if t.dingtalk_todo_id:
                try:
                    op_union_id = dingtalk_service.get_or_sync_user_unionid(db, user)
                    dingtalk_service.cancel_todo_task_sync(operator_union_id=op_union_id or "", todo_task_id=t.dingtalk_todo_id)
                except Exception:
                    pass

        db.commit()
        return True

    # ================= 4. 工作台任务多维查询 =================
    @staticmethod
    def get_todo_tasks(
        db: Session,
        user_id: int,
        page: int = 1,
        size: int = 20,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """查询当前用户的待办任务列表"""
        query = db.query(ProcessTask, ProcessInstance).join(
            ProcessInstance, ProcessTask.instance_id == ProcessInstance.id
        ).filter(
            ProcessTask.assignee_id == user_id,
            ProcessTask.status == "PENDING",
            ProcessInstance.status == "RUNNING",
            ProcessTask.is_deleted == False
        )

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    ProcessInstance.title.ilike(kw),
                    ProcessInstance.process_name.ilike(kw),
                    ProcessInstance.initiator_name.ilike(kw),
                    ProcessTask.node_name.ilike(kw)
                )
            )

        total = query.count()
        rows = query.order_by(ProcessTask.id.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for task, inst in rows:
            items.append({
                "id": task.id,
                "instance_id": task.instance_id,
                "process_id": task.process_id,
                "node_id": task.node_id,
                "node_name": task.node_name,
                "node_type": task.node_type,
                "assignee_id": task.assignee_id,
                "assignee_name": task.assignee_name,
                "status": task.status,
                "action": task.action,
                "comment": task.comment,
                "claim_time": task.claim_time,
                "finish_time": task.finish_time,
                "created_at": task.created_at,
                "instance_title": inst.title,
                "instance_code": inst.instance_code,
                "initiator_name": inst.initiator_name,
                "process_name": inst.process_name,
                "category": inst.category
            })

        return {"items": items, "total": total, "page": page, "size": size}

    @staticmethod
    def get_done_tasks(
        db: Session,
        user_id: int,
        page: int = 1,
        size: int = 20,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """查询当前用户已处理的审批任务"""
        query = db.query(ProcessTask, ProcessInstance).join(
            ProcessInstance, ProcessTask.instance_id == ProcessInstance.id
        ).filter(
            ProcessTask.assignee_id == user_id,
            ProcessTask.status.in_(["AGREED", "REJECTED", "TRANSFERRED"]),
            ProcessTask.is_deleted == False
        )

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    ProcessInstance.title.ilike(kw),
                    ProcessInstance.process_name.ilike(kw),
                    ProcessInstance.initiator_name.ilike(kw),
                    ProcessTask.node_name.ilike(kw)
                )
            )

        total = query.count()
        rows = query.order_by(ProcessTask.finish_time.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for task, inst in rows:
            items.append({
                "id": task.id,
                "instance_id": task.instance_id,
                "process_id": task.process_id,
                "node_id": task.node_id,
                "node_name": task.node_name,
                "node_type": task.node_type,
                "assignee_id": task.assignee_id,
                "assignee_name": task.assignee_name,
                "status": task.status,
                "action": task.action,
                "comment": task.comment,
                "claim_time": task.claim_time,
                "finish_time": task.finish_time,
                "created_at": task.created_at,
                "instance_title": inst.title,
                "instance_code": inst.instance_code,
                "initiator_name": inst.initiator_name,
                "process_name": inst.process_name,
                "category": inst.category
            })

        return {"items": items, "total": total, "page": page, "size": size}

    @staticmethod
    def get_my_instances(
        db: Session,
        user_id: int,
        page: int = 1,
        size: int = 20,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """查询当前用户发起的流程实例列表"""
        query = db.query(ProcessInstance).filter(
            ProcessInstance.initiator_id == user_id,
            ProcessInstance.is_deleted == False
        )

        if status:
            query = query.filter(ProcessInstance.status == status)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    ProcessInstance.title.ilike(kw),
                    ProcessInstance.process_name.ilike(kw),
                    ProcessInstance.instance_code.ilike(kw)
                )
            )

        total = query.count()
        items = query.order_by(ProcessInstance.id.desc()).offset((page - 1) * size).limit(size).all()
        return {"items": items, "total": total, "page": page, "size": size}

    @staticmethod
    def get_cc_tasks(
        db: Session,
        user_id: int,
        page: int = 1,
        size: int = 20,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """查询抄送给当前用户的待阅任务"""
        query = db.query(ProcessTask, ProcessInstance).join(
            ProcessInstance, ProcessTask.instance_id == ProcessInstance.id
        ).filter(
            ProcessTask.assignee_id == user_id,
            ProcessTask.node_type == "NOTIFIER",
            ProcessTask.is_deleted == False
        )

        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    ProcessInstance.title.ilike(kw),
                    ProcessInstance.process_name.ilike(kw),
                    ProcessInstance.initiator_name.ilike(kw)
                )
            )

        total = query.count()
        rows = query.order_by(ProcessTask.id.desc()).offset((page - 1) * size).limit(size).all()

        items = []
        for task, inst in rows:
            items.append({
                "id": task.id,
                "instance_id": task.instance_id,
                "process_id": task.process_id,
                "node_id": task.node_id,
                "node_name": task.node_name,
                "node_type": task.node_type,
                "assignee_id": task.assignee_id,
                "assignee_name": task.assignee_name,
                "status": task.status,
                "action": task.action,
                "comment": task.comment,
                "claim_time": task.claim_time,
                "finish_time": task.finish_time,
                "created_at": task.created_at,
                "instance_title": inst.title,
                "instance_code": inst.instance_code,
                "initiator_name": inst.initiator_name,
                "process_name": inst.process_name,
                "category": inst.category
            })

        return {"items": items, "total": total, "page": page, "size": size}

    @staticmethod
    def get_instance_timeline(db: Session, instance_id: int, current_user: User) -> Dict[str, Any]:
        """获取实例详情、流转时间轴与当前用户在当前节点的字段读写权限"""
        instance = db.query(ProcessInstance).filter(ProcessInstance.id == instance_id).first()
        if not instance:
            raise ValueError("流程实例不存在")

        process = WorkflowService.get_process_by_id(db, instance.process_id)
        if not process:
            raise ValueError("流程定义不存在")

        # 查询所有审批历史任务记录
        tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance_id,
            ProcessTask.is_deleted == False
        ).order_by(ProcessTask.id.asc()).all()

        # 查找当前用户在当前节点的待办任务与权限配置
        current_task = None
        for t in tasks:
            if t.assignee_id == current_user.id and t.status == "PENDING":
                current_task = t
                break

        # 查找当前节点的字段权限字典
        node_perms: Dict[str, str] = {}
        if current_task and process.flow_schema:
            def _find_node(root: Dict[str, Any], target_nid: str) -> Optional[Dict[str, Any]]:
                if not root:
                    return None
                if root.get("nodeId") == target_nid:
                    return root
                for branch in root.get("conditionNodes") or []:
                    f = _find_node(branch, target_nid) or _find_node(branch.get("childNode"), target_nid)
                    if f:
                        return f
                return _find_node(root.get("childNode"), target_nid)

            node_def = _find_node(process.flow_schema, current_task.node_id)
            if node_def:
                node_perms = node_def.get("properties", {}).get("fieldPermissions") or {}

        task_items = []
        for t in tasks:
            task_items.append({
                "id": t.id,
                "instance_id": t.instance_id,
                "process_id": t.process_id,
                "node_id": t.node_id,
                "node_name": t.node_name,
                "node_type": t.node_type,
                "assignee_id": t.assignee_id,
                "assignee_name": t.assignee_name,
                "status": t.status,
                "action": t.action,
                "comment": t.comment,
                "claim_time": t.claim_time,
                "finish_time": t.finish_time,
                "created_at": t.created_at,
                "instance_title": instance.title,
                "instance_code": instance.instance_code,
                "initiator_name": instance.initiator_name,
                "process_name": instance.process_name,
                "category": instance.category
            })

        curr_task_item = None
        if current_task:
            curr_task_item = {
                "id": current_task.id,
                "instance_id": current_task.instance_id,
                "process_id": current_task.process_id,
                "node_id": current_task.node_id,
                "node_name": current_task.node_name,
                "node_type": current_task.node_type,
                "assignee_id": current_task.assignee_id,
                "assignee_name": current_task.assignee_name,
                "status": current_task.status,
                "action": current_task.action,
                "comment": current_task.comment,
                "claim_time": current_task.claim_time,
                "finish_time": current_task.finish_time,
                "created_at": current_task.created_at
            }

        return {
            "instance": instance,
            "process": process,
            "tasks": task_items,
            "current_task": curr_task_item,
            "node_permissions": node_perms
        }


workflow_service = WorkflowService()
