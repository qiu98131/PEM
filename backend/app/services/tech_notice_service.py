import logging
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import desc, func, or_
from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.order import SalesOrder
from app.models.project import Project
from app.models.tech_notice import TechNotice, TechNoticeItem
from app.models.user import User
from app.models.workflow import ProcessTask
from app.schemas.tech_notice import (
    TechNoticeCreate,
    TechNoticeNextNoOut,
    TechNoticeOut,
    TechNoticeReviewRequest,
    TechNoticeUpdate,
)
from app.services.dingtalk_service import dingtalk_service
from app.services.order_service import OrderService

logger = logging.getLogger(__name__)


class TechNoticeService:
    """技术通知单 (T26012J-01) 与长周期采购提报业务服务"""

    @staticmethod
    def get_next_notice_no(db: Session, job_no: str, dept_type: str = "MECH") -> TechNoticeNextNoOut:
        """
        自动计算当前作业号下的下一个技术通知单流水号
        例如：作业号 T26012 下第 1 份通知单为 T26012J-01，第 2 份为 T26012J-02
        """
        job_no = job_no.strip().upper()
        max_seq = db.query(func.max(TechNotice.seq_no)).filter(
            TechNotice.job_no == job_no,
            TechNotice.is_deleted == False
        ).scalar() or 0

        next_seq = max_seq + 1
        next_notice_no = f"{job_no}J-{next_seq:02d}"

        return TechNoticeNextNoOut(
            job_no=job_no,
            dept_type=dept_type,
            next_seq=next_seq,
            next_notice_no=next_notice_no
        )

    @staticmethod
    def create_tech_notice(db: Session, payload: TechNoticeCreate, current_user: User) -> TechNotice:
        """创建技术通知单草稿及长周期采购明细行"""
        job_no = payload.job_no.strip().upper()

        # 校验作业号关联的项目或订单
        project = db.query(Project).filter(Project.job_no == job_no, Project.is_deleted == False).first()
        order = None
        if project and project.sales_order_id:
            order = db.query(SalesOrder).filter(SalesOrder.id == project.sales_order_id, SalesOrder.is_deleted == False).first()
        if not order:
            order = db.query(SalesOrder).filter(SalesOrder.job_no == job_no, SalesOrder.is_deleted == False).first()

        next_info = TechNoticeService.get_next_notice_no(db, job_no, payload.dept_type)
        notice_no = next_info.next_notice_no
        seq_no = next_info.next_seq

        # 确定出具部门名称
        dept_type = (payload.dept_type or "MECH").upper()
        dept_name = "技术部" if dept_type == "MECH" else "技术中心"

        # 确定主责设计师
        designer_id = payload.designer_id or current_user.id
        designer_name = payload.designer_name or current_user.name
        if payload.designer_id and not payload.designer_name:
            u = db.query(User).filter(User.id == payload.designer_id, User.is_deleted == False).first()
            if u:
                designer_name = u.name

        notice = TechNotice(
            notice_no=notice_no,
            job_no=job_no,
            order_id=order.id if order else payload.order_id,
            project_id=project.id if project else payload.project_id,
            dept_type=dept_type,
            dept_name=dept_name,
            designer_id=designer_id,
            designer_name=designer_name,
            title=payload.title.strip(),
            notice_type=payload.notice_type or "LONG_LEAD",
            seq_no=seq_no,
            status="DRAFT",
            urgency_level=payload.urgency_level or "NORMAL",
            description=payload.description,
            attachments=[a.model_dump() if hasattr(a, 'model_dump') else a for a in (payload.attachments or [])],
            created_by=current_user.name,
            updated_by=current_user.name
        )
        db.add(notice)
        db.flush()

        # 插入长周期物品采购明细行
        line_no = 1
        for it in payload.items:
            # 非标件物料编码自动校验与兜底规范
            item_code = it.item_code.strip()
            item = TechNoticeItem(
                notice_id=notice.id,
                item_no=line_no,
                item_code=item_code,
                item_name=it.item_name.strip(),
                spec=it.spec,
                qty=it.qty,
                unit=it.unit or "台",
                is_long_lead=it.is_long_lead if it.is_long_lead is not None else True,
                lead_time_days=it.lead_time_days or 30,
                required_date=it.required_date,
                suggested_supplier=it.suggested_supplier,
                technical_requirement=it.technical_requirement,
                item_material_id=it.item_material_id,
                status="PENDING",
                created_by=current_user.name,
                updated_by=current_user.name
            )
            db.add(item)
            line_no += 1

        db.commit()
        db.refresh(notice)
        return notice

    @staticmethod
    def update_tech_notice(db: Session, notice_id: int, payload: TechNoticeUpdate, current_user: User) -> TechNotice:
        """编辑修改技术通知单（仅限草稿或被驳回状态）"""
        notice = db.query(TechNotice).filter(TechNotice.id == notice_id, TechNotice.is_deleted == False).first()
        if not notice:
            raise PLMException(20002, "技术通知单不存在")

        if notice.status not in ("DRAFT", "REJECTED"):
            raise PLMException(20003, f"技术通知单当前处于 [{notice.status}] 状态，不允许直接编辑")

        if payload.title is not None:
            notice.title = payload.title.strip()
        if payload.dept_type is not None:
            notice.dept_type = payload.dept_type.upper()
            notice.dept_name = "技术部" if notice.dept_type == "MECH" else "技术中心"
        if payload.designer_id is not None:
            notice.designer_id = payload.designer_id
            u = db.query(User).filter(User.id == payload.designer_id, User.is_deleted == False).first()
            notice.designer_name = u.name if u else notice.designer_name
        if payload.notice_type is not None:
            notice.notice_type = payload.notice_type
        if payload.urgency_level is not None:
            notice.urgency_level = payload.urgency_level
        if payload.description is not None:
            notice.description = payload.description
        if payload.attachments is not None:
            notice.attachments = [a.model_dump() if hasattr(a, 'model_dump') else a for a in payload.attachments]

        # 若更新了明细行则全量替换
        if payload.items is not None:
            db.query(TechNoticeItem).filter(TechNoticeItem.notice_id == notice.id).delete()
            line_no = 1
            for it in payload.items:
                item = TechNoticeItem(
                    notice_id=notice.id,
                    item_no=line_no,
                    item_code=it.item_code.strip(),
                    item_name=it.item_name.strip(),
                    spec=it.spec,
                    qty=it.qty,
                    unit=it.unit or "台",
                    is_long_lead=it.is_long_lead if it.is_long_lead is not None else True,
                    lead_time_days=it.lead_time_days or 30,
                    required_date=it.required_date,
                    suggested_supplier=it.suggested_supplier,
                    technical_requirement=it.technical_requirement,
                    item_material_id=it.item_material_id,
                    status="PENDING",
                    created_by=current_user.name,
                    updated_by=current_user.name
                )
                db.add(item)
                line_no += 1

        notice.updated_by = current_user.name
        notice.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(notice)
        return notice

    @staticmethod
    def delete_tech_notice(db: Session, notice_id: int, current_user: User) -> bool:
        """软删除技术通知单（仅限草稿或驳回状态）"""
        notice = db.query(TechNotice).filter(TechNotice.id == notice_id, TechNotice.is_deleted == False).first()
        if not notice:
            raise PLMException(20002, "技术通知单不存在")

        if notice.status not in ("DRAFT", "REJECTED"):
            raise PLMException(20003, f"技术通知单状态为 [{notice.status}]，禁止删除")

        notice.is_deleted = True
        notice.updated_by = current_user.name
        notice.updated_at = datetime.utcnow()

        # 级联软删除明细行
        db.query(TechNoticeItem).filter(TechNoticeItem.notice_id == notice.id).update({
            "is_deleted": True,
            "updated_by": current_user.name,
            "updated_at": datetime.utcnow()
        })

        db.commit()
        return True

    @staticmethod
    def submit_tech_notice(db: Session, notice_id: int, current_user: User) -> dict:
        """
        提交技术通知单至部门负责人审核：
        - 机械设计 (MECH) 提交给技术部主管 (陈建)
        - 自动化设计 (AUTO) 提交给技术中心主管 (邱富彬)
        - 调用钉钉 Todo OpenAPI 为主管下发官方待办
        """
        notice = db.query(TechNotice).filter(TechNotice.id == notice_id, TechNotice.is_deleted == False).first()
        if not notice:
            raise PLMException(20002, "技术通知单不存在")

        if notice.status not in ("DRAFT", "REJECTED"):
            raise PLMException(20003, f"当前单据状态为 [{notice.status}]，不能重复送审")

        dept_key = "dept_tech" if notice.dept_type == "MECH" else "dept_tech_center"
        leader = OrderService.get_department_leader(db, dept_key)

        notice.status = "IN_REVIEW"
        notice.updated_by = current_user.name
        notice.updated_at = datetime.utcnow()

        # 生成审批任务记录
        task = ProcessTask(
            instance_id=notice.id,
            process_id=1,
            node_id=f"TECH_NOTICE_REVIEW_{notice.dept_type}",
            node_name=f"{notice.dept_name}技术通知单审核({notice.notice_no})",
            node_type="APPROVER",
            assignee_id=leader.id,
            assignee_name=leader.name,
            status="PENDING",
            created_by=current_user.name,
            comment=f"由 {notice.designer_name} 编制提请审核，包含长周期采购物资 {len(notice.items)} 项。"
        )
        db.add(task)
        db.flush()

        # 创建主管钉钉官方待办闭环
        try:
            creator_unionid = dingtalk_service.get_or_sync_user_unionid(db, current_user) or "mock_designer_unionid"
            leader_unionid = dingtalk_service.get_or_sync_user_unionid(db, leader)
            if leader_unionid:
                todo_id = dingtalk_service.create_todo_task_sync(
                    operator_union_id=creator_unionid,
                    executor_union_ids=[leader_unionid],
                    subject=f"【技术通知单审核】{notice.notice_no} - {notice.title}",
                    description=(
                        f"通知单号: {notice.notice_no}\n"
                        f"作业号: {notice.job_no}\n"
                        f"出具部门: {notice.dept_name}\n"
                        f"编制人员: {notice.designer_name}\n"
                        f"长周期采购项: {len(notice.items)} 项\n"
                        f"请及时审查技术要求并核准下发物保部采购。"
                    ),
                    detail_url=f"/plm/tech-notice?notice_no={notice.notice_no}",
                    source_id=f"TECH_NOTICE_{notice.id}_{leader.id}",
                    priority=20
                )
                if todo_id:
                    notice.dingtalk_todo_id = todo_id
                    task.dingtalk_todo_id = todo_id
        except Exception as e:
            logger.warning(f"[TechNoticeService] 派发钉钉主管待办异常: {e}")

        db.commit()
        return {
            "success": True,
            "notice_no": notice.notice_no,
            "status": notice.status,
            "approver": leader.name,
            "msg": f"技术通知单 [{notice.notice_no}] 已成功提交至主管 [{leader.name}] 审核！"
        }

    @staticmethod
    def review_tech_notice(db: Session, notice_id: int, req: TechNoticeReviewRequest, current_user: User) -> dict:
        """
        部门主管审批技术通知单：
        - 销项主管钉钉待办；
        - 若 PASS: 状态变更为 APPROVED；
          自动向物保部/采购部负责人 (唐波) 派发长周期物资采购任务与钉钉官方待办！
        - 若 REJECT: 状态变更为 REJECTED，退回技术人员修改。
        """
        notice = db.query(TechNotice).filter(TechNotice.id == notice_id, TechNotice.is_deleted == False).with_for_update().first()
        if not notice:
            raise PLMException(20002, "技术通知单不存在")

        if notice.status != "IN_REVIEW":
            raise PLMException(20003, f"技术通知单当前状态为 [{notice.status}]，非待审核状态")

        action_upper = req.action.upper()
        now = datetime.utcnow()

        # 闭环销项主管待办
        if notice.dingtalk_todo_id:
            try:
                op_unionid = dingtalk_service.get_or_sync_user_unionid(db, current_user) or "mock_leader_unionid"
                dingtalk_service.finish_todo_task_sync(operator_union_id=op_unionid, todo_task_id=notice.dingtalk_todo_id)
            except Exception as e:
                logger.warning(f"[TechNoticeService] 销项主管待办异常: {e}")

        # 完成关联的 ProcessTask
        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == notice.id,
            ProcessTask.node_id == f"TECH_NOTICE_REVIEW_{notice.dept_type}",
            ProcessTask.status == "PENDING"
        ).first()
        if task:
            task.status = "AGREED" if action_upper == "PASS" else "REJECTED"
            task.action = action_upper
            task.comment = req.comment
            task.finish_time = now

        if action_upper == "PASS":
            notice.status = "APPROVED"
            notice.approver_id = current_user.id
            notice.approver_name = current_user.name
            notice.approval_time = now
            notice.approval_comment = req.comment
            notice.updated_by = current_user.name
            notice.updated_at = now

            # 核心业务闭环：向物保部 (唐波) 下发长周期物资采购任务并派发钉钉官方待办
            tang_bo = OrderService.get_department_leader(db, "dept_material")
            items = notice.items or []
            item_summaries = []
            for it in items[:5]:
                date_str = str(it.required_date) if it.required_date else "按项目交期"
                item_summaries.append(f"- {it.item_name} [{it.spec or '-'}] x {it.qty}{it.unit} (要求到货: {date_str})")
            if len(items) > 5:
                item_summaries.append(f"... 等共计 {len(items)} 项长周期物资")

            items_text = "\n".join(item_summaries)

            try:
                creator_unionid = dingtalk_service.get_or_sync_user_unionid(db, current_user) or "mock_leader_unionid"
                tb_unionid = dingtalk_service.get_or_sync_user_unionid(db, tang_bo)
                if tb_unionid:
                    purchase_todo_id = dingtalk_service.create_todo_task_sync(
                        operator_union_id=creator_unionid,
                        executor_union_ids=[tb_unionid],
                        subject=f"【长周期物品采购任务】作业号 {notice.job_no} - {notice.notice_no}",
                        description=(
                            f"技术通知单号: {notice.notice_no}\n"
                            f"所属作业号: {notice.job_no}\n"
                            f"提报部门: {notice.dept_name} ({current_user.name} 核准)\n"
                            f"长周期物资清单:\n{items_text}\n\n"
                            f"技术协议要求严苛，请物保部采购人员第一时间进入采购通道询价下单！"
                        ),
                        detail_url=f"/plm/tech-notice?notice_no={notice.notice_no}&tab=purchase",
                        source_id=f"PURCHASE_TASK_{notice.id}_{tang_bo.id}",
                        priority=30
                    )
                    if purchase_todo_id:
                        notice.purchase_dingtalk_todo_id = purchase_todo_id
            except Exception as e:
                logger.warning(f"[TechNoticeService] 派发物保部采购钉钉待办异常: {e}")

            # 站内长周期物资采购任务记录
            purchase_task = ProcessTask(
                instance_id=notice.id,
                process_id=1,
                node_id=f"PURCHASE_LONG_LEAD_{notice.id}",
                node_name=f"长周期采购任务({notice.notice_no})",
                node_type="EXECUTOR",
                assignee_id=tang_bo.id,
                assignee_name=tang_bo.name,
                status="PENDING",
                created_by=current_user.name,
                comment=f"技术通知单核准下达，共提报 {len(items)} 项长周期急购件，请物保部及时执行采购。"
            )
            db.add(purchase_task)
            db.commit()

            return {
                "success": True,
                "notice_no": notice.notice_no,
                "status": notice.status,
                "purchaser": tang_bo.name,
                "msg": f"技术通知单 [{notice.notice_no}] 审核通过！已向物保部 ({tang_bo.name}) 下达采购任务并派送钉钉待办。"
            }
        else:
            notice.status = "REJECTED"
            notice.approver_id = current_user.id
            notice.approver_name = current_user.name
            notice.approval_time = now
            notice.approval_comment = req.comment
            notice.updated_by = current_user.name
            notice.updated_at = now
            db.commit()

            return {
                "success": True,
                "notice_no": notice.notice_no,
                "status": notice.status,
                "msg": f"技术通知单 [{notice.notice_no}] 已驳回修改，已退回编制人。"
            }

    @staticmethod
    def get_tech_notice_detail(db: Session, notice_id: int) -> TechNoticeOut:
        """获取技术通知单详情及全部采购明细项"""
        notice = db.query(TechNotice).filter(TechNotice.id == notice_id, TechNotice.is_deleted == False).first()
        if not notice:
            raise PLMException(20002, "技术通知单不存在")
        return TechNoticeOut.model_validate(notice)

    @staticmethod
    def list_tech_notices(
        db: Session,
        job_no: Optional[str] = None,
        dept_type: Optional[str] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None,
        page: int = 1,
        size: int = 20
    ) -> Dict[str, Any]:
        """多维分页查询技术通知单"""
        q = db.query(TechNotice).filter(TechNotice.is_deleted == False)

        if job_no:
            q = q.filter(TechNotice.job_no == job_no.strip())
        if dept_type:
            q = q.filter(TechNotice.dept_type == dept_type.strip().upper())
        if status:
            q = q.filter(TechNotice.status == status.strip())
        if keyword:
            kw = f"%{keyword.strip()}%"
            q = q.filter(or_(
                TechNotice.notice_no.like(kw),
                TechNotice.job_no.like(kw),
                TechNotice.title.like(kw),
                TechNotice.designer_name.like(kw)
            ))

        total = q.count()
        notices = q.order_by(desc(TechNotice.id)).offset((page - 1) * size).limit(size).all()

        items = []
        for n in notices:
            item_cnt = db.query(TechNoticeItem).filter(
                TechNoticeItem.notice_id == n.id,
                TechNoticeItem.is_deleted == False
            ).count()
            items.append({
                "id": n.id,
                "notice_no": n.notice_no,
                "job_no": n.job_no,
                "order_id": n.order_id,
                "project_id": n.project_id,
                "dept_type": n.dept_type,
                "dept_name": n.dept_name,
                "designer_id": n.designer_id,
                "designer_name": n.designer_name,
                "title": n.title,
                "notice_type": n.notice_type,
                "seq_no": n.seq_no,
                "status": n.status,
                "urgency_level": n.urgency_level,
                "item_count": item_cnt,
                "dingtalk_todo_id": n.dingtalk_todo_id,
                "purchase_dingtalk_todo_id": n.purchase_dingtalk_todo_id,
                "created_at": n.created_at,
                "updated_at": n.updated_at
            })

        return {
            "items": items,
            "total": total,
            "page": page,
            "size": size
        }
