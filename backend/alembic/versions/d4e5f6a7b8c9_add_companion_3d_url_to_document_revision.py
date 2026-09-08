"""add_companion_3d_url_to_document_revision

Revision ID: d4e5f6a7b8c9
Revises: 05527cc14faf
Create Date: 2026-09-04 13:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, None] = '05527cc14faf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 增加伴生 3D 轻量化模型路径字段
    op.add_column(
        'mm_plm_document_revision',
        sa.Column('companion_3d_url', sa.String(length=255), nullable=True, comment='伴生 3D 轻量化模型文件路径或 URL (.glb/.gltf)')
    )


def downgrade() -> None:
    op.drop_column('mm_plm_document_revision', 'companion_3d_url')
