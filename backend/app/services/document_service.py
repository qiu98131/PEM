import hashlib
import os
import re
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.document import Document, DocumentRevision
from app.models.user import User
from app.models.workflow import ProcessDefinition, ProcessInstance, ProcessTask
from app.services.dingtalk_service import dingtalk_service
from app.services.message_service import message_service


class DocumentService:
    """PLM 图文档一等公民对象业务服务层"""

    # 常见 CAD 软件识别规则
    CAD_EXT_MAP = {
        ".exb": ("CAXA", "PART_DRAWING", "2D_CAD"),
        ".dwg": ("AUTOCAD", "PART_DRAWING", "2D_CAD"),
        ".dxf": ("AUTOCAD", "PART_DRAWING", "2D_CAD"),
        ".sldprt": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".sldasm": ("SOLIDWORKS", "ASSEMBLY_DRAWING", "3D_MODEL"),
        ".slddrw": ("SOLIDWORKS", "PART_DRAWING", "2D_CAD"),
        ".step": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".stp": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".x_t": ("PARASOLID", "PART_DRAWING", "3D_MODEL"),
        ".x_b": ("PARASOLID", "PART_DRAWING", "3D_MODEL"),
        ".stl": ("SOLIDWORKS", "PART_DRAWING", "3D_MODEL"),
        ".pdf": ("PDF", "PART_DRAWING", "2D_CAD"),
        ".glb": ("GLTF", "PART_DRAWING", "3D_MODEL"),
        ".gltf": ("GLTF", "PART_DRAWING", "3D_MODEL"),
    }

    # 预置图文档会签与发布审批流编码
    DOC_FLOW_CODE = "FLOW_PLM_DOC_RELEASE"

    @staticmethod
    def _get_user_union_id(db: Session, user_id: int) -> Optional[str]:
        if not user_id:
            return None
        u = db.query(User).filter(User.id == user_id).first()
        if not u:
            return None
        return dingtalk_service.get_or_sync_user_unionid(db, u)

    @classmethod
    def validate_cad_naming_and_inspect(cls, filename: str, doc_code: Optional[str] = None) -> Dict[str, Any]:
        """
        根据二期规范校验 CAD 文件名合规性并提取软件与类型
        规则：
        1. 物理文件名不携带版次号 (如 _RevA, -V2)
        2. 自动识别 CAD 格式 (CAXA, SolidWorks, AutoCAD 等)
        """
        base_name, ext = os.path.splitext(filename)
        ext_lower = ext.lower()

        # 针对 CAD 实体图纸 (.exb, .dwg, .sldprt, .sldasm 等) 检查是否违规带版次命名
        cad_formats = [".exb", ".dwg", ".dxf", ".sldprt", ".sldasm", ".slddrw", ".step", ".stp", ".x_t", ".x_b", ".stl", ".glb", ".gltf"]
        if ext_lower in cad_formats:
            illegal_patterns = [
                r"[-_]rev[a-z0-9]+$",
                r"[-_]v[0-9.]+$",
                r"[-_]版次[a-z0-9]*$",
                r"[-_]草稿$",
                r"[-_]最终版$",
            ]
            has_revision_suffix = any(re.search(pat, base_name, re.IGNORECASE) for pat in illegal_patterns)
            if has_revision_suffix:
                raise PLMException(
                    20010,
                    f"CAD图纸命名不合规：[{filename}] 包含版次后缀！二期规范要求图纸物理文件严格与零部件代号对齐 (如 JT75.1-1{ext_lower})，版次由 PLM 系统版本链自动管理。"
                )

        cad_software, default_drawing_type, doc_type = cls.CAD_EXT_MAP.get(
            ext_lower, ("OTHER", "PART_DRAWING", "TECH_SPEC")
        )

        return {
            "file_name": filename,
            "file_ext": ext_lower,
            "cad_software": cad_software,
            "cad_drawing_type": default_drawing_type,
            "suggested_doc_type": doc_type,
            "suggested_doc_code": base_name.upper().strip(),
            "is_cad": ext_lower in cls.CAD_EXT_MAP,
            "is_previewable": ext_lower in [".pdf", ".png", ".jpg", ".jpeg", ".svg", ".glb", ".gltf", ".stl"]
        }

    @staticmethod
    def calculate_file_hash(file_path: str) -> str:
        """计算文件 SHA-256 哈希值用于完整性防篡改校验"""
        if not os.path.exists(file_path):
            return ""
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    @classmethod
    def ensure_preset_doc_workflow(cls, db: Session, operator_name: str = "系统管理员") -> ProcessDefinition:
        """初始化或获取内置的《PLM 图文档会签与发布审批流》模型"""
        proc = db.query(ProcessDefinition).filter(
            ProcessDefinition.process_code == cls.DOC_FLOW_CODE,
            ProcessDefinition.is_deleted == False
        ).first()

        if proc:
            return proc

        # 创建预设流程定义
        flow_schema = {
            "type": "GRAPH",
            "nodes": [
                {
                    "id": "node_start",
                    "name": "设计员编制送审",
                    "type": "START",
                    "x": 100,
                    "y": 200,
                    "properties": {"initiatorType": "ALL"}
                },
                {
                    "id": "node_review_craft",
                    "name": "工艺与标准化审查",
                    "type": "APPROVER",
                    "x": 320,
                    "y": 200,
                    "properties": {
                        "approverType": "ROLE",
                        "roleCode": "ENGINEER",
                        "approvalMode": "ANY",
                        "enableComment": True,
                        "commentRequired": False
                    }
                },
                {
                    "id": "node_approve_lead",
                    "name": "技术部主管批准发布",
                    "type": "APPROVER",
                    "x": 560,
                    "y": 200,
                    "properties": {
                        "approverType": "ROLE",
                        "roleCode": "ADMIN",
                        "approvalMode": "ANY",
                        "enableComment": True,
                        "commentRequired": False
                    }
                },
                {
                    "id": "node_end",
                    "name": "发布归档生效",
                    "type": "END",
                    "x": 780,
                    "y": 200,
                    "properties": {}
                }
            ],
            "lines": [
                {"from": "node_start", "to": "node_review_craft"},
                {"from": "node_review_craft", "to": "node_approve_lead"},
                {"from": "node_approve_lead", "to": "node_end"}
            ]
        }

        new_proc = ProcessDefinition(
            process_code=cls.DOC_FLOW_CODE,
            process_name="PLM 图文档会签与发布审批流",
            category="PLM",
            form_code="FORM_PLM_DOC_RELEASE",
            form_name="PLM 图文档发布审批表单",
            description="规范 SolidWorks 与 CAXA 图纸发行标准，经工艺会签与技术部主管批准后自动解锁发布并物理归档",
            version="V1.0",
            status="PUBLISHED",
            icon="Files",
            flow_schema=flow_schema,
            created_by=operator_name
        )
        db.add(new_proc)
        db.commit()
        db.refresh(new_proc)
        return new_proc

    @classmethod
    def _resolve_flow_node_info(
        cls,
        db: Session,
        node_id: str,
        flow_schema: Optional[Dict[str, Any]],
        fallback_user: User
    ) -> Tuple[List[Tuple[int, str]], Dict[str, Any]]:
        """从流程定义中解析指定审批节点的处理人列表与通知配置"""
        schema = flow_schema or {}
        nodes = schema.get("nodes", [])
        node = next((n for n in nodes if n.get("id") == node_id), None)
        props = node.get("properties", {}) if node else {}

        assignees: List[Tuple[int, str]] = []
        user_ids = props.get("userIds") or []
        if user_ids:
            users = db.query(User).filter(
                User.id.in_(user_ids),
                User.is_deleted == False,
                User.is_active == True
            ).all()
            for u in users:
                assignees.append((u.id, u.name))

        if not assignees and props.get("approverType") == "ROLE":
            role_code = props.get("roleCode")
            if role_code:
                from app.models.organize import Role, UserRole
                role = db.query(Role).filter(Role.role_code == role_code, Role.is_deleted == False).first()
                if role:
                    user_roles = db.query(UserRole).filter(UserRole.role_id == role.id).all()
                    uids = [ur.user_id for ur in user_roles]
                    if uids:
                        role_users = db.query(User).filter(User.id.in_(uids), User.is_deleted == False, User.is_active == True).all()
                        for ru in role_users:
                            assignees.append((ru.id, ru.name))

        if not assignees:
            assignees.append((fallback_user.id, fallback_user.name))

        return assignees, props

    @classmethod
    def submit_for_approval(
        cls,
        db: Session,
        doc: Document,
        rev: DocumentRevision,
        user: User,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        发起图文档版本审批流接入工作流引擎：
        1. 检查版本是否为草稿 DRAFT
        2. 确保预设流程已存在
        3. 解析首个待办节点处理人与通知渠道 (站内信/钉钉)
        4. 启动流程实例并将版本状态置为 IN_REVIEW 并派发通知
        """
        if rev.lifecycle_state != "DRAFT":
            raise PLMException(
                20011,
                f"当前图文档版本 [Rev {rev.revision}] 处于 [{rev.lifecycle_state}] 状态，仅【草稿 (DRAFT)】状态允许发起送审！"
            )

        if not rev.file_path:
            raise PLMException(
                20012,
                f"图文档版本 [Rev {rev.revision}] 尚未挂载物理图纸文件，请先上传源文件后再发起送审。"
            )

        # 获取预设流程
        proc = cls.ensure_preset_doc_workflow(db, user.name)

        # 构造流程实例上下文数据
        form_snapshot = {
            "doc_id": doc.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "revision_id": rev.id,
            "revision": rev.revision,
            "file_name": rev.file_name,
            "file_ext": rev.file_ext,
            "cad_software": rev.cad_software or "CAXA",
            "security_level": doc.security_level,
            "submitter": user.name,
            "submit_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "submit_notes": notes or rev.notes or "发起图纸正式发布审批"
        }

        # 从流程定义解析首个审批节点 (node_review_craft) 处理人与通知配置
        first_node_id = "node_review_craft"
        assignees, props = cls._resolve_flow_node_info(db, first_node_id, proc.flow_schema, user)
        first_node_name = "工艺与标准化审查"

        # 启动工作流实例
        instance_code = f"FLOW_DOC_{doc.doc_code}_REV{rev.revision}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        instance = ProcessInstance(
            instance_code=instance_code,
            process_id=proc.id,
            process_code=proc.process_code,
            process_name=proc.process_name,
            category="PLM",
            form_data=form_snapshot,
            title=f"{user.name} 送审图纸《{doc.doc_name}》[Rev {rev.revision}]",
            initiator_id=user.id,
            initiator_name=user.name,
            initiator_dept=user.dept.dept_name if getattr(user, "dept", None) else "技术部",
            current_node_id=first_node_id,
            current_node_name=first_node_name,
            status="RUNNING",
            start_time=datetime.now()
        )
        db.add(instance)
        db.flush()

        # 生成首个待办任务节点
        created_tasks = []
        for uid, uname in assignees:
            task = ProcessTask(
                instance_id=instance.id,
                process_id=proc.id,
                node_id=first_node_id,
                node_name=first_node_name,
                node_type="APPROVER",
                assignee_id=uid,
                assignee_name=uname,
                status="PENDING",
                claim_time=datetime.now()
            )
            db.add(task)
            created_tasks.append(task)
        db.flush()

        # 同步派发钉钉官方待办任务 (DingTalk Todo OpenAPI)
        for t in created_tasks:
            a_union_id = cls._get_user_union_id(db, t.assignee_id)
            if a_union_id:
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=user.dingtalk_unionid or a_union_id,
                    executor_union_ids=[a_union_id],
                    subject=f"图纸会签审查待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    description=f"送审人员：{user.name}\n送审时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n审查环节：{first_node_name}\n送审说明：{notes or rev.notes or '发起图纸正式发布审批'}",
                    detail_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                    source_id=f"plm_doc_task_{t.id}",
                    priority=30
                )
                if todo_id:
                    t.dingtalk_todo_id = todo_id

        # 锁定版本为签审中
        rev.lifecycle_state = "IN_REVIEW"
        rev.flow_instance_id = instance.id
        rev.updated_by = user.name
        rev.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(rev)

        # 触发站内信与钉钉工作通知
        notice_station = props.get("noticeStation", True)
        notice_dingtalk = props.get("noticeDingTalk", True)
        target_uids = [uid for uid, _ in assignees]

        if notice_station and target_uids:
            try:
                message_service.send_notification(
                    db=db,
                    title=f"图纸会签审批待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    content=(
                        f"您有一笔图纸会签审查待办任务【{first_node_name}】需要处理。\n\n"
                        f"- 图纸代号：{doc.doc_code}\n"
                        f"- 图纸名称：{doc.doc_name}\n"
                        f"- 设计版本：Rev {rev.revision}\n"
                        f"- 送审人员：{user.name}\n"
                        f"- 送审时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                        f"- 送审说明：{notes or rev.notes or '发起图纸正式发布审批'}\n\n"
                        f"请点击下方按钮直接进入图文档中心查阅并签署意见。"
                    ),
                    user_ids=target_uids,
                    msg_type="TASK",
                    priority="URGENT",
                    link_url="/documents",
                    push_dingtalk=bool(notice_dingtalk),
                    sender_name="PLM图文档引擎"
                )
            except Exception as e:
                pass

        return {
            "instance_id": instance.id,
            "instance_code": instance.instance_code,
            "title": instance.title,
            "initiator_name": instance.initiator_name,
            "current_node": instance.current_node_name,
            "status": "RUNNING"
        }

    @classmethod
    def sync_workflow_status(cls, db: Session, doc: Document, rev: DocumentRevision) -> Dict[str, Any]:
        """
        同步或拉取关联工作流审批进度，若审批通过自动触发发布生效
        """
        if not rev.flow_instance_id:
            return {
                "has_workflow": False,
                "lifecycle_state": rev.lifecycle_state,
                "instance": None,
                "tasks": []
            }

        instance = db.query(ProcessInstance).filter(ProcessInstance.id == rev.flow_instance_id).first()
        if not instance:
            return {
                "has_workflow": False,
                "lifecycle_state": rev.lifecycle_state,
                "instance": None,
                "tasks": []
            }

        tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id
        ).order_by(ProcessTask.id.asc()).all()

        # 如果工作流已审批通过 (PASSED) 且图纸版本尚未标记为 RELEASED，自动执行发布锁定
        if instance.status == "PASSED" and rev.lifecycle_state != "RELEASED":
            rev.lifecycle_state = "RELEASED"
            rev.effective_date = instance.end_time or datetime.utcnow()
            rev.is_current = True
            rev.updated_at = datetime.utcnow()

            # 同图文档的其他历史版本置为 is_current=False
            db.query(DocumentRevision).filter(
                DocumentRevision.document_id == doc.id,
                DocumentRevision.id != rev.id
            ).update({"is_current": False})

            doc.current_revision_id = rev.id
            doc.updated_at = datetime.utcnow()
            cls.auto_link_material_by_code(db, doc, rev)
            db.commit()
            db.refresh(rev)

        # 如果工作流被驳回 (REJECTED) 且状态还在 IN_REVIEW，回退到 DRAFT
        elif instance.status == "REJECTED" and rev.lifecycle_state == "IN_REVIEW":
            rev.lifecycle_state = "DRAFT"
            rev.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(rev)

        task_list = []
        for t in tasks:
            task_list.append({
                "id": t.id,
                "node_id": t.node_id,
                "node_name": t.node_name,
                "assignee_name": t.assignee_name,
                "status": t.status,
                "action": t.action,
                "comment": t.comment,
                "finish_time": t.finish_time.strftime("%Y-%m-%d %H:%M:%S") if t.finish_time else None
            })

        return {
            "has_workflow": True,
            "lifecycle_state": rev.lifecycle_state,
            "instance": {
                "id": instance.id,
                "instance_code": instance.instance_code,
                "title": instance.title,
                "initiator_id": instance.initiator_id,
                "initiator_name": instance.initiator_name,
                "initiator_dept": instance.initiator_dept,
                "status": instance.status,
                "current_node_id": instance.current_node_id,
                "current_node_name": instance.current_node_name,
                "start_time": instance.start_time.strftime("%Y-%m-%d %H:%M:%S") if instance.start_time else None,
                "end_time": instance.end_time.strftime("%Y-%m-%d %H:%M:%S") if instance.end_time else None,
            },
            "tasks": task_list
        }

    @classmethod
    def approve_workflow_node(
        cls,
        db: Session,
        doc_id: int,
        rev_id: int,
        action: str,
        comment: str,
        user: User
    ) -> Dict[str, Any]:
        """
        推进图文档会签与发布审批流节点
        会签链条（对标杰特签审体系）：
        1. 设计员编制送审 (START)
        2. 工艺会签 (node_review_craft)
        3. 标准化审查 (node_review_standard)
        4. 技术部主管批准 (node_approve_lead)
        5. 发布归档生效 (node_end) -> 自动置为 RELEASED 并物理锁定
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        rev = db.query(DocumentRevision).filter(
            DocumentRevision.id == rev_id,
            DocumentRevision.document_id == doc_id,
            DocumentRevision.is_deleted == False
        ).first()
        if not rev:
            raise PLMException(20007, "指定的图文档版本未找到")

        if not rev.flow_instance_id:
            raise PLMException(20011, "该图文档版本尚未发起会签审批流")

        instance = db.query(ProcessInstance).filter(
            ProcessInstance.id == rev.flow_instance_id,
            ProcessInstance.is_deleted == False
        ).first()
        if not instance:
            raise PLMException(20011, "未找到关联的工作流实例")

        if instance.status != "RUNNING":
            raise PLMException(20011, f"流程当前处于 [{instance.status}] 状态，已结束流转")

        # 查找当前 PENDING 待办任务
        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id,
            ProcessTask.status == "PENDING"
        ).order_by(ProcessTask.id.desc()).first()

        if not task:
            raise PLMException(20011, "未找到待审批的任务节点")

        task.action = action
        task.comment = comment or ("会签通过" if action == "PASS" else "驳回修改")
        task.finish_time = datetime.utcnow()
        task.status = "AGREED" if action == "PASS" else "REJECTED"

        # 1. 自动闭环消项当前任务在钉钉客户端的待办 (DingTalk Todo Done)
        if task.dingtalk_todo_id:
            op_union_id = user.dingtalk_unionid or cls._get_user_union_id(db, task.assignee_id)
            if op_union_id:
                dingtalk_service.finish_todo_task_sync(operator_union_id=op_union_id, todo_task_id=task.dingtalk_todo_id)

        if action == "REJECT":
            instance.status = "REJECTED"
            instance.end_time = datetime.utcnow()
            rev.lifecycle_state = "DRAFT"
            rev.updated_by = user.name
            rev.updated_at = datetime.utcnow()
            db.commit()

            # 触发给发起人的驳回通知 (站内信与钉钉双推)
            if instance.initiator_id:
                try:
                    message_service.send_notification(
                        db=db,
                        title=f"图纸会签驳回通知：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                        content=(
                            f"您送审的图纸【{doc.doc_code}】《{doc.doc_name}》[Rev {rev.revision}] 在环节【{task.node_name}】被【{user.name}】驳回。\n\n"
                            f"- 驳回时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                            f"- 驳回原因：{comment or '驳回修改'}\n\n"
                            f"图文档版本已退回草稿 (DRAFT) 状态，请修改后重新送审。"
                        ),
                        user_ids=[instance.initiator_id],
                        msg_type="NOTICE",
                        priority="URGENT",
                        link_url="/documents",
                        push_dingtalk=True,
                        sender_name="PLM图文档引擎"
                    )
                except Exception as e:
                    pass

            return {
                "instance_id": instance.id,
                "status": "REJECTED",
                "current_node_name": "已驳回修改",
                "lifecycle_state": rev.lifecycle_state,
                "msg": f"图纸 [{doc.doc_code} Rev {rev.revision}] 会签已驳回"
            }

        # PASS 推进后续节点
        if task.node_id == "node_review_craft":
            # 工艺会签通过 -> 技术部主管批准发布
            next_node_id = "node_approve_lead"
            next_node_name = "技术部主管批准发布"
            instance.current_node_id = next_node_id
            instance.current_node_name = next_node_name

            proc = db.query(ProcessDefinition).filter(ProcessDefinition.id == instance.process_id).first()
            flow_schema = proc.flow_schema if proc else {}
            assignees, props = cls._resolve_flow_node_info(db, next_node_id, flow_schema, user)

            created_next_tasks = []
            for uid, uname in assignees:
                next_task = ProcessTask(
                    instance_id=instance.id,
                    process_id=instance.process_id,
                    node_id=next_node_id,
                    node_name=next_node_name,
                    node_type="APPROVER",
                    assignee_id=uid,
                    assignee_name=uname,
                    status="PENDING",
                    claim_time=datetime.now()
                )
                db.add(next_task)
                created_next_tasks.append(next_task)

            db.flush()

            # 同步向终审主管派发钉钉官方待办任务 (DingTalk Todo OpenAPI)
            for nt in created_next_tasks:
                nt_union_id = cls._get_user_union_id(db, nt.assignee_id)
                if nt_union_id:
                    todo_id = dingtalk_service.create_todo_task_sync(
                        operator_union_id=user.dingtalk_unionid or nt_union_id,
                        executor_union_ids=[nt_union_id],
                        subject=f"图纸终审批准待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                        description=f"送审人员：{instance.initiator_name}\n图纸代号：{doc.doc_code}\n图纸名称：{doc.doc_name}\n工艺意见：{comment or '工艺审查通过'}",
                        detail_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                        source_id=f"plm_doc_task_{nt.id}",
                        priority=30
                    )
                    if todo_id:
                        nt.dingtalk_todo_id = todo_id

            db.commit()

            # 触发下一环节待办通知
            notice_station = props.get("noticeStation", True)
            notice_dingtalk = props.get("noticeDingTalk", True)
            target_uids = [uid for uid, _ in assignees]

            if notice_station and target_uids:
                try:
                    message_service.send_notification(
                        db=db,
                        title=f"图纸终审批准待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                        content=(
                            f"图纸【{doc.doc_code}】已通过工艺审查，现进入【{next_node_name}】终审环节。\n\n"
                            f"- 图纸代号：{doc.doc_code}\n"
                            f"- 图纸名称：{doc.doc_name}\n"
                            f"- 设计版本：Rev {rev.revision}\n"
                            f"- 送审人员：{instance.initiator_name}\n"
                            f"- 工艺意见：{comment or '会签合格，同意发布'}\n\n"
                            f"请点击下方按钮直接前往图文档中心进行最终发布核准。"
                        ),
                        user_ids=target_uids,
                        msg_type="TASK",
                        priority="URGENT",
                        link_url="/documents",
                        push_dingtalk=bool(notice_dingtalk),
                        sender_name="PLM图文档引擎"
                    )
                except Exception as e:
                    pass

        elif task.node_id == "node_approve_lead":
            # 终审批准通过 -> 归档生效 (自动置为 RELEASED 并物理锁定)
            instance.current_node_id = "node_end"
            instance.current_node_name = "发布归档生效"
            instance.status = "PASSED"
            instance.end_time = datetime.utcnow()

            rev.lifecycle_state = "RELEASED"
            rev.effective_date = datetime.utcnow()
            rev.is_current = True
            rev.updated_by = user.name
            rev.updated_at = datetime.utcnow()

            # 将同图档其他版本 is_current 置为 False
            db.query(DocumentRevision).filter(
                DocumentRevision.document_id == doc.id,
                DocumentRevision.id != rev.id
            ).update({"is_current": False})

            doc.current_revision_id = rev.id
            doc.updated_by = user.name
            doc.updated_at = datetime.utcnow()
            cls.auto_link_material_by_code(db, doc, rev)
            db.commit()

            # 触发给发起人的办结与发布生效通知
            if instance.initiator_id:
                try:
                    message_service.send_notification(
                        db=db,
                        title=f"图纸发布生效通知：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                        content=(
                            f"恭喜！您送审的图纸【{doc.doc_code}】《{doc.doc_name}》[Rev {rev.revision}] 已全部会签审查通过并正式归档发布生效！\n\n"
                            f"- 生效时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                            f"- 终审批准：{user.name}\n"
                            f"- 批准意见：{comment or '同意发布'}\n\n"
                            f"图纸版本已物理锁定生效，可前往图文档中心查阅。"
                        ),
                        user_ids=[instance.initiator_id],
                        msg_type="SYSTEM",
                        priority="NORMAL",
                        link_url="/documents",
                        push_dingtalk=True,
                        sender_name="PLM图文档引擎"
                    )
                except Exception as e:
                    pass

        db.refresh(instance)
        db.refresh(rev)

        return {
            "instance_id": instance.id,
            "status": instance.status,
            "current_node": instance.current_node_name,
            "current_node_name": instance.current_node_name,
            "revision": rev.revision,
            "lifecycle_state": rev.lifecycle_state,
            "doc_id": doc.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "effective_date": rev.effective_date.strftime("%Y-%m-%d %H:%M:%S") if rev.effective_date else None,
            "msg": "审批推进成功" if instance.status != "PASSED" else f"图文档 [{doc.doc_code} Rev {rev.revision}] 会签全部通过，已正式发布锁定生效！"
        }


    @classmethod
    def sanitize_pdf_local_paths(cls, file_path: str, clean_title: str) -> None:
        """
        清除 PDF 元数据中的本地磁盘路径 (如 C:\\Users\\...\\xxx.exb)
        保持文件字节总长度不变，防止破坏 PDF xref 偏移
        """
        try:
            with open(file_path, "rb") as f:
                content = f.read()

            pattern = re.compile(b'/Title\\s*\\((.*?)\\)', re.DOTALL)
            m = pattern.search(content)
            if not m:
                return

            raw_val = m.group(1)
            has_path_marker = any(marker in raw_val for marker in [b'Users', b'Desktop', b':\\\\', b':/'])
            if not has_path_marker:
                return

            full_match = m.group(0)
            target_len = len(full_match)
            safe_name = os.path.splitext(clean_title)[0] + ".pdf"
            clean_bytes = safe_name.encode("ascii", "ignore")
            min_needed = len(b'/Title ()') + len(clean_bytes)

            if min_needed <= target_len:
                spaces = b' ' * (target_len - min_needed)
                new_fragment = b'/Title' + spaces + b' (' + clean_bytes + b')'
            else:
                avail = target_len - len(b'/Title ()')
                new_fragment = b'/Title (' + clean_bytes[:avail] + b')'

            if len(new_fragment) != target_len:
                new_fragment = new_fragment.ljust(target_len, b' ')

            new_content = content[:m.start()] + new_fragment + content[m.end():]
            with open(file_path, "wb") as f:
                f.write(new_content)
        except Exception:
            pass

    @classmethod
    def auto_link_material_by_code(cls, db: Session, doc: Document, rev: Optional[DocumentRevision] = None) -> Optional[int]:
        """
        图物同码自动关联机制：
        当图纸的 doc_code 与物料主档 Material.code 一致时，
        自动将物料当前生效版本的 document_id 与 doc_revision_id 关联至该图文档，
        并在 mm_plm_item_document 中建立受控主工程图映射。
        """
        from app.models.document import ItemDocument
        from app.models.material import Material

        mat = db.query(Material).filter(
            Material.code == doc.doc_code,
            Material.is_deleted == False
        ).first()

        if not mat:
            return None

        target_rev_id = rev.id if rev else doc.current_revision_id

        # 更新物料当前工程版本的图纸关联
        if mat.current_revision:
            mat.current_revision.document_id = doc.id
            mat.current_revision.doc_revision_id = target_rev_id
            mat.current_revision.drawing_no = doc.doc_code
            if rev and rev.file_path:
                mat.current_revision.drawing_url = rev.file_path

        # 检查或创建 mm_plm_item_document 关联记录
        link = db.query(ItemDocument).filter(
            ItemDocument.item_id == mat.id,
            ItemDocument.document_id == doc.id,
            ItemDocument.is_deleted == False
        ).first()

        if not link:
            link = ItemDocument(
                item_id=mat.id,
                document_id=doc.id,
                doc_revision_id=target_rev_id,
                relation_type="PRIMARY_DRAWING",
                created_by="系统自动关联"
            )
            db.add(link)
        else:
            link.doc_revision_id = target_rev_id

        return mat.id

    @classmethod
    def shelve_temporary_document(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        reason: Optional[str] = None
    ) -> Document:
        """
        临时非标图纸交付封存休眠 (SHELVE):
        产品交付后转入休眠库，停止车间生产投料调用，但保留工程图与技术沉淀以供未来同类非标再启用。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "TEMPORARY":
            raise PLMException(20020, f"当前图纸阶段为 [{doc.drawing_stage}]，仅临时非标图纸 (TEMPORARY) 允许执行封存休眠操作")

        if doc.temp_status == "SHELVED":
            raise PLMException(20021, "该图纸已处于封存休眠状态，无需重复封存")

        doc.temp_status = "SHELVED"
        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        shelve_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 执行项目交付封存休眠: {reason or '项目结项归档'}"
        doc.notes = (doc.notes or "") + shelve_log

        if doc.current_revision:
            doc.current_revision.temp_status = "SHELVED"
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def reactivate_temporary_document(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        project_id: Optional[int] = None,
        project_no: Optional[str] = None,
        customer_name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Document:
        """
        临时图纸同类非标再次来单【唤醒再启用】 (REACTIVATE):
        重新绑定新订货合同/项目，状态恢复为 ACTIVE。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "TEMPORARY":
            raise PLMException(20020, f"当前图纸阶段为 [{doc.drawing_stage}]，仅临时非标图纸允许执行再启用操作")

        doc.temp_status = "ACTIVE"
        if project_id is not None:
            doc.project_id = project_id
        if project_no:
            doc.project_no = project_no
        if customer_name:
            doc.customer_name = customer_name

        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        reactivate_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 唤醒再启用: {notes or '同类非标订单再次启用'}"
        if project_no:
            reactivate_log += f" (新项目: {project_no})"
        doc.notes = (doc.notes or "") + reactivate_log

        if doc.current_revision:
            doc.current_revision.temp_status = "ACTIVE"
            if project_no:
                doc.current_revision.project_no = project_no
            if customer_name:
                doc.current_revision.customer_name = customer_name
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def promote_prototype_to_standard(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        new_doc_code: Optional[str] = None,
        notes: Optional[str] = None,
        auto_link_material: bool = True
    ) -> Document:
        """
        试制图纸验证合格【申请转定型】 (PROMOTE):
        试制样机通过水压/气密/爆破测试验收合格后，将试制图转为成熟量产定型图 (STANDARD)。
        """
        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if doc.drawing_stage != "PROTOTYPE":
            raise PLMException(20022, f"当前图纸阶段为 [{doc.drawing_stage}]，仅试制图纸 (PROTOTYPE) 允许申请转定型")

        # 若指定了新的标准编码，检验唯一性
        old_code = doc.doc_code
        if new_doc_code and new_doc_code.strip() != old_code:
            clean_code = new_doc_code.strip().upper()
            exist = db.query(Document).filter(
                Document.doc_code == clean_code,
                Document.id != doc.id,
                Document.is_deleted == False
            ).first()
            if exist:
                raise PLMException(20001, f"定型图纸编码 [{clean_code}] 已存在，请更换编码")
            doc.doc_code = clean_code

        doc.prototype_source_id = doc.id
        doc.drawing_stage = "STANDARD"
        doc.temp_status = None
        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        promote_log = f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 操作人: {user.name} 试制合格转定型 (原试制编码: {old_code}): {notes or '试制合格转定型'}"
        doc.notes = (doc.notes or "") + promote_log

        if doc.current_revision:
            doc.current_revision.drawing_stage = "STANDARD"
            doc.current_revision.temp_status = None
            doc.current_revision.notes = (doc.current_revision.notes or "") + f" [试制转定型: {notes or '验收合格'}]"
            doc.current_revision.updated_by = user.name
            doc.current_revision.updated_at = datetime.utcnow()

        # 尝试图物同码自动关联
        if auto_link_material:
            cls.auto_link_material_by_code(db, doc, doc.current_revision)

        db.commit()
        db.refresh(doc)
        return doc

    @classmethod
    def clone_temporary_document_for_project(
        cls,
        db: Session,
        source_doc_id: int,
        user: User,
        target_project_id: Optional[int],
        target_project_no: str,
        target_customer_name: Optional[str],
        new_doc_code: str,
        new_doc_name: Optional[str] = None,
        notes: Optional[str] = None
    ) -> Document:
        """
        以已有图纸为基准【以图改图派生新项目临时图】:
        针对新客户/新订单的非标改制需求，完整派生独立主档与首版草稿。
        """
        source_doc = db.query(Document).filter(Document.id == source_doc_id, Document.is_deleted == False).first()
        if not source_doc:
            raise PLMException(20002, "源图文档未找到")

        clean_code = new_doc_code.strip().upper()
        exist = db.query(Document).filter(Document.doc_code == clean_code, Document.is_deleted == False).first()
        if exist:
            raise PLMException(20001, f"图文档编码 [{clean_code}] 已存在，请更换编码")

        source_rev = source_doc.current_revision

        # 创建新临时图主档
        new_doc = Document(
            doc_code=clean_code,
            doc_name=new_doc_name.strip() if new_doc_name else f"{source_doc.doc_name} ({target_project_no})",
            doc_type=source_doc.doc_type,
            drawing_stage="TEMPORARY",
            temp_status="ACTIVE",
            project_id=target_project_id,
            project_no=target_project_no,
            customer_name=target_customer_name,
            security_level=source_doc.security_level,
            status=1,
            notes=notes or f"以 [{source_doc.doc_code}] 为基线派生，用于项目 [{target_project_no}]",
            created_by=user.name
        )
        db.add(new_doc)
        db.flush()

        # 派生首版草稿版本
        new_rev = DocumentRevision(
            document_id=new_doc.id,
            revision="A",
            lifecycle_state="DRAFT",
            drawing_stage="TEMPORARY",
            temp_status="ACTIVE",
            project_no=target_project_no,
            customer_name=target_customer_name,
            file_name=source_rev.file_name if source_rev else None,
            file_path=source_rev.file_path if source_rev else None,
            file_size=source_rev.file_size if source_rev else 0,
            file_ext=source_rev.file_ext if source_rev else None,
            file_hash=source_rev.file_hash if source_rev else None,
            cad_software=source_rev.cad_software if source_rev else "CAXA",
            cad_drawing_type=source_rev.cad_drawing_type if source_rev else "PART_DRAWING",
            preview_url=source_rev.preview_url if source_rev else None,
            companion_3d_url=source_rev.companion_3d_url if source_rev else None,
            notes=f"从 [{source_doc.doc_code}] 派生初始版本",
            is_current=True,
            created_by=user.name
        )
        db.add(new_rev)
        db.flush()

        new_doc.current_revision_id = new_rev.id

        # 检查是否可图物同码关联
        cls.auto_link_material_by_code(db, new_doc, new_rev)

        db.commit()
        db.refresh(new_doc)
        return new_doc
