"""add_tech_notice_and_long_lead_items

Revision ID: 7d79bb54a00f
Revises: cb2190cdc3c9
Create Date: 2026-09-14 17:14:13.287486

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7d79bb54a00f'
down_revision: Union[str, None] = 'cb2190cdc3c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'mm_plm_tech_notice',
        sa.Column('notice_no', sa.String(length=50), nullable=False, comment='技术通知单编号 (如 T26012J-01, P26012J-01)'),
        sa.Column('job_no', sa.String(length=20), nullable=False, comment='所属非标作业号 (如 T26012, P26012)'),
        sa.Column('order_id', sa.BigInteger(), nullable=True, comment='关联销售订单ID'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联项目台账ID'),
        sa.Column('dept_type', sa.String(length=20), nullable=False, comment='出具部门类型: MECH(技术部机械设计), AUTO(技术中心自动化设计)'),
        sa.Column('dept_name', sa.String(length=50), nullable=False, comment='部门名称快照'),
        sa.Column('designer_id', sa.BigInteger(), nullable=True, comment='编制/主责设计师ID'),
        sa.Column('designer_name', sa.String(length=50), nullable=True, comment='设计师姓名快照'),
        sa.Column('title', sa.String(length=200), nullable=False, comment='技术通知单标题'),
        sa.Column('notice_type', sa.String(length=30), nullable=False, comment='通知类型: LONG_LEAD(长周期物品采购), DESIGN_CHANGE(设计答疑变更), SPECIAL_CRAFT(特种工艺外协)'),
        sa.Column('seq_no', sa.Integer(), nullable=False, comment='当前作业号下流水批次序号 (如 1 对应 J-01)'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='状态: DRAFT(草稿), IN_REVIEW(审核中), APPROVED(已核准/已下发采购), REJECTED(已驳回)'),
        sa.Column('urgency_level', sa.String(length=20), nullable=False, comment='紧急程度: NORMAL(普通), URGENT(紧迫), TOP_URGENT(特急/瓶颈件)'),
        sa.Column('description', sa.Text(), nullable=True, comment='技术通知说明与工艺交底'),
        sa.Column('attachments', sa.JSON(), nullable=True, comment='技术规格书与草图附件 [{name, url, size, uploaded_at}]'),
        sa.Column('approver_id', sa.BigInteger(), nullable=True, comment='审核人ID'),
        sa.Column('approver_name', sa.String(length=50), nullable=True, comment='审核人姓名'),
        sa.Column('approval_time', sa.DateTime(), nullable=True, comment='审核通过/驳回时间'),
        sa.Column('approval_comment', sa.Text(), nullable=True, comment='审核审批意见'),
        sa.Column('dingtalk_todo_id', sa.String(length=100), nullable=True, comment='主管审批钉钉待办任务ID'),
        sa.Column('purchase_dingtalk_todo_id', sa.String(length=100), nullable=True, comment='物保部采购钉钉待办任务ID'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['approver_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['designer_id'], ['mm_base_user.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_tech_notice_designer_id'), 'mm_plm_tech_notice', ['designer_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_dingtalk_todo_id'), 'mm_plm_tech_notice', ['dingtalk_todo_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_id'), 'mm_plm_tech_notice', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_is_deleted'), 'mm_plm_tech_notice', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_job_no'), 'mm_plm_tech_notice', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_notice_no'), 'mm_plm_tech_notice', ['notice_no'], unique=True)
    op.create_index(op.f('ix_mm_plm_tech_notice_order_id'), 'mm_plm_tech_notice', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_project_id'), 'mm_plm_tech_notice', ['project_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_purchase_dingtalk_todo_id'), 'mm_plm_tech_notice', ['purchase_dingtalk_todo_id'], unique=False)

    op.create_table(
        'mm_plm_tech_notice_item',
        sa.Column('notice_id', sa.BigInteger(), nullable=False, comment='所属技术通知单ID'),
        sa.Column('item_no', sa.Integer(), nullable=False, comment='行序号 (1, 2, 3...)'),
        sa.Column('item_code', sa.String(length=50), nullable=False, comment='物料/零件编码 (如 T26012-JT75.1-1, T26012-JT75.1-1M)'),
        sa.Column('item_name', sa.String(length=100), nullable=False, comment='物品名称'),
        sa.Column('spec', sa.String(length=200), nullable=True, comment='规格型号/材质快照'),
        sa.Column('qty', sa.Float(), nullable=False, comment='提报采购数量'),
        sa.Column('unit', sa.String(length=20), nullable=False, comment='计量单位'),
        sa.Column('is_long_lead', sa.Boolean(), nullable=False, comment='是否属于长周期物资'),
        sa.Column('lead_time_days', sa.Integer(), nullable=True, comment='预计供货采购周期(天)'),
        sa.Column('required_date', sa.Date(), nullable=True, comment='要求到货日期'),
        sa.Column('suggested_supplier', sa.String(length=100), nullable=True, comment='建议供应商/推荐品牌'),
        sa.Column('technical_requirement', sa.Text(), nullable=True, comment='采购技术协议关键参数/质量标准'),
        sa.Column('item_material_id', sa.BigInteger(), nullable=True, comment='关联物料主档ID(可选)'),
        sa.Column('status', sa.String(length=30), nullable=False, comment='采购流转状态: PENDING(待采购), IN_PURCHASE(采购中/已订货), ARRIVED(已到货入库)'),
        sa.Column('purchase_order_no', sa.String(length=50), nullable=True, comment='关联采购订单号(如有)'),
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['item_material_id'], ['mm_plm_item.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['notice_id'], ['mm_plm_tech_notice.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_tech_notice_item_id'), 'mm_plm_tech_notice_item', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_item_is_deleted'), 'mm_plm_tech_notice_item', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_item_item_material_id'), 'mm_plm_tech_notice_item', ['item_material_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_tech_notice_item_notice_id'), 'mm_plm_tech_notice_item', ['notice_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_plm_tech_notice_item_notice_id'), table_name='mm_plm_tech_notice_item')
    op.drop_index(op.f('ix_mm_plm_tech_notice_item_item_material_id'), table_name='mm_plm_tech_notice_item')
    op.drop_index(op.f('ix_mm_plm_tech_notice_item_is_deleted'), table_name='mm_plm_tech_notice_item')
    op.drop_index(op.f('ix_mm_plm_tech_notice_item_id'), table_name='mm_plm_tech_notice_item')
    op.drop_table('mm_plm_tech_notice_item')

    op.drop_index(op.f('ix_mm_plm_tech_notice_purchase_dingtalk_todo_id'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_project_id'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_order_id'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_notice_no'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_job_no'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_is_deleted'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_id'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_dingtalk_todo_id'), table_name='mm_plm_tech_notice')
    op.drop_index(op.f('ix_mm_plm_tech_notice_designer_id'), table_name='mm_plm_tech_notice')
    op.drop_table('mm_plm_tech_notice')
