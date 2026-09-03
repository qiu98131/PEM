"""add flow_instance_id to bom_header

Revision ID: c6e3a3856953
Revises: 7b8c9d0e1f2a
Create Date: 2026-09-03 10:01:43.438727

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c6e3a3856953'
down_revision: Union[str, None] = '7b8c9d0e1f2a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 仅为 mm_plm_bom_header 表增加关联审批流程实例ID
    op.add_column('mm_plm_bom_header', sa.Column('flow_instance_id', sa.BigInteger(), nullable=True, comment='关联工作流审批实例ID'))
    op.create_index(op.f('ix_mm_plm_bom_header_flow_instance_id'), 'mm_plm_bom_header', ['flow_instance_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_plm_bom_header_flow_instance_id'), table_name='mm_plm_bom_header')
    op.drop_column('mm_plm_bom_header', 'flow_instance_id')
