"""add sales order contract risk and leadership fields

Revision ID: 74ff550661b8
Revises: 8f37e2ab9012
Create Date: 2026-09-11 15:59:26.005066

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '74ff550661b8'
down_revision: Union[str, None] = '8f37e2ab9012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 商务合同与自评风险信息
    op.add_column('mm_erp_sales_order', sa.Column('contract_no', sa.String(length=100), nullable=True, comment='合同编号'))
    op.add_column('mm_erp_sales_order', sa.Column('contract_type', sa.String(length=20), nullable=False, server_default='A', comment='合同类型: A, B, C'))
    op.add_column('mm_erp_sales_order', sa.Column('risk_level', sa.String(length=20), nullable=False, server_default='LOW', comment='销售自评风险等级: LOW, MEDIUM, HIGH'))
    op.add_column('mm_erp_sales_order', sa.Column('risk_attachments', sa.JSON(), nullable=True, server_default='[]', comment='风险评估依据多附件列表 [{name, url, size, uploaded_at}]'))
    op.add_column('mm_erp_sales_order', sa.Column('contract_attachments', sa.JSON(), nullable=True, server_default='[]', comment='合同多附件列表 [{name, url, size, uploaded_at}]'))
    op.add_column('mm_erp_sales_order', sa.Column('salesperson_id', sa.BigInteger(), nullable=True, comment='销售员用户ID'))
    op.add_column('mm_erp_sales_order', sa.Column('salesperson_name', sa.String(length=50), nullable=True, comment='销售员姓名'))

    # 市场部审核把关与风险识别
    op.add_column('mm_erp_sales_order', sa.Column('market_adoption_opinion', sa.Text(), nullable=True, comment='市场部意见采纳汇总'))
    op.add_column('mm_erp_sales_order', sa.Column('market_risk_identification', sa.Text(), nullable=True, comment='市场部专业风险识别'))

    # 领导终审意见与推送交底
    op.add_column('mm_erp_sales_order', sa.Column('leadership_opinion_receivers', sa.JSON(), nullable=True, server_default='[]', comment='领导意见接收人员配置 [{user_id, username, real_name, is_read, read_at}]'))
    op.add_column('mm_erp_sales_order', sa.Column('leadership_vp_comment', sa.Text(), nullable=True, comment='分管副总意见'))
    op.add_column('mm_erp_sales_order', sa.Column('leadership_gm_comment', sa.Text(), nullable=True, comment='总经理意见'))

    # 索引与外键
    op.create_index(op.f('ix_mm_erp_sales_order_contract_no'), 'mm_erp_sales_order', ['contract_no'], unique=False)
    op.create_index(op.f('ix_mm_erp_sales_order_salesperson_id'), 'mm_erp_sales_order', ['salesperson_id'], unique=False)
    op.create_foreign_key(
        'fk_mm_erp_sales_order_salesperson_id_mm_base_user',
        'mm_erp_sales_order',
        'mm_base_user',
        ['salesperson_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    op.drop_constraint('fk_mm_erp_sales_order_salesperson_id_mm_base_user', 'mm_erp_sales_order', type_='foreignkey')
    op.drop_index(op.f('ix_mm_erp_sales_order_salesperson_id'), table_name='mm_erp_sales_order')
    op.drop_index(op.f('ix_mm_erp_sales_order_contract_no'), table_name='mm_erp_sales_order')

    op.drop_column('mm_erp_sales_order', 'leadership_gm_comment')
    op.drop_column('mm_erp_sales_order', 'leadership_vp_comment')
    op.drop_column('mm_erp_sales_order', 'leadership_opinion_receivers')
    op.drop_column('mm_erp_sales_order', 'market_risk_identification')
    op.drop_column('mm_erp_sales_order', 'market_adoption_opinion')
    op.drop_column('mm_erp_sales_order', 'salesperson_name')
    op.drop_column('mm_erp_sales_order', 'salesperson_id')
    op.drop_column('mm_erp_sales_order', 'contract_attachments')
    op.drop_column('mm_erp_sales_order', 'risk_attachments')
    op.drop_column('mm_erp_sales_order', 'risk_level')
    op.drop_column('mm_erp_sales_order', 'contract_type')
    op.drop_column('mm_erp_sales_order', 'contract_no')
