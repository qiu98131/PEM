"""unify_user_and_work_order_fks_to_bigint

Revision ID: 4d79a200f737
Revises: 6af9aac59c0d
Create Date: 2026-09-09 11:36:42.442635

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '4d79a200f737'
down_revision: Union[str, None] = '6af9aac59c0d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 将 mm_base_user 与 mm_mes_work_order / mm_mes_work_report 中的外键统一提升为 BIGINT
    fk_type_adjustments = [
        ('mm_base_user', 'organize_id'),
        ('mm_base_user', 'position_id'),
        ('mm_mes_work_order', 'project_id'),
        ('mm_mes_work_order', 'material_id'),
        ('mm_mes_work_report', 'work_order_id'),
    ]

    for table, col in fk_type_adjustments:
        op.alter_column(table, col, existing_type=sa.Integer(), type_=sa.BigInteger())


def downgrade() -> None:
    # 降级恢复为 INTEGER
    fk_type_adjustments = [
        ('mm_base_user', 'organize_id'),
        ('mm_base_user', 'position_id'),
        ('mm_mes_work_order', 'project_id'),
        ('mm_mes_work_order', 'material_id'),
        ('mm_mes_work_report', 'work_order_id'),
    ]

    for table, col in fk_type_adjustments:
        op.alter_column(table, col, existing_type=sa.BigInteger(), type_=sa.Integer())
