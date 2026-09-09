"""add_is_wear_part_to_material_and_bom_item

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-09-03 17:30:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 为物料工程版本表 mm_plm_item_revision 添加 is_wear_part 易损件标记
    op.add_column(
        'mm_plm_item_revision',
        sa.Column(
            'is_wear_part',
            sa.Boolean(),
            server_default='false',
            nullable=False,
            comment='是否易损件 (试压泵密封圈/阀芯密封/填料等易耗件，用于SBOM生成与备件回购分析)'
        )
    )

    # 2. 为 BOM 装配行表 mm_plm_bom_item 添加 is_wear_part 行级标记
    op.add_column(
        'mm_plm_bom_item',
        sa.Column(
            'is_wear_part',
            sa.Boolean(),
            server_default='false',
            nullable=False,
            comment='是否易损件 (装配行级易损耗件标记)'
        )
    )


def downgrade() -> None:
    op.drop_column('mm_plm_bom_item', 'is_wear_part')
    op.drop_column('mm_plm_item_revision', 'is_wear_part')
