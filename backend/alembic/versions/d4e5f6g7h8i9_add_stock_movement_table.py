"""add_stock_movement_table

Revision ID: d4e5f6g7h8i9
Revises: c3d4e5f6g7h8
Create Date: 2026-09-01 09:45:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd4e5f6g7h8i9'
down_revision: Union[str, None] = 'c3d4e5f6g7h8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 创建库存收发存移动凭证表 mm_erp_stock_movement
    op.create_table(
        'mm_erp_stock_movement',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('movement_no', sa.String(length=50), nullable=False, comment='出入库移动凭证单号'),
        sa.Column('material_id', sa.BigInteger(), nullable=False, comment='关联物料主档ID'),
        sa.Column('movement_type', sa.String(length=30), nullable=False, comment='移动类型: IN_PURCHASE, OUT_WORK_ORDER, IN_FINISH_GOODS, IN_RETURN, OUT_SCRAP, ADJUST_IN, ADJUST_OUT, INITIAL_STOCK'),
        sa.Column('quantity', sa.Float(), nullable=False, comment='移动变动数量 (入库为正数，出库为负数)'),
        sa.Column('unit', sa.String(length=20), server_default='件', nullable=False, comment='物料单位'),
        sa.Column('before_stock', sa.Float(), server_default='0.0', nullable=False, comment='过账前库存结存'),
        sa.Column('after_stock', sa.Float(), server_default='0.0', nullable=False, comment='过账后库存结存'),
        sa.Column('source_doc_type', sa.String(length=30), nullable=True, comment='关联源单类型: WORK_ORDER, PURCHASE_ORDER, STOCKTAKING, INITIAL_STOCK'),
        sa.Column('source_doc_no', sa.String(length=50), nullable=True, comment='关联源单单号'),
        sa.Column('warehouse_location', sa.String(length=50), nullable=True, comment='库位/仓位'),
        sa.Column('batch_no', sa.String(length=50), nullable=True, comment='批次号'),
        sa.Column('operator_id', sa.BigInteger(), nullable=True, comment='经办人用户ID'),
        sa.Column('operator_name', sa.String(length=50), nullable=True, comment='经办人姓名'),
        sa.Column('movement_time', sa.DateTime(), server_default=sa.text('now()'), nullable=False, comment='凭证过账时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='凭证摘要与备注说明'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('movement_no', name='uq_stock_movement_no')
    )
    op.create_index('ix_mm_erp_stock_movement_movement_no', 'mm_erp_stock_movement', ['movement_no'])
    op.create_index('ix_mm_erp_stock_movement_material_id', 'mm_erp_stock_movement', ['material_id'])
    op.create_index('ix_mm_erp_stock_movement_movement_type', 'mm_erp_stock_movement', ['movement_type'])
    op.create_index('ix_mm_erp_stock_movement_source_doc_no', 'mm_erp_stock_movement', ['source_doc_no'])


def downgrade() -> None:
    op.drop_table('mm_erp_stock_movement')
