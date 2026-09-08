"""multi_bom_alignment_and_source_lineage

Revision ID: b2c3d4e5f6a7
Revises: 605f5d6b11d4
Create Date: 2026-09-03 17:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = '605f5d6b11d4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 调整 mm_plm_bom_header 唯一约束：纳入 bom_type，支持同一母件并存 EBOM 与 MBOM
    try:
        op.drop_constraint('uq_material_bom_version', 'mm_plm_bom_header', type_='unique')
    except Exception:
        pass
    op.create_unique_constraint(
        'uq_mat_bom_type_version',
        'mm_plm_bom_header',
        ['material_id', 'bom_type', 'version', 'is_deleted']
    )

    # 2. 为 mm_plm_bom_header 添加 source_bom_id 外键
    op.add_column(
        'mm_plm_bom_header',
        sa.Column('source_bom_id', sa.BigInteger(), nullable=True, comment='来源BOM ID (如MBOM源自哪一版EBOM)')
    )
    op.create_index(
        op.f('ix_mm_plm_bom_header_source_bom_id'),
        'mm_plm_bom_header',
        ['source_bom_id'],
        unique=False
    )
    op.create_foreign_key(
        'fk_bom_header_source_bom',
        'mm_plm_bom_header',
        'mm_plm_bom_header',
        ['source_bom_id'],
        ['id'],
        ondelete='SET NULL'
    )

    # 3. 为 mm_plm_bom_item 添加 source_bom_item_id 与 item_category
    op.add_column(
        'mm_plm_bom_item',
        sa.Column('source_bom_item_id', sa.BigInteger(), nullable=True, comment='来源EBOM行ID (用于EBOM-MBOM精确行对齐追溯)')
    )
    op.create_index(
        op.f('ix_mm_plm_bom_item_source_bom_item_id'),
        'mm_plm_bom_item',
        ['source_bom_item_id'],
        unique=False
    )
    op.create_foreign_key(
        'fk_bom_item_source_item',
        'mm_plm_bom_item',
        'mm_plm_bom_item',
        ['source_bom_item_id'],
        ['id'],
        ondelete='SET NULL'
    )

    op.add_column(
        'mm_plm_bom_item',
        sa.Column('item_category', sa.String(length=30), server_default='STANDARD', nullable=False, comment='行项目类别: STANDARD, AUXILIARY, TOOLING, VIRTUAL')
    )


def downgrade() -> None:
    op.drop_column('mm_plm_bom_item', 'item_category')
    op.drop_constraint('fk_bom_item_source_item', 'mm_plm_bom_item', type_='foreignkey')
    op.drop_index(op.f('ix_mm_plm_bom_item_source_bom_item_id'), table_name='mm_plm_bom_item')
    op.drop_column('mm_plm_bom_item', 'source_bom_item_id')

    op.drop_constraint('fk_bom_header_source_bom', 'mm_plm_bom_header', type_='foreignkey')
    op.drop_index(op.f('ix_mm_plm_bom_header_source_bom_id'), table_name='mm_plm_bom_header')
    op.drop_column('mm_plm_bom_header', 'source_bom_id')

    op.drop_constraint('uq_mat_bom_type_version', 'mm_plm_bom_header', type_='unique')
    op.create_unique_constraint('uq_material_bom_version', 'mm_plm_bom_header', ['material_id', 'version', 'is_deleted'])
