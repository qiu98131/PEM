"""phase3_m1_erp_ord_sales_order_and_job

Revision ID: 8f37e2ab9012
Revises: 7e26d1be457b
Create Date: 2026-09-11 14:06:00.000000

三期第二阶段（非标销售订单管理与 T 号唯一签发 ERP-ORD）：
1. 在项目表 mm_erp_project 扩充非标作业号台账属性 (job_no, job_type, seq_no, yy, sales_order_id, pnl_close_date)；
2. 创建销售订单抬头表 mm_erp_sales_order；
3. 创建销售订单行表 mm_erp_sales_order_line；
4. 创建销售订单交付计划行表 mm_erp_so_schedule。
"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '8f37e2ab9012'
down_revision: Union[str, None] = '7e26d1be457b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建销售订单抬头表 mm_erp_sales_order
    op.create_table(
        'mm_erp_sales_order',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('order_no', sa.String(length=50), nullable=False, comment='订单编号 (如 SO-2026-001)'),
        sa.Column('customer_id', sa.BigInteger(), nullable=True, comment='客户主档ID'),
        sa.Column('customer_name', sa.String(length=100), nullable=False, comment='客户名称快照'),
        sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号 (T26012/P26012，confirm原子签发)'),
        sa.Column('project_id', sa.BigInteger(), nullable=True, comment='关联作业号台账/项目ID'),
        sa.Column('order_type', sa.String(length=20), nullable=False, server_default='T', comment='订单类型: T(非标整机), P(非标配件), STD(标准品), PROTOTYPE(样机试制)'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='DRAFT', comment='状态: DRAFT, IN_REVIEW, CONFIRMED, IN_PRODUCTION, DELIVERED, CLOSED, CANCELLED'),
        sa.Column('sign_date', sa.Date(), nullable=True, comment='合同签订日期'),
        sa.Column('promise_date', sa.Date(), nullable=True, comment='整体承诺交期'),
        sa.Column('total_amount', sa.Float(), nullable=False, server_default='0.0', comment='合同总金额(含税)'),
        sa.Column('tax_rate', sa.Float(), nullable=False, server_default='0.13', comment='增值税税率'),
        sa.Column('flow_instance_id', sa.BigInteger(), nullable=True, comment='关联审批流实例ID'),
        sa.Column('notes', sa.Text(), nullable=True, comment='订单技术与商务备注'),
        sa.ForeignKeyConstraint(['customer_id'], ['mm_erp_customer.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['project_id'], ['mm_erp_project.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_sales_order_id'), 'mm_erp_sales_order', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_is_deleted'), 'mm_erp_sales_order', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_order_no'), 'mm_erp_sales_order', ['order_no'], unique=True)
    op.create_index(op.f('ix_mm_erp_sales_order_customer_id'), 'mm_erp_sales_order', ['customer_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_job_no'), 'mm_erp_sales_order', ['job_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_project_id'), 'mm_erp_sales_order', ['project_id'], unique=False)

    # 2. 在项目表 mm_erp_project 中扩充非标作业号台账字段
    op.add_column('mm_erp_project', sa.Column('job_no', sa.String(length=20), nullable=True, comment='非标作业号 (T26012/P26012，全局唯一)'))
    op.add_column('mm_erp_project', sa.Column('job_type', sa.String(length=10), nullable=True, server_default='T', comment='作业号类型: T(整机), P(配件)'))
    op.add_column('mm_erp_project', sa.Column('seq_no', sa.Integer(), nullable=True, comment='当年度自增流水序号 (如 12)'))
    op.add_column('mm_erp_project', sa.Column('yy', sa.Integer(), nullable=True, comment='两位年份 (如 26 代表 2026 年)'))
    op.add_column('mm_erp_project', sa.Column('sales_order_id', sa.BigInteger(), nullable=True, comment='关联销售订单ID'))
    op.add_column('mm_erp_project', sa.Column('pnl_close_date', sa.Date(), nullable=True, comment='成本与损益结项关账日期'))
    op.create_index(op.f('ix_mm_erp_project_job_no'), 'mm_erp_project', ['job_no'], unique=True)
    op.create_foreign_key('fk_project_sales_order', 'mm_erp_project', 'mm_erp_sales_order', ['sales_order_id'], ['id'], ondelete='SET NULL')

    # 3. 创建销售订单行表 mm_erp_sales_order_line
    op.create_table(
        'mm_erp_sales_order_line',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('order_id', sa.BigInteger(), nullable=False, comment='所属销售订单ID'),
        sa.Column('line_no', sa.Integer(), nullable=False, server_default='1', comment='行项目序号 (如 1, 2, 3)'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='物料主档ID'),
        sa.Column('material_code', sa.String(length=50), nullable=False, comment='物料编码快照'),
        sa.Column('material_name', sa.String(length=100), nullable=False, comment='物料名称快照'),
        sa.Column('spec', sa.String(length=100), nullable=True, comment='规格型号快照'),
        sa.Column('bom_id', sa.BigInteger(), nullable=True, comment='关联绑定的制造BOM ID'),
        sa.Column('qty', sa.Float(), nullable=False, server_default='1.0', comment='订购数量'),
        sa.Column('unit', sa.String(length=20), nullable=False, server_default='台', comment='单位'),
        sa.Column('unit_price', sa.Float(), nullable=False, server_default='0.0', comment='含税单价'),
        sa.Column('tax_rate', sa.Float(), nullable=False, server_default='0.13', comment='增值税税率'),
        sa.Column('amount', sa.Float(), nullable=False, server_default='0.0', comment='行含税总金额'),
        sa.Column('is_closed', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='行是否关闭'),
        sa.Column('notes', sa.Text(), nullable=True, comment='行备注说明'),
        sa.ForeignKeyConstraint(['bom_id'], ['mm_plm_bom_header.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_sales_order_line_id'), 'mm_erp_sales_order_line', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_line_is_deleted'), 'mm_erp_sales_order_line', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_line_order_id'), 'mm_erp_sales_order_line', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_line_material_id'), 'mm_erp_sales_order_line', ['material_id'], unique=False)

    # 4. 创建销售订单交付计划行表 mm_erp_so_schedule
    op.create_table(
        'mm_erp_so_schedule',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('order_id', sa.BigInteger(), nullable=False, comment='所属销售订单ID'),
        sa.Column('line_id', sa.BigInteger(), nullable=False, comment='所属订单行ID'),
        sa.Column('set_no', sa.String(length=20), nullable=False, server_default='-01', comment='台套序号: -01, -02 等'),
        sa.Column('qty', sa.Float(), nullable=False, server_default='1.0', comment='本批计划交付数量'),
        sa.Column('promise_date', sa.Date(), nullable=False, comment='本批承诺交期'),
        sa.Column('shipped_qty', sa.Float(), nullable=False, server_default='0.0', comment='已发货交付数量'),
        sa.Column('status', sa.String(length=30), nullable=False, server_default='PENDING', comment='状态: PENDING(待排产), PLANNED(已纳入MPS), IN_PRODUCTION(生产中), SHIPPED(已发货)'),
        sa.Column('notes', sa.Text(), nullable=True, comment='分批发运说明'),
        sa.ForeignKeyConstraint(['line_id'], ['mm_erp_sales_order_line.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['order_id'], ['mm_erp_sales_order.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_erp_so_schedule_id'), 'mm_erp_so_schedule', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_so_schedule_is_deleted'), 'mm_erp_so_schedule', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_so_schedule_order_id'), 'mm_erp_so_schedule', ['order_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_so_schedule_line_id'), 'mm_erp_so_schedule', ['line_id'], unique=False)


def downgrade() -> None:
    # 4. 删除交付计划行表
    op.drop_index(op.f('ix_mm_erp_so_schedule_line_id'), table_name='mm_erp_so_schedule')
    op.drop_index(op.f('ix_mm_erp_so_schedule_order_id'), table_name='mm_erp_so_schedule')
    op.drop_index(op.f('ix_mm_erp_so_schedule_is_deleted'), table_name='mm_erp_so_schedule')
    op.drop_index(op.f('ix_mm_erp_so_schedule_id'), table_name='mm_erp_so_schedule')
    op.drop_table('mm_erp_so_schedule')

    # 3. 删除订单行表
    op.drop_index(op.f('ix_mm_erp_sales_order_line_material_id'), table_name='mm_erp_sales_order_line')
    op.drop_index(op.f('ix_mm_erp_sales_order_line_order_id'), table_name='mm_erp_sales_order_line')
    op.drop_index(op.f('ix_mm_erp_sales_order_line_is_deleted'), table_name='mm_erp_sales_order_line')
    op.drop_index(op.f('ix_mm_erp_sales_order_line_id'), table_name='mm_erp_sales_order_line')
    op.drop_table('mm_erp_sales_order_line')

    # 2. 移除项目表外键与扩充字段
    op.drop_constraint('fk_project_sales_order', 'mm_erp_project', type_='foreignkey')
    op.drop_index(op.f('ix_mm_erp_project_job_no'), table_name='mm_erp_project')
    op.drop_column('mm_erp_project', 'pnl_close_date')
    op.drop_column('mm_erp_project', 'sales_order_id')
    op.drop_column('mm_erp_project', 'yy')
    op.drop_column('mm_erp_project', 'seq_no')
    op.drop_column('mm_erp_project', 'job_type')
    op.drop_column('mm_erp_project', 'job_no')

    # 1. 删除销售订单抬头表
    op.drop_index(op.f('ix_mm_erp_sales_order_project_id'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_job_no'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_customer_id'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_order_no'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_is_deleted'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_id'), table_name='mm_erp_sales_order')
    op.drop_table('mm_erp_sales_order')
