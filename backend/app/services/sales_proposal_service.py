import logging
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.exceptions import PLMException
from app.models.order import SalesOrder
from app.models.sales_proposal import (
    ProposalReview,
    Quotation,
    SolutionProposal,
    TechnicalAgreement,
)
from app.models.user import User
from app.schemas.sales_proposal import (
    AgreementConvertToOrderRequest,
    ProposalReviewCreate,
    QuotationCreate,
    QuotationFeedbackRequest,
    QuotationUpdate,
    SolutionProposalCreate,
    SolutionProposalUpdate,
    TechnicalAgreementSignRequest,
    TechnicalAgreementUpdate,
)

logger = logging.getLogger(__name__)


class SalesProposalService:
    """销售管理：方案制作、方案评审、方案报价与转化为技术协议业务服务"""

    # ==================== 1. 编号自动生成器 ====================

    @staticmethod
    def generate_proposal_no(db: Session) -> str:
        """生成方案编号: SOL-YYYY-NNN (如 SOL-2026-001)"""
        year = datetime.now().year
        prefix = f"SOL-{year}-"
        last_rec = (
            db.query(SolutionProposal)
            .filter(SolutionProposal.proposal_no.like(f"{prefix}%"))
            .order_by(SolutionProposal.proposal_no.desc())
            .first()
        )
        if last_rec and last_rec.proposal_no:
            try:
                seq = int(last_rec.proposal_no.split("-")[-1]) + 1
            except Exception:
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    @staticmethod
    def generate_quotation_no(db: Session) -> str:
        """生成报价单号: QT-YYYY-NNN (如 QT-2026-001)"""
        year = datetime.now().year
        prefix = f"QT-{year}-"
        last_rec = (
            db.query(Quotation)
            .filter(Quotation.quotation_no.like(f"{prefix}%"))
            .order_by(Quotation.quotation_no.desc())
            .first()
        )
        if last_rec and last_rec.quotation_no:
            try:
                seq = int(last_rec.quotation_no.split("-")[-1]) + 1
            except Exception:
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    @staticmethod
    def generate_agreement_no(db: Session) -> str:
        """生成技术协议编号: TA-YYYY-NNN (如 TA-2026-001)"""
        year = datetime.now().year
        prefix = f"TA-{year}-"
        last_rec = (
            db.query(TechnicalAgreement)
            .filter(TechnicalAgreement.agreement_no.like(f"{prefix}%"))
            .order_by(TechnicalAgreement.agreement_no.desc())
            .first()
        )
        if last_rec and last_rec.agreement_no:
            try:
                seq = int(last_rec.agreement_no.split("-")[-1]) + 1
            except Exception:
                seq = 1
        else:
            seq = 1
        return f"{prefix}{seq:03d}"

    # ==================== 2. 方案制作 (Solution Proposal) ====================

    def create_proposal(self, db: Session, data: SolutionProposalCreate, current_user: User) -> SolutionProposal:
        """新建方案"""
        proposal_no = self.generate_proposal_no(db)
        proposal = SolutionProposal(
            proposal_no=proposal_no,
            title=data.title,
            customer_id=data.customer_id,
            customer_name=data.customer_name,
            version="V1.0",
            status="DRAFT",
            author_id=current_user.id if current_user else None,
            author_name=current_user.name if current_user else "销售工程师",
            lead_time_days=data.lead_time_days,
            budget_amount=data.budget_amount,
            target_device_type=data.target_device_type,
            pressure_rating=data.pressure_rating,
            medium=data.medium,
            flow_rate=data.flow_rate,
            temperature_range=data.temperature_range,
            drive_mode=data.drive_mode,
            control_system=data.control_system,
            explosion_proof=data.explosion_proof,
            technical_summary=data.technical_summary,
            configurations=data.configurations or [],
            attachments=data.attachments or [],
            notes=data.notes,
            created_by=current_user.username if current_user else "system",
        )
        db.add(proposal)
        db.commit()
        db.refresh(proposal)
        logger.info(f"方案编制创建成功: {proposal.proposal_no} - {proposal.title}")
        return proposal

    def update_proposal(self, db: Session, proposal_id: int, data: SolutionProposalUpdate, current_user: User) -> SolutionProposal:
        """更新方案"""
        proposal = db.query(SolutionProposal).filter(SolutionProposal.id == proposal_id, SolutionProposal.is_deleted == False).first()
        if not proposal:
            raise PLMException(code=20404, message="方案不存在或已被删除")
        if proposal.status not in ("DRAFT", "REJECTED", "REVISING"):
            raise PLMException(code=20400, message=f"方案当前状态为[{proposal.status}]，仅草稿或驳回态允许修改")

        update_dict = data.model_dump(exclude_unset=True)
        for field, val in update_dict.items():
            setattr(proposal, field, val)

        proposal.updated_by = current_user.username if current_user else None
        proposal.updated_at = datetime.now()
        db.commit()
        db.refresh(proposal)
        return proposal

    def get_proposal(self, db: Session, proposal_id: int) -> SolutionProposal:
        """获取方案详情"""
        proposal = db.query(SolutionProposal).filter(SolutionProposal.id == proposal_id, SolutionProposal.is_deleted == False).first()
        if not proposal:
            raise PLMException(code=20404, message="方案不存在或已被删除")
        return proposal

    def list_proposals(
        self,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[SolutionProposal], int]:
        """分页查询方案列表"""
        query = db.query(SolutionProposal).filter(SolutionProposal.is_deleted == False)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    SolutionProposal.proposal_no.ilike(kw),
                    SolutionProposal.title.ilike(kw),
                    SolutionProposal.customer_name.ilike(kw),
                    SolutionProposal.target_device_type.ilike(kw),
                )
            )
        if status:
            query = query.filter(SolutionProposal.status == status)
        if customer_id:
            query = query.filter(SolutionProposal.customer_id == customer_id)

        total = query.count()
        items = query.order_by(SolutionProposal.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def delete_proposal(self, db: Session, proposal_id: int, current_user: User) -> bool:
        """删除方案 (软删除)"""
        proposal = db.query(SolutionProposal).filter(SolutionProposal.id == proposal_id, SolutionProposal.is_deleted == False).first()
        if not proposal:
            raise PLMException(code=20404, message="方案不存在")
        if proposal.status in ("CONVERTED", "QUOTED"):
            raise PLMException(code=20400, message="已报价或已转化技术协议的方案不可删除")

        proposal.is_deleted = True
        proposal.updated_by = current_user.username if current_user else None
        db.commit()
        return True

    def submit_for_review(self, db: Session, proposal_id: int, current_user: User) -> SolutionProposal:
        """提交方案进入联合评审"""
        proposal = self.get_proposal(db, proposal_id)
        if proposal.status not in ("DRAFT", "REJECTED", "REVISING"):
            raise PLMException(code=20400, message=f"方案当前状态为[{proposal.status}]，不可重复提交评审")

        if not proposal.target_device_type and not proposal.pressure_rating:
            raise PLMException(code=20400, message="提交评审前请先完善装备类型与额定压力等核心工况指标！")

        proposal.status = "REVIEWING"
        proposal.updated_by = current_user.username if current_user else None
        proposal.updated_at = datetime.now()
        db.commit()
        db.refresh(proposal)
        logger.info(f"方案已提交评审: {proposal.proposal_no}")
        return proposal

    def clone_new_version(self, db: Session, proposal_id: int, current_user: User) -> SolutionProposal:
        """方案升版派生 (如 V1.0 -> V1.1)"""
        old = self.get_proposal(db, proposal_id)
        # 解析版本号
        try:
            old_ver_num = float(old.version.replace("V", "").replace("v", ""))
            new_ver = f"V{old_ver_num + 0.1:.1f}"
        except Exception:
            new_ver = f"{old.version}_rev"

        new_proposal_no = self.generate_proposal_no(db)
        new_proposal = SolutionProposal(
            proposal_no=new_proposal_no,
            title=f"{old.title} (修订版)",
            customer_id=old.customer_id,
            customer_name=old.customer_name,
            version=new_ver,
            status="DRAFT",
            author_id=current_user.id if current_user else old.author_id,
            author_name=current_user.name if current_user else old.author_name,
            lead_time_days=old.lead_time_days,
            budget_amount=old.budget_amount,
            target_device_type=old.target_device_type,
            pressure_rating=old.pressure_rating,
            medium=old.medium,
            flow_rate=old.flow_rate,
            temperature_range=old.temperature_range,
            drive_mode=old.drive_mode,
            control_system=old.control_system,
            explosion_proof=old.explosion_proof,
            technical_summary=old.technical_summary,
            configurations=old.configurations or [],
            attachments=old.attachments or [],
            notes=f"源自历史方案 [{old.proposal_no}] 升版",
            created_by=current_user.username if current_user else None,
        )
        db.add(new_proposal)
        db.commit()
        db.refresh(new_proposal)
        return new_proposal

    # ==================== 3. 方案评审 (Proposal Review) ====================

    def add_review(self, db: Session, proposal_id: int, data: ProposalReviewCreate, current_user: User) -> ProposalReview:
        """提交方案评审意见"""
        proposal = self.get_proposal(db, proposal_id)
        if proposal.status not in ("REVIEWING", "DRAFT"):
            raise PLMException(code=20400, message=f"方案当前状态为[{proposal.status}]，不在评审流转期")

        review = ProposalReview(
            proposal_id=proposal_id,
            reviewer_id=current_user.id if current_user else None,
            reviewer_name=current_user.name if current_user else "评审专家",
            dept_name=data.dept_name,
            review_result=data.review_result,
            feasibility_score=data.feasibility_score,
            delivery_assessment=data.delivery_assessment,
            tech_risks=data.tech_risks,
            cost_risks=data.cost_risks,
            comment=data.comment,
            reviewed_at=datetime.now(),
            created_by=current_user.username if current_user else None,
        )
        db.add(review)

        # 判定方案主状态流转
        if data.review_result == "REJECTED":
            proposal.status = "REJECTED"
        elif data.review_result == "REVISE":
            proposal.status = "DRAFT"
        elif data.review_result == "APPROVED":
            # 评审通过：主状态流转为 APPROVED
            proposal.status = "APPROVED"

        proposal.updated_at = datetime.now()
        db.commit()
        db.refresh(review)
        db.refresh(proposal)
        logger.info(f"方案评审记录已添加: {proposal.proposal_no}, 结论: {data.review_result}")
        return review

    # ==================== 4. 方案报价 (Quotation) ====================

    def create_quotation(self, db: Session, data: QuotationCreate, current_user: User) -> Quotation:
        """新建报价单（若关联方案，则检验方案有效性）"""
        proposal_no = None
        if data.proposal_id:
            proposal = self.get_proposal(db, data.proposal_id)
            if proposal.status not in ("APPROVED", "QUOTED"):
                raise PLMException(code=20400, message=f"方案状态为[{proposal.status}]，必须评审通过后方可编制对外报价！")
            proposal_no = proposal.proposal_no
            # 标记方案为已报价
            proposal.status = "QUOTED"

        quotation_no = self.generate_quotation_no(db)

        # 计算总成本
        total_cost = (
            (data.material_cost or 0.0)
            + (data.manufacturing_cost or 0.0)
            + (data.outsource_cost or 0.0)
            + (data.assembly_test_cost or 0.0)
            + (data.dev_design_cost or 0.0)
            + (data.shipping_cost or 0.0)
        )

        # 若未指定总报价，可依据成本与毛利率建议自动测算
        total_quote_price = data.total_quote_price
        if not total_quote_price or total_quote_price <= 0:
            if data.profit_rate < 1.0 and total_cost > 0:
                base_price = total_cost / (1.0 - data.profit_rate)
                total_quote_price = round(base_price - (data.discount_amount or 0.0), 2)
            else:
                total_quote_price = total_cost

        validity_days = data.validity_days or 30
        expiry_date = date.today() + timedelta(days=validity_days)

        quotation = Quotation(
            quotation_no=quotation_no,
            proposal_id=data.proposal_id,
            proposal_no=proposal_no,
            title=data.title,
            customer_id=data.customer_id,
            customer_name=data.customer_name,
            version="V1.0",
            status="DRAFT",
            salesperson_id=current_user.id if current_user else None,
            salesperson_name=data.salesperson_name or (current_user.name if current_user else "销售经理"),
            validity_days=validity_days,
            expiry_date=expiry_date,
            delivery_cycle_days=data.delivery_cycle_days or 45,
            material_cost=data.material_cost or 0.0,
            manufacturing_cost=data.manufacturing_cost or 0.0,
            outsource_cost=data.outsource_cost or 0.0,
            assembly_test_cost=data.assembly_test_cost or 0.0,
            dev_design_cost=data.dev_design_cost or 0.0,
            shipping_cost=data.shipping_cost or 0.0,
            total_cost=total_cost,
            profit_rate=data.profit_rate if data.profit_rate is not None else 0.25,
            tax_rate=data.tax_rate if data.tax_rate is not None else 0.13,
            discount_amount=data.discount_amount or 0.0,
            total_quote_price=total_quote_price or 0.0,
            payment_terms=data.payment_terms or "预付30%，出厂检验合格付30%，终验合格付30%，质保金10%满1年结清",
            items=data.items or [],
            attachments=data.attachments or [],
            notes=data.notes,
            created_by=current_user.username if current_user else None,
        )
        db.add(quotation)
        db.commit()
        db.refresh(quotation)
        logger.info(f"报价单编制创建成功: {quotation.quotation_no} - {quotation.title}")
        return quotation

    def update_quotation(self, db: Session, quotation_id: int, data: QuotationUpdate, current_user: User) -> Quotation:
        """更新报价单"""
        quotation = db.query(Quotation).filter(Quotation.id == quotation_id, Quotation.is_deleted == False).first()
        if not quotation:
            raise PLMException(code=20404, message="报价单不存在")
        if quotation.status in ("CONVERTED", "CUSTOMER_ACCEPTED"):
            raise PLMException(code=20400, message=f"报价单当前为[{quotation.status}]状态，不可修改")

        update_dict = data.model_dump(exclude_unset=True)
        for field, val in update_dict.items():
            setattr(quotation, field, val)

        # 重新核算成本
        quotation.total_cost = (
            (quotation.material_cost or 0.0)
            + (quotation.manufacturing_cost or 0.0)
            + (quotation.outsource_cost or 0.0)
            + (quotation.assembly_test_cost or 0.0)
            + (quotation.dev_design_cost or 0.0)
            + (quotation.shipping_cost or 0.0)
        )

        quotation.updated_by = current_user.username if current_user else None
        quotation.updated_at = datetime.now()
        db.commit()
        db.refresh(quotation)
        return quotation

    def get_quotation(self, db: Session, quotation_id: int) -> Quotation:
        """获取报价详情"""
        quotation = db.query(Quotation).filter(Quotation.id == quotation_id, Quotation.is_deleted == False).first()
        if not quotation:
            raise PLMException(code=20404, message="报价单不存在")
        return quotation

    def list_quotations(
        self,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[Quotation], int]:
        """分页查询报价单"""
        query = db.query(Quotation).filter(Quotation.is_deleted == False)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    Quotation.quotation_no.ilike(kw),
                    Quotation.title.ilike(kw),
                    Quotation.customer_name.ilike(kw),
                    Quotation.proposal_no.ilike(kw),
                )
            )
        if status:
            query = query.filter(Quotation.status == status)
        if customer_id:
            query = query.filter(Quotation.customer_id == customer_id)

        total = query.count()
        items = query.order_by(Quotation.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def send_quotation(self, db: Session, quotation_id: int, current_user: User) -> Quotation:
        """发送报价给客户（进入商务谈判阶段）"""
        quotation = self.get_quotation(db, quotation_id)
        if quotation.status not in ("DRAFT", "CUSTOMER_REJECTED"):
            raise PLMException(code=20400, message=f"报价单当前状态为[{quotation.status}]，不可执行发送")

        quotation.status = "SENT"
        quotation.updated_by = current_user.username if current_user else None
        quotation.updated_at = datetime.now()
        db.commit()
        db.refresh(quotation)
        logger.info(f"报价单已发送客户: {quotation.quotation_no}")
        return quotation

    def record_customer_feedback(
        self,
        db: Session,
        quotation_id: int,
        feedback: QuotationFeedbackRequest,
        current_user: User,
    ) -> Quotation:
        """客户满意度反馈（满意接受 / 驳回调价）"""
        quotation = self.get_quotation(db, quotation_id)
        if quotation.status not in ("SENT", "DRAFT"):
            raise PLMException(code=20400, message=f"报价单当前状态为[{quotation.status}]，不可录入客户满意反馈")

        if feedback.is_accepted:
            # 用户满意确认！
            quotation.status = "CUSTOMER_ACCEPTED"
            quotation.accepted_at = datetime.now()
            quotation.customer_feedback = feedback.feedback or "客户已明确认可技术方案与商务报价条款，同意签署技术协议。"
            logger.info(f"用户满意确认通过！报价单: {quotation.quotation_no}，可立即转化为技术协议！")
        else:
            quotation.status = "CUSTOMER_REJECTED"
            quotation.customer_feedback = feedback.feedback or "客户要求进一步核减成本或调整部分工况配置。"

        quotation.updated_by = current_user.username if current_user else None
        quotation.updated_at = datetime.now()
        db.commit()
        db.refresh(quotation)
        return quotation

    # ==================== 5. 用户满意后转化为技术协议 (Convert to Agreement) ====================

    def convert_to_technical_agreement(
        self,
        db: Session,
        quotation_id: int,
        current_user: User,
    ) -> TechnicalAgreement:
        """
        用户满意后转化为技术协议核心方法:
        1. 必须是客户满意接受 (CUSTOMER_ACCEPTED) 状态；
        2. 继承方案的工况技术参数（压力、介质、流量、驱动等）；
        3. 继承报价单的供货范围与价格明细；
        4. 生成编号为 TA-YYYY-NNN 的正式技术协议；
        5. 将报价单与方案状态更新为 CONVERTED。
        """
        quotation = self.get_quotation(db, quotation_id)
        if quotation.status != "CUSTOMER_ACCEPTED":
            raise PLMException(
                code=20400,
                message=f"报价单当前状态为[{quotation.status}]，只有在【用户满意确认】(CUSTOMER_ACCEPTED)后方能转化为技术协议！"
            )

        # 检索方案以提取关键工况指标
        proposal = None
        technical_params: Dict[str, Any] = {}
        if quotation.proposal_id:
            proposal = db.query(SolutionProposal).filter(SolutionProposal.id == quotation.proposal_id).first()
            if proposal:
                technical_params = {
                    "target_device_type": proposal.target_device_type,
                    "pressure_rating": proposal.pressure_rating,
                    "medium": proposal.medium,
                    "flow_rate": proposal.flow_rate,
                    "temperature_range": proposal.temperature_range,
                    "drive_mode": proposal.drive_mode,
                    "control_system": proposal.control_system,
                    "explosion_proof": proposal.explosion_proof,
                    "technical_summary": proposal.technical_summary,
                }

        # 提取供货范围
        scope_of_supply: List[Dict[str, Any]] = []
        if quotation.items:
            for it in quotation.items:
                scope_of_supply.append({
                    "item_name": it.get("item_name"),
                    "spec": it.get("spec"),
                    "qty": it.get("qty", 1),
                    "unit": it.get("unit", "台"),
                    "category": "MAIN_EQUIPMENT",
                    "is_wear_part": False,
                })
        else:
            scope_of_supply.append({
                "item_name": proposal.target_device_type if proposal and proposal.target_device_type else quotation.title,
                "spec": proposal.pressure_rating if proposal else "按定制规格",
                "qty": 1,
                "unit": "台",
                "category": "MAIN_EQUIPMENT",
                "is_wear_part": False,
            })

        agreement_no = self.generate_agreement_no(db)
        title = f"{quotation.customer_name} {technical_params.get('target_device_type') or quotation.title} 供货技术协议书"

        acceptance_criteria = (
            f"1. 额定工作压力检验: 试验压力达到 {technical_params.get('pressure_rating') or '协议指标'}，连续保压 30 分钟无压降无泄漏；\n"
            f"2. 试验介质适配性: 满足 {technical_params.get('medium') or '洁净水/指定介质'} 工况；\n"
            f"3. 自动化控制测试: 计算机与PLC数据采集控制响应时间 <= 100ms，保压曲线自动归档记录；\n"
            f"4. 安全联锁保护: 超压 105% 自动声光报警并快速泄压切断。"
        )

        doc_deliverables = (
            "1. 产品出厂检验合格证与材质证明书 (1份原件)；\n"
            "2. 压力检测与保压打压试验出厂曲线报告 (1份)；\n"
            "3. 机械总图、管路原理图与电气原理图 (随箱附赠 CAD/PDF)；\n"
            "4. 用户操作与维护使用说明书 (中文 2本)。"
        )

        agreement = TechnicalAgreement(
            agreement_no=agreement_no,
            title=title,
            customer_id=quotation.customer_id,
            customer_name=quotation.customer_name,
            proposal_id=quotation.proposal_id,
            proposal_no=quotation.proposal_no,
            quotation_id=quotation.id,
            quotation_no=quotation.quotation_no,
            version="V1.0",
            status="DRAFT",
            technical_params=technical_params,
            acceptance_criteria=acceptance_criteria,
            scope_of_supply=scope_of_supply,
            doc_deliverables=doc_deliverables,
            warranty_period_months=12,
            service_commitment="提供 7x24 小时技术支持，现场故障报修 2 小时响应，48 小时内技术工程师到达现场保障。",
            notes=f"由客户满意报价单 [{quotation.quotation_no}] 自动转化生成，合同报价总金额 ¥{quotation.total_quote_price:,.2f}",
            created_by=current_user.username if current_user else None,
        )
        db.add(agreement)

        # 标记报价单与方案状态为 CONVERTED
        quotation.status = "CONVERTED"
        if proposal:
            proposal.status = "CONVERTED"

        db.commit()
        db.refresh(agreement)
        logger.info(f"成功将客户满意报价单转化为技术协议: {agreement.agreement_no} - {agreement.title}")
        return agreement

    # ==================== 6. 技术协议管理与生效 (Technical Agreement) ====================

    def update_agreement(self, db: Session, agreement_id: int, data: TechnicalAgreementUpdate, current_user: User) -> TechnicalAgreement:
        """更新技术协议条款"""
        agreement = db.query(TechnicalAgreement).filter(TechnicalAgreement.id == agreement_id, TechnicalAgreement.is_deleted == False).first()
        if not agreement:
            raise PLMException(code=20404, message="技术协议不存在")
        if agreement.status in ("SIGNED_EFFECTIVE", "SUPERSEDED"):
            raise PLMException(code=20400, message="已签署生效的技术协议不可直接修改")

        update_dict = data.model_dump(exclude_unset=True)
        for field, val in update_dict.items():
            setattr(agreement, field, val)

        agreement.updated_by = current_user.username if current_user else None
        agreement.updated_at = datetime.now()
        db.commit()
        db.refresh(agreement)
        return agreement

    def get_agreement(self, db: Session, agreement_id: int) -> TechnicalAgreement:
        """获取技术协议详情"""
        agreement = db.query(TechnicalAgreement).filter(TechnicalAgreement.id == agreement_id, TechnicalAgreement.is_deleted == False).first()
        if not agreement:
            raise PLMException(code=20404, message="技术协议不存在")
        return agreement

    def list_agreements(
        self,
        db: Session,
        keyword: Optional[str] = None,
        status: Optional[str] = None,
        customer_id: Optional[int] = None,
        page: int = 1,
        size: int = 20,
    ) -> Tuple[List[TechnicalAgreement], int]:
        """分页查询技术协议"""
        query = db.query(TechnicalAgreement).filter(TechnicalAgreement.is_deleted == False)
        if keyword:
            kw = f"%{keyword.strip()}%"
            query = query.filter(
                or_(
                    TechnicalAgreement.agreement_no.ilike(kw),
                    TechnicalAgreement.title.ilike(kw),
                    TechnicalAgreement.customer_name.ilike(kw),
                    TechnicalAgreement.quotation_no.ilike(kw),
                    TechnicalAgreement.proposal_no.ilike(kw),
                )
            )
        if status:
            query = query.filter(TechnicalAgreement.status == status)
        if customer_id:
            query = query.filter(TechnicalAgreement.customer_id == customer_id)

        total = query.count()
        items = query.order_by(TechnicalAgreement.id.desc()).offset((page - 1) * size).limit(size).all()
        return items, total

    def sign_agreement(
        self,
        db: Session,
        agreement_id: int,
        sign_data: TechnicalAgreementSignRequest,
        current_user: User,
    ) -> TechnicalAgreement:
        """双方签字盖章生效"""
        agreement = self.get_agreement(db, agreement_id)
        if agreement.status == "SIGNED_EFFECTIVE":
            raise PLMException(code=20400, message="该技术协议已完成签署生效！")

        agreement.status = "SIGNED_EFFECTIVE"
        agreement.sign_date = sign_data.sign_date or date.today()
        agreement.effective_date = sign_data.effective_date or date.today()
        agreement.our_signatory = sign_data.our_signatory
        agreement.customer_signatory = sign_data.customer_signatory
        if sign_data.attachments:
            agreement.attachments = sign_data.attachments

        agreement.updated_by = current_user.username if current_user else None
        agreement.updated_at = datetime.now()
        db.commit()
        db.refresh(agreement)
        logger.info(f"技术协议正式签署生效: {agreement.agreement_no}")
        return agreement

    def convert_to_sales_order(
        self,
        db: Session,
        agreement_id: int,
        order_data: AgreementConvertToOrderRequest,
        current_user: User,
    ) -> SalesOrder:
        """
        已生效的技术协议一键转化/创建非标销售订单：
        1. 协议必须处于 SIGNED_EFFECTIVE 状态；
        2. 自动生成订单编号 SO-YYYY-NNN；
        3. 绑定 technical_agreement_id 与 technical_agreement_no；
        4. 自动继承技术协议的技术交底内容至 sales_notice_notes；
        5. 回填协议中的 sales_order_id 与 sales_order_no。
        """
        agreement = self.get_agreement(db, agreement_id)
        if agreement.status != "SIGNED_EFFECTIVE":
            raise PLMException(code=20400, message=f"技术协议当前为[{agreement.status}]状态，必须签署生效后方可生成销售订单！")
        if agreement.sales_order_id:
            raise PLMException(code=20400, message=f"该技术协议已关联销售订单 [{agreement.sales_order_no}]，不可重复生成！")

        # 报价单获取金额
        total_amount = 0.0
        quotation = None
        if agreement.quotation_id:
            quotation = db.query(Quotation).filter(Quotation.id == agreement.quotation_id).first()
            if quotation:
                total_amount = quotation.total_quote_price or 0.0

        # 生成销售订单编号
        year = datetime.now().year
        prefix = f"SO-{year}-"
        last_so = (
            db.query(SalesOrder)
            .filter(SalesOrder.order_no.like(f"{prefix}%"))
            .order_by(SalesOrder.order_no.desc())
            .first()
        )
        if last_so and last_so.order_no:
            try:
                seq = int(last_so.order_no.split("-")[-1]) + 1
            except Exception:
                seq = 1
        else:
            seq = 1
        order_no = f"{prefix}{seq:03d}"

        promise_date = order_data.promise_date or (date.today() + timedelta(days=45))

        tech_notes = (
            f"【基于技术协议 {agreement.agreement_no} 的交底与要求】\n"
            f"设备名称: {agreement.title}\n"
            f"额定压力: {agreement.technical_params.get('pressure_rating') if agreement.technical_params else '见协议'}\n"
            f"工作介质: {agreement.technical_params.get('medium') if agreement.technical_params else '见协议'}\n"
            f"验收标准: {agreement.acceptance_criteria}\n"
            f"供货范围: 共包含 {len(agreement.scope_of_supply or [])} 项设备与附件清单"
        )

        sales_order = SalesOrder(
            order_no=order_no,
            customer_id=agreement.customer_id,
            customer_name=agreement.customer_name,
            order_type=order_data.order_type or "T",
            status="DRAFT",
            sign_date=agreement.sign_date or date.today(),
            promise_date=promise_date,
            total_amount=total_amount,
            tax_rate=0.13,
            notes=f"由生效技术协议 [{agreement.agreement_no}] 一键转化生成",
            contract_no=agreement.agreement_no,
            salesperson_id=current_user.id if current_user else None,
            salesperson_name=order_data.salesperson_name or (current_user.name if current_user else "销售工程师"),
            technical_agreement_id=agreement.id,
            technical_agreement_no=agreement.agreement_no,
            sales_notice_notes=tech_notes,
            created_by=current_user.username if current_user else None,
        )
        db.add(sales_order)
        db.flush()

        # 回填到技术协议
        agreement.sales_order_id = sales_order.id
        agreement.sales_order_no = sales_order.order_no

        db.commit()
        db.refresh(sales_order)
        db.refresh(agreement)
        logger.info(f"技术协议已成功转化为销售订单: {sales_order.order_no}, 协议: {agreement.agreement_no}")
        return sales_order


sales_proposal_service = SalesProposalService()
