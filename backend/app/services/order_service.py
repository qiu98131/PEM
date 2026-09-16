import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from app.core.exceptions import PLMException
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.bom import BOMHeader
from app.models.commissioning import CommissioningRecord
from app.models.doc_distribution import DocDistribution
from app.models.document import Document
from app.models.material import Material
from app.models.order import SalesOrder, SalesOrderLine, SalesOrderSchedule
from app.models.organize import Organize
from app.models.partner import Customer
from app.models.pressure_test import PressureTestRecord
from app.models.project import Project
from app.models.shipping import ShippingOrder
from app.models.stock_movement import StockMovement
from app.models.tech_notice import TechNotice
from app.models.user import User
from app.models.work_order import WorkOrder
from app.models.workflow import ProcessTask
from app.schemas.bom import SuperBOMConfigureRequest
from app.schemas.order import (
    LeadershipOpinionReceiverItem,
    OrderATPCheckResponse,
    OrderATPLineItem,
    OrderConfirmResponse,
    OrderDepartmentReviewRequest,
    OrderDepartmentTaskProgress,
    OrderLeadershipReviewRequest,
    OrderMarketReviewRequest,
    OrderReviewProgressOut,
    SalesNoticeCreateRequest,
    SalesNoticeDetailOut,
    SalesOrderCreate,
    SalesOrderUpdate,
    TechTaskOut,
)
from app.services.dingtalk_service import dingtalk_service
from app.services.super_bom_service import SuperBOMService

logger = logging.getLogger(__name__)


