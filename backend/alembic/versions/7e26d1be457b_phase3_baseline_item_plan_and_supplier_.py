"""phase3_baseline_item_plan_and_supplier_price

Revision ID: 7e26d1be457b
Revises: 2eddc2419a10
Create Date: 2026-09-11 12:28:24.488028

三期第一阶段（计划会签与基线冻结）：
1. 建立供应商报价价格库 mm_erp_supplier_price 表；
2. 在物料版本表 mm_plm_item_revision 扩充 6 个物料计划参数列（采购提前期、制造提前期、MOQ、批量增量、损耗率、通用件标记）。
"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '7e26d1be457b'
down_revision: Union[str, None] = '2eddc2419a10'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建供应商报价价格库表 mm_erp_supplier_price
    op.create_table(
        'mm_erp_supplier_price',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.Column('supplier_id', sa.BigInteger(), nullable=False, comment='关联供应商ID'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='关联物料主档ID'),
        sa.Column('unit_price', sa.Float(), nullable=False, default=0.0, comment='含税采购单价'),
        sa.Column('tax_rate', sa.Float(), nullable=False, default=0.13, comment='增值税率 (如 0.13 代表 13%)'),
        sa.Column('currency', sa.String(length=10), nullable=False, default='CNY', comment='币种 (CNY, USD, EUR)'),
        sa.Column('valid_from', sa.Date(), nullable=True, comment='价格生效起始日期'),
        sa.Column('valid_to', sa.Date(), nullable=True, comment='价格生效截止日期'),
        sa.Column('min_pack_qty', sa.Float(), nullable=False, default=1.0, comment='最小包装量/最小采购批量'),
        sa.Column('lead_time_days', sa.BigInteger(), nullable=True, comment='该供应商承诺交期(天)'),
        sa.Column('source', sa.String(length=50), nullable=True, default='MANUAL', comment='价格来源: CONTRACT(合同锁定), HISTORICAL(近两年成交回填), MANUAL(手工录入), BID(比价中标)'),
        sa.Column('status', sa.String(length=20), nullable=True, default='ACTIVE', comment='状态: ACTIVE(生效), EXPIRED(过期), DISABLED(停用)'),
        sa.Column('notes', sa.Text(), nullable=True, comment='报价说明与定价依据'),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['supplier_id'], ['mm_erp_supplier.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('idx_supplier_material_active', 'mm_erp_supplier_price', ['supplier_id', 'material_id', 'status'], unique=False)
    op.create_index(op.f('ix_mm_erp_supplier_price_id'), 'mm_erp_supplier_price', ['id'], unique=False)
    op.create_index(op.f('ix_mm_erp_supplier_price_is_deleted'), 'mm_erp_supplier_price', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_erp_supplier_price_material_id'), 'mm_erp_supplier_price', ['material_id'], unique=False)
    op.create_index(op.f('ix_mm_erp_supplier_price_supplier_id'), 'mm_erp_supplier_price', ['supplier_id'], unique=False)

    # 2. 在物料版本表 mm_plm_item_revision 中增加 6 个 ERP 三期计划参数列
    op.add_column('mm_plm_item_revision', sa.Column('purch_lead_time_days', sa.Integer(), nullable=False, server_default=sa.text('7'), comment='采购提前期(天，默认7天)'))
    op.add_column('mm_plm_item_revision', sa.Column('prod_lead_time_days', sa.Integer(), nullable=False, server_default=sa.text('3'), comment='制造提前期(天，默认3天)'))
    op.add_column('mm_plm_item_revision', sa.Column('moq', sa.Float(), nullable=False, server_default=sa.text('1.0'), comment='最小起订量/批量(MOQ)'))
    op.add_column('mm_plm_item_revision', sa.Column('lot_increment', sa.Float(), nullable=False, server_default=sa.text('1.0'), comment='批量递增倍数 (如按包/打装凑整)'))
    op.add_column('mm_plm_item_revision', sa.Column('loss_rate', sa.Float(), nullable=False, server_default=sa.text('0.0'), comment='标准工废损耗率 (0~1之间，如0.05代表5%)'))
    op.add_column('mm_plm_item_revision', sa.Column('is_common', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='是否通用公共物料(False=作业号专用, True=公共池)'))


def downgrade() -> None:
    # 1. 移除物料版本表中的计划参数列
    op.drop_column('mm_plm_item_revision', 'is_common')
    op.drop_column('mm_plm_item_revision', 'loss_rate')
    op.drop_column('mm_plm_item_revision', 'lot_increment')
    op.drop_column('mm_plm_item_revision', 'moq')
    op.drop_column('mm_plm_item_revision', 'prod_lead_time_days')
    op.drop_column('mm_plm_item_revision', 'purch_lead_time_days')

    # 2. 删除供应商报价价格库表
    op.drop_index(op.f('ix_mm_erp_supplier_price_supplier_id'), table_name='mm_erp_supplier_price')
    op.drop_index(op.f('ix_mm_erp_supplier_price_material_id'), table_name='mm_erp_supplier_price')
    op.drop_index(op.f('ix_mm_erp_supplier_price_is_deleted'), table_name='mm_erp_supplier_price')
    op.drop_index(op.f('ix_mm_erp_supplier_price_id'), table_name='mm_erp_supplier_price')
    op.drop_index('idx_supplier_material_active', table_name='mm_erp_supplier_price')
    op.drop_table('mm_erp_supplier_price')
