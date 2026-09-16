"""add_distribute_depts_and_sign_records

Revision ID: 2eddc2419a10
Revises: 6a6b1b8e30c9
Create Date: 2026-09-10 13:24:34.001818

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '2eddc2419a10'
down_revision: Union[str, None] = '6a6b1b8e30c9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('distribute_depts', sa.JSON(), nullable=True, comment='受控发放部门列表快照 (JSON Array)')
    )
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('sign_records', sa.JSON(), nullable=True, comment='电子签署与受控印章快照元数据 (编制/审核会签/批准/发放)')
    )


def downgrade() -> None:
    op.drop_column('mm_plm_document_revision', 'sign_records')
    op.drop_column('mm_plm_document_revision', 'distribute_depts')
