from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.document import Document
from app.models.user import User
from app.services.message_service import message_service


class DocPackageServiceMixin:
    """PLM 非标作业成套技术资料包提取、批量受控发放与车间工单联动服务"""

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
        from app.models.document import ItemDocument
        from app.models.material import ItemRevision, Material, MaterialCategory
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
                    if job_no and not doc.project_no:
                        doc.project_no = job_no
                        db.flush()
                    res_mat = cls.create_or_link_custom_material(
                        db=db,
                        doc_id=doc.id,
                        user=user,
                        is_product=is_assembly
                    )
                    mat = db.query(Material).filter(Material.id == res_mat["material_id"]).first()
                except Exception:
                    pass

            # 若仍未找到物料，为保证工单落地，创建一个临时归档物料并补全首版与图档关联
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
                item_rev = ItemRevision(
                    item_id=mat.id,
                    revision="A",
                    lifecycle_state="RELEASED",
                    document_id=doc.id if doc else None,
                    doc_revision_id=doc.current_revision_id if doc else None,
                    drawing_no=doc_code,
                    drawing_url=preview_url,
                    notes="技术发放单自动建档初始版本",
                    is_current=True,
                    created_by=user.name
                )
                db.add(item_rev)
                db.flush()
                mat.current_revision_id = item_rev.id
                if doc:
                    exist_link = db.query(ItemDocument).filter(
                        ItemDocument.item_id == mat.id,
                        ItemDocument.document_id == doc.id,
                        ItemDocument.is_deleted == False
                    ).first()
                    if not exist_link:
                        db.add(ItemDocument(
                            item_id=mat.id,
                            document_id=doc.id,
                            doc_revision_id=doc.current_revision_id,
                            relation_type="PRIMARY_DRAWING",
                            created_by=user.name
                        ))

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

