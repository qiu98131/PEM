from datetime import date, datetime
from typing import List, Optional, Tuple

from sqlalchemy.orm import Session

from app.core.exceptions import ERPException
from app.erp.errors import ERPBusinessError, ERPErrorCode
from app.models.material import Material
from app.models.partner import Supplier
from app.models.plan import MrpSuggestion
from app.models.stock_movement import StockMovementType
from app.models.subcontract import (
    SubcontractComponent,
    SubcontractLine,
    SubcontractOrder,
)
from app.models.user import User
from app.schemas.subcontract import (
    MrpSubConvertToOrderRequest,
    SubcontractInspectRequest,
    SubcontractIssueRequest,
    SubcontractOrderCreate,
    SubcontractOrderUpdate,
    SubcontractSettlementSummaryOut,
)
from app.services.stock_movement_service import StockMovementService


class SubcontractService:
    """
    工序外协与机加委外管理领域服务 (ERP-MM-SUB)
    对标 SAP MM-SUB 委外工序与带料委外协同：
    1. 外协委外订单 (SCO) 创建、审批与生命周期控制
    2. 承接 MRP 运算产生的外协建议 (SUB) 一键转单
    3. 委外毛坯/原材料发出调拨，驱动 StockMovement (OUT_SUBCONTRACT) 凭证扣减毛坯
    4. 回厂质检入库，驱动 StockMovement (IN_SUBCONTRACT) 凭证增加产成品/半成品
    5. 作业号 (job_no) 严格穿透传递与委外加工费结算对账
    """

    # ==================== 1. 单号生成器 ====================

    @staticmethod
    def generate_order_no(db: Session) -> str:
        """生成外协委外订单号，如 SCO-20260917-001"""
        today_str = date.today().strftime("%Y%m%d")
        prefix = f"SCO-{today_str}-"
        count = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.order_no.like(f"{prefix}%"))
            .count()
        )
        return f"{prefix}{count + 1:03d}"

    # ==================== 2. 外协订单维护与审批 ====================

    def create_order(
        self,
        db: Session,
        order_in: SubcontractOrderCreate,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """创建外协委外订单草案"""
        # 1. 校验供应商
        supplier = (
            db.query(Supplier)
            .filter(Supplier.id == order_in.supplier_id, Supplier.is_deleted.is_(False))
            .first()
        )
        if not supplier:
            raise ERPBusinessError(
                ERPErrorCode.PARTNER_NOT_FOUND,
                message=f"指定的加工供应商 (ID={order_in.supplier_id}) 不存在或已停用",
            )

        order_no = self.generate_order_no(db)
        order = SubcontractOrder(
            order_no=order_no,
            title=order_in.title,
            supplier_id=order_in.supplier_id,
            status="DRAFT",
            source_type=order_in.source_type,
            source_id=order_in.source_id,
            currency=order_in.currency,
            order_date=order_in.order_date or date.today(),
            buyer_id=current_user.id if current_user else None,
            buyer_name=current_user.name if current_user else None,
            notes=order_in.notes,
            created_by=current_user.name if current_user else "system",
        )
        db.add(order)
        db.flush()

        total_processing_fee = 0.0
        total_tax_amount = 0.0

        for line_idx, line_in in enumerate(order_in.lines, start=1):
            target_mat = (
                db.query(Material)
                .filter(Material.id == line_in.target_material_id, Material.is_deleted.is_(False))
                .first()
            )
            if not target_mat:
                raise ERPException(30002, f"加工目标物料 (ID={line_in.target_material_id}) 不存在")

            line_fee = round(line_in.plan_qty * line_in.unit_processing_fee, 2)
            line_tax = round(line_fee * line_in.tax_rate, 2)
            total_processing_fee += line_fee
            total_tax_amount += line_tax

            sc_line = SubcontractLine(
                order_id=order.id,
                line_no=line_idx,
                target_material_id=line_in.target_material_id,
                target_material_code=target_mat.item_code,
                target_material_name=target_mat.name,
                job_no=line_in.job_no,
                plan_qty=line_in.plan_qty,
                completed_qty=0.0,
                unit=line_in.unit,
                unit_processing_fee=line_in.unit_processing_fee,
                tax_rate=line_in.tax_rate,
                total_fee=line_fee,
                need_date=line_in.need_date,
                work_order_id=line_in.work_order_id,
                routing_step_id=line_in.routing_step_id,
                process_requirement=line_in.process_requirement,
                drawing_doc_id=line_in.drawing_doc_id,
                notes=line_in.notes,
                created_by=current_user.name if current_user else "system",
            )
            db.add(sc_line)
            db.flush()

            # 处理该加工行配料组件
            for comp_in in line_in.components:
                raw_mat = (
                    db.query(Material)
                    .filter(Material.id == comp_in.material_id, Material.is_deleted.is_(False))
                    .first()
                )
                if not raw_mat:
                    raise ERPException(30002, f"发料毛坯/原材料物料 (ID={comp_in.material_id}) 不存在")

                sc_comp = SubcontractComponent(
                    order_id=order.id,
                    line_id=sc_line.id,
                    material_id=comp_in.material_id,
                    material_code=raw_mat.item_code,
                    material_name=raw_mat.name,
                    job_no=comp_in.job_no or line_in.job_no,
                    required_qty=comp_in.required_qty,
                    issued_qty=0.0,
                    unit=comp_in.unit,
                    warehouse_id=comp_in.warehouse_id,
                    status="PENDING",
                    notes=comp_in.notes,
                    created_by=current_user.name if current_user else "system",
                )
                db.add(sc_comp)

        order.total_processing_fee = round(total_processing_fee, 2)
        order.total_tax_amount = round(total_tax_amount, 2)
        db.commit()
        db.refresh(order)
        return order

    def update_order(
        self,
        db: Session,
        order_id: int,
        order_in: SubcontractOrderUpdate,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """修改外协订单头信息（仅限 DRAFT 状态）"""
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)
        if order.status not in ["DRAFT", "PENDING_APPROVAL"]:
            raise ERPBusinessError(
                ERPErrorCode.SUBCONTRACT_STATUS_INVALID,
                message=f"订单当前状态为 [{order.status}]，禁止修改",
            )

        if order_in.title is not None:
            order.title = order_in.title
        if order_in.supplier_id is not None:
            supplier = (
                db.query(Supplier)
                .filter(Supplier.id == order_in.supplier_id, Supplier.is_deleted.is_(False))
                .first()
            )
            if not supplier:
                raise ERPBusinessError(ERPErrorCode.PARTNER_NOT_FOUND)
            order.supplier_id = order_in.supplier_id
        if order_in.notes is not None:
            order.notes = order_in.notes
        if current_user:
            order.updated_by = current_user.name

        db.commit()
        db.refresh(order)
        return order

    def approve_order(
        self,
        db: Session,
        order_id: int,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """审批通过外协委外订单"""
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)
        if order.status not in ["DRAFT", "PENDING_APPROVAL"]:
            raise ERPBusinessError(
                ERPErrorCode.SUBCONTRACT_STATUS_INVALID,
                message=f"订单当前处于 [{order.status}] 状态，无需或不可重复审批",
            )

        order.status = "APPROVED"
        order.approved_at = datetime.utcnow()
        if current_user:
            order.updated_by = current_user.name

        db.commit()
        db.refresh(order)
        return order

    # ==================== 3. 承接 MRP SUB 建议转外协订单 ====================

    def convert_from_mrp_suggestions(
        self,
        db: Session,
        request: MrpSubConvertToOrderRequest,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """承接 MRP 建议（action_type == 'SUB'）批量转化为外协委外订单"""
        # 1. 校验供应商
        supplier = (
            db.query(Supplier)
            .filter(Supplier.id == request.supplier_id, Supplier.is_deleted.is_(False))
            .first()
        )
        if not supplier:
            raise ERPBusinessError(
                ERPErrorCode.PARTNER_NOT_FOUND,
                message=f"指定的委外供应商 (ID={request.supplier_id}) 不存在",
            )

        # 2. 查询 MRP 建议
        suggestions = (
            db.query(MrpSuggestion)
            .filter(
                MrpSuggestion.id.in_(request.mrp_suggestion_ids),
                MrpSuggestion.suggest_type == "SUB",
                MrpSuggestion.status.in_(["PENDING", "APPROVED"]),
                MrpSuggestion.is_deleted.is_(False),
            )
            .all()
        )
        if not suggestions:
            raise ERPException(30001, "未找到符合条件（待转且类型为外协 SUB）的 MRP 建议")

        order_no = self.generate_order_no(db)
        title = request.title or f"MRP建议转化委外加工单 ({order_no})"

        order = SubcontractOrder(
            order_no=order_no,
            title=title,
            supplier_id=request.supplier_id,
            status="APPROVED",  # MRP 建议转化后默认进入已批准状态
            source_type="MRP",
            source_id=suggestions[0].id,
            currency="CNY",
            order_date=date.today(),
            buyer_id=current_user.id if current_user else None,
            buyer_name=current_user.name if current_user else None,
            approved_at=datetime.utcnow(),
            notes=f"由 MRP 运算建议批量生成 (建议号: {', '.join(str(s.id) for s in suggestions)})",
            created_by=current_user.name if current_user else "system",
        )
        db.add(order)
        db.flush()

        total_processing_fee = 0.0
        total_tax = 0.0

        for idx, sug in enumerate(suggestions, start=1):
            mat = (
                db.query(Material)
                .filter(Material.id == sug.material_id, Material.is_deleted.is_(False))
                .first()
            )
            if not mat:
                continue

            # 默认参考单价为 50.0 或物料预估价
            unit_price = 50.0
            tax_rate = 0.13
            qty = float(sug.suggest_qty or 0.0)
            line_fee = round(qty * unit_price, 2)
            total_processing_fee += line_fee
            total_tax += round(line_fee * tax_rate, 2)

            sc_line = SubcontractLine(
                order_id=order.id,
                line_no=idx,
                target_material_id=sug.material_id,
                target_material_code=mat.code,
                target_material_name=mat.name,
                job_no=sug.job_no,
                plan_qty=qty,
                completed_qty=0.0,
                unit=mat.unit or "件",
                unit_processing_fee=unit_price,
                tax_rate=tax_rate,
                total_fee=line_fee,
                need_date=sug.need_date or date.today(),
                notes=f"关联 MRP 建议 #{sug.id}",
                created_by=current_user.name if current_user else "system",
            )
            db.add(sc_line)
            db.flush()

            # 自动探测是否有对应毛坯件 (如编码+M)
            blank_code = f"{mat.code}M"
            blank_mat = (
                db.query(Material)
                .filter(Material.code == blank_code, Material.is_deleted.is_(False))
                .first()
            )
            if blank_mat:
                sc_comp = SubcontractComponent(
                    order_id=order.id,
                    line_id=sc_line.id,
                    material_id=blank_mat.id,
                    material_code=blank_mat.code,
                    material_name=blank_mat.name,
                    job_no=sug.job_no,
                    required_qty=qty,
                    issued_qty=0.0,
                    unit=blank_mat.unit or "件",
                    status="PENDING",
                    notes="MRP 自动带出配套毛坯料",
                    created_by=current_user.name if current_user else "system",
                )
                db.add(sc_comp)

            # 更新 MRP 建议状态
            sug.status = "CONVERTED"
            sug.converted_to = "SUB_ORDER"
            sug.converted_doc_id = order.id
            sug.converted_doc_no = order.order_no
            sug.updated_at = datetime.utcnow()

        order.total_processing_fee = round(total_processing_fee, 2)
        order.total_tax_amount = round(total_tax, 2)
        db.commit()
        db.refresh(order)
        return order

    # ==================== 4. 委外毛坯发出调拨 (StockMovement OUT_SUBCONTRACT) ====================

    def issue_components(
        self,
        db: Session,
        request: SubcontractIssueRequest,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """
        委外加工毛坯/原材料发出调拨
        【ADR-001 架构红线】：严禁绕过 StockMovement 直接扣减库存，
        必须生成 OUT_SUBCONTRACT 凭证，自动继承作业号 job_no。
        """
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == request.order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)

        if order.status not in ["APPROVED", "ISSUED", "PARTIALLY_RECEIVED"]:
            raise ERPBusinessError(
                ERPErrorCode.SUBCONTRACT_STATUS_INVALID,
                message=f"外协订单当前状态为 [{order.status}]，不允许执行发料出库",
            )

        for item in request.items:
            comp = (
                db.query(SubcontractComponent)
                .filter(
                    SubcontractComponent.id == item.component_id,
                    SubcontractComponent.order_id == order.id,
                    SubcontractComponent.is_deleted.is_(False),
                )
                .first()
            )
            if not comp:
                raise ERPException(30001, f"未找到外协发料组件行 (ID={item.component_id})")

            # 校验超发
            unissued_qty = round(comp.required_qty - comp.issued_qty, 4)
            if round(item.issue_qty, 4) > unissued_qty:
                raise ERPBusinessError(
                    ERPErrorCode.SUBCONTRACT_ISSUE_EXCEEDED,
                    message=f"物料 [{comp.material_code}] 本次拟发料 [{item.issue_qty}]，超出剩余未发定额 [{unissued_qty}]",
                )

            # 调用库存凭证核心原子事务 (扣减库存并写入凭证流水)
            notes_str = f"外协发料出库 [非标作业号: {comp.job_no or '无'}] - {item.notes or request.notes or ''}"
            movement = StockMovementService.record_movement_transaction(
                db=db,
                material_id=comp.material_id,
                movement_type=StockMovementType.OUT_SUBCONTRACT.value,
                quantity=item.issue_qty,
                unit=comp.unit,
                source_doc_type="SUBCONTRACT",
                source_doc_no=order.order_no,
                warehouse_id=item.warehouse_id,
                operator=current_user,
                notes=notes_str,
                commit=False,  # 统一在当前事务提交
            )

            comp.issued_qty = round(comp.issued_qty + item.issue_qty, 4)
            comp.warehouse_id = item.warehouse_id
            comp.stock_movement_id = movement.id
            if comp.issued_qty >= comp.required_qty:
                comp.status = "ISSUED"
            comp.updated_at = datetime.utcnow()
            if current_user:
                comp.updated_by = current_user.name

        # 检查是否所有组件均已发出，若订单处于 APPROVED 则流转为 ISSUED
        all_comps = (
            db.query(SubcontractComponent)
            .filter(SubcontractComponent.order_id == order.id, SubcontractComponent.is_deleted.is_(False))
            .all()
        )
        if all_comps and all(c.status == "ISSUED" for c in all_comps):
            if order.status == "APPROVED":
                order.status = "ISSUED"

        order.updated_at = datetime.utcnow()
        if current_user:
            order.updated_by = current_user.name

        db.commit()
        db.refresh(order)
        return order

    # ==================== 5. 外协回厂质检与凭证入库 (StockMovement IN_SUBCONTRACT) ====================

    def inspect_and_receive(
        self,
        db: Session,
        request: SubcontractInspectRequest,
        current_user: Optional[User] = None,
    ) -> SubcontractOrder:
        """
        外协加工件回厂质检与入库过账
        【ADR-001 架构红线】：回厂良品必须生成 IN_SUBCONTRACT 凭证增加可用库存，
        自动穿透非标作业号 job_no，并核销外协订单敞口。
        """
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == request.order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)

        if order.status not in ["APPROVED", "ISSUED", "PARTIALLY_RECEIVED"]:
            raise ERPBusinessError(
                ERPErrorCode.SUBCONTRACT_STATUS_INVALID,
                message=f"外协订单当前状态为 [{order.status}]，不允许回厂收料入库",
            )

        for item in request.items:
            # 基础数量平衡校验
            sum_detail = round(item.qualified_qty + item.concession_qty + item.rejected_qty, 4)
            if sum_detail > round(item.inspect_qty, 4):
                raise ERPException(30001, f"检验明细数量合计 ({sum_detail}) 不能超过报检总数 ({item.inspect_qty})")

            line = (
                db.query(SubcontractLine)
                .filter(
                    SubcontractLine.id == item.line_id,
                    SubcontractLine.order_id == order.id,
                    SubcontractLine.is_deleted.is_(False),
                )
                .first()
            )
            if not line:
                raise ERPException(30001, f"未找到外协加工行 (ID={item.line_id})")

            # 实际有效入库数量 = 合格品 + 让步接收品
            in_qty = round(item.qualified_qty + item.concession_qty, 4)
            uncompleted_qty = round(line.plan_qty - line.completed_qty, 4)
            if in_qty > uncompleted_qty:
                raise ERPBusinessError(
                    ERPErrorCode.SUBCONTRACT_INSPECT_EXCEEDED,
                    message=f"零件 [{line.target_material_code}] 本次有效入库 [{in_qty}]，超出计划剩余量 [{uncompleted_qty}]",
                )

            if in_qty > 0:
                # 写入入库凭证并增加目标半成品/产成品可用库存
                qc_detail_desc = f"合格={item.qualified_qty}, 让步={item.concession_qty}, 报废/退回={item.rejected_qty}"
                notes_str = f"外协回厂质检入库({qc_detail_desc}) [非标作业号: {line.job_no or '无'}] - {item.defect_desc or ''}"
                StockMovementService.record_movement_transaction(
                    db=db,
                    material_id=line.target_material_id,
                    movement_type=StockMovementType.IN_SUBCONTRACT.value,
                    quantity=in_qty,
                    unit=line.unit,
                    source_doc_type="SUBCONTRACT",
                    source_doc_no=order.order_no,
                    warehouse_id=item.warehouse_id,
                    operator=current_user,
                    notes=notes_str,
                    commit=False,
                )
                line.completed_qty = round(line.completed_qty + in_qty, 4)
                line.updated_at = datetime.utcnow()
                if current_user:
                    line.updated_by = current_user.name

        # 重新评估订单整体完成状态
        lines = (
            db.query(SubcontractLine)
            .filter(SubcontractLine.order_id == order.id, SubcontractLine.is_deleted.is_(False))
            .all()
        )
        if lines and all(line_item.completed_qty >= line_item.plan_qty for line_item in lines):
            order.status = "COMPLETED"
        else:
            order.status = "PARTIALLY_RECEIVED"

        order.updated_at = datetime.utcnow()
        if current_user:
            order.updated_by = current_user.name

        db.commit()
        db.refresh(order)
        return order

    # ==================== 6. 加工费结算对账 ====================

    def get_settlement_summary(self, db: Session, order_id: int) -> SubcontractSettlementSummaryOut:
        """外协委外加工费结算对账台账"""
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)

        total_ordered_fee = 0.0
        total_completed_fee = 0.0
        total_tax = 0.0
        lines_data = []

        for line in order.lines:
            line_ordered = round(line.plan_qty * line.unit_processing_fee, 2)
            line_completed = round(line.completed_qty * line.unit_processing_fee, 2)
            line_tax = round(line_completed * line.tax_rate, 2)

            total_ordered_fee += line_ordered
            total_completed_fee += line_completed
            total_tax += line_tax

            lines_data.append({
                "line_id": line.id,
                "line_no": line.line_no,
                "target_material_id": line.target_material_id,
                "target_material_code": line.target_material_code,
                "target_material_name": line.target_material_name,
                "job_no": line.job_no,
                "plan_qty": line.plan_qty,
                "completed_qty": line.completed_qty,
                "unit": line.unit,
                "unit_processing_fee": line.unit_processing_fee,
                "tax_rate": line.tax_rate,
                "ordered_fee": line_ordered,
                "completed_fee": line_completed,
                "settled_tax": line_tax,
            })

        return SubcontractSettlementSummaryOut(
            order_id=order.id,
            order_no=order.order_no,
            title=order.title,
            supplier_id=order.supplier_id,
            supplier_name=order.supplier.name if order.supplier else None,
            currency=order.currency,
            status=order.status,
            total_ordered_fee=round(total_ordered_fee, 2),
            total_completed_fee=round(total_completed_fee, 2),
            total_tax_amount=round(total_tax, 2),
            lines=lines_data,
        )

    # ==================== 7. 列表与详情查询 ====================

    def list_orders(
        self,
        db: Session,
        order_no: Optional[str] = None,
        supplier_id: Optional[int] = None,
        status: Optional[str] = None,
        job_no: Optional[str] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[SubcontractOrder], int]:
        """外协委外订单分页查询"""
        query = db.query(SubcontractOrder).filter(SubcontractOrder.is_deleted.is_(False))

        if order_no:
            query = query.filter(SubcontractOrder.order_no.ilike(f"%{order_no}%"))
        if supplier_id:
            query = query.filter(SubcontractOrder.supplier_id == supplier_id)
        if status:
            query = query.filter(SubcontractOrder.status == status)
        if job_no:
            query = query.join(SubcontractLine, SubcontractLine.order_id == SubcontractOrder.id).filter(
                SubcontractLine.job_no.ilike(f"%{job_no}%")
            )

        total = query.distinct().count()
        items = (
            query.distinct()
            .order_by(SubcontractOrder.id.desc())
            .offset((page - 1) * size)
            .limit(size)
            .all()
        )
        return items, total

    def get_order_by_id(self, db: Session, order_id: int) -> SubcontractOrder:
        """根据 ID 获取外协订单详情"""
        order = (
            db.query(SubcontractOrder)
            .filter(SubcontractOrder.id == order_id, SubcontractOrder.is_deleted.is_(False))
            .first()
        )
        if not order:
            raise ERPBusinessError(ERPErrorCode.SUBCONTRACT_ORDER_NOT_FOUND)
        return order


subcontract_service = SubcontractService()