class OrderService:
    """非标销售订单与作业号核心业务逻辑服务"""

    # 六部门并行初审与再次确认标准定义
    DEPARTMENTS = [
        {"code": "dept_finance", "name": "财务部"},
        {"code": "dept_material", "name": "物保部"},
        {"code": "dept_tech", "name": "技术部"},
        {"code": "dept_tech_center", "name": "技术中心"},
        {"code": "dept_production_planning", "name": "生计部"},
        {"code": "dept_qa", "name": "质保部"},
    ]

    # 部门与组织架构映射及默认骨干负责人配置（兜底与自动维护）
    DEPT_LEADER_CONFIG = {
        "dept_finance": {"name": "梁尧", "dept_name": "财务部"},
        "dept_material": {"name": "唐波", "dept_name": "物保部"},
        "dept_tech": {"name": "陈建", "dept_name": "技术部"},
        "dept_tech_center": {"name": "邱富彬", "dept_name": "技术中心"},
        "dept_production_planning": {"name": "何永利", "dept_name": "生计部"},
        "dept_qa": {"name": "曾锦", "dept_name": "质保部"},
        "dept_market": {"name": "周海涛", "dept_name": "市场部"},
    }

    @staticmethod
    def get_sales_director(db: Session) -> User:
        """
        获取销售总监（明确为谭洪明）
        优先级：
        1. 名字为'谭洪明'的有效用户（ID=16）
        2. 角色为 SALES_DIRECTOR 或 DIRECTOR 或 ADMIN 的高管用户
        3. 兜底返回系统首个可用用户
        """
        user = db.query(User).filter(User.name == "谭洪明", User.is_deleted == False).first()
        if user:
            return user
        user = db.query(User).filter(User.is_deleted == False, User.role.in_(["SALES_DIRECTOR", "DIRECTOR"])).first()
        if user:
            return user
        first_user = db.query(User).filter(User.is_deleted == False).order_by(User.id.asc()).first()
        if not first_user:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "系统中未找到可用的审批人员，请先维护用户数据！")
        return first_user

    @staticmethod
    def get_department_leader(db: Session, dept_code: str) -> User:
        """
        自动智能获取部门负责人：
        1. 优先根据部门编码/名称查询 Organize 表；
        2. 若 Organize 表已维护 manager_id 且用户有效，直接返回；
        3. 若未设置 manager_id，按 DEPT_LEADER_CONFIG 配置匹配骨干员工；
        4. 匹配成功后，自动回写并持久化 Organize.manager_id 与 Organize.manager_name；
        5. 兜底回退：若该部门有其他员工则取首个员工，否则回退至销售总监/管理员。
        """
        cfg = OrderService.DEPT_LEADER_CONFIG.get(dept_code)
        dept_name = cfg["dept_name"] if cfg else ""
        expected_name = cfg["name"] if cfg else ""

        org = None
        if dept_name:
            org = db.query(Organize).filter(
                Organize.name == dept_name,
                Organize.is_deleted == False
            ).first()

        # 1. 如果组织架构维护了 manager_id
        if org and org.manager_id:
            leader = db.query(User).filter(User.id == org.manager_id, User.is_deleted == False).first()
            if leader:
                return leader

        # 2. 匹配预设的部门负责人
        if expected_name:
            leader = db.query(User).filter(User.name == expected_name, User.is_deleted == False).first()
            if leader:
                # 自动持久化回写 Organize 表
                if org:
                    org.manager_id = leader.id
                    org.manager_name = leader.name
                    try:
                        db.commit()
                    except Exception:
                        db.rollback()
                return leader

        # 3. 兜底：查找所属部门下的任一有效员工
        if org:
            member = db.query(User).filter(User.organize_id == org.id, User.is_deleted == False).first()
            if member:
                return member

        # 4. 终极兜底：销售总监
        return OrderService.get_sales_director(db)

    @staticmethod
    def _create_node_dingtalk_todo(
        db: Session,
        order: SalesOrder,
        task: ProcessTask,
        target_user: User,
        creator_user: User,
        subject_prefix: str = "【销售订单评审】"
    ) -> Optional[str]:
        """为审批任务创建钉钉官方待办并关联 dingtalk_todo_id (遵循 AGENTS.md 4.4 规范)"""
        try:
            executor_unionid = dingtalk_service.get_or_sync_user_unionid(db, target_user)
            if not executor_unionid:
                logger.warning(f"[DingTalk Todo] 用户 [{target_user.name}] 未绑定钉钉 UnionID，跳过待办派发")
                return None

            creator_unionid = dingtalk_service.get_or_sync_user_unionid(db, creator_user) or executor_unionid
            source_id = f"ERP_ORDER_{order.id}_{task.node_id}_{target_user.id}"
            detail_url = f"/erp/order?order_no={order.order_no}&taskId={task.id}"

            subject = f"{subject_prefix}{order.order_no} - {task.node_name}"
            desc = (
                f"单据编号: {order.order_no}\n"
                f"客户名称: {order.customer_name}\n"
                f"合同编号: {order.contract_no or '暂无'}\n"
                f"订单金额: ¥{order.total_amount:,.2f}\n"
                f"发起人: {creator_user.name}\n"
                f"当前节点: {task.node_name}\n"
                f"请及时进入系统进行审查核批。"
            )

            todo_id = dingtalk_service.create_todo_task_sync(
                operator_union_id=creator_unionid,
                executor_union_ids=[executor_unionid],
                subject=subject,
                description=desc,
                detail_url=detail_url,
                source_id=source_id,
                priority=20
            )
            if todo_id:
                task.dingtalk_todo_id = todo_id
            return todo_id
        except Exception as e:
            logger.warning(f"[OrderService] 创建钉钉待办异常: {e}")
            return None

    @staticmethod
    def _finish_node_dingtalk_todo(
        db: Session,
        task: ProcessTask,
        operator_user: User
    ):
        """完成销项钉钉待办，杜绝悬空僵尸待办 (遵循 AGENTS.md 4.4 规范)"""
        if not task.dingtalk_todo_id:
            return
        try:
            op_unionid = dingtalk_service.get_or_sync_user_unionid(db, operator_user) or "mock_operator_unionid"
            dingtalk_service.finish_todo_task_sync(
                operator_union_id=op_unionid,
                todo_task_id=task.dingtalk_todo_id
            )
        except Exception as e:
            logger.warning(f"[OrderService] 销项钉钉待办异常: {e}")

    @staticmethod
    def _cancel_remaining_pending_todos(db: Session, order_id: int, operator_user: User):
        """驳回退回起点或重新送审时，批量关闭当前流转中所有未完成的钉钉待办，杜绝悬空待办"""
        pending_tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order_id,
            ProcessTask.status == "PENDING"
        ).all()
        for pt in pending_tasks:
            if pt.dingtalk_todo_id:
                OrderService._finish_node_dingtalk_todo(db, pt, operator_user)
            pt.status = "CANCELLED"
            pt.finish_time = datetime.utcnow()

    @staticmethod
    def _generate_order_no(db: Session) -> str:
        """生成唯一销售订单编号: SO-YYYY-NNN"""
        year = datetime.now().year
        prefix = f"SO-{year}-"
        last_order = db.query(SalesOrder).filter(
            SalesOrder.order_no.like(f"{prefix}%")
        ).order_by(SalesOrder.id.desc()).first()

        if last_order and last_order.order_no:
            try:
                seq = int(last_order.order_no.split("-")[-1]) + 1
            except ValueError:
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    @staticmethod
    def create_order(db: Session, order_in: SalesOrderCreate, current_user: User) -> SalesOrder:
        """创建销售订单（草稿状态，三层持久化）"""
        order_no = order_in.order_no.strip() if order_in.order_no else OrderService._generate_order_no(db)
        
        # 校验订单编号唯一性
        exist = db.query(SalesOrder).filter(
            SalesOrder.order_no == order_no,
            SalesOrder.is_deleted == False
        ).first()
        if exist:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"订单编号 [{order_no}] 已存在！")

        customer_name = order_in.customer_name.strip() if order_in.customer_name else ""
        customer_id = order_in.customer_id
        if customer_id and customer_id > 0:
            cust = db.query(Customer).filter(Customer.id == customer_id, Customer.is_deleted == False).first()
            if cust:
                customer_name = cust.customer_name
        else:
            customer_id = None

        # 补全销售员姓名
        salesperson_name = order_in.salesperson_name
        if order_in.salesperson_id and not salesperson_name:
            sp_user = db.query(User).filter(User.id == order_in.salesperson_id, User.is_deleted == False).first()
            if sp_user:
                salesperson_name = sp_user.name

        order = SalesOrder(
            order_no=order_no,
            customer_id=order_in.customer_id,
            customer_name=customer_name,
            order_type=order_in.order_type.upper(),
            status="DRAFT",
            sign_date=order_in.sign_date or date.today(),
            promise_date=order_in.promise_date,
            tax_rate=order_in.tax_rate or 0.13,
            notes=order_in.notes,
            created_by=current_user.name,
            updated_by=current_user.name,
            total_amount=0.0,
            contract_no=order_in.contract_no,
            contract_type=order_in.contract_type or "A",
            risk_level=order_in.risk_level or "LOW",
            risk_attachments=[a.model_dump() if hasattr(a, 'model_dump') else a for a in (order_in.risk_attachments or [])],
            contract_attachments=[a.model_dump() if hasattr(a, 'model_dump') else a for a in (order_in.contract_attachments or [])],
            salesperson_id=order_in.salesperson_id,
            salesperson_name=salesperson_name,
            market_adoption_opinion=order_in.market_adoption_opinion,
            market_risk_identification=order_in.market_risk_identification,
            leadership_opinion_receivers=[r.model_dump() if hasattr(r, 'model_dump') else r for r in (order_in.leadership_opinion_receivers or [])],
            leadership_vp_comment=order_in.leadership_vp_comment,
            leadership_gm_comment=order_in.leadership_gm_comment,
            has_automation=order_in.has_automation or False,
            sales_notice_notes=order_in.sales_notice_notes,
            mech_designer_id=order_in.mech_designer_id,
            mech_designer_name=order_in.mech_designer_name,
            auto_designer_id=order_in.auto_designer_id,
            auto_designer_name=order_in.auto_designer_name,
        )
        db.add(order)
        db.flush()

        total_amount = 0.0
        line_idx = 1
        for line_in in order_in.lines:
            mat = db.query(Material).filter(Material.id == line_in.material_id, Material.is_deleted == False).first()
            if not mat:
                raise PLMException(20002, f"订单行物料 ID [{line_in.material_id}] 不存在或已被删除")

            # 校验双轨 BOM 规则：定型产品 (STD) 必须绑定生效 MBOM；非标定制 (T/P/PROTOTYPE) 前期设计尚未开展，允许留空
            if line_in.bom_id:
                bom = db.query(BOMHeader).filter(BOMHeader.id == line_in.bom_id, BOMHeader.is_deleted == False).first()
                if not bom:
                    raise PLMException(20002, f"指定的 BOM [{line_in.bom_id}] 不存在")
                if bom.bom_type != "MBOM" or not bom.is_current_effective:
                    raise ERPBusinessError(
                        ERPErrorCode.ORDER_BIND_INVALID_MBOM,
                        f"订单行物料 [{mat.code}] 必须绑定生效的制造 BOM (MBOM)，禁止绑定 EBOM 或未生效版本！"
                    )
            elif order.order_type == "STD":
                raise ERPBusinessError(
                    ERPErrorCode.ORDER_BIND_INVALID_MBOM,
                    f"定型产品（STD）属于成熟量产机型，订单行物料 [{mat.code}] 必须绑定已生效的制造 MBOM！"
                )

            unit_price = line_in.unit_price or 0.0
            tax_rate = line_in.tax_rate if line_in.tax_rate is not None else order.tax_rate
            line_amount = round(line_in.qty * unit_price, 2)
            total_amount += line_amount

            line = SalesOrderLine(
                order_id=order.id,
                line_no=line_idx,
                material_id=mat.id,
                material_code=mat.code,
                material_name=mat.name,
                spec=line_in.spec or mat.spec,
                bom_id=line_in.bom_id,
                qty=line_in.qty,
                unit=line_in.unit or mat.unit or "台",
                unit_price=unit_price,
                tax_rate=tax_rate,
                amount=line_amount,
                notes=line_in.notes,
                created_by=current_user.name,
                updated_by=current_user.name
            )
            db.add(line)
            db.flush()

            # 交付计划行 Schedule 处理
            if line_in.schedules and len(line_in.schedules) > 0:
                for sch_in in line_in.schedules:
                    sch = SalesOrderSchedule(
                        order_id=order.id,
                        line_id=line.id,
                        set_no=sch_in.set_no or f"-{line_idx:02d}",
                        qty=sch_in.qty,
                        promise_date=sch_in.promise_date or order.promise_date or date.today(),
                        status="PENDING",
                        notes=sch_in.notes,
                        created_by=current_user.name,
                        updated_by=current_user.name
                    )
                    db.add(sch)
            else:
                # 默认单批计划行
                sch = SalesOrderSchedule(
                    order_id=order.id,
                    line_id=line.id,
                    set_no="-01",
                    qty=line.qty,
                    promise_date=order.promise_date or date.today(),
                    status="PENDING",
                    created_by=current_user.name,
                    updated_by=current_user.name
                )
                db.add(sch)

            line_idx += 1

        order.total_amount = round(total_amount, 2)
        db.commit()
        db.refresh(order)
        return order

    @staticmethod
    def update_order(db: Session, order_id: int, order_in: SalesOrderUpdate, current_user: User) -> SalesOrder:
        """更新销售订单（仅草稿态可编辑）"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单不存在或已被删除")
        if order.status not in ("DRAFT", "REJECTED"):
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"订单当前处于 [{order.status}] 状态，已锁定禁止直接修改")

        if order_in.customer_id is not None:
            if order_in.customer_id > 0:
                order.customer_id = order_in.customer_id
                cust = db.query(Customer).filter(Customer.id == order_in.customer_id, Customer.is_deleted == False).first()
                if cust:
                    order.customer_name = cust.customer_name
            else:
                order.customer_id = None
        if order_in.customer_name and (not order.customer_id or not order.customer_name):
            order.customer_name = order_in.customer_name.strip()
        if order_in.order_type:
            order.order_type = order_in.order_type.upper()
        if order_in.sign_date:
            order.sign_date = order_in.sign_date
        if order_in.promise_date:
            order.promise_date = order_in.promise_date
        if order_in.tax_rate is not None:
            order.tax_rate = order_in.tax_rate
        if order_in.notes is not None:
            order.notes = order_in.notes

        # 商务合同、风险自评及扩展字段更新
        if order_in.contract_no is not None:
            order.contract_no = order_in.contract_no
        if order_in.contract_type is not None:
            order.contract_type = order_in.contract_type
        if order_in.risk_level is not None:
            order.risk_level = order_in.risk_level
        if order_in.risk_attachments is not None:
            order.risk_attachments = [a.model_dump() if hasattr(a, 'model_dump') else a for a in order_in.risk_attachments]
        if order_in.contract_attachments is not None:
            order.contract_attachments = [a.model_dump() if hasattr(a, 'model_dump') else a for a in order_in.contract_attachments]
        if order_in.salesperson_id is not None:
            order.salesperson_id = order_in.salesperson_id
            if not order_in.salesperson_name:
                sp_user = db.query(User).filter(User.id == order_in.salesperson_id, User.is_deleted == False).first()
                order.salesperson_name = sp_user.name if sp_user else None
            else:
                order.salesperson_name = order_in.salesperson_name
        elif order_in.salesperson_name is not None:
            order.salesperson_name = order_in.salesperson_name
        if order_in.market_adoption_opinion is not None:
            order.market_adoption_opinion = order_in.market_adoption_opinion
        if order_in.market_risk_identification is not None:
            order.market_risk_identification = order_in.market_risk_identification
        if order_in.leadership_opinion_receivers is not None:
            order.leadership_opinion_receivers = [r.model_dump() if hasattr(r, 'model_dump') else r for r in order_in.leadership_opinion_receivers]
        if order_in.leadership_vp_comment is not None:
            order.leadership_vp_comment = order_in.leadership_vp_comment
        if order_in.leadership_gm_comment is not None:
            order.leadership_gm_comment = order_in.leadership_gm_comment
        if order_in.has_automation is not None:
            order.has_automation = order_in.has_automation
        if order_in.sales_notice_notes is not None:
            order.sales_notice_notes = order_in.sales_notice_notes
        if order_in.mech_designer_id is not None:
            order.mech_designer_id = order_in.mech_designer_id
            if not order_in.mech_designer_name:
                u = db.query(User).filter(User.id == order_in.mech_designer_id, User.is_deleted == False).first()
                order.mech_designer_name = u.name if u else None
            else:
                order.mech_designer_name = order_in.mech_designer_name
        elif order_in.mech_designer_name is not None:
            order.mech_designer_name = order_in.mech_designer_name
        if order_in.auto_designer_id is not None:
            order.auto_designer_id = order_in.auto_designer_id
            if not order_in.auto_designer_name:
                u = db.query(User).filter(User.id == order_in.auto_designer_id, User.is_deleted == False).first()
                order.auto_designer_name = u.name if u else None
            else:
                order.auto_designer_name = order_in.auto_designer_name
        elif order_in.auto_designer_name is not None:
            order.auto_designer_name = order_in.auto_designer_name

        # 若传入了 lines 则全量替换行与计划行
        if order_in.lines is not None:
            db.query(SalesOrderSchedule).filter(SalesOrderSchedule.order_id == order.id).delete()
            db.query(SalesOrderLine).filter(SalesOrderLine.order_id == order.id).delete()

            total_amount = 0.0
            line_idx = 1
            for line_in in order_in.lines:
                mat = db.query(Material).filter(Material.id == line_in.material_id, Material.is_deleted == False).first()
                if not mat:
                    raise PLMException(20002, f"订单行物料 ID [{line_in.material_id}] 不存在")

                # 校验双轨 BOM 规则：定型产品 (STD) 必须绑定生效 MBOM；非标定制 (T/P/PROTOTYPE) 前期设计尚未开展，允许留空
                if line_in.bom_id:
                    bom = db.query(BOMHeader).filter(BOMHeader.id == line_in.bom_id, BOMHeader.is_deleted == False).first()
                    if not bom or bom.bom_type != "MBOM" or not bom.is_current_effective:
                        raise ERPBusinessError(ERPErrorCode.ORDER_BIND_INVALID_MBOM, "订单行必须绑定当前生效版本的 MBOM")
                elif order.order_type == "STD":
                    raise ERPBusinessError(
                        ERPErrorCode.ORDER_BIND_INVALID_MBOM,
                        f"定型产品（STD）属于成熟量产机型，订单行物料 [{mat.code}] 必须绑定已生效的制造 MBOM！"
                    )

                unit_price = line_in.unit_price or 0.0
                tax_rate = line_in.tax_rate if line_in.tax_rate is not None else order.tax_rate
                line_amount = round(line_in.qty * unit_price, 2)
                total_amount += line_amount

                line = SalesOrderLine(
                    order_id=order.id,
                    line_no=line_idx,
                    material_id=mat.id,
                    material_code=mat.code,
                    material_name=mat.name,
                    spec=line_in.spec or mat.spec,
                    bom_id=line_in.bom_id,
                    qty=line_in.qty,
                    unit=line_in.unit or mat.unit or "台",
                    unit_price=unit_price,
                    tax_rate=tax_rate,
                    amount=line_amount,
                    notes=line_in.notes,
                    created_by=current_user.name,
                    updated_by=current_user.name
                )
                db.add(line)
                db.flush()

                if line_in.schedules and len(line_in.schedules) > 0:
                    for sch_in in line_in.schedules:
                        sch = SalesOrderSchedule(
                            order_id=order.id,
                            line_id=line.id,
                            set_no=sch_in.set_no or f"-{line_idx:02d}",
                            qty=sch_in.qty,
                            promise_date=sch_in.promise_date or order.promise_date or date.today(),
                            status="PENDING",
                            notes=sch_in.notes,
                            created_by=current_user.name,
                            updated_by=current_user.name
                        )
                        db.add(sch)
                else:
                    sch = SalesOrderSchedule(
                        order_id=order.id,
                        line_id=line.id,
                        set_no="-01",
                        qty=line.qty,
                        promise_date=order.promise_date or date.today(),
                        status="PENDING",
                        created_by=current_user.name,
                        updated_by=current_user.name
                    )
                    db.add(sch)
                line_idx += 1

            order.total_amount = round(total_amount, 2)

        order.updated_by = current_user.name
        order.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(order)
        return order

    @staticmethod
    def _sign_job_internal(db: Session, order: SalesOrder, current_user: User) -> tuple[str, int]:
        """内部原子签发非标作业号并建立 Project 台账 (返回 job_no, project_id)"""
        if order.job_no:
            raise ERPBusinessError(
                ERPErrorCode.JOB_NO_DUPLICATE,
                f"该订单已签发作业号 [{order.job_no}]，严禁重复签发！"
            )

        job_type = "P" if order.order_type == "P" else "T"
        now = datetime.now()
        yy = now.year % 100

        last_proj = db.query(Project).filter(
            Project.yy == yy,
            Project.job_type == job_type
        ).order_by(Project.seq_no.desc()).with_for_update().first()

        max_seq = last_proj.seq_no if (last_proj and last_proj.seq_no is not None) else 0
        next_seq = max_seq + 1
        job_no = f"{job_type}{yy:02d}{next_seq:03d}"

        collision = db.query(Project).filter(Project.job_no == job_no).first()
        if collision:
            raise ERPBusinessError(ERPErrorCode.JOB_NO_DUPLICATE, f"系统检测到作业号 [{job_no}] 已存在冲突，操作已回滚！")

        first_line = order.lines[0] if order.lines else None
        target_material_id = first_line.material_id if first_line else None
        bom_id = first_line.bom_id if first_line else None

        project = Project(
            project_no=job_no,
            name=f"{order.customer_name} {job_no} 项目",
            customer_id=order.customer_id,
            customer=order.customer_name,
            delivery_date=order.promise_date,
            status="IN_PRODUCTION",
            total_amount=order.total_amount,
            target_material_id=target_material_id,
            bom_id=bom_id,
            manager_id=current_user.id,
            manager_name=current_user.name,
            notes=f"由销售订单 [{order.order_no}] 确认自动注册生成",
            job_no=job_no,
            job_type=job_type,
            seq_no=next_seq,
            yy=yy,
            sales_order_id=order.id,
            created_by=current_user.name,
            updated_by=current_user.name
        )
        db.add(project)
        db.flush()

        order.job_no = job_no
        order.project_id = project.id
        order.status = "CONFIRMED"
        order.updated_by = current_user.name
        order.updated_at = datetime.utcnow()

        if bom_id:
            db.query(BOMHeader).filter(BOMHeader.id == bom_id).update({
                "notes": f"绑定至非标作业号 {job_no}"
            })

        return job_no, project.id

    @staticmethod
    def confirm_order_and_sign_job(db: Session, order_id: int, current_user: User) -> OrderConfirmResponse:
        """管理员或授权人员直接确认订单并原子签发作业号"""
        order = db.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.is_deleted == False
        ).with_for_update().first()

        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单未找到")

        if order.job_no:
            raise ERPBusinessError(
                ERPErrorCode.JOB_NO_DUPLICATE,
                f"该订单已签发作业号 [{order.job_no}]，严禁重复签发！"
            )

        if order.status not in ("DRAFT", "IN_REVIEW"):
            raise ERPBusinessError(
                ERPErrorCode.ORDER_STATUS_INVALID,
                f"订单状态为 [{order.status}]，必须在评审通过或草稿确认阶段方可签发作业号"
            )

        job_no, project_id = OrderService._sign_job_internal(db, order, current_user)
        db.commit()
        return OrderConfirmResponse(
            order_id=order.id,
            order_no=order.order_no,
            job_no=job_no,
            project_id=project_id,
            status=order.status,
            msg=f"订单确认成功！已正式原子签发非标作业号 [{job_no}] 并注册至全厂主台账。"
        )

    @staticmethod
    def _generate_sales_notice_no(db: Session) -> str:
        """生成唯一销售通知单编号: SN-YYYY-NNN"""
        year = datetime.now().year
        prefix = f"SN-{year}-"
        last = db.query(SalesOrder).filter(
            SalesOrder.sales_notice_no.like(f"{prefix}%")
        ).order_by(SalesOrder.id.desc()).first()

        if last and last.sales_notice_no:
            try:
                seq = int(last.sales_notice_no.split("-")[-1]) + 1
            except ValueError:
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    @staticmethod
    def issue_sales_notice(
        db: Session,
        order_id: int,
        req: SalesNoticeCreateRequest,
        current_user: User
    ) -> dict:
        """
        出具销售通知单并转技术派工
        1. 幂等校验：防止重复出具销售通知单；
        2. 作业号保障：若尚未签发非标作业号，在此节点原子签发 T26xxx/P26xxx 并建立 Project 台账；
        3. 派工技术部 (机械设计)：指派给指定机械设计师（默认部门负责人陈建），生成技术任务与钉钉待办；
        4. 派工技术中心 (自动化设计)：
           - 若 has_automation=True：指派给指定电气设计师（默认部门负责人邱富彬），生成自动化技术任务与钉钉待办；
           - 若 has_automation=False：技术中心不参与，不生成任务；
        5. 生成全局唯一销售通知单号 (SN-YYYY-NNN) 并更新销售订单状态与主责人字段。
        """
        order = db.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.is_deleted == False
        ).with_for_update().first()

        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单未找到")

        if order.sales_notice_issued:
            raise ERPBusinessError(
                ERPErrorCode.ORDER_STATUS_INVALID,
                f"该订单已于 {order.sales_notice_time} 出具销售通知单 [{order.sales_notice_no}]，严禁重复出具！"
            )

        if order.status in ("REJECTED", "CANCELLED"):
            raise ERPBusinessError(
                ERPErrorCode.ORDER_STATUS_INVALID,
                f"订单当前处于 [{order.status}] 状态，无法出具销售通知单！"
            )

        # 若订单尚未签发作业号（如定型产品或直签场景），在此节点原子签发非标作业号
        job_no = order.job_no
        if not job_no:
            job_no, _ = OrderService._sign_job_internal(db, order, current_user)

        sn_no = OrderService._generate_sales_notice_no(db)
        now = datetime.utcnow()

        # 1. 确定技术部(机械设计)主责设计师与派工待办
        mech_user = None
        if req.mech_designer_id:
            mech_user = db.query(User).filter(User.id == req.mech_designer_id, User.is_deleted == False).first()
        if not mech_user and req.mech_designer_name:
            mech_user = db.query(User).filter(User.name == req.mech_designer_name, User.is_deleted == False).first()
        if not mech_user:
            mech_user = OrderService.get_department_leader(db, "dept_tech")

        # 机械设计任务记录
        mech_task = ProcessTask(
            instance_id=order.id,
            process_id=1,
            node_id="TECH_TASK_MECH",
            node_name=f"技术部机械设计派工({mech_user.name})",
            node_type="EXECUTOR",
            assignee_id=mech_user.id,
            assignee_name=mech_user.name,
            status="PENDING",
            comment=req.sales_notice_notes or "由销售通知单转技术部机械设计",
            created_by=current_user.name
        )
        db.add(mech_task)
        db.flush()

        # 机械设计钉钉官方待办闭环
        OrderService._create_node_dingtalk_todo(
            db=db,
            order=order,
            task=mech_task,
            target_user=mech_user,
            creator_user=current_user,
            subject_prefix=f"【技术任务派工-机械】作业号 {job_no} "
        )

        auto_user = None
        # 2. 自动化设计分支处理
        if req.has_automation:
            if req.auto_designer_id:
                auto_user = db.query(User).filter(User.id == req.auto_designer_id, User.is_deleted == False).first()
            if not auto_user and req.auto_designer_name:
                auto_user = db.query(User).filter(User.name == req.auto_designer_name, User.is_deleted == False).first()
            if not auto_user:
                auto_user = OrderService.get_department_leader(db, "dept_tech_center")

            auto_task = ProcessTask(
                instance_id=order.id,
                process_id=1,
                node_id="TECH_TASK_AUTO",
                node_name=f"技术中心自动化设计派工({auto_user.name})",
                node_type="EXECUTOR",
                assignee_id=auto_user.id,
                assignee_name=auto_user.name,
                status="PENDING",
                comment=req.sales_notice_notes or "由销售通知单转技术中心自动化设计",
                created_by=current_user.name
            )
            db.add(auto_task)
            db.flush()

            # 自动化设计钉钉官方待办闭环
            OrderService._create_node_dingtalk_todo(
                db=db,
                order=order,
                task=auto_task,
                target_user=auto_user,
                creator_user=current_user,
                subject_prefix=f"【技术任务派工-自动化】作业号 {job_no} "
            )

        # 3. 回写订单字段
        order.has_automation = req.has_automation
        order.sales_notice_no = sn_no
        order.sales_notice_issued = True
        order.sales_notice_time = now
        order.sales_notice_notes = req.sales_notice_notes
        order.mech_designer_id = mech_user.id
        order.mech_designer_name = mech_user.name
        order.auto_designer_id = auto_user.id if auto_user else None
        order.auto_designer_name = auto_user.name if auto_user else None
        order.updated_by = current_user.name
        order.updated_at = now

        db.commit()

        dispatch_summary = f"技术部机械设计({mech_user.name})"
        if req.has_automation and auto_user:
            dispatch_summary += f"、技术中心自动化设计({auto_user.name})"
        else:
            dispatch_summary += "（纯机械无自动化设计，技术中心不参与）"

        return {
            "success": True,
            "order_id": order.id,
            "order_no": order.order_no,
            "job_no": job_no,
            "sales_notice_no": sn_no,
            "has_automation": order.has_automation,
            "mech_designer": order.mech_designer_name,
            "auto_designer": order.auto_designer_name,
            "msg": f"销售通知单 [{sn_no}] 出具成功！已绑定作业号 [{job_no}]，并顺利分发任务至：{dispatch_summary}。"
        }

    @staticmethod
    def get_sales_notice_detail(db: Session, order_id: int) -> SalesNoticeDetailOut:
        """获取销售通知单及技术派工详情"""
        order = db.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.is_deleted == False
        ).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单未找到")

        # 查询派工任务
        tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id.in_(["TECH_TASK_MECH", "TECH_TASK_AUTO"])
        ).order_by(ProcessTask.id.asc()).all()

        tech_task_outs = []
        for t in tasks:
            is_mech = (t.node_id == "TECH_TASK_MECH")
            tech_task_outs.append(TechTaskOut(
                task_id=t.id,
                task_type="MECH" if is_mech else "AUTO",
                dept_code="dept_tech" if is_mech else "dept_tech_center",
                dept_name="技术部" if is_mech else "技术中心",
                node_name=t.node_name,
                designer_id=t.assignee_id,
                designer_name=t.assignee_name,
                status=t.status,
                dingtalk_todo_id=t.dingtalk_todo_id,
                created_at=t.created_at,
                notes=t.comment
            ))

        return SalesNoticeDetailOut(
            order_id=order.id,
            order_no=order.order_no,
            job_no=order.job_no,
            customer_id=order.customer_id,
            customer_name=order.customer_name,
            order_type=order.order_type,
            status=order.status,
            contract_no=order.contract_no,
            salesperson_name=order.salesperson_name,
            total_amount=order.total_amount,
            sign_date=order.sign_date,
            promise_date=order.promise_date,
            has_automation=order.has_automation,
            sales_notice_no=order.sales_notice_no,
            sales_notice_issued=order.sales_notice_issued,
            sales_notice_time=order.sales_notice_time,
            sales_notice_notes=order.sales_notice_notes,
            mech_designer_id=order.mech_designer_id,
            mech_designer_name=order.mech_designer_name,
            auto_designer_id=order.auto_designer_id,
            auto_designer_name=order.auto_designer_name,
            tech_tasks=tech_task_outs,
            lines=order.lines or []
        )

    @staticmethod
    def submit_for_review(db: Session, order_id: int, current_user: User) -> SalesOrder:
        """
        发起合同评审流程
        两级分流机制与钉钉官方待办闭环：
        - 常规品(STD)与配件(P)：快速单节点审核（销售总监谭洪明把关，派发钉钉待办）
        - 非标整机(T)：六部门并行初审独立行隔离（自动获取部门负责人，派发钉钉待办）
        """
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")
        if order.status not in ("DRAFT", "REJECTED"):
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"订单当前处于 [{order.status}]，不可重复送审")

        if not order.lines or len(order.lines) == 0:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单未添加任何物料明细行，禁止发起合同评审")

        order.status = "IN_REVIEW"
        order.updated_by = current_user.name
        order.updated_at = datetime.utcnow()

        # 清除历史旧未完成的待办任务并关闭旧钉钉待办（防止二次重提产生孤儿悬空待办）
        OrderService._cancel_remaining_pending_todos(db, order.id, current_user)
        db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.status.in_(["PENDING", "CANCELLED"])
        ).delete()

        # 分流处理与钉钉待办派发
        if order.order_type in ("P", "STD"):
            director = OrderService.get_sales_director(db)
            task = ProcessTask(
                instance_id=order.id,
                process_id=1,
                node_id="FAST_SALES_MGR",
                node_name="销售总监快速审核",
                node_type="APPROVER",
                assignee_id=director.id,
                assignee_name=director.name,
                status="PENDING",
                created_by=current_user.name
            )
            db.add(task)
            db.flush()
            OrderService._create_node_dingtalk_todo(
                db=db,
                order=order,
                task=task,
                target_user=director,
                creator_user=current_user,
                subject_prefix="【销售订单快速审核】"
            )
        else:
            # 非标整机 T 类：六部门并行初审（自动匹配负责人，每部门独立一条行记录，派发钉钉待办）
            for dept in OrderService.DEPARTMENTS:
                leader = OrderService.get_department_leader(db, dept["code"])
                task = ProcessTask(
                    instance_id=order.id,
                    process_id=1,
                    node_id=f"DEPT_INIT_{dept['code']}",
                    node_name=f"{dept['name']}初审",
                    node_type="APPROVER",
                    assignee_id=leader.id,
                    assignee_name=leader.name,
                    status="PENDING",
                    created_by=current_user.name
                )
                db.add(task)
                db.flush()
                OrderService._create_node_dingtalk_todo(
                    db=db,
                    order=order,
                    task=task,
                    target_user=leader,
                    creator_user=current_user,
                    subject_prefix="【销售订单会签初审】"
                )

        db.commit()
        db.refresh(order)
        return order

    @staticmethod
    def review_fast_sales_mgr(db: Session, order_id: int, action: str, comment: Optional[str], current_user: User) -> dict:
        """常规品(STD)与配件(P)销售总监/经理快速审核（审批完成同步销项钉钉待办）"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).with_for_update().first()
        if not order or order.status != "IN_REVIEW":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在或未处于评审中状态")

        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id == "FAST_SALES_MGR",
            ProcessTask.status == "PENDING"
        ).first()
        if not task:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "未找到待处理的销售经理审核任务")

        action_upper = action.upper()
        task.action = action_upper
        task.comment = comment
        task.assignee_id = current_user.id
        task.assignee_name = current_user.name
        task.finish_time = datetime.utcnow()

        # 闭环：销项钉钉待办
        OrderService._finish_node_dingtalk_todo(db, task, current_user)

        if action_upper == "PASS":
            task.status = "AGREED"
            if order.order_type == "P":
                # 配件类通过后自动签发 P26xxx 作业号
                job_no, proj_id = OrderService._sign_job_internal(db, order, current_user)
                db.commit()
                return {"success": True, "msg": f"配件订单已快速核准，已签发作业号 [{job_no}]", "job_no": job_no, "status": order.status}
            else:
                # 标准品 STD
                order.status = "CONFIRMED"
                db.commit()
                return {"success": True, "msg": "标准品订单已快速核准通过", "status": order.status}
        else:
            task.status = "REJECTED"
            order.status = "REJECTED"
            OrderService._cancel_remaining_pending_todos(db, order.id, current_user)
            db.commit()
            return {"success": True, "msg": "销售经理审核已驳回，退回销售员修改", "status": order.status}

    @staticmethod
    def review_department_node(db: Session, order_id: int, req: OrderDepartmentReviewRequest, current_user: User) -> dict:
        """
        六部门并行初审与再次确认
        行级任务隔离：每次仅加锁并更新本部门独立记录，彻底根除多部门并发覆盖 Bug！
        同步销项已审待办，并在阶段推进时向对应节点负责人派发钉钉待办。
        """
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).with_for_update().first()
        if not order or order.status != "IN_REVIEW":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单未处于评审中状态")

        action_upper = req.action.upper()
        stage_prefix = "DEPT_RECONFIRM" if req.is_reconfirm else "DEPT_INIT"
        target_node_id = f"{stage_prefix}_{req.dept_code}"

        # 仅加锁更新本部门对应的任务行
        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id == target_node_id
        ).with_for_update().first()

        if not task:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, f"未找到该部门对应的审核任务 [{target_node_id}]")

        task.action = action_upper
        task.comment = req.comment
        task.assignee_id = current_user.id
        task.assignee_name = current_user.name
        task.finish_time = datetime.utcnow()

        # 闭环：销项本部门待办任务
        OrderService._finish_node_dingtalk_todo(db, task, current_user)

        if action_upper == "PASS":
            task.status = "AGREED"
            db.flush()

            # 检查当前阶段六部门是否全为 AGREED
            all_dept_nodes = [f"{stage_prefix}_{d['code']}" for d in OrderService.DEPARTMENTS]
            agreed_count = db.query(ProcessTask).filter(
                ProcessTask.instance_id == order.id,
                ProcessTask.node_id.in_(all_dept_nodes),
                ProcessTask.status == "AGREED"
            ).count()

            if agreed_count >= len(OrderService.DEPARTMENTS):
                if not req.is_reconfirm:
                    # 第一阶段全部通过 -> 汇合转入第二阶段：六部门再次确认（派发再次确认待办）
                    for dept in OrderService.DEPARTMENTS:
                        leader = OrderService.get_department_leader(db, dept["code"])
                        reconfirm_task = ProcessTask(
                            instance_id=order.id,
                            process_id=1,
                            node_id=f"DEPT_RECONFIRM_{dept['code']}",
                            node_name=f"{dept['name']}再次确认",
                            node_type="APPROVER",
                            assignee_id=leader.id,
                            assignee_name=leader.name,
                            status="PENDING",
                            created_by=current_user.name
                        )
                        db.add(reconfirm_task)
                        db.flush()
                        OrderService._create_node_dingtalk_todo(
                            db=db,
                            order=order,
                            task=reconfirm_task,
                            target_user=leader,
                            creator_user=current_user,
                            subject_prefix="【销售订单会签再次确认】"
                        )
                    db.commit()
                    return {"success": True, "msg": "六部门初审已全部通过，已自动流转至六部门再次确认阶段！", "next_stage": "RECONFIRM"}
                else:
                    # 第二阶段全部通过 -> 汇合转入第三阶段：市场部经理审核（派发市场部待办）
                    market_leader = OrderService.get_department_leader(db, "dept_market")
                    market_task = ProcessTask(
                        instance_id=order.id,
                        process_id=1,
                        node_id="MARKET_REVIEW",
                        node_name="市场部经理审核",
                        node_type="APPROVER",
                        assignee_id=market_leader.id,
                        assignee_name=market_leader.name,
                        status="PENDING",
                        created_by=current_user.name
                    )
                    db.add(market_task)
                    db.flush()
                    OrderService._create_node_dingtalk_todo(
                        db=db,
                        order=order,
                        task=market_task,
                        target_user=market_leader,
                        creator_user=current_user,
                        subject_prefix="【销售订单市场部审核】"
                    )
                    db.commit()
                    return {"success": True, "msg": "六部门再次确认已全部完成，已流转至市场部经理审核阶段！", "next_stage": "MARKET"}
            else:
                db.commit()
                return {"success": True, "msg": f"{task.node_name}已同意，当前已有 {agreed_count}/{len(OrderService.DEPARTMENTS)} 个部门通过", "next_stage": "WAITING_OTHER_DEPTS"}
        else:
            # 驳回分支
            task.status = "REJECTED"
            if req.is_reconfirm:
                # 规则：第二阶段及后面驳回退到起点！关闭未结待办
                order.status = "REJECTED"
                OrderService._cancel_remaining_pending_todos(db, order.id, current_user)
                db.commit()
                return {"success": True, "msg": f"六部门再次确认阶段被 [{task.node_name}] 驳回，订单已退回起点(草稿/驳回状态)！", "next_stage": "REJECTED_TO_START"}
            else:
                # 第一阶段独立驳回：局部独立驳回，订单保持评审中，待发起人答复采纳后复核
                db.commit()
                return {"success": True, "msg": f"[{task.node_name}] 独立提出修改意见并驳回，不影响其他部门，请发起人答复采纳后复核。", "next_stage": "DEPT_LOCAL_REJECT"}

    @staticmethod
    def adopt_dept_opinion(db: Session, order_id: int, dept_code: str, reply_comment: str, current_user: User) -> dict:
        """发起人采纳部门意见并答复，重置该部门任务为 PENDING 供复核，并为该部门负责人重新推送复核待办"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")

        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order_id,
            ProcessTask.node_id == f"DEPT_INIT_{dept_code}",
            ProcessTask.status == "REJECTED"
        ).first()
        if not task:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "未找到该部门被驳回的任务")

        leader = OrderService.get_department_leader(db, dept_code)
        task.status = "PENDING"
        task.action = None
        task.assignee_id = leader.id
        task.assignee_name = leader.name
        task.comment = f"【原驳回意见】{task.comment or '无'} \n【发起人采纳答复({current_user.name})】{reply_comment}"
        db.flush()

        # 重新为该部门负责人派发复核待办
        OrderService._create_node_dingtalk_todo(
            db=db,
            order=order,
            task=task,
            target_user=leader,
            creator_user=current_user,
            subject_prefix="【销售订单修改复核】"
        )
        db.commit()
        return {"success": True, "msg": "已提交采纳答复，已重新提请该部门复核！"}

    @staticmethod
    def review_market_node(db: Session, order_id: int, req: OrderMarketReviewRequest, current_user: User) -> dict:
        """第三阶段：市场部经理审核（录入意见采纳汇总与专业风险识别，销项市场部待办，推进至销售总监终审）"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).with_for_update().first()
        if not order or order.status != "IN_REVIEW":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单未处于评审中状态")

        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id == "MARKET_REVIEW",
            ProcessTask.status == "PENDING"
        ).first()
        if not task:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "未找到待处理的市场部经理审核任务")

        action_upper = req.action.upper()
        task.action = action_upper
        task.comment = req.comment
        task.assignee_id = current_user.id
        task.assignee_name = current_user.name
        task.finish_time = datetime.utcnow()

        # 闭环：销项市场部待办
        OrderService._finish_node_dingtalk_todo(db, task, current_user)

        if action_upper == "PASS":
            task.status = "AGREED"
            order.market_adoption_opinion = req.adoption_opinion
            order.market_risk_identification = req.risk_identification

            # 流转至第四阶段：领导终审（明确销售总监谭洪明）
            director = OrderService.get_sales_director(db)
            leader_task = ProcessTask(
                instance_id=order.id,
                process_id=1,
                node_id="LEADERSHIP_FINAL_REVIEW",
                node_name="销售总监/总经理终审",
                node_type="APPROVER",
                assignee_id=director.id,
                assignee_name=director.name,
                status="PENDING",
                created_by=current_user.name
            )
            db.add(leader_task)
            db.flush()
            OrderService._create_node_dingtalk_todo(
                db=db,
                order=order,
                task=leader_task,
                target_user=director,
                creator_user=current_user,
                subject_prefix="【销售订单总监终审】"
            )
            db.commit()
            return {"success": True, "msg": "市场部审核通过，已录入意见采纳与专业风险识别，已流转至销售总监终审！", "next_stage": "LEADERSHIP"}
        else:
            # 驳回退到起点
            task.status = "REJECTED"
            order.status = "REJECTED"
            OrderService._cancel_remaining_pending_todos(db, order.id, current_user)
            db.commit()
            return {"success": True, "msg": "市场部审核已驳回，订单退回起点销售员修改！", "next_stage": "REJECTED_TO_START"}

    @staticmethod
    def review_leadership_node(db: Session, order_id: int, req: OrderLeadershipReviewRequest, current_user: User) -> dict:
        """
        第四阶段：领导终审（销售总监/总经理录入批注，指定接收人员，原子签发作业号，并派发钉钉官方待办闭环）
        """
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).with_for_update().first()
        if not order or order.status != "IN_REVIEW":
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单未处于评审中状态")

        task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id == "LEADERSHIP_FINAL_REVIEW",
            ProcessTask.status == "PENDING"
        ).first()
        if not task:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "未找到待处理的领导终审任务")

        action_upper = req.action.upper()
        task.action = action_upper
        task.comment = f"【副总意见】{req.vp_comment or '无'} | 【总经理意见】{req.gm_comment or '无'}"
        task.assignee_id = current_user.id
        task.assignee_name = current_user.name
        task.finish_time = datetime.utcnow()

        # 闭环：销项领导终审待办
        OrderService._finish_node_dingtalk_todo(db, task, current_user)

        if action_upper == "PASS":
            task.status = "AGREED"
            order.leadership_vp_comment = req.vp_comment
            order.leadership_gm_comment = req.gm_comment

            # 原子签发非标作业号 T26xxx 并建立台账
            job_no, proj_id = OrderService._sign_job_internal(db, order, current_user)

            # 第五阶段：处理领导意见接收人员与钉钉官方待办闭环
            receivers_data = []
            if req.receiver_user_ids:
                users = db.query(User).filter(User.id.in_(req.receiver_user_ids), User.is_deleted == False).all()
                op_unionid = dingtalk_service.get_or_sync_user_unionid(db, current_user) or "mock_leader_unionid"

                for u in users:
                    u_unionid = dingtalk_service.get_or_sync_user_unionid(db, u)
                    todo_id = None
                    if u_unionid:
                        todo_id = dingtalk_service.create_todo_task_sync(
                            operator_union_id=op_unionid,
                            executor_union_ids=[u_unionid],
                            subject=f"【销售订单领导批注交底】{order.order_no} ({job_no})",
                            description=f"副总批注: {req.vp_comment or '无'}\n总经理批注: {req.gm_comment or '无'}\n请认真阅签并贯彻执行！",
                            detail_url=f"/erp/order?order_no={order.order_no}&tab=leadership",
                            source_id=f"SO_LEADER_OPINION_{order.id}_{u.id}",
                            priority=30
                        )

                    # 站内待办记录
                    read_task = ProcessTask(
                        instance_id=order.id,
                        process_id=1,
                        node_id=f"LEADER_OPINION_READ_{u.id}",
                        node_name=f"接收领导意见阅签({u.name})",
                        node_type="NOTIFIER",
                        assignee_id=u.id,
                        assignee_name=u.name,
                        status="PENDING",
                        dingtalk_todo_id=todo_id,
                        created_by=current_user.name
                    )
                    db.add(read_task)

                    receivers_data.append({
                        "user_id": u.id,
                        "username": u.username,
                        "real_name": u.name,
                        "is_read": False,
                        "read_at": None,
                        "dingtalk_todo_id": todo_id
                    })

            order.leadership_opinion_receivers = receivers_data
            db.commit()
            return {
                "success": True,
                "msg": f"领导终审通过，已成功签发作业号 [{job_no}]，已派发 {len(receivers_data)} 位人员查阅领导意见！",
                "job_no": job_no,
                "status": order.status
            }
        else:
            # 驳回退到起点
            task.status = "REJECTED"
            order.status = "REJECTED"
            OrderService._cancel_remaining_pending_todos(db, order.id, current_user)
            db.commit()
            return {"success": True, "msg": "领导终审已驳回，订单退回起点销售员修改！", "next_stage": "REJECTED_TO_START"}

    @staticmethod
    def confirm_leader_opinion_read(db: Session, order_id: int, current_user: User) -> dict:
        """第五阶段：指定人员查阅领导意见并签收，同步标记钉钉待办完成"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")

        new_receivers = []
        user_found = False
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        for item in (order.leadership_opinion_receivers or []):
            item_copy = dict(item)
            if int(item_copy.get("user_id", 0)) == int(current_user.id):
                item_copy["is_read"] = True
                item_copy["read_at"] = now_str
                user_found = True
            new_receivers.append(item_copy)

        if not user_found:
            new_receivers.append({
                "user_id": current_user.id,
                "username": current_user.username,
                "real_name": current_user.name,
                "is_read": True,
                "read_at": now_str
            })

        order.leadership_opinion_receivers = new_receivers
        flag_modified(order, "leadership_opinion_receivers")

        # 找到站内阅读任务并办结
        read_task = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id,
            ProcessTask.node_id == f"LEADER_OPINION_READ_{current_user.id}",
            ProcessTask.status == "PENDING"
        ).first()

        if read_task:
            read_task.status = "AGREED"
            read_task.action = "READ"
            read_task.comment = "本人已认真查阅领导批注并知悉执行。"
            read_task.finish_time = datetime.utcnow()

            # 关闭钉钉待办
            if read_task.dingtalk_todo_id:
                OrderService._finish_node_dingtalk_todo(db, read_task, current_user)

        db.commit()
        return {"success": True, "msg": "您已成功签收查阅领导意见！"}

    @staticmethod
    def get_review_progress(db: Session, order_id: int) -> OrderReviewProgressOut:
        """获取销售订单全景审批流进度看板数据"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")

        tasks = db.query(ProcessTask).filter(
            ProcessTask.instance_id == order.id
        ).order_by(ProcessTask.id.asc()).all()

        current_stage = "UNKNOWN"
        if order.status == "DRAFT":
            current_stage = "DRAFT"
        elif order.status == "REJECTED":
            current_stage = "REJECTED"
        elif order.status in ("CONFIRMED", "IN_PRODUCTION", "DELIVERED", "CLOSED"):
            pending_reads = [t for t in tasks if t.node_id.startswith("LEADER_OPINION_READ_") and t.status == "PENDING"]
            current_stage = "S5_READ_OPINION" if pending_reads else "COMPLETED"
        else: # IN_REVIEW
            if any(t.node_id == "FAST_SALES_MGR" and t.status == "PENDING" for t in tasks):
                current_stage = "FAST_SALES_MGR"
            elif any(t.node_id == "LEADERSHIP_FINAL_REVIEW" and t.status == "PENDING" for t in tasks):
                current_stage = "S4_LEADERSHIP"
            elif any(t.node_id == "MARKET_REVIEW" and t.status == "PENDING" for t in tasks):
                current_stage = "S3_MARKET"
            elif any(t.node_id.startswith("DEPT_RECONFIRM_") and t.status == "PENDING" for t in tasks):
                current_stage = "S2_DEPT_RECONFIRM"
            elif any(t.node_id.startswith("DEPT_INIT_") for t in tasks):
                current_stage = "S1_DEPT_INITIAL"

        dept_name_map = {d["code"]: d["name"] for d in OrderService.DEPARTMENTS}
        dept_task_list = []
        for t in tasks:
            if t.node_id.startswith("DEPT_INIT_") or t.node_id.startswith("DEPT_RECONFIRM_"):
                is_re = t.node_id.startswith("DEPT_RECONFIRM_")
                dept_code = t.node_id.replace("DEPT_RECONFIRM_", "").replace("DEPT_INIT_", "")

                raw_comment = t.comment or ""
                dept_comment = raw_comment
                sales_reply = None
                if "【销售员处理意见】" in raw_comment:
                    parts = raw_comment.split("【销售员处理意见】")
                    dept_comment = parts[0].replace("【部门审查意见】", "").replace("【原驳回意见】", "").strip()
                    sales_reply = parts[1].strip()
                elif "【发起人采纳答复" in raw_comment:
                    parts = raw_comment.split("【发起人采纳答复")
                    dept_comment = parts[0].replace("【原驳回意见】", "").replace("【部门审查意见】", "").strip()
                    sales_reply = parts[1].split("】", 1)[-1].strip() if "】" in parts[1] else parts[1].strip()

                dept_task_list.append(OrderDepartmentTaskProgress(
                    task_id=t.id,
                    dept_code=dept_code,
                    dept_name=dept_name_map.get(dept_code, t.node_name),
                    stage="RECONFIRM" if is_re else "INITIAL",
                    status=t.status,
                    action=t.action,
                    comment=dept_comment or None,
                    sales_reply=sales_reply or None,
                    assignee_name=t.assignee_name,
                    operator_name=t.assignee_name if t.status != "PENDING" else None,
                    updated_at=t.finish_time or t.created_at
                ))

        receivers = []
        for r in (order.leadership_opinion_receivers or []):
            receivers.append(LeadershipOpinionReceiverItem(
                user_id=r.get("user_id", 0),
                username=r.get("username"),
                real_name=r.get("real_name"),
                is_read=r.get("is_read", False),
                read_at=r.get("read_at")
            ))

        return OrderReviewProgressOut(
            order_id=order.id,
            order_no=order.order_no,
            order_type=order.order_type,
            current_status=order.status,
            current_stage=current_stage,
            department_tasks=dept_task_list,
            market_adoption_opinion=order.market_adoption_opinion,
            market_risk_identification=order.market_risk_identification,
            leadership_vp_comment=order.leadership_vp_comment,
            leadership_gm_comment=order.leadership_gm_comment,
            leadership_receivers=receivers
        )

    @staticmethod
    def derive_mbom_for_order_line(
        db: Session,
        order_id: int,
        line_id: int,
        super_bom_id: int,
        selected_options: Dict[str, str],
        current_user: User
    ) -> BOMHeader:
        """为销售订单行调用二期超级 BOM 选配器，一键派生 100% 制造 BOM 并回写"""
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")

        line = db.query(SalesOrderLine).filter(
            SalesOrderLine.id == line_id,
            SalesOrderLine.order_id == order_id,
            SalesOrderLine.is_deleted == False
        ).first()
        if not line:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单行项目不存在")

        # 调用二期超级 BOM 选配派生引擎
        config_req = SuperBOMConfigureRequest(
            selected_features=selected_options,
            target_bom_type="MBOM",
            preview_only=False,
            notes=f"由销售订单 [{order.order_no}] 行 [{line.line_no}] 超级 BOM 选配派生"
        )
        config_res = SuperBOMService.configure_super_bom(
            db=db,
            bom_id=super_bom_id,
            req=config_req,
            user_id=current_user.name
        )
        if not config_res.derived_bom_id:
            raise ERPBusinessError(ERPErrorCode.ORDER_BIND_INVALID_MBOM, "超级 BOM 选配未生成有效制造 BOM")

        derived_bom = db.query(BOMHeader).filter(BOMHeader.id == config_res.derived_bom_id).first()
        if order.project_id:
            db.query(Project).filter(Project.id == order.project_id).update({"bom_id": derived_bom.id})

        # 标记为当前生效 MBOM
        derived_bom.is_current_effective = True
        derived_bom.status = "RELEASED"

        # 回写到订单行
        line.bom_id = derived_bom.id
        line.updated_by = current_user.name
        line.updated_at = datetime.utcnow()
        db.commit()
        db.refresh(derived_bom)
        return derived_bom

    @staticmethod
    def check_atp(db: Session, order_id: int) -> OrderATPCheckResponse:
        """
        简化版 ATP 交付承诺可用量试算:
        在手可用(公共池) + 在制工单 + 在途采购 vs 订货需求
        """
        order = db.query(SalesOrder).filter(SalesOrder.id == order_id, SalesOrder.is_deleted == False).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "订单不存在")

        atp_items = []
        all_sufficient = True

        for line in order.lines:
            mat_id = line.material_id

            # 1. 在库可用量推导 (公共池未锁定)
            stock_qty = db.query(func.coalesce(func.sum(StockMovement.quantity), 0.0)).filter(
                StockMovement.material_id == mat_id,
                StockMovement.is_deleted == False
            ).scalar() or 0.0

            # 2. 在制工单数量
            in_prod_qty = db.query(func.coalesce(func.sum(WorkOrder.plan_qty - WorkOrder.completed_qty), 0.0)).filter(
                WorkOrder.material_id == mat_id,
                WorkOrder.status.in_(["PENDING", "IN_PRODUCTION"]),
                WorkOrder.is_deleted == False
            ).scalar() or 0.0

            # 3. 在途采购量（M2 采购订单就绪前置为 0）
            in_transit_qty = 0.0

            total_supply = float(stock_qty) + float(in_prod_qty) + float(in_transit_qty)
            is_suff = total_supply >= line.qty
            if not is_suff:
                all_sufficient = False

            atp_items.append(OrderATPLineItem(
                line_id=line.id,
                material_id=mat_id,
                material_code=line.material_code,
                material_name=line.material_name,
                demand_qty=line.qty,
                stock_available_qty=float(stock_qty),
                in_production_qty=float(in_prod_qty),
                in_transit_qty=float(in_transit_qty),
                total_available_supply=total_supply,
                is_sufficient=is_suff,
                earliest_available_date=order.promise_date,
                notes="有充足现货" if stock_qty >= line.qty else ("在制排产可满足" if is_suff else "需要安排紧急排产或采购")
            ))

        return OrderATPCheckResponse(
            order_id=order.id,
            order_no=order.order_no,
            all_sufficient=all_sufficient,
            atp_items=atp_items
        )

    @staticmethod
    def get_job_chain(db: Session, job_no: str) -> Dict[str, Any]:
        """
        作业号全链时间线聚合查询接口 (JobChainView V1)
        输入一个 T26xxx 或 P26xxx，一屏贯通呈现：
        订单合同 -> 受控图文档 -> 生效 MBOM -> 生产工单 -> 质检打压
        """
        job = db.query(Project).filter(Project.job_no == job_no, Project.is_deleted == False).first()
        if not job:
            raise ERPBusinessError(ERPErrorCode.JOB_NO_DUPLICATE, f"未找到作业号为 [{job_no}] 的项目台账档案")

        # 1. 销售订单信息
        order = db.query(SalesOrder).filter(SalesOrder.id == job.sales_order_id).first()
        order_info = {
            "order_id": order.id if order else None,
            "order_no": order.order_no if order else "-",
            "order_type": order.order_type if order else job.job_type,
            "status": order.status if order else job.status,
            "customer_name": job.customer,
            "sign_date": str(order.sign_date) if order and order.sign_date else "-",
            "promise_date": str(order.promise_date) if order and order.promise_date else str(job.delivery_date or "-"),
            "lines": [{
                "material_code": line_item.material_code,
                "material_name": line_item.material_name,
                "qty": line_item.qty,
                "unit": line_item.unit,
                "bom_id": line_item.bom_id
            } for line_item in order.lines] if order else []
        }

        # 1.5 技术通知单与长周期物品采购 (T26012J-01, T26012J-02...)
        tech_notices = db.query(TechNotice).filter(
            TechNotice.job_no == job_no,
            TechNotice.is_deleted == False
        ).order_by(TechNotice.seq_no.asc()).all()

        tech_notice_list = []
        total_long_lead_items = 0
        for tn in tech_notices:
            items_summary = []
            for it in (tn.items or []):
                if not it.is_deleted:
                    total_long_lead_items += 1
                    items_summary.append({
                        "id": it.id,
                        "item_code": it.item_code,
                        "item_name": it.item_name,
                        "spec": it.spec,
                        "qty": float(it.qty) if it.qty is not None else 0.0,
                        "unit": it.unit,
                        "lead_time_days": it.lead_time_days,
                        "required_date": str(it.required_date) if it.required_date else None,
                        "suggested_supplier": it.suggested_supplier,
                        "technical_requirement": it.technical_requirement,
                        "status": it.status,
                    })
            tech_notice_list.append({
                "id": tn.id,
                "notice_no": tn.notice_no,
                "dept_type": tn.dept_type,
                "title": tn.title,
                "status": tn.status,
                "designer_name": tn.designer_name,
                "approver_name": tn.approver_name,
                "approval_time": str(tn.approval_time) if tn.approval_time else None,
                "item_count": len(items_summary),
                "items": items_summary
            })

        tech_notice_info = {
            "notice_count": len(tech_notices),
            "total_long_lead_items": total_long_lead_items,
            "notices": tech_notice_list
        }

        # 2. 工程图纸、成套发放单与 MBOM
        docs = db.query(Document).filter(
            Document.is_deleted == False,
            (Document.project_id == job.id) | (Document.project_no == job_no) | (Document.doc_code.ilike(f"{job_no}-%"))
        ).order_by(Document.doc_code.asc()).all()

        mbom = db.query(BOMHeader).filter(
            BOMHeader.id == job.bom_id,
            BOMHeader.bom_type == "MBOM",
            BOMHeader.is_deleted == False
        ).first() if job.bom_id else None

        dists = db.query(DocDistribution).filter(
            DocDistribution.job_no == job_no,
            DocDistribution.is_deleted == False
        ).order_by(DocDistribution.id.desc()).all()

        engineering_info = {
            "doc_count": len(docs),
            "documents": [{
                "id": d.id,
                "doc_code": d.doc_code,
                "doc_name": d.doc_name,
                "drawing_stage": d.drawing_stage,
                "status": d.status,
                "revision": d.current_revision.revision if d.current_revision else (d.revisions[0].revision if d.revisions else "A"),
                "lifecycle_state": d.current_revision.lifecycle_state if d.current_revision else (d.revisions[0].lifecycle_state if d.revisions else "DRAFT"),
                "cad_software": d.current_revision.cad_software if d.current_revision else None,
                "cad_drawing_type": d.current_revision.cad_drawing_type if d.current_revision else None,
                "preview_url": d.current_revision.preview_url if d.current_revision else (d.current_revision.file_path if d.current_revision else None),
                "companion_3d_url": d.current_revision.companion_3d_url if d.current_revision else None,
            } for d in docs],
            "dist_count": len(dists),
            "distributions": [{
                "id": dt.id,
                "dist_no": dt.dist_no,
                "title": dt.title,
                "dist_type": dt.dist_type,
                "target_depts": dt.target_depts or [],
                "status": dt.status,
                "distributed_by": dt.distributed_by,
                "distributed_at": dt.distributed_at.strftime("%Y-%m-%d %H:%M:%S") if dt.distributed_at else None,
                "item_count": len(dt.items or []),
                "stamp_info": dt.stamp_info
            } for dt in dists],
            "mbom": {
                "id": mbom.id,
                "bom_code": mbom.bom_code,
                "version": mbom.version,
                "is_current_effective": mbom.is_current_effective
            } if mbom else None
        }

        # 3. MES 车间工单 (贯通作业号与受控图纸)
        work_orders = db.query(WorkOrder).filter(
            WorkOrder.is_deleted == False,
            (WorkOrder.project_id == job.id) | (WorkOrder.job_no == job_no)
        ).order_by(WorkOrder.id.asc()).all()

        production_info = {
            "wo_count": len(work_orders),
            "work_orders": [{
                "id": w.id,
                "order_no": w.order_no,
                "job_no": w.job_no,
                "doc_code": w.doc_code,
                "doc_revision": w.doc_revision,
                "drawing_url": w.drawing_url,
                "dist_id": w.dist_id,
                "manager_name": w.manager_name,
                "plan_qty": w.plan_qty,
                "completed_qty": w.completed_qty,
                "current_step": w.current_step,
                "status": w.status
            } for w in work_orders]
        }

        # 4. 机械与自动化协同联机调试 (阶段六)
        comm_records = db.query(CommissioningRecord).filter(
            CommissioningRecord.is_deleted == False,
            (CommissioningRecord.job_no == job_no) | (CommissioningRecord.project_id == job.id)
        ).order_by(CommissioningRecord.id.desc()).all()

        commissioning_info = {
            "comm_count": len(comm_records),
            "records": [{
                "id": c.id,
                "comm_no": c.comm_no,
                "title": c.title,
                "mech_engineer_name": c.mech_engineer_name,
                "mech_status": c.mech_status,
                "mech_notes": c.mech_notes,
                "mech_sign_time": c.mech_sign_time.strftime("%Y-%m-%d %H:%M:%S") if c.mech_sign_time else None,
                "elec_engineer_name": c.elec_engineer_name,
                "elec_status": c.elec_status,
                "elec_notes": c.elec_notes,
                "elec_sign_time": c.elec_sign_time.strftime("%Y-%m-%d %H:%M:%S") if c.elec_sign_time else None,
                "overall_result": c.overall_result,
                "status": c.status,
                "test_items": c.test_items or [],
                "notes": c.notes,
                "created_at": c.created_at.strftime("%Y-%m-%d %H:%M:%S") if c.created_at else None
            } for c in comm_records]
        }

        # 5. 质量验收与 PLC 压力检测合格证 (阶段七)
        tests = db.query(PressureTestRecord).filter(
            PressureTestRecord.is_deleted == False,
            (PressureTestRecord.job_no == job_no) | (PressureTestRecord.project_id == job.id)
        ).order_by(PressureTestRecord.id.desc()).all()

        quality_info = {
            "test_count": len(tests),
            "tests": [{
                "id": t.id,
                "sn_code": t.sn_code,
                "job_no": t.job_no,
                "stage": t.stage,
                "test_type": t.test_type,
                "target_pressure_mpa": t.target_pressure_mpa,
                "hold_time_seconds": t.hold_time_seconds,
                "allow_drop_mpa": t.allow_drop_mpa,
                "actual_max_pressure": t.actual_max_pressure,
                "actual_drop_mpa": t.actual_drop_mpa,
                "result": t.result,
                "cert_no": t.cert_no,
                "operator_name": t.operator_name,
                "inspector_name": t.inspector_name,
                "test_time": t.test_time.strftime("%Y-%m-%d %H:%M:%S") if t.test_time else None,
                "curve_data": t.curve_data,
                "notes": t.notes
            } for t in tests]
        }

        # 6. 包装发货与出库交付 (阶段八)
        shipping_orders = db.query(ShippingOrder).filter(
            ShippingOrder.is_deleted == False,
            (ShippingOrder.job_no == job_no) | (ShippingOrder.project_id == job.id)
        ).order_by(ShippingOrder.id.desc()).all()

        shipping_info = {
            "shipping_count": len(shipping_orders),
            "orders": [{
                "id": s.id,
                "shipping_no": s.shipping_no,
                "customer_name": s.customer_name,
                "contact_person": s.contact_person,
                "contact_phone": s.contact_phone,
                "shipping_address": s.shipping_address,
                "carrier_name": s.carrier_name,
                "tracking_no": s.tracking_no,
                "driver_phone": s.driver_phone,
                "ship_date": str(s.ship_date) if s.ship_date else None,
                "estimated_arrival_date": str(s.estimated_arrival_date) if s.estimated_arrival_date else None,
                "packager_name": s.packager_name,
                "inspector_name": s.inspector_name,
                "status": s.status,
                "dingtalk_notice_sent": s.dingtalk_notice_sent,
                "packing_items": s.packing_items or [],
                "notes": s.notes,
                "created_at": s.created_at.strftime("%Y-%m-%d %H:%M:%S") if s.created_at else None
            } for s in shipping_orders]
        }

        return {
            "job_no": job.job_no,
            "job_type": job.job_type,
            "project_id": job.id,
            "project_name": job.name,
            "customer_name": job.customer,
            "status": job.status,
            "order_info": order_info,
            "tech_notice_info": tech_notice_info,
            "engineering_info": engineering_info,
            "production_info": production_info,
            "commissioning_info": commissioning_info,
            "quality_info": quality_info,
            "shipping_info": shipping_info
        }

    @staticmethod
    def get_order(db: Session, order_id: int) -> SalesOrder:
        """获取销售订单详情"""
        order = db.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.is_deleted == False
        ).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单不存在或已被删除")
        return order

    @staticmethod
    def list_orders(
        db: Session,
        keyword: Optional[str] = None,
        customer_id: Optional[int] = None,
        status: Optional[str] = None,
        order_type: Optional[str] = None,
        page: int = 1,
        size: int = 20
    ) -> tuple[List[SalesOrder], int]:
        """分页查询销售订单列表"""
        query = db.query(SalesOrder).filter(SalesOrder.is_deleted == False)
        if customer_id:
            query = query.filter(SalesOrder.customer_id == customer_id)
        if status:
            query = query.filter(SalesOrder.status == status)
        if order_type:
            query = query.filter(SalesOrder.order_type == order_type.upper())
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    SalesOrder.order_no.ilike(kw),
                    SalesOrder.customer_name.ilike(kw),
                    SalesOrder.job_no.ilike(kw),
                    SalesOrder.notes.ilike(kw)
                )
            )

        total = query.count()
        orders = query.order_by(SalesOrder.id.desc()).offset((page - 1) * size).limit(size).all()
        return orders, total

    @staticmethod
    def delete_order(db: Session, order_id: int, current_user: User) -> bool:
        """软删除销售订单（仅草稿态或被驳回态允许作废删除）"""
        order = db.query(SalesOrder).filter(
            SalesOrder.id == order_id,
            SalesOrder.is_deleted == False
        ).first()
        if not order:
            raise ERPBusinessError(ERPErrorCode.ORDER_STATUS_INVALID, "销售订单不存在或已被删除")
        if order.status not in ("DRAFT", "REJECTED"):
            raise ERPBusinessError(
                ERPErrorCode.ORDER_STATUS_INVALID,
                f"订单当前处于 [{order.status}] 状态，已锁定或已生效，严禁作废删除！"
            )

        order.is_deleted = True
        order.updated_by = current_user.name
        order.updated_at = datetime.utcnow()

        # 级联软删除行与计划行
        for line in order.lines:
            line.is_deleted = True
            line.updated_by = current_user.name
            line.updated_at = datetime.utcnow()
            for sch in line.schedules:
                sch.is_deleted = True
                sch.updated_by = current_user.name
                sch.updated_at = datetime.utcnow()

        db.commit()
        return True

    @staticmethod
    def get_job_gantt_schedule(db: Session, job_no: str) -> Dict[str, Any]:
        """
        作业号全生命周期 8 阶段进度计划甘特图数据计算服务 (JobGanttSchedule)
        基于标准 45 天基准工期与实际业务流转时间戳对比，输出甘特图任务、里程碑与偏差分析。
        """
        job = db.query(Project).filter(Project.job_no == job_no, Project.is_deleted == False).first()
        if not job:
            raise ERPBusinessError(ERPErrorCode.JOB_NO_DUPLICATE, f"未找到作业号为 [{job_no}] 的项目台账档案")

        # 基准起始日
        base_date = job.created_at.date() if job.created_at else date.today()
        today = date.today()

        # 1. 销售订单与立项
        order = db.query(SalesOrder).filter(SalesOrder.id == job.sales_order_id).first()

        # 2. 技术通知单
        tech_notices = db.query(TechNotice).filter(
            TechNotice.job_no == job_no,
            TechNotice.is_deleted == False
        ).all()

        # 3. 图文档与受控发放
        docs = db.query(Document).filter(
            Document.is_deleted == False,
            (Document.project_id == job.id) | (Document.project_no == job_no) | (Document.doc_code.ilike(f"{job_no}-%"))
        ).all()

        dists = db.query(DocDistribution).filter(
            DocDistribution.job_no == job_no,
            DocDistribution.is_deleted == False
        ).all()

        # 4. 车间工单
        work_orders = db.query(WorkOrder).filter(
            WorkOrder.is_deleted == False,
            (WorkOrder.project_id == job.id) | (WorkOrder.job_no == job_no)
        ).all()

        # 5. 联机调试
        comm_records = db.query(CommissioningRecord).filter(
            CommissioningRecord.is_deleted == False,
            (CommissioningRecord.job_no == job_no) | (CommissioningRecord.project_id == job.id)
        ).all()

        # 6. 打压试验
        tests = db.query(PressureTestRecord).filter(
            PressureTestRecord.is_deleted == False,
            (PressureTestRecord.job_no == job_no) | (PressureTestRecord.project_id == job.id)
        ).all()

        # 7. 包装发货
        shipping_orders = db.query(ShippingOrder).filter(
            ShippingOrder.is_deleted == False,
            (ShippingOrder.job_no == job_no) | (ShippingOrder.project_id == job.id)
        ).all()

        # 定义 8 大阶段标准计划偏移（45 天基准工期模型）
        # (阶段编号, task_id, 任务名称, 计划起始偏移天数, 计划工期天数, 责任人, 是否关键路径, 是否里程碑, 交付物说明)
        stages_def = [
            (1, "STAGE_1_ORDER", "销售订货与立项签发", 0, 2, "销售部 / 谭洪明", False, True, "商务技术协议、非标作业号"),
            (2, "STAGE_2_LONG_LEAD", "长周期急购领跑", 2, 5, "陈建(机械) / 邱富彬(电气)", False, False, "机械急购通知单、电气急购单"),
            (3, "STAGE_3_TECH_DOC", "成套图纸设计与会签", 4, 11, "技术部 / 技术中心", True, False, "机械图纸、自动化电气图、伴生三维轻量化"),
            (4, "STAGE_4_DISTRIBUTION", "成套图样受控发放与BOM", 15, 2, "资料室 / 工艺部", True, True, "受控发放单(防伪红印)、主物料MBOM"),
            (5, "STAGE_5_MANUFACTURING", "车间零件加工与总装集成", 17, 17, "机加车间 / 装配车间", True, False, "机加件、高压管路部装、整机集成"),
            (6, "STAGE_6_COMMISSIONING", "机械自动化联机调试", 34, 3, "陈建(机械) / 邱富彬(电气)", True, True, "联机调试单、机电双签确认"),
            (7, "STAGE_7_TESTING", "PLC压力检测与出厂合格证", 37, 3, "质保部 / 试验室", True, True, "70MPa高频保压曲线、防伪合格证"),
            (8, "STAGE_8_SHIPPING", "包装发货与出库交付", 40, 5, "仓储部 / 质保部", False, True, "装箱清单Packing List、出库运单"),
        ]

        tasks = []
        completed_count = 0

        for stage_no, task_id, name, offset, dur, assignee, is_crit, is_mile, deliverable in stages_def:
            p_start = base_date + timedelta(days=offset)
            p_end = p_start + timedelta(days=dur)

            act_start = None
            act_end = None
            progress = 0
            status = "PENDING"
            doc_no = None

            if stage_no == 1:
                act_start = str(base_date)
                act_end = str(base_date)
                progress = 100
                status = "COMPLETED"
                doc_no = job.job_no

            elif stage_no == 2:
                if tech_notices:
                    starts = [tn.created_at for tn in tech_notices if tn.created_at]
                    act_start = str(min(starts).date()) if starts else str(base_date)
                    doc_no = ", ".join([tn.notice_no for tn in tech_notices if tn.notice_no])
                    if all(tn.status == "APPROVED" for tn in tech_notices):
                        ends = [tn.approval_time or tn.updated_at for tn in tech_notices if (tn.approval_time or tn.updated_at)]
                        act_end = str(max(ends).date()) if ends else act_start
                        progress = 100
                        status = "COMPLETED"
                    else:
                        progress = 60
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 3:
                if docs:
                    starts = [d.created_at for d in docs if d.created_at]
                    act_start = str(min(starts).date()) if starts else str(base_date)
                    doc_no = f"{len(docs)} 份图样"
                    has_released = any(d.status in ("RELEASED", "APPROVED") for d in docs)
                    if dists or has_released:
                        ends = [d.updated_at for d in docs if d.updated_at]
                        act_end = str(max(ends).date()) if ends else act_start
                        progress = 100
                        status = "COMPLETED"
                    else:
                        progress = 75
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 4:
                if dists:
                    act_start = str(dists[0].created_at.date()) if dists[0].created_at else str(base_date)
                    doc_no = dists[0].dist_no
                    if dists[0].status in ("RELEASED", "DISTRIBUTED"):
                        act_end = str((dists[0].distributed_at or dists[0].updated_at).date())
                        progress = 100
                        status = "COMPLETED"
                    else:
                        progress = 50
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 5:
                if work_orders:
                    starts = [w.created_at for w in work_orders if w.created_at]
                    act_start = str(min(starts).date()) if starts else str(base_date)
                    doc_no = f"{len(work_orders)} 张工单"
                    completed_wos = [w for w in work_orders if w.status == "COMPLETED"]
                    if len(completed_wos) == len(work_orders):
                        ends = [w.updated_at for w in work_orders if w.updated_at]
                        act_end = str(max(ends).date()) if ends else act_start
                        progress = 100
                        status = "COMPLETED"
                    else:
                        progress = int((len(completed_wos) / len(work_orders)) * 100) if work_orders else 20
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 6:
                if comm_records:
                    rec = comm_records[0]
                    act_start = str(rec.created_at.date()) if rec.created_at else str(base_date)
                    doc_no = rec.comm_no
                    if rec.mech_signed and rec.elec_signed and (rec.overall_result == "PASSED" or rec.status == "PASSED"):
                        sign_dates = []
                        if rec.mech_sign_time:
                            sign_dates.append(rec.mech_sign_time.date())
                        if rec.elec_sign_time:
                            sign_dates.append(rec.elec_sign_time.date())
                        act_end = str(max(sign_dates)) if sign_dates else act_start
                        progress = 100
                        status = "COMPLETED"
                    else:
                        progress = 60 if (rec.mech_signed or rec.elec_signed) else 30
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 7:
                if tests:
                    starts = [t.test_time or t.created_at for t in tests if (t.test_time or t.created_at)]
                    act_start = str(min(starts).date()) if starts else str(base_date)
                    passed_test = next((t for t in tests if t.result == "PASSED" and t.cert_no), None)
                    if passed_test:
                        doc_no = passed_test.cert_no
                        end_t = passed_test.test_time or passed_test.updated_at
                        act_end = str(end_t.date()) if end_t else act_start
                        progress = 100
                        status = "COMPLETED"
                    else:
                        doc_no = tests[0].sn_code
                        progress = 50
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            elif stage_no == 8:
                if shipping_orders:
                    so = shipping_orders[0]
                    act_start = str(so.created_at.date()) if so.created_at else str(base_date)
                    doc_no = so.shipping_no
                    if so.status in ("SHIPPED", "DELIVERED"):
                        act_end = str(so.ship_date) if so.ship_date else str(so.updated_at.date())
                        progress = 100
                        status = "COMPLETED"
                    elif so.status == "PACKED":
                        progress = 70
                        status = "IN_PROGRESS"
                    else:
                        progress = 30
                        status = "IN_PROGRESS"
                else:
                    if today > p_end:
                        status = "DELAYED"

            if status == "COMPLETED":
                completed_count += 1

            delay_days = 0
            if act_end:
                act_end_d = datetime.strptime(act_end, "%Y-%m-%d").date()
                delay_days = (act_end_d - p_end).days
            elif status in ("IN_PROGRESS", "DELAYED") and today > p_end:
                delay_days = (today - p_end).days

            tasks.append({
                "stage_no": stage_no,
                "task_id": task_id,
                "name": name,
                "assignee": assignee,
                "planned_start": str(p_start),
                "planned_end": str(p_end),
                "planned_days": dur,
                "actual_start": act_start,
                "actual_end": act_end,
                "progress": progress,
                "status": status,
                "is_critical": is_crit,
                "is_milestone": is_mile,
                "deliverable": deliverable,
                "doc_no": doc_no,
                "delay_days": delay_days
            })

        total_planned_days = 45
        overall_progress = int((completed_count / 8.0) * 100)
        overall_status = "COMPLETED" if completed_count == 8 else ("DELAYED" if any(t["status"] == "DELAYED" or t["delay_days"] > 0 for t in tasks if t["is_critical"]) else "NORMAL")

        summary = {
            "job_no": job.job_no,
            "project_name": job.name,
            "customer_name": job.customer,
            "start_date": str(base_date),
            "planned_delivery_date": str(base_date + timedelta(days=total_planned_days)),
            "contract_delivery_date": str(job.delivery_date) if job.delivery_date else str(base_date + timedelta(days=total_planned_days)),
            "total_planned_days": total_planned_days,
            "completed_stages": completed_count,
            "total_stages": 8,
            "overall_progress": overall_progress,
            "overall_status": overall_status
        }

        return {
            "summary": summary,
            "tasks": tasks
        }

    @staticmethod
    def get_all_projects_gantt(db: Session) -> List[Dict[str, Any]]:
        """
        全厂所有在制非标项目排产全局甘特图汇总接口
        """
        projects = db.query(Project).filter(Project.is_deleted == False).order_by(Project.id.desc()).all()
        result = []
        for p in projects:
            try:
                gantt_info = OrderService.get_job_gantt_schedule(db, p.job_no)
                result.append({
                    "project_id": p.id,
                    "project_no": p.project_no,
                    "job_no": p.job_no,
                    "name": p.name,
                    "customer": p.customer,
                    "total_amount": float(p.total_amount) if p.total_amount else 0.0,
                    "status": p.status,
                    "summary": gantt_info["summary"],
                    "tasks": gantt_info["tasks"]
                })
            except Exception as e:
                logger.warning(f"获取项目 [{p.job_no}] 甘特图失败: {e}")
                continue
        return result


order_service = OrderService()

