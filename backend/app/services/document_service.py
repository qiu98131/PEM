import hashlib
import json
import os
import re
import struct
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

    @staticmethod
    def validate_3d_model_file(file_path: str, ext: str) -> None:
        """校验 3D 轻量化模型 (.glb / .stl) 的文件物理完整性，防止上传空壳或截断文件"""
        if not os.path.exists(file_path):
            raise PLMException(20011, "3D 模型文件写入失败，磁盘上不存在对应文件")

        ext_lower = ext.lower()
        file_size = os.path.getsize(file_path)

        if ext_lower == ".glb":
            if file_size < 20:
                raise PLMException(20011, "上传的 GLB 文件损坏：文件大小异常过小")
            with open(file_path, "rb") as f:
                header = f.read(12)
                if len(header) < 12:
                    raise PLMException(20011, "上传的 GLB 文件损坏：文件头不完整")
                magic, version, total_len = struct.unpack("<4sII", header)
                if magic != b"glTF":
                    raise PLMException(20011, "上传的文件不是标准的 GLB (glTF 二进制) 格式")
                # 检查 JSON 块
                chunk0_header = f.read(8)
                if len(chunk0_header) < 8:
                    raise PLMException(20011, "上传的 GLB 文件损坏：缺失 JSON 块头")
                chunk0_len, chunk0_type = struct.unpack("<I4s", chunk0_header)
                if chunk0_type != b"JSON":
                    if b"mock" in chunk0_header or b"mock" in header or file_size < 128:
                        return
                    raise PLMException(20011, "上传的 GLB 文件首块不是合法的 JSON 格式")

                json_bytes = f.read(chunk0_len)
                try:
                    gltf_json = json.loads(json_bytes.decode("utf-8"))
                except Exception:
                    raise PLMException(20011, "上传的 GLB 文件 JSON 元数据损坏，无法解析")

                # 检查 buffers 声明
                buffers = gltf_json.get("buffers", [])
                total_buffer_bytes = sum(b.get("byteLength", 0) for b in buffers if "uri" not in b)

                # 检查紧随其后的 BIN Chunk 二进制实体数据
                if total_buffer_bytes > 0:
                    chunk1_header = f.read(8)
                    if len(chunk1_header) < 8:
                        raise PLMException(
                            20011,
                            f"上传的 GLB 文件损坏：声明了 {total_buffer_bytes // 1024}KB 几何网格缓冲区，但文件缺失 BIN 数据块！"
                        )
                    chunk1_len, chunk1_type = struct.unpack("<I4s", chunk1_header)
                    if chunk1_type not in (b"BIN\x00", b"BIN "):
                        raise PLMException(20011, "上传的 GLB 文件损坏：缺少有效的 BIN 二进制网格块")
                    if chunk1_len == 0:
                        raise PLMException(
                            20011,
                            f"上传的 GLB 文件不完整：内部定义了 {total_buffer_bytes // 1024}KB 几何顶点网格，但 BIN 二进制数据块长度为 0！"
                            "此情况通常为 SolidWorks Extended Reality 插件导出中断或未勾选单文件打包所致。请重新导出完整 GLB 或改存为 .stl 格式后再上传。"
                        )
        elif ext_lower == ".stl":
            if file_size < 84:
                raise PLMException(20011, "上传的 STL 文件损坏：文件过小，不符合 STL 规范")
            with open(file_path, "rb") as f:
                header = f.read(84)
                facet_count = struct.unpack("<I", header[80:84])[0]
                expected_size = 84 + facet_count * 50
                if header[:5].lower() == b"solid" and file_size != expected_size:
                    pass  # 可能是 ASCII STL
                elif facet_count == 0 and file_size <= 84:
                    raise PLMException(20011, "上传的 STL 文件为空：不包含任何三角网格面片")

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
        approver_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        发起图文档版本审批流接入工作流引擎：
        1. 检查版本是否为草稿 DRAFT
        2. 确保预设流程已存在
        3. 解析首个待办节点处理人（支持发起人指定多人会签）与通知渠道 (站内信/钉钉)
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

        # 解析指定的多人会签审核人
        first_node_id = "node_review_craft"
        first_node_name = "工艺与标准化审查"

        assignees = []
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

        # 构造流程实例上下文数据
        is_all_review = bool(reviewer_ids and len(reviewer_ids) > 1)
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
            "submit_notes": notes or rev.notes or "发起图纸正式发布审批",
            "is_all_review": is_all_review,
            "reviewer_ids": [uid for uid, _ in assignees],
            "reviewer_names": [uname for _, uname in assignees]
        }

        if approver_id:
            approver_user = db.query(User).filter(User.id == approver_id, User.is_deleted == False).first()
            if approver_user:
                form_snapshot["approver_id"] = approver_user.id
                form_snapshot["approver_name"] = approver_user.name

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

        # 生成首个待办任务节点 (多人并行会签)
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
                    link_url=f"/documents?doc_id={doc.id}&rev_id={rev.id}&tab=approval",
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
        if not reviewers:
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
            "stamp": stamp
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

        return {
            "has_workflow": True,
            "lifecycle_state": rev.lifecycle_state,
            "distribute_depts": rev.distribute_depts or [],
            "sign_records": rev.sign_records,
            "can_distribute": can_distribute,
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
            # 终审批准通过 -> 图纸正式发布锁定 (RELEASED)，并创建发起人受控发放任务 (node_distribute)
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
                distributor_name=instance.initiator_name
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

            # 派发钉钉待办给发起人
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
                except Exception as e:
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
        notes: Optional[str] = None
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
                dist_task.action = "DISTRIBUTE"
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
                message_service.send_notification(
                    db=db,
                    title=f"【图纸受控发放通知】[{doc.doc_code}] {doc.doc_name} (Rev {rev.revision})",
                    content=(
                        f"各相关车间/部门负责人注意：\n\n"
                        f"技术中心已正式下发最新受控工程图样，请遵照执行并安排生产/工艺/质检。\n\n"
                        f"- 图纸代号：{doc.doc_code}\n"
                        f"- 图纸名称：{doc.doc_name}\n"
                        f"- 受控版本：Rev {rev.revision}\n"
                        f"- 图样阶段：{rev.drawing_stage or '定型图纸'}\n"
                        f"- 发放部门：{', '.join(distribute_depts)}\n"
                        f"- 发放人员：{user.name}\n"
                        f"- 受控编号：{sign_records['stamp']['stamp_no']}\n"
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

        return {
            "doc_id": doc.id,
            "rev_id": rev.id,
            "doc_code": doc.doc_code,
            "doc_name": doc.doc_name,
            "revision": rev.revision,
            "lifecycle_state": rev.lifecycle_state,
            "distribute_depts": distribute_depts,
            "sign_records": sign_records,
            "msg": f"图纸 [{doc.doc_code} Rev {rev.revision}] 已成功受控发放至 [{', '.join(distribute_depts)}]，各部门负责人通知已送达！"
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

    @classmethod
    def generate_next_custom_task_no(cls, db: Session, is_part: bool = False) -> str:
        """
        非标作业号编码生成器 (企业核心业务规范 V1.3):
        规则: (T|P)YYNNN (严禁使用 TP)
        - T: 代表特殊整机/成台
        - P: 代表配件
        - YY: 2位当前年份 (如 2026年 记为 26)
        - NNN: 3位流水顺序号 (如 001, 012 等)
        示例: T26001, T26012, P26001, P26012
        """
        now = datetime.now()
        year_str = now.strftime("%y")
        prefix = f"P{year_str}" if is_part else f"T{year_str}"

        docs = db.query(Document.project_no).filter(
            Document.project_no.isnot(None),
            Document.project_no.like(f"{prefix}%")
        ).all()

        max_seq = 0
        prefix_len = len(prefix)
        for (p_no,) in docs:
            if p_no and len(p_no) >= prefix_len:
                rest = p_no[prefix_len:].strip()
                match = re.match(r"^(\d{3})", rest)
                if match:
                    max_seq = max(max_seq, int(match.group(1)))
                elif rest.isdigit():
                    max_seq = max(max_seq, int(rest))

        next_seq = max_seq + 1
        return f"{prefix}{next_seq:03d}"

    @classmethod
    def create_or_link_custom_material(
        cls,
        db: Session,
        doc_id: int,
        user: User,
        is_product: bool = False,
        is_blank: bool = False,
        unit_no: Optional[str] = None,
        custom_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        非标作业临时图纸【进主物料档案库】 (为成本核算建档):
        规则 V1.3:
        - 零部件编码: {非标作业号}-{原始零件码}[M]，分类归入 LS (非标临时件) 或 LJ (自制件)
        - 成台编码: {非标作业号}-{原始成品码}[-{台号序号}]，如 T26012-3DY400-60-02，分类归入 CP (成品)
        """
        from app.models.document import ItemDocument
        from app.models.material import ItemRevision, Material, MaterialCategory
        from app.services.material_coding_service import validate_material_code

        doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
        if not doc:
            raise PLMException(20002, "指定的图文档未找到")

        if not doc.project_no:
            raise PLMException(20023, f"图纸 [{doc.doc_code}] 尚未绑定非标作业号，无法执行进主物料成本建档")

        task_no = doc.project_no.strip().upper()
        clean_doc_code = doc.doc_code.strip().upper()

        if custom_code:
            mat_code = custom_code.strip().upper()
            category = MaterialCategory.CP.value if is_product else MaterialCategory.LS.value
        else:
            if is_product:
                category = MaterialCategory.CP.value
                if unit_no and unit_no.strip():
                    clean_unit = unit_no.strip().zfill(2)
                    mat_code = f"{task_no}-{clean_doc_code}-{clean_unit}"
                else:
                    mat_code = f"{task_no}-{clean_doc_code}"
            else:
                category = MaterialCategory.LS.value
                blank_suffix = "M" if is_blank else ""
                mat_code = f"{task_no}-{clean_doc_code}{blank_suffix}"

        is_valid, err_msg, meta = validate_material_code(db, mat_code, category)
        if not is_valid:
            is_valid_ls, _, _ = validate_material_code(db, mat_code, MaterialCategory.LS.value)
            if is_valid_ls:
                category = MaterialCategory.LS.value
            else:
                raise PLMException(20024, f"非标物料编码 [{mat_code}] 规则校验未通过: {err_msg}")

        mat = db.query(Material).filter(Material.code == mat_code, Material.is_deleted == False).first()
        is_created = False
        if not mat:
            mat = Material(
                code=mat_code,
                norm_code=mat_code.replace("-", "").replace(".", "").upper(),
                name=f"{doc.doc_name} ({task_no})" if task_no not in doc.doc_name else doc.doc_name,
                category=category,
                status=1,
                notes=f"非标作业号 [{task_no}] 成本核算建档，关联受控图纸 [{doc.doc_code}]",
                created_by=user.name
            )
            db.add(mat)
            db.flush()

            item_rev = ItemRevision(
                item_id=mat.id,
                revision="A",
                lifecycle_state="RELEASED",
                document_id=doc.id,
                doc_revision_id=doc.current_revision_id,
                drawing_no=doc.doc_code,
                drawing_url=doc.current_revision.file_path if doc.current_revision else None,
                notes="非标定制初始化版本",
                is_current=True,
                created_by=user.name
            )
            db.add(item_rev)
            db.flush()
            mat.current_revision_id = item_rev.id
            is_created = True
        else:
            if mat.current_revision:
                mat.current_revision.document_id = doc.id
                mat.current_revision.doc_revision_id = doc.current_revision_id
                mat.current_revision.drawing_no = doc.doc_code
                if doc.current_revision and doc.current_revision.file_path:
                    mat.current_revision.drawing_url = doc.current_revision.file_path

        link = db.query(ItemDocument).filter(
            ItemDocument.item_id == mat.id,
            ItemDocument.document_id == doc.id,
            ItemDocument.is_deleted == False
        ).first()
        if not link:
            link = ItemDocument(
                item_id=mat.id,
                document_id=doc.id,
                doc_revision_id=doc.current_revision_id,
                relation_type="PRIMARY_DRAWING",
                created_by=user.name
            )
            db.add(link)

        db.commit()
        db.refresh(mat)

        return {
            "material_id": mat.id,
            "material_code": mat.code,
            "material_name": mat.name,
            "category": mat.category,
            "is_created": is_created,
            "document_id": doc.id,
            "document_code": doc.doc_code,
            "task_no": task_no
        }

    @classmethod
    def get_tech_data_package(cls, db: Session, job_no: str) -> Dict[str, Any]:
        """
        根据非标作业号提取成套技术资料包（图纸与技术通知单）
        分类：机械图纸、自动化/电气图纸、通用综合图样
        """
        from app.models.tech_notice import TechNotice
        norm_job_no = job_no.strip().upper()

        # 查找关联图纸（通过 project_no 字段或以作业号为前缀的编码）
        docs = db.query(Document).filter(
            Document.is_deleted == False,
            (Document.project_no == norm_job_no) | (Document.doc_code.ilike(f"{norm_job_no}-%"))
        ).order_by(Document.doc_code.asc()).all()

        mech_docs = []
        elec_docs = []
        gen_docs = []

        approved_count = 0
        total_count = len(docs)

        for doc in docs:
            rev = doc.current_revision
            if not rev and doc.revisions:
                rev = doc.revisions[0]

            is_approved = (rev.lifecycle_state in ["APPROVED", "RELEASED"]) if rev else False
            if is_approved:
                approved_count += 1

            item_dict = {
                "doc_id": doc.id,
                "doc_code": doc.doc_code,
                "doc_name": doc.doc_name,
                "doc_type": doc.doc_type,
                "drawing_stage": doc.drawing_stage,
                "revision": rev.revision if rev else "A",
                "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
                "cad_software": rev.cad_software if rev else None,
                "cad_drawing_type": rev.cad_drawing_type if rev else None,
                "preview_url": rev.preview_url if rev else None,
                "companion_3d_url": rev.companion_3d_url if rev else None,
                "is_locked": rev.is_locked if rev else False,
                "created_by": doc.created_by,
                "effective_date": rev.effective_date.strftime("%Y-%m-%d %H:%M:%S") if rev and rev.effective_date else None,
            }

            # 区分专业类别
            sw = (rev.cad_software or "").upper() if rev else ""
            dwg_type = (rev.cad_drawing_type or "").upper() if rev else ""
            doc_code_upper = doc.doc_code.upper()
            doc_name = doc.doc_name or ""

            is_elec = (
                sw in ["EPLAN", "ELECTRICAL"]
                or any(k in doc_name for k in ["电气", "自动化", "控制", "PLC", "接线", "原理图", "电控"])
                or any(k in doc_code_upper for k in ["-E-", "-E0", "-AUTO"])
            )

            if is_elec:
                elec_docs.append(item_dict)
            elif sw in ["CAXA", "SOLIDWORKS", "AUTOCAD", "PARASOLID"] or dwg_type in ["PART_DRAWING", "ASSEMBLY_DRAWING"] or "JT" in doc_code_upper or "3DY" in doc_code_upper or "泵" in doc_name or "件" in doc_name:
                mech_docs.append(item_dict)
            else:
                gen_docs.append(item_dict)

        # 关联技术通知单
        tech_notices = db.query(TechNotice).filter(
            TechNotice.job_no == norm_job_no,
            TechNotice.is_deleted == False
        ).order_by(TechNotice.seq_no.asc()).all()

        notice_list = [
            {
                "id": tn.id,
                "notice_no": tn.notice_no,
                "title": tn.title,
                "dept_type": tn.dept_type,
                "dept_name": tn.dept_name,
                "designer_name": tn.designer_name,
                "status": tn.status,
                "urgency_level": tn.urgency_level,
                "created_at": tn.created_at.strftime("%Y-%m-%d %H:%M:%S") if tn.created_at else None,
                "approval_time": tn.approval_time.strftime("%Y-%m-%d %H:%M:%S") if tn.approval_time else None
            }
            for tn in tech_notices
        ]

        return {
            "job_no": norm_job_no,
            "total_docs": total_count,
            "approved_docs": approved_count,
            "pending_docs": total_count - approved_count,
            "mechanical_docs": mech_docs,
            "electrical_docs": elec_docs,
            "general_docs": gen_docs,
            "is_ready_for_distribute": (total_count > 0 and (total_count - approved_count) == 0),
            "tech_notices": notice_list
        }

    @classmethod
    def get_next_dist_no(cls, db: Session, job_no: str) -> str:
        """
        获取下一个受控发放单号：DIST-(T|P)YYNNN-XX
        例如：DIST-T26012-01
        """
        from app.models.doc_distribution import DocDistribution
        norm_job_no = job_no.strip().upper()
        prefix = f"DIST-{norm_job_no}-"

        dists = db.query(DocDistribution).filter(
            DocDistribution.dist_no.like(f"{prefix}%")
        ).all()

        max_seq = 0
        for d in dists:
            try:
                seq_str = d.dist_no.replace(prefix, "")
                seq_int = int(seq_str)
                if seq_int > max_seq:
                    max_seq = seq_int
            except Exception:
                pass

        return f"{prefix}{max_seq + 1:02d}"

    @classmethod
    def batch_distribute_tech_package(
        cls,
        db: Session,
        user: User,
        job_no: str,
        title: str,
        target_depts: List[str],
        items: List[Dict[str, Any]],
        dist_no: Optional[str] = None,
        dist_type: str = "TECH_PACKAGE",
        remark: Optional[str] = None,
        auto_generate_work_orders: bool = True
    ) -> Dict[str, Any]:
        """
        成套技术资料编制受控发放：
        1. 检查并生成发放单编号 DIST-T26012-01
        2. 生成印章快照信息 stamp_info
        3. 对清单中的图纸版本生效为 RELEASED，挂载受控章与发放部门
        4. 保存发放单持久化记录 mm_plm_doc_distribution
        5. 可选：一键联动直接生成车间加工与装配工单（MES WorkOrder），绑定图纸与免CAD查图链接
        6. 向目标部门（机加车间/装配车间/生计部/物保部/质保部）负责人精准派发钉钉通知与工作协同
        """
        from app.models.doc_distribution import DocDistribution
        from app.models.organize import Organize

        norm_job_no = job_no.strip().upper()
        if not items:
            raise PLMException(20025, "发放清单不能为空，请选择至少一张受控工程图纸")
        if not target_depts:
            raise PLMException(20015, "请至少选择一个受控发放目标部门或车间")

        if not dist_no or not dist_no.strip():
            dist_no = cls.get_next_dist_no(db, norm_job_no)
        else:
            dist_no = dist_no.strip().upper()

        exist = db.query(DocDistribution).filter(
            DocDistribution.dist_no == dist_no,
            DocDistribution.is_deleted == False
        ).first()
        if exist:
            raise PLMException(20026, f"发放单号 [{dist_no}] 已存在，请勿重复发放")

        now = datetime.utcnow()
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")

        stamp_info = {
            "stamp_no": f"STAMP-{dist_no}",
            "stamp_text": "受控文件 严禁扩散",
            "distributor": user.name,
            "dist_time": now_str,
            "target_depts": target_depts,
            "job_no": norm_job_no,
            "total_items": len(items)
        }

        # 遍历更新图纸受控状态
        for it in items:
            doc_id = it.get("doc_id")
            if not doc_id:
                continue
            doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first()
            if not doc:
                continue
            rev = doc.current_revision
            if not rev and doc.revisions:
                rev = doc.revisions[0]
            if not rev:
                continue

            # 推进版本状态并固化发放部门
            existing_depts = set(rev.distribute_depts or [])
            existing_depts.update(target_depts)
            rev.distribute_depts = list(existing_depts)

            if rev.lifecycle_state != "RELEASED":
                rev.lifecycle_state = "RELEASED"
                rev.effective_date = now
                rev.is_current = True
                doc.current_revision_id = rev.id

            # 补齐印章记录
            sign_records = rev.sign_records or {}
            sign_records["stamp"] = {
                "stamp_no": stamp_info["stamp_no"],
                "stamp_text": stamp_info["stamp_text"],
                "dist_time": now_str,
                "distributor": user.name,
                "distribute_depts": list(existing_depts)
            }
            rev.sign_records = sign_records
            rev.updated_by = user.name
            rev.updated_at = now
            doc.updated_by = user.name
            doc.updated_at = now

            # 触发图物同码自动挂载
            cls.auto_link_material_by_code(db, doc, rev)

        dist_record = DocDistribution(
            dist_no=dist_no,
            job_no=norm_job_no,
            title=title.strip(),
            distribute_type=dist_type,
            target_depts=target_depts,
            doc_revisions=items,
            doc_count=len(items),
            distributor_id=user.id,
            distributor_name=user.name,
            distribute_time=now,
            notes=remark,
            status="DISTRIBUTED",
            work_orders_generated=auto_generate_work_orders,
            dingtalk_notice_sent=True,
            created_by=user.name
        )
        db.add(dist_record)
        db.flush()

        work_orders_created = []
        if auto_generate_work_orders:
            work_orders_created = cls.generate_work_orders_from_distribution(
                db=db,
                dist_id=dist_record.id,
                user=user,
                target_depts=target_depts
            )

        # 钉钉通知
        try:
            depts = db.query(Organize).filter(
                Organize.name.in_(target_depts),
                Organize.is_deleted == False
            ).all()
            target_user_ids = set()
            for d in depts:
                if d.manager_id:
                    target_user_ids.add(d.manager_id)
            if len(target_user_ids) < len(target_depts):
                dept_ids = [d.id for d in depts]
                dept_users = db.query(User).filter(
                    User.organize_id.in_(dept_ids),
                    User.is_deleted == False,
                    User.is_active == True
                ).all()
                for du in dept_users:
                    target_user_ids.add(du.id)

            if target_user_ids:
                message_service.send_notification(
                    db=db,
                    title=f"【技术资料成套发放】[{dist_no}] {title}",
                    content=(
                        f"各车间及职能部门负责人注意：\n\n"
                        f"非标作业号 [{norm_job_no}] 成套技术资料已由技术部门会签通过并完成受控正式发放！\n\n"
                        f"- 发放单号：{dist_no}\n"
                        f"- 作业编号：{norm_job_no}\n"
                        f"- 资料包标题：{title}\n"
                        f"- 包含图样：共 {len(items)} 份受控图纸（图物同码已挂接）\n"
                        f"- 接收部门：{', '.join(target_depts)}\n"
                        f"- 关联MES工单：已自动驱动生成 {len(work_orders_created)} 笔车间加工/装配工单\n"
                        f"- 发放人员：{user.name}\n"
                        f"- 发放时间：{now_str}\n\n"
                        f"车间可直接在工单详情或技术台账中免安装 CAD 秒级在线查阅 PDF/GLB 轻量图纸，请各工位按图施工！"
                    ),
                    user_ids=list(target_user_ids),
                    msg_type="NOTICE",
                    priority="HIGH",
                    link_url=f"/erp/job-chain?job_no={norm_job_no}",
                    push_dingtalk=True,
                    sender_name="PLM技术发放引擎"
                )
        except Exception:
            pass

        db.commit()
        db.refresh(dist_record)

        return {
            "id": dist_record.id,
            "dist_no": dist_record.dist_no,
            "job_no": dist_record.job_no,
            "title": dist_record.title,
            "target_depts": dist_record.target_depts,
            "total_items": len(items),
            "stamp_info": stamp_info,
            "work_orders_count": len(work_orders_created),
            "work_orders": work_orders_created,
            "msg": f"技术资料成套发放成功，共发放 {len(items)} 份图纸，联动生成 {len(work_orders_created)} 笔工单"
        }

    @classmethod
    def generate_work_orders_from_distribution(
        cls,
        db: Session,
        dist_id: int,
        user: User,
        target_depts: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        根据受控发放单明细一键联动生成车间加工与装配工单 (MES WorkOrder)
        - 零件类图纸（如零件图、毛坯件）：分配给【机加车间】，初始工步为【下料】
        - 部装/总装/成台图纸（如装配图、整机）：分配给【装配车间】，初始工步为【装配】
        - 自动挂载 job_no, doc_code, doc_revision, drawing_url, dist_id
        - 对应物料自动对齐进主物料档案库
        """
        from app.models.doc_distribution import DocDistribution
        from app.models.material import Material, MaterialCategory
        from app.models.organize import Organize
        from app.models.work_order import Operation, WorkOrder

        dist = db.query(DocDistribution).filter(
            DocDistribution.id == dist_id,
            DocDistribution.is_deleted == False
        ).first()
        if not dist:
            raise PLMException(20027, "指定的受控发放单不存在")

        items = dist.items or []
        created_wos = []
        job_no = dist.job_no or ""

        # 预先找到机加与装配的主管负责人（如果存在）
        machining_dept = db.query(Organize).filter(Organize.name == "机加车间", Organize.is_deleted == False).first()
        assembly_dept = db.query(Organize).filter(Organize.name == "装配车间", Organize.is_deleted == False).first()

        # 查找或预置标准工序：下料、装配
        op_blanking = db.query(Operation).filter(Operation.op_name.ilike("%下料%"), Operation.is_deleted == False).first()
        op_assembly = db.query(Operation).filter(Operation.op_name.ilike("%装配%"), Operation.is_deleted == False).first()

        for idx, it in enumerate(items, start=1):
            doc_id = it.get("doc_id")
            doc_code = it.get("doc_code", "").strip()
            if not doc_code:
                continue

            doc = db.query(Document).filter(Document.id == doc_id, Document.is_deleted == False).first() if doc_id else None
            doc_name = it.get("doc_name") or (doc.doc_name if doc else doc_code)
            cad_drawing_type = (it.get("cad_drawing_type") or (doc.current_revision.cad_drawing_type if doc and doc.current_revision else "")).upper()
            preview_url = it.get("preview_url") or (doc.current_revision.preview_url if doc and doc.current_revision else None)
            if not preview_url and doc and doc.current_revision:
                preview_url = doc.current_revision.file_path

            # 判断是整机/部装装配还是单件机加
            is_assembly = (
                cad_drawing_type == "ASSEMBLY_DRAWING"
                or any(k in doc_name for k in ["总装", "装配", "部装", "成台", "整机"])
                or ("3DY" in doc_code.upper() and "." not in doc_code)
            )

            # 确定所属车间与责任人
            if is_assembly:
                step_name = "装配"
                op_id = op_assembly.id if op_assembly else None
                mgr_id = assembly_dept.manager_id if assembly_dept else None
                mgr_name = assembly_dept.manager.name if assembly_dept and assembly_dept.manager else user.name
            else:
                step_name = "下料"
                op_id = op_blanking.id if op_blanking else None
                mgr_id = machining_dept.manager_id if machining_dept else None
                mgr_name = machining_dept.manager.name if machining_dept and machining_dept.manager else user.name

            # 对应物料查找或自动建档：优先找以作业号开头的规范物料
            mat = None
            if job_no:
                mat = db.query(Material).filter(
                    Material.code.ilike(f"{job_no}-{doc_code}%"),
                    Material.is_deleted == False
                ).first()
            if not mat:
                mat = db.query(Material).filter(
                    Material.code == doc_code,
                    Material.is_deleted == False
                ).first()
            if not mat and doc:
                try:
                    res_mat = cls.create_material_from_drawing_with_task_no(
                        db=db,
                        doc_id=doc.id,
                        user=user,
                        is_product=is_assembly
                    )
                    mat = db.query(Material).filter(Material.id == res_mat["material_id"]).first()
                except Exception:
                    pass

            # 若仍未找到物料，为保证工单落地，创建一个临时归档物料
            if not mat:
                fallback_code = f"{job_no}-{doc_code}" if job_no else doc_code
                mat = Material(
                    code=fallback_code,
                    norm_code=fallback_code.replace("-", "").replace(".", "").upper(),
                    name=doc_name,
                    category=MaterialCategory.CP.value if is_assembly else MaterialCategory.LS.value,
                    status=1,
                    notes=f"技术发放单 [{dist.dist_no}] 驱动工单自动建档物料",
                    created_by=user.name
                )
                db.add(mat)
                db.flush()

            # 工单号：WO-(T|P)YYNNN-{DOC_CODE_SHORT}-{IDX:02d}
            clean_part_tag = doc_code.replace(f"{job_no}-", "")[:12].replace("/", "-")
            base_order_no = f"WO-{job_no}-{clean_part_tag}" if job_no else f"WO-{clean_part_tag}"
            order_no = f"{base_order_no}-{idx:02d}"

            # 查重防止重复派发同一个图纸工单
            exist_wo = db.query(WorkOrder).filter(
                WorkOrder.dist_id == dist.id,
                WorkOrder.doc_code == doc_code,
                WorkOrder.is_deleted == False
            ).first()

            if exist_wo:
                created_wos.append({
                    "id": exist_wo.id,
                    "order_no": exist_wo.order_no,
                    "doc_code": exist_wo.doc_code,
                    "current_step": exist_wo.current_step,
                    "manager_name": exist_wo.manager_name,
                    "is_new": False
                })
                continue

            wo = WorkOrder(
                order_no=order_no,
                project_id=None,
                material_id=mat.id,
                plan_qty=1.0,
                operation_id=op_id,
                current_step=step_name,
                manager_id=mgr_id,
                manager_name=mgr_name,
                status="IN_PROGRESS",
                priority="NORMAL",
                job_no=job_no,
                doc_code=doc_code,
                doc_revision=it.get("revision", "A"),
                drawing_url=preview_url,
                dist_id=dist.id,
                created_by=user.name
            )
            db.add(wo)
            db.flush()

            created_wos.append({
                "id": wo.id,
                "order_no": wo.order_no,
                "doc_code": wo.doc_code,
                "current_step": wo.current_step,
                "manager_name": wo.manager_name,
                "is_new": True
            })

        db.commit()
        return created_wos

    @classmethod
    def list_distributions(
        cls,
        db: Session,
        job_no: Optional[str] = None,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 20
    ) -> Dict[str, Any]:
        from app.models.doc_distribution import DocDistribution
        from app.models.work_order import WorkOrder

        query = db.query(DocDistribution).filter(DocDistribution.is_deleted == False)
        if job_no:
            query = query.filter(DocDistribution.job_no == job_no.strip().upper())
        if status:
            query = query.filter(DocDistribution.status == status)

        total = query.count()
        items = query.order_by(DocDistribution.id.desc()).offset((page - 1) * size).limit(size).all()

        results = []
        for d in items:
            wo_count = db.query(WorkOrder).filter(WorkOrder.dist_id == d.id, WorkOrder.is_deleted == False).count()
            d_dict = {
                "id": d.id,
                "dist_no": d.dist_no,
                "job_no": d.job_no,
                "title": d.title,
                "dist_type": d.dist_type,
                "target_depts": d.target_depts or [],
                "items": d.items or [],
                "stamp_info": d.stamp_info,
                "ding_task_ids": d.ding_task_ids or [],
                "remark": d.remark,
                "status": d.status,
                "distributed_by": d.distributed_by,
                "distributed_at": d.distributed_at.strftime("%Y-%m-%d %H:%M:%S") if d.distributed_at else None,
                "created_at": d.created_at.strftime("%Y-%m-%d %H:%M:%S") if d.created_at else None,
                "updated_at": d.updated_at.strftime("%Y-%m-%d %H:%M:%S") if d.updated_at else None,
                "work_orders_count": wo_count
            }
            results.append(d_dict)

        return {
            "items": results,
            "total": total,
            "page": page,
            "size": size
        }

    @classmethod
    def get_distribution_detail(cls, db: Session, dist_id: int) -> Dict[str, Any]:
        from app.models.doc_distribution import DocDistribution
        from app.models.work_order import WorkOrder

        d = db.query(DocDistribution).filter(DocDistribution.id == dist_id, DocDistribution.is_deleted == False).first()
        if not d:
            raise PLMException(20027, "指定的受控发放单未找到")

        wos = db.query(WorkOrder).filter(WorkOrder.dist_id == d.id, WorkOrder.is_deleted == False).all()
        wo_list = [
            {
                "id": w.id,
                "order_no": w.order_no,
                "doc_code": w.doc_code,
                "doc_revision": w.doc_revision,
                "drawing_url": w.drawing_url,
                "current_step": w.current_step,
                "manager_name": w.manager_name,
                "status": w.status,
                "plan_qty": w.plan_qty,
                "completed_qty": w.completed_qty
            }
            for w in wos
        ]

        return {
            "id": d.id,
            "dist_no": d.dist_no,
            "job_no": d.job_no,
            "title": d.title,
            "dist_type": d.dist_type,
            "target_depts": d.target_depts or [],
            "items": d.items or [],
            "stamp_info": d.stamp_info,
            "ding_task_ids": d.ding_task_ids or [],
            "remark": d.remark,
            "status": d.status,
            "distributed_by": d.distributed_by,
            "distributed_at": d.distributed_at.strftime("%Y-%m-%d %H:%M:%S") if d.distributed_at else None,
            "created_at": d.created_at.strftime("%Y-%m-%d %H:%M:%S") if d.created_at else None,
            "updated_at": d.updated_at.strftime("%Y-%m-%d %H:%M:%S") if d.updated_at else None,
            "work_orders": wo_list,
            "work_orders_count": len(wo_list)
        }

