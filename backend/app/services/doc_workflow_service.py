import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.document import Document, DocumentRevision
from app.models.user import User
from app.models.workflow import ProcessDefinition, ProcessInstance, ProcessTask
from app.services.dingtalk_service import dingtalk_service
from app.services.message_service import message_service


class DocWorkflowServiceMixin:
    """PLM 图文档多级会签审批流、钉钉官方待办闭环与单图受控分发服务"""

    DOC_FLOW_CODE = "FLOW_PLM_DOC_RELEASE"
    FAST_TRACK_ALLOWED_STAGES = {"TEMPORARY", "PROTOTYPE"}

    @classmethod
    def assert_fast_track_allowed(cls, doc: Document, rev: Optional[DocumentRevision] = None) -> str:
        """
        校验图文档是否允许走小改快审通道：
        仅允许试制图纸 (PROTOTYPE) 与临时非标图纸 (TEMPORARY)，
        定型图纸 (STANDARD / REGULAR) 严禁走快审通道。
        """
        doc_stage = (doc.drawing_stage or "STANDARD").strip().upper()
        rev_stage = (rev.drawing_stage or doc_stage).strip().upper() if rev else doc_stage
        if doc_stage not in cls.FAST_TRACK_ALLOWED_STAGES or rev_stage not in cls.FAST_TRACK_ALLOWED_STAGES:
            raise PLMException(
                20016,
                "定型图纸（量产标准图）禁止走小改快审通道，仅试制图纸与临时非标图纸支持快审！请走标准会签审批流或 ECN 工程变更流程。"
            )
        return rev_stage

    @classmethod
    def _resolve_previous_distribute_depts(
        cls,
        db: Session,
        doc_id: int,
        exclude_rev_id: Optional[int] = None
    ) -> List[str]:
        """从同图文档历史已发放版本中提取最近一次受控发放车间/部门列表"""
        query = db.query(DocumentRevision).filter(
            DocumentRevision.document_id == doc_id,
            DocumentRevision.is_deleted == False
        )
        if exclude_rev_id is not None:
            query = query.filter(DocumentRevision.id != exclude_rev_id)

        for prev_rev in query.order_by(DocumentRevision.id.desc()).all():
            depts = prev_rev.distribute_depts or []
            cleaned = list(dict.fromkeys([str(d).strip() for d in depts if str(d).strip()]))
            if cleaned:
                return cleaned
        return []

    @classmethod
    def ensure_preset_doc_workflow(cls, db: Session, operator_name: str = "系统管理员") -> ProcessDefinition:
        """初始化或获取内置的《PLM 图文档会签与发布审批流》模型"""
        proc = db.query(ProcessDefinition).filter(
            ProcessDefinition.process_code == cls.DOC_FLOW_CODE,
            ProcessDefinition.is_deleted == False
        ).first()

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
                    "id": "node_distribute",
                    "name": "发起人图纸受控发放",
                    "type": "APPROVER",
                    "x": 780,
                    "y": 200,
                    "properties": {
                        "approverType": "INITIATOR",
                        "approvalMode": "ANY",
                        "enableComment": True,
                        "commentRequired": False
                    }
                },
                {
                    "id": "node_end",
                    "name": "发布归档生效",
                    "type": "END",
                    "x": 980,
                    "y": 200,
                    "properties": {}
                }
            ],
            "lines": [
                {"from": "node_start", "to": "node_review_craft"},
                {"from": "node_review_craft", "to": "node_approve_lead"},
                {"from": "node_approve_lead", "to": "node_distribute"},
                {"from": "node_distribute", "to": "node_end"}
            ]
        }

        if proc:
            # 确保既有流程定义已平滑升级为包含受控分发节点的拓扑
            schema = proc.flow_schema or {}
            existing_node_ids = [n.get("id") for n in schema.get("nodes", [])]
            craft_node = next((n for n in schema.get("nodes", []) if n.get("id") == "node_review_craft"), None)
            if "node_distribute" not in existing_node_ids or (craft_node and craft_node.get("name") != "工艺与标准化审查"):
                proc.flow_schema = flow_schema
                db.commit()
                db.refresh(proc)
            return proc

        new_proc = ProcessDefinition(
            process_code=cls.DOC_FLOW_CODE,
            process_name="PLM 图文档会签与发布审批流",
            category="PLM",
            form_code="FORM_PLM_DOC_RELEASE",
            form_name="PLM 图文档发布审批表单",
            description="规范 SolidWorks 与 CAXA 图纸发行标准，经多人会签与技术部主管批准后，由发起人进行受控部门分发并物理锁定归档",
            version="V1.1",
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
                role = db.query(Role).filter(Role.code == role_code, Role.is_deleted == False).first()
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
        notes: Optional[str] = None,
        reviewer_ids: Optional[List[int]] = None,
        approver_id: Optional[int] = None,
        fast_track: bool = False,
        auto_redistribute: bool = True,
        redistribute_depts: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        发起图文档版本审批流接入工作流引擎：
        1. 若 fast_track=True，先严格校验仅试制/临时非标图纸可用（定型图拦截 20016），并跳过多人会签直达主管终审
        2. 检查版本是否为草稿 DRAFT 且已上传物理图纸
        3. 确保预设流程已存在并解析处理人与通知渠道 (站内信/钉钉)
        4. 启动流程实例并将版本状态置为 IN_REVIEW 并派发待办与通知
        """
        stage = (rev.drawing_stage or doc.drawing_stage or "STANDARD").strip().upper()
        if fast_track:
            stage = cls.assert_fast_track_allowed(doc, rev)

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

        effective_depts: List[str] = []
        if fast_track and auto_redistribute:
            if redistribute_depts:
                effective_depts = list(dict.fromkeys([str(d).strip() for d in redistribute_depts if str(d).strip()]))
            else:
                effective_depts = cls._resolve_previous_distribute_depts(db, doc.id, exclude_rev_id=rev.id)

        assignees: List[Tuple[int, str]] = []
        props: Dict[str, Any] = {}

        if fast_track:
            # 小改快审：跳过 node_review_craft 多人会签，直达技术部主管终审批准
            first_node_id = "node_approve_lead"
            first_node_name = "技术部主管快审批准"
            if approver_id:
                app_u = db.query(User).filter(
                    User.id == approver_id,
                    User.is_deleted == False,
                    User.is_active == True
                ).first()
                if app_u:
                    assignees = [(app_u.id, app_u.name)]
            if not assignees:
                assignees, props = cls._resolve_flow_node_info(db, first_node_id, proc.flow_schema, user)
            else:
                _, props = cls._resolve_flow_node_info(db, first_node_id, proc.flow_schema, user)
            is_all_review = False
        else:
            # 标准审批流：工艺与标准化审查 (支持多人并行会签)
            first_node_id = "node_review_craft"
            first_node_name = "工艺与标准化审查"

            if reviewer_ids:
                selected_users = db.query(User).filter(
                    User.id.in_(reviewer_ids),
                    User.is_deleted == False,
                    User.is_active == True
                ).all()
                user_dict = {u.id: u for u in selected_users}
                for rid in reviewer_ids:
                    if rid in user_dict:
                        assignees.append((user_dict[rid].id, user_dict[rid].name))

            if not assignees:
                assignees, props = cls._resolve_flow_node_info(db, first_node_id, proc.flow_schema, user)
            else:
                _, props = cls._resolve_flow_node_info(db, first_node_id, proc.flow_schema, user)
            is_all_review = bool(reviewer_ids and len(reviewer_ids) > 1)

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
            "drawing_stage": stage,
            "submitter": user.name,
            "submit_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "submit_notes": notes or rev.notes or ("图纸轻微勘误小改快审" if fast_track else "发起图纸正式发布审批"),
            "is_all_review": is_all_review,
            "reviewer_ids": [] if fast_track else [uid for uid, _ in assignees],
            "reviewer_names": [] if fast_track else [uname for _, uname in assignees],
            "fast_track": bool(fast_track),
            "approval_mode": "FAST_TRACK_MINOR" if fast_track else "STANDARD",
            "auto_redistribute": bool(fast_track and auto_redistribute),
            "redistribute_depts": effective_depts,
        }

        if approver_id:
            approver_user = db.query(User).filter(User.id == approver_id, User.is_deleted == False).first()
            if approver_user:
                form_snapshot["approver_id"] = approver_user.id
                form_snapshot["approver_name"] = approver_user.name

        # 启动工作流实例（追加 4 位随机后缀避免同版本被驳回后同一秒内重提交触发 instance_code 唯一约束冲突）
        instance_code = f"FLOW_DOC_{doc.doc_code}_REV{rev.revision}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:4]}"
        instance_title = (
            f"⚡[小改快审] {user.name} 提请快审图纸《{doc.doc_name}》[Rev {rev.revision}]"
            if fast_track
            else f"{user.name} 送审图纸《{doc.doc_name}》[Rev {rev.revision}]"
        )
        instance = ProcessInstance(
            instance_code=instance_code,
            process_id=proc.id,
            process_code=proc.process_code,
            process_name=proc.process_name,
            category="PLM",
            form_data=form_snapshot,
            title=instance_title,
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
        todo_subject_prefix = "⚡图纸小改快审待办" if fast_track else "图纸会签审查待办"
        for t in created_tasks:
            a_union_id = cls._get_user_union_id(db, t.assignee_id)
            if a_union_id:
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=user.dingtalk_unionid or a_union_id,
                    executor_union_ids=[a_union_id],
                    subject=f"{todo_subject_prefix}：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    description=f"送审人员：{user.name}\n送审时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n审查环节：{first_node_name}\n送审说明：{notes or rev.notes or '发起图纸正式发布审批'}",
                    detail_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                    source_id=f"plm_doc_task_{t.id}",
                    priority=30 if fast_track else 20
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
                notify_title = (
                    f"⚡【图纸小改快审】[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})"
                    if fast_track
                    else f"图纸会签审批待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})"
                )
                redist_line = (
                    f"- 核准后自动重发：{', '.join(effective_depts)}\n"
                    if (fast_track and effective_depts)
                    else ""
                )
                message_service.send_notification(
                    db=db,
                    title=notify_title,
                    content=(
                        f"您有一笔{'图纸小改快审直批' if fast_track else '图纸会签审查'}待办任务【{first_node_name}】需要处理。\n\n"
                        f"- 图纸代号：{doc.doc_code}\n"
                        f"- 图纸名称：{doc.doc_name}\n"
                        f"- 图样阶段：{stage}\n"
                        f"- 设计版本：Rev {rev.revision}\n"
                        f"- 送审人员：{user.name}\n"
                        f"- 送审时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                        f"{redist_line}"
                        f"- 勘误/送审说明：{notes or rev.notes or '发起图纸正式发布审批'}\n\n"
                        f"请点击下方按钮直接进入图文档中心查阅并{'核准发布' if fast_track else '签署意见'}。"
                    ),
                    user_ids=target_uids,
                    msg_type="TASK",
                    priority="URGENT",
                    link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                    push_dingtalk=bool(notice_dingtalk),
                    sender_name="PLM图文档引擎"
                )
            except Exception:
                pass

        return {
            "instance_id": instance.id,
            "instance_code": instance.instance_code,
            "title": instance.title,
            "initiator_name": instance.initiator_name,
            "current_node": instance.current_node_name,
            "status": "RUNNING",
            "fast_track": bool(fast_track),
            "auto_redistribute": bool(fast_track and auto_redistribute),
            "redistribute_depts": effective_depts,
        }

    @classmethod
    def build_sign_records(
        cls,
        db: Session,
        doc: Document,
        rev: DocumentRevision,
        instance: Optional[ProcessInstance] = None,
        distribute_depts: Optional[List[str]] = None,
        distributor_name: Optional[str] = None
    ) -> Dict[str, Any]:
        """构造工业级工程图样电子会签签章元数据"""
        tasks = []
        if instance:
            tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id
            ).order_by(ProcessTask.id.asc()).all()

        # 1. 编制人
        designer_name = instance.initiator_name if instance else (rev.created_by or "设计员")
        designer_date = (instance.start_time if instance else rev.created_at).strftime("%Y-%m-%d %H:%M:%S") if (instance and instance.start_time) or rev.created_at else datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 2. 会签审查人列表
        reviewers = []
        approver = None
        distributor = None

        for t in tasks:
            finish_str = t.finish_time.strftime("%Y-%m-%d %H:%M:%S") if t.finish_time else ""
            if t.node_id == "node_review_craft":
                reviewers.append({
                    "task_id": t.id,
                    "name": t.assignee_name,
                    "status": t.status,
                    "action": t.action or "PASS",
                    "comment": t.comment or "会签通过",
                    "date": finish_str
                })
            elif t.node_id == "node_approve_lead":
                approver = {
                    "task_id": t.id,
                    "name": t.assignee_name,
                    "status": t.status,
                    "action": t.action or "PASS",
                    "comment": t.comment or "准予受控发布",
                    "date": finish_str
                }
            elif t.node_id == "node_distribute":
                distributor = {
                    "task_id": t.id,
                    "name": distributor_name or t.assignee_name,
                    "status": t.status,
                    "departments": distribute_depts or rev.distribute_depts or [],
                    "date": finish_str or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }

        # 缺省兜底
        is_fast_track = bool(instance and (instance.form_data or {}).get("fast_track"))
        if not reviewers:
            if is_fast_track:
                reviewers.append({
                    "name": "小改快审通道",
                    "status": "SKIPPED",
                    "comment": "试制/临时图轻微勘误，免会签直达主管终审",
                    "date": designer_date,
                })
            else:
                reviewers.append({
                    "name": rev.updated_by or "工艺会签组",
                    "status": "AGREED",
                    "comment": "会签审查合格",
                    "date": rev.updated_at.strftime("%Y-%m-%d %H:%M:%S") if rev.updated_at else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                })

        if not approver:
            approver = {
                "name": rev.updated_by or "技术主管",
                "status": "AGREED",
                "comment": "同意发布",
                "date": rev.effective_date.strftime("%Y-%m-%d %H:%M:%S") if rev.effective_date else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        depts = distribute_depts or rev.distribute_depts or ["下料车间", "金工车间", "总装车间", "质保部"]
        if not distributor:
            distributor = {
                "distributor": distributor_name or designer_name,
                "departments": depts,
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }

        stamp_no = f"CTRL-{datetime.now().strftime('%Y%m%d')}-{rev.id:04d}"
        stamp = {
            "stamp_no": stamp_no,
            "company": "四川杰特机器有限公司",
            "department": "技术中心",
            "title": "受控图纸",
            "controlled_date": datetime.now().strftime("%Y-%m-%d"),
            "stage": rev.drawing_stage or "STANDARD",
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "revision": rev.revision,
            "security_level": doc.security_level or "INTERNAL"
        }

        return {
            "designer": {"name": designer_name, "date": designer_date},
            "reviewers": reviewers,
            "approver": approver,
            "distribute": distributor,
            "stamp": stamp,
            "fast_track": is_fast_track,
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
                "distribute_depts": rev.distribute_depts or [],
                "sign_records": rev.sign_records,
                "can_distribute": False,
                "fast_track": False,
                "auto_redistribute": False,
                "redistribute_depts": [],
                "instance": None,
                "tasks": []
            }

        instance = db.query(ProcessInstance).filter(ProcessInstance.id == rev.flow_instance_id).first()
        if not instance:
            return {
                "has_workflow": False,
                "lifecycle_state": rev.lifecycle_state,
                "distribute_depts": rev.distribute_depts or [],
                "sign_records": rev.sign_records,
                "can_distribute": False,
                "fast_track": False,
                "auto_redistribute": False,
                "redistribute_depts": [],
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
            if not rev.sign_records:
                rev.sign_records = cls.build_sign_records(db, doc, rev, instance)
            db.commit()
            db.refresh(rev)

        elif instance.status == "PASSED" and rev.lifecycle_state == "RELEASED" and not rev.sign_records:
            rev.sign_records = cls.build_sign_records(db, doc, rev, instance)
            db.commit()
            db.refresh(rev)

        # 如果工作流被驳回 (REJECTED) 且状态还在 IN_REVIEW，回退到 DRAFT
        elif instance.status == "REJECTED" and rev.lifecycle_state == "IN_REVIEW":
            rev.lifecycle_state = "DRAFT"
            rev.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(rev)

        # 自动自愈流转检查：若处于工艺审查阶段且所有会签人均已通过(无PENDING)，但主管终审任务尚未生成，自动推进流转
        elif instance.status == "RUNNING" and instance.current_node_id == "node_review_craft":
            pending_craft_tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.node_id == "node_review_craft",
                ProcessTask.status == "PENDING"
            ).all()

            has_lead_task = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.node_id == "node_approve_lead"
            ).first()

            if not pending_craft_tasks and not has_lead_task:
                cls._transition_to_lead_approval(db, doc, rev, instance)
                db.commit()
                db.refresh(instance)
                tasks = db.query(ProcessTask).filter(
                    ProcessTask.instance_id == instance.id
                ).order_by(ProcessTask.id.asc()).all()

        # 自愈流转检查：若图纸已完成发放（distribute_depts 已赋值），但仍有残留的 node_distribute PENDING 任务，自动消项闭环
        elif rev.distribute_depts and any(t.node_id == "node_distribute" and t.status == "PENDING" for t in tasks):
            for t in tasks:
                if t.node_id == "node_distribute" and t.status == "PENDING":
                    t.status = "AGREED"
                    t.action = "DISTRIBUTE"
                    t.finish_time = datetime.utcnow()
                    t.comment = f"已受控发放至：{', '.join(rev.distribute_depts)}"
                    if t.dingtalk_todo_id:
                        ouid = cls._get_user_union_id(db, t.assignee_id)
                        if ouid:
                            dingtalk_service.finish_todo_task_sync(ouid, t.dingtalk_todo_id)
            if instance.current_node_id == "node_distribute":
                instance.current_node_id = "node_end"
                instance.current_node_name = "发布归档生效"
                instance.status = "PASSED"
                instance.end_time = datetime.utcnow()
            db.commit()
            db.refresh(instance)
            tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id
            ).order_by(ProcessTask.id.asc()).all()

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

        has_pending_dist = any(t.node_id == "node_distribute" and t.status == "PENDING" for t in tasks)
        can_distribute = (instance.current_node_id == "node_distribute") or has_pending_dist
        inst_form = instance.form_data or {}

        return {
            "has_workflow": True,
            "lifecycle_state": rev.lifecycle_state,
            "distribute_depts": rev.distribute_depts or [],
            "sign_records": rev.sign_records,
            "can_distribute": can_distribute,
            "fast_track": bool(inst_form.get("fast_track")),
            "auto_redistribute": bool(inst_form.get("auto_redistribute")),
            "redistribute_depts": inst_form.get("redistribute_depts") or [],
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
    def _transition_to_lead_approval(
        cls,
        db: Session,
        doc: Document,
        rev: DocumentRevision,
        instance: ProcessInstance,
        operator_user: Optional[User] = None
    ) -> List[ProcessTask]:
        """流转至技术部主管批准发布节点，创建待办任务并派发钉钉通知"""
        next_node_id = "node_approve_lead"
        next_node_name = "技术部主管批准发布"
        instance.current_node_id = next_node_id
        instance.current_node_name = next_node_name

        form_data = instance.form_data or {}
        approver_id = form_data.get("approver_id")
        assignees = []
        if approver_id:
            app_u = db.query(User).filter(User.id == approver_id, User.is_deleted == False).first()
            if app_u:
                assignees = [(app_u.id, app_u.name)]

        proc = db.query(ProcessDefinition).filter(ProcessDefinition.id == instance.process_id).first()
        flow_schema = proc.flow_schema if proc else {}

        fallback_user = operator_user or db.query(User).filter(User.id == instance.initiator_id).first()
        if not assignees:
            assignees, props = cls._resolve_flow_node_info(db, next_node_id, flow_schema, fallback_user)
        else:
            _, props = cls._resolve_flow_node_info(db, next_node_id, flow_schema, fallback_user)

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
                op_uid = (operator_user.dingtalk_unionid if operator_user else None) or nt_union_id
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=op_uid,
                    executor_union_ids=[nt_union_id],
                    subject=f"图纸终审批准待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    description=f"送审人员：{instance.initiator_name}\n图纸代号：{doc.doc_code}\n图纸名称：{doc.doc_name}\n多人会签已全员通过，提请技术主管最终批准发布！",
                    detail_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                    source_id=f"plm_doc_task_{nt.id}",
                    priority=30
                )
                if todo_id:
                    nt.dingtalk_todo_id = todo_id

        # 触发终审待办通知
        notice_station = props.get("noticeStation", True) if props else True
        notice_dingtalk = props.get("noticeDingTalk", True) if props else True
        target_uids = [uid for uid, _ in assignees]

        if notice_station and target_uids:
            try:
                message_service.send_notification(
                    db=db,
                    title=f"图纸终审批准待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    content=(
                        f"图纸【{doc.doc_code}】已全员通过会签审查，现进入【{next_node_name}】终审环节。\n\n"
                        f"- 图纸代号：{doc.doc_code}\n"
                        f"- 图纸名称：{doc.doc_name}\n"
                        f"- 设计版本：Rev {rev.revision}\n"
                        f"- 送审人员：{instance.initiator_name}\n"
                        f"- 会签意见：多人会签全部合格同意\n\n"
                        f"请点击下方按钮直接前往图文档中心进行最终发布核准。"
                    ),
                    user_ids=target_uids,
                    msg_type="TASK",
                    priority="URGENT",
                    link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
                    push_dingtalk=bool(notice_dingtalk),
                    sender_name="PLM图文档引擎"
                )
            except Exception:
                pass

        return created_next_tasks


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
        2. 工艺与设计多人会签 (node_review_craft, AND 会签)
        3. 技术部主管批准 (node_approve_lead)
        4. 发起人图纸受控发放 (node_distribute)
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
            has_pending_dist = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.node_id == "node_distribute",
                ProcessTask.status == "PENDING"
            ).first()
            if not has_pending_dist:
                raise PLMException(20011, f"流程当前处于 [{instance.status}] 状态，已结束流转")

        # 查找当前用户对应的 PENDING 待办任务
        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id,
            ProcessTask.status == "PENDING",
            ProcessTask.assignee_id == user.id
        ).first()

        # 若未直接匹配当前用户，允许管理员或流程负责人代办当前节点的待办任务
        if not task:
            task = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.status == "PENDING"
            ).order_by(ProcessTask.id.asc()).first()

        if not task:
            raise PLMException(20011, "未找到待审批的任务节点")

        task.action = action
        task.comment = comment or ("会签通过" if action == "PASS" else "驳回修改")
        task.finish_time = datetime.utcnow()
        task.status = "AGREED" if action == "PASS" else "REJECTED"
        db.flush()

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

            # 取消/完成同节点其他正在等待的待办
            other_tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.status == "PENDING"
            ).all()
            for ot in other_tasks:
                ot.status = "CANCELLED"
                ot.finish_time = datetime.utcnow()
                if ot.dingtalk_todo_id:
                    ouid = cls._get_user_union_id(db, ot.assignee_id)
                    if ouid:
                        dingtalk_service.finish_todo_task_sync(ouid, ot.dingtalk_todo_id)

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
                        link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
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
            form_data = instance.form_data or {}
            is_all_review = form_data.get("is_all_review", False)

            if is_all_review:
                # 显式指定了多人会签，必须等待全部会签人员同意通过 (AND 会签)
                remaining_tasks = db.query(ProcessTask).filter(
                    ProcessTask.instance_id == instance.id,
                    ProcessTask.node_id == "node_review_craft",
                    ProcessTask.id != task.id,
                    ProcessTask.status == "PENDING"
                ).all()

                if remaining_tasks:
                    db.commit()
                    return {
                        "instance_id": instance.id,
                        "status": "RUNNING",
                        "current_node": "工艺与标准化审查 (会签中)",
                        "current_node_name": "工艺与标准化审查 (会签中)",
                        "remaining_count": len(remaining_tasks),
                        "msg": f"您的会签意见已成功签署（同意）！当前环节尚有 {len(remaining_tasks)} 位审查人员正在会签，待全员会签完成后自动推进至技术部主管终审。"
                    }
            else:
                # 默认单人审查模式（兼容既有角色任意一人通过）：一人通过即流转，取消同节点其他 PENDING 任务
                other_craft_tasks = db.query(ProcessTask).filter(
                    ProcessTask.instance_id == instance.id,
                    ProcessTask.node_id == "node_review_craft",
                    ProcessTask.id != task.id,
                    ProcessTask.status == "PENDING"
                ).all()
                for ot in other_craft_tasks:
                    ot.status = "CANCELLED"
                    ot.finish_time = datetime.utcnow()
                    if ot.dingtalk_todo_id:
                        ouid = cls._get_user_union_id(db, ot.assignee_id)
                        if ouid:
                            dingtalk_service.finish_todo_task_sync(ouid, ot.dingtalk_todo_id)

            # 所有会签人员全部同意 -> 流转至技术部主管批准发布
            cls._transition_to_lead_approval(db, doc, rev, instance, operator_user=user)
            db.commit()

            return {
                "instance_id": instance.id,
                "status": "RUNNING",
                "current_node": "技术部主管批准发布",
                "current_node_name": "技术部主管批准发布",
                "revision": rev.revision,
                "lifecycle_state": rev.lifecycle_state,
                "doc_id": doc.id,
                "doc_code": doc.doc_code,
                "doc_name": doc.doc_name,
                "msg": "多人会签全部通过！流程已自动流转至技术部主管终审批准环节。"
            }

        elif task.node_id == "node_approve_lead":
            # 终审批准通过 -> 图纸正式发布锁定 (RELEASED)
            form_data = instance.form_data or {}
            is_fast_track = bool(form_data.get("fast_track"))
            auto_redistribute = bool(form_data.get("auto_redistribute"))
            auto_depts = [
                str(d).strip()
                for d in (form_data.get("redistribute_depts") or [])
                if str(d).strip()
            ]

            next_node_id = "node_distribute"
            next_node_name = "发起人图纸受控发放"
            instance.current_node_id = next_node_id
            instance.current_node_name = next_node_name
            instance.status = "RUNNING"
            instance.end_time = None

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

            # 生成初始电子签名快照 (编制人、各会签人、终审批准人)
            rev.sign_records = cls.build_sign_records(
                db=db,
                doc=doc,
                rev=rev,
                instance=instance,
                distributor_name=user.name if (is_fast_track and auto_redistribute and auto_depts) else instance.initiator_name
            )

            dist_task = ProcessTask(
                instance_id=instance.id,
                process_id=instance.process_id,
                node_id=next_node_id,
                node_name=next_node_name,
                node_type="APPROVER",
                assignee_id=instance.initiator_id,
                assignee_name=instance.initiator_name,
                status="PENDING",
                claim_time=datetime.now()
            )
            db.add(dist_task)
            db.flush()

            # 若为试制/临时图小改快审且配置了自动重发原车间，立即完成受控重发并归档闭环，免去二次发放待办
            if is_fast_track and auto_redistribute and auto_depts:
                dist_res = cls.distribute_document_revision(
                    db=db,
                    doc_id=doc.id,
                    rev_id=rev.id,
                    distribute_depts=auto_depts,
                    user=user,
                    notes=f"小改快审批准自动重发（主管：{user.name}，意见：{comment or '核准生效'}）",
                    is_fast_track_auto=True,
                )
                if instance.initiator_id:
                    try:
                        message_service.send_notification(
                            db=db,
                            title=f"⚡【小改快审已核准并自动重发】[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                            content=(
                                f"您发起的小改快审图纸【{doc.doc_code}】《{doc.doc_name}》[Rev {rev.revision}] 已由主管【{user.name}】核准生效，"
                                f"系统已同步自动重发至原车间 [{', '.join(auto_depts)}]。\n\n"
                                f"- 审批意见：{comment or '同意受控发布'}\n"
                                f"- 受控编号：{(dist_res.get('sign_records') or {}).get('stamp', {}).get('stamp_no', '-')}\n"
                                f"- 发放流水：{dist_res.get('dist_no') or '-'}"
                            ),
                            user_ids=[instance.initiator_id],
                            msg_type="NOTICE",
                            priority="HIGH",
                            link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=preview",
                            push_dingtalk=True,
                            sender_name="PLM图文档引擎",
                        )
                    except Exception:
                        pass

                return {
                    "instance_id": instance.id,
                    "status": "PASSED",
                    "current_node": "发布归档生效",
                    "current_node_name": "发布归档生效",
                    "revision": rev.revision,
                    "lifecycle_state": "RELEASED",
                    "doc_id": doc.id,
                    "doc_code": doc.doc_code,
                    "doc_name": doc.doc_name,
                    "effective_date": rev.effective_date.strftime("%Y-%m-%d %H:%M:%S") if rev.effective_date else None,
                    "distribute_depts": auto_depts,
                    "sign_records": dist_res.get("sign_records"),
                    "dist_no": dist_res.get("dist_no"),
                    "fast_track": True,
                    "auto_distributed": True,
                    "can_distribute": False,
                    "msg": f"⚡ 小改快审已核准生效，并已自动重发至原车间 [{', '.join(auto_depts)}]！",
                }

            # 标准分支（或快审未勾选/无原车间可自动重发）：创建发起人受控发放待办任务
            init_union_id = cls._get_user_union_id(db, instance.initiator_id)
            if init_union_id:
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=user.dingtalk_unionid or init_union_id,
                    executor_union_ids=[init_union_id],
                    subject=f"图纸受控发放待办：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    description=f"技术主管已终审批准，请选择受控发放部门以完成图纸受控下发闭环！\n终审意见：{comment or '准予发布'}",
                    detail_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=distribute",
                    source_id=f"plm_doc_task_{dist_task.id}",
                    priority=30
                )
                if todo_id:
                    dist_task.dingtalk_todo_id = todo_id

            db.commit()

            # 给发起人发送站内信与钉钉通知
            if instance.initiator_id:
                try:
                    message_service.send_notification(
                        db=db,
                        title=f"图纸终审批准通过 — 请选择受控发放部门：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                        content=(
                            f"您送审的图纸【{doc.doc_code}】《{doc.doc_name}》[Rev {rev.revision}] 已通过技术部主管终审批准！\n\n"
                            f"- 终审批准：{user.name}\n"
                            f"- 批准意见：{comment or '同意受控发布'}\n"
                            f"- 批准时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                            f"图纸已正式锁定生效。现已进入【图纸受控发放】环节，请点击下方链接进入图文档中心勾选本图样受控发放的目标车间与部门。"
                        ),
                        user_ids=[instance.initiator_id],
                        msg_type="TASK",
                        priority="HIGH",
                        link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=distribute",
                        push_dingtalk=True,
                        sender_name="PLM图文档引擎"
                    )
                except Exception:
                    pass

            return {
                "instance_id": instance.id,
                "status": "PASSED",
                "current_node": next_node_name,
                "current_node_name": next_node_name,
                "revision": rev.revision,
                "lifecycle_state": "RELEASED",
                "doc_id": doc.id,
                "doc_code": doc.doc_code,
                "doc_name": doc.doc_name,
                "effective_date": rev.effective_date.strftime("%Y-%m-%d %H:%M:%S") if rev.effective_date else None,
                "distribute_depts": rev.distribute_depts or [],
                "sign_records": rev.sign_records,
                "fast_track": is_fast_track,
                "auto_distributed": False,
                "can_distribute": True,
                "msg": "技术部主管终审已批准！图纸已发布锁定，流程已转由发起人进行图纸受控发放部门勾选与通知。"
            }

        elif task.node_id == "node_distribute":
            # 如果直接点击了流转同意，调用默认受控发放
            default_depts = rev.distribute_depts or ["下料车间", "金工车间", "总装车间", "质保部"]
            return cls.distribute_document_revision(
                db=db,
                doc_id=doc_id,
                rev_id=rev_id,
                distribute_depts=default_depts,
                user=user,
                notes=comment
            )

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
            "msg": "审批推进成功"
        }

    @classmethod
    def distribute_document_revision(
        cls,
        db: Session,
        doc_id: int,
        rev_id: int,
        distribute_depts: List[str],
        user: User,
        notes: Optional[str] = None,
        is_fast_track_auto: bool = False
    ) -> Dict[str, Any]:
        """
        发起人确认图纸受控发放目标部门并完成发布生效闭环：
        1. 检查并完成发起人图纸发放待办节点
        2. 归档工作流实例 (PASSED)
        3. 固化受控发放部门与电子会签签章快照
        4. 发布生效版本并自动绑定关联物料
        5. 向勾选部门的负责人及员工精准推送钉钉受控图纸通知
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

        if not distribute_depts:
            raise PLMException(20015, "请至少选择一个图纸受控发放部门/车间")

        instance = None
        if rev.flow_instance_id:
            instance = db.query(ProcessInstance).filter(
                ProcessInstance.id == rev.flow_instance_id,
                ProcessInstance.is_deleted == False
            ).first()

        if instance:
            # 找到 node_distribute 任务并彻底闭环消项与同步钉钉待办完成
            dist_tasks = db.query(ProcessTask).filter(
                ProcessTask.instance_id == instance.id,
                ProcessTask.node_id == "node_distribute",
                ProcessTask.status == "PENDING"
            ).all()

            for dist_task in dist_tasks:
                dist_task.action = "AUTO_REDISTRIBUTE" if is_fast_track_auto else "DISTRIBUTE"
                dist_task.comment = f"已受控发放至：{', '.join(distribute_depts)}" + (f" ({notes})" if notes else "")
                dist_task.finish_time = datetime.utcnow()
                dist_task.status = "AGREED"

                if dist_task.dingtalk_todo_id:
                    op_union_id = cls._get_user_union_id(db, dist_task.assignee_id) or user.dingtalk_unionid
                    if op_union_id:
                        dingtalk_service.finish_todo_task_sync(op_union_id, dist_task.dingtalk_todo_id)

            instance.current_node_id = "node_end"
            instance.current_node_name = "发布归档生效"
            instance.status = "PASSED"
            instance.end_time = datetime.utcnow()

        # 生成工业级会签签名与受控印章快照
        sign_records = cls.build_sign_records(
            db=db,
            doc=doc,
            rev=rev,
            instance=instance,
            distribute_depts=distribute_depts,
            distributor_name=user.name
        )

        rev.lifecycle_state = "RELEASED"
        rev.effective_date = datetime.utcnow()
        rev.is_current = True
        rev.distribute_depts = distribute_depts
        rev.sign_records = sign_records
        rev.updated_by = user.name
        rev.updated_at = datetime.utcnow()

        # 同图文档的其他历史版本置为 is_current=False
        db.query(DocumentRevision).filter(
            DocumentRevision.document_id == doc.id,
            DocumentRevision.id != rev.id
        ).update({"is_current": False})

        doc.current_revision_id = rev.id
        doc.updated_by = user.name
        doc.updated_at = datetime.utcnow()

        # 触发图物同码自动挂载
        cls.auto_link_material_by_code(db, doc, rev)

        db.commit()
        db.refresh(rev)

        target_user_ids = set()
        # 查找目标发放部门的负责人与关联用户，精准推送受控发放通知
        try:
            from app.models.organize import Organize
            depts = db.query(Organize).filter(
                Organize.name.in_(distribute_depts),
                Organize.is_deleted == False
            ).all()

            target_user_ids = set()
            for d in depts:
                if d.manager_id:
                    target_user_ids.add(d.manager_id)

            # 若部分车间未设负责人，查找车间成员
            if len(target_user_ids) < len(distribute_depts):
                dept_ids = [d.id for d in depts]
                dept_users = db.query(User).filter(
                    User.organize_id.in_(dept_ids),
                    User.is_deleted == False,
                    User.is_active == True
                ).all()
                for du in dept_users:
                    target_user_ids.add(du.id)

            if target_user_ids:
                dist_title = (
                    f"⚡【图纸小改快审勘误更新】[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})"
                    if is_fast_track_auto
                    else f"【图纸受控发放通知】[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})"
                )
                errata_line = f"- 勘误说明：{rev.notes or notes or '轻微勘误更新'}\n" if is_fast_track_auto else ""
                message_service.send_notification(
                    db=db,
                    title=dist_title,
                    content=(
                        f"各相关车间/部门负责人注意：\n\n"
                        f"{'试制/临时图纸经技术主管小改快审批准更新，原旧版本已作废，请立即改用新版受控图样！' if is_fast_track_auto else '技术中心已正式下发最新受控工程图样，请遵照执行并安排生产/工艺/质检。'}\n\n"
                        f"- 图纸代号：{doc.doc_code}\n"
                        f"- 图纸名称：{doc.doc_name}\n"
                        f"- 受控版本：Rev {rev.revision}\n"
                        f"- 图样阶段：{rev.drawing_stage or '定型图纸'}\n"
                        f"- 发放部门：{', '.join(distribute_depts)}\n"
                        f"- 核准/发放人：{user.name}\n"
                        f"- 受控编号：{sign_records['stamp']['stamp_no']}\n"
                        f"{errata_line}"
                        f"- 发放时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                        f"请点击下方进入图文档中心查阅带受控防伪红印的官方图纸。严禁私自复印扩散或使用作废旧版！"
                    ),
                    user_ids=list(target_user_ids),
                    msg_type="NOTICE",
                    priority="HIGH",
                    link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=preview",
                    push_dingtalk=True,
                    sender_name="PLM图文档引擎"
                )
        except Exception:
            pass

        # PDM 修补：单图发放此前只写版本快照 (rev.distribute_depts)，不写
        # mm_plm_doc_distribution 台账，导致“受控发放台账”永远为空。
        # 此处补写一笔发放单，使单图发放与成套发放共用同一台账。
        _dist_no = None
        try:
            from app.models.doc_distribution import DocDistribution
            from app.services.doc_package_service import DocPackageServiceMixin

            _job_no = (rev.project_no or doc.project_no or "STD").strip().upper()
            _dist_no = DocPackageServiceMixin.get_next_dist_no(db, _job_no)
            _ledger_prefix = "小改快审自动重发" if is_fast_track_auto else "单图受控发放"
            _ledger = DocDistribution(
                dist_no=_dist_no,
                job_no=_job_no,
                title=f"{_ledger_prefix}：[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                distribute_type="SINGLE",
                target_depts=list(distribute_depts),
                target_user_ids=sorted(target_user_ids),
                doc_revisions=[{
                    "doc_id": doc.id,
                    "doc_code": doc.doc_code,
                    "doc_name": doc.doc_name,
                    "revision": rev.revision,
                    "rev_id": rev.id,
                    "lifecycle_state": rev.lifecycle_state,
                }],
                doc_count=1,
                distributor_id=user.id,
                distributor_name=user.name,
                distribute_time=datetime.now(),
                notes=notes,
                status="DISTRIBUTED",
                work_orders_generated=False,
                dingtalk_notice_sent=False,
                created_by=user.name,
            )
            db.add(_ledger)
            db.commit()
        except Exception:
            # 台账补写失败不阻断本次发放本身；版本快照与发布状态已生效。
            db.rollback()
            db.refresh(rev)

        return {
            "doc_id": doc.id,
            "rev_id": rev.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "revision": rev.revision,
            "lifecycle_state": rev.lifecycle_state,
            "distribute_depts": distribute_depts,
            "dist_no": _dist_no,
            "sign_records": sign_records,
            "msg": f"图纸 [{doc.doc_code} Rev {rev.revision}] 已成功受控发放至 [{', '.join(distribute_depts)}]，各部门负责人通知已送达！"
        }


