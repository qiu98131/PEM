"""add_sales_proposal_review_quotation_and_tech_agreement

Revision ID: 4ad5636ea15b
Revises: 46fe801ecd41
Create Date: 2026-09-18 14:08:16.076310

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '4ad5636ea15b'
down_revision: Union[str, None] = '46fe801ecd41'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 方案制作主表
    op.create_table(
        'mm_erp_solution_proposal',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('proposal_no', sa.String(length=50), nullable=False, comment='方案编号 (如 SOL-2026-001)'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='方案主题/名称'),
        sa.Column('customer_id', sa.BigInteger(), nullable=True, comment='关联客户主档ID'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户名称快照'),
        sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='方案版本号'),
        sa.Column('status', sa.String(length=30), server_default='DRAFT', nullable=False, comment='状态: DRAFT, REVIEWING, APPROVED, REJECTED, QUOTED, CONVERTED'),
        sa.Column('author_id', sa.BigInteger(), nullable=True, comment='方案编制人ID'),
        sa.Column('author_name', sa.String(length=50), nullable=True, comment='编制人姓名'),
        sa.Column('lead_time_days', sa.Integer(), server_default='45', nullable=True, comment='预估制造交期(天)'),
        sa.Column('budget_amount', sa.Float(), server_default='0.0', nullable=True, comment='客户预算/预估投资(元)'),
        sa.Column('target_device_type', sa.String(length=100), nullable=True, comment='目标装备型号/类别 (如 超高压气体增压试验机)'),
        sa.Column('pressure_rating', sa.String(length=50), nullable=True, comment='额定/最高工作压力 (如 140MPa)'),
        sa.Column('medium', sa.String(length=50), nullable=True, comment='工作介质 (如 洁净水/液压油/氮气)'),
        sa.Column('flow_rate', sa.String(length=50), nullable=True, comment='额定流量 (如 5.5 L/min)'),
        sa.Column('temperature_range', sa.String(length=50), nullable=True, comment='工作温度范围 (如 -40℃ ~ +120℃)'),
        sa.Column('drive_mode', sa.String(length=50), nullable=True, comment='驱动方式 (如 气动驱动/伺服电动/液压驱动)'),
        sa.Column('control_system', sa.String(length=50), nullable=True, comment='控制系统 (如 PLC+上位工控机/自动化触控屏)'),
        sa.Column('explosion_proof', sa.Boolean(), server_default='false', nullable=False, comment='是否防爆'),
        sa.Column('technical_summary', sa.Text(), nullable=True, comment='技术方案概述与工艺技术路线'),
        sa.Column('configurations', sa.JSON(), nullable=True, comment='拟选核心组件配置清单'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='技术方案附件列表'),
        sa.Column('notes', sa.Text(), nullable=True, comment='商务或特殊要求说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['author_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['customer_id'], ['mm_erp_customer.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_solution_proposal_id'), 'mm_erp_solution_proposal', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_solution_proposal_proposal_no'), 'mm_erp_solution_proposal', ['proposal_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_solution_proposal_customer_id'), 'mm_erp_solution_proposal', ['customer_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_solution_proposal_status'), 'mm_erp_solution_proposal', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_solution_proposal_is_deleted'), 'mm_erp_solution_proposal', ['is_deleted'], unique=False)

    # 2. 方案评审表
    op.create_table(
        'mm_erp_proposal_review',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('proposal_id', sa.BigInteger(), nullable=False, comment='关联方案ID'),
        sa.Column('reviewer_id', sa.BigInteger(), nullable=True, comment='评审人ID'),
        sa.Column('reviewer_name', sa.String(length=50), nullable=False, comment='评审人姓名'),
        sa.Column('dept_name', sa.String(length=50), nullable=False, comment='评审部门'),
        sa.Column('review_result', sa.String(length=20), server_default='APPROVED', nullable=False, comment='评审结论: APPROVED, REJECTED, REVISE'),
        sa.Column('feasibility_score', sa.Integer(), server_default='90', nullable=False, comment='综合可行性评分 (0-100)'),
        sa.Column('delivery_assessment', sa.String(length=50), server_default='FEASIBLE', nullable=True, comment='交期评估'),
        sa.Column('tech_risks', sa.Text(), nullable=True, comment='技术与工艺难点及风险点'),
        sa.Column('cost_risks', sa.Text(), nullable=True, comment='采购与制造成本风险点'),
        sa.Column('comment', sa.Text(), nullable=True, comment='综合评审意见'),
        sa.Column('reviewed_at', sa.DateTime(), server_default=sa.func.now(), nullable=False, comment='评审签署时间'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['proposal_id'], ['mm_erp_solution_proposal.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['reviewer_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_proposal_review_id'), 'mm_erp_proposal_review', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_proposal_review_proposal_id'), 'mm_erp_proposal_review', ['proposal_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_proposal_review_is_deleted'), 'mm_erp_proposal_review', ['is_deleted'], unique=False)

    # 3. 方案报价单表
    op.create_table(
        'mm_erp_quotation',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('quotation_no', sa.String(length=50), nullable=False, comment='报价单号 (如 QT-2026-001)'),
        sa.Column('proposal_id', sa.BigInteger(), nullable=True, comment='关联方案ID'),
        sa.Column('proposal_no', sa.String(length=50), nullable=True, comment='关联方案编号快照'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='报价单主题'),
        sa.Column('customer_id', sa.BigInteger(), nullable=True, comment='客户主档ID'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户名称快照'),
        sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='报价版本'),
        sa.Column('status', sa.String(length=30), server_default='DRAFT', nullable=False, comment='状态: DRAFT, SENT, CUSTOMER_ACCEPTED, CUSTOMER_REJECTED, CONVERTED, EXPIRED'),
        sa.Column('salesperson_id', sa.BigInteger(), nullable=True, comment='销售负责人ID'),
        sa.Column('salesperson_name', sa.String(length=50), nullable=True, comment='销售负责人姓名'),
        sa.Column('validity_days', sa.Integer(), server_default='30', nullable=False, comment='报价有效期(天)'),
        sa.Column('expiry_date', sa.Date(), nullable=True, comment='报价失效日期'),
        sa.Column('delivery_cycle_days', sa.Integer(), server_default='45', nullable=False, comment='承诺制造交期(天)'),
        sa.Column('material_cost', sa.Float(), server_default='0.0', nullable=False, comment='原材料及核心外购件成本'),
        sa.Column('manufacturing_cost', sa.Float(), server_default='0.0', nullable=False, comment='机加自制加工费'),
        sa.Column('outsource_cost', sa.Float(), server_default='0.0', nullable=False, comment='工序外协与热表处理费'),
        sa.Column('assembly_test_cost', sa.Float(), server_default='0.0', nullable=False, comment='装配调试与出厂检验费'),
        sa.Column('dev_design_cost', sa.Float(), server_default='0.0', nullable=False, comment='专项研发与设计费'),
        sa.Column('shipping_cost', sa.Float(), server_default='0.0', nullable=False, comment='包装运输与现场就位费'),
        sa.Column('total_cost', sa.Float(), server_default='0.0', nullable=False, comment='核算成本合计'),
        sa.Column('profit_rate', sa.Float(), server_default='0.25', nullable=False, comment='目标毛利率'),
        sa.Column('tax_rate', sa.Float(), server_default='0.13', nullable=False, comment='增值税税率'),
        sa.Column('discount_amount', sa.Float(), server_default='0.0', nullable=False, comment='商务让利优惠金额'),
        sa.Column('total_quote_price', sa.Float(), server_default='0.0', nullable=False, comment='最终含税总报价'),
        sa.Column('payment_terms', sa.Text(), nullable=True, comment='商务付款条件约定'),
        sa.Column('customer_feedback', sa.Text(), nullable=True, comment='客户商务与技术反馈/谈判记录'),
        sa.Column('accepted_at', sa.DateTime(), nullable=True, comment='客户满意确认时间'),
        sa.Column('items', sa.JSON(), nullable=True, comment='报价明细行列表'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='报价书及附件列表'),
        sa.Column('notes', sa.Text(), nullable=True, comment='备注说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['mm_erp_customer.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['proposal_id'], ['mm_erp_solution_proposal.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['salesperson_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_quotation_id'), 'mm_erp_quotation', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_quotation_quotation_no'), 'mm_erp_quotation', ['quotation_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_quotation_proposal_id'), 'mm_erp_quotation', ['proposal_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_quotation_customer_id'), 'mm_erp_quotation', ['customer_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_quotation_status'), 'mm_erp_quotation', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_quotation_is_deleted'), 'mm_erp_quotation', ['is_deleted'], unique=False)

    # 4. 技术协议表
    op.create_table(
        'mm_erp_technical_agreement',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('agreement_no', sa.String(length=50), nullable=False, comment='技术协议编号 (如 TA-2026-001)'),
        sa.Column('title', sa.String(length=150), nullable=False, comment='技术协议名称'),
        sa.Column('customer_id', sa.BigInteger(), nullable=True, comment='客户主档ID'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户名称快照'),
        sa.Column('proposal_id', sa.BigInteger(), nullable=True, comment='关联方案ID'),
        sa.Column('proposal_no', sa.String(length=50), nullable=True, comment='方案编号快照'),
        sa.Column('quotation_id', sa.BigInteger(), nullable=True, comment='关联报价单ID'),
        sa.Column('quotation_no', sa.String(length=50), nullable=True, comment='报价单号快照'),
        sa.Column('sales_order_id', sa.BigInteger(), nullable=True, comment='关联后续生成的销售订单ID'),
        sa.Column('sales_order_no', sa.String(length=50), nullable=True, comment='销售订单编号快照'),
        sa.Column('version', sa.String(length=20), server_default='V1.0', nullable=False, comment='协议版本号'),
        sa.Column('status', sa.String(length=30), server_default='DRAFT', nullable=False, comment='状态: DRAFT, UNDER_SIGNING, SIGNED_EFFECTIVE, SUPERSEDED, TERMINATED'),
        sa.Column('technical_params', sa.JSON(), nullable=True, comment='核心工况与设计技术参数集快照'),
        sa.Column('acceptance_criteria', sa.Text(), nullable=True, comment='验收标准与检测试验规范'),
        sa.Column('scope_of_supply', sa.JSON(), nullable=True, comment='供货范围与备件清单'),
        sa.Column('doc_deliverables', sa.Text(), nullable=True, comment='随机交付技术文件清单'),
        sa.Column('warranty_period_months', sa.Integer(), server_default='12', nullable=False, comment='质量保证期(月)'),
        sa.Column('service_commitment', sa.Text(), nullable=True, comment='售后服务承诺与故障响应时限'),
        sa.Column('sign_date', sa.Date(), nullable=True, comment='双方签署日期'),
        sa.Column('effective_date', sa.Date(), nullable=True, comment='协议正式生效日期'),
        sa.Column('our_signatory', sa.String(length=50), nullable=True, comment='我方签署代表姓名'),
        sa.Column('customer_signatory', sa.String(length=50), nullable=True, comment='客户签署代表姓名'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='协议正式签字盖章件附件列表'),
        sa.Column('notes', sa.Text(), nullable=True, comment='补充协议说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['customer_id'], ['mm_erp_customer.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['proposal_id'], ['mm_erp_solution_proposal.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['quotation_id'], ['mm_erp_quotation.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['sales_order_id'], ['mm_erp_sales_order.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_technical_agreement_id'), 'mm_erp_technical_agreement', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_agreement_no'), 'mm_erp_technical_agreement', ['agreement_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_technical_agreement_customer_id'), 'mm_erp_technical_agreement', ['customer_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_proposal_id'), 'mm_erp_technical_agreement', ['proposal_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_quotation_id'), 'mm_erp_technical_agreement', ['quotation_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_sales_order_id'), 'mm_erp_technical_agreement', ['sales_order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_status'), 'mm_erp_technical_agreement', ['status'], unique=False)
    op.create_index(op.f('ix_mm_erp_technical_agreement_is_deleted'), 'mm_erp_technical_agreement', ['is_deleted'], unique=False)

    # 5. 扩展 mm_erp_sales_order 增加技术协议外键与编号
    op.add_column('mm_erp_sales_order', sa.Column('technical_agreement_id', sa.BigInteger(), nullable=True, comment='关联合同技术协议ID'))
    op.add_column('mm_erp_sales_order', sa.Column('technical_agreement_no', sa.String(length=50), nullable=True, comment='技术协议编号快照'))
    op.create_foreign_key('fk_mm_erp_sales_order_tech_agreement', 'mm_erp_sales_order', 'mm_erp_technical_agreement', ['technical_agreement_id'], ['id'], ondelete='SET NULL')
    op.create_index(op.f('ix_mm_erp_sales_order_technical_agreement_id'), 'mm_erp_sales_order', ['technical_agreement_id'], unique=False)


def downgrade() -> None:
    op.drop_constraint('fk_mm_erp_sales_order_tech_agreement', 'mm_erp_sales_order', type_='foreignkey')
    op.drop_index(op.f('ix_mm_erp_sales_order_technical_agreement_id'), table_name='mm_erp_sales_order')
    op.drop_column('mm_erp_sales_order', 'technical_agreement_no')
    op.drop_column('mm_erp_sales_order', 'technical_agreement_id')

    op.drop_table('mm_erp_technical_agreement')
    op.drop_table('mm_erp_quotation')
    op.drop_table('mm_erp_proposal_review')
    op.drop_table('mm_erp_solution_proposal')
