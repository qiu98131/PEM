"""add_document_tables

Revision ID: b2c3d4e5f6g7
Revises: a1b2c3d4e5f6
Create Date: 2026-09-01 09:35:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6g7'
down_revision: Union[str, None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. 创建图文档主对象表 mm_plm_document
    op.create_table(
        'mm_plm_document',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('doc_code', sa.String(length=50), nullable=False, comment='文档/图纸编码'),
        sa.Column('doc_name', sa.String(length=100), nullable=False, comment='文档/图纸名称'),
        sa.Column('doc_type', sa.String(length=30), server_default='2D_CAD', nullable=False, comment='文档类型: 2D_CAD, 3D_MODEL, TECH_SPEC, TEST_REPORT, PROCESS_CARD'),
        sa.Column('security_level', sa.String(length=20), server_default='INTERNAL', nullable=False, comment='密级: PUBLIC, INTERNAL, CONFIDENTIAL'),
        sa.Column('status', sa.Integer(), server_default='1', nullable=False, comment='状态: 1有效 0停用'),
        sa.Column('current_revision_id', sa.BigInteger(), nullable=True, comment='当前生效Revision ID'),
        sa.Column('notes', sa.Text(), nullable=True, comment='技术说明与备注'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('doc_code', name='uq_doc_code')
    )
    op.create_index('ix_mm_plm_document_doc_code', 'mm_plm_document', ['doc_code'])
    op.create_index('ix_mm_plm_document_doc_name', 'mm_plm_document', ['doc_name'])

    # 2. 创建图文档版本表 mm_plm_document_revision
    op.create_table(
        'mm_plm_document_revision',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('document_id', sa.BigInteger(), nullable=False, comment='所属图文档ID'),
        sa.Column('revision', sa.String(length=20), server_default='A', nullable=False, comment='版本标识 (A, B, C, V1.0)'),
        sa.Column('lifecycle_state', sa.String(length=30), server_default='DRAFT', nullable=False, comment='生命周期: DRAFT, IN_REVIEW, RELEASED, OBSOLETE'),
        sa.Column('file_name', sa.String(length=255), nullable=True, comment='原始文件名'),
        sa.Column('file_path', sa.String(length=255), nullable=True, comment='物理相对路径或URL'),
        sa.Column('file_size', sa.BigInteger(), server_default='0', nullable=False, comment='文件字节大小'),
        sa.Column('file_ext', sa.String(length=20), nullable=True, comment='扩展名'),
        sa.Column('preview_url', sa.String(length=255), nullable=True, comment='轻量预览图或PDF'),
        sa.Column('change_order_no', sa.String(length=50), nullable=True, comment='关联ECO单号'),
        sa.Column('effective_date', sa.DateTime(), nullable=True, comment='发布生效时间'),
        sa.Column('notes', sa.Text(), nullable=True, comment='改版履历说明'),
        sa.Column('is_current', sa.Boolean(), server_default='true', nullable=False, comment='是否当前生效版本'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['mm_plm_document.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id', 'revision', 'is_deleted', name='uq_doc_revision')
    )
    op.create_index('ix_mm_plm_document_revision_document_id', 'mm_plm_document_revision', ['document_id'])

    # 3. 创建物料与图文档多对多挂载关联表 mm_plm_item_document
    op.create_table(
        'mm_plm_item_document',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('item_id', sa.BigInteger(), nullable=False, comment='物料ID'),
        sa.Column('document_id', sa.BigInteger(), nullable=False, comment='图文档ID'),
        sa.Column('doc_revision_id', sa.BigInteger(), nullable=True, comment='具体关联的图文档版本ID'),
        sa.Column('relation_type', sa.String(length=50), server_default='PRIMARY_DRAWING', nullable=False, comment='关联类型: PRIMARY_DRAWING, 3D_MODEL, TECH_SPEC, ATTACHMENT'),
        sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
        sa.Column('created_by', sa.String(length=50), nullable=True),
        sa.Column('updated_by', sa.String(length=50), nullable=True),
        sa.Column('is_deleted', sa.Boolean(), server_default='false', nullable=False),
        sa.ForeignKeyConstraint(['item_id'], ['mm_plm_item.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['document_id'], ['mm_plm_document.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['doc_revision_id'], ['mm_plm_document_revision.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_mm_plm_item_document_item_id', 'mm_plm_item_document', ['item_id'])
    op.create_index('ix_mm_plm_item_document_document_id', 'mm_plm_item_document', ['document_id'])

    # 4. 为 mm_plm_item_revision 补充 document_id 与 doc_revision_id
    op.add_column('mm_plm_item_revision', sa.Column('document_id', sa.BigInteger(), nullable=True, comment='关联受控图文档ID'))
    op.add_column('mm_plm_item_revision', sa.Column('doc_revision_id', sa.BigInteger(), nullable=True, comment='关联具体图纸版本ID'))


def downgrade() -> None:
    op.drop_column('mm_plm_item_revision', 'doc_revision_id')
    op.drop_column('mm_plm_item_revision', 'document_id')

    op.drop_table('mm_plm_item_document')
    op.drop_table('mm_plm_document_revision')
    op.drop_table('mm_plm_document')
