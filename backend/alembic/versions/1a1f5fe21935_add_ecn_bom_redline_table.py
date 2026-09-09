"""add_ecn_bom_redline_table

Revision ID: 1a1f5fe21935
Revises: 012a887bc0b5
Create Date: 2026-09-04 11:23:32.693659

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '1a1f5fe21935'
down_revision: Union[str, None] = '012a887bc0b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 严格遵循 AGENTS.md 规范：仅创建新表 mm_plm_ecn_bom_redline 及其必要索引
    op.create_table(
        'mm_plm_ecn_bom_redline',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('ecn_id', sa.BigInteger(), nullable=False, comment='所属ECN主单ID'),
        sa.Column('affected_item_id', sa.BigInteger(), nullable=False, comment='所属受影响项明细ID'),
        sa.Column('bom_id', sa.BigInteger(), nullable=False, comment='所属原BOM主档ID'),
        sa.Column('action', sa.String(length=20), nullable=False, comment='红线动作: ADD, DELETE, MODIFY, REPLACE'),
        sa.Column('bom_item_id', sa.BigInteger(), nullable=True, comment='原BOM子项行ID (针对 DELETE, MODIFY, REPLACE)'),
        sa.Column('child_material_id', sa.BigInteger(), nullable=False, comment='子件物料ID'),
        sa.Column('child_revision_id', sa.BigInteger(), nullable=True, comment='子件物料版本ID'),
        sa.Column('replace_material_id', sa.BigInteger(), nullable=True, comment='替换后的新物料ID'),
        sa.Column('replace_revision_id', sa.BigInteger(), nullable=True, comment='替换后的新物料版本ID'),
        sa.Column('before_qty', sa.Float(), nullable=False, server_default=sa.text('0.0'), comment='变更前单台用量'),
        sa.Column('after_qty', sa.Float(), nullable=False, server_default=sa.text('0.0'), comment='变更后单台用量'),
        sa.Column('unit', sa.String(length=20), nullable=False, server_default=sa.text("'件'"), comment='计量单位'),
        sa.Column('position_no', sa.String(length=100), nullable=True, comment='装配位号/图纸标记'),
        sa.Column('process_notes', sa.Text(), nullable=True, comment='装配工艺说明与变更要点'),
        sa.Column('disposition_req', sa.String(length=100), nullable=True, server_default=sa.text("'用完为止'"), comment='在制品与库存处置要求: 用完为止, 报废, 返工'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['affected_item_id'], ['mm_plm_ecn_affected_item.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['bom_id'], ['mm_plm_bom_header.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['child_material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['ecn_id'], ['mm_plm_ecn.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['replace_material_id'], ['mm_plm_item.id'], ondelete='RESTRICT'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_affected_item_id'), 'mm_plm_ecn_bom_redline', ['affected_item_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_bom_id'), 'mm_plm_ecn_bom_redline', ['bom_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_child_material_id'), 'mm_plm_ecn_bom_redline', ['child_material_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_ecn_id'), 'mm_plm_ecn_bom_redline', ['ecn_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_id'), 'mm_plm_ecn_bom_redline', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_is_deleted'), 'mm_plm_ecn_bom_redline', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_ecn_bom_redline_replace_material_id'), 'mm_plm_ecn_bom_redline', ['replace_material_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_replace_material_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_is_deleted'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_ecn_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_child_material_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_bom_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_index(op.f('ix_mm_plm_ecn_bom_redline_affected_item_id'), table_name='mm_plm_ecn_bom_redline')
    op.drop_table('mm_plm_ecn_bom_redline')
