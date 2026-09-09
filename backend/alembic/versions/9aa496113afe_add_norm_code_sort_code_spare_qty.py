"""add_norm_code_sort_code_spare_qty

Revision ID: 9aa496113afe
Revises: f6g7h8i9j0k1
Create Date: 2026-09-02 16:55:52.939402

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '9aa496113afe'
down_revision: Union[str, None] = 'f6g7h8i9j0k1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为 mm_plm_item 增加 norm_code 与 sort_code
    op.add_column(
        'mm_plm_item',
        sa.Column('norm_code', sa.String(length=64), nullable=True, comment='规范化编码 (去斜杠/空格/统一大写，用于快速检索与查重)')
    )
    op.create_index('ix_mm_plm_item_norm_code', 'mm_plm_item', ['norm_code'])

    op.add_column(
        'mm_plm_item',
        sa.Column('sort_code', sa.Integer(), server_default='100', nullable=False, comment='主数据排序码 (步进10，默认100)')
    )
    op.create_index('ix_mm_plm_item_sort_code', 'mm_plm_item', ['sort_code'])

    # 2. 为 mm_plm_bom_item 增加 spare_qty
    op.add_column(
        'mm_plm_bom_item',
        sa.Column('spare_qty', sa.Float(), server_default='0.0', nullable=False, comment='备件数量 (附录B方案一同行登记)')
    )

    # 3. 数据治理：将现存物料的 norm_code 初始化为大写去空格 code，去斜杠
    conn = op.get_bind()
    conn.execute(
        sa.text("UPDATE mm_plm_item SET norm_code = UPPER(REPLACE(TRIM(code), '/', '-')) WHERE norm_code IS NULL")
    )


def downgrade() -> None:
    op.drop_column('mm_plm_bom_item', 'spare_qty')
    op.drop_index('ix_mm_plm_item_sort_code', table_name='mm_plm_item')
    op.drop_column('mm_plm_item', 'sort_code')
    op.drop_index('ix_mm_plm_item_norm_code', table_name='mm_plm_item')
    op.drop_column('mm_plm_item', 'norm_code')
