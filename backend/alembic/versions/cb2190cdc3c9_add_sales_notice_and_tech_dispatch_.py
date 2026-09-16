"""add sales notice and tech dispatch fields to mm_erp_sales_order

Revision ID: cb2190cdc3c9
Revises: 74ff550661b8
Create Date: 2026-09-14 14:50:54.109423

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'cb2190cdc3c9'
down_revision: Union[str, None] = '74ff550661b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 销售通知单与技术派工协同
    op.add_column('mm_erp_sales_order', sa.Column('has_automation', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='是否包含自动化/电气控制设计'))
    op.add_column('mm_erp_sales_order', sa.Column('sales_notice_no', sa.String(length=50), nullable=True, comment='销售通知单号 (如 SN-2026-001)'))
    op.add_column('mm_erp_sales_order', sa.Column('sales_notice_issued', sa.Boolean(), nullable=False, server_default=sa.text('false'), comment='是否已出具销售通知转技术'))
    op.add_column('mm_erp_sales_order', sa.Column('sales_notice_time', sa.DateTime(), nullable=True, comment='销售通知出具时间'))
    op.add_column('mm_erp_sales_order', sa.Column('sales_notice_notes', sa.Text(), nullable=True, comment='销售通知交底与特殊技术协议说明'))
    op.add_column('mm_erp_sales_order', sa.Column('mech_designer_id', sa.BigInteger(), nullable=True, comment='技术部(机械)主责设计师ID'))
    op.add_column('mm_erp_sales_order', sa.Column('mech_designer_name', sa.String(length=50), nullable=True, comment='技术部(机械)主责设计师姓名'))
    op.add_column('mm_erp_sales_order', sa.Column('auto_designer_id', sa.BigInteger(), nullable=True, comment='技术中心(自动化)主责设计师ID'))
    op.add_column('mm_erp_sales_order', sa.Column('auto_designer_name', sa.String(length=50), nullable=True, comment='技术中心(自动化)主责设计师姓名'))

    # 索引与外键
    op.create_index(op.f('ix_mm_erp_sales_order_sales_notice_no'), 'mm_erp_sales_order', ['sales_notice_no'], unique=False)
    op.create_foreign_key(
        'fk_mm_erp_sales_order_mech_designer_id_mm_base_user',
        'mm_erp_sales_order',
        'mm_base_user',
        ['mech_designer_id'],
        ['id'],
        ondelete='SET NULL'
    )
    op.create_foreign_key(
        'fk_mm_erp_sales_order_auto_designer_id_mm_base_user',
        'mm_erp_sales_order',
        'mm_base_user',
        ['auto_designer_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_mm_erp_sales_order_auto_designer_id_mm_base_user', 'mm_erp_sales_order', type_='foreignkey')
    op.drop_constraint('fk_mm_erp_sales_order_mech_designer_id_mm_base_user', 'mm_erp_sales_order', type_='foreignkey')
    op.drop_index(op.f('ix_mm_erp_sales_order_sales_notice_no'), table_name='mm_erp_sales_order')

    op.drop_column('mm_erp_sales_order', 'auto_designer_name')
    op.drop_column('mm_erp_sales_order', 'auto_designer_id')
    op.drop_column('mm_erp_sales_order', 'mech_designer_name')
    op.drop_column('mm_erp_sales_order', 'mech_designer_id')
    op.drop_column('mm_erp_sales_order', 'sales_notice_notes')
    op.drop_column('mm_erp_sales_order', 'sales_notice_time')
    op.drop_column('mm_erp_sales_order', 'sales_notice_issued')
    op.drop_column('mm_erp_sales_order', 'sales_notice_no')
    op.drop_column('mm_erp_sales_order', 'has_automation')
