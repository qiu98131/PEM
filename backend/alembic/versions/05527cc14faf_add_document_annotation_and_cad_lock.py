"""add_document_annotation_and_cad_lock

Revision ID: 05527cc14faf
Revises: 1a1f5fe21935
Create Date: 2026-09-04 11:44:28.632565

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = '05527cc14faf'
down_revision: Union[str, None] = '1a1f5fe21935'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 严格遵循 AGENTS.md 规范：仅创建新表 mm_plm_document_annotation 与必要的 CAD 独占锁定列
    op.create_table(
        'mm_plm_document_annotation',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.BigInteger(), nullable=False, comment='所属图文档ID'),
        sa.Column('doc_revision_id', sa.BigInteger(), nullable=False, comment='所属图纸版本ID'),
        sa.Column('annotation_type', sa.String(length=30), nullable=False, server_default=sa.text("'RECT'"), comment='标注类型: RECT, CLOUD, ARROW, TEXT, STAMP'),
        sa.Column('coord_x', sa.Float(), nullable=False, server_default=sa.text('0.0'), comment='图面归一化坐标 X (0.0 ~ 1.0)'),
        sa.Column('coord_y', sa.Float(), nullable=False, server_default=sa.text('0.0'), comment='图面归一化坐标 Y (0.0 ~ 1.0)'),
        sa.Column('width', sa.Float(), nullable=False, server_default=sa.text('0.1'), comment='标注归一化宽度比例'),
        sa.Column('height', sa.Float(), nullable=False, server_default=sa.text('0.05'), comment='标注归一化高度比例'),
        sa.Column('content', sa.Text(), nullable=False, comment='审图意见或技术要求批注内容'),
        sa.Column('color', sa.String(length=20), nullable=False, server_default=sa.text("'#F56C6C'"), comment='标注呈现颜色 (默认红色 #F56C6C)'),
        sa.Column('status', sa.String(length=20), nullable=False, server_default=sa.text("'OPEN'"), comment='状态: OPEN (待处理), RESOLVED (已整改闭环)'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), nullable=False, server_default=sa.text('false')),
        sa.ForeignKeyConstraint(['doc_revision_id'], ['mm_plm_document_revision.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['mm_plm_document.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_mm_plm_document_annotation_doc_revision_id'), 'mm_plm_document_annotation', ['doc_revision_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_annotation_document_id'), 'mm_plm_document_annotation', ['document_id'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_annotation_id'), 'mm_plm_document_annotation', ['id'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_annotation_is_deleted'), 'mm_plm_document_annotation', ['is_deleted'], unique=False)
    op.create_index(op.f('ix_mm_plm_document_annotation_status'), 'mm_plm_document_annotation', ['status'], unique=False)

    # 在 mm_plm_document_revision 扩展 CAD 独占检出锁定列
    op.add_column('mm_plm_document_revision', sa.Column('is_locked', sa.Boolean(), server_default=sa.text('false'), nullable=False, comment='是否被 CAD 客户端独占检出锁定'))
    op.add_column('mm_plm_document_revision', sa.Column('locked_by', sa.String(length=50), nullable=True, comment='检出锁定人用户名/工号'))
    op.add_column('mm_plm_document_revision', sa.Column('locked_at', sa.DateTime(), nullable=True, comment='检出锁定时间'))


def downgrade() -> None:
    op.drop_column('mm_plm_document_revision', 'locked_at')
    op.drop_column('mm_plm_document_revision', 'locked_by')
    op.drop_column('mm_plm_document_revision', 'is_locked')

    op.drop_index(op.f('ix_mm_plm_document_annotation_status'), table_name='mm_plm_document_annotation')
    op.drop_index(op.f('ix_mm_plm_document_annotation_is_deleted'), table_name='mm_plm_document_annotation')
    op.drop_index(op.f('ix_mm_plm_document_annotation_id'), table_name='mm_plm_document_annotation')
    op.drop_index(op.f('ix_mm_plm_document_annotation_document_id'), table_name='mm_plm_document_annotation')
    op.drop_index(op.f('ix_mm_plm_document_annotation_doc_revision_id'), table_name='mm_plm_document_annotation')
    op.drop_table('mm_plm_document_annotation')
