import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.bom import BOMHeader, BOMItem
from app.models.document import Document
from app.models.material import Material
from app.models.user import User
from app.models.workflow import ProcessDefinition, ProcessInstance, ProcessTask


class BOMService:
    """
    PLM 多级产品结构与 BOM 核心业务服务
    能力：
    1. 多级卷积平铺汇总清单 (Aggregated BOM / 生产与采购总清单)
    2. 备件定额方案一 (主装配定额与备件定额独立核算汇总)
    3. 图物一体化关联检测 (关联二维/三维工程图文档与在线查图链接)
    4. 接入工作流引擎 (FLOW_PLM_BOM_RELEASE 自动注册、送审、会签与发布锁定)
    """

    BOM_FLOW_CODE = "FLOW_PLM_BOM_RELEASE"

    @classmethod
    def ensure_preset_bom_workflow(cls, db: Session) -> ProcessDefinition:
        """
        自动注册并发布内置《PLM 工程 BOM 会签与发布审批流》
        节点拓扑:
        设计员编制送审 (START) -> 工艺与标准化审查 (APPROVER) -> 技术部主管批准 (APPROVER) -> 归档生效锁定 (END)
        """
        proc = db.query(ProcessDefinition).filter(
            ProcessDefinition.process_code == cls.BOM_FLOW_CODE,
            ProcessDefinition.is_deleted == False
        ).first()
        if proc:
            return proc

        flow_schema = {
            "type": "GRAPH",
            "nodes": [
                {
                    "id": "node_start",
                    "name": "设计员编制送审",
                    "type": "START",
                    "x": 120,
                    "y": 240,
                    "properties": {"initiatorType": "ALL"}
                },
                {
                    "id": "node_review_craft",
                    "name": "工艺与标准化审查",
                    "type": "APPROVER",
                    "x": 420,
                    "y": 240,
                    "properties": {
                        "approverType": "ROLE",
                        "roleCode": "ENGINEER",
                        "approvalMode": "ANY",
                        "enableComment": True
                    }
                },
                {
                    "id": "node_approve_lead",
                    "name": "技术部主管批准发布",
                    "type": "APPROVER",
                    "x": 760,
                    "y": 240,
                    "properties": {
                        "approverType": "ROLE",
                        "roleCode": "ADMIN",
                        "approvalMode": "ANY",
                        "enableComment": True
                    }
                },
                {
                    "id": "node_end",
                    "name": "发布归档生效",
                    "type": "END",
                    "x": 1080,
                    "y": 240,
                    "properties": {}
                }
            ],
            "lines": [
                {"id": "l_b1", "from": "node_start", "fromPort": "right", "to": "node_review_craft", "toPort": "left", "label": "送审"},
                {"id": "l_b2", "from": "node_review_craft", "fromPort": "right", "to": "node_approve_lead", "toPort": "left", "label": "会签合格"},
                {"id": "l_b3", "from": "node_approve_lead", "fromPort": "right", "to": "node_end", "toPort": "left", "label": "准予发布"}
            ]
        }

        proc = ProcessDefinition(
            process_code=cls.BOM_FLOW_CODE,
            process_name="PLM 工程 BOM 会签与发布审批流",
            category="PLM",
            form_code="FORM_PLM_BOM_RELEASE",
            form_name="PLM 工程 BOM 发布单",
            flow_schema=flow_schema,
            version="V1.0",
            status="PUBLISHED",
            icon="Share",
            description="规范产品结构与多级BOM受控流转，经工艺会签与技术部主管终审后自动发布锁定生效"
        )
        db.add(proc)
        db.commit()
        db.refresh(proc)
        return proc

    @classmethod
    def calculate_aggregated_bom(cls, db: Session, bom_id: int) -> Dict[str, Any]:
        """
        多级卷积平铺汇总算法 (Aggregated BOM / 生产领料与外购采购汇总清单)
        全树递归累加相同物料的主用量与备件定额（方案一独立字段），并关联工程图纸。
        """
        root_bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not root_bom:
            raise PLMException(20003, "指定的BOM单据不存在")

        # 收集聚合数据: material_id -> info
        mat_map: Dict[int, Dict[str, Any]] = {}

        def traverse_bom(bom: BOMHeader, parent_factor: float = 1.0, visited: Optional[set] = None, depth: int = 0):
            if visited is None:
                visited = set()

            if bom.material_id in visited or depth > 25:
                return

            current_visited = visited.copy()
            current_visited.add(bom.material_id)

            for item in bom.items:
                if item.is_deleted:
                    continue

                mid = item.child_material_id
                assembly_qty = float(item.quantity) * parent_factor
                spare_qty = float(item.spare_qty or 0.0) * parent_factor
                pos = item.position_no or ""

                if mid not in mat_map:
                    child_mat = db.query(Material).filter(Material.id == mid).first()
                    if not child_mat:
                        continue
                    rev = child_mat.current_revision
                    mat_map[mid] = {
                        "material_id": child_mat.id,
                        "code": child_mat.code,
                        "norm_code": child_mat.norm_code,
                        "name": child_mat.name,
                        "category": child_mat.category,
                        "spec": rev.spec if rev else "",
                        "material_type": rev.material_type if rev else "",
                        "pressure_rating": rev.pressure_rating if rev else None,
                        "revision": rev.revision if rev else "A",
                        "unit": item.unit or child_mat.unit or "件",
                        "total_assembly_qty": 0.0,
                        "total_spare_qty": 0.0,
                        "positions": set(),
                        "occurrences": 0,
                        "is_wear_part": bool(item.is_wear_part or (rev.is_wear_part if rev else False)),
                    }

                if item.is_wear_part or (rev and rev.is_wear_part):
                    mat_map[mid]["is_wear_part"] = True

                mat_map[mid]["total_assembly_qty"] += assembly_qty
                mat_map[mid]["total_spare_qty"] += spare_qty
                mat_map[mid]["occurrences"] += 1
                if pos:
                    mat_map[mid]["positions"].add(pos)

                # 智能探查是否有下级子 BOM（优先生效已发布）
                sub_bom = db.query(BOMHeader).filter(
                    BOMHeader.material_id == mid,
                    BOMHeader.status == "RELEASED",
                    BOMHeader.is_current_effective == True,
                    BOMHeader.is_deleted == False
                ).first()

                if not sub_bom:
                    sub_bom = db.query(BOMHeader).filter(
                        BOMHeader.material_id == mid,
                        BOMHeader.is_deleted == False
                    ).order_by(BOMHeader.id.desc()).first()

                if sub_bom and sub_bom.items:
                    traverse_bom(sub_bom, parent_factor=assembly_qty, visited=current_visited, depth=depth + 1)

        traverse_bom(root_bom, parent_factor=1.0)

        # 关联图文档信息
        all_codes = [m["code"] for m in mat_map.values()]
        doc_map: Dict[str, Any] = {}
        if all_codes:
            docs = db.query(Document).filter(
                Document.doc_code.in_(all_codes),
                Document.is_deleted == False
            ).all()
            from app.services.document_service import DocumentService
            for d in docs:
                rev = d.current_revision
                doc_map[d.doc_code] = {
                    "doc_id": d.id,
                    "doc_code": d.doc_code,
                    "doc_name": d.doc_name,
                    "doc_type": d.doc_type,
                    "revision": rev.revision if rev else "A",
                    "lifecycle_state": rev.lifecycle_state if rev else "DRAFT",
                    "file_name": rev.file_name if rev else None,
                    "preview_url": rev.preview_url if rev else None,
                    "file_path": rev.file_path if rev else None,
                    "is_previewable": bool(
                        DocumentService.is_2d_preview_url(rev.preview_url)
                        or ((rev.file_ext or "").lower() in DocumentService.PREVIEW_2D_EXTS)
                    ) if rev else False
                }

        items: List[Dict[str, Any]] = []
        total_assembly_sum = 0.0
        total_spare_sum = 0.0
        cat_counts: Dict[str, int] = {"CP": 0, "BJ": 0, "LJ": 0, "WG": 0, "BZ": 0}

        for mid, data in mat_map.items():
            tot_ass = round(data["total_assembly_qty"], 3)
            tot_sp = round(data["total_spare_qty"], 3)
            grand = round(tot_ass + tot_sp, 3)
            total_assembly_sum += tot_ass
            total_spare_sum += tot_sp
            cat = data["category"] or "LJ"
            cat_counts[cat] = cat_counts.get(cat, 0) + 1

            code = data["code"]
            items.append({
                "material_id": mid,
                "code": code,
                "norm_code": data["norm_code"],
                "name": data["name"],
                "category": cat,
                "spec": data["spec"],
                "material_type": data["material_type"],
                "pressure_rating": data["pressure_rating"],
                "revision": data["revision"],
                "unit": data["unit"],
                "total_assembly_qty": tot_ass,
                "total_spare_qty": tot_sp,
                "grand_total_qty": grand,
                "is_wear_part": bool(data.get("is_wear_part", False)),
                "positions_summary": ", ".join(sorted(data["positions"])) if data["positions"] else "-",
                "occurrences": data["occurrences"],
                "has_drawing": code in doc_map,
                "drawing_info": doc_map.get(code)
            })

        # 排序：自制件/部件前置，标准件/外购件后置
        category_order = {"CP": 1, "BJ": 2, "LJ": 3, "WG": 4, "BZ": 5}
        items.sort(key=lambda x: (category_order.get(x["category"], 9), x["code"]))

        return {
            "bom_id": root_bom.id,
            "bom_code": root_bom.bom_code,
            "version": root_bom.version,
            "status": root_bom.status,
            "total_items_count": len(items),
            "total_assembly_units": round(total_assembly_sum, 3),
            "total_spare_units": round(total_spare_sum, 3),
            "grand_total_units": round(total_assembly_sum + total_spare_sum, 3),
            "category_counts": cat_counts,
            "items": items
        }

    @classmethod
    def submit_for_approval(cls, db: Session, bom_id: int, current_user: User, notes: str = "") -> Dict[str, Any]:
        """
        发起 BOM 会签审批流 (FLOW_PLM_BOM_RELEASE)
        将 BOM 状态更新为 IN_REVIEW 并创建工作流实例
        """
        bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not bom:
            raise PLMException(20003, "指定的BOM单据不存在")

        if bom.status == "RELEASED":
            raise PLMException(20008, f"BOM [{bom.bom_code}] 已经是已发布生效状态，无需发起送审")

        if bom.status == "IN_REVIEW":
            raise PLMException(20009, f"BOM [{bom.bom_code}] 已在会签审批中，请勿重复提交")

        proc_def = cls.ensure_preset_bom_workflow(db)
        inst_code = f"FLOW-BOM-{bom.id}-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        instance = ProcessInstance(
            process_id=proc_def.id,
            process_code=proc_def.process_code,
            process_name=proc_def.process_name,
            category=proc_def.category,
            instance_code=inst_code,
            title=f"【BOM会签发布】{bom.bom_code} (版本 {bom.version})",
            initiator_id=current_user.id,
            initiator_name=current_user.name,
            current_node_id="node_review_craft",
            current_node_name="工艺与标准化审查",
            status="RUNNING",
            form_data={
                "bom_id": bom.id,
                "bom_code": bom.bom_code,
                "version": bom.version,
                "family_id": bom.bom_family_id,
                "submit_notes": notes
            },
            start_time=datetime.utcnow(),
            is_deleted=False
        )
        db.add(instance)
        db.flush()

        # 创建工艺工程师审查任务
        task = ProcessTask(
            instance_id=instance.id,
            process_id=proc_def.id,
            node_id="node_review_craft",
            node_name="工艺与标准化审查",
            node_type="APPROVER",
            assignee_id=current_user.id,
            assignee_name="工艺部标准化主管",
            status="PENDING",
            is_deleted=False
        )
        db.add(task)

        bom.status = "IN_REVIEW"
        bom.flow_instance_id = instance.id
        bom.updated_by = current_user.name
        bom.updated_at = datetime.utcnow()

        db.commit()
        db.refresh(bom)
        db.refresh(instance)

        return {
            "bom_id": bom.id,
            "bom_code": bom.bom_code,
            "status": bom.status,
            "flow_instance_id": instance.id,
            "instance_code": instance.instance_code,
            "current_node_name": instance.current_node_name
        }

    @classmethod
    def sync_workflow_status(cls, db: Session, bom_id: int) -> Dict[str, Any]:
        """
        获取或同步 BOM 的工作流审批进度
        当流程办结 (PASSED) 时，自动将 BOM 状态推进为 RELEASED 并锁定当前生效
        """
        bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not bom:
            raise PLMException(20003, "指定的BOM单据不存在")

        if not bom.flow_instance_id:
            return {
                "has_workflow": False,
                "status": bom.status,
                "msg": "该BOM尚未接入或发起工作流审批"
            }

        instance = db.query(ProcessInstance).filter(
            ProcessInstance.id == bom.flow_instance_id,
            ProcessInstance.is_deleted == False
        ).first()
        if not instance:
            return {"has_workflow": False, "status": bom.status}

        tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id,
            ProcessTask.is_deleted == False
        ).order_by(ProcessTask.id.asc()).all()

        # 如果工作流通过且当前 BOM 还在 IN_REVIEW，自动发布生效
        if instance.status == "PASSED" and bom.status == "IN_REVIEW":
            # 1. 同家族其他版本置为非当前生效
            db.query(BOMHeader).filter(
                BOMHeader.bom_family_id == bom.bom_family_id,
                BOMHeader.id != bom.id
            ).update({"is_current_effective": False})

            bom.status = "RELEASED"
            bom.is_current_effective = True
            bom.effective_from = datetime.utcnow()
            bom.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(bom)

        elif instance.status == "REJECTED" and bom.status == "IN_REVIEW":
            bom.status = "DRAFT"
            bom.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(bom)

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
            "status": bom.status,
            "is_current_effective": bom.is_current_effective,
            "instance": {
                "id": instance.id,
                "instance_code": instance.instance_code,
                "status": instance.status,
                "current_node_name": instance.current_node_name,
                "start_time": instance.start_time.strftime("%Y-%m-%d %H:%M:%S") if instance.start_time else None,
                "end_time": instance.end_time.strftime("%Y-%m-%d %H:%M:%S") if instance.end_time else None,
            },
            "tasks": task_list
        }

    @classmethod
    def approve_node(cls, db: Session, bom_id: int, current_user: User, action: str, comment: str) -> Dict[str, Any]:
        """
        审批推进节点 (PASS / REJECT)
        node_review_craft (工艺会签) -> node_approve_lead (技术主管终审) -> node_end (发布)
        """
        bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not bom or not bom.flow_instance_id:
            raise PLMException(20003, "未找到关联的审批流实例")

        instance = db.query(ProcessInstance).filter(ProcessInstance.id == bom.flow_instance_id).first()
        if not instance or instance.status != "RUNNING":
            raise PLMException(20009, "当前工作流非流转中状态，无法操作")

        curr_task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == instance.id,
            ProcessTask.status == "PENDING"
        ).order_by(ProcessTask.id.desc()).first()

        if not curr_task:
            raise PLMException(20009, "未找到待处理的审批节点任务")

        act_upper = action.upper()
        if act_upper == "REJECT":
            curr_task.status = "REJECTED"
            curr_task.action = "REJECT"
            curr_task.comment = comment or "审查未通过，退回设计草稿"
            curr_task.finish_time = datetime.utcnow()

            instance.status = "REJECTED"
            instance.current_node_name = "已驳回退回"
            instance.end_time = datetime.utcnow()

            bom.status = "DRAFT"
            bom.updated_at = datetime.utcnow()
            db.commit()
            return {"status": "REJECTED", "msg": "已驳回，BOM 已退回设计草稿状态"}

        elif act_upper == "PASS":
            curr_task.status = "AGREED"
            curr_task.action = "AGREE"
            curr_task.comment = comment or "工艺会签审查合格，准予发布"
            curr_task.finish_time = datetime.utcnow()

            if curr_task.node_id == "node_review_craft":
                # 流转至技术部主管批准
                instance.current_node_id = "node_approve_lead"
                instance.current_node_name = "技术部主管批准发布"
                next_task = ProcessTask(
                    instance_id=instance.id,
                    process_id=instance.process_id,
                    node_id="node_approve_lead",
                    node_name="技术部主管批准发布",
                    node_type="APPROVER",
                    assignee_id=current_user.id,
                    assignee_name="技术质量部总工",
                    status="PENDING",
                    is_deleted=False
                )
                db.add(next_task)
                db.commit()
                return {"status": "IN_REVIEW", "msg": "工艺审查已通过，流转至技术主管终审"}

            elif curr_task.node_id == "node_approve_lead":
                # 终审通过，流程办结并自动发布锁定
                instance.current_node_id = "node_end"
                instance.current_node_name = "发布归档生效"
                instance.status = "PASSED"
                instance.end_time = datetime.utcnow()

                # 自动切换为当前生效
                db.query(BOMHeader).filter(
                    BOMHeader.bom_family_id == bom.bom_family_id,
                    BOMHeader.id != bom.id
                ).update({"is_current_effective": False})

                bom.status = "RELEASED"
                bom.is_current_effective = True
                bom.effective_from = datetime.utcnow()
                bom.updated_at = datetime.utcnow()
                db.commit()
                return {"status": "RELEASED", "msg": "主管批准通过！BOM 已成功发布生效并锁定！"}

        raise PLMException(10001, f"不支持的审批动作: {action}")

    @classmethod
    def derive_mbom_from_ebom(
        cls,
        db: Session,
        ebom_id: int,
        current_user: User,
        new_version: Optional[str] = "V1.0",
        notes: Optional[str] = None
    ) -> BOMHeader:
        """
        对标西门子 Teamcenter 核心能力：由工程设计 EBOM 派生转化工艺制造 MBOM
        1. 必须基于 EBOM 派生；
        2. 继承母件及其版本，创建 bom_type='MBOM' 的制造BOM；
        3. 建立单据级外键关联 source_bom_id；
        4. 复制装配子项并建立行级精准对齐追踪 source_bom_item_id。
        """
        ebom = db.query(BOMHeader).filter(BOMHeader.id == ebom_id, BOMHeader.is_deleted == False).first()
        if not ebom:
            raise PLMException(20003, "指定的源工程设计BOM不存在")

        if ebom.bom_type != "EBOM":
            raise PLMException(20002, f"仅支持从工程设计BOM (EBOM) 派生制造BOM，当前源BOM类型为: {ebom.bom_type}")

        target_ver = (new_version or ebom.version or "V1.0").strip()

        # 检查同一母件下是否已有同版本的 MBOM
        existing_mbom = db.query(BOMHeader).filter(
            BOMHeader.material_id == ebom.material_id,
            BOMHeader.bom_type == "MBOM",
            BOMHeader.version == target_ver,
            BOMHeader.is_deleted == False
        ).first()
        if existing_mbom:
            raise PLMException(20002, f"该母件已存在版本为 [{target_ver}] 的制造BOM [{existing_mbom.bom_code}]，禁止重复创建！")

        mat = ebom.material
        mat_code = mat.code if mat else f"MAT-{ebom.material_id}"
        mbom_code = f"BOM-M-{mat_code}-{target_ver}"
        if db.query(BOMHeader).filter(BOMHeader.bom_code == mbom_code, BOMHeader.is_deleted == False).first():
            mbom_code = f"BOM-M-{mat_code}-{target_ver}-{uuid.uuid4().hex[:4].upper()}"

        mbom_family = f"FAM-M-{mat_code}"

        mbom = BOMHeader(
            bom_family_id=mbom_family,
            bom_code=mbom_code,
            material_id=ebom.material_id,
            item_revision_id=ebom.item_revision_id,
            bom_type="MBOM",
            version=target_ver,
            status="DRAFT",
            is_current_effective=False,
            source_bom_id=ebom.id,
            notes=notes or f"由设计BOM [{ebom.bom_code}] 转化派生的制造装配BOM",
            created_by=current_user.name
        )
        db.add(mbom)
        db.flush()

        # 复制直接子项并建立行级追踪
        for item in ebom.items:
            if item.is_deleted:
                continue
            m_item = BOMItem(
                bom_id=mbom.id,
                child_material_id=item.child_material_id,
                child_revision_id=item.child_revision_id,
                source_bom_item_id=item.id,
                item_category=item.item_category or "STANDARD",
                quantity=item.quantity,
                spare_qty=item.spare_qty or 0.0,
                unit=item.unit or "件",
                position_no=item.position_no,
                process_notes=item.process_notes,
                is_substitute=item.is_substitute,
                substitute_group=item.substitute_group,
                is_wear_part=item.is_wear_part,
                created_by=current_user.name
            )
            db.add(m_item)

        db.commit()
        db.refresh(mbom)
        return mbom

    @classmethod
    def get_ebom_mbom_alignment(cls, db: Session, ebom_id: int, mbom_id: int) -> Dict[str, Any]:
        """
        西门子 Teamcenter 风格 Multi-BOM Alignment 对齐比对引擎
        状态枚举：
        - ALIGNED (绿灯): MBOM 包含该设计件且数量/位号完全一致
        - QTY_MISMATCH (黄灯): MBOM 包含该设计件，但装配数量与设计不一致
        - MISSING_IN_MBOM (红灯): EBOM 中设计了此零件，但 MBOM 尚未消耗（严重漏料告警）
        - MBOM_ONLY (蓝灯): 工艺/制造独有项（如辅料胶水、工装夹具、过程件）
        """
        ebom = db.query(BOMHeader).filter(BOMHeader.id == ebom_id, BOMHeader.is_deleted == False).first()
        mbom = db.query(BOMHeader).filter(BOMHeader.id == mbom_id, BOMHeader.is_deleted == False).first()

        if not ebom or not mbom:
            raise PLMException(20003, "对比的BOM单据不存在")

        # 聚合 EBOM 零件清单
        ebom_map: Dict[int, Dict[str, Any]] = {}
        for item in ebom.items:
            if item.is_deleted:
                continue
            mid = item.child_material_id
            if mid not in ebom_map:
                ebom_map[mid] = {
                    "material_id": mid,
                    "quantity": 0.0,
                    "positions": [],
                    "revisions": set(),
                    "unit": item.unit or "件",
                    "item_category": item.item_category or "STANDARD"
                }
            ebom_map[mid]["quantity"] += item.quantity
            if item.position_no:
                ebom_map[mid]["positions"].append(item.position_no)
            if item.child_revision:
                ebom_map[mid]["revisions"].add(item.child_revision.revision)

        # 聚合 MBOM 零件清单
        mbom_map: Dict[int, Dict[str, Any]] = {}
        for item in mbom.items:
            if item.is_deleted:
                continue
            mid = item.child_material_id
            if mid not in mbom_map:
                mbom_map[mid] = {
                    "material_id": mid,
                    "quantity": 0.0,
                    "positions": [],
                    "revisions": set(),
                    "unit": item.unit or "件",
                    "item_category": item.item_category or "STANDARD"
                }
            mbom_map[mid]["quantity"] += item.quantity
            if item.position_no:
                mbom_map[mid]["positions"].append(item.position_no)
            if item.child_revision:
                mbom_map[mid]["revisions"].add(item.child_revision.revision)

        all_mids = set(ebom_map.keys()).union(set(mbom_map.keys()))
        diff_items: List[Dict[str, Any]] = []

        aligned_count = 0
        mismatch_count = 0
        missing_count = 0
        auxiliary_count = 0

        # 批量加载物料，消除循环逐行查询的 N+1 瓶颈
        mats = db.query(Material).filter(Material.id.in_(all_mids)).all() if all_mids else []
        mat_dict = {m.id: m for m in mats}

        for mid in all_mids:
            mat = mat_dict.get(mid)
            mat_code = mat.code if mat else f"MAT-{mid}"
            mat_name = mat.name if mat else "未知物料"
            mat_cat = mat.category if mat else "LJ"

            e_data = ebom_map.get(mid)
            m_data = mbom_map.get(mid)

            if e_data and not m_data:
                # 漏料
                status = "MISSING_IN_MBOM"
                missing_count += 1
                diff_items.append({
                    "material_id": mid,
                    "code": mat_code,
                    "name": mat_name,
                    "category": mat_cat,
                    "item_category": e_data["item_category"],
                    "alignment_status": status,
                    "ebom_quantity": e_data["quantity"],
                    "mbom_quantity": None,
                    "unit": e_data["unit"],
                    "ebom_position": ", ".join(e_data["positions"]) if e_data["positions"] else None,
                    "mbom_position": None,
                    "ebom_revision": ", ".join(sorted(e_data["revisions"])) if e_data["revisions"] else None,
                    "mbom_revision": None,
                    "notes": "设计包含该零件，制造BOM中尚未配置消耗"
                })
            elif not e_data and m_data:
                # 制造辅料/独有
                status = "MBOM_ONLY"
                auxiliary_count += 1
                diff_items.append({
                    "material_id": mid,
                    "code": mat_code,
                    "name": mat_name,
                    "category": mat_cat,
                    "item_category": m_data["item_category"],
                    "alignment_status": status,
                    "ebom_quantity": None,
                    "mbom_quantity": m_data["quantity"],
                    "unit": m_data["unit"],
                    "ebom_position": None,
                    "mbom_position": ", ".join(m_data["positions"]) if m_data["positions"] else None,
                    "ebom_revision": None,
                    "mbom_revision": ", ".join(sorted(m_data["revisions"])) if m_data["revisions"] else None,
                    "notes": "工艺装配辅料/工装/新增件"
                })
            else:
                # 双方均有，核对数量
                e_qty = round(e_data["quantity"], 3)
                m_qty = round(m_data["quantity"], 3)
                if abs(e_qty - m_qty) < 1e-4:
                    status = "ALIGNED"
                    aligned_count += 1
                    notes = "设计与制造用量完全对齐"
                else:
                    status = "QTY_MISMATCH"
                    mismatch_count += 1
                    notes = f"用量差异：设计 {e_qty} {e_data['unit']} vs 制造 {m_qty} {m_data['unit']}"

                diff_items.append({
                    "material_id": mid,
                    "code": mat_code,
                    "name": mat_name,
                    "category": mat_cat,
                    "item_category": m_data["item_category"],
                    "alignment_status": status,
                    "ebom_quantity": e_qty,
                    "mbom_quantity": m_qty,
                    "unit": m_data["unit"],
                    "ebom_position": ", ".join(e_data["positions"]) if e_data["positions"] else None,
                    "mbom_position": ", ".join(m_data["positions"]) if m_data["positions"] else None,
                    "ebom_revision": ", ".join(sorted(e_data["revisions"])) if e_data["revisions"] else None,
                    "mbom_revision": ", ".join(sorted(m_data["revisions"])) if m_data["revisions"] else None,
                    "notes": notes
                })

        # 排序：红(MISSING) -> 黄(QTY_MISMATCH) -> 蓝(MBOM_ONLY) -> 绿(ALIGNED)
        status_sort = {"MISSING_IN_MBOM": 1, "QTY_MISMATCH": 2, "MBOM_ONLY": 3, "ALIGNED": 4}
        diff_items.sort(key=lambda x: (status_sort.get(x["alignment_status"], 9), x["code"]))

        total_design = len(ebom_map)
        alignment_rate = round((aligned_count / total_design * 100), 1) if total_design > 0 else 100.0

        return {
            "ebom_id": ebom.id,
            "ebom_code": ebom.bom_code,
            "ebom_version": ebom.version,
            "mbom_id": mbom.id,
            "mbom_code": mbom.bom_code,
            "mbom_version": mbom.version,
            "alignment_rate": alignment_rate,
            "summary": {
                "total_items": len(diff_items),
                "aligned": aligned_count,
                "mismatch": mismatch_count,
                "missing": missing_count,
                "auxiliary": auxiliary_count
            },
            "items": diff_items
        }

    @classmethod
    def get_sbom_spare_parts_view(cls, db: Session, bom_id: int) -> Dict[str, Any]:
        """
        SBOM 售后服务备品备件专属视界
        提取整机多级结构中所有具备备件定额 (spare_qty > 0) 或易损密封件属性的零部件
        """
        bom = db.query(BOMHeader).filter(BOMHeader.id == bom_id, BOMHeader.is_deleted == False).first()
        if not bom:
            raise PLMException(20003, "指定的BOM单据不存在")

        # 利用已有卷积计算获取平铺结构
        agg_data = cls.calculate_aggregated_bom(db, bom_id)
        raw_items = agg_data.get("items", [])

        spare_items: List[Dict[str, Any]] = []
        total_spare_qty_sum = 0.0

        for it in raw_items:
            sp_qty = float(it.get("total_spare_qty", 0.0))
            is_wear = bool(it.get("is_wear_part", False))

            # 严格双条件 OR 判定：登记了备件定额 (spare_qty > 0) 或 明确标记为易损件 (is_wear_part == True)
            if sp_qty > 0 or is_wear:
                effective_spare = sp_qty if sp_qty > 0 else 1.0  # 易损密封件若未显式填推荐数，默认给 1 件
                total_spare_qty_sum += effective_spare
                spare_items.append({
                    "material_id": it["material_id"],
                    "code": it["code"],
                    "name": it["name"],
                    "category": it["category"],
                    "spec": it["spec"],
                    "material_type": it["material_type"],
                    "assembly_qty": it["total_assembly_qty"],
                    "spare_qty": effective_spare,
                    "unit": it["unit"],
                    "is_substitute": False,
                    "substitute_group": None,
                    "positions_summary": it.get("positions_summary", "-"),
                    "has_drawing": it.get("has_drawing", False),
                    "is_wear_part": is_wear
                })

        mat = bom.material
        return {
            "bom_id": bom.id,
            "bom_code": bom.bom_code,
            "material_id": bom.material_id,
            "material_code": mat.code if mat else "-",
            "material_name": mat.name if mat else "-",
            "version": bom.version,
            "total_spares_count": len(spare_items),
            "total_spare_qty_sum": round(total_spare_qty_sum, 2),
            "items": spare_items
        }
